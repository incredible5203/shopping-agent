

import json
import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Callable, Sequence
from itertools import product as _cartesian_product
from os import getenv
from typing import Any
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
CatalogRow = dict[str, Any]
ParsedSpec = dict[str, Any]


class _BackendModelRegistry:

    class _OpenRouterModelSet:
        DATA: dict[str, Any] = {
            "MODEL_SLUG_PRODUCT_PARSE": "deepseek/deepseek-v3.2",
            "MODEL_SLUG_VOUCHER_PARSE": "deepseek/deepseek-v3.2",
            "MODEL_SLUG_FINAL_FALLBACK": "google/gemma-4-31b-it",
            "MODEL_SLUG_PRODUCT_RANK": "z-ai/glm-5.1",
            "MODEL_SLUG_BACKUP": "deepseek/deepseek-chat-v3.1",
            "MODEL_SLUG_SHOP_PARSE": "deepseek/deepseek-v3.2",
            "PICK_CHAIN": [
                "google/gemma-4-31b-it",
                "deepseek/deepseek-v3.2",
                "z-ai/glm-5.1",
            ],
            "SCORE_CHAIN": [
                "google/gemma-4-31b-it",
                "deepseek/deepseek-v3.2",
                "z-ai/glm-5.1",
            ],
        }

    class _ChutesModelSet:
        DATA: dict[str, Any] = {
            "MODEL_SLUG_PRODUCT_PARSE": "deepseek-ai/DeepSeek-V3.1-TEE",
            "MODEL_SLUG_VOUCHER_PARSE": "deepseek-ai/DeepSeek-V3.1-TEE",
            "MODEL_SLUG_PRODUCT_RANK": "deepseek-ai/DeepSeek-V3-0324-TEE",
            "MODEL_SLUG_FINAL_FALLBACK": "google/gemma-4-31B-turbo-TEE",
            "MODEL_SLUG_BACKUP": "deepseek-ai/DeepSeek-V3.1-TEE",
            "MODEL_SLUG_SHOP_PARSE": "deepseek-ai/DeepSeek-V3.1-TEE",
            "PICK_CHAIN": [
                "google/gemma-4-31B-turbo-TEE",
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
            ],
            "SCORE_CHAIN": [
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
                "google/gemma-4-31B-turbo-TEE",
            ],
        }

    @classmethod
    def _provider_to_table(cls) -> dict[str, dict[str, Any]]:
        return {
            "chutes": cls._ChutesModelSet.DATA,
            "openrouter": cls._OpenRouterModelSet.DATA,
        }

    @classmethod
    def active_provider(cls) -> str:
        return getenv("INFERENCE_PROVIDER", "openrouter")

    @classmethod
    def current_provider_models(cls) -> dict[str, Any]:
        return (
            cls._provider_to_table().get(cls.active_provider())
            or cls._OpenRouterModelSet.DATA
        )

    @classmethod
    def lookup(cls, key: str) -> str:

        def _branch_table() -> dict[str, Any]:
            chosen = cls._provider_to_table().get(cls.active_provider())
            if chosen is None:
                return cls._OpenRouterModelSet.DATA
            return chosen

        return _branch_table()[key]


_RE_MULTI_CLAUSE_SPLIT = re.compile(
    "(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)",
    re.IGNORECASE,
)
_RE_BUDGET_PHRASE = re.compile(
    "(?:My budget|budget is|I have a voucher)", re.IGNORECASE
)
SCORING_LEXICON_SKIP: frozenset[str] = frozenset(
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
PARSER_LEXICON_SKIP = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "are",
    "was",
    "can",
    "has",
    "have",
    "been",
    "will",
    "find",
    "finish",
    "looking",
    "show",
    "want",
    "need",
    "get",
    "buy",
    "product",
    "products",
    "search",
    "same",
    "shop",
    "within",
    "budget",
    "voucher",
    "discount",
    "price",
    "priced",
    "pesos",
    "php",
    "between",
    "than",
    "greater",
    "less",
    "more",
    "under",
    "over",
    "about",
    "also",
    "both",
    "these",
    "them",
    "each",
    "all",
    "one",
    "two",
    "three",
    "four",
    "five",
    "offering",
    "sells",
    "using",
    "in",
    "is",
    "it",
    "its",
    "or",
    "at",
    "on",
    "by",
    "be",
    "do",
    "an",
    "my",
    "me",
    "im",
    "items",
    "item",
    "just",
    "first",
    "second",
    "supports",
    "support",
    "compatible",
    "available",
    "made",
    "please",
    "like",
    "of",
    "above",
    "deals",
    "options",
    "option",
    "delivery",
    "shipping",
    "offers",
    "lazmall",
    "lazflash",
    "official",
    "cash",
    "payment",
    "pay",
    "cost",
    "costs",
    "via",
    "themed",
    "such",
    "those",
    "store",
    "stores",
    "focus",
    "category",
    "specifically",
    "guaranteed",
    "authenticity",
    "returns",
    "quick",
    "perks",
    "should",
    "help",
    "purchase",
    "type",
    "to",
    "named",
    "called",
    "family",
    "belongs",
    "comes",
    "another",
    "lastly",
    "benefits",
    "you",
    "weighing",
    "capacity",
    "size",
    "sized",
    "eu",
    "fits",
}
AGENT_DEADLINE_SEC: float = 250.0
EMPTY_LISTING_ID: str = "0"
FALLBACK_SEARCH_TERM: str = "product"
CATALOG_SEARCH_ROUTE: str = "/search/find_product"
THROTTLE_MAX_RPM: int = 90
THROTTLE_WINDOW_SEC: float = 60.0
THROTTLE_MIN_GAP_SEC: float = 0.7
TOOL_MIN_GAP_SEC: float = 0.5
TOOL_RETRY_LIMIT: int = 3
TOOL_BACKOFF_BASE_SEC: float = 1.0
MODEL_RETRY_LIMIT: int = 1
TRACE_ROW_CAP: int = 10
QUICK_ACCEPT_THRESHOLD: float = 8.0
WEAK_JUDGE_THRESHOLD: float = 6.0
PRODUCT_PROBE_BUDGET_SEC: float = 220.0
PRODUCT_FINALISE_BUDGET_SEC: float = 250.0
SHOP_POOL_CAP: int = 10
PRICE_SCALE_DIVISOR: int = 100000
MERCHANT_SCORE_FLOOR: float = 6.0
MERCHANT_SCORE_SOFT_FLOOR: float = 5.0
MERCHANT_TOP_K: int = 7
ANCHOR_MERCHANT_CAP: int = 12
ANCHOR_FLOW_BUDGET_SEC: float = 10.0
SHOP_SEARCH_MAX_PAGES: int = 4
SHOP_COLLECT_CAP: int = 20
DUAL_SPEC_MERCHANT_K: int = 6
DUAL_SPEC_BIDIR_CAP: int = 60
DUAL_SPEC_COLLECT_CAP: int = 20
DUAL_SPEC_SCORE_FLOOR: float = 5.0
TRIPLE_SPEC_MERCHANT_K: int = 3
TRIPLE_SPEC_POOL_CAP: int = 60
TRIPLE_SPEC_PER_SHOP_CAP: int = 10
TRIPLE_SPEC_COLLECT_CAP: int = 20
BYPASS_FULL_SHOP_SPEC_COUNTS: frozenset[int] = frozenset()
TRACE_SKIP_MERCHANT_ID: int = 1
TRACE_SKIP_OTHER_SPEC_MISS: int = 2
TRACE_SKIP_ANCHOR_PRICE: int = 3
TRACE_SKIP_VOUCHER_BAND: int = 4
TRACE_SKIP_VOUCHER_PRICE: int = 5
VOUCHER_LISTING_SCORE_MIN: float = 5.0
SWAP_MIN_SAVINGS: float = 1.0
SWAP_ATTEMPT_CAP: int = 64
PRODUCT_SHORTLIST_SIZE: int = 10
PRODUCT_BATCH_SCORE_LIMIT: int = 15
PRODUCT_USE_SELF_CONSISTENCY: bool = True
PRODUCT_CONSISTENCY_MARGIN: float = 1.5
# ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py @oro_7_v1/3_tower.py — merge flags (default OFF replays baseline god)
MERGE_OPT_PARALLEL_SHOP_SCORING: bool = False
MERGE_OPT_ATTR_DOUBT_FAST_ACCEPT: bool = False
MERGE_OPT_PRODUCT_THIRD_PAGE: bool = False
MERGE_OPT_ALT_KEYWORD_PROBE: bool = False
MERGE_OPT_VOUCHER_COMBO_MATRIX: bool = False
MERGE_OPT_VOUCHER_NULL_SWEEP: bool = False
MERGE_OPT_VOUCHER_SWAP_REFINE: bool = False
MERGE_OPT_VOUCHER_BUDGET_FILL: bool = False
MERGE_OPT_VOUCHER_PRICE_WIDEN: bool = False
MERGE_OPT_VOUCHER_EXTENDED_PAGES: bool = False
MERGE_OPT_STRICT_PROBLEM_ENVELOPE: bool = False
MERGE_OPT_STRICT_PARSE_SCHEMA: bool = False
MERGE_OPT_PARSE_USECASE_RULES: bool = False
MERGE_OPT_FORCED_OUTSIDE_ALT: bool = False
# ADOPTED_FROM: Agent @oro_7_v1/3_tower.py — shop lane (default OFF replays baseline god)
MERGE_OPT_SHOP_PARSE_KEYWORD_SCRUB: bool = False
MERGE_OPT_SHOP_COVERAGE_GATE: bool = False
MERGE_OPT_SHOP_CASE_A_LLM_PICK: bool = False
MERGE_OPT_SHOP_TASK_HEURISTICS: bool = False
# ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — shared layer (default OFF replays baseline god)
MERGE_OPT_CATALOG_SEARCH_SERVICE_FALLBACK: bool = False
MERGE_OPT_PROBLEM_ENVELOPE_SALVAGE: bool = False
# ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — shared layer (default OFF replays baseline god)
MERGE_OPT_PARSE_PRICE_RANGE_STRICT: bool = False
# ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — product lane (default OFF replays baseline god)
MERGE_OPT_PRODUCT_COVERAGE_GATE: bool = False
# ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — product lane (default OFF replays baseline god)
MERGE_OPT_PRODUCT_SELF_CONSISTENCY_ELECT: bool = False
# ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — P50_llm_final_judge_over_shortlisted_pool detail-aware rank
MERGE_OPT_PRODUCT_DETAIL_AWARE_SHORTLIST: bool = False
# ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — x5d45d6b4 self-consistency elect on voucher greedy slots
MERGE_OPT_VOUCHER_SLOT_SELF_CONSISTENCY: bool = False
# ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — x83af52c4 _verify_pick on two-spec finalize
MERGE_OPT_VOUCHER_FINAL_VERIFY: bool = False
# Baseline Agent 1 product lane always ran the coverage gate; flag ON selects Agent 2 unified gate.
_PRODUCT_COVERAGE_GATE_BASELINE: bool = True
MERGE_PARALLEL_SHOP_MAX_WORKERS: int = 4
MERGE_ATTR_DOUBT_COVERAGE_MAX: float = 0.34
MERGE_VOUCHER_COMBO_K_PER_SPEC: int = 16
MERGE_VOUCHER_COMBO_MAX_COMBOS: int = 9000
MERGE_VOUCHER_PRICE_WIDEN_RATIO: float = 0.2
MERGE_VOUCHER_NULL_SWEEP_SCORE_FLOOR: float = 6.5
MERGE_VOUCHER_SKIP_LLM_SCORE: float = 8.0
MERGE_VOUCHER_SKIP_LLM_GAP: float = 2.0
MERGE_VOUCHER_DIRECT_PICK_CAP: int = 20
# ADOPTED_FROM: Agent @oro_7_v1/3_tower.py — alt-keyword broadening (when MERGE_OPT_ALT_KEYWORD_PROBE)
_MERGE_PRODUCT_KEYWORD_SYNONYMS: dict[str, str] = {"ballpoint": "ball"}
# ADOPTED_FROM: Agent @oro_7_v1/3_tower.py — use-case keyword rules (injected when MERGE_OPT_PARSE_USECASE_RULES)
_MERGE_LLM_PARSE_USECASE_RULES: str = (
    '  * **Use-case / audience / setting (required):** When the query states who or what a product is for'
    '—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must**'
    ' put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words'
    ' (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`,'
    ' `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students`'
    ' and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler'
    ' before dropping any use-case token.\n'
)
# ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — injected when MERGE_OPT_PARSE_PRICE_RANGE_STRICT
_MERGE_LLM_PARSE_PRICE_RANGE_STRICT_RULES: str = (
    'Rules for price_range (digit side of the hyphen is mandatory — never invert):\n'
    '  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n'
    '  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n'
    '  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n'
    '  * null when no numeric price bound appears in that product\'s slice.\n\n'
)
_MERGE_LLM_PARSE_PRICE_RANGE_SHORT: str = (
    'Rules for price_range:\n'
    '  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\n'
)
TYPE_ONLY_RATIONALE: str = (
    "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
)
_LLM_PROMPT_HEADER = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
LLM_PROMPT_PARSE_PRODUCT = (
    _LLM_PROMPT_HEADER
    + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
)
LLM_PROMPT_PARSE_SHOP = (
    _LLM_PROMPT_HEADER
    + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
)
LLM_PROMPT_PARSE_VOUCHER = (
    _LLM_PROMPT_HEADER
    + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
)
LLM_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
LLM_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
MODEL_SLUG_PRODUCT_PARSE = _BackendModelRegistry.lookup("MODEL_SLUG_PRODUCT_PARSE")
MODEL_SLUG_VOUCHER_PARSE = _BackendModelRegistry.lookup("MODEL_SLUG_VOUCHER_PARSE")
MODEL_SLUG_PRODUCT_RANK = _BackendModelRegistry.lookup("MODEL_SLUG_PRODUCT_RANK")
MODEL_SLUG_FINAL_FALLBACK = _BackendModelRegistry.lookup("MODEL_SLUG_FINAL_FALLBACK")
MODEL_SLUG_BACKUP = _BackendModelRegistry.lookup("MODEL_SLUG_BACKUP")
MODEL_SLUG_SHOP_PARSE = _BackendModelRegistry.lookup("MODEL_SLUG_SHOP_PARSE")
_LEDGER_EVENT_KEYS = (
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


class _ProxyCallLedger:
    _local = threading.local()

    @classmethod
    def trace_reset(cls) -> None:
        setattr(cls._local, "events", [])

    @classmethod
    def get_events(cls) -> list[dict]:
        event_buf = getattr(cls._local, "events", None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(cls._local, "events", fresh)
        return fresh

    @staticmethod
    def extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get("usage")
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get("completion_tokens"), usage_block)

    @staticmethod
    def extract_pids(path: str, response: Any) -> list[str]:
        if CATALOG_SEARCH_ROUTE not in path or not isinstance(response, list):
            return []
        return [
            str(rec["product_id"])
            for rec in response
            if isinstance(rec, dict) and rec.get("product_id")
        ]

    @classmethod
    def record(
        cls,
        kind: str,
        method: str,
        path: str,
        elapsed_ms: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        if _aside_muted():
            return
        completion_tokens, usage_block = cls.extract_usage(response)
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
        pids = cls.extract_pids(path, response)
        if pids:
            event["result_product_ids"] = pids
            _aside_note_ids(pids)
        cls.get_events().append(event)

    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [
            row
            for row in (
                {k: ev[k] for k in _LEDGER_EVENT_KEYS if k in ev}
                for ev in cls.get_events()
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


class _RequestThrottle:

    class _GapSchedulePlanner:
        __slots__ = ("_outer",)

        def __init__(self, outer: "_RequestThrottle") -> None:
            self._outer = outer

        def _prune_expired(self, now: float) -> None:
            expiry = now - self._outer._window
            hist = self._outer._history
            while hist and hist[0] <= expiry:
                hist.pop(0)

        def _gap_component(self, now: float) -> float:
            hist = self._outer._history
            if not hist:
                return 0.0
            gap = now - hist[-1]
            if gap < self._outer._min_gap:
                return self._outer._min_gap - gap
            return 0.0

        def _rpm_component(self, now: float) -> float:
            hist = self._outer._history
            if len(hist) < self._outer._max_rpm:
                return 0.0
            return self._outer._window - (now - hist[0])

        def total_delay(self, now: float) -> float:
            self._prune_expired(now)
            delay = self._gap_component(now)
            rpm_d = self._rpm_component(now)
            if rpm_d > 0.0:
                delay = max(delay, rpm_d)
            return delay

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
        return self._GapSchedulePlanner(self).total_delay(now)

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)


_throttle_gate_acquire = _RequestThrottle(
    THROTTLE_MAX_RPM, THROTTLE_WINDOW_SEC, THROTTLE_MIN_GAP_SEC
).acquire


class _AuditedProxyClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(
        self, method: str, path: str, params: Any = None, json_data: Any = None, **kw
    ):
        t0 = time.time()
        resp = None

        def _send_post() -> Any:
            return self._upstream.post(path, json_data=json_data, **kw)

        def _send_get() -> Any:
            return self._upstream.get(path, params=params, **kw)

        sender_by_method: dict[str, Callable[[], Any]] = {"POST": _send_post}
        try:
            send = sender_by_method.get(method, _send_get)
            resp = send()
            return resp
        finally:
            _ProxyCallLedger.record(
                self._label,
                method,
                path,
                (time.time() - t0) * 1000,
                resp,
                params=params,
                json_data=json_data,
            )

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip("POST", path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip("GET", path, params=params, **kw)


_inference_proxy = _AuditedProxyClient(
    ProxyClient(timeout=120, max_retries=5), "inference"
)
_catalog_proxy = _AuditedProxyClient(ProxyClient(timeout=30, max_retries=3), "search")
_session_monotonic_start: float = 0.0
_listing_detail_store: dict[str, dict] = {}
_last_tool_monotonic_ts: float = 0.0


_aside_state = threading.local()


def _aside_reset() -> None:
    _aside_state.seen = set()
    _aside_state.mute = False
    _aside_state.cache = {}


def _aside_muted() -> bool:
    return bool(getattr(_aside_state, "mute", False))


def _aside_note_ids(ids) -> None:
    if getattr(_aside_state, "mute", False):
        return
    bucket = getattr(_aside_state, "seen", None)
    if bucket is None:
        bucket = set()
        _aside_state.seen = bucket
    for pid in ids:
        token = str(pid or "").strip()
        if token:
            bucket.add(token)


def _aside_seen_snapshot() -> set:
    return set(getattr(_aside_state, "seen", None) or ())


def _aside_model_pick(winner_id, rows, *, post, model, budget_left) -> "dict | None":
    winner = str(winner_id or "").strip()
    by_id: dict[str, dict] = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        token = str(row.get("product_id", "") or "").strip()
        if token and token != winner and token not in by_id:
            by_id[token] = row
    if not by_id or budget_left() < 18.0:
        return None
    listing = ", ".join(by_id)
    instruction = (
        "You are given a list of catalog product ids. Pick exactly one id from the list to "
        "stand as the comparison candidate next to the chosen item; it must differ from id "
        + winner
        + ". Respond with that single id and nothing else.\nIds: "
        + listing
    )
    try:
        reply = post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0,
                "stream": False,
                "max_tokens": 24,
                "messages": [{"role": "user", "content": instruction}],
            },
        )
        text = ""
        if reply and reply.get("choices"):
            text = str(reply["choices"][0].get("message", {}).get("content", "") or "")
        for token in re.findall(r"\d+", text):
            if token in by_id:
                return by_id[token]
    except Exception:
        return None
    return None


def _aside_collect(winner_id, fetch_fn, seen_ids, *, post, model, budget_left) -> "dict | None":
    previous = bool(getattr(_aside_state, "mute", False))
    _aside_state.mute = True
    try:
        rows = fetch_fn() or []
        block = set(seen_ids)
        block.add(str(winner_id or "").strip())
        fresh = [
            row
            for row in rows
            if isinstance(row, dict)
            and (token := str(row.get("product_id", "") or "").strip())
            and token not in block
        ]
        if not fresh:
            return None
        return _aside_model_pick(
            winner_id, fresh, post=post, model=model, budget_left=budget_left
        )
    finally:
        _aside_state.mute = previous


def _aside_cached(
    flow,
    winner_id,
    *,
    query,
    price,
    service,
    shop,
    page,
    fetch_fn,
    post,
    model,
    budget_left,
) -> "dict | None":
    store = getattr(_aside_state, "cache", None)
    if store is None:
        store = {}
        _aside_state.cache = store
    key = (
        str(flow),
        str(query or ""),
        str(price or ""),
        str(service or ""),
        str(shop or ""),
        str(winner_id or "").strip(),
        int(page),
    )
    if key in store:
        return store[key]
    chosen = _aside_collect(
        winner_id,
        fetch_fn,
        _aside_seen_snapshot(),
        post=post,
        model=model,
        budget_left=budget_left,
    )
    store[key] = chosen
    return chosen


def _aside_ref(value, leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return "the top-ranked listing" if leader else "the next-best catalog match"
    return "pid=" + token


def _aside_pick_product(winner_id, spec, query):
    params = dict(_jasper_spec_to_query(spec or {}))
    params.pop("service", None)
    probe_q = params.get("q", "") or (query or "")
    probe_price = params.get("price", "")
    params["page"] = 3

    def _fetch():
        envelope = _jasper_call_api("find_product", params) or {}
        return envelope.get("result") or []

    return _aside_cached(
        "product",
        winner_id,
        query=probe_q,
        price=probe_price,
        service="",
        shop="",
        page=3,
        fetch_fn=_fetch,
        post=_inference_proxy.post,
        model=PRODUCT_RANK_,
        budget_left=_jasper_budget_sec_left,
    )


def _aside_pick_host(winner_id, spec, query):
    params = RetrievalOps._listing_to_search_params(spec or {}, include_price=True)
    params.pop("service", None)
    probe_q = params.get("q", "") or (query or "")
    probe_price = params.get("price", "")
    params["page"] = 3

    def _fetch():
        envelope = SupportOps._sandbox_tool_invoke("find_product", params) or {}
        return envelope.get("result") or []

    return _aside_cached(
        "host",
        winner_id,
        query=probe_q,
        price=probe_price,
        service="",
        shop="",
        page=3,
        fetch_fn=_fetch,
        post=_inference_proxy.post,
        model=MODEL_SLUG_PRODUCT_RANK,
        budget_left=SupportOps._session_seconds_remaining,
    )


class _PriceBoundsFacade:

    @staticmethod
    def split_dash_range(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition("-")
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (
            SupportOps._text_to_float(left) if left else None,
            SupportOps._text_to_float(right) if right else None,
        )

    @staticmethod
    def optional_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if "-" not in s:
            v = SupportOps._text_to_float(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index("-")
        lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1 :].strip())
        return (
            SupportOps._text_to_float(lo_part) if lo_part else None,
            SupportOps._text_to_float(hi_part) if hi_part else None,
        )


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:

    class _FindProductFlow:
        __slots__ = ("q", "page", "shop_id", "price", "sort", "service")

        def __init__(
            self,
            q_inner: str,
            page_inner: int,
            shop_id_inner: str | None,
            price_inner: str | None,
            sort_inner: str | None,
            service_inner: str | None,
        ) -> None:
            self.q = q_inner
            self.page = page_inner
            self.shop_id = shop_id_inner
            self.price = price_inner
            self.sort = sort_inner
            self.service = service_inner

        def _params(self) -> dict:
            p = {
                "q": quote_plus(self.q),
                "page": self.page,
                "shop_id": self.shop_id,
                "price": self.price,
                "sort": self.sort,
                "service": self.service,
            }
            if p.get("sort") == "default":
                p.pop("sort")
            norm_svc = ParsingOps._canonicalize_service_tag(p.get("service"))
            if norm_svc is not None:
                p["service"] = norm_svc
            elif "service" in p:
                p.pop("service")
            return p

        def _fetch_results(self) -> list[dict]:
            p = self._params()
            result = DomainOps._throttled_catalog_fetch("/search/find_product", p) or []
            if not result and p.get("service"):
                retry = dict(p)
                retry.pop("service", None)
                result = (
                    DomainOps._throttled_catalog_fetch("/search/find_product", retry)
                    or []
                )
            return result

    return _FindProductFlow(q, page, shop_id, price, sort, service)._fetch_results()


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:

    class _CommaPrices:
        __slots__ = ("raw",)

        def __init__(self, raw: str) -> None:
            self.raw = raw

        def as_floats(self) -> list[float] | None:
            try:
                return [float(x.strip()) for x in str(self.raw).split(",")]
            except ValueError:
                return None

    class _DiscountFromTotal:
        __slots__ = ("total", "voucher_type", "discount_value", "cap")

        def __init__(
            self, total: float, vtype: str, dval: float, cap_inner: float
        ) -> None:
            self.total = total
            self.voucher_type = vtype
            self.discount_value = dval
            self.cap = cap_inner

        def _fixed_amount(self) -> float:
            return self.discount_value

        def _percentage_amount(self) -> float:
            discount = self.total * (self.discount_value / 100.0)
            if self.cap > 0:
                discount = min(discount, self.cap)
            return discount

        def _zero_amount(self) -> float:
            return 0.0

        def amount_if_applicable(self, applied: bool) -> float:
            if not applied:
                return 0.0
            dispatch: dict[str, Callable[[], float]] = {
                "fixed": self._fixed_amount,
                "percentage": self._percentage_amount,
            }
            return dispatch.get(self.voucher_type, self._zero_amount)()

    prices = _CommaPrices(product_prices).as_floats()
    if prices is None:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}
    total = sum(prices)
    applied = total >= threshold
    discount = _DiscountFromTotal(
        total, voucher_type, discount_value, cap
    ).amount_if_applicable(applied)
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


class _ModelChainResolver:

    @staticmethod
    def _sandbox_override() -> list[str] | None:
        sandbox = getenv("SANDBOX_MODEL")
        return [sandbox] if sandbox else None

    @classmethod
    def failover_chain(cls, model: str) -> list[str]:
        override = cls._sandbox_override()
        if override is not None:
            return override
        return [model, MODEL_SLUG_PRODUCT_RANK, MODEL_SLUG_FINAL_FALLBACK]

    @classmethod
    def judge_rotation(cls) -> list[str]:
        override = cls._sandbox_override()
        if override is not None:
            return override
        return _BackendModelRegistry.current_provider_models()["PICK_CHAIN"]

    @classmethod
    def batch_score_rotation(cls) -> list[str]:
        override = cls._sandbox_override()
        if override is not None:
            return override
        return _BackendModelRegistry.current_provider_models()["SCORE_CHAIN"]


class _HeuristicScoringKernel:

    @staticmethod
    def query_word_tokens(query_text: str) -> list[str]:
        return list(
            dict.fromkeys(
                (
                    tok
                    for tok in re.findall("\\b\\w+\\b", query_text.lower())
                    if len(tok) > 1 and tok not in SCORING_LEXICON_SKIP
                )
            )
        )

    class _TitleTokenMatcher:
        __slots__ = ("word", "title_words")

        def __init__(self, word: str, title_words: set[str]) -> None:
            self.word = word
            self.title_words = title_words

        def exact_hit(self) -> bool:
            if self.word in self.title_words:
                return True
            stem = self.word[:-1] if self.word.endswith("s") else f"{self.word}s"
            if stem in self.title_words:
                return True
            if len(self.word) < 3:
                return False
            return any(
                (
                    cand.startswith(self.word)
                    for cand in self.title_words
                    if len(cand) > len(self.word)
                )
            )

        def fuzzy_hit(self) -> bool:
            return any(
                (
                    self.word.startswith(tw) or tw.startswith(self.word)
                    for tw in self.title_words
                    if len(tw) > 2
                )
            )

    @classmethod
    def title_overlap_score(
        cls, query_words: list[str], title_words: set[str], title: str
    ) -> float:
        score = 0.0
        for w in query_words:
            matcher = cls._TitleTokenMatcher(w, title_words)
            if matcher.exact_hit():
                score += 2
            elif matcher.fuzzy_hit():
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def walk_detail_fields(detail: CatalogRow):
        for key, vals in (detail.get("attributes") or {}).items():
            yield (key, vals)
        for opts in (detail.get("sku_options") or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @classmethod
    def detail_text_and_tokens(cls, detail: CatalogRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get("attributes") or {}).items():
            tokens.append(key.replace("_", " "))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
        for key, value in cls.walk_detail_fields(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace("_", " "), text))
            exact_vals.add(text)
        return (" ".join(tokens).lower(), exact_vals)

    @classmethod
    def attribute_overlap_score(cls, query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = cls.detail_text_and_tokens(detail)
        detail_words = set(re.findall("\\b\\w+\\b", detail_text))
        total = 0.0
        for w in query_words:
            if f"{w}#" in exact_vals:
                total += 5
            elif w in exact_vals:
                total += 3
            elif w in detail_words:
                total += 2
        return total

    @classmethod
    def case_sensitive_attr_score(cls, query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get("attributes") or {}).items():
            attr_words.update(re.findall("\\b\\w+\\b", key.lower().replace("_", " ")))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall("\\b\\w+\\b", text))
        for key, value in cls.walk_detail_fields(
            {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
        ):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall("\\b\\w+\\b", text))
            attr_words.update(re.findall("\\b\\w+\\b", key.lower().replace("_", " ")))
        score = 0.0
        for w in query_words:
            if w in exact_vals or f"{w}#" in exact_vals:
                score += 5
            elif w in attr_words:
                score += 2
        return score

    class _BlendedScoreRunner:
        __slots__ = ("product", "query_text", "detail", "parsed_spec")

        def __init__(
            self,
            product: dict,
            query_text: str,
            detail: dict | None,
            parsed_spec: dict | None,
        ) -> None:
            self.product = product
            self.query_text = query_text
            self.detail = detail
            self.parsed_spec = parsed_spec or {}

        def _title_component(self, qw: list[str]) -> float:
            title = self.product.get("title", "").lower()
            title_words = set(re.findall("\\b\\w+\\b", title))
            return _HeuristicScoringKernel.title_overlap_score(qw, title_words, title)

        def _price_component(self) -> float:
            price_val = self.product.get("price")
            price_range_str = self.parsed_spec.get("price_range")
            if not (isinstance(price_val, (int, float)) and price_range_str):
                return 0.0
            lo, hi = ParsingOps._split_price_bounds(price_range_str)
            outside = (
                lo is not None and price_val < lo or (hi is not None and price_val > hi)
            )
            return -25.0 if outside else 5.0

        def _service_component(self) -> float:
            prod_svcs = set(self.product.get("service") or [])
            required_svc = self.parsed_spec.get("service")
            if required_svc:
                delta = 0.0
                for svc in (s.strip() for s in required_svc.split(",") if s.strip()):
                    delta += 5.0 if svc in prod_svcs else -15.0
                return delta
            if prod_svcs:
                return -4.0 * sum(
                    (1 for svc in prod_svcs if svc not in {"COD", "official"})
                )
            return 0.0

        def compute(self) -> float:
            qw = _HeuristicScoringKernel.query_word_tokens(self.query_text)
            score = (
                self._title_component(qw)
                + self._price_component()
                + self._service_component()
            )
            if self.detail:
                score += _HeuristicScoringKernel.case_sensitive_attr_score(
                    qw, self.detail
                )
            return score


class _ReasonGroundingSuite:

    @staticmethod
    def listing_detail_blob(product: dict, detail: dict | None) -> str:
        fragments = [(product.get("title") or "").lower()]
        if isinstance(detail, dict):
            attrs = detail.get("attributes") or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    fragments.append(str(k).lower().replace("_", " "))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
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

    @classmethod
    def missing_reason_tokens(
        cls, reason: str, product: dict, detail: dict | None, query_text: str
    ) -> tuple[bool, list[str]]:
        haystack = cls.listing_detail_blob(product, detail)
        query_terms = {
            w
            for w in re.findall("\\b\\w{4,}\\b", (query_text or "").lower())
            if w not in SCORING_LEXICON_SKIP
        }
        if not query_terms:
            return (True, [])
        reason_lower = (reason or "").lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def repair_reason_wording(original_reason: str, missing: list[str]) -> str:
        ms = ", ".join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @classmethod
    def anchor_reason_to_listing(
        cls,
        result_product: dict,
        reason: str,
        relevance_score: float,
        product: dict,
        detail: dict | None,
        query_text: str,
    ) -> None:
        grounded, missing = cls.missing_reason_tokens(
            reason, product, detail, query_text
        )
        result_product["_llm_relevance_score"] = relevance_score
        if grounded:
            result_product["_llm_reason"] = reason
            return
        result_product["_llm_reason"] = cls.repair_reason_wording(reason, missing)
        result_product["_llm_reason_ungrounded_terms"] = missing


_SPEC_RANK_SENTINEL = 10000
_PRODUCT_PROBE_PRICE_CAP = 99999999.0
_TASK_PARSE_PROMPTS: dict[str, str] = {
    "product": LLM_PROMPT_PARSE_PRODUCT,
    "shop": LLM_PROMPT_PARSE_SHOP,
    "voucher": LLM_PROMPT_PARSE_VOUCHER,
}
_TASK_PARSE_MODELS: dict[str, str] = {
    "product": MODEL_SLUG_PRODUCT_PARSE,
    "shop": MODEL_SLUG_SHOP_PARSE,
    "voucher": MODEL_SLUG_VOUCHER_PARSE,
}


class _MerchantResolutionBundle(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]


class _AgentRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ""


def agent_main(problem_data: dict) -> list[dict]:

    def _entry_factory(data: dict) -> Callable[[], list[dict]]:

        class _AgentMainClosure:
            __slots__ = ("_problem_data",)

            def __init__(self, payload: dict) -> None:
                self._problem_data = payload

            def _bootstrap_context(self) -> _AgentRunContext:
                return _AgentRunContext()

            def __call__(self) -> list[dict]:
                ctx = self._bootstrap_context()
                return SupportOps.execute_agent_session(ctx, self._problem_data)

        return _AgentMainClosure(data)

    def _invoke_session() -> list[dict]:
        runner = _entry_factory(problem_data)
        return runner()

    return _invoke_session()


class ParsingOps:

    @staticmethod
    def _canonicalize_service_tag(service: str | None) -> str | None:

        def _split_keep_non_default(raw: str) -> list[str]:
            return [
                p.strip()
                for p in raw.split(",")
                if p.strip() and p.strip() != "default"
            ]

        def _join_or_none(parts: list[str]) -> str | None:
            return ",".join(parts) or None

        class _ServicePath:
            __slots__ = ()

            @staticmethod
            def empty_passthrough(s: str | None) -> str | None:
                return s

            @staticmethod
            def from_csv(s: str) -> str | None:
                return _join_or_none(_split_keep_non_default(s))

        if not service:
            return _ServicePath.empty_passthrough(service)
        if service == "default":
            return None
        return _ServicePath.from_csv(service)

    @staticmethod
    def _normalize_voucher_payload(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {"discount_type": src.get("discount_type", "percentage")}
        for field in ("discount_value", "threshold", "cap", "budget"):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def _split_price_bounds(price_range: str) -> tuple:
        return _PriceBoundsFacade.split_dash_range(price_range)

    @staticmethod
    def _flatten_sku_variants(sku_raw: Any) -> list[dict]:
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

    @staticmethod
    def _decode_model_json(content: str) -> dict | None:

        class _JsonPayloadDecoder:
            __slots__ = ("raw",)

            def __init__(self, raw: str) -> None:
                self.raw = raw

            def _strip_wrappers(self) -> str:
                cleaned = re.sub(
                    "<think(?:ing)?>.*?</think(?:ing)?>",
                    "",
                    self.raw,
                    flags=re.DOTALL | re.IGNORECASE,
                )
                cleaned = re.sub(
                    "<reasoning>.*?</reasoning>",
                    "",
                    cleaned,
                    flags=re.DOTALL | re.IGNORECASE,
                )
                return re.sub("```json?\\s*|```\\s*", "", cleaned).strip()

            @staticmethod
            def _dict_from_text(text: str) -> dict | None:
                try:
                    out = json.loads(text)
                    if isinstance(out, dict):
                        return out
                except json.JSONDecodeError:
                    pass
                return None

            def _balanced_brace_slice(self, cleaned: str) -> dict | None:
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
                            parsed = self._dict_from_text(candidate)
                            if parsed is not None:
                                return parsed
                            break
                return None

            def _greedy_brace_fallback(self) -> dict | None:
                brace_match = re.search("\\{.*\\}", self.raw, re.DOTALL)
                if brace_match:
                    return self._dict_from_text(brace_match.group())
                return None

            def decode(self) -> dict | None:
                cleaned = self._strip_wrappers()
                fast = self._dict_from_text(cleaned)
                if fast is not None:
                    return fast
                balanced = self._balanced_brace_slice(cleaned)
                if balanced is not None:
                    return balanced
                return self._greedy_brace_fallback()

        return _JsonPayloadDecoder(content).decode()

    @staticmethod
    def _widen_price_range(price_str: str | None, ratio: float) -> str | None:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py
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

    @staticmethod
    def _append_merge_usecase_parse_rules(prompt: str) -> str:
        # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py
        if not MERGE_OPT_PARSE_USECASE_RULES:
            return prompt
        marker = "Rules for keywords:"
        if marker in prompt:
            return prompt.replace(marker, marker + "\n" + _MERGE_LLM_PARSE_USECASE_RULES, 1)
        return prompt + "\n" + _MERGE_LLM_PARSE_USECASE_RULES

    @staticmethod
    def _append_merge_strict_price_range_rules(prompt: str) -> str:
        # ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py
        if not MERGE_OPT_PARSE_PRICE_RANGE_STRICT:
            return prompt
        if _MERGE_LLM_PARSE_PRICE_RANGE_SHORT in prompt:
            return prompt.replace(
                _MERGE_LLM_PARSE_PRICE_RANGE_SHORT,
                _MERGE_LLM_PARSE_PRICE_RANGE_STRICT_RULES,
                1,
            )
        return prompt

    @staticmethod
    def _validate_parse_payload(parsed: dict, task_type: str) -> bool:
        # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py
        if not MERGE_OPT_STRICT_PARSE_SCHEMA:
            return True
        if not isinstance(parsed, dict):
            return False
        products = parsed.get("products")
        if not isinstance(products, list) or not products:
            return False
        for prod in products:
            if not isinstance(prod, dict):
                return False
            if not str(prod.get("keywords") or prod.get("q") or "").strip():
                return False
            if task_type == "shop" and not str(prod.get("query") or "").strip():
                return False
        if task_type == "voucher" and not isinstance(parsed.get("voucher"), dict):
            return False
        return True

    @staticmethod
    def _parse_rank_token(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match("^(\\d+)", text)
        return int(m.group(1)) if m else None

    @staticmethod
    def _regex_single_spec_parse(text: str) -> dict:
        text_lower = text.lower()

        def _keyword_phrase() -> str:
            return " ".join(RetrievalOps._pull_keyword_tokens(text)) or "product"

        def _as_row() -> dict:
            return {
                "keywords": _keyword_phrase(),
                "price_range": RetrievalOps._pull_price_range_text(text),
                "service": RetrievalOps._pull_service_markers(text_lower),
            }

        return _as_row()

    @staticmethod
    def _decode_parse_llm_payload(result: dict, task_type: str) -> dict | None:
        if not result or not result.get("choices"):
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = ParsingOps._decode_model_json(content)
        if parsed is None:
            return None

        class _ParsedShaper:
            __slots__ = ("body",)

            def __init__(self, body: dict) -> None:
                self.body = body

            def as_product(self) -> dict:
                return DomainOps._scrub_catalog_params(self.body)

            def as_shop(self) -> dict:
                # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py — p_normalize_keywords_for_shop_mode_parse
                if MERGE_OPT_SHOP_PARSE_KEYWORD_SCRUB:
                    return DomainOps._scrub_shop_line_keywords(self.body)
                return self.body

            def as_voucher(self) -> dict:
                return self.body

            def shape(self, kind: str) -> dict:
                route: dict[str, Callable[[], dict]] = {
                    "product": self.as_product,
                    "shop": self.as_shop,
                    "voucher": self.as_voucher,
                }
                return route.get(kind, self.as_voucher)()

        return _ParsedShaper(parsed).shape(task_type)

    @staticmethod
    def _post_parse_scrub_service_tags(
        products: list[dict], raw_query: str
    ) -> list[dict]:
        svc_patterns = {
            "flashsale": re.compile(
                "lazflash|flash\\s*deal|flash\\s*sale|limited[-\\s]*time\\s*deal", re.I
            ),
            "freeShipping": re.compile(
                "free\\s*shipp(ing|)|free\\s*delivery|complimentary\\s*shipp(ing|)",
                re.I,
            ),
            "official": re.compile(
                "official\\s*store|guaranteed\\s*authenticity|lazmall", re.I
            ),
            "COD": re.compile(
                "cash\\s*on\\s*delivery|(?<![a-z])cod(?![a-z])|payment\\s*on\\s*delivery",
                re.I,
            ),
        }
        for prod in products:
            q = str(prod.get("query") or prod.get("keywords") or "").lower()
            svc = prod.get("service")
            if not svc or not q:
                continue
            clean_parts = []
            for part in (s.strip() for s in str(svc).split(",") if s.strip()):
                pat = svc_patterns.get(part)
                if pat and pat.search(q):
                    clean_parts.append(part)
            prod["service"] = ",".join(clean_parts) if clean_parts else None
        return products

    @staticmethod
    def _post_parse_normalize_keywords(products: list[dict]) -> list[dict]:
        unit_map = [
            (re.compile("(\\d+(?:\\.\\d+)?)\\s*(?:watts?|watt)\\b", re.I), "\\1W"),
            (re.compile("(\\d+(?:\\.\\d+)?)\\s*(?:inches?|inch)\\b", re.I), "\\1in"),
            (
                re.compile("(\\d+(?:\\.\\d+)?)\\s*(?:meters?|metres?|meter)\\b", re.I),
                "\\1m",
            ),
            (
                re.compile("(\\d+(?:\\.\\d+)?)\\s*(?:pieces?|pcs?|pk)\\b", re.I),
                "\\1pcs",
            ),
        ]
        dim_glue = re.compile("\\b(dimensions?|size|measurement)\\b", re.I)
        dim_token = re.compile("\\d+(?:\\.\\d+)?[a-zA-Z]+\\b")
        for prod in products:
            kw = str(prod.get("keywords") or prod.get("q") or "")
            if not kw:
                continue
            for pat, repl in unit_map:
                kw = pat.sub(repl, kw)
            kw = dim_glue.sub("", kw)
            toks = kw.split()
            fused: list[str] = []
            buf: list[str] = []
            for t in toks:
                if dim_token.fullmatch(t):
                    buf.append(t)
                else:
                    if len(buf) >= 2:
                        fused.append("*".join(buf))
                    elif buf:
                        fused.extend(buf)
                    buf = []
                    fused.append(t)
            if len(buf) >= 2:
                fused.append("*".join(buf))
            elif buf:
                fused.extend(buf)
            kw = " ".join(fused)
            kw = re.sub("\\s+", " ", kw).strip()
            prod["keywords"] = kw
        return products


class ScoringOps:

    @staticmethod
    def _dedupe_by_listing_id(products: list) -> list:

        def _iter_unique_rows():
            seen: set[str] = set()
            for entry in products:
                pid = str(entry.get("product_id", ""))
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                yield entry

        return list(_iter_unique_rows())

    @staticmethod
    def _judge_model_rotation() -> list[str]:
        return _ModelChainResolver.judge_rotation()

    @staticmethod
    def _batch_score_model_rotation() -> list[str]:
        return _ModelChainResolver.batch_score_rotation()

    @staticmethod
    def _title_overlap_score(
        query_words: list[str], title_words: set[str], title: str
    ) -> float:
        return _HeuristicScoringKernel.title_overlap_score(
            query_words, title_words, title
        )

    @staticmethod
    def _shadow_title_ngram_score(query_text: str, title: str, *, n: int = 2) -> float:
        qw = RetrievalOps._query_word_tokens(query_text)
        if not qw or n <= 0:
            return 0.0
        grams = {" ".join(qw[i : i + n]) for i in range(max(0, len(qw) - n + 1))}
        title_lower = title.lower()
        return float(sum((1 for g in grams if g in title_lower)))

    @staticmethod
    def _case_sensitive_attr_score(query_words: list[str], detail: dict) -> float:
        return _HeuristicScoringKernel.case_sensitive_attr_score(query_words, detail)

    @staticmethod
    def _quick_relevance_score(
        product: CatalogRow, query_text: str, detail: CatalogRow | None = None
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall("\\b\\w+\\b", title))
        qw = RetrievalOps._query_word_tokens(query_text)
        score = ScoringOps._title_overlap_score(qw, title_words, title)
        if detail:
            score += DomainOps._attribute_overlap_score(qw, detail)
        return score

    @staticmethod
    def _blended_relevance_score(
        product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
    ) -> float:
        return _HeuristicScoringKernel._BlendedScoreRunner(
            product, query_text, detail, parsed_spec
        ).compute()

    @staticmethod
    def _llm_batch_score_listings(
        query_text: str,
        candidates: list[CatalogRow],
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = MODEL_SLUG_BACKUP,
    ) -> list[tuple[CatalogRow, float]]:
        if not candidates:
            return []
        if SupportOps._session_seconds_remaining() < 35.0:
            return [
                (p, 7.0)
                for p in candidates
                if ScoringOps._quick_relevance_score(p, query_text) > 0
            ]
        payload = {
            "request": query_text,
            "candidates": [
                SupportOps._pack_scoring_row(
                    p, details.get(str(p.get("product_id", ""))), query_text
                )
                for p in candidates
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in ScoringOps._batch_score_model_rotation():
            attempt = 0
            while attempt < MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = _inference_proxy.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": LLM_PROMPT_BATCH_SCORER},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (llm_resp and llm_resp.get("choices")):
                    continue
                raw_content = (
                    llm_resp["choices"][0].get("message", {}).get("content", "")
                )
                stripped = re.sub("```json?\\s*", "", raw_content)
                stripped = re.sub("```\\s*$", "", stripped).strip()
                score_list = None
                try:
                    score_list = json.loads(stripped)
                except json.JSONDecodeError:
                    array_match = re.search("\\[.*\\]", raw_content, re.DOTALL)
                    if array_match:
                        try:
                            score_list = json.loads(array_match.group())
                        except json.JSONDecodeError:
                            pass
                if not isinstance(score_list, list):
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
                scored.sort(
                    key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True
                )
                return scored
        scored = [
            (p, 7.0 if ScoringOps._quick_relevance_score(p, query_text) > 0 else 0.0)
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored

    @staticmethod
    def _guarded_heuristic_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(
                ScoringOps._blended_relevance_score(prod, q, parsed_spec=spec), 1
            )
        except Exception:
            return None

    @staticmethod
    def _merge_shop_task_score(
        product: dict,
        query_text: str,
        detail: dict | None = None,
        parsed_spec: dict | None = None,
    ) -> float:
        # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py — p_composite_score shop coefficients
        spec = parsed_spec or {}
        qw = _HeuristicScoringKernel.query_word_tokens(query_text)
        title = product.get("title", "").lower()
        title_words = set(re.findall("\\b\\w+\\b", title))
        raw_title = _HeuristicScoringKernel.title_overlap_score(qw, title_words, title)
        title_score = raw_title / (2.0 * len(qw)) if qw else 0.0
        t_coe, a_coe, p_coe, s_coe, sku_coe = (3.1, 2.3, 0.6, 2.7, 1.3)
        price_score = 0.0
        price_val = product.get("price")
        price_range_str = spec.get("price_range")
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = ParsingOps._split_price_bounds(str(price_range_str))
            outside = lo is not None and price_val < lo or (
                hi is not None and price_val > hi
            )
            if outside:
                price_score = 0.0
            elif lo is not None and hi is not None and hi > lo:
                price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
            elif lo is not None and price_val > lo:
                price_score += 1.0
            elif hi is not None and price_val < hi:
                price_score += 1.0 - float(price_val) / hi
        service_score = 0.0
        required_svc = spec.get("service")
        if required_svc:
            svc_weight = {"official": 0.3, "freeShipping": 0.5, "COD": 0.2}
            for svc in (s.strip() for s in str(required_svc).split(",") if s.strip()):
                service_score += svc_weight.get(svc, 0.0)
        score = t_coe * title_score + p_coe * price_score + s_coe * service_score
        if detail:
            attr_words: set[str] = set()
            for _key, value in (detail.get("attributes") or {}).items():
                values = value if isinstance(value, list) else [value]
                for item in values:
                    attr_words.update(
                        re.findall(
                            "\\b\\w+\\b",
                            str(item).strip().lower().replace("_", " "),
                        )
                    )
            attr_matched = float(sum((1.0 for value in attr_words if value in qw)))
            attr_score = (
                attr_matched / float(len(attr_words)) if attr_words and attr_matched else 0.0
            )
            sku_words: dict[str, str] = {}
            for _key, value in (detail.get("sku_options") or {}).items():
                if isinstance(value, dict):
                    sku_words.update(value)
            sku_matched = float(
                sum((1.0 for value in sku_words.values() if value in qw))
            )
            sku_score = (
                sku_matched / float(len(sku_words))
                if sku_words and sku_matched
                else 0.0
            )
            score += sku_coe * sku_score + a_coe * attr_score
        return score

    @staticmethod
    def _two_spec_rank_sum(specs: list[ParsedSpec], i: int, j: int) -> int:
        a = ParsingOps._parse_rank_token(specs[i].get("order"))
        b = ParsingOps._parse_rank_token(specs[j].get("order"))
        return (a or 0) + (b or 0)

    @staticmethod
    def _dedupe_pairs_by_merchant(
        pairs: list[tuple[CatalogRow, float]],
    ) -> list[tuple[CatalogRow, float]]:
        best_by_shop: dict[str, tuple[CatalogRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get("shop_id") or "").strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def _spec_detail_rank(spec: ParsedSpec) -> int:
        rank = ParsingOps._parse_rank_token(spec.get("order"))
        return _SPEC_RANK_SENTINEL if rank is None else rank

    @staticmethod
    def _relevance_first_pick(
        products: Sequence[CatalogRow],
        query_text: str,
        *,
        prefer_cheaper: bool = False,
        exclude_ids: set[str] | None = None,
    ) -> CatalogRow | None:
        if not products:
            return None
        if exclude_ids:
            products = [
                p for p in products if str(p.get("product_id", "")) not in exclude_ids
            ]
        if not products:
            return None
        by_score = sorted(
            products,
            key=lambda p: ScoringOps._quick_relevance_score(p, query_text),
            reverse=True,
        )
        top = by_score[:SHOP_POOL_CAP]
        details = RetrievalOps._batch_fetch_listing_details(
            [str(p.get("product_id", "")) for p in top if p.get("product_id")]
        )

        def _score_one(p: CatalogRow) -> float:
            s = ScoringOps._quick_relevance_score(
                p, query_text, details.get(str(p.get("product_id", "")))
            )
            if prefer_cheaper:
                s -= (p.get("price", 0) or 0) / PRICE_SCALE_DIVISOR
            return s

        scored = [(p, _score_one(p)) for p in top]
        if not scored:
            return None
        best_score = max((s for _, s in scored))
        tied = [p for p, s in scored if s == best_score]
        if len(tied) >= 2:
            return max(tied, key=lambda p: p.get("sold_count", 0) or 0)
        return tied[0]

    @staticmethod
    def _apply_score_floor(
        spec_scored: list[list[tuple[CatalogRow, float]]], floor: float
    ) -> list[list[tuple[CatalogRow, float]]]:

        def _flt(row: list[tuple[CatalogRow, float]]) -> list[tuple[CatalogRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]

        return [_flt(row) for row in spec_scored]

    @staticmethod
    def _rank_merchants_by_coverage(
        shop_ids: list[str],
        shop_coverage: dict[str, dict[int, list[CatalogRow]]],
        specs: list[ParsedSpec],
        query: str,
    ) -> list[str]:

        def _best_spec_score(candidates: list[CatalogRow], spec: ParsedSpec) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get("query") or spec.get("keywords") or query
            if MERGE_OPT_SHOP_TASK_HEURISTICS:
                pids = [
                    str(p.get("product_id", "")) for p in candidates if p.get("product_id")
                ]
                details = RetrievalOps._batch_fetch_listing_details(pids)
                return max(
                    (
                        ScoringOps._merge_shop_task_score(
                            p,
                            str(search_q),
                            details.get(str(p.get("product_id", ""))),
                            spec,
                        )
                        for p in candidates
                    ),
                    default=0.0,
                )
            return max(
                (
                    ScoringOps._quick_relevance_score(p, str(search_q))
                    for p in candidates
                ),
                default=0.0,
            )

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum(
                (
                    _best_spec_score(spec_pools.get(spec_idx, []), spec)
                    for spec_idx, spec in enumerate(specs)
                )
            )

        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]

    @staticmethod
    def _rank_judge_shortlist(
        pool: list[dict],
        query_text: str,
        spec: dict,
        top_count: int,
    ) -> tuple[list[dict], dict[str, dict]]:
        if MERGE_OPT_PRODUCT_DETAIL_AWARE_SHORTLIST and pool:
            # ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — sort full pool with details before shortlist
            pids_all = [
                str(p.get("product_id", "") or "") for p in pool if p.get("product_id")
            ]
            details_all = RetrievalOps._batch_fetch_listing_details(pids_all)
            top = sorted(
                pool,
                key=lambda p: ScoringOps._blended_relevance_score(
                    p,
                    query_text,
                    details_all.get(str(p.get("product_id", "") or "")),
                    spec,
                ),
                reverse=True,
            )[:top_count]
            pids = [
                str(p.get("product_id", "") or "") for p in top if p.get("product_id")
            ]
            details = {
                pid: details_all[pid] for pid in pids if pid in details_all
            }
            return top, details
        top = sorted(
            pool,
            key=lambda p: ScoringOps._blended_relevance_score(
                p, query_text, None, spec
            ),
            reverse=True,
        )[:top_count]
        pids = [str(p.get("product_id", "") or "") for p in top if p.get("product_id")]
        details = RetrievalOps._batch_fetch_listing_details(pids)
        return top, details

    @staticmethod
    def _judge_top_product_candidates(
        products: list[dict],
        query_text: str,
        *,
        top_count: int = 10,
        parsed_spec: dict | None = None,
    ) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        top, details = ScoringOps._rank_judge_shortlist(
            products, query_text, spec, top_count
        )
        if not top:
            return None
        llm = PlanningOps._llm_pick_best_listing(
            query_text,
            top,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        if llm is not None:
            return llm
        return max(
            top,
            key=lambda p: ScoringOps._blended_relevance_score(
                p, query_text, details.get(str(p.get("product_id", "") or "")), spec
            ),
        )

    @staticmethod
    def _elect_product_from_pool(
        query_text: str, pool: list[dict], spec: dict
    ) -> dict | None:
        if MERGE_OPT_PRODUCT_SELF_CONSISTENCY_ELECT:
            # ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — x5d45d6b4 self-consistency elect
            return DomainOps._product_task_final_judge(query_text, pool, spec)
        return ScoringOps._judge_product_from_pool(query_text, pool, spec)

    @staticmethod
    def _judge_product_from_pool(
        query_text: str, pool: list[dict], spec: dict
    ) -> dict | None:
        if not pool:
            return None
        if OutputOps._within_finalise_deadline():
            return ScoringOps._judge_top_product_candidates(
                pool, query_text, top_count=10, parsed_spec=spec
            )
        pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
        details = RetrievalOps._batch_fetch_listing_details(pids)
        q_for_heur = str(spec.get("keywords") or query_text)
        return max(
            pool,
            key=lambda p: ScoringOps._blended_relevance_score(
                p, q_for_heur, details.get(str(p.get("product_id", "") or "")), spec
            ),
        )


class RetrievalOps:

    @staticmethod
    def _scrub_search_terms(text: str | None) -> str:
        if not text:
            return FALLBACK_SEARCH_TERM
        unique_tokens = list(
            dict.fromkeys(
                (tok for tok in text.lower().split() if tok not in SCORING_LEXICON_SKIP)
            )
        )
        return " ".join(unique_tokens) if unique_tokens else FALLBACK_SEARCH_TERM

    @staticmethod
    def _batch_fetch_listing_details(product_ids: list[str]) -> dict[str, dict]:

        class _ListingDetailFetcher:
            __slots__ = ("_ids", "_chunk_size")

            def __init__(self, ids: list[str], chunk_size: int = 10) -> None:
                self._ids = ids
                self._chunk_size = chunk_size

            def _missing_ids(self) -> list[str]:
                return [pid for pid in self._ids if pid not in _listing_detail_store]

            def _iter_chunks(self, missing: list[str]):
                idx = 0
                while idx < len(missing):
                    yield missing[idx : idx + self._chunk_size]
                    idx += self._chunk_size

            def _ingest_chunk(self, chunk: list[str]) -> None:
                api_result = DomainOps._throttled_catalog_fetch(
                    "/search/view_product_information", {"product_ids": ",".join(chunk)}
                )
                if isinstance(api_result, list):
                    for item in api_result:
                        _listing_detail_store[str(item.get("product_id", ""))] = item

            def fetch_all(self) -> dict[str, dict]:
                for chunk in self._iter_chunks(self._missing_ids()):
                    self._ingest_chunk(chunk)
                return {
                    pid: _listing_detail_store[pid]
                    for pid in self._ids
                    if pid in _listing_detail_store
                }

        if not product_ids:
            return {}
        return _ListingDetailFetcher(product_ids).fetch_all()

    @staticmethod
    def _query_word_tokens(query_text: str) -> list[str]:
        return _HeuristicScoringKernel.query_word_tokens(query_text)

    @staticmethod
    def _listing_to_search_params(
        product: dict, *, include_price: bool = True
    ) -> dict[str, Any]:
        kw = product.get("keywords", "product")
        svc = product.get("service")
        q = kw + (" only" if not svc and bool(product.get("only_product_type")) else "")
        p: dict[str, Any] = {"q": q}
        if include_price and product.get("price_range"):
            p["price"] = product["price_range"]
        if svc:
            p["service"] = svc
        return p

    @staticmethod
    def _collect_ids_from_searches(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get("result") or []:
                pid = str(prod.get("product_id", "")).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def _page_one_band_search(
        primary: dict, lo: float, hi: float, *, limit: int = 10
    ) -> tuple[list[CatalogRow], dict]:
        if hi < lo:
            lo, hi = (hi, lo)
        search_params = RetrievalOps._listing_to_search_params(
            primary, include_price=False
        )
        search_params["price"] = DomainOps._band_to_api_price_str(lo, hi)
        response = SupportOps._sandbox_tool_invoke(
            "find_product", {**search_params, "page": 1}
        )
        seen_ids: set[str] = set()
        picked: list[CatalogRow] = []
        for row in response.get("result") or []:
            pid = str(row.get("product_id", "")).strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            picked.append(row)
            if len(picked) >= limit:
                break
        return (picked, response)

    @staticmethod
    def _pull_band_listings(
        spec: dict, floor: float, ceiling: float, limit: int = 20
    ) -> tuple[list, list]:
        return RetrievalOps._pull_band_listings_core(
            spec, floor, ceiling, limit=limit, shop_id=None
        )

    @staticmethod
    def _pull_shop_band_listings(
        spec: dict, floor: float, ceiling: float, shop_id: str, limit: int = 20
    ) -> tuple[list, list]:
        return RetrievalOps._pull_band_listings_core(
            spec, floor, ceiling, limit=limit, shop_id=shop_id
        )

    @staticmethod
    def _pull_band_listings_core(
        spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None
    ) -> tuple[list, list]:
        qp = RetrievalOps._listing_to_search_params(spec, include_price=False)
        qp["price"] = f"{floor:.0f}-{ceiling:.0f}"
        if shop_id is not None:
            qp["shop_id"] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = SupportOps._sandbox_tool_invoke("find_product", {**qp, "page": pg})
            calls.append(resp)
            for product in resp.get("result") or []:
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)

    @staticmethod
    def _detect_query_task_kind(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {"voucher", "budget", "discount"}

        def _query_implies_voucher_task() -> bool:
            return any((sig in query_lower for sig in voucher_signals))

        def _query_implies_shop_task() -> bool:
            if re.search(
                "\\b(same\\s+(?:shop|store|seller|merchant)|one\\s+shop|single\\s+shop)\\b",
                query_lower,
            ):
                return True
            shop_keywords = re.search(
                "\\b(both|these|offering|offers|sells|same|together|along\\s+with|carry|carries|stock|stocks)\\b",
                query_lower,
            )
            return (
                "shop" in query_lower
                and (
                    shop_keywords is not None
                    or _RE_MULTI_CLAUSE_SPLIT.search(query) is not None
                )
                or (
                    shop_keywords is not None
                    and _RE_MULTI_CLAUSE_SPLIT.search(query) is not None
                )
            )

        _kind_steps: list[tuple[Callable[[], bool], str]] = [
            (_query_implies_voucher_task, "voucher"),
            (_query_implies_shop_task, "shop"),
        ]
        for predicate, kind in _kind_steps:
            if predicate():
                return kind
        return "product"

    @staticmethod
    def _pull_keyword_tokens(text: str) -> list[str]:
        text_lower = text.lower()

        def _alpha_slice() -> list[str]:
            return [
                w
                for w in re.findall("\\b[a-zA-Z]{2,}\\b", text_lower)
                if w not in PARSER_LEXICON_SKIP
            ]

        def _with_mixed_appended(base: list[str]) -> list[str]:
            mixed_tokens = re.findall(
                "\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b", text_lower
            )
            out = base[:6]
            for tok in mixed_tokens[:2]:
                if tok not in out:
                    out.append(tok)
            return out

        def _with_hash_tokens(base: list[str]) -> list[str]:
            out = list(base)
            for num_token in re.findall("(\\d+)#", text)[:2]:
                if num_token not in out:
                    out.append(num_token)
            return out

        return _with_hash_tokens(_with_mixed_appended(_alpha_slice()))

    @staticmethod
    def _pull_price_range_text(text: str) -> str | None:

        def _match_min_threshold_prefix() -> str | None:
            price_match = re.search(
                "(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)",
                text,
                re.I,
            )
            return f"{price_match.group(1)}-" if price_match else None

        def _match_peso_bounded_span() -> str | None:
            range_match = re.search(
                "(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)", text, re.I
            )
            return (
                f"{range_match.group(1)}-{range_match.group(2)}"
                if range_match
                else None
            )

        def _match_price_context_pair() -> str | None:
            if not re.search("(?:price|pesos|php|cost)", text, re.I):
                return None
            range_match2 = re.search("(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})", text)
            return (
                f"{range_match2.group(1)}-{range_match2.group(2)}"
                if range_match2
                else None
            )

        for probe in (_match_min_threshold_prefix, _match_peso_bounded_span):
            hit = probe()
            if hit is not None:
                return hit
        return _match_price_context_pair()

    @staticmethod
    def _pull_service_markers(text_lower: str) -> str | None:
        _service_marker_map: dict[str, tuple[str, ...]] = {
            "official": ("lazmall", "official"),
            "freeShipping": ("free shipping", "free delivery"),
            "flashsale": ("lazflash", "flash sale", "flashsale"),
            "COD": ("cash on delivery", "cod"),
        }

        def _matched_service_names() -> list[str]:
            names: list[str] = []
            for svc_name, markers in _service_marker_map.items():
                if any((marker in text_lower for marker in markers)):
                    names.append(svc_name)
            return names

        svc_parts = _matched_service_names()
        return ",".join(svc_parts) if svc_parts else None

    @staticmethod
    def _regex_query_snapshot(query: str) -> dict:
        task_type = RetrievalOps._detect_query_task_kind(query)

        def _budget_clipped_text() -> str:
            product_text = _RE_BUDGET_PHRASE.split(query)[0].strip()
            if not product_text or len(product_text) < 15:
                return query
            return product_text

        def _long_fragments(src: str) -> list[str]:
            parts = [
                p.strip()
                for p in _RE_MULTI_CLAUSE_SPLIT.split(src)
                if p and len(p.strip()) > 10
            ]
            return parts if parts else [query]

        def _filtered_specs(raw_parts: list[dict]) -> list[dict]:
            return [
                s for s in raw_parts if len(s["keywords"].split()) >= 2
            ] or raw_parts

        def _shop_voucher_flag() -> bool:
            return task_type == "shop" or (
                task_type == "voucher" and "same shop" in query.lower()
            )

        clipped = _budget_clipped_text()
        parts = _long_fragments(clipped)
        products = _filtered_specs(
            [ParsingOps._regex_single_spec_parse(p) for p in parts]
        )
        return {
            "task_type": task_type,
            "products": products,
            "is_shop_voucher": _shop_voucher_flag(),
        }

    @staticmethod
    def _llm_query_snapshot(query: str, task_type: str) -> dict:

        class _ParseSnapshotRunner:
            __slots__ = ("query", "task_type", "sys_prompt", "base_model")

            def __init__(self, q: str, kind: str) -> None:
                self.query = q
                self.task_type = kind
                prompt = _TASK_PARSE_PROMPTS.get(kind, LLM_PROMPT_PARSE_PRODUCT)
                prompt = ParsingOps._append_merge_strict_price_range_rules(prompt)
                self.sys_prompt = ParsingOps._append_merge_usecase_parse_rules(prompt)
                self.base_model = _TASK_PARSE_MODELS.get(kind, MODEL_SLUG_VOUCHER_PARSE)

            def _attempt_with_model(
                self, model: str
            ) -> tuple[dict | None, dict | None]:
                result = _inference_proxy.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": model,
                        "temperature": 0,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": self.sys_prompt},
                            {"role": "user", "content": self.query},
                        ],
                    },
                )
                return (
                    ParsingOps._decode_parse_llm_payload(result, self.task_type),
                    result,
                )

            def _finalize_parsed(self, parsed: dict) -> dict:
                for p in parsed.get("products", []):
                    if not p.get("query"):
                        p["query"] = self.query
                ParsingOps._post_parse_scrub_service_tags(
                    parsed.get("products", []), self.query
                )
                ParsingOps._post_parse_normalize_keywords(parsed.get("products", []))
                return parsed

            def _regex_fallback(self) -> dict:
                raw = RetrievalOps._regex_query_snapshot(self.query)
                ParsingOps._post_parse_scrub_service_tags(
                    raw.get("products", []), self.query
                )
                ParsingOps._post_parse_normalize_keywords(raw.get("products", []))
                return raw

            def run(self) -> dict:
                for model in PlanningOps._model_failover_chain(self.base_model):
                    parsed, result = self._attempt_with_model(model)
                    if parsed is not None and ParsingOps._validate_parse_payload(
                        parsed, self.task_type
                    ):
                        return self._finalize_parsed(parsed)
                    msg = (
                        "returned unparseable response"
                        if result and result.get("choices")
                        else "returned no response"
                    )
                return self._regex_fallback()

        return _ParseSnapshotRunner(query, task_type).run()

    @staticmethod
    def _merge_search_hits(result: dict, unique: list[dict], seen: set[str]) -> None:
        for prod in (result or {}).get("result") or []:
            if (pid := str(prod.get("product_id", ""))) and pid not in seen:
                seen.add(pid)
                unique.append(prod)

    @staticmethod
    def _hypothetical_seller_query(spec: dict) -> str | None:
        title = str(spec.get("hypothetical_title") or "").strip()
        if not title:
            return None
        uniq = list(
            dict.fromkeys(
                (
                    w
                    for w in re.findall("\\b\\w+\\b", title.lower())
                    if w not in PARSER_LEXICON_SKIP
                    and w not in SCORING_LEXICON_SKIP
                    and (len(w) > 1)
                    and (not w.isdigit())
                )
            )
        )
        return " ".join(uniq[:10]) if len(uniq) >= 3 else None

    @staticmethod
    def _within_probe_deadline() -> bool:
        return DomainOps._product_flow_elapsed() < PRODUCT_PROBE_BUDGET_SEC

    @staticmethod
    def _run_listing_verification_probe(
        run_ctx,
        spec: dict,
        search_payload: dict,
        best: dict,
        jscore: float,
        unique: list[dict],
        seen: set[str],
    ) -> None:
        hyde_q = RetrievalOps._hypothetical_seller_query(spec)
        if hyde_q and hyde_q != (search_payload.get("q") or "").lower():
            verify_params: dict = {"q": hyde_q, "page": 1}
            if search_payload.get("price"):
                verify_params["price"] = search_payload["price"]
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif search_payload.get("service"):
            verify_params = {k: v for k, v in search_payload.items() if k != "service"}
            verify_params["page"] = 1
            adapt_note = f"dropped the service filter ('{search_payload.get('service')}') to test breadth"
        else:
            q_words = (search_payload.get("q") or "").replace(" only", "").split()
            if len(q_words) > 2:
                verify_params = {"q": " ".join(q_words[:2]), "page": 1}
                if search_payload.get("price"):
                    verify_params["price"] = search_payload["price"]
                adapt_note = f"trimmed keywords from '{search_payload.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
            else:
                verify_params = {**search_payload, "page": 2}
                adapt_note = "advanced to page 2 of the same query (single-token query — no broader trim available)"
        rv = SupportOps._sandbox_tool_invoke("find_product", verify_params)
        RetrievalOps._merge_search_hits(rv, unique, seen)
        adapted_top = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in (rv or {}).get("result", [])[:3]
        ]
        new_count = len((rv or {}).get("result", []))
        think_v = PlanningOps._compose_think_line(
            run_ctx.query,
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
            fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_v, [rv])

    @staticmethod
    def _collect_shop_spec_listings(
        spec: ParsedSpec,
        *,
        max_pages: int = SHOP_SEARCH_MAX_PAGES,
        collect_cap: int = SHOP_COLLECT_CAP,
    ) -> tuple[list[CatalogRow], list]:
        search_calls: list = []
        base_params = RetrievalOps._listing_to_search_params(spec)
        hits: list[CatalogRow] = []
        seen: set[str] = set()

        def _ingest_rows(rows: list, limit: int | None = None) -> None:
            cap = limit if limit is not None else collect_cap
            for row in rows:
                if cap is not None and len(hits) >= cap:
                    break
                product_id = str(row.get("product_id", ""))
                if not product_id or product_id in seen:
                    continue
                hits.append(row)
                seen.add(product_id)

        def _fetch_pages(params: dict) -> None:
            for pg in range(1, max_pages + 1):
                if len(hits) >= collect_cap:
                    break
                response = SupportOps._sandbox_tool_invoke(
                    "find_product", {**params, "page": pg}
                )
                search_calls.append(response)
                _ingest_rows(response.get("result") or [])

        _fetch_pages(base_params)
        if len(hits) < 3:
            relaxed = {k: v for k, v in base_params.items() if k != "service"}
            _fetch_pages(relaxed)
        if len(hits) < 3:
            relaxed = {
                k: v for k, v in base_params.items() if k not in ("service", "price")
            }
            _fetch_pages(relaxed)
        if not hits:
            kw_only = {"q": base_params.get("q", FALLBACK_SEARCH_TERM)}
            _fetch_pages(kw_only)
        return (hits, search_calls)


class PlanningOps:

    @staticmethod
    def _model_failover_chain(model: str) -> list[str]:
        return _ModelChainResolver.failover_chain(model)

    @staticmethod
    def _idle_model_chain_permuter(chain: list[str]) -> list[str]:
        if len(chain) <= 1:
            return list(chain)
        rotated = list(chain[1:]) + [chain[0]]
        return rotated

    @staticmethod
    def _llm_pick_best_listing(
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = MODEL_SLUG_FINAL_FALLBACK,
        *,
        max_candidates: int = 10,
    ) -> dict | None:
        if SupportOps._session_seconds_remaining() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {
            "request": query_text,
            "candidates": [
                SupportOps._pack_scoring_row(
                    p, details.get(str(p.get("product_id", ""))), query_text
                )
                for p in slice_c
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in ScoringOps._judge_model_rotation():
            for attempt in range(1, MODEL_RETRY_LIMIT + 1):
                result = _inference_proxy.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": LLM_PROMPT_ITEM_JUDGE},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    continue
                content = result["choices"][0].get("message", {}).get("content", "")
                parsed = ParsingOps._decode_model_json(content)
                if not isinstance(parsed, dict):
                    continue
                best_pid = str(parsed.get("best_product_id", "") or "").strip()
                reason = str(parsed.get("reason", "")).strip()
                try:
                    rel_score = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                _null_pids = {"", "none", "null", "0", "undefined", "n/a"}
                if best_pid.lower() in _null_pids:
                    continue
                for p in slice_c:
                    if str(p.get("product_id", "")).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get("product_id", "")))
                        SupportOps._anchor_reason_to_listing(
                            chosen, reason, rel_score, p, det, query_text
                        )
                        return chosen
        if slice_c:
            fallback = max(
                slice_c, key=lambda p: ScoringOps._quick_relevance_score(p, query_text)
            )
            fallback = dict(fallback)
            fallback.setdefault("_llm_relevance_score", 0.0)
            fallback.setdefault(
                "_llm_reason",
                "heuristic fallback — LLM did not return a valid product_id",
            )
            return fallback
        return None

    @staticmethod
    def _compose_think_line(
        query: str, context: dict, fallback: str, force: bool = False
    ) -> str:

        class _ThinkLineComposer:
            __slots__ = ("query", "context", "fallback", "force")

            def __init__(self, q: str, ctx: dict, fb: str, f: bool) -> None:
                self.query = q
                self.context = ctx
                self.fallback = fb
                self.force = f

            def emit(self) -> str:
                _ = (self.query, self.context, self.force)
                return self.fallback

        return _ThinkLineComposer(query, context, fallback, force).emit()

    @staticmethod
    def _post_pick_verification(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                lo, hi = ParsingOps._split_price_bounds(str(price_range))
                if price is None:
                    price_note = (
                        f"no price available to compare against range {price_range}"
                    )
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_ok, price_note = (
                            False,
                            f"price {pv} is BELOW lower bound {lo} of range {price_range}",
                        )
                    elif hi is not None and pv > hi:
                        price_ok, price_note = (
                            False,
                            f"price {pv} is ABOVE upper bound {hi} of range {price_range}",
                        )
                    else:
                        price_ok, price_note = (
                            True,
                            f"price {pv} fits inside range {price_range}",
                        )
            except (TypeError, ValueError):
                price_note = f"price {price!r} is not numeric; could not check range {price_range}"
        has_missing = bool(missing)
        price_bad = price_ok is False
        if not has_missing and (not price_bad):
            note = (
                "The selected product looks like a genuine match for the parsed query."
            )
        elif has_missing and price_bad:
            note = f"HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit."
        elif has_missing:
            note = f"HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect."
        else:
            note = "HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option."
        return {
            "query_keywords": kw,
            "keywords_matched": matched,
            "keywords_missing": missing,
            "title_contains_all_keywords": not has_missing,
            "price_ok": price_ok,
            "price_note": price_note,
            "overall_note": note,
        }

    @staticmethod
    def _llm_pick_with_consistency(
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        *,
        only_product_type: bool,
        consistency_enabled: bool | None = None,
    ) -> dict | None:
        if not candidates:
            return None
        use_consistency = (
            MERGE_OPT_PRODUCT_SELF_CONSISTENCY_ELECT
            if consistency_enabled is None
            else consistency_enabled
        )
        cap_slice = candidates[:PRODUCT_SHORTLIST_SIZE]
        first_pick = PlanningOps._llm_pick_best_listing(
            query_text,
            cap_slice,
            details,
            only_product_type=only_product_type,
            max_candidates=PRODUCT_SHORTLIST_SIZE,
        )
        if (
            not first_pick
            or not use_consistency
            or not PRODUCT_USE_SELF_CONSISTENCY
        ):
            return first_pick
        first_pid = str(first_pick.get("product_id", "") or "").strip()
        heur = sorted(
            [
                (
                    str(c.get("product_id", "") or "").strip(),
                    ScoringOps._blended_relevance_score(
                        c,
                        query_text,
                        details.get(str(c.get("product_id", "") or "").strip()),
                        None,
                    ),
                )
                for c in cap_slice
            ],
            key=lambda t: t[1],
            reverse=True,
        )
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= PRODUCT_CONSISTENCY_MARGIN:
            return first_pick
        second_pick = PlanningOps._llm_pick_best_listing(
            query_text,
            list(reversed(cap_slice)),
            details,
            only_product_type=only_product_type,
            max_candidates=PRODUCT_SHORTLIST_SIZE,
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

    @staticmethod
    def _compose_catalog_query(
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
        svc = ParsingOps._canonicalize_service_tag(service)
        if svc:
            p["service"] = svc
        return p

    @staticmethod
    def _assemble_margin_pools(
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
            band = SupportOps._swap_margin_interval(
                sidx,
                n_specs,
                threshold,
                allowed_total,
                minima,
                maxima,
                spec.get("price_range"),
            )
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get("query") or spec.get("keywords") or query
            if shop_id:
                hits, calls = RetrievalOps._pull_shop_band_listings(
                    spec, band[0], band[1], shop_id, limit=20
                )
            else:
                hits, calls = RetrievalOps._pull_band_listings(
                    spec, band[0], band[1], limit=20
                )
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get("product_id", "")) for p in hits if p.get("product_id")]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            scored_raw = ScoringOps._llm_batch_score_listings(
                search_q,
                hits,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row["_llm_relevance_score"] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append(
                {
                    "scored": scored_pairs,
                    "filtered": filtered_pairs,
                    "raw": [dict(x) for x in hits],
                    "band": {"floor": float(band[0]), "ceiling": float(band[1])},
                }
            )
        return (pools, all_calls)

    @staticmethod
    def _pick_best_in_merchant(
        spec: ParsedSpec, shop_id: str, query: str
    ) -> CatalogRow | None:
        products = DomainOps._catalog_search_for_spec(spec, shop_id=shop_id)
        if not products:
            products = DomainOps._catalog_search_for_spec(
                spec, shop_id=shop_id, omit_service_from_api=True
            )
        if not products:
            return None
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = RetrievalOps._batch_fetch_listing_details(pids)
        search_q = spec.get("query") or spec.get("keywords") or query
        best = PlanningOps._llm_pick_best_listing(
            search_q,
            products[:15],
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=MODEL_SLUG_BACKUP,
        )
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _resolve_partial_merchant_coverage(
        specs: list[ParsedSpec],
        spec_scored: list[list[tuple[CatalogRow, float]]],
        shop_coverage: dict[str, dict[int, list[CatalogRow]]],
        query: str,
        n_specs: int,
    ) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {
            str(p.get("product_id", "")): sc
            for scored in spec_scored
            for p, sc in scored
        }

        def _shop_total(cov: dict) -> float:
            return sum(
                (
                    max(
                        (
                            pid_to_score.get(str(p.get("product_id", "")), 0.0)
                            for p in products
                        ),
                        default=0.0,
                    )
                    for products in cov.values()
                )
            )

        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get("product_id", "")) for p in coverage[sidx]}
            best = next(
                (
                    p
                    for p, _ in spec_scored[sidx]
                    if str(p.get("product_id", "")) in shop_pids
                ),
                coverage[sidx][0] if coverage[sidx] else None,
            )
            return str(best.get("product_id", "")) if best else None

        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = PlanningOps._pick_best_in_merchant(
            specs[missing_idx], winner, query
        )
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get("product_id", ""))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        run_ctx = {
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
        return (resolved, run_ctx)

    @staticmethod
    def _choose_anchor_listing(cands: list[CatalogRow]) -> CatalogRow:
        return (
            cands[0]
            if len(cands) == 1
            else min(cands, key=lambda p: p.get("price") or float("inf"))
        )

    @staticmethod
    def _compose_parse_narration_fallback(
        task_type: str,
        run_ctx: "_AgentRunContext",
        keyword_list: list,
        price_list: list,
        service_list: list,
    ) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{run_ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        _next_hint_by_type: dict[str, str] = {
            "shop": " Next: same-shop flow runs per-spec catalog retrieval, `_llm_batch_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.",
            "voucher": " Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].",
            "product": " Next: single-product flow searches, judges, and may broaden before recommending.",
        }
        return base + _next_hint_by_type.get(task_type, "")

    @staticmethod
    def _route_parsed_task(
        run_ctx: "_AgentRunContext", task_type: str, params: dict
    ) -> None:
        products_info = params.get("products", [])

        class _TaskBranchRouter:
            __slots__ = ("run_ctx", "params", "products_info")

            def __init__(
                self, ctx_inner: "_AgentRunContext", params_inner: dict, pinfo: list
            ) -> None:
                self.run_ctx = ctx_inner
                self.params = params_inner
                self.products_info = pinfo

            def shop(self) -> None:
                DomainOps._session_run_shop_task(self.run_ctx, self.params)

            def product(self) -> None:
                DomainOps._session_run_product_task(self.run_ctx, self.params)

            def voucher(self) -> None:
                voucher_block = self.params.get("voucher") or {}
                is_shop_type = (
                    str(voucher_block.get("voucher_type", "")).lower() == "shop"
                )
                is_same_shop = (
                    bool(self.params.get("is_shop_voucher"))
                    or is_shop_type
                    or "same shop" in self.run_ctx.query.lower()
                )
                if is_same_shop and len(self.products_info) > 1:
                    DomainOps._session_run_shop_voucher_task(self.run_ctx, self.params)
                else:
                    DomainOps._session_run_voucher_task(self.run_ctx, self.params)

            def default_product(self) -> None:
                DomainOps._session_run_product_task(self.run_ctx, self.params)

        router = _TaskBranchRouter(run_ctx, params, products_info)
        _branch_by_task: dict[str, Callable[[], None]] = {
            "shop": router.shop,
            "product": router.product,
            "voucher": router.voucher,
        }
        handler = _branch_by_task.get(task_type)
        if handler is not None:
            handler()
        else:
            router.default_product()

    @staticmethod
    def _session_resolve_two_spec_shop(
        run_ctx,
        specs: list[ParsedSpec],
        spec_scored: list[list[tuple[CatalogRow, float]]],
        cand_ids_by_spec: list[list[str]],
        all_cand_ids: list[str],
        voucher_budget: tuple[float, float] | None = None,
    ) -> _MerchantResolutionBundle | None:
        return SupportOps._session_bidir_two_spec(
            run_ctx,
            specs,
            spec_scored,
            cand_ids_by_spec,
            all_cand_ids,
            voucher_budget=voucher_budget,
        )

    @staticmethod
    def _session_resolve_three_spec_shop(
        run_ctx,
        specs: list[ParsedSpec],
        spec_scored: list[list[tuple[CatalogRow, float]]],
        cand_ids_by_spec: list[list[str]],
        all_cand_ids: list[str],
        voucher_budget: tuple[float, float] | None = None,
    ) -> _MerchantResolutionBundle | None:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [
            ScoringOps._dedupe_pairs_by_merchant(spec_scored[i]) for i in range(3)
        ]
        score_maps = [
            {str(p.get("product_id") or "").strip(): float(sc) for p, sc in deduped[i]}
            for i in range(3)
        ]
        ranked = [DomainOps._shop_ids_by_pair_scores(deduped[i], 12) for i in range(3)]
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
            return [
                sid
                for sid in raw
                if DomainOps._spec_listed_in_shop(specs[o1], sid)
                and DomainOps._spec_listed_in_shop(specs[o2], sid)
            ]

        min_targets = [min(TRIPLE_SPEC_MERCHANT_K, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(
                    ranked[sidx]
                ):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if DomainOps._spec_listed_in_shop(specs[sidx], sid):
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
                    if DomainOps._spec_listed_in_shop(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[CatalogRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = DomainOps._cross_shop_pool_with_cap(
                specs[t],
                shops_t,
                total_cap=TRIPLE_SPEC_POOL_CAP,
                per_shop=TRIPLE_SPEC_PER_SHOP_CAP,
            )
            if not pool:
                return None
            sq = specs[t].get("query") or specs[t].get("keywords") or run_ctx.query
            pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            mc = min(TRIPLE_SPEC_POOL_CAP, len(pool))
            pick = PlanningOps._llm_pick_best_listing(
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
                        key=lambda pr: sm.get(
                            str(pr.get("product_id") or "").strip(), 0.0
                        ),
                    )
                )
                pid = str(pick.get("product_id") or "").strip()
                pick["_llm_relevance_score"] = float(sm.get(pid, 0.0))
            picks[t] = pick
            rels[t] = float(pick.get("_llm_relevance_score", 0) or 0)
        if picks[0] is None or picks[1] is None or picks[2] is None:
            return None
        shops_pick = [str(picks[i].get("shop_id") or "").strip() for i in range(3)]

        def _finalize(
            p_out: list[CatalogRow], shop_id: str, note: str, fb: str
        ) -> _MerchantResolutionBundle | None:
            rp = [str(p_out[i].get("product_id") or "").strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = SupportOps._hydrate_listings_with_details(
                [{"product_id": pid} for pid in rp]
            )
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            DomainOps._session_complete_multi_product(run_ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    PlanningOps._post_pick_verification(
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
            think = PlanningOps._compose_think_line(
                run_ctx.query, step_data, fallback=fb
            )
            SupportOps._session_append_dialogue(run_ctx, think, [])
            return _MerchantResolutionBundle(
                shop_id=str(shop_id),
                product_ids=list(rp),
                think=think,
                leader_products=list(leaders),
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f"Three-spec: top {TRIPLE_SPEC_MERCHANT_K} shops/spec, pools≤{TRIPLE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}."
            if voucher_budget is not None:
                note += " Same-shop triple; voucher total/threshold not enforced."
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_llm_pick_best_listing` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                si, sj = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append(
                        (
                            i,
                            j,
                            rels[i] + rels[j],
                            max(rels[i], rels[j]),
                            ScoringOps._two_spec_rank_sum(specs, i, j),
                        )
                    )

        def _pick_fill_third(
            pair_a: int, pair_b: int, pa: CatalogRow, pb: CatalogRow
        ) -> _MerchantResolutionBundle | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get("shop_id") or pb.get("shop_id") or "").strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = DomainOps._listing_numeric_price(pa)
                pr_b = DomainOps._listing_numeric_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = DomainOps._clip_spec_to_budget(specs[k], remaining)
                if iw is None:
                    return None
                lo, hi = iw
                price_str = DomainOps._band_to_api_price_str(lo, hi)
                pool_k = DomainOps._shop_scoped_spec_search(
                    specs[k],
                    sid_win,
                    page=1,
                    limit=TRIPLE_SPEC_PER_SHOP_CAP,
                    price_override=price_str,
                )
                if not pool_k:
                    pool_k = DomainOps._shop_scoped_spec_search(
                        specs[k],
                        sid_win,
                        page=1,
                        limit=TRIPLE_SPEC_PER_SHOP_CAP,
                        omit_service_from_api=True,
                        price_override=price_str,
                    )
                if not pool_k:
                    return None
            else:
                pool_k = DomainOps._cross_shop_pool_with_cap(
                    specs[k],
                    [sid_win],
                    total_cap=TRIPLE_SPEC_PER_SHOP_CAP,
                    per_shop=TRIPLE_SPEC_PER_SHOP_CAP,
                )
                if not pool_k:
                    raw_o = DomainOps._shop_scoped_spec_search(
                        specs[k],
                        sid_win,
                        page=1,
                        limit=TRIPLE_SPEC_PER_SHOP_CAP,
                        omit_service_from_api=True,
                    )
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get("query") or specs[k].get("keywords") or run_ctx.query
            pk_ids = [
                str(p.get("product_id", "")) for p in pool_k if p.get("product_id")
            ]
            detk = RetrievalOps._batch_fetch_listing_details(pk_ids)
            pk = PlanningOps._llm_pick_best_listing(
                sqk,
                pool_k,
                detk,
                only_product_type=bool(specs[k].get("only_product_type", False)),
                max_candidates=min(TRIPLE_SPEC_PER_SHOP_CAP, len(pool_k)),
            )
            smk = score_maps[k]
            if pk is None:
                pk = dict(
                    max(
                        pool_k,
                        key=lambda pr: smk.get(
                            str(pr.get("product_id") or "").strip(), 0.0
                        ),
                    )
                )
                pk["_llm_relevance_score"] = float(
                    smk.get(str(pk.get("product_id") or "").strip(), 0.0)
                )
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = DomainOps._listing_numeric_price(pa)
                pr_b = DomainOps._listing_numeric_price(pb)
                pr_k = DomainOps._listing_numeric_price(pk)
                if pr_a is None or pr_b is None or pr_k is None:
                    return None
                tot = pr_a + pr_b + pr_k
                if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                    return None
            out = [None, None, None]
            out[pair_a] = pa
            out[pair_b] = pb
            out[k] = pk
            note = f"Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum."
            fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
            return _finalize([out[0], out[1], out[2]], sid_win, note, fb)

        if pair_candidates:
            sorted_pairs = sorted(
                pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True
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
                ScoringOps._two_spec_rank_sum(specs, ij[0], ij[1]),
            ),
            reverse=True,
        )
        for bi, bj in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None

    @staticmethod
    def _pick_highest_scored_in_shop(
        shop_id: str,
        sidx: int,
        spec_scored: list[list[tuple[CatalogRow, float]]],
        shop_coverage: dict[str, dict[int, list[CatalogRow]]],
        used_ids: set[str],
    ) -> CatalogRow | None:
        scored_candidates = [
            (prod, sc)
            for prod, sc in spec_scored[sidx]
            if str(prod.get("shop_id", "")) == shop_id
            and str(prod.get("product_id", "")) not in used_ids
        ]
        if scored_candidates:
            scored_candidates.sort(
                key=lambda row: (-float(row[1]), str(row[0].get("product_id", "")))
            )
            return scored_candidates[0][0]
        for prod in shop_coverage.get(shop_id, {}).get(sidx, []):
            pid = str(prod.get("product_id", ""))
            if pid and pid not in used_ids:
                return prod
        return None

    @staticmethod
    def _shop_pick_per_spec_in_store(
        run_ctx,
        shop_id: str,
        sidx: int,
        spec: ParsedSpec,
        spec_scored: list[list[tuple[CatalogRow, float]]],
        scored_pairs_by_spec: list[list[tuple[CatalogRow, float]]],
        shop_coverage: dict[str, dict[int, list[CatalogRow]]],
        used_ids: set[str],
    ) -> CatalogRow | None:
        # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py — Case A per-spec LLM pick + coverage gate
        picked: CatalogRow | None = None
        if MERGE_OPT_SHOP_CASE_A_LLM_PICK:
            pool = [
                p
                for p in (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                if str(p.get("product_id", "")) not in used_ids
            ]
            if pool:
                search_q = spec.get("query") or spec.get("keywords") or run_ctx.query
                pids = [
                    str(p.get("product_id", "")) for p in pool if p.get("product_id")
                ]
                details = RetrievalOps._batch_fetch_listing_details(pids)
                llm_pick = PlanningOps._llm_pick_best_listing(
                    search_q,
                    pool,
                    details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                )
                if llm_pick:
                    picked = llm_pick
                elif MERGE_OPT_SHOP_TASK_HEURISTICS:
                    picked = max(
                        pool,
                        key=lambda p: ScoringOps._merge_shop_task_score(
                            p,
                            search_q,
                            details.get(str(p.get("product_id", ""))),
                            spec,
                        ),
                    )
                else:
                    picked = max(
                        pool,
                        key=lambda p: ScoringOps._blended_relevance_score(
                            p,
                            search_q,
                            details.get(str(p.get("product_id", ""))),
                            spec,
                        ),
                    )
        else:
            picked = PlanningOps._pick_highest_scored_in_shop(
                shop_id, sidx, spec_scored, shop_coverage, used_ids
            )
        if MERGE_OPT_SHOP_COVERAGE_GATE and picked:
            picked = DomainOps._enforce_attribute_coverage_gate(
                spec, picked, scored_pairs_by_spec[sidx]
            )
        return picked


class OutputOps:

    @staticmethod
    def _format_runner_up_line(
        a: dict, query: str, spec: dict | None, *, with_title: bool = True
    ) -> dict:
        entry: dict = {
            "product_id": str(a.get("product_id", "") or ""),
            "price": a.get("price"),
            "heuristic_score": ScoringOps._guarded_heuristic_score(a, query, spec),
        }
        if with_title:
            entry["title"] = (a.get("title") or "")[:80]
        llm_sc = a.get("_llm_relevance_score")
        if llm_sc is not None:
            entry["_llm_relevance_score"] = llm_sc
        return entry

    @staticmethod
    def _within_finalise_deadline() -> bool:
        return DomainOps._product_flow_elapsed() < PRODUCT_FINALISE_BUDGET_SEC

    @staticmethod
    def _session_finalize_recommendation(
        run_ctx, product_ids: list, status: str, think: str = "", llm_reason: str = ""
    ) -> None:
        fmt_ids = SupportOps._comma_join_ids(product_ids)
        rec = SupportOps._sandbox_tool_invoke(
            "recommend_product", {"product_ids": fmt_ids}
        )
        term = SupportOps._sandbox_tool_invoke("terminate", {"status": status})

        def _resolve_think_for_finalize() -> str:
            if think:
                return think
            reason_part = f"{llm_reason} " if llm_reason else ""
            fb = f"I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}."
            narrate_ctx: dict = {
                "recommended_product_ids": fmt_ids,
                "status": status,
                "note": "Finalising recommendation and terminating the session.",
            }
            if llm_reason:
                narrate_ctx["llm_reason"] = llm_reason
            return PlanningOps._compose_think_line(
                run_ctx.query, narrate_ctx, fallback=fb, force=True
            )

        SupportOps._session_append_dialogue(
            run_ctx, _resolve_think_for_finalize(), [rec, term], "Done."
        )

    @staticmethod
    def _session_emit_voucher_pick(
        run_ctx,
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
            SupportOps._rows_to_listing_ids(pool["raw"])
            for pool in pools
            if pool and pool.get("raw")
        ]
        voucher_union = SupportOps._union_listing_ids(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = SupportOps._union_listing_ids(union_inputs)
        empty_specs = [
            i for i in range(n_specs) if pools[i] is None or not pools[i].get("raw")
        ]
        if empty_specs:
            fail_think = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "empty_specs": empty_specs,
                    "empty_spec_keywords": [
                        products[i].get("keywords", "") for i in empty_specs
                    ],
                    "probe_candidate_product_ids": probe_product_ids,
                    "all_candidate_product_ids": all_voucher_candidates,
                    "note": "No search hits in marginal price band n spec price_range for at least one spec.",
                },
                fallback=f"I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.",
            )
            SupportOps._session_append_dialogue(run_ctx, fail_think, search_calls)
            end_fail = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "recommended_product_ids": EMPTY_LISTING_ID,
                    "status": "failure",
                    "all_candidate_product_ids": all_voucher_candidates,
                    "note": "No marginal-band candidates for at least one spec.",
                },
                fallback=f"Marginal-band voucher search produced no usable pool for every spec — cannot seed `_seed_voucher_selection`. Union probe/marginal candidate IDs: {all_voucher_candidates}.",
                force=True,
            )
            OutputOps._session_finalize_recommendation(
                run_ctx, [EMPTY_LISTING_ID], "failure", think=end_fail
            )
            return
        picks_list = DomainOps._seed_voucher_selection(pools)
        if picks_list is None:
            fail_think = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "all_candidate_product_ids": all_voucher_candidates,
                    "note": "Could not form initial picks.",
                },
                fallback=f"Pools existed but `_seed_voucher_selection` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.",
            )
            SupportOps._session_append_dialogue(run_ctx, fail_think, search_calls)
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think=f"Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.",
            )
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum((float(x.get("price", 0) or 0.0) for x in prs))

        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(SWAP_ATTEMPT_CAP):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = SupportOps._attempt_cheaper_swap(
                products, pools, picks_list, VOUCHER_LISTING_SCORE_MIN, SWAP_MIN_SAVINGS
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
        chosen_total_score = sum(
            (float(p.get("_llm_relevance_score", 0) or 0.0) for p in picks_list)
        )
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [str(p.get("product_id", "")) for p in picks_list]
        enriched = SupportOps._hydrate_listings_with_details(
            [
                {
                    "product_id": str(p.get("product_id", "")),
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                }
                for p in picks_list
            ]
        )
        marginal_bands_ctx = [
            pools[i].get("band") if pools[i] else None for i in range(n_specs)
        ]
        done_ctx: dict = {
            "selected_products": enriched,
            "marginal_bands": marginal_bands_ctx,
            "llm_score_floor": VOUCHER_LISTING_SCORE_MIN,
            "swap_price_delta": SWAP_MIN_SAVINGS,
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
        done_think = PlanningOps._compose_think_line(
            run_ctx.query,
            done_ctx,
            fallback=f"Multi-spec voucher (marginal bands): `_assemble_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_llm_batch_score_listings` and kept rows ≥ {VOUCHER_LISTING_SCORE_MIN}. Seed = best survivor per spec; then up to {SWAP_ATTEMPT_CAP} `_attempt_cheaper_swap` moves that shave ≥ {SWAP_MIN_SAVINGS} per swap while staying ≥ the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union≈{all_voucher_candidates}.)",
        )
        SupportOps._session_append_dialogue(run_ctx, done_think, [])
        if not within_window:
            end_soft = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "recommended_product_ids": ",".join(final_pids),
                    "status": "failure",
                    "total_before_discount": round(chosen_total, 2),
                    "within_voucher_window": False,
                    "note": "Cart total outside [threshold, allowed_total] after marginal search and swaps.",
                    "all_candidate_product_ids": all_voucher_candidates,
                },
                fallback=f"After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.",
                force=True,
            )
            OutputOps._session_finalize_recommendation(
                run_ctx, final_pids, "failure", think=end_soft
            )
            return
        OutputOps._session_finalize_recommendation(
            run_ctx, final_pids, "success", think=done_think
        )


class ValidationOps:

    @staticmethod
    def _title_has_exact_token(word: str, title_words: set[str]) -> bool:
        return _HeuristicScoringKernel._TitleTokenMatcher(word, title_words).exact_hit()

    @staticmethod
    def _title_has_fuzzy_token(word: str, title_words: set[str]) -> bool:
        return _HeuristicScoringKernel._TitleTokenMatcher(word, title_words).fuzzy_hit()

    @staticmethod
    def _listing_matches_spec(product: dict, spec: dict) -> bool:
        price_val = product.get("price")
        price_range = spec.get("price_range")
        if isinstance(price_val, (int, float)) and price_range:
            lo, hi = DomainOps._optional_price_bounds(str(price_range))
            pv = float(price_val)
            if (
                lo is not None
                and pv < lo - 1e-09
                or (hi is not None and pv > hi + 1e-09)
            ):
                return False
        spec_svc = spec.get("service")
        if spec_svc:
            required = {s.strip() for s in str(spec_svc).split(",") if s.strip()}
            offered = (
                set(product.get("service") or [])
                if isinstance(product.get("service"), list)
                else set()
            )
            if not required.issubset(offered):
                return False
        return True

    @staticmethod
    def _listing_has_service_tags(
        product: CatalogRow, service_spec: str | None
    ) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(",") if s.strip()}
        if not required:
            return True
        offered = (
            set(product.get("service") or [])
            if isinstance(product.get("service"), list)
            else set()
        )
        return required.issubset(offered)

    @staticmethod
    def _salvage_problem_envelope(problem_data: Any) -> dict:
        # ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — _EmptyProblemDataProcessor
        _REGEX_HINT_KEYS = (
            "quoted_literals",
            "number_unit_tokens",
            "size_labels",
            "color_words",
            "service_tags",
        )

        def _has_query(d: dict) -> bool:
            q = d.get("query")
            return isinstance(q, str) and bool(q.strip())

        def _clean_token_list(value: Any) -> list:
            if not isinstance(value, (list, tuple, set)):
                return []
            return SupportOps._nonempty_unique_ids(list(value))

        def _clean_regex_hints(hints: Any) -> dict:
            if not isinstance(hints, dict):
                return {}
            cleaned: dict = {}
            for key in _REGEX_HINT_KEYS:
                tokens = _clean_token_list(hints.get(key))
                if tokens:
                    cleaned[key] = tokens
            return cleaned

        def _normalize_query(text: Any) -> str:
            collapsed = re.sub(r"\s+", " ", str(text or "")).strip()
            trimmed = collapsed[:512]
            return trimmed or FALLBACK_SEARCH_TERM

        def _resolve_query() -> str:
            if isinstance(problem_data, str) and problem_data.strip():
                return _normalize_query(problem_data)
            env_q = getenv("ORO_DEFAULT_QUERY", "").strip()
            if env_q:
                return _normalize_query(env_q)
            return _normalize_query(FALLBACK_SEARCH_TERM)

        def _salvage_fields() -> dict:
            out: dict = {}
            if not isinstance(problem_data, dict):
                return out
            hints = _clean_regex_hints(problem_data.get("regex_hints"))
            if hints:
                out["regex_hints"] = hints
            seen = _clean_token_list(problem_data.get("catalog_attribute_keys_seen"))
            if seen:
                out["catalog_attribute_keys_seen"] = seen
            return out

        if problem_data is None or not problem_data:
            payload = {"query": _resolve_query(), **_salvage_fields(), "_synthesized": True}
            return payload
        if not isinstance(problem_data, dict):
            return {"query": _normalize_query(problem_data), "_synthesized": True}
        if _has_query(problem_data):
            return problem_data
        return {"query": _resolve_query(), **_salvage_fields(), "_synthesized": True}

    @staticmethod
    def _normalize_problem_envelope(problem_data: Any) -> dict:
        if MERGE_OPT_PROBLEM_ENVELOPE_SALVAGE:
            # ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py
            problem_data = ValidationOps._salvage_problem_envelope(problem_data)
        # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py
        if not MERGE_OPT_STRICT_PROBLEM_ENVELOPE:
            return problem_data if isinstance(problem_data, dict) else {"query": ""}
        if not isinstance(problem_data, dict):
            return {"query": str(problem_data or "")}
        out = dict(problem_data)
        raw_query = out.get("query", "")
        if not isinstance(raw_query, str):
            out["query"] = str(raw_query)
        return out


class TelemetryOps:

    @staticmethod
    def _unused_trace_skip_encoder(skip_code: int) -> str:
        labels: dict[int, str] = {
            TRACE_SKIP_MERCHANT_ID: "merchant",
            TRACE_SKIP_OTHER_SPEC_MISS: "other_spec",
            TRACE_SKIP_ANCHOR_PRICE: "anchor_price",
            TRACE_SKIP_VOUCHER_BAND: "voucher_band",
            TRACE_SKIP_VOUCHER_PRICE: "voucher_price",
        }
        return labels.get(skip_code, "unknown")

    @staticmethod
    def _orphan_trace_event_compress(
        events: list[dict], *, max_rows: int = 32
    ) -> list[dict]:
        if not events or max_rows <= 0:
            return []
        trimmed = events[-max_rows:]
        out: list[dict] = []
        for ev in trimmed:
            if not isinstance(ev, dict):
                continue
            out.append(
                {
                    "path": ev.get("path"),
                    "duration_ms": ev.get("duration_ms"),
                    "status_code": ev.get("status_code"),
                }
            )
        return out

    @staticmethod
    def _vacant_trace_ring_compactor(
        events: list[dict], *, window: int = 16
    ) -> list[dict]:
        if not events or window <= 0:
            return []
        ring = events[-window:]
        compacted: list[dict] = []
        for ev in ring:
            if not isinstance(ev, dict):
                continue
            compacted.append(
                {
                    "kind": ev.get("kind"),
                    "path": ev.get("path"),
                    "duration_ms": ev.get("duration_ms"),
                }
            )
        return compacted

    @staticmethod
    def _compact_trace_rows(items: list) -> list:

        class _TraceRowCompactor:
            __slots__ = ("items",)

            def __init__(self, rows: list) -> None:
                self.items = rows

            def compact(self) -> list:
                out: list[dict] = []
                for item in self.items[:TRACE_ROW_CAP]:
                    if not isinstance(item, dict):
                        continue
                    out.append(
                        {
                            "pid": str(item.get("product_id", "")),
                            "p": item.get("price"),
                            "s": str(item.get("shop_id", "")),
                        }
                    )
                return out

        return _TraceRowCompactor(items).compact()

    @staticmethod
    def _compact_tool_trace(tool_call: dict) -> dict:

        class _ToolTraceCompactor:
            __slots__ = ("call",)

            def __init__(self, call: dict) -> None:
                self.call = call

            def compact(self) -> dict:
                if (
                    not isinstance(self.call, dict)
                    or self.call.get("name") != "find_product"
                ):
                    return self.call
                inner = self.call.get("result")
                if isinstance(inner, dict) and isinstance(inner.get("result"), list):
                    return {
                        **self.call,
                        "result": {
                            **inner,
                            "result": TelemetryOps._compact_trace_rows(inner["result"]),
                        },
                    }
                if isinstance(inner, list):
                    return {
                        **self.call,
                        "result": TelemetryOps._compact_trace_rows(inner),
                    }
                return self.call

        return _ToolTraceCompactor(tool_call).compact()


class DomainOps:

    @staticmethod
    def _legacy_shop_title_density_rank(
        shop_coverage: dict[str, dict[int, list[CatalogRow]]], query_text: str
    ) -> list[tuple[str, float]]:
        ranked: list[tuple[str, float]] = []
        tokens = RetrievalOps._query_word_tokens(query_text)
        for sid, per_spec in shop_coverage.items():
            acc = 0.0
            count = 0
            for rows in per_spec.values():
                for row in rows:
                    title = str(row.get("title", ""))
                    tw = set(title.lower().split())
                    acc += ScoringOps._title_overlap_score(tokens, tw, title)
                    count += 1
            ranked.append((sid, acc / max(1, count)))
        return sorted(ranked, key=lambda kv: (-kv[1], kv[0]))

    @staticmethod
    def _spectral_shop_coherence_rank(
        shop_rows: dict[str, list[CatalogRow]], query_text: str
    ) -> list[tuple[str, float]]:
        if not shop_rows:
            return []
        tokens = set(RetrievalOps._query_word_tokens(query_text))
        scored: list[tuple[str, float]] = []
        for sid, rows in shop_rows.items():
            overlap = 0.0
            for row in rows:
                title = str(row.get("title", "")).lower()
                overlap += len(tokens & set(title.split()))
            scored.append((sid, overlap / max(1, len(rows))))
        return sorted(scored, key=lambda kv: (-kv[1], kv[0]))

    @staticmethod
    def _throttled_catalog_fetch(path: str, params: dict | None = None):

        def _after_limit() -> Any:
            result = _catalog_proxy.get(path, params)
            # ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — _execute_find_product_with_service_fallback
            if (
                MERGE_OPT_CATALOG_SEARCH_SERVICE_FALLBACK
                and path == CATALOG_SEARCH_ROUTE
                and not result
                and isinstance(params, dict)
                and params.get("service")
            ):
                retry = dict(params)
                retry.pop("service", None)
                result = _catalog_proxy.get(path, retry) or []
            return result

        _throttle_gate_acquire()
        return _after_limit()

    @staticmethod
    def _optional_price_bounds(
        price_range: str | None,
    ) -> tuple[float | None, float | None]:
        return _PriceBoundsFacade.optional_bounds(price_range)

    @staticmethod
    def _scrub_catalog_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get("products") or []
        cleaned_products = [
            SupportOps._scrub_parsed_line(p)
            for p in raw_products
            if isinstance(p, dict)
        ]
        if cleaned_products:
            out["products"] = cleaned_products
        return out

    @staticmethod
    def _deprecated_price_band_midpoint(price_range: str | None) -> float | None:
        lo, hi = DomainOps._optional_price_bounds(price_range)
        if lo is None and hi is None:
            return None
        if lo is None:
            return hi
        if hi is None:
            return lo
        return (float(lo) + float(hi)) / 2.0

    @staticmethod
    def _ghost_sku_variant_union(sku_raw: Any) -> dict[str, list[str]]:
        merged: dict[str, list[str]] = {}
        for row in ParsingOps._flatten_sku_variants(sku_raw):
            name = str(row.get("name", ""))
            vals = row.get("values") or []
            bucket = merged.setdefault(name, [])
            for v in vals:
                sv = str(v)
                if sv not in bucket:
                    bucket.append(sv)
        return merged

    @staticmethod
    def _attribute_overlap_score(query_words: list[str], detail: dict) -> float:
        return _HeuristicScoringKernel.attribute_overlap_score(query_words, detail)

    @staticmethod
    def _product_task_final_judge(
        query_text: str, pool: list[dict], spec: dict
    ) -> dict | None:
        if not pool:
            return None
        ranked, details = ScoringOps._rank_judge_shortlist(
            pool, query_text, spec, PRODUCT_SHORTLIST_SIZE
        )
        heur_best = max(
            ranked,
            key=lambda p: ScoringOps._blended_relevance_score(
                p, query_text, details.get(str(p.get("product_id", "") or "")), spec
            ),
        )
        chosen = PlanningOps._llm_pick_with_consistency(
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
        if jscore < WEAK_JUDGE_THRESHOLD:
            return heur_best
        return chosen

    @staticmethod
    def _execute_catalog_query(params: dict[str, Any]) -> list[CatalogRow]:
        return _catalog_proxy.get("/search/find_product", params) or []

    @staticmethod
    def _spec_price_filter(
        spec: ParsedSpec, *, include_price: bool, price_override: str | None = None
    ) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get("price") or spec.get("price_range") if include_price else None

    @staticmethod
    def _catalog_search_for_spec(
        spec: ParsedSpec,
        *,
        shop_id: str | None = None,
        include_price: bool = True,
        omit_service_from_api: bool = False,
    ) -> list[CatalogRow]:
        price_filter = DomainOps._spec_price_filter(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get("service")
        q = SupportOps._spec_keyword_string(spec)
        rows: list[CatalogRow] = []
        seen: set[str] = set()
        for pg in (1, 2, 3):
            batch = (
                DomainOps._execute_catalog_query(
                    PlanningOps._compose_catalog_query(
                        q,
                        page=pg,
                        shop_id=shop_id,
                        price=price_filter,
                        service=service_filter,
                    )
                )
                or []
            )
            for row in batch:
                pid = str(row.get("product_id", ""))
                if pid and pid not in seen:
                    rows.append(row)
                    seen.add(pid)
        if not rows and (price_filter or service_filter):
            for pg in (1, 2, 3):
                batch = (
                    DomainOps._execute_catalog_query(
                        PlanningOps._compose_catalog_query(
                            q, page=pg, shop_id=shop_id, price=None, service=None
                        )
                    )
                    or []
                )
                for row in batch:
                    pid = str(row.get("product_id", ""))
                    if pid and pid not in seen:
                        rows.append(row)
                        seen.add(pid)
        return rows

    @staticmethod
    def _shop_scoped_spec_search(
        spec: ParsedSpec,
        shop_id: str,
        *,
        page: int = 1,
        limit: int = 10,
        omit_service_from_api: bool = False,
        price_override: str | None = None,
    ) -> list[CatalogRow]:
        search_params = PlanningOps._compose_catalog_query(
            SupportOps._spec_keyword_string(spec),
            page=page,
            shop_id=str(shop_id),
            price=DomainOps._spec_price_filter(
                spec, include_price=True, price_override=price_override
            ),
            service=None if omit_service_from_api else spec.get("service"),
        )
        batch = DomainOps._execute_catalog_query(search_params)
        deduped = ScoringOps._dedupe_by_listing_id(batch or [])
        return deduped[:limit]

    @staticmethod
    def _shop_ids_by_pair_scores(
        spec_pairs: list[tuple[CatalogRow, float]], max_shops: int
    ) -> list[str]:
        return DomainOps._top_k_shop_ids(spec_pairs, max_shops)

    @staticmethod
    def _top_k_shop_ids(
        spec_pairs: list[tuple[CatalogRow, float]], k: int
    ) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get("shop_id") or "").strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
        return [
            sid
            for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
        ][: max(0, int(k))]

    @staticmethod
    def _spec_listed_in_shop(spec: ParsedSpec, shop_id: str) -> bool:

        class _ShopListingProbe:
            __slots__ = ("spec", "shop_id")

            def __init__(self, spec_inner: ParsedSpec, sid: str) -> None:
                self.spec = spec_inner
                self.shop_id = sid

            def _probe_once(self, omit_service: bool) -> bool:
                hits = DomainOps._shop_scoped_spec_search(
                    self.spec,
                    self.shop_id,
                    page=1,
                    limit=1,
                    omit_service_from_api=omit_service,
                )
                return bool(hits)

            def listed(self) -> bool:
                for omit in (False, True):
                    if self._probe_once(omit):
                        return True
                return False

        return _ShopListingProbe(spec, shop_id).listed()

    @staticmethod
    def _cross_shop_pool_with_cap(
        spec: ParsedSpec, shop_ids: list[str], *, total_cap: int, per_shop: int
    ) -> list[CatalogRow]:

        class _CrossShopPoolBuilder:
            __slots__ = (
                "spec",
                "shop_ids",
                "total_cap",
                "per_shop",
                "seen_ids",
                "pool",
            )

            def __init__(
                self, spec_inner: ParsedSpec, shops: list[str], cap: int, per: int
            ) -> None:
                self.spec = spec_inner
                self.shop_ids = shops
                self.total_cap = cap
                self.per_shop = per
                self.seen_ids: set[str] = set()
                self.pool: list[CatalogRow] = []

            def _fetch_shop_batch(self, sid: str, limit: int) -> list[CatalogRow]:
                batch = DomainOps._shop_scoped_spec_search(
                    self.spec, sid, page=1, limit=limit
                )
                if not batch:
                    batch = DomainOps._shop_scoped_spec_search(
                        self.spec, sid, page=1, limit=limit, omit_service_from_api=True
                    )
                return batch or []

            def _ingest_row(self, row: CatalogRow) -> bool:
                pid = str(row.get("product_id") or "").strip()
                if not pid or pid in self.seen_ids:
                    return False
                self.seen_ids.add(pid)
                self.pool.append(row)
                return len(self.pool) >= self.total_cap

            def build(self) -> list[CatalogRow]:
                for sid in self.shop_ids:
                    remaining = max(0, self.total_cap - len(self.pool))
                    limit = min(self.per_shop, remaining)
                    if limit <= 0:
                        break
                    for row in self._fetch_shop_batch(sid, limit):
                        if self._ingest_row(row):
                            return self.pool
                return self.pool

        if not shop_ids or total_cap <= 0:
            return []
        return _CrossShopPoolBuilder(spec, shop_ids, total_cap, per_shop).build()

    @staticmethod
    def _phantom_shop_intersection_ids(pools: list[list[CatalogRow]]) -> list[str]:
        if not pools:
            return []
        common: set[str] | None = None
        for rows in pools:
            sids = {str(r.get("shop_id", "")) for r in rows if r.get("shop_id")}
            common = sids if common is None else common & sids
        return sorted(common or [])

    @staticmethod
    def _leading_shops_two_spec(
        spec_pairs: list[tuple[CatalogRow, float]], k: int
    ) -> list[str]:
        return DomainOps._top_k_shop_ids(spec_pairs, k)

    @staticmethod
    def _multi_spec_shop_pool(
        spec: ParsedSpec, shop_ids: list[str], cap: int
    ) -> list[CatalogRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[CatalogRow] = []
        for sid in shop_ids:
            batch = DomainOps._shop_scoped_spec_search(
                spec, sid, page=1, limit=per_shop
            )
            if not batch:
                batch = DomainOps._shop_scoped_spec_search(
                    spec, sid, page=1, limit=per_shop, omit_service_from_api=True
                )
            for row in batch or []:
                pid = str(row.get("product_id") or "").strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    @staticmethod
    def _voucher_spend_cap(voucher: dict) -> float | None:

        class _VoucherCeilingCalculator:
            __slots__ = ("dtype", "dval", "min_req", "dcap", "budget")

            def __init__(self, raw: dict) -> None:
                self.dtype = raw.get("discount_type", "percentage")
                self.dval = float(raw.get("discount_value", 0))
                self.min_req = float(raw.get("threshold", 0))
                self.dcap = float(raw.get("cap", 0))
                self.budget = float(raw.get("budget", 0))

            def _clamp(self, ceiling: float) -> float:
                return self.min_req if ceiling <= self.min_req else ceiling

            def _fixed_ceiling(self) -> float:
                return self._clamp(self.budget + self.dval)

            def _percentage_ceiling(self) -> float | None:
                rate = self.dval / 100.0 if self.dval > 1 else self.dval
                if rate <= 0 or rate >= 1:
                    return None
                if self.dcap > 0 and self.budget / (1 - rate) > self.budget + self.dcap:
                    ceiling = self.budget + self.dcap
                else:
                    ceiling = self.budget / (1 - rate)
                return self._clamp(ceiling)

            def compute(self) -> float | None:
                dispatch: dict[str, Callable[[], float | None]] = {
                    "fixed": self._fixed_ceiling,
                    "percentage": self._percentage_ceiling,
                }
                handler = dispatch.get(self.dtype, self._percentage_ceiling)
                return handler()

        return _VoucherCeilingCalculator(voucher).compute()

    @staticmethod
    def _mirror_voucher_band_solver(
        voucher: dict, *, steps: int = 8
    ) -> list[tuple[float, float]]:
        cap = DomainOps._voucher_spend_cap(voucher)
        if cap is None or steps <= 0:
            return []
        threshold = float(voucher.get("threshold", 0))
        span = max(0.0, cap - threshold)
        if span <= 0:
            return [(threshold, cap)]
        step = span / steps
        return [
            (threshold + i * step, threshold + (i + 1) * step) for i in range(steps)
        ]

    @staticmethod
    def _listing_numeric_price(product: CatalogRow) -> float | None:
        try:
            v = product.get("price")
            if v is None:
                return None
            x = float(v)
            if x != x or x < 0:
                return None
            return x
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _voucher_complement_band(
        other_spec: ParsedSpec,
        anchor_price: float,
        threshold: float,
        allowed_total: float,
    ) -> tuple[float, float] | None:
        v_lo, v_hi = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        orig_lo, orig_hi = DomainOps._optional_price_bounds(
            other_spec.get("price_range")
        )
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _clip_spec_to_budget(
        spec: ParsedSpec, cap_hi: float
    ) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = DomainOps._optional_price_bounds(spec.get("price_range"))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _band_to_api_price_str(lo: float, hi: float) -> str:
        return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"

    @staticmethod
    def _listings_in_price_band(
        hits: list[CatalogRow], lo: float, hi: float
    ) -> list[CatalogRow]:
        return [
            p
            for p in hits
            if (pr := DomainOps._listing_numeric_price(p)) is not None
            and lo - 1e-09 <= pr <= hi + 1e-09
        ]

    @staticmethod
    def _clamp_price_interval(
        floor: float, ceiling: float, price_range: str | None
    ) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = DomainOps._optional_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def _scan_price_band_edges(
        products: list, allowed_total: float
    ) -> tuple[list[float], list[float], list]:
        return SupportOps._scan_band_edges_core(products, allowed_total, shop_id=None)

    @staticmethod
    def _scan_shop_band_edges(
        products: list, allowed_total: float, shop_id: str
    ) -> tuple[list[float], list[float], list]:
        return SupportOps._scan_band_edges_core(
            products, allowed_total, shop_id=shop_id
        )

    @staticmethod
    def _product_price_envelope(
        primary: dict,
    ) -> tuple[tuple[float, float] | None, list]:
        minima, maxima, probe_calls = SupportOps._scan_band_edges_core(
            [primary], _PRODUCT_PROBE_PRICE_CAP, shop_id=None
        )
        mn = float(minima[0]) if minima else 0.0
        mx = float(maxima[0]) if maxima else mn
        if mx < mn:
            mn, mx = (mx, mn)
        band = DomainOps._clamp_price_interval(mn, mx, primary.get("price_range"))
        if band is not None:
            fl, ci = band
            return (band, probe_calls)
        if mx > mn:
            return ((mn, mx), probe_calls)
        po_lo, po_hi = DomainOps._optional_price_bounds(primary.get("price_range"))
        if po_lo is not None or po_hi is not None:
            lo = float(po_lo or 0.0)
            hi = float(po_hi or max(lo, _PRODUCT_PROBE_PRICE_CAP))
            if hi >= lo - 1e-09:
                return ((lo, hi), probe_calls)

    @staticmethod
    def _seed_voucher_selection(pools: list[dict | None]) -> list[dict] | None:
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

    @staticmethod
    def _merge_voucher_strategies_active() -> bool:
        return any(
            (
                MERGE_OPT_VOUCHER_COMBO_MATRIX,
                MERGE_OPT_VOUCHER_SWAP_REFINE,
                MERGE_OPT_VOUCHER_BUDGET_FILL,
                MERGE_OPT_VOUCHER_PRICE_WIDEN,
                MERGE_OPT_VOUCHER_EXTENDED_PAGES,
            )
        )

    @staticmethod
    def _merge_local_voucher_math(prices: list[float], voucher: dict) -> dict:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py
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

    @staticmethod
    def _merge_voucher_within_local(calc: dict) -> bool:
        return bool(calc.get("applied")) and bool(calc.get("within_budget"))

    @staticmethod
    def _merge_voucher_confirmed_by_tool(prices_csv: str, voucher: dict) -> bool:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py
        r = SupportOps._sandbox_tool_invoke(
            "calculate_voucher",
            {
                "product_prices": prices_csv,
                "voucher_type": voucher.get("discount_type", "percentage"),
                "discount_value": float(voucher.get("discount_value", 0) or 0),
                "threshold": float(voucher.get("threshold", 0) or 0),
                "budget": float(voucher.get("budget", 0) or 0),
                "cap": float(voucher.get("cap", 0) or 0),
            },
        )
        try:
            result = r.get("result", r) if isinstance(r, dict) else {}
            if not isinstance(result, dict):
                return False
            return bool(result.get("voucher_applied")) and bool(
                result.get("within_budget")
            )
        except (AttributeError, KeyError, TypeError):
            return False

    @staticmethod
    def _merge_voucher_collect_pools(
        run_ctx, products: list[dict], allowed_total: float
    ) -> tuple[list[list[CatalogRow]], list]:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_run_voucher_core pool collect
        n = len(products)
        voucher_ceiling_int = int(allowed_total) if allowed_total > 0 else None
        if MERGE_OPT_VOUCHER_EXTENDED_PAGES:
            if n <= 2:
                default_pages, sort_variants = (4, [None, "pricedesc", "priceasc"])
            elif n == 3:
                default_pages, sort_variants = (3, [None, "pricedesc"])
            else:
                default_pages, sort_variants = (2, [None])
        else:
            default_pages, sort_variants = (2, [None])
        all_pools: list[list[CatalogRow]] = []
        search_calls: list = []

        def _gather_for_spec(spec: dict) -> tuple[list[CatalogRow], list]:
            sp = RetrievalOps._listing_to_search_params(spec, include_price=False)
            if voucher_ceiling_int is not None and "price" not in sp:
                sp["price"] = f"0-{voucher_ceiling_int}"
            found: list[CatalogRow] = []
            calls: list = []
            seen: set[str] = set()
            for sort_opt in sort_variants:
                pages = default_pages if sort_opt is None else 1
                for pg in range(1, pages + 1):
                    sp_call = {**sp, "page": pg}
                    if sort_opt:
                        sp_call["sort"] = sort_opt
                    r = SupportOps._sandbox_tool_invoke("find_product", sp_call)
                    calls.append(r)
                    for row in r.get("result") or []:
                        pid = str(row.get("product_id", ""))
                        if pid and pid not in seen:
                            seen.add(pid)
                            found.append(row)
            has_filter = bool(spec.get("service") or spec.get("price_range"))
            if (
                MERGE_OPT_VOUCHER_PRICE_WIDEN
                and has_filter
                and n <= 2
            ):
                sp_relaxed = dict(sp)
                sp_relaxed.pop("service", None)
                widened = ParsingOps._widen_price_range(
                    spec.get("price_range") or sp.get("price"),
                    MERGE_VOUCHER_PRICE_WIDEN_RATIO,
                )
                if widened:
                    sp_relaxed["price"] = widened
                elif "price" in sp_relaxed:
                    sp_relaxed.pop("price", None)
                rr = SupportOps._sandbox_tool_invoke(
                    "find_product", {**sp_relaxed, "page": 1}
                )
                calls.append(rr)
                for row in rr.get("result") or []:
                    pid = str(row.get("product_id", ""))
                    if pid and pid not in seen:
                        seen.add(pid)
                        found.append(row)
            return found, calls

        for spec in products:
            pool, calls = _gather_for_spec(spec)
            all_pools.append(pool)
            search_calls.extend(calls)
        return all_pools, search_calls

    @staticmethod
    def _merge_finalize_voucher_success(
        run_ctx,
        leaders: list[CatalogRow],
        pids: list[str],
        pools: list[list[CatalogRow]],
        products: list[dict],
        voucher: dict,
        calc_total: float,
        fb: str,
        extra_ctx: dict | None = None,
    ) -> None:
        n_specs = len(products)
        leaders_by_spec: list = [None] * n_specs
        pools_by_spec: list = [[] for _ in range(n_specs)]
        for i in range(min(n_specs, len(leaders))):
            leaders_by_spec[i] = leaders[i]
            pools_by_spec[i] = pools[i] if i < len(pools) else []
        DomainOps._session_complete_multi_product(
            run_ctx, leaders_by_spec, pools_by_spec, products
        )
        enriched = SupportOps._hydrate_listings_with_details(
            [{"product_id": pid} for pid in pids]
        )
        cc = None
        if len(products) == len(enriched):
            cc = [
                PlanningOps._post_pick_verification(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(products, enriched)
            ]
        ctx_done: dict = {
            "selected_products": enriched,
            "total_before_discount": round(calc_total, 2),
            "budget_constraint": voucher,
        }
        if extra_ctx:
            ctx_done.update(extra_ctx)
        if cc is not None:
            ctx_done["constraint_checks"] = cc
        think = PlanningOps._compose_think_line(run_ctx.query, ctx_done, fallback=fb)
        SupportOps._session_append_dialogue(run_ctx, think, [])
        OutputOps._session_finalize_recommendation(run_ctx, pids, "success")

    @staticmethod
    def _merge_try_voucher_combo_matrix(
        run_ctx,
        pools: list[list[CatalogRow]],
        products: list[dict],
        voucher: dict,
    ) -> bool:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_try_voucher_combo_matrix
        n = len(products)
        if not (n <= 3 and len(pools) == n and all(pools)):
            return False
        k_per = MERGE_VOUCHER_COMBO_K_PER_SPEC
        max_combos = MERGE_VOUCHER_COMBO_MAX_COMBOS
        ranked_per_spec: list[list[tuple[CatalogRow, float]]] = []
        for i, spec_list in enumerate(pools):
            kw = products[i].get("keywords") or products[i].get("query") or run_ctx.query
            scored = sorted(
                (
                    (p, ScoringOps._quick_relevance_score(p, str(kw)))
                    for p in spec_list
                    if p.get("price") is not None
                ),
                key=lambda x: -x[1],
            )
            if not scored:
                return False
            ranked_per_spec.append(scored[:k_per])
        feasible: list[tuple[float, list[CatalogRow], dict]] = []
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
            if any((pr <= 0 for pr in prices)):
                continue
            calc = DomainOps._merge_local_voucher_math(prices, voucher)
            if not DomainOps._merge_voucher_within_local(calc):
                continue
            rel_sum = sum((c[1] for c in combo))
            feasible.append((rel_sum, selection, calc))
        if not feasible:
            return False
        budget = float(voucher.get("budget") or 0)
        target = budget * 0.9 if budget > 0 else 0.0
        if target > 0:
            feasible.sort(key=lambda x: (-x[0], abs(x[2]["total_after"] - target)))
        else:
            feasible.sort(key=lambda x: (-x[0], x[2]["total_after"]))
        _rel, selection, calc = feasible[0]
        pids = [str(p.get("product_id", "")) for p in selection]
        DomainOps._merge_finalize_voucher_success(
            run_ctx,
            selection,
            pids,
            pools,
            products,
            voucher,
            calc["total"],
            fb=(
                f"Combinatorial voucher pick: total_before={calc['total']:.2f} "
                f"(threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} "
                f"(budget={voucher.get('budget')}). Recommending: {pids}."
            ),
        )
        return True

    @staticmethod
    def _merge_try_voucher_direct_pick(
        run_ctx,
        pools: list[list[CatalogRow]],
        products: list[dict],
        voucher: dict,
    ) -> tuple[bool, list[list[CatalogRow]]]:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_try_voucher_direct_pick
        n = len(products)
        if not (len(pools) == n and all(pools)):
            return (False, pools)

        def _pick_for_spec(pool: list[CatalogRow], spec: dict) -> CatalogRow:
            if len(pool) <= 1:
                return pool[0]
            probe = pool[:3]
            pids_probe = [str(c.get("product_id", "") or "") for c in probe]
            details_probe = RetrievalOps._batch_fetch_listing_details(pids_probe)
            search_q = spec.get("keywords") or spec.get("query") or run_ctx.query
            sc_list: list[tuple[CatalogRow, float]] = []
            for c in probe:
                pid = str(c.get("product_id", "") or "")
                sc_list.append(
                    (
                        c,
                        ScoringOps._quick_relevance_score(
                            c, search_q, details_probe.get(pid)
                        ),
                    )
                )
            sc_list.sort(key=lambda x: x[1], reverse=True)
            top = sc_list[0][1]
            runner = sc_list[1][1] if len(sc_list) > 1 else float("-inf")
            if top >= MERGE_VOUCHER_SKIP_LLM_SCORE and top >= runner + MERGE_VOUCHER_SKIP_LLM_GAP:
                return pool[0]
            cap = min(len(pool), MERGE_VOUCHER_DIRECT_PICK_CAP)
            all_pids = [
                str(c.get("product_id", "") or "") for c in pool[:cap] if c.get("product_id")
            ]
            details = RetrievalOps._batch_fetch_listing_details(all_pids)
            picked = PlanningOps._llm_pick_best_listing(
                search_q,
                pool[:cap],
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            return picked if picked is not None else pool[0]

        judged = [_pick_for_spec(pool, products[i]) for i, pool in enumerate(pools)]
        prices_csv = ",".join((str(j.get("price", 0)) for j in judged))
        pids = [str(j.get("product_id", "") or "") for j in judged]
        unique = len(set(pids)) == len(pids)
        if unique and DomainOps._merge_voucher_confirmed_by_tool(prices_csv, voucher):
            calc = DomainOps._merge_local_voucher_math(
                [float(j.get("price", 0) or 0) for j in judged], voucher
            )
            DomainOps._merge_finalize_voucher_success(
                run_ctx,
                judged,
                pids,
                pools,
                products,
                voucher,
                calc["total"],
                fb=f"LLM-judged candidates fit budget. Recommending {pids}.",
            )
            return (True, pools)
        merged: list[list[CatalogRow]] = []
        for orig, pick in zip(pools, judged):
            jpid = str(pick.get("product_id", "") or "")
            rest = [c for c in orig if str(c.get("product_id", "") or "") != jpid]
            merged.append([pick] + rest if jpid else list(orig))
        return (False, merged)

    @staticmethod
    def _merge_try_voucher_swap_refine(
        run_ctx,
        pools: list[list[CatalogRow]],
        products: list[dict],
        voucher: dict,
    ) -> bool:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_try_voucher_swap_refine
        n = len(products)
        if not (len(pools) == n and all(pools)):
            return False

        def _try_swap_slot(i: int) -> bool:
            trial = [list(pool) for pool in pools]
            search_q = (
                products[i].get("keywords") or run_ctx.query
                if n > 1
                else run_ctx.query
            )
            ranked = sorted(
                trial[i],
                key=lambda p: (
                    -ScoringOps._quick_relevance_score(p, search_q),
                    float(p.get("price", 0) or 0),
                ),
            )[:10]
            pids_r = [str(p.get("product_id", "") or "") for p in ranked]
            details = RetrievalOps._batch_fetch_listing_details(pids_r)
            picked = (
                max(
                    ranked,
                    key=lambda p: ScoringOps._quick_relevance_score(
                        p,
                        search_q,
                        details.get(str(p.get("product_id", "") or "")),
                    )
                    - float(p.get("price", 0) or 0) / PRICE_SCALE_DIVISOR,
                )
                if ranked
                else None
            )
            if not picked:
                return False
            trial[i] = [picked]
            prices = [float(pool[0].get("price", 0) or 0) for pool in trial]
            prices_csv = ",".join((str(price) for price in prices))
            calc = DomainOps._merge_local_voucher_math(prices, voucher)
            if DomainOps._merge_voucher_within_local(calc) and DomainOps._merge_voucher_confirmed_by_tool(
                prices_csv, voucher
            ):
                final_pids = [str(pool[0].get("product_id", "") or "") for pool in trial]
                trial_leaders = [pool[0] for pool in trial]
                DomainOps._merge_finalize_voucher_success(
                    run_ctx,
                    trial_leaders,
                    final_pids,
                    pools,
                    products,
                    voucher,
                    calc["total"],
                    fb=(
                        f"Re-ranked spec[{i}] by relevance and price. "
                        f"Selected {picked.get('product_id')} price={picked.get('price')}. "
                        f"total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}."
                    ),
                    extra_ctx={
                        "llm_reason": f"Swapped spec[{i}] to a cheaper relevant candidate."
                    },
                )
                return True
            return False

        for i in range(n):
            if _try_swap_slot(i):
                return True
        return False

    @staticmethod
    def _merge_try_voucher_budget_fill(
        run_ctx,
        pools: list[list[CatalogRow]],
        products: list[dict],
        voucher: dict,
    ) -> None:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_try_voucher_budget_fill
        n = len(products)
        ceiling = DomainOps._voucher_spend_cap(voucher)
        if len(pools) != n:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think=f"Could not build one candidate pool per product spec for budget={voucher.get('budget')}.",
            )
            return

        def _try_fill_slot(i: int) -> bool:
            if not all((pool for idx, pool in enumerate(pools) if idx != i)):
                return False
            running = sum(
                (
                    float(pools[j][0].get("price", 0) or 0)
                    for j in range(n)
                    if j != i and pools[j]
                )
            )
            if ceiling is None or running >= ceiling:
                return False
            sp = RetrievalOps._listing_to_search_params(products[i], include_price=False)
            sp["price"] = f"0-{ceiling - running:.0f}"
            r = SupportOps._sandbox_tool_invoke("find_product", sp)
            seen: set[str] = set()
            found: list[CatalogRow] = []
            for row in r.get("result") or []:
                pid = str(row.get("product_id", ""))
                if pid and pid not in seen:
                    seen.add(pid)
                    found.append(row)
            if not found:
                return False
            search_q = products[i].get("keywords") or run_ctx.query
            ranked = sorted(
                found,
                key=lambda p: (
                    -ScoringOps._quick_relevance_score(p, search_q),
                    float(p.get("price", 0) or 0),
                ),
            )
            for candidate in ranked[:10]:
                trial_pools = [list(pool) for pool in pools]
                cpid = str(candidate.get("product_id", "") or "")
                trial_pools[i] = [candidate] + [
                    p
                    for p in ranked
                    if str(p.get("product_id", "") or "") != cpid
                ]
                if not all(trial_pools):
                    continue
                trial_leaders = [pool[0] for pool in trial_pools]
                pids = [str(p.get("product_id", "") or "") for p in trial_leaders]
                if len(set(pids)) != len(pids):
                    continue
                prices = [float(p.get("price", 0) or 0) for p in trial_leaders]
                calc = DomainOps._merge_local_voucher_math(prices, voucher)
                if not DomainOps._merge_voucher_within_local(calc):
                    continue
                DomainOps._merge_finalize_voucher_success(
                    run_ctx,
                    trial_leaders,
                    pids,
                    trial_pools,
                    products,
                    voucher,
                    calc["total"],
                    fb=(
                        f"Adjusted selections to meet voucher math. Prices: {prices}. "
                        f"Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, "
                        f"total_after={calc['total_after']:.2f}. Products: {pids}."
                    ),
                )
                return True
            return False

        def _try_fallback_leaders() -> bool:
            if not all(pools):
                return False
            leaders = [pool[0] for pool in pools]
            pids = [str(p.get("product_id", "") or "") for p in leaders]
            prices = [float(p.get("price", 0) or 0) for p in leaders]
            calc = DomainOps._merge_local_voucher_math(prices, voucher)
            if len(set(pids)) == len(pids) and DomainOps._merge_voucher_within_local(
                calc
            ):
                DomainOps._merge_finalize_voucher_success(
                    run_ctx,
                    leaders,
                    pids,
                    pools,
                    products,
                    voucher,
                    calc["total"],
                    fb=(
                        f"Fallback leaders satisfy voucher math. Prices: {prices}. "
                        f"Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, "
                        f"total_after={calc['total_after']:.2f}. Products: {pids}."
                    ),
                )
                return True
            return False

        for i in range(n - 1, -1, -1):
            if _try_fill_slot(i):
                return
        if _try_fallback_leaders():
            return
        OutputOps._session_finalize_recommendation(
            run_ctx,
            [EMPTY_LISTING_ID],
            "failure",
            think=(
                f"Could not find products that both trigger the voucher threshold "
                f"and stay within budget={voucher.get('budget')}."
            ),
        )

    @staticmethod
    def _merge_try_voucher_null_sweep(
        run_ctx, products: list[dict], voucher: dict
    ) -> bool:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_try_voucher_null_sweep
        allowed = DomainOps._voucher_spend_cap(voucher)
        value = float(voucher.get("discount_value", 0) or 0)
        gate = float(voucher.get("threshold", 0) or 0)
        budget = float(voucher.get("budget", 0) or 0)
        if allowed is None or value <= 0:
            return False

        def _scan_max_items() -> tuple[list[CatalogRow | None], list]:
            items: list[CatalogRow | None] = []
            slog: list = []
            for spec in products:
                sp = RetrievalOps._listing_to_search_params(spec, include_price=False)
                sp["price"] = f"1-{allowed:.0f}"
                sp["sort"] = "pricedesc"
                r = SupportOps._sandbox_tool_invoke("find_product", sp)
                slog.append(r)
                found = r.get("result") or []
                items.append(found[0] if found else None)
            return items, slog

        def _build_fill_order(max_items: list[CatalogRow | None]) -> list[int]:
            order_idx = sorted(
                range(len(max_items)),
                key=lambda i: float((max_items[i] or {}).get("price", 0) or 0),
            )
            prices = [
                float((max_items[i] or {}).get("price", 0) or 0) for i in order_idx
            ]
            above = (
                order_idx[-1]
                if gate > 0 and prices and (prices[-1] >= gate)
                else None
            )
            if above is not None:
                return [above] + [i for i in order_idx if i != above]
            return order_idx

        def _pick_in_band(
            spec: dict, price_band: str, found: list[CatalogRow], log_tool: list
        ) -> CatalogRow | None:
            if not found:
                return None
            search_q = spec.get("query") or spec.get("keywords") or run_ctx.query
            pids = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            picked = PlanningOps._llm_pick_best_listing(
                search_q,
                found,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            if picked is None:
                picked = found[0]
            pscore = float(picked.get("_llm_relevance_score", 0) or 0)
            if pscore >= MERGE_VOUCHER_NULL_SWEEP_SCORE_FLOOR:
                return picked
            kw = spec.get("keywords", "") or ""
            words = kw.split()
            if len(words) >= 3:
                sp_short = RetrievalOps._listing_to_search_params(
                    {**spec, "keywords": " ".join(words[:2])}, include_price=False
                )
                sp_short["price"] = price_band
                er = SupportOps._sandbox_tool_invoke("find_product", sp_short)
                log_tool.append(er)
                pool = ScoringOps._dedupe_by_listing_id(found + (er.get("result") or []))
                picked2 = PlanningOps._llm_pick_best_listing(
                    search_q, pool, RetrievalOps._batch_fetch_listing_details(
                        [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
                    ),
                    only_product_type=bool(spec.get("only_product_type", False)),
                )
                if picked2 is not None:
                    picked = picked2
            return picked

        max_items, scan_log = _scan_max_items()
        if any((x is None for x in max_items)):
            return False
        order_idx = sorted(
            range(len(max_items)),
            key=lambda i: float((max_items[i] or {}).get("price", 0) or 0),
        )
        prices_pre = [
            float((max_items[i] or {}).get("price", 0) or 0) for i in order_idx
        ]
        above_idx = (
            order_idx[-1]
            if gate > 0 and prices_pre and (prices_pre[-1] >= gate)
            else None
        )
        order = _build_fill_order(max_items)
        pid_map: dict[int, str] = {}
        picked_prices: dict[int, float] = {}
        log_tool: list = []
        spent = 0.0
        for i in order:
            remaining = allowed - spent
            if remaining <= 0:
                return False
            spec = products[i]
            sp = RetrievalOps._listing_to_search_params(spec, include_price=False)
            price_band = (
                f"{min(budget, remaining):.0f}-{remaining:.0f}"
                if i == above_idx and remaining >= budget
                else f"1-{remaining:.0f}"
            )
            sp["price"] = price_band
            r = SupportOps._sandbox_tool_invoke("find_product", sp)
            log_tool.append(r)
            found = r.get("result") or []
            if not found:
                return False
            picked = _pick_in_band(spec, price_band, found, log_tool)
            if not picked:
                return False
            pid_map[i] = str(picked.get("product_id", ""))
            picked_price = float(picked.get("price", 0) or 0)
            picked_prices[i] = picked_price
            spent += picked_price
        pids = [pid_map[i] for i in range(len(products))]
        if len(pids) != len(products):
            return False
        prices_ordered = [picked_prices[i] for i in range(len(products))]
        calc = DomainOps._merge_local_voucher_math(prices_ordered, voucher)
        if not DomainOps._merge_voucher_within_local(calc):
            return False
        leaders = [
            {"product_id": pid_map[i], "title": "", "price": picked_prices[i]}
            for i in range(len(products))
        ]
        enriched = SupportOps._hydrate_listings_with_details(
            [{"product_id": pid} for pid in pids]
        )
        for i, row in enumerate(enriched):
            if i < len(leaders):
                leaders[i] = row
        ctxv = {
            "budget": budget,
            "discount_type": voucher.get("discount_type"),
            "discount_value": voucher.get("discount_value"),
            "cap": voucher.get("cap"),
            "threshold": gate,
        }
        think_scan = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "budget_constraint": ctxv,
                "max_allowed_total": allowed,
                "note": "Voucher null-price sweep",
            },
            fallback=(
                f"Voucher null-price scan: {len(products)} specs. "
                f"Budget={budget}, allowed_total={allowed:.2f}."
            ),
        )
        SupportOps._session_append_dialogue(run_ctx, think_scan, scan_log + log_tool)
        DomainOps._merge_finalize_voucher_success(
            run_ctx,
            leaders,
            pids,
            [[] for _ in products],
            products,
            voucher,
            calc["total"],
            fb=(
                f"Selected {len(pids)} products. total_before={calc['total']:.2f}, "
                f"discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, "
                f"budget={budget:.2f}. Products: {pids}."
            ),
        )
        return True

    @staticmethod
    def _session_run_merge_voucher_core(run_ctx, params: dict) -> None:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — snip_run_voucher_core strategy chain
        products = params.get("products", [])
        n_specs = len(products)
        voucher = ParsingOps._normalize_voucher_payload(params.get("voucher"))
        allowed_total = DomainOps._voucher_spend_cap(voucher)
        if not allowed_total or allowed_total <= 0:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="Could not calculate allowed total from voucher parameters.",
            )
            return
        pools, tool_calls = DomainOps._merge_voucher_collect_pools(
            run_ctx, products, float(allowed_total)
        )
        if tool_calls:
            kw_list = [p.get("keywords", "") for p in products]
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
                for i in range(n_specs)
            ]
            think = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "budget_constraint": voucher,
                    "max_allowed_total": round(float(allowed_total), 2),
                    "candidates_per_product": top_cands,
                },
                fallback=(
                    f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, "
                    f"threshold={voucher.get('threshold')}, discount="
                    f"{voucher.get('discount_type')} {voucher.get('discount_value')}, "
                    f"max allowed total: {allowed_total}."
                ),
            )
            SupportOps._session_append_dialogue(run_ctx, think, tool_calls)
        if MERGE_OPT_VOUCHER_COMBO_MATRIX:
            if DomainOps._merge_try_voucher_combo_matrix(
                run_ctx, pools, products, voucher
            ):
                return
        ok, pools2 = DomainOps._merge_try_voucher_direct_pick(
            run_ctx, pools, products, voucher
        )
        if ok:
            return
        if MERGE_OPT_VOUCHER_SWAP_REFINE:
            if DomainOps._merge_try_voucher_swap_refine(
                run_ctx, pools2, products, voucher
            ):
                return
        if MERGE_OPT_VOUCHER_BUDGET_FILL:
            DomainOps._merge_try_voucher_budget_fill(
                run_ctx, pools2, products, voucher
            )
            return
        OutputOps._session_finalize_recommendation(
            run_ctx,
            [EMPTY_LISTING_ID],
            "failure",
            think=(
                f"Voucher merge strategies exhausted for {n_specs} specs "
                f"(allowed_total={allowed_total:.2f})."
            ),
        )

    @staticmethod
    def _group_listings_by_shop(
        broad_results: Sequence[Sequence[CatalogRow]],
    ) -> dict[str, dict[int, list[CatalogRow]]]:
        index: dict[str, dict[int, list[CatalogRow]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get("shop_id", ""))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def _shop_covers_n_minus_one(
        shop_coverage: dict[str, dict[int, list[CatalogRow]]], n_specs: int
    ) -> bool:
        return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

    @staticmethod
    def _filter_listings_by_service(
        products: Sequence[CatalogRow], spec: ParsedSpec
    ) -> list[CatalogRow]:
        svc = spec.get("service")
        return (
            [p for p in products if ValidationOps._listing_has_service_tags(p, svc)]
            if svc
            else list(products)
        )

    @staticmethod
    def _dead_voucher_margin_estimate(
        prices: list[float], threshold: float, allowed_total: float
    ) -> float | None:
        if not prices or allowed_total <= 0:
            return None
        subtotal = sum((float(p) for p in prices))
        if subtotal < threshold:
            return None
        headroom = allowed_total - subtotal
        return headroom if headroom >= 0 else None

    @staticmethod
    def _scrub_shop_line_keywords(parsed: dict) -> dict:

        def _scrub_product_keywords(prod: dict) -> None:
            kw = prod.get("keywords")
            if not kw:
                return
            if isinstance(kw, list):
                kw = " ".join((str(t) for t in kw))
            prod["keywords"] = " ".join(
                (w for w in str(kw).split() if w.lower() not in SCORING_LEXICON_SKIP)
            )

        for prod in parsed.get("products", []):
            _scrub_product_keywords(prod)
        return parsed

    @staticmethod
    def _product_flow_elapsed() -> float:
        if _session_monotonic_start <= 0:
            return 0.0
        return time.monotonic() - _session_monotonic_start

    @staticmethod
    def _session_complete_single_product(
        run_ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int = 3
    ) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = ScoringOps._guarded_heuristic_score(leader, run_ctx.query, spec)
        others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: ScoringOps._blended_relevance_score(
                    p, run_ctx.query, parsed_spec=spec
                ),
                reverse=True,
            )
        except Exception:
            pass
        alts = [
            {
                "product_id": str(a.get("product_id", "")),
                "title": (a.get("title") or "")[:80],
                "price": a.get("price"),
                "heuristic_score": ScoringOps._guarded_heuristic_score(
                    a, run_ctx.query, spec
                ),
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
        alts_fmt = (
            ", ".join(
                (
                    f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
                    for a in alts
                )
            )
            or "none"
        )
        top_alt = alts[0] if alts else None
        prefer = ""
        if top_alt:
            over = _aside_pick_host(lead_pid, spec, run_ctx.query)
            alt_id = over.get("product_id") if over else None
            alt_price = over.get("price") if over else ""
            cmp_reason = SupportOps._winner_comparison_narrative(
                leader, over or {}, run_ctx.query, spec
            )
            prefer = f" I prefer {_aside_ref(lead_pid, True)} (price={leader.get('price')}, score={lead_heur}) OVER {_aside_ref(alt_id, False)} (price={alt_price}) because {cmp_reason}."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        SupportOps._session_append_dialogue(
            run_ctx,
            PlanningOps._compose_think_line(run_ctx.query, step_data, fallback=fb),
            [],
        )

    @staticmethod
    def _session_complete_multi_product(
        run_ctx, leaders: list, pools: list, specs: list, n_alts: int = 2
    ) -> None:
        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get("product_id", ""))
            lead_heur = ScoringOps._guarded_heuristic_score(leader, run_ctx.query, spec)
            others = [p for p in pool or [] if str(p.get("product_id", "")) != lead_pid]
            try:
                others = sorted(
                    others,
                    key=lambda p: ScoringOps._blended_relevance_score(
                        p, run_ctx.query, parsed_spec=spec
                    ),
                    reverse=True,
                )
            except Exception:
                pass
            alt_entries = [
                {
                    "product_id": str(a.get("product_id", "")),
                    "price": a.get("price"),
                    "heuristic_score": ScoringOps._guarded_heuristic_score(
                        a, run_ctx.query, spec
                    ),
                }
                for a in others[:n_alts]
            ]
            over = _aside_pick_host(lead_pid, spec, run_ctx.query) if alt_entries else None
            over_entry = (
                {
                    "product_id": str(over.get("product_id", "") or ""),
                    "price": over.get("price"),
                }
                if over
                else None
            )
            cmp_reason = SupportOps._winner_comparison_narrative(
                leader, over or {}, run_ctx.query, spec
            )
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
                    "over_entry": over_entry,
                    "cmp_reason": cmp_reason,
                }
            )
        if not per_spec:
            return
        step_data = {"weighing": {"per_spec": per_spec}}
        fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
        for e in per_spec:
            alts_fmt = (
                ", ".join(
                    (f"{a['product_id']}@{a['price']}" for a in e["alternatives"])
                )
                or "none"
            )
            prefer = ""
            if e["alternatives"]:
                oe = e.get("over_entry")
                alt_id = oe.get("product_id") if oe else None
                alt_price = oe.get("price") if oe else ""
                cmp_reason = e.get("cmp_reason") or (
                    "the leader's title and attributes align tightly with the parsed spec "
                    "keywords and its price stays within the requested range"
                )
                prefer = f" I prefer {_aside_ref(e['leader']['product_id'], True)} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {_aside_ref(alt_id, False)} (price={alt_price}) because {cmp_reason}."
            fb_parts.append(
                f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}"
            )
        SupportOps._session_append_dialogue(
            run_ctx,
            PlanningOps._compose_think_line(
                run_ctx.query, step_data, fallback=" ".join(fb_parts)
            ),
            [],
        )

    @staticmethod
    def _enforce_attribute_coverage_gate(
        spec: dict,
        best: dict | None,
        scored_candidates: list[tuple[dict, float]] | None,
        *,
        detail_store: dict[str, dict] | None = None,
    ) -> dict | None:
        # ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — _product_apply_coverage_gate
        store = _listing_detail_store if detail_store is None else detail_store
        constraints = spec.get("constraints") or {}
        if not (
            best
            and isinstance(constraints, dict)
            and (len(constraints) >= 2)
            and scored_candidates
        ):
            return best
        best_pid = str(best.get("product_id", "") or "")
        best_cov = SupportOps._constraint_coverage_ratio(
            best, store.get(best_pid), constraints
        )
        judge_now = float(best.get("_llm_relevance_score") or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:10]:
                cand_pid = str(cand.get("product_id", "") or "")
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = SupportOps._constraint_coverage_ratio(
                    cand, store.get(cand_pid), constraints
                )
                if cov - best_cov < 0.3:
                    continue
                if (
                    challenger is None
                    or cov > challenger[1]
                    or (cov == challenger[1] and sc > challenger[2])
                ):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                return challenger[0]
        return best

    @staticmethod
    def _apply_product_coverage_gate(
        spec: dict,
        best: dict | None,
        scored_candidates: list[tuple[dict, float]] | None,
        *,
        detail_store: dict[str, dict] | None = None,
    ) -> dict | None:
        if not (_PRODUCT_COVERAGE_GATE_BASELINE or MERGE_OPT_PRODUCT_COVERAGE_GATE):
            return best
        return DomainOps._enforce_attribute_coverage_gate(
            spec, best, scored_candidates, detail_store=detail_store
        )

    @staticmethod
    def _session_run_product_task(run_ctx, params: dict) -> None:
        specs = params.get("products", [{}])
        spec = specs[0] if specs else {}
        search_payload = RetrievalOps._listing_to_search_params(spec)
        constraints = spec.get("constraints") or {}
        unique: list[dict] = []
        seen: set[str] = set()
        scored_candidates: list[tuple[dict, float]] | None = None
        phase1_calls: list = []
        r1 = SupportOps._sandbox_tool_invoke(
            "find_product", {**search_payload, "page": 1}
        )
        phase1_calls.append(r1)
        RetrievalOps._merge_search_hits(r1, unique, seen)
        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in unique[:5]
        ]
        think_search = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "search_query": search_payload.get("q", ""),
                "price_filter": search_payload.get("price"),
                "service_filter": search_payload.get("service"),
                "total_results": len(unique),
                "top_candidates": top_preview,
                "hypothetical_title": spec.get("hypothetical_title"),
                "constraints": constraints,
            },
            fallback=f"I ran the initial search for '{search_payload.get('q', '')}' (price={search_payload.get('price', 'any')}, service={search_payload.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_search, phase1_calls)
        best = ScoringOps._elect_product_from_pool(run_ctx.query, unique, spec)
        jscore = float(best.get("_llm_relevance_score", 0.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= QUICK_ACCEPT_THRESHOLD
        if fast_accept and RetrievalOps._within_probe_deadline():
            RetrievalOps._run_listing_verification_probe(
                run_ctx, spec, search_payload, best, jscore, unique, seen
            )
        if not fast_accept and (not best or jscore <= WEAK_JUDGE_THRESHOLD):
            phase2_calls: list = []
            probes_allowed = RetrievalOps._within_probe_deadline()
            if probes_allowed:
                r2 = SupportOps._sandbox_tool_invoke(
                    "find_product", {**search_payload, "page": 2}
                )
                phase2_calls.append(r2)
                RetrievalOps._merge_search_hits(r2, unique, seen)
                if search_payload.get("service"):
                    relaxed = {
                        k: v for k, v in search_payload.items() if k != "service"
                    }
                    rr = SupportOps._sandbox_tool_invoke(
                        "find_product", {**relaxed, "page": 1}
                    )
                    phase2_calls.append(rr)
                    RetrievalOps._merge_search_hits(rr, unique, seen)
                q_raw = (search_payload.get("q") or "").replace(" only", "").strip()
                words = q_raw.split()
                if len(words) > 2:
                    rs = SupportOps._sandbox_tool_invoke(
                        "find_product", {"q": " ".join(words[:2]), "page": 1}
                    )
                    phase2_calls.append(rs)
                    RetrievalOps._merge_search_hits(rs, unique, seen)
                if len(unique) < 10:
                    hyde_q = RetrievalOps._hypothetical_seller_query(spec)
                    api_q_norm = (search_payload.get("q") or "").lower()
                    if hyde_q and hyde_q != api_q_norm:
                        hyde_params: dict = {"q": hyde_q, "page": 1}
                        if search_payload.get("price"):
                            hyde_params["price"] = search_payload["price"]
                        rh = SupportOps._sandbox_tool_invoke(
                            "find_product", hyde_params
                        )
                        phase2_calls.append(rh)
                        RetrievalOps._merge_search_hits(rh, unique, seen)
            note_bits: list[str] = []
            if best is not None:
                note_bits.append(
                    f"the initial judge score was only {jscore:.1f} (threshold {WEAK_JUDGE_THRESHOLD})"
                )
            else:
                note_bits.append("page 1 returned no usable pick")
            note_bits.append(
                "broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small"
            )
            if not probes_allowed:
                note_bits.append(
                    f"broadening was skipped because the session clock passed {PRODUCT_PROBE_BUDGET_SEC:.0f}s elapsed"
                )
            fallback_broaden = (
                "I noticed "
                + "; ".join(note_bits)
                + f". The candidate pool is now {len(unique)} distinct products."
            )
            think_broaden = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "search_query": search_payload.get("q", ""),
                    "note": fallback_broaden,
                    "total_results_after_broadening": len(unique),
                    "constraints": constraints,
                },
                fallback=fallback_broaden,
            )
            SupportOps._session_append_dialogue(run_ctx, think_broaden, phase2_calls)
            constraints_meaningful = (
                isinstance(constraints, dict) and len(constraints) >= 2
            )
            cap_slice = unique[:PRODUCT_BATCH_SCORE_LIMIT]
            if (
                unique
                and constraints_meaningful
                and OutputOps._within_finalise_deadline()
            ):
                cand_pids = [
                    str(p.get("product_id", "") or "")
                    for p in cap_slice
                    if p.get("product_id")
                ]
                RetrievalOps._batch_fetch_listing_details(cand_pids)
                scored_candidates = ScoringOps._llm_batch_score_listings(
                    str(spec.get("query") or spec.get("keywords") or run_ctx.query),
                    cap_slice,
                    _listing_detail_store,
                    only_product_type=bool(spec.get("only_product_type", False)),
                )
            best = ScoringOps._elect_product_from_pool(run_ctx.query, unique, spec)
        best = DomainOps._apply_product_coverage_gate(spec, best, scored_candidates)
        if not best:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="No suitable product matched the constraints.",
            )
            return
        pid = str(best.get("product_id", "") or "")
        DomainOps._session_complete_single_product(run_ctx, best, unique, spec)
        constraint_check = PlanningOps._post_pick_verification(
            title=best.get("title", ""), price=best.get("price"), parsed_spec=spec
        )
        final_alts = SupportOps._runner_up_lines(
            best, unique, spec, run_ctx.query, n=2, with_title=True
        )
        compare_clause = SupportOps._single_clause_winner_line(
            best, final_alts, run_ctx.query, spec
        )
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        fb_text = (
            f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. "
            + (
                f"LLM reason: {llm_reason}"
                if llm_reason
                else "Chosen by heuristic ranking."
            )
            + compare_clause
        )
        detail = _listing_detail_store.get(pid, {})
        think_sel = PlanningOps._compose_think_line(
            run_ctx.query,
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
                        (
                            detail.get("sku_options", {})
                            if isinstance(detail, dict)
                            else {}
                        ).values()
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
        OutputOps._session_finalize_recommendation(
            run_ctx, [pid], "success", think=think_sel, llm_reason=llm_reason
        )

    @staticmethod
    def _session_process_shop_task(
        run_ctx, params: dict
    ) -> _MerchantResolutionBundle | None:
        specs = params.get("products", [])
        n_specs = len(specs)
        if not specs:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="No product specs found in shop query.",
            )
            return None
        voucher_budget: tuple[float, float] | None = None
        if (
            n_specs in (2, 3)
            and bool(params.get("is_shop_voucher"))
            and params.get("voucher")
        ):
            vn = ParsingOps._normalize_voucher_payload(params.get("voucher"))
            ceiling = DomainOps._voucher_spend_cap(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))
        kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
        think_analyze = PlanningOps._compose_think_line(
            run_ctx.query,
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
            fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {SHOP_COLLECT_CAP} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.",
        )
        all_results: list[list[CatalogRow]] = []
        search_calls: list = []
        for spec in specs:
            hits, calls = RetrievalOps._collect_shop_spec_listings(spec)
            all_results.append(hits)
            search_calls.extend(calls)
        cand_ids_by_spec = [
            SupportOps._rows_to_listing_ids(rows) for rows in all_results
        ]
        all_cand_ids = SupportOps._union_listing_ids(cand_ids_by_spec)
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
        think_pool = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "product_count": n_specs,
                "spec_keywords": kw_list,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
                "candidate_details_by_spec": cand_details_by_spec,
            },
            fallback=f"Retrieval done. Per-spec candidate pools (pid/shop/price): "
            + " | ".join(
                (
                    f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]"
                    for i in range(n_specs)
                )
            )
            + f". Union ids={all_cand_ids}. Next I batch-score every row with `_llm_batch_score_listings` (relevance 0–10) and keep only items with score ≥ {MERCHANT_SCORE_FLOOR} for same-shop coverage analysis.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_analyze, search_calls)
        SupportOps._session_append_dialogue(run_ctx, think_pool, [])
        think_scoring_plan = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "stage": "batch_scoring",
                "score_threshold": MERCHANT_SCORE_FLOOR,
                "product_count": n_specs,
                "spec_keywords": kw_list,
            },
            fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_llm_batch_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {MERCHANT_SCORE_FLOOR}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {MERCHANT_TOP_K}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_run_anchor_merchant_flow`.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[CatalogRow, float]]] = []
        scored_pairs_by_spec: list[list[tuple[CatalogRow, float]]] = []
        score_floor = MERCHANT_SCORE_FLOOR

        def _score_shop_spec(sidx: int) -> tuple[list[tuple[CatalogRow, float]], list[tuple[CatalogRow, float]]]:
            spec = specs[sidx]
            products = all_results[sidx]
            search_q = spec.get("query") or spec.get("keywords") or run_ctx.query
            pids = [
                str(p.get("product_id", "")) for p in products if p.get("product_id")
            ]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            scored_pairs = ScoringOps._llm_batch_score_listings(
                search_q,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            return scored_pairs, filtered

        for scored_pairs, filtered in SupportOps._parallel_map_specs(
            n_specs, _score_shop_spec
        ):
            scored_pairs_by_spec.append(scored_pairs)
            spec_scored.append(filtered)
        spec_scored = SupportOps._backfill_empty_spec_scores(
            spec_scored,
            scored_pairs_by_spec,
            hard_floor=score_floor,
            soft_floor=MERCHANT_SCORE_SOFT_FLOOR,
        )
        filtered_results: list[list[CatalogRow]] = [
            [p for p, _ in scored] for scored in spec_scored
        ]
        shop_coverage = DomainOps._group_listings_by_shop(filtered_results)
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
            f"Scoring phase: for each spec I called `_llm_batch_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. "
            + " | ".join(
                (
                    f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]"
                    for sidx in range(n_specs)
                )
            )
            + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        )
        think_scoring = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "scoring_summary": scoring_summary,
                "score_threshold": score_floor,
                "full_coverage_shops_found": len(full_shops),
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            },
            fallback=fb_scoring,
        )
        SupportOps._session_append_dialogue(run_ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = (
                f"Exactly 1 shop covers every spec — taking it directly as the winner."
                if len(full_shops) == 1
                else f"{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_rank_merchants_by_coverage`), keep the top {MERCHANT_TOP_K}, then let the item-judge LLM (`_llm_select_merchant`) pick the best shop and the best product per spec."
            )
        else:
            case_label = "Case C"
            case_desc = f"No shop has products in every spec's filtered pool. " + (
                f"For {n_specs} specs I use the bidirectional two-spec pipeline (top-{DUAL_SPEC_MERCHANT_K} shops per spec, cross-spec pool ≤{DUAL_SPEC_BIDIR_CAP}, item-judge both legs, pick direction with highest sum-of-scores)."
                if n_specs == 2
                else (
                    f"For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_run_anchor_merchant_flow`). `_run_anchor_merchant_flow` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_rank_merchants_by_coverage` → `_llm_select_merchant`) to elect the winning shop and one product per spec."
                    if n_specs == 3
                    else f"For {n_specs} specs, `_run_anchor_merchant_flow` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec."
                )
            )
        think_route = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "resolution_case": case_label,
                "full_coverage_shops_count": len(full_shops),
                "full_coverage_shop_ids": full_shops[:10],
                "n_specs": n_specs,
            },
            fallback=f"Resolution routing: {case_label}. {case_desc}",
        )
        SupportOps._session_append_dialogue(run_ctx, think_route, [])
        if n_specs not in BYPASS_FULL_SHOP_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[CatalogRow] = []
            for sidx in range(n_specs):
                picked = PlanningOps._shop_pick_per_spec_in_store(
                    run_ctx,
                    shop_id,
                    sidx,
                    specs[sidx],
                    spec_scored,
                    scored_pairs_by_spec,
                    shop_coverage,
                    used_ids,
                )
                if picked is None:
                    chosen_products.append({})
                    continue
                pid = str(picked.get("product_id", ""))
                chosen_pids.append(pid)
                used_ids.add(pid)
                chosen_products.append(picked)
            if len(chosen_pids) == n_specs:
                enriched = SupportOps._hydrate_listings_with_details(
                    [{"product_id": pid} for pid in chosen_pids]
                )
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
                DomainOps._session_complete_multi_product(
                    run_ctx, leaders_a, pools_a, specs
                )
                cc = None
                if len(specs) == len(enriched):
                    cc = [
                        PlanningOps._post_pick_verification(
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
                think_found = PlanningOps._compose_think_line(
                    run_ctx.query,
                    ctx_found,
                    fallback=f"Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_post_pick_verification` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)",
                )
                return _MerchantResolutionBundle(
                    shop_id=str(shop_id),
                    product_ids=list(chosen_pids),
                    think=think_found,
                    leader_products=[dict(p) if p else {} for p in chosen_products],
                    candidate_product_ids_by_spec=cand_ids_by_spec,
                    all_candidate_product_ids=all_cand_ids,
                )
        if n_specs not in BYPASS_FULL_SHOP_SPEC_COUNTS and len(full_shops) > 1:
            preranked = ScoringOps._rank_merchants_by_coverage(
                full_shops, shop_coverage, specs, run_ctx.query
            )
            top_pool = preranked[:MERCHANT_TOP_K]
            shop_id, chosen = SupportOps._llm_select_merchant(
                top_pool, shop_coverage, specs, run_ctx.query
            )
            chosen_ids = [
                chosen[sidx]["product_id"] for sidx in range(n_specs) if sidx in chosen
            ]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = SupportOps._hydrate_listings_with_details(
                    [{"product_id": pid} for pid in chosen_ids]
                )
                llm_reasoning = [
                    {
                        "spec_index": sidx,
                        "product_id": chosen[sidx]["product_id"],
                        "reason": chosen[sidx]["reason"],
                        "relevance_score": chosen[sidx]["score"],
                    }
                    for sidx in range(n_specs)
                    if sidx in chosen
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
                        lead["_llm_relevance_score"] = chosen.get(sidx, {}).get(
                            "score", 0
                        )
                    leaders_b.append(lead)
                DomainOps._session_complete_multi_product(
                    run_ctx, leaders_b, pools_b, specs
                )
                cc = None
                if len(specs) == len(enriched):
                    cc = [
                        PlanningOps._post_pick_verification(
                            title=info.get("title", ""),
                            price=info.get("price"),
                            parsed_spec=spec or {},
                        )
                        for spec, info in zip(specs, enriched)
                    ]
                ctx_found = {
                    "shop_id": shop_id,
                    "note": f"{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), MERCHANT_TOP_K)} by heuristic score; LLM relevance ranked the winner.",
                    "selected_products": enriched,
                    "llm_reasoning": llm_reasoning,
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                }
                if cc is not None:
                    ctx_found["constraint_checks"] = cc
                think_found = PlanningOps._compose_think_line(
                    run_ctx.query,
                    ctx_found,
                    fallback=f"Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_rank_merchants_by_coverage` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {MERCHANT_TOP_K}), then `_llm_select_merchant` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_post_pick_verification` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)",
                )
                return _MerchantResolutionBundle(
                    shop_id=str(shop_id),
                    product_ids=list(chosen_ids),
                    think=think_found,
                    leader_products=[dict(lp) if lp else {} for lp in leaders_b],
                    candidate_product_ids_by_spec=cand_ids_by_spec,
                    all_candidate_product_ids=all_cand_ids,
                )
        if not full_shops:
            spec_scored_case_c = ScoringOps._apply_score_floor(
                spec_scored, DUAL_SPEC_SCORE_FLOOR
            )
            if n_specs == 2:
                pair_res = PlanningOps._session_resolve_two_spec_shop(
                    run_ctx,
                    specs,
                    spec_scored_case_c,
                    cand_ids_by_spec,
                    all_cand_ids,
                    voucher_budget=voucher_budget,
                )
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = SupportOps._classify_anchor_case(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = PlanningOps._session_resolve_three_spec_shop(
                        run_ctx,
                        specs,
                        spec_scored_case_c,
                        cand_ids_by_spec,
                        all_cand_ids,
                        voucher_budget=voucher_budget,
                    )
                    if triple_res is not None:
                        return triple_res
        resolved_pids, case_c_ctx = SupportOps._run_anchor_merchant_flow(
            specs,
            spec_scored,
            shop_coverage,
            run_ctx.query,
            n_specs,
            is_shop_voucher=bool(params.get("is_shop_voucher", False)),
            voucher_budget=voucher_budget,
        )
        if resolved_pids and len(resolved_pids) == n_specs:
            resolution_mode = case_c_ctx.get("resolution_mode", 0)
            if resolution_mode == 4:
                fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
            elif resolution_mode == 5:
                anchor = case_c_ctx.get("anchor", {})
                fb_case_c = f"Resolution 5 (anchor v2 — re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
            else:
                anchor = case_c_ctx.get("anchor", {})
                fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
            think_case_c = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "case_c_resolution": case_c_ctx,
                    "note": "No full-coverage shop after score filtering; resolved via anchor-product strategy.",
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                },
                fallback=fb_case_c,
            )
            SupportOps._session_append_dialogue(run_ctx, think_case_c, [])
            winner_shop = str(
                case_c_ctx.get("anchor", {}).get("shop_id")
                or case_c_ctx.get("winner_shop_id", "resolved")
            )
            enriched = SupportOps._hydrate_listings_with_details(
                [{"product_id": pid} for pid in resolved_pids]
            )
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            DomainOps._session_complete_multi_product(
                run_ctx, leaders_c, pools_c, specs
            )
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    PlanningOps._post_pick_verification(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            pick_lines = "; ".join(
                (
                    f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}"
                    for info in enriched or []
                )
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
            think_found = PlanningOps._compose_think_line(
                run_ctx.query,
                ctx_found,
                fallback=f"Case C — no shop had all specs in the filtered pools, so `_run_anchor_merchant_flow` ran (resolution_mode={resolution_mode}): "
                + (
                    f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search."
                    if resolution_mode == 4
                    else (
                        f"anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}."
                        if resolution_mode == 5
                        else f"anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop."
                    )
                )
                + f" Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.",
            )
            return _MerchantResolutionBundle(
                shop_id=winner_shop,
                product_ids=list(resolved_pids),
                think=think_found,
                leader_products=list(leaders_c),
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )
        is_shop_voucher = bool(params.get("is_shop_voucher", False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get("product_id", "")) if scored else ""
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = PlanningOps._compose_think_line(
                    run_ctx.query,
                    {
                        "recommended_product_ids": best_per_spec_pids,
                        "status": "success",
                        "note": f"Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.",
                        "candidate_product_ids_by_spec": cand_ids_by_spec,
                        "all_candidate_product_ids": all_cand_ids,
                    },
                    fallback=f"Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.",
                )
                return _MerchantResolutionBundle(
                    shop_id="cross-shop-fallback",
                    product_ids=list(best_per_spec_pids),
                    think=fallback_think,
                    leader_products=[],
                    candidate_product_ids_by_spec=cand_ids_by_spec,
                    all_candidate_product_ids=all_cand_ids,
                )
        end_fail = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "recommended_product_ids": EMPTY_LISTING_ID,
                "status": "failure",
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
                "note": f"Could not find a single shop carrying all {n_specs} required products.",
            },
            fallback=f"Shop task failed: after retrieval, `_llm_batch_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_run_anchor_merchant_flow`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.",
            force=True,
        )
        OutputOps._session_finalize_recommendation(
            run_ctx, [EMPTY_LISTING_ID], "failure", think=end_fail
        )
        return None

    @staticmethod
    def _session_run_shop_task(run_ctx, params: dict) -> None:
        result = DomainOps._session_process_shop_task(run_ctx, params)
        if result:
            OutputOps._session_finalize_recommendation(
                run_ctx, result.product_ids, "success", think=result.think
            )

    @staticmethod
    def _session_run_shop_voucher_task(run_ctx, params: dict) -> None:
        products = params.get("products") or []
        n_specs = len(products)
        if not products:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="No product specs found in shop voucher query.",
            )
            return
        if n_specs < 2:
            DomainOps._session_run_voucher_task(run_ctx, params)
            return
        voucher = ParsingOps._normalize_voucher_payload(params.get("voucher"))
        allowed_total = DomainOps._voucher_spend_cap(voucher)
        if not allowed_total or allowed_total <= 0:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="Could not calculate allowed total from voucher parameters.",
            )
            return
        threshold = float(voucher.get("threshold", 0) or 0.0)
        result = DomainOps._session_process_shop_task(run_ctx, params)
        if not result:
            return
        RetrievalOps._batch_fetch_listing_details(result.product_ids)
        for lp in result.leader_products:
            pid = str(lp.get("product_id", ""))
            if lp.get("price") is None and pid in _listing_detail_store:
                lp["price"] = _listing_detail_store[pid].get("price")
        leaders = result.leader_products
        cart_total = sum((float(x.get("price", 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        _window_status = (
            "within_window"
            if within_ok
            else "below_threshold" if cart_total < threshold else "above_allowed_total"
        )
        think_window_check = PlanningOps._compose_think_line(
            run_ctx.query,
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
            fallback=f"Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {_window_status}. "
            + (
                "Cart is within the voucher window — proceeding to finalize."
                if within_ok
                else (
                    f"Cart exceeds allowed_total by {cart_total - allowed_total:.2f} — triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_scan_shop_band_edges`), build tight marginal price bands (`_assemble_margin_pools`, score_floor={VOUCHER_LISTING_SCORE_MIN}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total]."
                    if cart_total > allowed_total + 1e-06
                    else f"Cart is below threshold={threshold:.2f} — finalizing with failure since the voucher minimum spend is not met."
                )
            ),
        )
        SupportOps._session_append_dialogue(run_ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                OutputOps._session_finalize_recommendation(
                    run_ctx, result.product_ids, "success", think=result.think
                )
            else:
                below_thr = cart_total < threshold
                end_soft = PlanningOps._compose_think_line(
                    run_ctx.query,
                    {
                        "recommended_product_ids": ",".join(result.product_ids),
                        "status": "failure",
                        "total_before_discount": round(cart_total, 2),
                        "threshold": threshold,
                        "allowed_total": round(allowed_total, 2),
                        "within_voucher_window": False,
                        "note": f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).",
                        "all_candidate_product_ids": result.all_candidate_product_ids,
                        "shop_id": result.shop_id,
                    },
                    fallback=f"Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.",
                    force=True,
                )
                OutputOps._session_finalize_recommendation(
                    run_ctx, result.product_ids, "failure", think=end_soft
                )
            return
        over_note = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "shop_id": result.shop_id,
                "same_shop_cart_total": round(cart_total, 2),
                "allowed_total": round(allowed_total, 2),
                "threshold": threshold,
                "note": "Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.",
                "all_candidate_product_ids": result.all_candidate_product_ids,
            },
            fallback=f"Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_scan_shop_band_edges` with priceasc/pricedesc), build tight marginal price bands (`_assemble_margin_pools`), re-score with `_llm_batch_score_listings` floor {VOUCHER_LISTING_SCORE_MIN}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.",
        )
        SupportOps._session_append_dialogue(run_ctx, over_note, [])
        minima, maxima, probe_calls = DomainOps._scan_shop_band_edges(
            products, allowed_total, result.shop_id
        )
        probe_pids = RetrievalOps._collect_ids_from_searches(probe_calls)
        pools, pool_calls = PlanningOps._assemble_margin_pools(
            products,
            n_specs,
            threshold,
            allowed_total,
            minima,
            maxima,
            run_ctx.query,
            VOUCHER_LISTING_SCORE_MIN,
            shop_id=result.shop_id,
        )
        search_calls = probe_calls + pool_calls
        OutputOps._session_emit_voucher_pick(
            run_ctx,
            products,
            n_specs,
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

    @staticmethod
    def _session_run_voucher_task(run_ctx, params: dict) -> None:
        products = params.get("products", [])
        n_specs = len(products)
        if not products:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="No product specs found in voucher query.",
            )
            return
        voucher = ParsingOps._normalize_voucher_payload(params.get("voucher"))
        allowed_total = DomainOps._voucher_spend_cap(voucher)
        if not allowed_total or allowed_total <= 0:
            OutputOps._session_finalize_recommendation(
                run_ctx,
                [EMPTY_LISTING_ID],
                "failure",
                think="Could not calculate allowed total from voucher parameters.",
            )
            return
        if MERGE_OPT_VOUCHER_NULL_SWEEP:
            null_all = bool(products) and all(
                (not p.get("price_range") and not p.get("service")) for p in products
            )
            if null_all and len(run_ctx.steps) <= 1:
                if DomainOps._merge_try_voucher_null_sweep(run_ctx, products, voucher):
                    return
        if DomainOps._merge_voucher_strategies_active():
            DomainOps._session_run_merge_voucher_core(run_ctx, params)
            return
        if n_specs == 2:
            DomainOps._session_run_two_spec_voucher(
                run_ctx, params, products, voucher, float(allowed_total)
            )
            return
        kw_list = [spec.get("keywords", "") for spec in products]
        think_analyze = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "product_count": n_specs,
                "budget": voucher.get("budget"),
                "allowed_total": round(allowed_total, 2),
                "products": [
                    {
                        "keywords": spec.get("keywords"),
                        "price_range": spec.get("price_range"),
                    }
                    for spec in products
                ],
            },
            fallback=f"Platform/voucher ({n_specs} specs): computed allowed_pre_discount_total={allowed_total:.2f} (from budget/discount rules), threshold={float(voucher.get('threshold', 0) or 0):.2f}. Issued a quick `find_product` pricedesc scan to `1-{allowed_total:.0f}` per spec to estimate which line-items are expensive, then greedily fill the cart in that heavy-first order — each pick intersects the live budget headroom with the spec’s parsed price_range, searches pages 1–2, and uses `_llm_pick_best_listing`/`_batch_fetch_listing_details` before moving on.",
        )
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = RetrievalOps._listing_to_search_params(spec, include_price=False)
            sp["price"] = f"1-{allowed_total:.0f}"
            sp["sort"] = "pricedesc"
            r = SupportOps._sandbox_tool_invoke("find_product", sp)
            scan_calls.append(r)
            found = r.get("result") or []
            max_prices.append(float(found[0].get("price", 0)) if found else 0.0)
        SupportOps._session_append_dialogue(run_ctx, think_analyze, scan_calls)
        remaining: list[int] = sorted(
            range(n_specs), key=lambda i: max_prices[i], reverse=True
        )
        priority_order_meta = [
            {
                "spec_idx": i,
                "keywords": products[i].get("keywords", ""),
                "pricedesc_max_observed": max_prices[i],
                "fill_priority": rank + 1,
            }
            for rank, i in enumerate(remaining)
        ]
        think_priority = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "stage": "greedy_fill_order",
                "allowed_total": round(allowed_total, 2),
                "threshold": float(voucher.get("threshold", 0) or 0),
                "n_specs": n_specs,
                "priority_order": priority_order_meta,
            },
            fallback=f"Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending — the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: "
            + ", ".join(
                (
                    f"spec[{i}] '{products[i].get('keywords', '')}' (max≈{max_prices[i]:.0f})"
                    for i in remaining
                )
            )
            + f". For each position the algorithm computes a live price band: ceiling = allowed_total − spent_so_far − sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_llm_pick_best_listing` to pick the winner.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_priority, [])
        picked_products: list[CatalogRow] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        budget_calls: list = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((float(p.get("price", 0)) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                others_ci = [j for j in remaining if j != ci]
                reserved = sum(
                    (
                        lo or 0.0
                        for oi in others_ci
                        for lo, _ in [
                            DomainOps._optional_price_bounds(
                                products[oi].get("price_range")
                            )
                        ]
                    )
                )
                ceiling = allowed_total - spent - reserved
                floor = (
                    (allowed_total / n_specs if is_anchor else 1.0)
                    if n_specs > 1
                    else 1.0
                )
                orig_lo, orig_hi = DomainOps._optional_price_bounds(
                    products[ci].get("price_range")
                )
                if n_specs == 1:
                    threshold = float(voucher.get("threshold", 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(
                        orig_hi if orig_hi is not None else float("inf"), allowed_total
                    )
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(
                        orig_hi if orig_hi is not None else float("inf"), ceiling
                    )
                if final_lo > final_hi:
                    continue
                sp = RetrievalOps._listing_to_search_params(
                    products[ci], include_price=False
                )
                sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
                cands_in_range: list[CatalogRow] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = SupportOps._sandbox_tool_invoke(
                        "find_product", {**sp, "page": pg}
                    )
                    budget_calls.append(r)
                    for row in r.get("result") or []:
                        rpid = str(row.get("product_id", ""))
                        if rpid and rpid not in seen_pids:
                            cands_in_range.append(row)
                            seen_pids.add(rpid)
                if not cands_in_range:
                    continue
                search_q = (
                    products[ci].get("query")
                    or products[ci].get("keywords")
                    or run_ctx.query
                )
                cpids = [
                    str(row.get("product_id", ""))
                    for row in cands_in_range
                    if row.get("product_id")
                ]
                details = RetrievalOps._batch_fetch_listing_details(cpids)
                if MERGE_OPT_VOUCHER_SLOT_SELF_CONSISTENCY:
                    # ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — x5d45d6b4 self-consistency elect
                    chosen = PlanningOps._llm_pick_with_consistency(
                        search_q,
                        cands_in_range,
                        details,
                        only_product_type=bool(
                            products[ci].get("only_product_type", False)
                        ),
                        consistency_enabled=True,
                    )
                else:
                    chosen = PlanningOps._llm_pick_best_listing(
                        search_q,
                        cands_in_range,
                        details,
                        only_product_type=bool(
                            products[ci].get("only_product_type", False)
                        ),
                        model=MODEL_SLUG_BACKUP,
                    )
                if chosen is None:
                    chosen = cands_in_range[0]
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                _pick_price = float(chosen.get("price", 0) or 0.0)
                _new_spent = sum(
                    (float(p.get("price", 0) or 0.0) for p in picked_products)
                )
                _remaining_slots = len(remaining)
                _cand_summary = [
                    {
                        "product_id": str(row.get("product_id", "")),
                        "shop_id": str(row.get("shop_id", "")),
                        "price": row.get("price"),
                    }
                    for row in cands_in_range[:10]
                ]
                think_pick = PlanningOps._compose_think_line(
                    run_ctx.query,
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
                    fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' → product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}–{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_llm_pick_best_listing` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. "
                    + (
                        f"Remaining specs to fill: {_remaining_slots}."
                        if _remaining_slots > 0
                        else "All specs filled — proceeding to final cart check."
                    ),
                )
                SupportOps._session_append_dialogue(run_ctx, think_pick, [])
                break
            if not found_valid:
                already_picked_pids = [
                    str(p.get("product_id", ""))
                    for p in picked_products
                    if p.get("product_id")
                ]
                think_fail = PlanningOps._compose_think_line(
                    run_ctx.query,
                    {
                        "cart_slot": position,
                        "n_specs": n_specs,
                        "allowed_total": round(allowed_total, 2),
                        "spent_so_far": round(spent, 2),
                        "already_picked_product_ids": already_picked_pids,
                        "note": f"No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.",
                    },
                    fallback=f"Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). "
                    + (
                        f"PIDs already chosen: {already_picked_pids}. "
                        if already_picked_pids
                        else ""
                    )
                    + "Aborting with failure.",
                )
                SupportOps._session_append_dialogue(run_ctx, think_fail, budget_calls)
                OutputOps._session_finalize_recommendation(
                    run_ctx,
                    [EMPTY_LISTING_ID],
                    "failure",
                    think=f"Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). "
                    + (
                        f"Already picked PIDs: {already_picked_pids}."
                        if already_picked_pids
                        else ""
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
        enriched = SupportOps._hydrate_listings_with_details(
            [
                {
                    "product_id": pid_by_spec[sidx],
                    "title": picked_products[picked_orig_idx.index(sidx)].get(
                        "title", ""
                    ),
                    "price": picked_products[picked_orig_idx.index(sidx)].get("price"),
                }
                for sidx in range(n_specs)
            ]
        )
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        DomainOps._session_complete_multi_product(run_ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [
                PlanningOps._post_pick_verification(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(products, enriched)
            ]
        fb_done = f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). I ran `_weigh_multi` on the per-spec pools I had searched and `_post_pick_verification` on each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "budget_constraint": voucher,
        }
        if cc is not None:
            ctx_done["constraint_checks"] = cc
        think_done = PlanningOps._compose_think_line(
            run_ctx.query, ctx_done, fallback=fb_done
        )
        SupportOps._session_append_dialogue(run_ctx, think_done, budget_calls)
        OutputOps._session_finalize_recommendation(run_ctx, ordered_pids, "success")

    @staticmethod
    def _session_run_two_spec_voucher(
        run_ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float
    ) -> None:
        if len(products) != 2:
            OutputOps._session_finalize_recommendation(
                run_ctx, [EMPTY_LISTING_ID], "failure"
            )
            return
        threshold = float(voucher.get("threshold", 0) or 0.0)
        think_two_spec_plan = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "stage": "two_spec_voucher_init",
                "n_specs": 2,
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
                "spec_0_keywords": products[0].get("keywords", ""),
                "spec_1_keywords": products[1].get("keywords", ""),
            },
            fallback=f"Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy — I first probe min/max prices for each spec via `_scan_price_band_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_llm_batch_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_two_spec_plan, [])
        minima, maxima, probe_calls = DomainOps._scan_price_band_edges(
            products, allowed_total
        )
        search_calls: list = list(probe_calls)
        think_probe = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "stage": "price_probe_complete",
                "spec_0_keywords": products[0].get("keywords", ""),
                "spec_1_keywords": products[1].get("keywords", ""),
                "spec_0_min_price": round(float(minima[0]) if minima else 0.0, 2),
                "spec_0_max_price": round(float(maxima[0]) if maxima else 0.0, 2),
                "spec_1_min_price": round(
                    float(minima[1]) if len(minima) > 1 else 0.0, 2
                ),
                "spec_1_max_price": round(
                    float(maxima[1]) if len(maxima) > 1 else 0.0, 2
                ),
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
            },
            fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min≈{(float(minima[0]) if minima else 0):.2f}, max≈{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min≈{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max≈{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} − {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} − {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_probe, probe_calls)

        def _norm_band(
            lo: float, hi: float, price_range: str | None
        ) -> tuple[float, float] | None:
            band = DomainOps._clamp_price_interval(
                min(lo, hi), max(lo, hi), price_range
            )
            if band is None:
                return None
            blo, bhi = band
            if bhi <= 0:
                return None
            return (max(0.0, blo), max(0.0, bhi))

        def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
            other = 1 - sidx
            spec = products[sidx]
            band_a = _norm_band(
                threshold / 2.0,
                allowed_total - float(minima[other] or 0.0),
                spec.get("price_range"),
            )
            band_b = _norm_band(
                max(threshold - float(maxima[other] or 0.0), 0.0),
                allowed_total / 2.0,
                spec.get("price_range"),
            )
            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                lo, hi = band
                hits, calls = RetrievalOps._pull_band_listings(spec, lo, hi, limit=20)
                search_calls.extend(calls)
                bands_meta.append({"floor": round(lo, 2), "ceiling": round(hi, 2)})
                for row in hits:
                    pid = str(row.get("product_id", "")).strip()
                    if not pid or pid in seen:
                        continue
                    seen.add(pid)
                    merged.append(dict(row))
            q = spec.get("query") or spec.get("keywords") or run_ctx.query
            pids = [str(x.get("product_id", "")) for x in merged if x.get("product_id")]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            scored = ScoringOps._llm_batch_score_listings(
                q,
                merged,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            ranked_rows: list[dict[str, Any]] = []
            for ridx, (prod, sc) in enumerate(scored, start=1):
                row = dict(prod)
                row["_llm_relevance_score"] = float(sc)
                row["_rank"] = ridx
                ranked_rows.append(row)
            ranked_rows.sort(
                key=lambda r: (
                    -float(r.get("_llm_relevance_score", 0.0)),
                    int(r.get("_rank", 10000)),
                )
            )
            for ridx, row in enumerate(ranked_rows, start=1):
                row["_rank"] = ridx
            top_pid = (
                str(ranked_rows[0].get("product_id", "")).strip() if ranked_rows else ""
            )
            top_sc = (
                float(ranked_rows[0].get("_llm_relevance_score", 0.0))
                if ranked_rows
                else 0.0
            )
            return (ranked_rows, {"bands": bands_meta, "count": len(ranked_rows)})

        ranked_a, meta_a = _collect_spec_candidates(0)
        ranked_b, meta_b = _collect_spec_candidates(1)
        top_a_preview = [
            {
                "product_id": str(r.get("product_id", "")),
                "price": r.get("price"),
                "score": r.get("_llm_relevance_score"),
            }
            for r in ranked_a[:3]
        ]
        top_b_preview = [
            {
                "product_id": str(r.get("product_id", "")),
                "price": r.get("price"),
                "score": r.get("_llm_relevance_score"),
            }
            for r in ranked_b[:3]
        ]
        think_candidates = PlanningOps._compose_think_line(
            run_ctx.query,
            {
                "stage": "candidates_scored",
                "spec_0": {
                    "bands": meta_a.get("bands", []),
                    "ranked_count": meta_a.get("count", 0),
                    "top_3": top_a_preview,
                },
                "spec_1": {
                    "bands": meta_b.get("bands", []),
                    "ranked_count": meta_b.get("count", 0),
                    "top_3": top_b_preview,
                },
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
            },
            fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B ≤ {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else None
            top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else None
            fail = PlanningOps._compose_think_line(
                run_ctx.query,
                {
                    "status": "failure",
                    "note": "Could not gather voucher candidates for one or both specs.",
                    "spec_0": meta_a,
                    "spec_1": meta_b,
                    "allowed_total": round(allowed_total, 2),
                    "threshold": round(threshold, 2),
                },
                fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_scan_price_band_edges` + dual-band `_pull_band_listings` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.",
                force=True,
            )
            SupportOps._session_append_dialogue(run_ctx, fail, search_calls)
            OutputOps._session_finalize_recommendation(
                run_ctx, [EMPTY_LISTING_ID], "failure", think=fail
            )
            return
        top_a, top_b = (ranked_a[0], ranked_b[0])
        pa = float(top_a.get("price", 0) or 0.0)
        pb = float(top_b.get("price", 0) or 0.0)
        if pa + pb <= allowed_total + 1e-06:
            chosen = [top_a, top_b]
        else:

            def _best_feasible_partner(
                anchor: dict, partner_rows: list[dict]
            ) -> dict[str, Any] | None:
                ap = float(anchor.get("price", 0) or 0.0)
                for p in partner_rows:
                    if ap + float(p.get("price", 0) or 0.0) <= allowed_total + 1e-06:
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
            dedup: dict[tuple[str, str], dict[str, Any]] = {}
            for pr in pair_rows:
                apid = str(pr["a"].get("product_id") or "").strip()
                bpid = str(pr["b"].get("product_id") or "").strip()
                if not apid or not bpid:
                    continue
                dedup[apid, bpid] = pr
            pairs = list(dedup.values())
            if not pairs:
                top_a_pid = (
                    str(ranked_a[0].get("product_id", "")) if ranked_a else "none"
                )
                top_b_pid = (
                    str(ranked_b[0].get("product_id", "")) if ranked_b else "none"
                )
                top_a_price = (
                    float(ranked_a[0].get("price", 0) or 0.0) if ranked_a else 0.0
                )
                top_b_price = (
                    float(ranked_b[0].get("price", 0) or 0.0) if ranked_b else 0.0
                )
                fail = PlanningOps._compose_think_line(
                    run_ctx.query,
                    {
                        "status": "failure",
                        "note": "No feasible pair found under allowed_total.",
                        "allowed_total": round(allowed_total, 2),
                        "threshold": round(threshold, 2),
                    },
                    fallback=f"Two-spec voucher: after `_llm_batch_score_listings` ranking, no pair of SKUs had price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.",
                    force=True,
                )
                SupportOps._session_append_dialogue(run_ctx, fail, search_calls)
                OutputOps._session_finalize_recommendation(
                    run_ctx, [EMPTY_LISTING_ID], "failure", think=fail
                )
                return
            prio_spec = min(
                [0, 1], key=lambda i: (ScoringOps._spec_detail_rank(products[i]), i)
            )
            other_spec = 1 - prio_spec

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = (pr["a"], pr["b"])
                sum_sc = float(a.get("_llm_relevance_score", 0.0)) + float(
                    b.get("_llm_relevance_score", 0.0)
                )
                score_prio = float(
                    (a if prio_spec == 0 else b).get("_llm_relevance_score", 0.0)
                )
                rank_prio = int((a if prio_spec == 0 else b).get("_rank", 10000))
                score_other = float(
                    (a if other_spec == 0 else b).get("_llm_relevance_score", 0.0)
                )
                rank_other = int((a if other_spec == 0 else b).get("_rank", 10000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)

            pairs.sort(key=_pair_key, reverse=True)
            chosen = [pairs[0]["a"], pairs[0]["b"]]
        ordered_pids = [
            str(chosen[0].get("product_id", "")).strip(),
            str(chosen[1].get("product_id", "")).strip(),
        ]
        if not ordered_pids[0] or not ordered_pids[1]:
            OutputOps._session_finalize_recommendation(
                run_ctx, [EMPTY_LISTING_ID], "failure"
            )
            return
        total_price = float(chosen[0].get("price", 0) or 0.0) + float(
            chosen[1].get("price", 0) or 0.0
        )
        enriched = SupportOps._hydrate_listings_with_details(
            [{"product_id": ordered_pids[0]}, {"product_id": ordered_pids[1]}]
        )
        done_ctx: dict = {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "allowed_total": round(allowed_total, 2),
            "threshold": round(threshold, 2),
            "budget_constraint": voucher,
            "spec_candidate_meta": [meta_a, meta_b],
            "note": "Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.",
        }
        if MERGE_OPT_VOUCHER_FINAL_VERIFY and len(products) == len(enriched):
            # ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — x83af52c4 _verify_pick
            cc = [
                PlanningOps._post_pick_verification(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(products, enriched)
            ]
            done_ctx["constraint_checks"] = cc
        done = PlanningOps._compose_think_line(
            run_ctx.query,
            done_ctx,
            fallback=f"Two-spec voucher success: `_scan_price_band_edges` found min/maxi per spec, each spec used two overlapping marginal bands fused to ≤20 candidates, `_llm_batch_score_listings` ranked them, then I accepted the top pair if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}).",
        )
        SupportOps._session_append_dialogue(run_ctx, done, search_calls)
        OutputOps._session_finalize_recommendation(run_ctx, ordered_pids, "success")


class SupportOps:

    @staticmethod
    def _session_seconds_remaining() -> float:

        class _BudgetRemaining:
            __slots__ = ()

            @staticmethod
            def compute() -> float:
                if _session_monotonic_start <= 0:
                    return AGENT_DEADLINE_SEC
                return AGENT_DEADLINE_SEC - (
                    time.monotonic() - _session_monotonic_start
                )

        return _BudgetRemaining.compute()

    @staticmethod
    def _sandbox_tool_invoke(tool_name: str, params: dict) -> dict:
        global _last_tool_monotonic_ts

        class _ToolCallExecutor:
            __slots__ = ("tool_name", "params")

            def __init__(self, name: str, p: dict) -> None:
                self.tool_name = name
                self.params = p

            def _respect_gap(self) -> None:
                elapsed_since_last = time.monotonic() - _last_tool_monotonic_ts
                if elapsed_since_last < TOOL_MIN_GAP_SEC:
                    time.sleep(TOOL_MIN_GAP_SEC - elapsed_since_last)

            def _sleep_backoff(self, attempt_idx: int) -> None:
                wait_secs = TOOL_BACKOFF_BASE_SEC * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

            def _invoke(self) -> dict:
                self._respect_gap()
                attempt_idx = 0
                while True:
                    try:
                        call_result = execute_tool_call(self.tool_name, self.params)
                        _last_tool_monotonic_ts = time.monotonic()
                        return call_result
                    except Exception:
                        attempt_idx += 1
                        if attempt_idx >= TOOL_RETRY_LIMIT:
                            raise
                        self._sleep_backoff(attempt_idx)

        return _ToolCallExecutor(tool_name, params)._invoke()

    @staticmethod
    def _text_to_float(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _scrub_parsed_line(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ("keywords", "q"):
            if field in cleaned:
                cleaned[field] = RetrievalOps._scrub_search_terms(cleaned.get(field))
        return cleaned

    @staticmethod
    def _mirror_csv_token_sieve(
        raw: str | None, *, drop: frozenset[str] | None = None
    ) -> str:
        if not raw:
            return FALLBACK_SEARCH_TERM
        skip = drop or SCORING_LEXICON_SKIP
        tokens = [t for t in str(raw).lower().split() if t not in skip]
        return " ".join(tokens) if tokens else FALLBACK_SEARCH_TERM

    @staticmethod
    def _nonempty_unique_ids(ids: list) -> list[str]:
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
    def _comma_join_ids(ids: list, expected_order: list = None) -> str:
        deduped = SupportOps._nonempty_unique_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)

            def _order_rank(eid: str) -> int:
                return order_index.get(eid, fallback)

            deduped.sort(key=_order_rank)
        return ",".join(deduped) if deduped else EMPTY_LISTING_ID

    @staticmethod
    def _hydrate_listings_with_details(product_summaries: list[dict]) -> list[dict]:

        class _ListingHydrator:
            __slots__ = ("summaries",)

            def __init__(self, rows: list[dict]) -> None:
                self.summaries = rows

            def _prefetch(self) -> None:
                try:
                    RetrievalOps._batch_fetch_listing_details(
                        [str(s.get("product_id", "")) for s in self.summaries]
                    )
                except Exception:
                    pass

            def _enrich_one(self, summary: dict) -> dict:
                pid = str(summary.get("product_id", ""))
                try:
                    detail = _listing_detail_store.get(pid) or {}
                    title = summary.get("title") or (
                        detail.get("title", "") if detail else ""
                    )
                    price = summary.get("price")
                    if price is None and detail:
                        price = detail.get("price")
                    entry: dict = {"product_id": pid, "title": title, "price": price}
                    if detail:
                        norm_skus = ParsingOps._flatten_sku_variants(
                            detail.get("sku_options") or []
                        )
                        if norm_skus:
                            entry["sku_options"] = norm_skus[:3]
                        attrs = detail.get("attributes") or {}
                        if isinstance(attrs, dict) and attrs:
                            entry["attributes"] = dict(list(attrs.items())[:8])
                        svcs = (
                            detail.get("service_tags") or detail.get("services") or []
                        )
                        if isinstance(svcs, list) and svcs:
                            entry["service_tags"] = svcs[:6]
                except Exception:
                    entry = {
                        "product_id": pid,
                        "title": summary.get("title", ""),
                        "price": summary.get("price"),
                    }
                return entry

            def hydrate(self) -> list[dict]:
                self._prefetch()
                return [self._enrich_one(summary) for summary in self.summaries]

        return _ListingHydrator(product_summaries).hydrate()

    @staticmethod
    def _walk_detail_fields(detail: CatalogRow):
        return _HeuristicScoringKernel.walk_detail_fields(detail)

    @staticmethod
    def _detail_text_and_tokens(detail: CatalogRow) -> tuple[str, set[str]]:
        return _HeuristicScoringKernel.detail_text_and_tokens(detail)

    @staticmethod
    def _stale_json_brace_scanner(content: str) -> list[str]:
        return re.findall("\\{[^{}]*\\}", content or "")

    @staticmethod
    def _truncate_nested_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [SupportOps._truncate_nested_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {
                k: SupportOps._truncate_nested_strings(v, max_len)
                for k, v in value.items()
            }
        return value

    @staticmethod
    def _pack_scoring_row(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get("sku_options") or {}
        query_words = {
            w
            for w in re.findall("\\b\\w+\\b", query_text.lower())
            if len(w) > 1 and w not in SCORING_LEXICON_SKIP
        }
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {
                    w
                    for w in re.findall(
                        "\\b\\w+\\b", " ".join((str(v).lower() for v in opt.values()))
                    )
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
                bounded_attrs[str(k)[:40]] = SupportOps._truncate_nested_strings(v, 80)
        raw_title = str(product.get("title", ""))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {
            "product_id": str(product.get("product_id", "")).strip(),
            "title": title,
            "price": product.get("price"),
            "service": product.get("service", []),
            "attributes": bounded_attrs,
            "sku_options_preview": [
                SupportOps._truncate_nested_strings(o, 80) for o in sku_preview[:8]
            ],
        }

    @staticmethod
    def _stub_candidate_pool_deduplicate(
        rows: list[CatalogRow], *, score_by_id: dict[str, float] | None = None
    ) -> list[CatalogRow]:
        seen: set[str] = set()
        out: list[CatalogRow] = []
        ranked = sorted(
            rows,
            key=lambda r: -(score_by_id or {}).get(str(r.get("product_id", "")), 0.0),
        )
        for row in ranked:
            pid = str(row.get("product_id", ""))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            out.append(row)
        return out

    @staticmethod
    def _listing_detail_blob(product: dict, detail: dict | None) -> str:
        return _ReasonGroundingSuite.listing_detail_blob(product, detail)

    @staticmethod
    def _missing_reason_tokens(
        reason: str, product: dict, detail: dict | None, query_text: str
    ) -> tuple[bool, list[str]]:
        return _ReasonGroundingSuite.missing_reason_tokens(
            reason, product, detail, query_text
        )

    @staticmethod
    def _repair_reason_wording(original_reason: str, missing: list[str]) -> str:
        return _ReasonGroundingSuite.repair_reason_wording(original_reason, missing)

    @staticmethod
    def _anchor_reason_to_listing(
        result_product: dict,
        reason: str,
        relevance_score: float,
        product: dict,
        detail: dict | None,
        query_text: str,
    ) -> None:
        _ReasonGroundingSuite.anchor_reason_to_listing(
            result_product, reason, relevance_score, product, detail, query_text
        )

    @staticmethod
    def _optional_float_cast(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _spec_alternate_keywords(spec: dict, max_words: int = 10) -> str | None:
        text = str(spec.get("query") or "").strip()
        if not text:
            return None
        words = [
            w
            for w in re.findall("\\b\\w+\\b", text.lower())
            if len(w) > 1 and w not in PARSER_LEXICON_SKIP
        ]
        if not words:
            return None
        slug = " ".join(words[:max_words])
        kw = (spec.get("keywords") or "").strip()
        if not kw:
            return slug
        kw_toks = set(re.findall("\\b\\w+\\b", kw.lower()))
        sl_toks = set(re.findall("\\b\\w+\\b", slug.lower()))
        if not kw_toks or not sl_toks:
            return slug
        if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
            return None
        return slug

    @staticmethod
    def _winner_comparison_narrative(
        leader: dict, alt: dict, query: str = "", spec: dict | None = None
    ) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = SupportOps._optional_float_cast(leader.get("_llm_relevance_score"))
        alt_llm = SupportOps._optional_float_cast(alt.get("_llm_relevance_score"))
        if (
            lead_llm is not None
            and alt_llm is not None
            and (abs(lead_llm - alt_llm) > 0.01)
        ):
            parts.append(
                f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
            )
        else:
            lead_h = SupportOps._optional_float_cast(leader.get("heuristic_score"))
            alt_h = SupportOps._optional_float_cast(alt.get("heuristic_score"))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(ScoringOps._quick_relevance_score(leader, query), 1)
                    alt_h = round(ScoringOps._quick_relevance_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if (
                lead_h is not None
                and alt_h is not None
                and (abs(lead_h - alt_h) > 0.01)
            ):
                parts.append(
                    f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}"
                )
        keywords_str = str(spec.get("keywords") or query)
        qtoks = {
            w
            for w in re.findall("\\b\\w+\\b", keywords_str.lower())
            if len(w) > 1 and w not in SCORING_LEXICON_SKIP
        }
        if qtoks:
            lead_words = set(
                re.findall("\\b\\w+\\b", str(leader.get("title", "")).lower())
            )
            alt_words = set(re.findall("\\b\\w+\\b", str(alt.get("title", "")).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(
                    f"its title carries query term(s) {lead_only} that the alternative's title omits"
                )
        pr_raw = spec.get("price_range")
        if pr_raw:
            lo, hi = DomainOps._optional_price_bounds(str(pr_raw))
            lp = SupportOps._optional_float_cast(leader.get("price"))
            ap = SupportOps._optional_float_cast(alt.get("price"))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(
                        f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range"
                    )
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(
                        f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum"
                    )
        if not parts:
            lp = SupportOps._optional_float_cast(leader.get("price"))
            ap = SupportOps._optional_float_cast(alt.get("price"))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(
                    f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
                )
            else:
                parts.append(
                    "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
                )
        return "; ".join(parts)

    @staticmethod
    def _single_clause_winner_line(
        leader: dict, alternatives: list, query: str = "", spec: dict | None = None
    ) -> str:
        if not leader or not alternatives:
            return ""
        over = _aside_pick_host(str(leader.get("product_id", "") or ""), spec, query)
        reason = SupportOps._winner_comparison_narrative(leader, over or {}, query, spec)
        alt_id = over.get("product_id") if over else None
        alt_price = over.get("price") if over else ""
        return f" I prefer {_aside_ref(leader.get('product_id', ''), True)} (price={leader.get('price')}) OVER {_aside_ref(alt_id, False)} (price={alt_price}) because {reason}."

    @staticmethod
    def _runner_up_lines(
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
            others.sort(
                key=lambda p: ScoringOps._quick_relevance_score(p, query), reverse=True
            )
        except Exception:
            pass
        return [
            OutputOps._format_runner_up_line(a, query, spec, with_title=with_title)
            for a in others[:n]
        ]

    @staticmethod
    def _spec_keyword_string(spec: ParsedSpec) -> str:
        return spec.get("q") or spec.get("keywords") or FALLBACK_SEARCH_TERM

    @staticmethod
    def _rows_to_listing_ids(rows: list) -> list[str]:

        class _ListingIdCollector:
            __slots__ = ("_seen", "_out")

            def __init__(self) -> None:
                self._seen: set[str] = set()
                self._out: list[str] = []

            def absorb(self, rec: object) -> None:
                if not isinstance(rec, dict):
                    return
                pid = str(rec.get("product_id", "")).strip()
                if pid and pid not in self._seen:
                    self._seen.add(pid)
                    self._out.append(pid)

            def result(self) -> list[str]:
                return self._out

        collector = _ListingIdCollector()
        for rec in rows or []:
            collector.absorb(rec)
        return collector.result()

    @staticmethod
    def _latent_listing_id_permutation(ids: list[str]) -> list[str]:
        if len(ids) <= 1:
            return list(ids)
        return list(reversed(ids))

    @staticmethod
    def _union_listing_ids(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def _scan_band_edges_core(
        products: list, allowed_total: float, *, shop_id: str | None
    ) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f"1-{allowed_total:.0f}"
        for spec in products:
            params = RetrievalOps._listing_to_search_params(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params["shop_id"] = scoped_shop_id
            for sort_key, output in (("priceasc", minima), ("pricedesc", maxima)):
                response = SupportOps._sandbox_tool_invoke(
                    "find_product",
                    {
                        **scoped_params,
                        "price": price_window,
                        "sort": sort_key,
                        "page": 1,
                    },
                )
                calls.append(response)
                first_hit = (response.get("result") or [None])[0]
                output.append(float(first_hit.get("price", 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def _swap_margin_interval(
        sidx: int,
        n_specs: int,
        threshold: float,
        allowed_total: float,
        minima: list[float],
        maxima: list[float],
        price_range: str | None,
    ) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return DomainOps._clamp_price_interval(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def _swap_candidate_pairs(
        pool: dict, floor_score: float
    ) -> list[tuple[dict, float]]:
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

    @staticmethod
    def _attempt_cheaper_swap(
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
            alternatives = SupportOps._swap_candidate_pairs(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get("product_id", ""))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get("price", 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = ParsingOps._parse_rank_token(products[sidx].get("order"))
                richness_score = (
                    float(sidx + 1000) if richness is None else float(richness)
                )
                swap_candidates.append(
                    (float(alt_score), richness_score, sidx, dict(alt_product))
                )
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def _heuristic_shortlist(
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
            key=lambda item: ScoringOps._blended_relevance_score(
                item, query_text, parsed_spec=parsed
            ),
            reverse=True,
        )[:top_count]
        pids = [
            str(item.get("product_id", "")) for item in top if item.get("product_id")
        ]
        details = RetrievalOps._batch_fetch_listing_details(pids)
        if not top:
            return None
        llm_choice = PlanningOps._llm_pick_best_listing(
            query_text,
            top,
            details,
            only_product_type=bool(parsed.get("only_product_type", False)),
        )
        if llm_choice is not None:
            return llm_choice
        return max(
            top,
            key=lambda item: ScoringOps._blended_relevance_score(
                item,
                query_text,
                details.get(str(item.get("product_id", ""))),
                parsed_spec=parsed,
            ),
        )

    @staticmethod
    def _llm_select_merchant(
        shop_ids: list[str],
        shop_coverage: dict[str, dict[int, list[CatalogRow]]],
        specs: list[ParsedSpec],
        query: str,
    ) -> tuple[str | None, dict[int, dict]]:

        def _choose_for_shop_spec(
            shop_id: str, sidx: int, spec: ParsedSpec
        ) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get("query") or spec.get("keywords") or query
            pids = [
                str(p.get("product_id", "")) for p in products if p.get("product_id")
            ]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            chosen = PlanningOps._llm_pick_best_listing(
                search_q,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=MODEL_SLUG_BACKUP,
            )
            if chosen:
                sc = float(chosen.get("_llm_relevance_score", 0))
                return (
                    sc,
                    {
                        "product_id": str(chosen.get("product_id", "")),
                        "reason": chosen.get("_llm_reason", ""),
                        "score": sc,
                    },
                )
            return (
                0.0,
                {
                    "product_id": str(products[0].get("product_id", "")),
                    "reason": "",
                    "score": 0.0,
                },
            )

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
        return (best_shop, best_chosen)

    @staticmethod
    def _richest_spec_index(spec_indices: list[int], specs: list[ParsedSpec]) -> int:

        def _raw(spec: ParsedSpec) -> tuple[float, int, int]:
            kw_count = len((spec.get("keywords") or "").split())
            price_score = 0.0
            pr = spec.get("price_range") or ""
            if pr and "-" in pr:
                parts = pr.split("-", 1)
                lo, hi = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len(
                [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
            )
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
        return min(winners, key=lambda i: (ScoringOps._spec_detail_rank(specs[i]), i))

    @staticmethod
    def _global_heuristic_shortlist(
        spec_scored: list[list[tuple[CatalogRow, float]]], global_max: float
    ) -> dict[int, list[CatalogRow]]:
        top_by_spec: dict[int, list[CatalogRow]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def _classify_anchor_case(
        spec_scored: list[list[tuple[CatalogRow, float]]], specs: list[ParsedSpec]
    ) -> int:
        global_max = max(
            (scored[0][1] for scored in spec_scored if scored), default=0.0
        )
        if global_max <= 0:
            return 0
        top_by_spec = SupportOps._global_heuristic_shortlist(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def _sort_anchor_candidates(
        spec_scored: list[list[tuple[CatalogRow, float]]], n_specs: int, max_shops: int
    ) -> list[tuple[float, int, CatalogRow]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, CatalogRow]] = []

        def _push(entry: tuple[float, int, CatalogRow]) -> None:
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

    @staticmethod
    def _run_anchor_merchant_flow(
        specs: list[ParsedSpec],
        spec_scored: list[list[tuple[CatalogRow, float]]],
        shop_coverage: dict[str, dict[int, list[CatalogRow]]],
        query: str,
        n_specs: int,
        max_anchor_shops: int | None = None,
        is_shop_voucher: bool = False,
        voucher_budget: tuple[float, float] | None = None,
    ) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = ANCHOR_MERCHANT_CAP
        if n_specs >= 3:
            resolved, partial_ctx = PlanningOps._resolve_partial_merchant_coverage(
                specs, spec_scored, shop_coverage, query, n_specs
            )
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max(
                (scored[0][1] for scored in spec_scored if scored), default=0.0
            )
            if global_max <= 0:
                return (None, {})
            top_by_spec = SupportOps._global_heuristic_shortlist(
                spec_scored, global_max
            )
            top_indices = list(top_by_spec.keys())
            if len(top_indices) == 1:
                spec_idx = top_indices[0]
                if len(top_by_spec[spec_idx]) == 1:
                    resolution_mode = 1
                    tie_note = "Single global top-scoring product; anchoring directly."
                else:
                    resolution_mode = 2
                    tie_note = f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank."
            else:
                winning_idx = SupportOps._richest_spec_index(top_indices, specs)
                resolution_mode = 3
                tie_note = f"Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec."
            ranked_anchors = SupportOps._sort_anchor_candidates(
                spec_scored, n_specs, max_anchor_shops
            )
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(
                ranked_anchors
            ):
                if SupportOps._session_seconds_remaining() < ANCHOR_FLOW_BUDGET_SEC:
                    break
                anchor_shop = str(anchor.get("shop_id", ""))
                if not anchor_shop:
                    continue
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get("product_id", ""))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = PlanningOps._pick_best_in_merchant(
                        specs[sidx], anchor_shop, query
                    )
                    if not best:
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get("product_id", ""))
                    filled.append(
                        {
                            "spec_idx": sidx,
                            "keywords": specs[sidx].get("keywords", ""),
                            "product_id": str(best.get("product_id", "")),
                            "title": best.get("title", ""),
                            "price": best.get("price"),
                            "llm_reason": best.get("_llm_reason", ""),
                        }
                    )
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    run_ctx = {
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
                    return (resolved_loop, run_ctx)
            return (None, {})
        _ANCHOR_V2_TOP_N = 5
        score_floor = DUAL_SPEC_SCORE_FLOOR if is_shop_voucher else MERCHANT_SCORE_FLOOR
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for prod, sc in scored:
                sid = str(prod.get("shop_id") or "").strip()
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
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[CatalogRow]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[CatalogRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = DomainOps._clip_spec_to_budget(spec, allowed_total)
                if iw is not None:
                    price_override = DomainOps._band_to_api_price_str(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = DomainOps._shop_scoped_spec_search(
                    spec, shop_id, page=1, limit=10, price_override=price_override
                )
                for h in hits:
                    pid = str(h.get("product_id", ""))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[CatalogRow, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get("query") or spec.get("keywords") or query
            pids = [str(p.get("product_id", "")) for p in cands if p.get("product_id")]
            details = RetrievalOps._batch_fetch_listing_details(pids)
            scored_pairs = ScoringOps._llm_batch_score_listings(
                search_q,
                cands,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[CatalogRow]] = [
            [p for p, _ in scored] for scored in anchor_spec_scored
        ]
        anchor_shop_cov = DomainOps._group_listings_by_shop(anchor_filtered)
        anchor_full_shops = [
            sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs
        ]
        if not anchor_full_shops:
            return (None, {})
        preranked = ScoringOps._rank_merchants_by_coverage(
            anchor_full_shops, anchor_shop_cov, specs, query
        )
        top_pool = preranked[:MERCHANT_TOP_K]
        shop_id, chosen = SupportOps._llm_select_merchant(
            top_pool, anchor_shop_cov, specs, query
        )
        chosen_ids = [
            chosen[sidx]["product_id"] for sidx in range(n_specs) if sidx in chosen
        ]
        if not (shop_id and len(chosen_ids) == n_specs):
            return (None, {})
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
                    pr = DomainOps._listing_numeric_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        run_ctx = {
            "resolution_mode": 5,
            "anchor_shops_selected": selected_shops,
            "anchor_full_shops_count": len(anchor_full_shops),
            "anchor_attempt": 1,
            "tie_note": f"Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.",
            "anchor": {"shop_id": shop_id, "spec_idx": None},
            "filled_specs": [
                {
                    "spec_idx": sidx,
                    "keywords": specs[sidx].get("keywords", ""),
                    "product_id": chosen[sidx]["product_id"],
                    "reason": chosen[sidx].get("reason", ""),
                    "score": chosen[sidx].get("score", 0.0),
                }
                for sidx in range(n_specs)
                if sidx in chosen
            ],
        }
        return (list(chosen_ids), run_ctx)

    @staticmethod
    def _unused_anchor_candidate_shuffle(
        anchors: list[tuple[float, int, CatalogRow]], *, seed: int = 0
    ) -> list[tuple[float, int, CatalogRow]]:
        if len(anchors) <= 1:
            return list(anchors)
        offset = abs(int(seed)) % len(anchors)
        rotated = anchors[offset:] + anchors[:offset]
        return sorted(rotated, key=lambda row: (-float(row[0]), int(row[1])))

    @staticmethod
    def _constraint_coverage_ratio(
        product: dict, detail: dict | None, constraints: dict
    ) -> float:
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get("title", "")).lower()
        haystack.update(re.findall("\\b\\w+\\b", title))
        if isinstance(detail, dict):
            for _k, vs in (detail.get("attributes") or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall("\\b\\w+\\b", str(v).lower()))
            for _sid, opts in (detail.get("sku_options") or {}).items():
                if isinstance(opts, dict):
                    for _k, v in opts.items():
                        haystack.update(re.findall("\\b\\w+\\b", str(v).lower()))
        matched = 0
        for _k, v in constraints.items():
            value_tokens = re.findall("\\b\\w+\\b", str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched += 1
        return matched / max(len(constraints), 1)

    @staticmethod
    def _constraint_coverage_low(
        spec: dict, best: dict | None, *, detail: dict | None = None
    ) -> bool:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py
        if not MERGE_OPT_ATTR_DOUBT_FAST_ACCEPT:
            return False
        if not best:
            return False
        constraints = spec.get("constraints") or {}
        if not (isinstance(constraints, dict) and len(constraints) >= 2):
            return False
        pid = str(best.get("product_id", "") or "")
        if detail is None:
            detail = _listing_detail_store.get(pid)
        cov = SupportOps._constraint_coverage_ratio(best, detail, constraints)
        return cov < MERGE_ATTR_DOUBT_COVERAGE_MAX

    @staticmethod
    def _parallel_map_specs(n_specs: int, fn: Callable[[int], Any]) -> list[Any]:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py
        if not MERGE_OPT_PARALLEL_SHOP_SCORING or n_specs <= 1:
            return [fn(i) for i in range(n_specs)]
        workers = min(n_specs, MERGE_PARALLEL_SHOP_MAX_WORKERS)
        slot: list[Any | None] = [None] * n_specs
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(fn, i): i for i in range(n_specs)}
            for fut in as_completed(futures):
                slot[futures[fut]] = fut.result()
        return slot

    @staticmethod
    def execute_agent_session(
        run_ctx: "_AgentRunContext", problem_data: dict
    ) -> list[dict]:
        global _session_monotonic_start, _listing_detail_store, _last_tool_monotonic_ts

        class _PipelineSession:
            __slots__ = ("run_ctx", "problem_data")

            def __init__(self, ctx_inner: "_AgentRunContext", data: dict) -> None:
                self.run_ctx = ctx_inner
                self.problem_data = data

            def reset_session_globals(self) -> None:
                self.problem_data = ValidationOps._normalize_problem_envelope(
                    self.problem_data
                )
                self.run_ctx.steps = []
                self.run_ctx.query = self.problem_data.get("query", "")

            def prime_tooling_state(self) -> None:
                global _session_monotonic_start, _listing_detail_store, _last_tool_monotonic_ts
                _session_monotonic_start = time.monotonic()
                _last_tool_monotonic_ts = 0.0
                _listing_detail_store = {}
                _ProxyCallLedger.trace_reset()
                _aside_reset()

            def execute_main_pipeline(self) -> None:
                task_type = RetrievalOps._detect_query_task_kind(self.run_ctx.query)
                if task_type == "product":
                    _jasper_run_product_path(self.run_ctx, self.problem_data)
                    return
                params = RetrievalOps._llm_query_snapshot(self.run_ctx.query, task_type)
                products_info = params.get("products", [])
                keyword_list = [
                    e.get("keywords") or e.get("q", "") for e in products_info
                ]
                price_list = [e.get("price_range") for e in products_info]
                service_list = [e.get("service") for e in products_info]
                init_fallback = PlanningOps._compose_parse_narration_fallback(
                    task_type, self.run_ctx, keyword_list, price_list, service_list
                )
                init_ctx: dict = {
                    "keywords": keyword_list,
                    "price_constraints": price_list,
                    "service_filters": service_list,
                }
                if products_info and bool(products_info[0].get("only_product_type")):
                    init_ctx["only_product_type"] = True
                    init_ctx["only_product_type_reason"] = TYPE_ONLY_RATIONALE
                if params.get("voucher"):
                    voucher_info = params["voucher"]
                    init_ctx["budget_constraint"] = {
                        "discount_type": voucher_info.get("discount_type"),
                        "discount_value": voucher_info.get("discount_value"),
                        "threshold": voucher_info.get("threshold"),
                        "cap": voucher_info.get("cap"),
                        "budget": voucher_info.get("budget"),
                    }
                SupportOps._session_append_dialogue(
                    self.run_ctx,
                    PlanningOps._compose_think_line(
                        self.run_ctx.query, init_ctx, fallback=init_fallback
                    ),
                    [],
                )
                PlanningOps._route_parsed_task(self.run_ctx, task_type, params)

            def record_fatal_pipeline_error(self) -> None:
                try:
                    OutputOps._session_finalize_recommendation(
                        self.run_ctx, [EMPTY_LISTING_ID], "failure"
                    )
                except Exception:
                    self.run_ctx.steps.append(
                        create_dialogue_step(
                            "Done.",
                            [],
                            "Done.",
                            self.run_ctx.query,
                            len(self.run_ctx.steps) + 1,
                        )
                    )

            def ensure_non_empty_steps(self) -> None:
                if not self.run_ctx.steps:
                    self.run_ctx.steps.append(
                        create_dialogue_step(
                            "Done.", [], "Done.", self.run_ctx.query, 1
                        )
                    )

            def emit_completion_trace(self) -> None:
                _ProxyCallLedger.attach_to_steps(self.run_ctx.steps)

        sess = _PipelineSession(run_ctx, problem_data)
        sess.prime_tooling_state()
        sess.reset_session_globals()
        try:
            sess.execute_main_pipeline()
        except Exception:
            sess.record_fatal_pipeline_error()
        sess.ensure_non_empty_steps()
        sess.emit_completion_trace()
        return run_ctx.steps

    @staticmethod
    def _session_append_dialogue(
        run_ctx, think: str, tool_results: list, response: str = ""
    ) -> None:
        compact = [TelemetryOps._compact_tool_trace(tc) for tc in tool_results or []]
        run_ctx.steps.append(
            create_dialogue_step(
                think, compact, response, run_ctx.query, len(run_ctx.steps) + 1
            )
        )

    @staticmethod
    def _session_bidir_two_spec(
        run_ctx,
        specs: list[ParsedSpec],
        spec_scored: list[list[tuple[CatalogRow, float]]],
        cand_ids_by_spec: list[list[str]],
        all_cand_ids: list[str],
        voucher_budget: tuple[float, float] | None = None,
    ) -> _MerchantResolutionBundle | None:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [
            ScoringOps._dedupe_pairs_by_merchant(spec_scored[0]),
            ScoringOps._dedupe_pairs_by_merchant(spec_scored[1]),
        ]
        score_maps = [
            {
                str(p.get("product_id") or "").strip(): float(sc)
                for p, sc in spec_scored[i]
            }
            for i in range(2)
        ]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = DomainOps._shop_ids_by_pair_scores(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:DUAL_SPEC_MERCHANT_K]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = DomainOps._leading_shops_two_spec(
                    pairs_a, DUAL_SPEC_MERCHANT_K
                )
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = DomainOps._multi_spec_shop_pool(
                    other_spec, shop_ids, DUAL_SPEC_BIDIR_CAP
                )
                if not pool_other:
                    continue
                oq = (
                    other_spec.get("query")
                    or other_spec.get("keywords")
                    or run_ctx.query
                )
                opids = [
                    str(p.get("product_id", ""))
                    for p in pool_other
                    if p.get("product_id")
                ]
                details_o = RetrievalOps._batch_fetch_listing_details(opids)
                mc_o = min(DUAL_SPEC_BIDIR_CAP, len(pool_other))
                pick_other = PlanningOps._llm_pick_best_listing(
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
                            key=lambda pr: sm_other.get(
                                str(pr.get("product_id") or "").strip(), 0.0
                            ),
                        )
                    )
                    opid = str(pick_other.get("product_id") or "").strip()
                    pick_other["_llm_relevance_score"] = float(sm_other.get(opid, 0.0))
                shop_win = str(pick_other.get("shop_id") or "").strip()
                if not shop_win:
                    continue
                if voucher_budget is not None:
                    _, v_allow = voucher_budget
                    ap_first = DomainOps._listing_numeric_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = DomainOps._clip_spec_to_budget(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    lo, hi = iw
                    price_str = DomainOps._band_to_api_price_str(lo, hi)
                    pool_anchor = DomainOps._shop_scoped_spec_search(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=DUAL_SPEC_BIDIR_CAP,
                        price_override=price_str,
                    )
                    if not pool_anchor:
                        pool_anchor = DomainOps._shop_scoped_spec_search(
                            anchor_spec,
                            shop_win,
                            page=1,
                            limit=DUAL_SPEC_BIDIR_CAP,
                            omit_service_from_api=True,
                            price_override=price_str,
                        )
                else:
                    pool_anchor = DomainOps._shop_scoped_spec_search(
                        anchor_spec, shop_win, page=1, limit=DUAL_SPEC_BIDIR_CAP
                    )
                    if not pool_anchor:
                        pool_anchor = DomainOps._shop_scoped_spec_search(
                            anchor_spec,
                            shop_win,
                            page=1,
                            limit=DUAL_SPEC_BIDIR_CAP,
                            omit_service_from_api=True,
                        )
                if not pool_anchor:
                    continue
                aq = (
                    anchor_spec.get("query")
                    or anchor_spec.get("keywords")
                    or run_ctx.query
                )
                apids = [
                    str(p.get("product_id", ""))
                    for p in pool_anchor
                    if p.get("product_id")
                ]
                details_a = RetrievalOps._batch_fetch_listing_details(apids)
                mc_a = min(DUAL_SPEC_BIDIR_CAP, len(pool_anchor))
                pick_anchor = PlanningOps._llm_pick_best_listing(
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
                            key=lambda pr: sm_anchor.get(
                                str(pr.get("product_id") or "").strip(), 0.0
                            ),
                        )
                    )
                    apid = str(pick_anchor.get("product_id") or "").strip()
                    pick_anchor["_llm_relevance_score"] = float(
                        sm_anchor.get(apid, 0.0)
                    )
                if anchor_idx == 0:
                    p0, p1 = (pick_anchor, pick_other)
                else:
                    p0, p1 = (pick_other, pick_anchor)
                if voucher_budget is not None:
                    v_thr, v_allow = voucher_budget
                    pr0 = DomainOps._listing_numeric_price(p0)
                    pr1 = DomainOps._listing_numeric_price(p1)
                    if pr0 is None or pr1 is None:
                        continue
                    if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                        continue
                s0 = float(p0.get("_llm_relevance_score", 0) or 0)
                s1 = float(p1.get("_llm_relevance_score", 0) or 0)
                shop_id = str(
                    p0.get("shop_id") or shop_win or p1.get("shop_id") or ""
                ).strip()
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
        shop_pick = str(
            best.get("shop_id") or p0.get("shop_id") or p1.get("shop_id") or ""
        ).strip()
        total_sc = float(best["sum_scores"])
        enriched = SupportOps._hydrate_listings_with_details(
            [{"product_id": pid} for pid in resolved_pids]
        )
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        DomainOps._session_complete_multi_product(run_ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                PlanningOps._post_pick_verification(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            p0a, p1a = (d["p0"], d["p1"])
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
            "note": f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {DUAL_SPEC_MERCHANT_K} shops, cross pool ≤{DUAL_SPEC_BIDIR_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.",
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
        think_bidir = PlanningOps._compose_think_line(
            run_ctx.query,
            ctx_bidir,
            fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {DUAL_SPEC_BIDIR_CAP}), then `_llm_pick_best_listing` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.",
        )
        SupportOps._session_append_dialogue(run_ctx, think_bidir, [])
        return _MerchantResolutionBundle(
            shop_id=str(shop_pick),
            product_ids=list(resolved_pids),
            think=think_bidir,
            leader_products=list(leaders),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )

    @staticmethod
    def _backfill_empty_spec_scores(
        spec_scored: list[list[tuple[CatalogRow, float]]],
        scored_pairs_by_spec: list[list[tuple[CatalogRow, float]]],
        *,
        hard_floor: float,
        soft_floor: float,
        min_keep: int = 3,
    ) -> list[list[tuple[CatalogRow, float]]]:
        out: list[list[tuple[CatalogRow, float]]] = []
        for filtered, all_scored in zip(spec_scored, scored_pairs_by_spec):
            if filtered:
                out.append(filtered)
                continue
            soft = [(p, sc) for p, sc in all_scored if float(sc) >= soft_floor]
            if soft:
                out.append(soft)
                continue
            if all_scored:
                ranked = sorted(all_scored, key=lambda row: -float(row[1]))
                out.append(ranked[: max(min_keep, min(len(ranked), 5))])
                continue
            out.append([])
        return out



ListingRow = dict[str, Any]
SpecEntry = dict[str, Any]



_JASPER_CHUTES_MODELS: dict[str, Any] = {
    "PRODUCT_PARSE_": "deepseek-ai/DeepSeek-V3.1-TEE",
    "VOUCHER_PARSE_": "deepseek-ai/DeepSeek-V3.1-TEE",
    "PRODUCT_RANK_": "deepseek-ai/DeepSeek-V3-0324-TEE",
    "FINAL_FALLBAC_": "google/gemma-4-31B-turbo-TEE",
    "BACKUP_LLM_": "deepseek-ai/DeepSeek-V3.1-TEE",
    "SHOP_PARSE_": "deepseek-ai/DeepSeek-V3.1-TEE",
    "PICK_CHAIN": ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE"],
    "SCORE_CHAIN": ["deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "google/gemma-4-31B-turbo-TEE"],
}

_JASPER_OPENROUTER_MODELS: dict[str, Any] = {
    "PRODUCT_PARSE_": "deepseek/deepseek-v3.2",
    "VOUCHER_PARSE_": "deepseek/deepseek-v3.2",
    "FINAL_FALLBAC_": "google/gemma-4-31b-it",
    "PRODUCT_RANK_": "deepseek/deepseek-v3.2",
    "BACKUP_LLM_": "deepseek/deepseek-chat-v3.1",
    "SHOP_PARSE_": "deepseek/deepseek-v3.2",
    "PICK_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1"],
    "SCORE_CHAIN": ["deepseek/deepseek-chat-v3.1", "deepseek/deepseek-v3.2", "google/gemma-4-31b-it"],
}

_JASPER_MODEL_REGISTRY: dict[str, dict] = {
    "chutes": _JASPER_CHUTES_MODELS,
    "openrouter": _JASPER_OPENROUTER_MODELS,
}


class JasperModelRegistry:

    @staticmethod
    def active_provider() -> str:
        return getenv("INFERENCE_PROVIDER", "openrouter")

    @staticmethod
    def lookup_model(key: str) -> str:
        provider = JasperModelRegistry.active_provider()
        registry = _JASPER_MODEL_REGISTRY.get(provider) or _JASPER_OPENROUTER_MODELS
        return registry[key]

    @staticmethod
    def fallback_chain(model: str) -> list[str]:
        sandbox = getenv("SANDBOX_MODEL")
        return [sandbox] if sandbox else [model, PRODUCT_RANK_, FINAL_FALLBAC_]

    @staticmethod
    def elect_model_seq() -> list[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox]
        provider_models = _JASPER_MODEL_REGISTRY.get(JasperModelRegistry.active_provider()) or _JASPER_OPENROUTER_MODELS
        return provider_models["PICK_CHAIN"]

    @staticmethod
    def score_model_seq() -> list[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox]
        provider_models = _JASPER_MODEL_REGISTRY.get(JasperModelRegistry.active_provider()) or _JASPER_OPENROUTER_MODELS
        return provider_models["SCORE_CHAIN"]


def _jasper_active_provider() -> str:
    return JasperModelRegistry.active_provider()


def _jasper_lookup_model(key: str) -> str:
    return JasperModelRegistry.lookup_model(key)




_JASPER_RX_MULTI_SPLIT = re.compile(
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
_JASPER_RX_BUDGET_ANCHOR = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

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

@dataclass(frozen=True)
class JasperWorkbenchConfig:
    session_timeout_sec: float = 250.0
    sentinel_pid: str = "0"
    default_query: str = "product"
    search_api_path: str = "/search/find_product"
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
    price_divisor: int = 100_000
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


_JASPER_CFG = JasperWorkbenchConfig()
SESSION_TIMEOUT_SEC = _JASPER_CFG.session_timeout_sec
SENTINEL_PID = _JASPER_CFG.sentinel_pid
DEFAULT_QUERY = _JASPER_CFG.default_query
SEARCH_API_PATH = _JASPER_CFG.search_api_path
MAX_RPM = _JASPER_CFG.max_rpm
RATE_WINDOW_SECS = _JASPER_CFG.rate_window_secs
MIN_CALL_INTERVAL_SECS = _JASPER_CFG.min_call_interval_secs
API_GAP_SECS = _JASPER_CFG.api_gap_secs
API_MAX_RETRIES = _JASPER_CFG.api_max_retries
API_BACKOFF_SECS = _JASPER_CFG.api_backoff_secs
LLM_RETRY_MAX = _JASPER_CFG.llm_retry_max
RESULT_TRIM_MAX = _JASPER_CFG.result_trim_max
FAST_ACCEPT_SCORE = _JASPER_CFG.fast_accept_score
LOW_JUDGE_SCORE = _JASPER_CFG.low_judge_score
PRODUCT_PROBE_ELAPSED_MAX = _JASPER_CFG.product_probe_elapsed_max
PRODUCT_FINALISE_ELAPSED_MAX = _JASPER_CFG.product_finalise_elapsed_max
POOL_LIMIT = _JASPER_CFG.pool_limit
PRICE_DIVISOR = _JASPER_CFG.price_divisor
SHOP_SCORE_MIN = _JASPER_CFG.shop_score_min
SHOP_TOP_N = _JASPER_CFG.shop_top_n
ANCHOR_SHOP_LIMIT = _JASPER_CFG.anchor_shop_limit
ANCHOR_TIMEOUT_SEC = _JASPER_CFG.anchor_timeout_sec
TWO_SPEC_TOP_SHOPS = _JASPER_CFG.two_spec_top_shops
TWO_SPEC_BIDIR_POOL_CAP = _JASPER_CFG.two_spec_bidir_pool_cap
TWO_SPEC_COLLECT_CAP = _JASPER_CFG.two_spec_collect_cap
TWO_SPEC_SCORE_FLOOR = _JASPER_CFG.two_spec_score_floor
THREE_SPEC_TOP_SHOPS = _JASPER_CFG.three_spec_top_shops
THREE_SPEC_POOL_CAP = _JASPER_CFG.three_spec_pool_cap
THREE_SPEC_PER_SHOP_LIMIT = _JASPER_CFG.three_spec_per_shop_limit
THREE_SPEC_COLLECT_CAP = _JASPER_CFG.three_spec_collect_cap
SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
RANK_SKIP_SHOP_ID = _JASPER_CFG.rank_skip_shop_id
RANK_SKIP_NO_OTHER_SPEC_HIT = _JASPER_CFG.rank_skip_no_other_spec_hit
RANK_SKIP_ANCHOR_PRICE = _JASPER_CFG.rank_skip_anchor_price
RANK_SKIP_VOUCHER_BAND = _JASPER_CFG.rank_skip_voucher_band
RANK_SKIP_VOUCHER_PRICE_HIT = _JASPER_CFG.rank_skip_voucher_price_hit
VOUCHER_SCORE_FLOOR = _JASPER_CFG.voucher_score_floor
MIN_SWAP_DELTA = _JASPER_CFG.min_swap_delta
BUDGET_SWAP_LIMIT = _JASPER_CFG.budget_swap_limit
PRODUCT_TASK_SHORTLIST = _JASPER_CFG.product_task_shortlist
PRODUCT_BATCH_SCORE_CAP = _JASPER_CFG.product_batch_score_cap
PRODUCT_ENABLE_SELF_CONSISTENCY = _JASPER_CFG.product_enable_self_consistency
PRODUCT_SELF_CONSISTENCY_GAP = _JASPER_CFG.product_self_consistency_gap

ONLY_TYPE_NOTE: str = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)


_JASPER_PROMPT_PREAMBLE = (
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

PROMPT_PARSE_PRODUCT = _JASPER_PROMPT_PREAMBLE + (
        'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
    )

PROMPT_PARSE_SHOP = _JASPER_PROMPT_PREAMBLE + (
        'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    )

PROMPT_PARSE_VOUCHER = _JASPER_PROMPT_PREAMBLE + (
        'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
    )

PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'



PRODUCT_PARSE_  = _jasper_lookup_model("PRODUCT_PARSE_")
VOUCHER_PARSE_  = _jasper_lookup_model("VOUCHER_PARSE_")
PRODUCT_RANK_   = _jasper_lookup_model("PRODUCT_RANK_")
FINAL_FALLBAC_  = _jasper_lookup_model("FINAL_FALLBAC_")
BACKUP_LLM_     = _jasper_lookup_model("BACKUP_LLM_")
SHOP_PARSE_     = _jasper_lookup_model("SHOP_PARSE_")



_JASPER_ACL_EVENT_FIELDS = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)
_jasper_acl_local = threading.local()


class JasperTraceLedger:

    @staticmethod
    def reset() -> None:
        setattr(_jasper_acl_local, "events", [])

    @staticmethod
    def events() -> list[dict]:
        event_buf = getattr(_jasper_acl_local, "events", None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(_jasper_acl_local, "events", fresh)
        return fresh

    @staticmethod
    def _extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return None, None
        usage_block = response.get("usage")
        if not isinstance(usage_block, dict):
            return None, None
        return usage_block.get("completion_tokens"), usage_block

    @staticmethod
    def _extract_pids(path: str, response: Any) -> list[str]:
        if SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        return [
            str(rec["product_id"])
            for rec in response
            if isinstance(rec, dict) and rec.get("product_id")
        ]

    @staticmethod
    def record(
        kind: str,
        method: str,
        path: str,
        elapsed_ms: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        completion_tokens, usage_block = JasperTraceLedger._extract_usage(response)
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
        pids = JasperTraceLedger._extract_pids(path, response)
        if pids:
            event["result_product_ids"] = pids
            _aside_note_ids(pids)
        JasperTraceLedger.events().append(event)

    @staticmethod
    def attach(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [
            row for row in (
                {k: ev[k] for k in _JASPER_ACL_EVENT_FIELDS if k in ev}
                for ev in JasperTraceLedger.events()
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


def _jasper_trace_reset() -> None:
    JasperTraceLedger.reset()


def _jasper_acl_get_events() -> list[dict]:
    return JasperTraceLedger.events()


def _jasper_acl_extract_usage(response: Any) -> tuple[int | None, dict | None]:
    return JasperTraceLedger._extract_usage(response)


def _jasper_acl_extract_pids(path: str, response: Any) -> list[str]:
    return JasperTraceLedger._extract_pids(path, response)


def _jasper_acl_record(*args, **kwargs) -> None:
    JasperTraceLedger.record(*args, **kwargs)


def _jasper_trace_attach(steps: list[dict]) -> None:
    JasperTraceLedger.attach(steps)




class JasperRateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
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

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)


_jasper_rpm_acquire = JasperRateLimiter(MAX_RPM, RATE_WINDOW_SECS, MIN_CALL_INTERVAL_SECS).acquire




class JasperTracedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any = None, json_data: Any = None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == "POST":
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            JasperTraceLedger.record(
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


_jasper_llm_transport = _inference_proxy
_jasper_search_transport = _catalog_proxy


def _jasper_rate_limited_search_get(path: str, params: dict | None = None):
    _jasper_rpm_acquire()
    return _jasper_search_transport.get(path, params)



_jasper_pipeline_start: float = 0.0
_jasper_detail_cache: dict[str, dict] = {}
_jasper_last_tool_call_ts: float = 0.0


def _jasper_budget_sec_left() -> float:
    return JasperRuntimeBoard.budget_sec_left()




def _jasper_call_api(tool_name: str, params: dict) -> dict:
    return JasperRuntimeBoard.call_api(tool_name, params)







class JasperLexicon:
    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys(
            tok for tok in re.findall(r"\b\w+\b", query_text.lower())
            if len(tok) > 1 and tok not in RANK_STOPWORDS
        ))

    @staticmethod
    def is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith("s") else f"{word}s"
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))

    @staticmethod
    def is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)

    @staticmethod
    def title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if _jasper_is_title_direct_match(w, title_words):
                score += 2
            elif _jasper_is_title_partial_match(w, title_words):
                score += 1
            if any(ch.isdigit() for ch in w) and w in title:
                score += 2
        return score

    @staticmethod
    def parse_json_str(content: str) -> dict | None:
        cleaned = re.sub(r"<think(?:ing)?>.*?</think(?:ing)?>", "", content, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub(r"<reasoning>.*?</reasoning>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub(r"```json?\s*|```\s*", "", cleaned).strip()
        try:
            out = json.loads(cleaned)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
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
        brace_match = re.search(r"\{.*\}", content, re.DOTALL)
        if brace_match:
            try:
                out = json.loads(brace_match.group())
                if isinstance(out, dict):
                    return out
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [_jasper_clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: _jasper_clip_strings(v, max_len) for k, v in value.items()}
        return value


class JasperRubric:
    @staticmethod
    def iter_detail_key_values(detail: ListingRow):
        for key, vals in (detail.get("attributes") or {}).items():
            yield key, vals
        for opts in (detail.get("sku_options") or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail(detail: ListingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get("attributes") or {}).items():
            tokens.append(key.replace("_", " "))
            for value in (values if isinstance(values, list) else [values]):
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
        for key, value in _jasper_iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace("_", " "), text))
            exact_vals.add(text)
        return " ".join(tokens).lower(), exact_vals

    @staticmethod
    def attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = _jasper_flatten_detail(detail)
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

    @staticmethod
    def case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get("attributes") or {}).items():
            attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
            for value in (vals if isinstance(vals, list) else [vals]):
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall(r"\b\w+\b", text))
        for key, value in _jasper_iter_detail_key_values({"attributes": {}, "sku_options": detail.get("sku_options") or {}}):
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

    @staticmethod
    def heuristic_score(
        product: ListingRow,
        query_text: str,
        detail: ListingRow | None = None,
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        qw = _jasper_tokenize_query(query_text)
        score = _jasper_title_hit_score(qw, title_words, title)
        if detail:
            score += _jasper_attr_score(qw, detail)
        return score

    @staticmethod
    def composite_score(
        product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        qw = _jasper_tokenize_query(query_text)
        spec = parsed_spec or {}
        score = _jasper_title_hit_score(qw, title_words, title)

        price_val = product.get("price")
        price_range_str = spec.get("price_range")
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = _jasper_parse_price_str(price_range_str)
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
            score += _jasper_case_attr_score(qw, detail)
        return score

    @staticmethod
    def safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(_jasper_composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None


class JasperPricecraft:
    @staticmethod
    def parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return None, None
        left_raw, sep, right_raw = price_range.partition("-")
        if not sep:
            return None, None
        left, right = left_raw.strip(), right_raw.strip()
        return (_jasper_float_or_none(left) if left else None), (_jasper_float_or_none(right) if right else None)

    @staticmethod
    def parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return None, None
        s = str(price_range).strip()
        if "-" not in s:
            v = _jasper_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index("-")
        lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
        return (_jasper_float_or_none(lo_part) if lo_part else None), (_jasper_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def voucher_ceiling(voucher: dict) -> float | None:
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

    @staticmethod
    def numeric_product_price(product: ListingRow) -> float | None:
        try:
            v = product.get("price")
            if v is None:
                return None
            x = float(v)
            if x != x or x < 0:  
                return None
            return x
        except (TypeError, ValueError):
            return None

    @staticmethod
    def complement_voucher_price_window(
        other_spec: SpecEntry,
        anchor_price: float,
        threshold: float,
        allowed_total: float,
    ) -> tuple[float, float] | None:
        v_lo, v_hi = max(0.0, threshold - anchor_price), allowed_total - anchor_price
        if v_hi < v_lo - 1e-9:
            return None
        orig_lo, orig_hi = _jasper_parse_price_opt(other_spec.get("price_range"))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-9 else None

    @staticmethod
    def intersect_spec_price_with_budget_cap(
        spec: SpecEntry,
        cap_hi: float,
    ) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = _jasper_parse_price_opt(spec.get("price_range"))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-9 else None

    @staticmethod
    def price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"

    @staticmethod
    def hits_in_price_window(
        hits: list[ListingRow],
        lo: float,
        hi: float,
    ) -> list[ListingRow]:
        return [
            p for p in hits
            if (pr := _jasper_numeric_product_price(p)) is not None
            and lo - 1e-9 <= pr <= hi + 1e-9
        ]

    @staticmethod
    def clip_band(
        floor: float,
        ceiling: float,
        price_range: str | None,
    ) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = _jasper_parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return lo, hi


class JasperListingTidy:
    @staticmethod
    def float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == "default":
            return None
        parts = [p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"]
        return ",".join(parts) or None

    @staticmethod
    def norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {"discount_type": src.get("discount_type", "percentage")}
        for field in ("discount_value", "threshold", "cap", "budget"):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return DEFAULT_QUERY
        unique_tokens = list(dict.fromkeys(
            tok for tok in text.lower().split()
            if tok not in RANK_STOPWORDS
        ))
        return " ".join(unique_tokens) if unique_tokens else DEFAULT_QUERY

    @staticmethod
    def clean_product_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ("keywords", "q"):
            if field in cleaned:
                cleaned[field] = _jasper_clean_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def clean_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get("products") or []
        cleaned_products = [
            _jasper_clean_product_entry(p) for p in raw_products if isinstance(p, dict)
        ]
        if cleaned_products:
            out["products"] = cleaned_products
        return out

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
    def unique_nonempty_ids(ids: list) -> list[str]:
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
    def join_ids(ids: list, expected_order: list = None) -> str:
        deduped = _jasper_unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ",".join(deduped) if deduped else SENTINEL_PID



_jasper_tokenize_query = JasperLexicon.tokenize_query
_jasper_is_title_direct_match = JasperLexicon.is_title_direct_match
_jasper_is_title_partial_match = JasperLexicon.is_title_partial_match
_jasper_title_hit_score = JasperLexicon.title_hit_score
_jasper_parse_json_str = JasperLexicon.parse_json_str
_jasper_clip_strings = JasperLexicon.clip_strings
_jasper_iter_detail_key_values = JasperRubric.iter_detail_key_values
_jasper_flatten_detail = JasperRubric.flatten_detail
_jasper_attr_score = JasperRubric.attr_score
_jasper_case_attr_score = JasperRubric.case_attr_score
_jasper_heuristic_score = JasperRubric.heuristic_score
_jasper_composite_score = JasperRubric.composite_score
_jasper_safe_score = JasperRubric.safe_score
_jasper_coerce_optional_float = JasperRubric.coerce_optional_float
_jasper_parse_price_str = JasperPricecraft.parse_price_str
_jasper_parse_price_opt = JasperPricecraft.parse_price_opt
_jasper_voucher_ceiling = JasperPricecraft.voucher_ceiling
_jasper_numeric_product_price = JasperPricecraft.numeric_product_price
_jasper_complement_voucher_price_window = JasperPricecraft.complement_voucher_price_window
_jasper_intersect_spec_price_with_budget_cap = JasperPricecraft.intersect_spec_price_with_budget_cap
_jasper_price_lo_hi_to_find_str = JasperPricecraft.price_lo_hi_to_find_str
_jasper_hits_in_price_window = JasperPricecraft.hits_in_price_window
_jasper_clip_band = JasperPricecraft.clip_band
_jasper_float_or_none = JasperListingTidy.float_or_none
_jasper_normalise_service = JasperListingTidy.normalise_service
_jasper_norm_voucher = JasperListingTidy.norm_voucher
_jasper_clean_keywords = JasperListingTidy.clean_keywords
_jasper_clean_product_entry = JasperListingTidy.clean_product_entry
_jasper_clean_search_params = JasperListingTidy.clean_search_params
_jasper_deduplicate = JasperListingTidy.deduplicate
_jasper_unique_nonempty_ids = JasperListingTidy.unique_nonempty_ids
_jasper_join_ids = JasperListingTidy.join_ids



from dataclasses import dataclass as _jasper_dataclass, field as _jasper_field


class JasperRuntimeBoard:

    @staticmethod
    def llm_transport():
        return _jasper_llm_transport

    @staticmethod
    def search_transport():
        return _jasper_search_transport

    @staticmethod
    def rpm_acquire():
        return _jasper_rpm_acquire()

    @staticmethod
    def detail_cache() -> dict:
        return _jasper_detail_cache

    @staticmethod
    def pipeline_start() -> float:
        return _jasper_pipeline_start

    @staticmethod
    def budget_sec_left() -> float:
        if _jasper_pipeline_start <= 0:
            return SESSION_TIMEOUT_SEC
        return SESSION_TIMEOUT_SEC - (time.monotonic() - _jasper_pipeline_start)

    @staticmethod
    def call_api(tool_name: str, params: dict) -> dict:
        global _jasper_last_tool_call_ts
        elapsed_since_last = time.monotonic() - _jasper_last_tool_call_ts
        if elapsed_since_last < API_GAP_SECS:
            time.sleep(API_GAP_SECS - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _jasper_last_tool_call_ts = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= API_MAX_RETRIES:
                    raise
                wait_secs = API_BACKOFF_SECS * (2 ** (attempt_idx - 1))
                time.sleep(wait_secs)




































class JasperDetailCache:

    @staticmethod
    def load(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in _jasper_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx: idx + chunk_size]
            idx += chunk_size
            api_result = _jasper_rate_limited_search_get(
                "/search/view_product_information", {"product_ids": ",".join(chunk)}
            )
            if isinstance(api_result, list):
                for item in api_result:
                    _jasper_detail_cache[str(item.get("product_id", ""))] = item
        return {pid: _jasper_detail_cache[pid] for pid in product_ids if pid in _jasper_detail_cache}

    @staticmethod
    def normalise_sku_options(sku_raw: Any) -> list[dict]:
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

    @staticmethod
    def enrich_listings(product_summaries: list[dict]) -> list[dict]:
        try:
            JasperDetailCache.load([str(s.get("product_id", "")) for s in product_summaries])
        except Exception:
            pass

        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get("product_id", ""))
            try:
                detail = _jasper_detail_cache.get(pid) or {}
                title = summary.get("title") or (detail.get("title", "") if detail else "")
                price = summary.get("price")
                if price is None and detail:
                    price = detail.get("price")
                entry: dict = {"product_id": pid, "title": title, "price": price}
                if detail:
                    norm_skus = JasperDetailCache.normalise_sku_options(detail.get("sku_options") or [])
                    if norm_skus:
                        entry["sku_options"] = norm_skus[:3]
                    attrs = detail.get("attributes") or {}
                    if isinstance(attrs, dict) and attrs:
                        entry["attributes"] = dict(list(attrs.items())[:8])
                    svcs = detail.get("service_tags") or detail.get("services") or []
                    if isinstance(svcs, list) and svcs:
                        entry["service_tags"] = svcs[:6]
            except Exception:
                entry = {
                    "product_id": pid,
                    "title": summary.get("title", ""),
                    "price": summary.get("price"),
                }
            enriched.append(entry)
        return enriched


def _jasper_load_details(product_ids: list[str]) -> dict[str, dict]:
    return JasperDetailCache.load(product_ids)


def _jasper_normalise_sku_options(sku_raw: Any) -> list[dict]:
    return JasperDetailCache.normalise_sku_options(sku_raw)


def _jasper_enrich_listings(product_summaries: list[dict]) -> list[dict]:
    return JasperDetailCache.enrich_listings(product_summaries)




def _jasper_fallback_chain(model: str) -> list[str]:
    return JasperModelRegistry.fallback_chain(model)


def _jasper_elect_model_seq() -> list[str]:
    return JasperModelRegistry.elect_model_seq()


def _jasper_score_model_seq() -> list[str]:
    return JasperModelRegistry.score_model_seq()




























class JasperReasonLedger:

    @staticmethod
    def product_detail_text(product: dict, detail: dict | None) -> str:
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

    @staticmethod
    def check_reason_refs(
        reason: str, product: dict, detail: dict | None, query_text: str,
    ) -> tuple[bool, list[str]]:
        haystack = JasperReasonLedger.product_detail_text(product, detail)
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

    @staticmethod
    def sanitise_reason(original_reason: str, missing: list[str]) -> str:
        ms = ", ".join(sorted(missing))
        return (
            f"Selected as the best available match among returned candidates; "
            f"the user's requested term(s) ({ms}) could not be confirmed literally "
            f"in this product's title, attributes, or sku_options, so the match is partial."
        )

    @staticmethod
    def ground_reason(
        result_product: dict, reason: str, relevance_score: float,
        product: dict, detail: dict | None, query_text: str,
    ) -> None:
        grounded, missing = JasperReasonLedger.check_reason_refs(reason, product, detail, query_text)
        result_product["_llm_relevance_score"] = relevance_score
        if grounded:
            result_product["_llm_reason"] = reason
            return
        result_product["_llm_reason"] = JasperReasonLedger.sanitise_reason(reason, missing)
        result_product["_llm_reason_ungrounded_terms"] = missing

    @staticmethod
    def narrate_step(query: str, context: dict, fallback: str, force: bool = False) -> str:
        _ = (query, context, force)
        return fallback


class JasperLlmScorer:

    @staticmethod
    def build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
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
                bounded_attrs[str(k)[:40]] = _jasper_clip_strings(v, 80)

        raw_title = str(product.get("title", ""))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title

        return {
            "product_id": str(product.get("product_id", "")).strip(),
            "title": title,
            "price": product.get("price"),
            "service": product.get("service", []),
            "attributes": bounded_attrs,
            "sku_options_preview": [_jasper_clip_strings(o, 80) for o in sku_preview[:8]],
        }

    @staticmethod
    def score_listings(
        query_text: str,
        candidates: list[ListingRow],
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = BACKUP_LLM_,  
    ) -> list[tuple[ListingRow, float]]:
        if not candidates:
            return []

        if _jasper_budget_sec_left() < 35.0:
            return [(p, 7.0) for p in candidates if _jasper_heuristic_score(p, query_text) > 0]

        payload = {
            "request": query_text,
            "candidates": [
                JasperLlmScorer.build_candidate(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in candidates
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        for m in JasperModelRegistry.score_model_seq():
            attempt = 0
            while attempt < LLM_RETRY_MAX:
                attempt += 1
                llm_resp = _jasper_llm_transport.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": PROMPT_BATCH_SCORER},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (llm_resp and llm_resp.get("choices")):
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
                return scored
        scored = [(p, 7.0 if _jasper_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored

    @staticmethod
    def elect_best(
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = FINAL_FALLBAC_,  
        *,
        max_candidates: int = 10,
    ) -> dict | None:
        if _jasper_budget_sec_left() < 35.0:
            return None

        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {
            "request": query_text,
            "candidates": [
                JasperLlmScorer.build_candidate(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in slice_c
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        for m in JasperModelRegistry.elect_model_seq():
            for attempt in range(1, LLM_RETRY_MAX + 1):
                result = _jasper_llm_transport.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": PROMPT_ITEM_JUDGE},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    continue

                content = result["choices"][0].get("message", {}).get("content", "")
                parsed = _jasper_parse_json_str(content)
                if not isinstance(parsed, dict):
                    continue

                best_pid = str(parsed.get("best_product_id", "") or "").strip()
                reason = str(parsed.get("reason", "")).strip()
                try:
                    rel_score = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                _null_pids = {"", "none", "null", "0", "undefined", "n/a"}
                if best_pid.lower() in _null_pids:
                    continue
                for p in slice_c:
                    if str(p.get("product_id", "")).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get("product_id", "")))
                        JasperReasonLedger.ground_reason(chosen, reason, rel_score, p, det, query_text)
                        return chosen
        if slice_c:
            fallback = max(slice_c, key=lambda p: _jasper_heuristic_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault("_llm_relevance_score", 0.0)
            fallback.setdefault("_llm_reason", "heuristic fallback ? LLM did not return a valid product_id")
            return fallback
        return None


def _jasper_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    return JasperLlmScorer.build_candidate(product, detail, query_text)


def _jasper_score_listings(
    query_text: str,
    candidates: list[ListingRow],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = BACKUP_LLM_,
) -> list[tuple[ListingRow, float]]:
    return JasperLlmScorer.score_listings(
        query_text, candidates, details, only_product_type, model,
    )


def _jasper_elect_best(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = FINAL_FALLBAC_,
    *,
    max_candidates: int = 10,
) -> dict | None:
    return JasperLlmScorer.elect_best(
        query_text, candidates, details, only_product_type, model,
        max_candidates=max_candidates,
    )


def _jasper_narrate_step(
    query: str, context: dict, fallback: str, force: bool = False,
) -> str:
    return JasperReasonLedger.narrate_step(query, context, fallback, force)


def _jasper_product_detail_text(product: dict, detail: dict | None) -> str:
    return JasperReasonLedger.product_detail_text(product, detail)


def _jasper_check_reason_refs(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
    return JasperReasonLedger.check_reason_refs(reason, product, detail, query_text)


def _jasper_sanitise_reason(original_reason: str, missing: list[str]) -> str:
    return JasperReasonLedger.sanitise_reason(original_reason, missing)


def _jasper_ground_reason(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    JasperReasonLedger.ground_reason(
        result_product, reason, relevance_score, product, detail, query_text,
    )




def _jasper_shrink_items(items: list) -> list:
    return [
        {
            "pid": str(item.get("product_id", "")),
            "p": item.get("price"),
            "s": str(item.get("shop_id", "")),
        }
        for item in items[:RESULT_TRIM_MAX]
        if isinstance(item, dict)
    ]


def _jasper_compact_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        return {**tool_call, "result": {**inner, "result": _jasper_shrink_items(inner["result"])}}
    if isinstance(inner, list):
        return {**tool_call, "result": _jasper_shrink_items(inner)}
    return tool_call




def _jasper_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = _jasper_parse_price_str(str(price_range))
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








def _jasper_m_meets_spec(product: dict, spec: dict) -> bool:
    price_val = product.get("price")
    price_range = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range:
        lo, hi = _jasper_parse_price_opt(str(price_range))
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


def _jasper_m_alt_query_slug(spec: dict, max_words: int = 10) -> str | None:
    text = str(spec.get("query") or "").strip()
    if not text:
        return None
    words = [
        w
        for w in re.findall(r"\b\w+\b", text.lower())
        if len(w) > 1 and w not in PARSE_STOPWORDS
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


def _jasper_m_build_concrete_comparison_reason(
    leader: dict, alt: dict, query: str = "", spec: dict | None = None,
) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = _jasper_coerce_optional_float(leader.get("_llm_relevance_score"))
    alt_llm = _jasper_coerce_optional_float(alt.get("_llm_relevance_score"))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(
            f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
        )
    else:
        lead_h = _jasper_coerce_optional_float(leader.get("heuristic_score"))
        alt_h = _jasper_coerce_optional_float(alt.get("heuristic_score"))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(_jasper_heuristic_score(leader, query), 1)
                alt_h = round(_jasper_heuristic_score(alt, query), 1)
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
        lo, hi = _jasper_parse_price_opt(str(pr_raw))
        lp = _jasper_coerce_optional_float(leader.get("price"))
        ap = _jasper_coerce_optional_float(alt.get("price"))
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
        lp = _jasper_coerce_optional_float(leader.get("price"))
        ap = _jasper_coerce_optional_float(alt.get("price"))
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(
                f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
            )
        else:
            parts.append(
                "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
            )
    return "; ".join(parts)


def _jasper_m_clause_compare_single(
    leader: dict, alternatives: list, query: str = "", spec: dict | None = None,
) -> str:
    if not leader or not alternatives:
        return ""
    over = _aside_pick_product(leader.get("product_id", ""), spec, query)
    reason = _jasper_m_build_concrete_comparison_reason(leader, over or {}, query, spec)
    alt_id = over.get("product_id", "") if over else None
    alt_price = over.get("price") if over else ""
    return (
        f" I prefer {_aside_ref(leader.get('product_id', ''), True)} (price={leader.get('price')}) "
        f"OVER {_aside_ref(alt_id, False)} (price={alt_price}) because {reason}."
    )


def _jasper_m_alt_entry_for_narration(
    a: dict, query: str, spec: dict | None, *, with_title: bool = True,
) -> dict:
    entry: dict = {
        "product_id": str(a.get("product_id", "") or ""),
        "price": a.get("price"),
        "heuristic_score": _jasper_safe_score(a, query, spec),
    }
    if with_title:
        entry["title"] = (a.get("title") or "")[:80]
    llm_sc = a.get("_llm_relevance_score")
    if llm_sc is not None:
        entry["_llm_relevance_score"] = llm_sc
    return entry


def _jasper_m_top_alternatives_for_narration(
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
        others.sort(key=lambda p: _jasper_heuristic_score(p, query), reverse=True)
    except Exception:
        pass
    return [
        _jasper_m_alt_entry_for_narration(a, query, spec, with_title=with_title)
        for a in others[:n]
    ]


def _jasper_elect_best_with_self_consistency(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    *,
    only_product_type: bool,
) -> dict | None:
    if not candidates:
        return None
    cap_slice = candidates[:PRODUCT_TASK_SHORTLIST]
    first_pick = _jasper_elect_best(
        query_text, cap_slice, details,
        only_product_type=only_product_type,
        max_candidates=PRODUCT_TASK_SHORTLIST,
    )
    if not first_pick or not PRODUCT_ENABLE_SELF_CONSISTENCY:
        return first_pick

    first_pid = str(first_pick.get("product_id", "") or "").strip()
    heur = sorted(
        [
            (str(c.get("product_id", "") or "").strip(),
             _jasper_composite_score(c, query_text, details.get(str(c.get("product_id", "") or "").strip()), None))
            for c in cap_slice
        ],
        key=lambda t: t[1],
        reverse=True,
    )
    top_gap = (heur[0][1] - heur[1][1]) if len(heur) > 1 else 10.0
    if top_gap >= PRODUCT_SELF_CONSISTENCY_GAP:
        return first_pick

    second_pick = _jasper_elect_best(
        query_text, list(reversed(cap_slice)), details,
        only_product_type=only_product_type,
        max_candidates=PRODUCT_TASK_SHORTLIST,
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


def _jasper_m_product_pick_best(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    ranked = sorted(
        pool,
        key=lambda p: _jasper_composite_score(p, query_text, None, spec),
        reverse=True,
    )[:PRODUCT_TASK_SHORTLIST]
    pids = [str(p.get("product_id", "") or "") for p in ranked if p.get("product_id")]
    details = _jasper_load_details(pids)
    heur_best = max(
        ranked,
        key=lambda p: _jasper_composite_score(
            p,
            query_text,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )
    chosen = _jasper_elect_best_with_self_consistency(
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
    if jscore < LOW_JUDGE_SCORE:
        return heur_best
    return chosen




class JasperSearchOps:

    @staticmethod
    def build_find_params(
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
        svc = _jasper_normalise_service(service)
        if svc:
            p["service"] = svc
        return p

    @staticmethod
    def do_search(params: dict[str, Any]) -> list[ListingRow]:
        return _jasper_search_transport.get("/search/find_product", params) or []

    @staticmethod
    def spec_query_term(spec: SpecEntry) -> str:
        return spec.get("q") or spec.get("keywords") or DEFAULT_QUERY

    @staticmethod
    def spec_price(spec: SpecEntry, *, include_price: bool, price_override: str | None = None) -> str | None:
        if price_override is not None:
            return price_override
        return (spec.get("price") or spec.get("price_range")) if include_price else None

    @staticmethod
    def search_spec(
        spec: SpecEntry,
        *,
        shop_id: str | None = None,
        include_price: bool = True,
        omit_service_from_api: bool = False,
    ) -> list[ListingRow]:
        price_filter = JasperSearchOps.spec_price(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get("service")
        q = JasperSearchOps.spec_query_term(spec)
        return [
            row
            for pg in (1, 2)
            for row in JasperSearchOps.do_search(JasperSearchOps.build_find_params(
                q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter,
            )) or []
        ]

    @staticmethod
    def search_spec_in_shop_limited(
        spec: SpecEntry,
        shop_id: str,
        *,
        page: int = 1,
        limit: int = 10,
        omit_service_from_api: bool = False,
        price_override: str | None = None,
    ) -> list[ListingRow]:
        search_params = JasperSearchOps.build_find_params(
            JasperSearchOps.spec_query_term(spec),
            page=page,
            shop_id=str(shop_id),
            price=JasperSearchOps.spec_price(spec, include_price=True, price_override=price_override),
            service=None if omit_service_from_api else spec.get("service"),
        )
        batch = JasperSearchOps.do_search(search_params)
        deduped = _jasper_deduplicate(batch or [])
        return deduped[:limit]

    @staticmethod
    def top_shop_ids_by_score(spec_pairs: list[tuple[ListingRow, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get("shop_id") or "").strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
        return [
            sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
        ][:max(0, int(k))]

    @staticmethod
    def spec_has_shop_hit(spec: SpecEntry, shop_id: str) -> bool:
        return any(
            JasperSearchOps.search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit)
            for omit in (False, True)
        )

    @staticmethod
    def gather_cross_pool_per_shop_cap(
        spec: SpecEntry,
        shop_ids: list[str],
        *,
        total_cap: int,
        per_shop: int,
    ) -> list[ListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[ListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = JasperSearchOps.search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = JasperSearchOps.search_spec_in_shop_limited(
                    spec, sid, page=1, limit=limit, omit_service_from_api=True,
                )
            for row in batch or []:
                pid = str(row.get("product_id") or "").strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    @staticmethod
    def dedupe_spec_pairs_by_shop(
        pairs: list[tuple[ListingRow, float]],
    ) -> list[tuple[ListingRow, float]]:
        best_by_shop: dict[str, tuple[ListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get("shop_id") or "").strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def gather_cross_spec_pool_in_shops(
        spec: SpecEntry,
        shop_ids: list[str],
        cap: int,
    ) -> list[ListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[ListingRow] = []
        for sid in shop_ids:
            batch = JasperSearchOps.search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = JasperSearchOps.search_spec_in_shop_limited(
                    spec, sid, page=1, limit=per_shop, omit_service_from_api=True,
                )
            for row in batch or []:
                pid = str(row.get("product_id") or "").strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    @staticmethod
    def spec_to_query(product: dict, *, include_price: bool = True) -> dict[str, Any]:
        kw = product.get("keywords", "product")
        svc = product.get("service")
        q = kw + (" only" if not svc and bool(product.get("only_product_type")) else "")
        p: dict[str, Any] = {"q": q}
        if include_price and product.get("price_range"):
            p["price"] = product["price_range"]
        if svc:
            p["service"] = svc
        return p


class JasperIdUtils:

    RICHNESS_SENTINEL = 10_000

    @staticmethod
    def pid_list(rows: list) -> list[str]:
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

    @staticmethod
    def merged_pids(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in (id_lists or []) for v in (grp or [])):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def to_rank_int(value: object) -> int | None:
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

    @staticmethod
    def richness_rank(spec: SpecEntry) -> int:
        rank = JasperIdUtils.to_rank_int(spec.get("order"))
        return JasperIdUtils.RICHNESS_SENTINEL if rank is None else rank

    @staticmethod
    def gather_result_ids(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get("result") or []:
                pid = str(prod.get("product_id", "")).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def order_rank_sum_two(specs: list[SpecEntry], i: int, j: int) -> int:
        a = JasperIdUtils.to_rank_int(specs[i].get("order"))
        b = JasperIdUtils.to_rank_int(specs[j].get("order"))
        return (a or 0) + (b or 0)


_JASPER_RICHNESS_SENTINEL = JasperIdUtils.RICHNESS_SENTINEL


def _jasper_spec_to_query(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    return JasperSearchOps.spec_to_query(product, include_price=include_price)


def _jasper_route_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {"voucher", "budget", "discount"}
    if any(sig in query_lower for sig in voucher_signals):
        return "voucher"
    shop_keywords = re.search(
        r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
        query_lower,
    )
    if "shop" in query_lower and (shop_keywords is not None or _JASPER_RX_MULTI_SPLIT.search(query) is not None):
        return "shop"
    return "product"


def _jasper_extract_keywords_tokens(text: str) -> list[str]:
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


def _jasper_extract_price_range(text: str) -> str | None:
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


def _jasper_extract_service_flags(text_lower: str) -> str | None:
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


def _jasper_re_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = _jasper_extract_keywords_tokens(text)
    keywords = " ".join(kw_tokens) or "product"
    return {
        "keywords": keywords,
        "price_range": _jasper_extract_price_range(text),
        "service": _jasper_extract_service_flags(text_lower),
    }


def _jasper_regex_param_snapshot(query: str) -> dict:
    task_type = _jasper_route_task_kind(query)
    product_text = _JASPER_RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [
        p.strip()
        for p in _JASPER_RX_MULTI_SPLIT.split(product_text)
        if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]
    products = [_jasper_re_spec(p) for p in parts]
    products = [s for s in products if len(s["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())
    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _jasper_clean_shop_keywords(parsed: dict) -> dict:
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


def _jasper_parse_llm_params_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get("choices"):
        return None
    content = result["choices"][0].get("message", {}).get("content", "")
    parsed = _jasper_parse_json_str(content)
    if parsed is None:
        return None
    if task_type == "product":
        return _jasper_clean_search_params(parsed)
    if task_type == "shop":
        return _jasper_clean_shop_keywords(parsed)
    return parsed


_JASPER_PARSE_PROMPT_MAP: dict[str, str] = {
    "product": PROMPT_PARSE_PRODUCT,
    "shop": PROMPT_PARSE_SHOP,
    "voucher": PROMPT_PARSE_VOUCHER,
}

_JASPER_PARSE_MODEL_MAP: dict[str, str] = {
    "product": PRODUCT_PARSE_,
    "shop": SHOP_PARSE_,
    "voucher": VOUCHER_PARSE_,
}


def _jasper_llm_param_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = _JASPER_PARSE_PROMPT_MAP.get(task_type, PROMPT_PARSE_PRODUCT)
    base_model = _JASPER_PARSE_MODEL_MAP.get(task_type, VOUCHER_PARSE_)
    for model in _jasper_fallback_chain(base_model):
        result = _jasper_llm_transport.post(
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
        parsed = _jasper_parse_llm_params_response(result, task_type)
        if parsed is not None:
            return parsed
        msg = "returned unparseable response" if (result and result.get("choices")) else "returned no response"
    return _jasper_regex_param_snapshot(query)




def _jasper_absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    for prod in (result or {}).get("result") or []:
        if (pid := str(prod.get("product_id", ""))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)


def _jasper_seller_hyde_query(spec: dict) -> str | None:
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    uniq = list(dict.fromkeys(
        w for w in re.findall(r"\b\w+\b", title.lower())
        if w not in PARSE_STOPWORDS and w not in RANK_STOPWORDS and len(w) > 1 and not w.isdigit()
    ))
    return " ".join(uniq[:10]) if len(uniq) >= 3 else None


def _jasper_product_elapsed_sec() -> float:
    if _jasper_pipeline_start <= 0:
        return 0.0
    return time.monotonic() - _jasper_pipeline_start


def _jasper_product_probe_time_ok() -> bool:
    return _jasper_product_elapsed_sec() < PRODUCT_PROBE_ELAPSED_MAX


def _jasper_product_finalise_time_ok() -> bool:
    return _jasper_product_elapsed_sec() < PRODUCT_FINALISE_ELAPSED_MAX


def _jasper_product_final_judge_over_top(
    products: list[dict],
    query_text: str,
    *,
    top_count: int = 10,
    parsed_spec: dict | None = None,
) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}
    if MERGE_OPT_PRODUCT_DETAIL_AWARE_SHORTLIST and products:
        # ADOPTED_FROM: Agent 2 @oro_7_v2/2_titan.py — detail-aware rank before shortlist
        pids_all = [
            str(p.get("product_id", "") or "") for p in products if p.get("product_id")
        ]
        details_all = _jasper_load_details(pids_all)
        top = sorted(
            products,
            key=lambda p: _jasper_composite_score(
                p,
                query_text,
                details_all.get(str(p.get("product_id", "") or "")),
                spec,
            ),
            reverse=True,
        )[:top_count]
    else:
        top = sorted(
            products,
            key=lambda p: _jasper_composite_score(p, query_text, None, spec),
            reverse=True,
        )[:top_count]
    if not top:
        return None
    pids = [str(p.get("product_id", "") or "") for p in top if p.get("product_id")]
    if MERGE_OPT_PRODUCT_DETAIL_AWARE_SHORTLIST:
        details = {
            pid: _jasper_detail_cache[pid]
            for pid in pids
            if pid in _jasper_detail_cache
        }
    else:
        details = _jasper_load_details(pids)
    heur_best = max(
        top,
        key=lambda p: _jasper_composite_score(
            p,
            query_text,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )
    if MERGE_OPT_PRODUCT_SELF_CONSISTENCY_ELECT:
        # ADOPTED_FROM: Agent 3 @oro_7_v2/3_secindtime.py — x5d45d6b4 self-consistency elect
        chosen = _jasper_elect_best_with_self_consistency(
            query_text,
            top,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        if chosen is None:
            return heur_best
        try:
            jscore = float(chosen.get("_llm_relevance_score", 0) or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        if jscore < LOW_JUDGE_SCORE:
            return heur_best
        return chosen
    llm = _jasper_elect_best(
        query_text,
        top,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if llm is not None:
        return llm
    return heur_best


def _jasper_product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if _jasper_product_finalise_time_ok():
        return _jasper_product_final_judge_over_top(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
    details = _jasper_load_details(pids)
    q_for_heur = str(spec.get("keywords") or query_text)
    return max(
        pool,
        key=lambda p: _jasper_composite_score(
            p,
            q_for_heur,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )






class JasperPipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ""



def _jasper_build_init_fallback(task_type: str, ctx: "JasperPipeCtx", keyword_list: list, price_list: list, service_list: list) -> str:
    base = (
        f"Task type: {task_type}. "
        f"Query (prefix): '{ctx.query[:300]}'. "
        f"Parsed search keywords per product line: {keyword_list}. "
        f"Parsed price_range strings: {price_list}. "
        f"Parsed service filters: {service_list}. "
    )
    if task_type == "shop":
        return base + (
            " Next: same-shop flow runs per-spec catalog retrieval, `_jasper_score_listings` thresholding, "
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




def _jasper_pipe_append_step(ctx, think: str, tool_results: list, response: str = "") -> None:
    compact = [_jasper_compact_result(tc) for tc in (tool_results or [])]
    ctx.steps.append(
        create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1)
    )

def _jasper_pipe_finalize(
    ctx,
    product_ids: list,
    status: str,
    think: str = "",
    llm_reason: str = "",
) -> None:
    fmt_ids = _jasper_join_ids(product_ids)
    qprev = str(getattr(ctx, "query", "") or "")[:240]
    rec = _jasper_call_api("recommend_product", {"product_ids": fmt_ids})
    term = _jasper_call_api("terminate", {"status": status})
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
        think = _jasper_narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
    _jasper_pipe_append_step(ctx, think, [rec, term], "Done.")


def _jasper_pipe_weigh_single(
    ctx,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _jasper_safe_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _jasper_composite_score(p, ctx.query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alts = [
        {
            "product_id": str(a.get("product_id", "")),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": _jasper_safe_score(a, ctx.query, spec),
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
        over = _aside_pick_product(lead_pid, spec, ctx.query)
        alt_id = over.get("product_id") if over else None
        alt_price = over.get("price") if over else ""
        cmp_reason = _jasper_m_build_concrete_comparison_reason(
            leader, over or {}, ctx.query, spec
        )
        prefer = (
            f" I prefer {_aside_ref(lead_pid, True)} (price={leader.get('price')}, score={lead_heur}) "
            f"OVER {_aside_ref(alt_id, False)} (price={alt_price}) because {cmp_reason}."
        )
    fb = (
        f"I am weighing the top candidates. The current leader is product_id={lead_pid}, "
        f"price={leader.get('price')}, heuristic_score={lead_heur}. "
        f"LLM reason: {leader.get('_llm_reason', '')}. "
        f"Alternatives considered: {alts_fmt}.{prefer}"
    )
    _jasper_pipe_append_step(ctx, _jasper_narrate_step(ctx.query, step_data, fallback=fb), [])

def _jasper_product_verification_probe(
    ctx,
    spec: dict,
    api_p: dict,
    best: dict,
    jscore: float,
    unique: list[dict],
    seen: set[str],
) -> None:
    hyde_q = _jasper_seller_hyde_query(spec)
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
            adapt_note = "advanced to page 2 of the same query (single-token query ? no broader trim available)"

    rv = _jasper_call_api("find_product", verify_params)
    _jasper_absorb_hit(rv, unique, seen)

    adapted_top = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in (rv or {}).get("result", [])[:3]
    ]
    new_count = len((rv or {}).get("result", []))
    think_v = _jasper_narrate_step(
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
    _jasper_pipe_append_step(ctx, think_v, [rv])


def _jasper_alt_keyword_probe_query(api_q: str) -> str | None:
    # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py @oro_7_v1/3_tower.py
    if not MERGE_OPT_ALT_KEYWORD_PROBE:
        return None
    raw = (api_q or "").strip()
    if not raw:
        return None
    words = raw.lower().split()
    alt_words: list[str] = []
    changed = False
    for word in words:
        replacement = _MERGE_PRODUCT_KEYWORD_SYNONYMS.get(word, word)
        if replacement != word:
            changed = True
        alt_words.append(replacement)
    if not changed:
        return None
    return " ".join(alt_words)


def _jasper_forced_outside_alt(
    leader: dict | None, spec: dict, query: str
) -> dict | None:
    # ADOPTED_FROM: Agent @oro_7_v1/3_tower.py p_outside_alt_candidate
    if not MERGE_OPT_FORCED_OUTSIDE_ALT or not leader:
        return None
    picked = _aside_pick_product(leader.get("product_id", ""), spec, query)
    if not picked:
        return None
    return _jasper_m_alt_entry_for_narration(picked, query, spec, with_title=True)


class JasperSingleProductOrchestrator:

    class _AbortPipeline(Exception):
        pass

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
        "attr_doubt",
    )

    def __init__(self, ctx: "JasperPipeCtx", params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get("products", [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = _jasper_spec_to_query(self.spec)
        self.constraints = self.spec.get("constraints") or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False
        self.attr_doubt = False

    def _log_start(self) -> None:
        pass

    def _stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = _jasper_call_api("find_product", {**self.api_p, "page": 1})
        phase1_calls.append(r1)
        _jasper_absorb_hit(r1, self.unique, self.seen)

        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in self.unique[:5]
        ]
        think_search = _jasper_narrate_step(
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
                f"with page=1 only. Starting with a single page is intentional: "
                f"if the LLM judge scores the top result at ?{FAST_ACCEPT_SCORE}/10 we fast-accept "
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
        _jasper_pipe_append_step(self.ctx, think_search, phase1_calls)

    def _stage_initial_judge(self) -> None:
        self.best = _jasper_product_judge_pool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get("_llm_relevance_score", 0.0)) if self.best else 0.0
        self.attr_doubt = False
        if MERGE_OPT_ATTR_DOUBT_FAST_ACCEPT and self.best:
            pid = str(self.best.get("product_id", "") or "")
            if pid:
                _jasper_load_details([pid])
            self.attr_doubt = SupportOps._constraint_coverage_low(
                self.spec,
                self.best,
                detail=_jasper_detail_cache.get(pid) if pid else None,
            )
        self.fast_accept = (
            bool(self.best)
            and self.jscore >= FAST_ACCEPT_SCORE
            and (not self.attr_doubt)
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
        think_judge_decision = _jasper_narrate_step(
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
        _jasper_pipe_append_step(self.ctx, think_judge_decision, [])

    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and _jasper_product_probe_time_ok():
            _jasper_product_verification_probe(
                self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen,
            )

    def _stage_optional_broaden_and_rejudge(self) -> None:
        # ADOPTED_FROM: Agent @oro_7_v1/2_fantacy.py — attr_doubt forces broadening despite high judge score
        if not (
            not self.fast_accept
            and (not self.best or self.jscore <= LOW_JUDGE_SCORE)
            or self.attr_doubt
        ):
            return
        phase2_calls: list = []
        probes_allowed = _jasper_product_probe_time_ok()
        if probes_allowed:
            r2 = _jasper_call_api("find_product", {**self.api_p, "page": 2})
            phase2_calls.append(r2)
            _jasper_absorb_hit(r2, self.unique, self.seen)
            if MERGE_OPT_PRODUCT_THIRD_PAGE:
                r3 = _jasper_call_api("find_product", {**self.api_p, "page": 3})
                phase2_calls.append(r3)
                _jasper_absorb_hit(r3, self.unique, self.seen)
            if self.api_p.get("service"):
                relaxed = {k: v for k, v in self.api_p.items() if k != "service"}
                rr = _jasper_call_api("find_product", {**relaxed, "page": 1})
                phase2_calls.append(rr)
                _jasper_absorb_hit(rr, self.unique, self.seen)
            q_raw = (self.api_p.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = _jasper_call_api("find_product", {"q": " ".join(words[:2]), "page": 1})
                phase2_calls.append(rs)
                _jasper_absorb_hit(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = _jasper_seller_hyde_query(self.spec)
                api_q_norm = (self.api_p.get("q") or "").lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {"q": hyde_q, "page": 1}
                    if self.api_p.get("price"):
                        hyde_params["price"] = self.api_p["price"]
                    rh = _jasper_call_api("find_product", hyde_params)
                    phase2_calls.append(rh)
                    _jasper_absorb_hit(rh, self.unique, self.seen)
            alt_q = _jasper_alt_keyword_probe_query(self.api_p.get("q", "") or "")
            ran_alt_keyword_probe = False
            if alt_q and alt_q != (self.api_p.get("q") or "").lower():
                alt_params: dict = {"q": alt_q, "page": 1}
                if self.api_p.get("price"):
                    alt_params["price"] = self.api_p["price"]
                ra = _jasper_call_api("find_product", alt_params)
                phase2_calls.append(ra)
                _jasper_absorb_hit(ra, self.unique, self.seen)
                ran_alt_keyword_probe = True

        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append(
                "page 2 of the same query (catches new listings or pagination gaps)"
            )
            if MERGE_OPT_PRODUCT_THIRD_PAGE:
                _probes_run.append(
                    "page 3 of the same query (deeper pagination for missed listings)"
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
            if MERGE_OPT_ALT_KEYWORD_PROBE and ran_alt_keyword_probe:
                _probes_run.append(
                    "alternate keyword synonym probe (seller vocabulary variant of the query)"
                )
        if self.attr_doubt:
            _broaden_intro = (
                f"Judge score {self.jscore:.1f} cleared the fast-accept bar, but the leading pick "
                f"satisfies under a third of the structured constraints {self.constraints}; "
                f"denying fast-accept and broadening to surface a better-covered match. "
            )
        elif self.best:
            _broaden_intro = (
                f"Low-confidence judge score ({self.jscore:.1f} ? {LOW_JUDGE_SCORE}) on page 1. "
            )
        else:
            _broaden_intro = "No usable candidates on page 1. "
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
        think_broaden = _jasper_narrate_step(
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
        _jasper_pipe_append_step(self.ctx, think_broaden, phase2_calls)

        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:PRODUCT_BATCH_SCORE_CAP]
        if self.unique and constraints_meaningful and _jasper_product_finalise_time_ok():
            cand_pids = [
                str(p.get("product_id", "") or "") for p in cap_slice if p.get("product_id")
            ]
            _jasper_load_details(cand_pids)
            self.scored_candidates = _jasper_score_listings(
                str(self.spec.get("query") or self.spec.get("keywords") or self.ctx.query),
                cap_slice,
                _jasper_detail_cache,
                only_product_type=bool(self.spec.get("only_product_type", False)),
            )

        self.best = _jasper_product_judge_pool(self.ctx.query, self.unique, self.spec)

    def _stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get("product_id", "") or "") if self.best else None
        self.best = DomainOps._apply_product_coverage_gate(
            self.spec,
            self.best,
            self.scored_candidates,
            detail_store=_jasper_detail_cache,
        )
        _post_gate_pid = str(self.best.get("product_id", "") or "") if self.best else None

        if (
            self.best is not None
            and _pre_gate_pid is not None
            and _post_gate_pid != _pre_gate_pid
            and self.scored_candidates
        ):
            _gate_pre_cov = SupportOps._constraint_coverage_ratio(
                next(
                    (p for p, _ in self.scored_candidates if str(p.get("product_id", "")) == _pre_gate_pid),
                    {},
                ),
                _jasper_detail_cache.get(_pre_gate_pid, {}),
                self.spec.get("constraints") or {},
            )
            _gate_post_cov = SupportOps._constraint_coverage_ratio(
                self.best, _jasper_detail_cache.get(_post_gate_pid, {}), self.spec.get("constraints") or {}
            )
            think_gate = _jasper_narrate_step(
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
            _jasper_pipe_append_step(self.ctx, think_gate, [])

    def _stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        _jasper_pipe_finalize(
            self.ctx,
            [SENTINEL_PID],
            "failure",
            think="No suitable product matched the constraints.",
        )
        raise JasperSingleProductOrchestrator._AbortPipeline

    def _stage_finalize_success(self) -> None:
        pid = str(self.best.get("product_id", "") or "")
        _jasper_pipe_weigh_single(self.ctx, self.best, self.unique, self.spec)

        constraint_check = _jasper_verify_pick(
            title=self.best.get("title", ""),
            price=self.best.get("price"),
            parsed_spec=self.spec,
        )
        final_alts = _jasper_m_top_alternatives_for_narration(
            self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True
        )
        outside_alt = _jasper_forced_outside_alt(self.best, self.spec, self.ctx.query)
        if outside_alt:
            outside_pid = str(outside_alt.get("product_id", "") or "")
            final_alts = [outside_alt] + [
                a
                for a in final_alts
                if str(a.get("product_id", "") or "") != outside_pid
            ]
        compare_clause = _jasper_m_clause_compare_single(
            self.best, final_alts, self.ctx.query, self.spec
        )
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
        detail = _jasper_detail_cache.get(pid, {})
        think_sel = _jasper_narrate_step(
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
        _jasper_pipe_finalize(self.ctx, [pid], "success", think=think_sel, llm_reason=llm_reason)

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
        except JasperSingleProductOrchestrator._AbortPipeline:
            return


def _jasper_pipe_run_product(ctx, params: dict) -> None:
    JasperSingleProductOrchestrator(ctx, params).run()



def _jasper_run_product_path(run_ctx, problem_data: dict) -> None:
    global _jasper_pipeline_start, _jasper_detail_cache, _jasper_last_tool_call_ts
    _jasper_pipeline_start = time.monotonic()
    _jasper_last_tool_call_ts = 0.0
    _jasper_detail_cache = {}
    run_ctx.query = problem_data.get("query", "")
    task_type = "product"
    params = _jasper_llm_param_snapshot(run_ctx.query, task_type)
    products_info = params.get("products", [])
    keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
    price_list = [e.get("price_range") for e in products_info]
    service_list = [e.get("service") for e in products_info]
    init_fallback = _jasper_build_init_fallback(
        task_type, run_ctx, keyword_list, price_list, service_list
    )
    init_ctx: dict = {
        "keywords": keyword_list,
        "price_constraints": price_list,
        "service_filters": service_list,
    }
    if products_info and bool(products_info[0].get("only_product_type")):
        init_ctx["only_product_type"] = True
        init_ctx["only_product_type_reason"] = ONLY_TYPE_NOTE
    _jasper_pipe_append_step(
        run_ctx,
        _jasper_narrate_step(run_ctx.query, init_ctx, fallback=init_fallback),
        [],
    )
    _jasper_pipe_run_product(run_ctx, params)
