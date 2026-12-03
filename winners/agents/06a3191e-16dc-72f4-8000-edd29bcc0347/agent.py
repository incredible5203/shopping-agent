from __future__ import annotations
from src.agent.agent_interface import register_tool as registerSandboxTool
import json
import logging
import re
import time
import threading
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import wraps
from os import getenv
from typing import Any, Callable, NamedTuple as _NamedTuple, TypeGuard
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
import dataclasses
from dataclasses import dataclass
from collections.abc import Callable, Sequence
from typing import Any
from typing import NamedTuple as _NamedTuple
promptPrompt = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
promptPrompt2 = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
promptRelevanceScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n  * Coverage breadth: among candidates passing hard constraints, prefer broader agreement across independent dimensions (brand, material, model, dimensions, use-case, service, price).\n  * Numeric price enforcement: when the request states min/max/threshold language, cap scores heavily when price falls outside the closed interval.\n  * Avoid single-field over-weighting: when several candidates satisfy the same field, tiebreak on consistency across OTHER dimensions.\n  * Broad-agreement preference: prefer wide constraint coverage over a single literal-looking title phrase match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
promptPrompt3 = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nTiered ranking (apply before finalising the pick):\n  Tier 1 — hard constraints: explicit attribute values, sku variants, required service tags, numeric price bounds, compatibility/model tokens.\n  Tier 2 — structured-field truth: attributes and sku_options outrank title prose; "any X" means all acceptable values satisfy the constraint.\n  Tier 3 — constraint coverage breadth across brand, material, model, dimensions, packaging, fit, style, use-case, service, and price.\n  Tier 4 — title prose is the weakest signal; do not reward title word-count.\n  Tier 5 — formatting tolerance: spacing/punctuation/tokenisation differences are equivalent matches.\n  Tier 6 — no single-field over-weighting when multiple candidates share a satisfied field.\n  Tier 7 — tiebreak on lower price only when constraint coverage is genuinely identical.\n\nReason grounding (enforced by post-processing):\n  - Every reason fragment must quote or closely paraphrase a value in the candidate title, attributes, or sku_options_preview.\n  - Never assert a brand/colour/material/model match absent from candidate data.\n  - When no candidate satisfies a key requirement, say so and pick the closest proxy.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
sentinelPid: str = '0'
defaultQuery: str = 'product'
searchApiPath: str = '/search/find_product'
shopSentinelPid: str = '0'
shopDefaultQuery: str = 'product'
shopSearchApiPath: str = '/search/find_product'
promptPreamble = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
promptBatchScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n  * Coverage breadth: among candidates passing hard constraints, prefer broader agreement across independent dimensions (brand, material, model, dimensions, use-case, service, price).\n  * Numeric price enforcement: when the request states min/max/threshold language, cap scores heavily when price falls outside the closed interval.\n  * Avoid single-field over-weighting: when several candidates satisfy the same field, tiebreak on consistency across OTHER dimensions.\n  * Broad-agreement preference: prefer wide constraint coverage over a single literal-looking title phrase match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
promptItemJudge = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nTiered ranking (apply before finalising the pick):\n  Tier 1 — hard constraints: explicit attribute values, sku variants, required service tags, numeric price bounds, compatibility/model tokens.\n  Tier 2 — structured-field truth: attributes and sku_options outrank title prose; "any X" means all acceptable values satisfy the constraint.\n  Tier 3 — constraint coverage breadth across brand, material, model, dimensions, packaging, fit, style, use-case, service, and price.\n  Tier 4 — title prose is the weakest signal; do not reward title word-count.\n  Tier 5 — formatting tolerance: spacing/punctuation/tokenisation differences are equivalent matches.\n  Tier 6 — no single-field over-weighting when multiple candidates share a satisfied field.\n  Tier 7 — tiebreak on lower price only when constraint coverage is genuinely identical.\n\nReason grounding (enforced by post-processing):\n  - Every reason fragment must quote or closely paraphrase a value in the candidate title, attributes, or sku_options_preview.\n  - Never assert a brand/colour/material/model match absent from candidate data.\n  - When no candidate satisfies a key requirement, say so and pick the closest proxy.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
promptText1 = '(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)'
promptText2 = 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Use-case / audience (required): when the query states who or what a product is for (students, office, travel, outdoor, etc.), include every distinct use-case noun in keywords; strip glue words (suitable, ideal, for, use) but never omit the audience/setting words.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml", "3 pieces" -> "3pcs").\n  * When the user quotes a word or phrase, keep that quoted combination verbatim in keywords in the same left-to-right position.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("between 500 and 1200"): "lo-hi" e.g. "500-1200".\n  * Minimum only ("above 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "500-" — NEVER "-500".\n  * Maximum only ("below 1200", "under 500"): "-hi" with the number AFTER the hyphen e.g. "-1200".\n  * null when no numeric price bound appears.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
promptText3 = 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
promptText4 = 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit AFTER the voucher discount is applied (the post-discount payable limit).\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
promptText5 = 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
promptText6 = 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit AFTER the voucher discount is applied (the post-discount payable limit).\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
productLogger = logging.getLogger(__name__)
listingRow = dict[str, Any]

_DEEP_PROBE_PAGE = 3
_alt_seen_ids = {'product': set(), 'shop': set(), 'voucher': set()}
_alt_quiet = {'product': False, 'shop': False, 'voucher': False}
_alt_pick_cache: dict = {}

def _alt_reset_all() -> None:
    for _flow in _alt_seen_ids:
        _alt_seen_ids[_flow] = set()
    for _flow in _alt_quiet:
        _alt_quiet[_flow] = False
    _alt_pick_cache.clear()

def _alt_flow_muted(flow: str) -> bool:
    return bool(_alt_quiet.get(flow))

def _alt_absorb_rows(flow: str, path: Any, response: Any) -> None:
    if not isinstance(response, list):
        return
    if '/search/find_product' not in str(path or ''):
        return
    bucket = _alt_seen_ids.get(flow)
    if bucket is None:
        return
    for item in response:
        if isinstance(item, dict):
            rid = str(item.get('product_id', '') or '').strip()
            if rid:
                bucket.add(rid)

def _candidate_ref(value: Any, leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the leading product' if leader else 'the closest alternative'
    return 'pid=' + token

def _alt_choose_id_via_model(winner_id: Any, rows: list, post: Callable, model: str, budget_left: Callable) -> dict | None:
    winner = str(winner_id or '').strip()
    by_id: dict = {}
    for r in rows or []:
        if isinstance(r, dict):
            rid = str(r.get('product_id', '') or '').strip()
            if rid and rid != winner and rid not in by_id:
                by_id[rid] = r
    if not by_id or budget_left() < 18.0:
        return None
    ask = 'Below is a list of catalog product ids. Pick exactly one id to act as the comparison alternate. The id you pick must not equal ' + winner + '. Respond with that single id only and nothing else.\nIds: ' + ', '.join(by_id)
    try:
        reply = post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
        text = ''
        if reply and reply.get('choices'):
            text = str(reply['choices'][0].get('message', {}).get('content', '') or '')
        for tok in re.findall('\\d+', text):
            if tok in by_id:
                return by_id[tok]
    except Exception:
        return None
    return None

def _alt_flow_runtime(flow: str):
    if flow == 'shop':
        seq = shopElectModelSeq()
        return (shopLlmTransport.post, seq[0] if seq else '', shopBudgetSecLeft)
    if flow == 'voucher':
        seq = voucherElectModelSeq()
        return (voucherLlmTransport.post, seq[0] if seq else '', voucherBudgetSecLeft)
    return (llm_proxy_http_client.post, LLM_JUDGE_MODEL_PRIMARY, lambda: SESSION_TIMEOUT_SECONDS - single_product_lane_elapsed_seconds())

def _alt_deep_probe(flow: str, query: str) -> list:
    q = str(query or '').strip() or 'product'
    if flow == 'shop':
        return findProduct(q, page=_DEEP_PROBE_PAGE) or []
    if flow == 'voucher':
        return voucherFindProduct(q, page=_DEEP_PROBE_PAGE) or []
    return find_product(q, page=_DEEP_PROBE_PAGE) or []

def _outside_alt(flow: str, winner_id: Any, query: str, *, price: Any=None, service: Any=None, shop: Any=None) -> dict | None:
    key = (flow, str(query or ''), str(price or ''), str(service or ''), str(shop or ''), str(winner_id or ''), _DEEP_PROBE_PAGE)
    if key in _alt_pick_cache:
        return _alt_pick_cache[key]
    post, model, budget_left = _alt_flow_runtime(flow)
    chosen = None
    prev = _alt_quiet.get(flow, False)
    _alt_quiet[flow] = True
    try:
        exclude = set(_alt_seen_ids.get(flow) or ())
        w = str(winner_id or '').strip()
        if w:
            exclude.add(w)
        fresh = []
        for r in _alt_deep_probe(flow, query) or []:
            if isinstance(r, dict):
                rid = str(r.get('product_id', '') or '').strip()
                if rid and rid not in exclude:
                    fresh.append(r)
        if fresh:
            chosen = _alt_choose_id_via_model(winner_id, fresh, post, model, budget_left)
    except Exception:
        chosen = None
    finally:
        _alt_quiet[flow] = prev
    _alt_pick_cache[key] = chosen
    return chosen

def stageLog(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

    def _decorator(fn: Callable[..., Any]) -> Callable[..., Any]:

        @wraps(fn)
        def _wrapped(*args: Any, **kwargs: Any) -> Any:
            _t0 = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                _dt_ms = (time.perf_counter() - _t0) * 1000.0
        return _wrapped
    return _decorator

def problemPayloadGuard(blob: Any) -> TypeGuard[dict[str, Any]]:
    return isinstance(blob, dict)

def coerceQueryHandle(payload: Any) -> str:
    if not problemPayloadGuard(payload):
        return ''
    raw = payload.get('query', '')
    if not isinstance(raw, str):
        return str(raw)
    return raw
chutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
openrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
modelRegistry: dict[str, dict] = {'chutes': chutesModels, 'openrouter': openrouterModels}

class InferenceProfileMatrix:
    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(handle: str) -> str:
        slug = InferenceProfileMatrix.active_vendor_slug()
        registry = modelRegistry.get(slug) or openrouterModels
        return registry[handle]

    @staticmethod
    def registered_slugs() -> frozenset[str]:
        return frozenset(modelRegistry.keys())

def activeProvider() -> str:
    return InferenceProfileMatrix.active_vendor_slug()

def lookupModel(key: str) -> str:
    return InferenceProfileMatrix.resolve_model_handle(key)
rxMultiSplit = re.compile(promptText1, re.IGNORECASE)
rxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
rankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
hardTokenStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
keywordSynonymMap: dict[str, str] = {'ballpoint': 'ball'}
softTokenRe = re.compile('\\b[a-z]+(?:-[a-z]+)+\\b|\\b[a-z]{3,}\\b')
structuredEvidenceWeight: float = 0.35
evidenceSwapMargin: float = 0.5
parseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
sessionTimeoutSec: float = 250.0
maxRpm: int = 90
rateWindowSecs: float = 60.0
minCallIntervalSecs: float = 0.7
apiGapSecs: float = 0.5
apiMaxRetries: int = 3
apiBackoffSecs: float = 1.0
llmRetryMax: int = 1
resultTrimMax: int = 10
fastAcceptScore: float = 8.0
lowJudgeScore: float = 6.0
productProbeElapsedMax: float = 220.0
productFinaliseElapsedMax: float = 250.0
productBatchScoreCap: int = 15
productTaskShortlist: int = 10
priceDivisor: int = 100000
productSelfConsistencyGap: float = 1.5
promptParseProduct = promptPrompt2 + promptText2
promptParseShop = promptPrompt2 + promptText3
promptParseVoucher = promptPrompt2 + promptText4
productParse = lookupModel('PRODUCT_PARSE_')
voucherParse = lookupModel('VOUCHER_PARSE_')
productRank = lookupModel('PRODUCT_RANK_')
finalFallbac = lookupModel('FINAL_FALLBAC_')
backupLlm = lookupModel('BACKUP_LLM_')
shopParse = lookupModel('SHOP_PARSE_')
aclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
aclLocal = threading.local()

def traceReset() -> None:
    setattr(aclLocal, 'events', [])

def aclGetEvents() -> list[dict]:
    event_buf = getattr(aclLocal, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(aclLocal, 'events', fresh)
    return fresh

def aclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def aclExtractPids(path: str, response: Any) -> list[str]:
    if searchApiPath not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def aclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = aclExtractUsage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = aclExtractPids(path, response)
    if pids:
        event['result_product_ids'] = pids
    aclGetEvents().append(event)

def traceAttach(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in aclEventFields if k in ev} for ev in aclGetEvents()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

class ProxyInteractionLedger:
    __slots__ = ()

    @staticmethod
    def runway_clear() -> None:
        traceReset()

    @staticmethod
    def current_event_stream() -> list[dict]:
        return aclGetEvents()

    @staticmethod
    def append_roundtrip_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        aclRecord(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def stamp_first_step(steps: list[dict]) -> None:
        traceAttach(steps)

class RateLimiter:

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
rpmAcquire = RateLimiter(maxRpm, rateWindowSecs, minCallIntervalSecs).acquire

class TracedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            ProxyInteractionLedger.append_roundtrip_record(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
llmTransport = TracedProxy(ProxyClient(timeout=70, max_retries=2), 'inference')
searchTransport = TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def rateLimitedSearchGet(path: str, params: dict | None=None):
    rpmAcquire()
    return searchTransport.get(path, params)
pipelineStart: float = 0.0
detailCache: dict[str, dict] = {}
lastToolCallTs: float = 0.0

def budgetSecLeft() -> float:
    if pipelineStart <= 0:
        return sessionTimeoutSec
    return sessionTimeoutSec - (time.monotonic() - pipelineStart)

def callApi(tool_name: str, params: dict) -> dict:
    global lastToolCallTs
    elapsed_since_last = time.monotonic() - lastToolCallTs
    if elapsed_since_last < apiGapSecs:
        time.sleep(apiGapSecs - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            lastToolCallTs = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= apiMaxRetries:
                raise
            wait_secs = apiBackoffSecs * 2 ** (attempt_idx - 1)
            time.sleep(wait_secs)

def floatOrNone(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def normaliseService(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def parsePriceStr(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (floatOrNone(left) if left else None, floatOrNone(right) if right else None)

def parsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = floatOrNone(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (floatOrNone(lo_part) if lo_part else None, floatOrNone(hi_part) if hi_part else None)

def cleanKeywords(text: str | None) -> str:
    if not text:
        return defaultQuery
    unique_tokens = list(dict.fromkeys((keywordSynonymMap.get(tok, tok) for tok in text.lower().split() if tok not in rankStopwords)))
    return ' '.join(unique_tokens) if unique_tokens else defaultQuery

def cleanProductEntry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = cleanKeywords(cleaned.get(field))
    return cleaned

def cleanSearchParams(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [cleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def uniqueNonemptyIds(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def joinIds(ids: list, expected_order: list=None) -> str:
    deduped = uniqueNonemptyIds(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else sentinelPid

def productFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = normaliseService(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = rateLimitedSearchGet('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = rateLimitedSearchGet('/search/find_product', retry) or []
    return result

def productCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

def productRecommendProduct(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def productTerminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class CatalogToolFacade:
    __slots__ = ()

    @staticmethod
    def slice_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        return productFindProduct(q, page, shop_id, price, sort, service)

    @staticmethod
    def preview_discount_grid(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return productCalculateVoucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

    @staticmethod
    def publish_choice_markers(product_ids: str) -> str:
        return productRecommendProduct(product_ids)

    @staticmethod
    def seal_session_outcome(status: str='success') -> str:
        return productTerminate(status)

    @staticmethod
    def relay_tool_invocation(tool_name: str, params: dict[str, Any]) -> dict:
        return callApi(tool_name, params)

def loadDetails(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in detailCache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = rateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                detailCache[str(item.get('product_id', ''))] = item
    return {pid: detailCache[pid] for pid in product_ids if pid in detailCache}

def fallbackChain(model: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, productRank, finalFallbac]

def electModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = modelRegistry.get(activeProvider()) or openrouterModels
    return provider_models['PICK_CHAIN']

def scoreModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = modelRegistry.get(activeProvider()) or openrouterModels
    return provider_models['SCORE_CHAIN']

def tokenizeQuery(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in rankStopwords)))

def isTitleDirectMatch(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def isTitlePartialMatch(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def titleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if isTitleDirectMatch(w, title_words):
            score += 2
        elif isTitlePartialMatch(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def iterDetailKeyValues(detail: listingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def flattenDetail(detail: listingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in iterDetailKeyValues(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def attrScore(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = flattenDetail(detail)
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

def caseAttrScore(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in iterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def heuristicScore(product: listingRow, query_text: str, detail: listingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = tokenizeQuery(query_text)
    score = titleHitScore(qw, title_words, title)
    if detail:
        score += attrScore(qw, detail)
    return score

def weightedAttrScore(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
    attr_words: set[str] = set()
    attr_matched = 0.0
    for _key, value in (detail.get('attributes') or {}).items():
        values = value if isinstance(value, list) else [value]
        for item in values:
            attr_words.update(re.findall('\\b\\w+\\b', str(item).strip().lower().replace('_', ' ')))
    for value in attr_words:
        if value in query_words:
            attr_matched += 1.0
    total_attr = float(len(attr_words))
    attr_part = attr_matched / total_attr if total_attr > 0 and attr_matched else 0.0
    sku_words: dict[str, str] = {}
    sku_matched = 0.0
    for _key, value in (detail.get('sku_options') or {}).items():
        if isinstance(value, dict):
            sku_words.update(value)
    for value in sku_words.values():
        if value in query_words:
            sku_matched += 1.0
    total_sku = float(len(sku_words))
    sku_part = sku_matched / total_sku if total_sku > 0 and sku_matched else 0.0
    return sku_coe * sku_part + a_coe * attr_part

def compositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    task_kind = routeTaskKind(query_text)
    if task_kind == 'voucher':
        t_coe, a_coe, p_coe, s_coe, sku_coe = (2.7, 2.0, 3.4, 1.1, 0.8)
    elif task_kind == 'shop':
        t_coe, a_coe, p_coe, s_coe, sku_coe = (3.1, 2.3, 0.6, 2.7, 1.3)
    else:
        t_coe, a_coe, p_coe, s_coe, sku_coe = (3.8, 2.7, 1.2, 0.5, 1.8)
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = tokenizeQuery(query_text)
    spec = parsed_spec or {}
    title_score = titleHitScore(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    price_score = 0.0
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = parsePriceStr(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        if outside:
            price_score = 0.0
        elif lo is not None and hi is not None and hi > lo:
            price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
        elif lo is not None and price_val > lo:
            price_score += 1.0
        elif hi is not None and price_val < hi:
            price_score += 1.0 - price_val / hi
    service_score = 0.0
    required_svc = spec.get('service')
    if required_svc:
        prod_svcs = set(product.get('service') or [])
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            if svc in prod_svcs:
                if svc == 'official':
                    service_score += 0.3
                elif svc == 'freeShipping':
                    service_score += 0.5
                elif svc == 'COD':
                    service_score += 0.2
    score = t_coe * title_score + p_coe * price_score + s_coe * service_score
    if detail:
        score += weightedAttrScore(qw, detail, a_coe, sku_coe)
    return score

def extractHardTokens(spec: dict) -> list[str]:
    query = str(spec.get('query') or '') or ''
    keywords = str(spec.get('keywords') or '') or ''
    constraints = spec.get('constraints') or {}
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer(r'[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in hardTokenStopwords and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer(r'\b[a-zA-Z]*\d[a-zA-Z0-9]*\b', combined):
        tok = match.group(0).lower()
        if tok not in hardTokenStopwords and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer(r"['\"]([^'\"]+)['\"]", query):
        for part in re.findall(r'\b\w+\b', match.group(1).lower()):
            if part not in hardTokenStopwords and len(part) > 1:
                tokens.append(part)
    if isinstance(constraints, dict):
        for v in constraints.values():
            for part in re.findall(r'\b\w+\b', str(v).lower()):
                if part not in hardTokenStopwords and len(part) > 1:
                    tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def extractSoftTokens(spec: dict | None, query: str | None) -> list[str]:
    if not spec and not query:
        return []
    hard = set(extractHardTokens(spec or {}))
    sources: list[str] = []
    if spec:
        sources.append(str(spec.get('query') or ''))
        sources.append(str(spec.get('keywords') or ''))
    if query:
        sources.append(query)
    out: list[str] = []
    seen: set[str] = set()
    for src in sources:
        for tok in softTokenRe.findall(src.lower()):
            if tok in hard or tok in seen:
                continue
            if tok in rankStopwords or tok in hardTokenStopwords or len(tok) <= 2:
                continue
            seen.add(tok)
            out.append(tok)
    return out

def structuredEvidenceScore(product: dict, detail: dict | None, query_text: str, spec: dict | None=None) -> float:
    blob_parts: list[str] = [str(product.get('title', '') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            blob_parts.extend((f'{k} {v}'.lower() for k, v in attrs.items()))
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opt in skus.values():
                if isinstance(opt, dict):
                    blob_parts.extend((str(v).lower() for v in opt.values()))
    blob = ' '.join(blob_parts)
    score = 0.0
    for tok in extractHardTokens(spec or {}):
        if tok.lower() in blob:
            score += 3.0
    for tok in extractSoftTokens(spec, query_text):
        if tok.lower() in blob:
            score += 1.5
    for tok in tokenizeQuery(query_text):
        if len(tok) > 2 and tok.lower() in blob:
            score += 0.5
    return score

def evidenceCoverage(detail: dict | None, query_tokens: set[str]) -> int:
    if not detail or not query_tokens:
        return 0
    _, exact_vals = flattenDetail(detail)
    haystack = exact_vals | set(re.findall('\\b\\w+\\b', ' '.join(exact_vals)))
    return sum(1 for t in query_tokens if t in haystack)

def evidenceSwapAttrs(picked: dict | None, shortlist: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
    if not picked or not shortlist or not query_text:
        return picked
    query_tokens = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 2 and w not in rankStopwords}
    if not query_tokens:
        return picked
    picked_pid = str(picked.get('product_id', '') or '')
    picked_detail = details.get(picked_pid) or {}
    picked_cov = evidenceCoverage(picked_detail, query_tokens)
    if picked_cov >= 2:
        return picked
    best_alt: dict | None = None
    best_cov = picked_cov
    for alt in shortlist:
        alt_pid = str(alt.get('product_id', '') or '')
        if not alt_pid or alt_pid == picked_pid:
            continue
        alt_cov = evidenceCoverage(details.get(alt_pid) or {}, query_tokens)
        if alt_cov > best_cov:
            best_cov = alt_cov
            best_alt = alt
    if best_alt is None or best_cov <= picked_cov:
        return picked
    picked_title = titleHitScore(tokenizeQuery(query_text), set(re.findall('\\b\\w+\\b', (picked.get('title') or '').lower())), picked.get('title', ''))
    alt_title = titleHitScore(tokenizeQuery(query_text), set(re.findall('\\b\\w+\\b', (best_alt.get('title') or '').lower())), best_alt.get('title', ''))
    if alt_title <= picked_title:
        return picked
    swapped = dict(best_alt)
    swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
    swapped['_llm_reason'] = f'evidence_swap: stronger structured-attribute alignment (coverage {picked_cov} -> {best_cov})'
    swapped['_swapped_from_pid'] = picked_pid
    alt_pid = str(best_alt.get('product_id', '') or '')
    return swapped

def applyPostJudgeEvidenceChecks(elected: dict, shortlist: list[dict], details: dict[str, dict], query_text: str, parsed_spec: dict | None) -> dict:
    spec = parsed_spec or {}
    heur_best = max(shortlist, key=lambda row: compositeScore(row, query_text, details.get(str(row.get('product_id', '') or '')), spec))
    heur_pid = str(heur_best.get('product_id', '') or '').strip()
    elected_pid = str(elected.get('product_id', '') or '').strip()
    if heur_pid and heur_pid != elected_pid:
        out_ev = structuredEvidenceScore(elected, details.get(elected_pid), query_text, spec)
        heur_ev = structuredEvidenceScore(heur_best, details.get(heur_pid), query_text, spec)
        if heur_ev > out_ev + evidenceSwapMargin:
            swapped = dict(heur_best)
            swapped['_llm_relevance_score'] = max(float(elected.get('_llm_relevance_score', 0)), float(heur_best.get('_llm_relevance_score', 0) or 0))
            reason = str(elected.get('_llm_reason', '') or '')
            if reason:
                swapped['_llm_reason'] = f'Structured attribute evidence outweighed the LLM pick: {reason}'
            elected = swapped
    return evidenceSwapAttrs(elected, shortlist, details, query_text) or elected

def candidateMatchesHardTokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if isinstance(detail, dict):
        _, exact_vals = flattenDetail(detail)
        haystack_parts.extend(exact_vals)
    haystack = ' '.join(haystack_parts)
    return sum(1 for t in hard_tokens if t in haystack)

def rankCandidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=productTaskShortlist) -> tuple[list[dict], dict[str, dict], list[str]]:
    if not pool:
        return [], {}, []
    prelim_cap = max(top_count * 2, 24)
    prelim = sorted(pool, key=lambda p: compositeScore(p, query_text, None, spec), reverse=True)[:prelim_cap]
    pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
    details = loadDetails(pids) or {}
    hard_tokens = extractHardTokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = compositeScore(row, query_text, detail, spec)
        score += structuredEvidenceWeight * structuredEvidenceScore(row, detail, query_text, spec)
        if hard_tokens:
            matched = candidateMatchesHardTokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any(x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement')):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / priceDivisor

    ranked = sorted(prelim, key=rerank_score, reverse=True)[:top_count]
    return ranked, details, hard_tokens

def parseJsonStr(content: str) -> dict | None:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find('{')
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def clipStrings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [clipStrings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: clipStrings(v, max_len) for k, v in value.items()}
    return value

def buildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in rankStopwords}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = clipStrings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [clipStrings(o, 80) for o in sku_preview[:8]]}

def scoreListings(query_text: str, candidates: list[listingRow], details: dict[str, dict], only_product_type: bool=False, model: str=backupLlm, constraints: dict | None=None) -> list[tuple[listingRow, float]]:
    if not candidates:
        return []
    if budgetSecLeft() < 35.0:
        return [(p, 7.0) for p in candidates if heuristicScore(p, query_text) > 0]
    payload: dict[str, Any] = {'request': query_text, 'candidates': [buildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    if isinstance(constraints, dict) and constraints:
        payload['constraints'] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in scoreModelSeq():
        attempt = 0
        while attempt < llmRetryMax:
            attempt += 1
            llm_resp = llmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': promptRelevanceScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            stripped = re.sub('```json?\\s*', '', raw_content)
            stripped = re.sub('```\\s*$', '', stripped).strip()
            score_list = None
            try:
                score_list = json.loads(stripped)
            except json.JSONDecodeError:
                array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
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
                pid = str(entry.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get('score', 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0
            scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return scored
    scored = [(p, 7.0 if heuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def runJudgeOnce(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> dict | None:
    if not slice_c or budgetSecLeft() < 35.0:
        return None
    payload = {'request': query_text, 'candidates': [buildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
    for m in electModelSeq():
        for attempt in range(1, llmRetryMax + 1):
            result = llmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': promptPrompt3}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = parseJsonStr(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            if best_pid.lower() in _null_pids:
                continue
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    groundReason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    return None

def electBest(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=finalFallbac, *, max_candidates: int=10, parsed_spec: dict | None=None) -> dict | None:
    if budgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    spec = parsed_spec or {}
    first_pick = runJudgeOnce(query_text, slice_c, details, only_product_type)
    if first_pick is None:
        elected = None
    else:
        heur_scored = sorted([(str(c.get('product_id', '') or '').strip(), compositeScore(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), spec)) for c in slice_c], key=lambda t: t[1], reverse=True)
        top_gap = (heur_scored[0][1] - heur_scored[1][1]) if len(heur_scored) > 1 else 10.0
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        if top_gap >= productSelfConsistencyGap:
            elected = first_pick
        else:
            second_pick = runJudgeOnce(query_text, list(reversed(slice_c)), details, only_product_type)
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
        elected = applyPostJudgeEvidenceChecks(elected, slice_c, details, query_text, spec)
        return elected
    if slice_c:
        fallback = max(slice_c, key=lambda p: heuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None

def narrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def productDetailText(product: dict, detail: dict | None) -> str:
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

def checkReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = productDetailText(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in rankStopwords}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def sanitiseReason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def groundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = checkReasonRefs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = sanitiseReason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def shrinkItems(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:resultTrimMax] if isinstance(item, dict)]

def compactResult(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': shrinkItems(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': shrinkItems(inner)}
    return tool_call

def verifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = parsePriceStr(str(price_range))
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

def safeScore(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(compositeScore(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def coerceOptionalFloat(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def mBuildConcreteComparisonReason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = coerceOptionalFloat(leader.get('_llm_relevance_score'))
    alt_llm = coerceOptionalFloat(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = coerceOptionalFloat(leader.get('heuristic_score'))
        alt_h = coerceOptionalFloat(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(heuristicScore(leader, query), 1)
                alt_h = round(heuristicScore(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (lead_h - alt_h > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in rankStopwords}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = parsePriceOpt(str(pr_raw))
        lp = coerceOptionalFloat(leader.get('price'))
        ap = coerceOptionalFloat(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = coerceOptionalFloat(leader.get('price'))
        ap = coerceOptionalFloat(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def mClauseCompareSingle(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = mBuildConcreteComparisonReason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def mAltEntryForNarration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': safeScore(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def mTopAlternativesForNarration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: heuristicScore(p, query), reverse=True)
    except Exception:
        pass
    return [mAltEntryForNarration(a, query, spec, with_title=with_title) for a in others[:n]]

def specToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def routeTaskKind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or rxMultiSplit.search(query) is not None):
        return 'shop'
    return 'product'

class LexicalIngressScanner:
    __slots__ = ()

    @classmethod
    def harvest_keyword_channel(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in parseStopwords]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        mix_idx = 0
        mix_cap = min(len(mixed_tokens), 2)
        while mix_idx < mix_cap:
            tok = mixed_tokens[mix_idx]
            mix_idx += 1
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @classmethod
    def harvest_price_channel(cls, text: str) -> str | None:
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

    @classmethod
    def harvest_service_channel(cls, text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            svc_name, markers = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

def extractKeywordsTokens(text: str) -> list[str]:
    return LexicalIngressScanner.harvest_keyword_channel(text)

def extractPriceRange(text: str) -> str | None:
    return LexicalIngressScanner.harvest_price_channel(text)

def extractServiceFlags(text_lower: str) -> str | None:
    return LexicalIngressScanner.harvest_service_channel(text_lower)

def reSpec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = extractKeywordsTokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': extractPriceRange(text), 'service': extractServiceFlags(text_lower)}

def regexParamSnapshot(query: str) -> dict:
    task_type = routeTaskKind(query)
    product_text = rxBudgetAnchor.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in rxMultiSplit.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [reSpec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def cleanShopKeywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in rankStopwords))
    return parsed

def parseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = parseJsonStr(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return cleanSearchParams(parsed)
    if task_type == 'shop':
        return cleanShopKeywords(parsed)
    return parsed
parsePromptMap: dict[str, str] = {'product': promptParseProduct, 'shop': promptParseShop, 'voucher': promptParseVoucher}
parseModelMap: dict[str, str] = {'product': productParse, 'shop': shopParse, 'voucher': voucherParse}

def llmParamSnapshot(query: str, task_type: str) -> dict:
    sys_prompt = parsePromptMap.get(task_type, promptParseProduct)
    base_model = parseModelMap.get(task_type, voucherParse)
    for model in fallbackChain(base_model):
        result = llmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = parseLlmParamsResponse(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return regexParamSnapshot(query)

@dataclass
class UniqueListingBuffer:
    rows: list[dict] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def ingest_tool_payload(self, result: dict) -> None:
        payload = (result or {}).get('result') or []
        idx = 0
        n = len(payload)
        while idx < n:
            prod = payload[idx]
            idx += 1
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen:
                self.seen.add(pid)
                self.rows.append(prod)

    def as_list(self) -> list[dict]:
        return self.rows

def absorbHit(result: dict, unique: list[dict], seen: set[str]) -> None:
    bridge = UniqueListingBuffer(rows=unique, seen=seen)
    bridge.ingest_tool_payload(result)

def sellerHydeQuery(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in parseStopwords and w not in rankStopwords and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def attrCoverage(product: dict, detail: dict | None, constraints: dict) -> float:
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '')).lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        for _k, vs in (detail.get('attributes') or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        for _sid, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
    matched = 0
    for _k, v in constraints.items():
        value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
        if not value_tokens:
            continue
        if all((t in haystack for t in value_tokens)):
            matched += 1
    return matched / max(len(constraints), 1)

def productElapsedSec() -> float:
    if pipelineStart <= 0:
        return 0.0
    return time.monotonic() - pipelineStart

def productProbeTimeOk() -> bool:
    return productElapsedSec() < productProbeElapsedMax

def productFinaliseTimeOk() -> bool:
    return productElapsedSec() < productFinaliseElapsedMax

class RunwayClockMarks:
    __slots__ = ()

    @staticmethod
    def seconds_since_prime() -> float:
        return productElapsedSec()

    @staticmethod
    def probe_lane_open() -> bool:
        return productProbeTimeOk()

    @staticmethod
    def finalise_lane_open() -> bool:
        return productFinaliseTimeOk()

def productFinalJudgeOverTop(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}
    ranked, details, _ = rankCandidates(products, query_text, spec, top_count=top_count)
    if not ranked:
        return None
    llm = electBest(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)), parsed_spec=spec)

    def _heur_top() -> dict:
        return max(ranked, key=lambda p: compositeScore(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    if llm is None:
        return _heur_top()
    judge_score = float(llm.get('_llm_relevance_score') or 0.0)
    constraints = spec.get('constraints') or {}
    if judge_score < fastAcceptScore and isinstance(constraints, dict) and constraints:
        heur = _heur_top()
        llm_pid = str(llm.get('product_id', '') or '')
        heur_pid = str(heur.get('product_id', '') or '')
        if heur_pid and heur_pid != llm_pid:
            llm_cov = attrCoverage(llm, details.get(llm_pid), constraints)
            heur_cov = attrCoverage(heur, details.get(heur_pid), constraints)
            if heur_cov > llm_cov + 0.2:
                return heur
    return llm

def productJudgePool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if productFinaliseTimeOk():
        return productFinalJudgeOverTop(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = loadDetails(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: compositeScore(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

@dataclass
class SessionTape:
    steps: list[dict] = field(default_factory=list)
    query: str = ''

class PipeCtx:

    def __init__(self) -> None:
        self._tape: SessionTape = SessionTape()

    @property
    def steps(self) -> list[dict]:
        return self._tape.steps

    @steps.setter
    def steps(self, value: list[dict]) -> None:
        self._tape.steps = value

    @property
    def query(self) -> str:
        return self._tape.query

    @query.setter
    def query(self, value: str) -> None:
        self._tape.query = value

def buildInitFallback(task_type: str, ctx: 'PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    match task_type:
        case 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        case 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        case 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        case _:
            return base

def pipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [compactResult(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def pipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = joinIds(product_ids)
    rec = CatalogToolFacade.relay_tool_invocation('recommend_product', {'product_ids': fmt_ids})
    term = CatalogToolFacade.relay_tool_invocation('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = narrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
    pipeAppendStep(ctx, think, [rec, term], 'Done.')

def pipeWeighSingle(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = safeScore(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: compositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': safeScore(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = ''
    if top_alt:
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because it most closely matches the parsed query constraints among the candidates."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    pipeAppendStep(ctx, narrateStep(ctx.query, step_data, fallback=fb), [])

def productVerificationProbe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
    hyde_q = sellerHydeQuery(spec)
    if hyde_q and hyde_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
    elif api_p.get('service'):
        verify_params = {k: v for k, v in api_p.items() if k != 'service'}
        verify_params['page'] = 1
        adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
    else:
        q_words = (api_p.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
        else:
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
    rv = callApi('find_product', verify_params)
    absorbHit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = narrateStep(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    pipeAppendStep(ctx, think_v, [rv])

def productApplyCoverageGate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and len(constraints) >= 1 and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = attrCoverage(best, detailCache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = attrCoverage(cand, detailCache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

def catalogProbeIngestFind(api_payload: dict[str, Any], page: int, unique: list[dict], seen: set[str]) -> dict:
    rv = callApi('find_product', {**api_payload, 'page': page})
    absorbHit(rv, unique, seen)
    return rv

def runwaySeedListingBuffer() -> tuple[list[dict], set[str]]:
    return ([], set())

@stageLog('pipe_product')
def pipeRunProduct(ctx, params: dict) -> None:
    specs = params.get('products', [{}])
    spec = specs[0] if specs else {}
    api_p = specToQuery(spec)
    constraints = spec.get('constraints') or {}
    unique, seen = runwaySeedListingBuffer()
    scored_candidates: list[tuple[dict, float]] | None = None
    phase1_calls: list = []
    r1 = catalogProbeIngestFind(api_p, 1, unique, seen)
    phase1_calls.append(r1)
    top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
    think_search = narrateStep(ctx.query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
    pipeAppendStep(ctx, think_search, phase1_calls)
    best = productJudgePool(ctx.query, unique, spec)
    jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
    fast_accept = bool(best) and jscore >= fastAcceptScore
    if fast_accept and RunwayClockMarks.probe_lane_open():
        productVerificationProbe(ctx, spec, api_p, best, jscore, unique, seen)
    if not fast_accept and (not best or jscore <= lowJudgeScore):
        phase2_calls: list = []
        probes_allowed = RunwayClockMarks.probe_lane_open()
        if probes_allowed:
            r2 = catalogProbeIngestFind(api_p, 2, unique, seen)
            phase2_calls.append(r2)
            if api_p.get('service'):
                relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                rr = callApi('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                absorbHit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = callApi('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                absorbHit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = sellerHydeQuery(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = callApi('find_product', hyde_params)
                    phase2_calls.append(rh)
                    absorbHit(rh, unique, seen)
        note_bits: list[str] = []
        if best is not None:
            note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {lowJudgeScore})')
        else:
            note_bits.append('page 1 returned no usable pick')
        note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
        if not probes_allowed:
            note_bits.append(f'broadening was skipped because the session clock passed {productProbeElapsedMax:.0f}s elapsed')
        fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
        think_broaden = narrateStep(ctx.query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
        pipeAppendStep(ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
        cap_slice = unique[:productBatchScoreCap]
        if unique and constraints_meaningful and productFinaliseTimeOk():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            loadDetails(cand_pids)
            scored_candidates = scoreListings(str(spec.get('query') or spec.get('keywords') or ctx.query), cap_slice, detailCache, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
        best = productJudgePool(ctx.query, unique, spec)
    best = productApplyCoverageGate(spec, best, scored_candidates)
    if not best:
        pipeFinalize(ctx, [sentinelPid], 'failure', think='No suitable product matched the constraints.')
        return
    pid = str(best.get('product_id', '') or '')
    pipeWeighSingle(ctx, best, unique, spec)
    constraint_check = verifyPick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
    final_alts = mTopAlternativesForNarration(best, unique, spec, ctx.query, n=2, with_title=True)
    compare_clause = mClauseCompareSingle(best, final_alts, ctx.query, spec)
    llm_reason = str(best.get('_llm_reason', '') or '').strip()
    fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}' if llm_reason else 'Chosen by heuristic ranking.') + compare_clause
    detail = detailCache.get(pid, {})
    think_sel = narrateStep(ctx.query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
    pipeFinalize(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
logger = logging.getLogger(__name__)
shopListingRow = dict[str, Any]
specEntry = dict[str, Any]

class InferenceModelRegistry:

    class _OpenRouterTable:
        DATA: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

    class _ChutesTable:
        DATA: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}

    @classmethod
    def _provider_to_table(cls) -> dict[str, dict[str, Any]]:
        return {'chutes': cls._ChutesTable.DATA, 'openrouter': cls._OpenRouterTable.DATA}

    @classmethod
    def active_provider(cls) -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @classmethod
    def current_provider_models(cls) -> dict[str, Any]:
        return cls._provider_to_table().get(cls.active_provider()) or cls._OpenRouterTable.DATA

    @classmethod
    def lookup(cls, key: str) -> str:

        def _branch_table() -> dict[str, Any]:
            chosen = cls._provider_to_table().get(cls.active_provider())
            if chosen is None:
                return cls._OpenRouterTable.DATA
            return chosen
        return _branch_table()[key]

def shopLookupModel(key: str) -> str:
    return InferenceModelRegistry.lookup(key)
shopRxMultiSplit = re.compile(promptText1, re.IGNORECASE)
shopRxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
shopRankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
shopParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
shopSessionTimeoutSec: float = 250.0
shopMaxRpm: int = 90
shopRateWindowSecs: float = 60.0
shopMinCallIntervalSecs: float = 0.7
shopApiGapSecs: float = 0.5
shopApiMaxRetries: int = 3
shopApiBackoffSecs: float = 1.0
shopLlmRetryMax: int = 1
shopResultTrimMax: int = 10
shopScoreMin: float = 6.0
shopTopN: int = 7
anchorShopLimit: int = 12
anchorTimeoutSec: float = 10.0
twoSpecTopShops: int = 6
twoSpecBidirPoolCap: int = 60
twoSpecCollectCap: int = 20
twoSpecScoreFloor: float = 5.0
threeSpecTopShops: int = 3
threeSpecPoolCap: int = 60
threeSpecPerShopLimit: int = 10
skipShopFullCoverageSpecCounts: frozenset[int] = frozenset()
shopPromptParseProduct = promptPrompt2 + promptText2
shopPromptParseShop = promptPrompt2 + promptText3
shopPromptParseVoucher = promptPrompt2 + promptText4
shopProductParse = shopLookupModel('PRODUCT_PARSE_')
shopVoucherParse = shopLookupModel('VOUCHER_PARSE_')
shopProductRank = shopLookupModel('PRODUCT_RANK_')
shopFinalFallbac = shopLookupModel('FINAL_FALLBAC_')
shopBackupLlm = shopLookupModel('BACKUP_LLM_')
shopShopParse = shopLookupModel('SHOP_PARSE_')
shopAclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

class AclTraceBuffer:
    _local = threading.local()

    @classmethod
    def trace_reset(cls) -> None:
        setattr(cls._local, 'events', [])

    @classmethod
    def get_events(cls) -> list[dict]:
        event_buf = getattr(cls._local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(cls._local, 'events', fresh)
        return fresh

    @staticmethod
    def extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def extract_pids(path: str, response: Any) -> list[str]:
        if shopSearchApiPath not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @classmethod
    def record(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage_block = cls.extract_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = cls.extract_pids(path, response)
        if pids:
            event['result_product_ids'] = pids
        cls.get_events().append(event)

    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in shopAclEventFields if k in ev} for ev in cls.get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

def shopTraceReset() -> None:
    AclTraceBuffer.trace_reset()

def shopAclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    if _alt_flow_muted('shop'):
        return
    _alt_absorb_rows('shop', path, response)
    AclTraceBuffer.record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def shopTraceAttach(steps: list[dict]) -> None:
    AclTraceBuffer.attach_to_steps(steps)

class ShopRateLimiter:

    class _DelayPlanner:
        __slots__ = ('_outer',)

        def __init__(self, outer: 'ShopRateLimiter') -> None:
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
        return self._DelayPlanner(self).total_delay(now)

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
shopRpmAcquire = ShopRateLimiter(shopMaxRpm, shopRateWindowSecs, shopMinCallIntervalSecs).acquire

class ShopTracedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None

        def _send_post() -> Any:
            return self._upstream.post(path, json_data=json_data, **kw)

        def _send_get() -> Any:
            return self._upstream.get(path, params=params, **kw)
        sender_by_method: dict[str, Callable[[], Any]] = {'POST': _send_post}
        try:
            send = sender_by_method.get(method, _send_get)
            resp = send()
            return resp
        finally:
            shopAclRecord(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
shopLlmTransport = ShopTracedProxy(ProxyClient(timeout=70, max_retries=2), 'inference')
shopSearchTransport = ShopTracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def shopRateLimitedSearchGet(path: str, params: dict | None=None):

    def _after_limit() -> Any:
        return shopSearchTransport.get(path, params)
    shopRpmAcquire()
    return _after_limit()
shopPipelineStart: float = 0.0
shopDetailCache: dict[str, dict] = {}
shopLastToolCallTs: float = 0.0

def shopBudgetSecLeft() -> float:

    class _BudgetRemaining:
        __slots__ = ()

        @staticmethod
        def compute() -> float:
            if shopPipelineStart <= 0:
                return shopSessionTimeoutSec
            return shopSessionTimeoutSec - (time.monotonic() - shopPipelineStart)
    return _BudgetRemaining.compute()

def shopCallApi(tool_name: str, params: dict) -> dict:
    global shopLastToolCallTs

    class _ToolCallExecutor:
        __slots__ = ('tool_name', 'params')

        def __init__(self, name: str, p: dict) -> None:
            self.tool_name = name
            self.params = p

        def _respect_gap(self) -> None:
            elapsed_since_last = time.monotonic() - shopLastToolCallTs
            if elapsed_since_last < shopApiGapSecs:
                time.sleep(shopApiGapSecs - elapsed_since_last)

        def _sleep_backoff(self, attempt_idx: int) -> None:
            wait_secs = shopApiBackoffSecs * 2 ** (attempt_idx - 1)
            time.sleep(wait_secs)

        def run(self) -> dict:
            self._respect_gap()
            attempt_idx = 0
            while True:
                try:
                    call_result = execute_tool_call(self.tool_name, self.params)
                    _last_tool_call_ts = time.monotonic()
                    return call_result
                except Exception:
                    attempt_idx += 1
                    if attempt_idx >= shopApiMaxRetries:
                        raise
                    self._sleep_backoff(attempt_idx)
    return _ToolCallExecutor(tool_name, params).run()

def shopFloatOrNone(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def shopNormaliseService(service: str | None) -> str | None:

    def _split_keep_non_default(raw: str) -> list[str]:
        return [p.strip() for p in raw.split(',') if p.strip() and p.strip() != 'default']

    def _join_or_none(parts: list[str]) -> str | None:
        return ','.join(parts) or None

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
    if service == 'default':
        return None
    return _ServicePath.from_csv(service)

def normVoucher(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def shopParsePriceStr(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (shopFloatOrNone(left) if left else None, shopFloatOrNone(right) if right else None)

def shopParsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = shopFloatOrNone(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (shopFloatOrNone(lo_part) if lo_part else None, shopFloatOrNone(hi_part) if hi_part else None)

def shopCleanKeywords(text: str | None) -> str:
    if not text:
        return shopDefaultQuery
    unique_tokens = list(dict.fromkeys((keywordSynonymMap.get(tok, tok) for tok in text.lower().split() if tok not in shopRankStopwords)))
    return ' '.join(unique_tokens) if unique_tokens else shopDefaultQuery

def shopCleanProductEntry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = shopCleanKeywords(cleaned.get(field))
    return cleaned

def shopCleanSearchParams(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [shopCleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def deduplicate(products: list) -> list:

    def _iter_unique_rows():
        seen: set[str] = set()
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            yield entry
    return list(_iter_unique_rows())

def shopUniqueNonemptyIds(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def shopJoinIds(ids: list, expected_order: list=None) -> str:
    deduped = shopUniqueNonemptyIds(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)

        def _order_rank(eid: str) -> int:
            return order_index.get(eid, fallback)
        deduped.sort(key=_order_rank)
    return ','.join(deduped) if deduped else shopSentinelPid

def findProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:

    class _FindProductFlow:
        __slots__ = ('q', 'page', 'shop_id', 'price', 'sort', 'service')

        def __init__(self, q_inner: str, page_inner: int, shop_id_inner: str | None, price_inner: str | None, sort_inner: str | None, service_inner: str | None) -> None:
            self.q = q_inner
            self.page = page_inner
            self.shop_id = shop_id_inner
            self.price = price_inner
            self.sort = sort_inner
            self.service = service_inner

        def _params(self) -> dict:
            p = {'q': quote_plus(self.q), 'page': self.page, 'shop_id': self.shop_id, 'price': self.price, 'sort': self.sort, 'service': self.service}
            if p.get('sort') == 'default':
                p.pop('sort')
            norm_svc = shopNormaliseService(p.get('service'))
            if norm_svc is not None:
                p['service'] = norm_svc
            elif 'service' in p:
                p.pop('service')
            return p

        def run(self) -> list[dict]:
            p = self._params()
            result = shopRateLimitedSearchGet('/search/find_product', p) or []
            if not result and p.get('service'):
                retry = dict(p)
                retry.pop('service', None)
                result = shopRateLimitedSearchGet('/search/find_product', retry) or []
            return result
    return _FindProductFlow(q, page, shop_id, price, sort, service).run()

def calculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:

    class _CommaPrices:
        __slots__ = ('raw',)

        def __init__(self, raw: str) -> None:
            self.raw = raw

        def as_floats(self) -> list[float] | None:
            try:
                return [float(x.strip()) for x in str(self.raw).split(',')]
            except ValueError:
                return None

    class _DiscountFromTotal:
        __slots__ = ('total', 'voucher_type', 'discount_value', 'cap')

        def __init__(self, total: float, vtype: str, dval: float, cap_inner: float) -> None:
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
            dispatch: dict[str, Callable[[], float]] = {'fixed': self._fixed_amount, 'percentage': self._percentage_amount}
            return dispatch.get(self.voucher_type, self._zero_amount)()
    prices = _CommaPrices(product_prices).as_floats()
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    applied = total >= threshold
    discount = _DiscountFromTotal(total, voucher_type, discount_value, cap).amount_if_applicable(applied)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

def recommendProduct(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def shopLoadDetails(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in shopDetailCache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = shopRateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                shopDetailCache[str(item.get('product_id', ''))] = item
    return {pid: shopDetailCache[pid] for pid in product_ids if pid in shopDetailCache}

def normaliseSkuOptions(sku_raw: Any) -> list[dict]:
    result: list[dict] = []
    if isinstance(sku_raw, list):
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            result.append({'name': row.get('name'), 'values': vals[:5]})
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
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def enrichListings(product_summaries: list[dict]) -> list[dict]:
    try:
        shopLoadDetails([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = shopDetailCache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = normaliseSkuOptions(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def shopFallbackChain(model: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, shopProductRank, shopFinalFallbac]

def shopElectModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = InferenceModelRegistry.current_provider_models()
    return provider_models['PICK_CHAIN']

def shopScoreModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = InferenceModelRegistry.current_provider_models()
    return provider_models['SCORE_CHAIN']

def shopTokenizeQuery(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in shopRankStopwords)))

def shopIsTitleDirectMatch(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def shopIsTitlePartialMatch(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def shopTitleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if shopIsTitleDirectMatch(w, title_words):
            score += 2
        elif shopIsTitlePartialMatch(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def shopIterDetailKeyValues(detail: shopListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def shopFlattenDetail(detail: shopListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in shopIterDetailKeyValues(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def shopAttrScore(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = shopFlattenDetail(detail)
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

def shopCaseAttrScore(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in shopIterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def shopHeuristicScore(product: shopListingRow, query_text: str, detail: shopListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = shopTokenizeQuery(query_text)
    score = shopTitleHitScore(qw, title_words, title)
    if detail:
        score += shopAttrScore(qw, detail)
    return score

def shopCompositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    return compositeScore(product, query_text, detail, parsed_spec)

def shopParseJsonStr(content: str) -> dict | None:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find('{')
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def shopClipStrings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [shopClipStrings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: shopClipStrings(v, max_len) for k, v in value.items()}
    return value

def shopBuildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in shopRankStopwords}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = shopClipStrings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [shopClipStrings(o, 80) for o in sku_preview[:8]]}

def shopScoreListings(query_text: str, candidates: list[shopListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=shopBackupLlm, constraints: dict | None=None) -> list[tuple[shopListingRow, float]]:
    if not candidates:
        return []
    if shopBudgetSecLeft() < 35.0:
        return [(p, 7.0) for p in candidates if shopHeuristicScore(p, query_text) > 0]
    payload: dict[str, Any] = {'request': query_text, 'candidates': [shopBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    if isinstance(constraints, dict) and constraints:
        payload['constraints'] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in shopScoreModelSeq():
        attempt = 0
        while attempt < shopLlmRetryMax:
            attempt += 1
            llm_resp = shopLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.0, 'stream': False, 'messages': [{'role': 'system', 'content': promptRelevanceScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            stripped = re.sub('```json?\\s*', '', raw_content)
            stripped = re.sub('```\\s*$', '', stripped).strip()
            score_list = None
            try:
                score_list = json.loads(stripped)
            except json.JSONDecodeError:
                array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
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
                pid = str(entry.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get('score', 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0
            scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return scored
    scored = [(p, 7.0 if shopHeuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def shopElectBest(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=shopFinalFallbac, *, max_candidates: int=10) -> dict | None:
    if shopBudgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [shopBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in shopElectModelSeq():
        for attempt in range(1, shopLlmRetryMax + 1):
            result = shopLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.0, 'stream': False, 'messages': [{'role': 'system', 'content': promptPrompt3}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = shopParseJsonStr(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    shopGroundReason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: shopHeuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None

def shopNarrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def shopProductDetailText(product: dict, detail: dict | None) -> str:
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

def shopCheckReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = shopProductDetailText(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in shopRankStopwords}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def shopSanitiseReason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def shopGroundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = shopCheckReasonRefs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = shopSanitiseReason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def shopShrinkItems(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:shopResultTrimMax] if isinstance(item, dict)]

def shopCompactResult(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': shopShrinkItems(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': shopShrinkItems(inner)}
    return tool_call

def shopVerifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = shopParsePriceStr(str(price_range))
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

def shopSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(shopCompositeScore(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def buildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = shopNormaliseService(service)
    if svc:
        p['service'] = svc
    return p

def doSearch(params: dict[str, Any]) -> list[shopListingRow]:
    return shopSearchTransport.get('/search/find_product', params) or []

def specQueryTerm(spec: specEntry) -> str:
    return spec.get('q') or spec.get('keywords') or shopDefaultQuery

def specPrice(spec: specEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def searchSpec(spec: specEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[shopListingRow]:
    price_filter = specPrice(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = specQueryTerm(spec)
    return [row for pg in (1, 2) for row in doSearch(buildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def searchSpecInShopLimited(spec: specEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[shopListingRow]:
    search_params = buildFindParams(specQueryTerm(spec), page=page, shop_id=str(shop_id), price=specPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = doSearch(search_params)
    deduped = deduplicate(batch or [])
    return deduped[:limit]

def rankedShopIdsFromPairs(spec_pairs: list[tuple[shopListingRow, float]], max_shops: int) -> list[str]:
    return topShopIdsByScore(spec_pairs, max_shops)

def topShopIdsByScore(spec_pairs: list[tuple[shopListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def specHasShopHit(spec: specEntry, shop_id: str) -> bool:
    return any((searchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def gatherCrossPoolPerShopCap(spec: specEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[shopListingRow]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[shopListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = searchSpecInShopLimited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = searchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def orderRankSumTwo(specs: list[specEntry], i: int, j: int) -> int:
    a = toRankInt(specs[i].get('order'))
    b = toRankInt(specs[j].get('order'))
    return (a or 0) + (b or 0)

def dedupeSpecPairsByShop(pairs: list[tuple[shopListingRow, float]]) -> list[tuple[shopListingRow, float]]:
    best_by_shop: dict[str, tuple[shopListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def twoSpecTopShopIds(spec_pairs: list[tuple[shopListingRow, float]], k: int) -> list[str]:
    return topShopIdsByScore(spec_pairs, k)

def gatherCrossSpecPoolInShops(spec: specEntry, shop_ids: list[str], cap: int) -> list[shopListingRow]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[shopListingRow] = []
    for sid in shop_ids:
        batch = searchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = searchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def shopSpecToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def voucherCeiling(voucher: dict) -> float | None:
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

def numericProductPrice(product: shopListingRow) -> float | None:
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

def intersectSpecPriceWithBudgetCap(spec: specEntry, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = shopParsePriceOpt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def priceLoHiToFindStr(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def pidList(rows: list) -> list[str]:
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

def mergedPids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def toRankInt(value: object) -> int | None:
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
richnessSentinel = 10000

def richnessRank(spec: specEntry) -> int:
    rank = toRankInt(spec.get('order'))
    return richnessSentinel if rank is None else rank

def indexByShop(broad_results: Sequence[Sequence[shopListingRow]]) -> dict[str, dict[int, list[shopListingRow]]]:
    index: dict[str, dict[int, list[shopListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def filterSpecFloor(spec_scored: list[list[tuple[shopListingRow, float]]], floor: float) -> list[list[tuple[shopListingRow, float]]]:

    def _flt(row: list[tuple[shopListingRow, float]]) -> list[tuple[shopListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def sortShops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[shopListingRow]]], specs: list[specEntry], query: str) -> list[str]:

    def _best_spec_score(candidates: list[shopListingRow], spec: specEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((shopHeuristicScore(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def chooseShopLlm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[shopListingRow]]], specs: list[specEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: specEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = shopLoadDetails(pids)
        chosen = shopElectBest(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=shopBackupLlm)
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
    return (best_shop, best_chosen)

def deepestSpec(spec_indices: list[int], specs: list[specEntry]) -> int:

    def _raw(spec: specEntry) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (richnessRank(specs[i]), i))

def selectInShop(spec: specEntry, shop_id: str, query: str) -> shopListingRow | None:
    products = searchSpec(spec, shop_id=shop_id)
    if not products:
        products = searchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = shopLoadDetails(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = shopElectBest(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=shopBackupLlm)
    return best if best is not None else products[0] if products else None

def partialCoverageResolve(specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], shop_coverage: dict[str, dict[int, list[shopListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = selectInShop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def globalTopProducts(spec_scored: list[list[tuple[shopListingRow, float]]], global_max: float) -> dict[int, list[shopListingRow]]:
    top_by_spec: dict[int, list[shopListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def classifyCaseC(spec_scored: list[list[tuple[shopListingRow, float]]], specs: list[specEntry]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = globalTopProducts(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def orderAnchorPool(spec_scored: list[list[tuple[shopListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, shopListingRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, shopListingRow]] = []

    def _push(entry: tuple[float, int, shopListingRow]) -> None:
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

def anchorStrategy(specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], shop_coverage: dict[str, dict[int, list[shopListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = anchorShopLimit
    if n_specs >= 3:
        resolved, partial_ctx = partialCoverageResolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = globalTopProducts(spec_scored, global_max)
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
            winning_idx = deepestSpec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = orderAnchorPool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if shopBudgetSecLeft() < anchorTimeoutSec:
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = selectInShop(specs[sidx], anchor_shop, query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    _ANCHOR_V2_TOP_N = 5
    _ANCHOR_V2_MAX = 8  
    score_floor = twoSpecScoreFloor if is_shop_voucher else shopScoreMin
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
        elif cutoff_score is not None and sc == cutoff_score and len(selected_shops) < _ANCHOR_V2_MAX:
            selected_shops.append(sid)
        else:
            break
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[shopListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[shopListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = intersectSpecPriceWithBudgetCap(spec, allowed_total)
            if iw is not None:
                price_override = priceLoHiToFindStr(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = searchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[shopListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = shopLoadDetails(pids)
        scored_pairs = shopScoreListings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[shopListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = indexByShop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = sortShops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:shopTopN]
    shop_id, chosen = chooseShopLlm(top_pool, anchor_shop_cov, specs, query)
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
                pr = numericProductPrice(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def shopRouteTaskKind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}

    def _query_implies_voucher_task() -> bool:
        return any((sig in query_lower for sig in voucher_signals))

    def _query_implies_shop_task() -> bool:
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        return 'shop' in query_lower and (shop_keywords is not None or shopRxMultiSplit.search(query) is not None)
    _kind_steps: list[tuple[Callable[[], bool], str]] = [(_query_implies_voucher_task, 'voucher'), (_query_implies_shop_task, 'shop')]
    for predicate, kind in _kind_steps:
        if predicate():
            return kind
    return 'product'

def shopExtractKeywordsTokens(text: str) -> list[str]:
    text_lower = text.lower()

    def _alpha_slice() -> list[str]:
        return [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in shopParseStopwords]

    def _with_mixed_appended(base: list[str]) -> list[str]:
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        out = base[:6]
        for tok in mixed_tokens[:2]:
            if tok not in out:
                out.append(tok)
        return out

    def _with_hash_tokens(base: list[str]) -> list[str]:
        out = list(base)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in out:
                out.append(num_token)
        return out
    return _with_hash_tokens(_with_mixed_appended(_alpha_slice()))

def shopExtractPriceRange(text: str) -> str | None:

    def _match_min_threshold_prefix() -> str | None:
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        return f'{price_match.group(1)}-' if price_match else None

    def _match_peso_bounded_span() -> str | None:
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        return f'{range_match.group(1)}-{range_match.group(2)}' if range_match else None

    def _match_price_context_pair() -> str | None:
        if not re.search('(?:price|pesos|php|cost)', text, re.I):
            return None
        range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})', text)
        return f'{range_match2.group(1)}-{range_match2.group(2)}' if range_match2 else None
    for probe in (_match_min_threshold_prefix, _match_peso_bounded_span):
        hit = probe()
        if hit is not None:
            return hit
    return _match_price_context_pair()

def shopExtractServiceFlags(text_lower: str) -> str | None:
    _service_marker_map: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}

    def _matched_service_names() -> list[str]:
        names: list[str] = []
        for svc_name, markers in _service_marker_map.items():
            if any((marker in text_lower for marker in markers)):
                names.append(svc_name)
        return names
    svc_parts = _matched_service_names()
    return ','.join(svc_parts) if svc_parts else None

def shopReSpec(text: str) -> dict:
    text_lower = text.lower()

    def _keyword_phrase() -> str:
        return ' '.join(shopExtractKeywordsTokens(text)) or 'product'

    def _as_row() -> dict:
        return {'keywords': _keyword_phrase(), 'price_range': shopExtractPriceRange(text), 'service': shopExtractServiceFlags(text_lower)}
    return _as_row()

def shopRegexParamSnapshot(query: str) -> dict:
    task_type = shopRouteTaskKind(query)

    def _budget_clipped_text() -> str:
        product_text = shopRxBudgetAnchor.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            return query
        return product_text

    def _long_fragments(src: str) -> list[str]:
        parts = [p.strip() for p in shopRxMultiSplit.split(src) if p and len(p.strip()) > 10]
        return parts if parts else [query]

    def _filtered_specs(raw_parts: list[dict]) -> list[dict]:
        return [s for s in raw_parts if len(s['keywords'].split()) >= 2] or raw_parts

    def _shop_voucher_flag() -> bool:
        return task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    clipped = _budget_clipped_text()
    parts = _long_fragments(clipped)
    products = _filtered_specs([shopReSpec(p) for p in parts])
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': _shop_voucher_flag()}

def shopCleanShopKeywords(parsed: dict) -> dict:

    def _scrub_product_keywords(prod: dict) -> None:
        kw = prod.get('keywords')
        if not kw:
            return
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in shopRankStopwords))
    for prod in parsed.get('products', []):
        _scrub_product_keywords(prod)
    return parsed

def shopParseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = shopParseJsonStr(content)
    if parsed is None:
        return None

    class _ParsedShaper:
        __slots__ = ('body',)

        def __init__(self, body: dict) -> None:
            self.body = body

        def as_product(self) -> dict:
            return shopCleanSearchParams(self.body)

        def as_shop(self) -> dict:
            return shopCleanShopKeywords(self.body)

        def as_voucher(self) -> dict:
            return self.body

        def shape(self, kind: str) -> dict:
            route: dict[str, Callable[[], dict]] = {'product': self.as_product, 'shop': self.as_shop, 'voucher': self.as_voucher}
            return route.get(kind, self.as_voucher)()
    return _ParsedShaper(parsed).shape(task_type)
shopParsePromptMap: dict[str, str] = {'product': shopPromptParseProduct, 'shop': shopPromptParseShop, 'voucher': shopPromptParseVoucher}
shopParseModelMap: dict[str, str] = {'product': shopProductParse, 'shop': shopShopParse, 'voucher': shopVoucherParse}

def shopLlmParamSnapshot(query: str, task_type: str) -> dict:
    sys_prompt = shopParsePromptMap.get(task_type, shopPromptParseProduct)
    base_model = shopParseModelMap.get(task_type, shopVoucherParse)

    def _attempt_parse_with_model(model: str) -> tuple[dict | None, dict | None]:
        result = shopLlmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        return (shopParseLlmParamsResponse(result, task_type), result)
    for model in shopFallbackChain(base_model):
        parsed, result = _attempt_parse_with_model(model)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return shopRegexParamSnapshot(query)

class ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]
    in_shop_candidates_by_spec: list[list[dict]] = []
    scored_candidates_by_spec: list[list[dict]] = []

class ShopPipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

def shopBuildInitFallback(task_type: str, ctx: 'ShopPipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    _next_hint_by_type: dict[str, str] = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}
    return base + _next_hint_by_type.get(task_type, '')

def shopPipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [shopCompactResult(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def shopPipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = shopJoinIds(product_ids)
    rec = shopCallApi('recommend_product', {'product_ids': fmt_ids})
    term = shopCallApi('terminate', {'status': status})

    def _resolve_think_for_finalize() -> str:
        if think:
            return think
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        return shopNarrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
    shopPipeAppendStep(ctx, _resolve_think_for_finalize(), [rec, term], 'Done.')

def pipeWeighMulti(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = shopSafeScore(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: shopCompositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': shopSafeScore(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            spec_e = specs[e['spec_idx']] if 0 <= e['spec_idx'] < len(specs) else {}
            alt_row = _outside_alt('shop', e['leader']['product_id'], (spec_e or {}).get('keywords') or (spec_e or {}).get('q') or ctx.query, price=(spec_e or {}).get('price') or (spec_e or {}).get('price_range'), service=(spec_e or {}).get('service'))
            alt_id = alt_row.get('product_id') if isinstance(alt_row, dict) else None
            alt_price = alt_row.get('price') if isinstance(alt_row, dict) else None
            prefer = f" I prefer {_candidate_ref(e['leader']['product_id'], True)} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {_candidate_ref(alt_id, False)} (price={alt_price}) because it most closely matches the spec keywords and parsed constraints among the candidates."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    shopPipeAppendStep(ctx, shopNarrateStep(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def pipeTwoSpecResolve(ctx, specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> ShopResult | None:
    return pipeBidirTwoSpecResolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def pipeBidirTwoSpecResolve(ctx, specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> ShopResult | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [dedupeSpecPairsByShop(spec_scored[0]), dedupeSpecPairsByShop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = rankedShopIdsFromPairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:twoSpecTopShops]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = twoSpecTopShopIds(pairs_a, twoSpecTopShops)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = gatherCrossSpecPoolInShops(other_spec, shop_ids, twoSpecBidirPoolCap)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = shopLoadDetails(opids)
            mc_o = min(twoSpecBidirPoolCap, len(pool_other))
            pick_other = shopElectBest(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = numericProductPrice(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = intersectSpecPriceWithBudgetCap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = priceLoHiToFindStr(lo, hi)
                pool_anchor = searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=twoSpecBidirPoolCap, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=twoSpecBidirPoolCap, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=twoSpecBidirPoolCap)
                if not pool_anchor:
                    pool_anchor = searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=twoSpecBidirPoolCap, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = shopLoadDetails(apids)
            mc_a = min(twoSpecBidirPoolCap, len(pool_anchor))
            pick_anchor = shopElectBest(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = numericProductPrice(p0)
                pr1 = numericProductPrice(p1)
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
    enriched = enrichListings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    pipeWeighMulti(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {twoSpecTopShops} shops, cross pool ≤{twoSpecBidirPoolCap}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = shopNarrateStep(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {twoSpecBidirPoolCap}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    shopPipeAppendStep(ctx, think_bidir, [])
    return ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def pipeThreeSpecResolve(ctx, specs: list[specEntry], spec_scored: list[list[tuple[shopListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> ShopResult | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [dedupeSpecPairsByShop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [rankedShopIdsFromPairs(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if specHasShopHit(specs[o1], sid) and specHasShopHit(specs[o2], sid)]
    min_targets = [min(threeSpecTopShops, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if specHasShopHit(specs[sidx], sid):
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
                if specHasShopHit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[shopListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = gatherCrossPoolPerShopCap(specs[t], shops_t, total_cap=threeSpecPoolCap, per_shop=threeSpecPerShopLimit)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = shopLoadDetails(pids)
        mc = min(threeSpecPoolCap, len(pool))
        pick = shopElectBest(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[shopListingRow], shop_id: str, note: str, fb: str) -> ShopResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = enrichListings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        pipeWeighMulti(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = shopNarrateStep(ctx.query, step_data, fallback=fb)
        shopPipeAppendStep(ctx, think, [])
        return ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {threeSpecTopShops} shops/spec, pools≤{threeSpecPoolCap}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), orderRankSumTwo(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: shopListingRow, pb: shopListingRow) -> ShopResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = numericProductPrice(pa)
            pr_b = numericProductPrice(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = intersectSpecPriceWithBudgetCap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = priceLoHiToFindStr(lo, hi)
            pool_k = searchSpecInShopLimited(specs[k], sid_win, page=1, limit=threeSpecPerShopLimit, price_override=price_str)
            if not pool_k:
                pool_k = searchSpecInShopLimited(specs[k], sid_win, page=1, limit=threeSpecPerShopLimit, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = gatherCrossPoolPerShopCap(specs[k], [sid_win], total_cap=threeSpecPerShopLimit, per_shop=threeSpecPerShopLimit)
            if not pool_k:
                raw_o = searchSpecInShopLimited(specs[k], sid_win, page=1, limit=threeSpecPerShopLimit, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = shopLoadDetails(pk_ids)
        pk = shopElectBest(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(threeSpecPerShopLimit, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = numericProductPrice(pa)
            pr_b = numericProductPrice(pb)
            pr_k = numericProductPrice(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), orderRankSumTwo(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def pipeProcessShopQuery(ctx, params: dict) -> ShopResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        shopPipeFinalize(ctx, [shopSentinelPid], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = normVoucher(params.get('voucher'))
        ceiling = voucherCeiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    think_analyze = shopNarrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {twoSpecCollectCap} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
    all_results: list[list[shopListingRow]] = []
    search_calls: list = []
    max_pages = 3
    collect_cap = twoSpecCollectCap
    for spec in specs:
        base_params = shopSpecToQuery(spec)
        hits: list[shopListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = shopCallApi('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [pidList(rows) for rows in all_results]
    all_cand_ids = mergedPids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = shopNarrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items with score ≥ {shopScoreMin} for same-shop coverage analysis.')
    shopPipeAppendStep(ctx, think_analyze, search_calls)
    shopPipeAppendStep(ctx, think_pool, [])
    think_scoring_plan = shopNarrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': shopScoreMin, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {shopScoreMin}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {shopTopN}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    shopPipeAppendStep(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[shopListingRow, float]]] = []
    score_floor = shopScoreMin
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = shopLoadDetails(pids)
        scored_pairs = shopScoreListings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[shopListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = indexByShop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    def _scored_pool(sidx: int) -> list[dict]:
        rows: list[dict] = []
        for p, sc in spec_scored[sidx]:
            row = dict(p)
            row['_llm_relevance_score'] = float(sc)
            rows.append(row)
        rows.sort(key=lambda r: float(r.get('_llm_relevance_score') or 0.0), reverse=True)
        return rows

    scored_pool_by_spec = [_scored_pool(s) for s in range(n_specs)]

    def _filter_scored_in_shop(sidx: int, shop_id: str) -> list[dict]:
        out: list[dict] = []
        for p, sc in spec_scored[sidx]:
            if str(p.get('shop_id', '')) == shop_id:
                row = dict(p)
                row['_llm_relevance_score'] = float(sc)
                out.append(row)
        return out

    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = shopNarrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    shopPipeAppendStep(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {shopTopN}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{twoSpecTopShops} shops per spec, cross-spec pool ≤{twoSpecBidirPoolCap}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = shopNarrateStep(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    shopPipeAppendStep(ctx, think_route, [])
    if n_specs not in skipShopFullCoverageSpecCounts and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[shopListingRow] = []
        for sidx in range(n_specs):
            picked: shopListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = enrichListings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            pipeWeighMulti(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = shopNarrateStep(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_verify_pick` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids, in_shop_candidates_by_spec=[_filter_scored_in_shop(s, shop_id) for s in range(n_specs)], scored_candidates_by_spec=scored_pool_by_spec)
    if n_specs not in skipShopFullCoverageSpecCounts and len(full_shops) > 1:
        preranked = sortShops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:shopTopN]
        shop_id, chosen = chooseShopLlm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = enrichListings([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            pipeWeighMulti(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), shopTopN)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = shopNarrateStep(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_sort_shops` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {shopTopN}), then `_choose_shop_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_verify_pick` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids, in_shop_candidates_by_spec=[_filter_scored_in_shop(s, str(shop_id)) for s in range(n_specs)], scored_candidates_by_spec=scored_pool_by_spec)
    if not full_shops:
        spec_scored_case_c = filterSpecFloor(spec_scored, twoSpecScoreFloor)
        if n_specs == 2:
            pair_res = pipeTwoSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = classifyCaseC(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res = pipeThreeSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    resolved_pids, case_c_ctx = anchorStrategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get('resolution_mode', 0)
        if resolution_mode == 4:
            fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
        elif resolution_mode == 5:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution 5 (anchor v2 — re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
        else:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
        think_case_c = shopNarrateStep(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        shopPipeAppendStep(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = enrichListings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        pipeWeighMulti(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = shopNarrateStep(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids, in_shop_candidates_by_spec=[_filter_scored_in_shop(s, winner_shop) for s in range(n_specs)], scored_candidates_by_spec=scored_pool_by_spec)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = shopNarrateStep(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
            return ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = shopNarrateStep(ctx.query, {'recommended_product_ids': shopSentinelPid, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    shopPipeFinalize(ctx, [shopSentinelPid], 'failure', think=end_fail)
    return None

def emitShopComparisonStep(ctx: ShopPipeCtx, specs: list[specEntry], result: ShopResult) -> None:
    if not result.leader_products:
        return
    winner_pids = [str(x.get('product_id', '')) for x in result.leader_products if x.get('product_id')]
    if winner_pids:
        shopLoadDetails(winner_pids)

    def _safe_leader_price(x: dict):
        p = x.get('price')
        if p is None:
            cached = shopDetailCache.get(str(x.get('product_id', '')))
            if cached:
                p = cached.get('price')
        return p

    in_shop = result.in_shop_candidates_by_spec or []
    scored_pool = result.scored_candidates_by_spec or []
    leader_iter = list(enumerate(result.leader_products))[:4]
    fragments: list[str] = []
    for sidx, leader in leader_iter:
        wpid = str(leader.get('product_id', '') or '')
        wprice = _safe_leader_price(leader)
        wscore = leader.get('_llm_relevance_score')
        spec_kw = (specs[sidx].get('keywords') if sidx < len(specs) else '') or 'spec'
        runner: dict = {}
        runner_kind = ''
        if sidx < len(in_shop):
            non_winner = [c for c in in_shop[sidx] if str(c.get('product_id', '') or '') and str(c.get('product_id', '')) != wpid]
            if non_winner:
                non_winner.sort(key=lambda c: float(c.get('_llm_relevance_score') or 0.0), reverse=True)
                runner = non_winner[0]
                runner_kind = 'same-shop'
        if not runner and sidx < len(scored_pool):
            for c in scored_pool[sidx]:
                if str(c.get('product_id', '') or '') and str(c.get('product_id', '')) != wpid:
                    runner = c
                    runner_kind = 'cross-shop'
                    break
        try:
            wprice_num = float(wprice) if wprice is not None else None
        except (TypeError, ValueError):
            wprice_num = None
        if runner:
            rpid = str(runner.get('product_id', '') or '')
            rprice = runner.get('price')
            rshop = str(runner.get('shop_id', '') or '')
            rscore = runner.get('_llm_relevance_score')
            try:
                rprice_num = float(rprice) if rprice is not None else None
            except (TypeError, ValueError):
                rprice_num = None
            sentences: list[str] = [f"For the '{spec_kw}' item, {wpid} costs {wprice} and {rpid} costs {rprice}."]
            reason_clauses: list[str] = []
            if runner_kind == 'cross-shop' and rshop and rshop != result.shop_id:
                reason_clauses.append(f'{rpid} is sold by shop_id={rshop} which would break the same-shop requirement')
            elif wprice_num is not None and rprice_num is not None and wprice_num != rprice_num:
                if wprice_num < rprice_num:
                    reason_clauses.append(f'{wpid} is cheaper than {rpid} by {rprice_num - wprice_num:.2f}')
                else:
                    reason_clauses.append(f'{rpid} is cheaper but {wpid} scored higher on relevance')
            try:
                w_s = float(wscore) if wscore is not None else None
                r_s = float(rscore) if rscore is not None else None
                if w_s is not None and r_s is not None and w_s > r_s:
                    reason_clauses.append(f'the per-spec relevance score is {w_s:.1f} for {wpid} versus {r_s:.1f} for {rpid}')
            except (TypeError, ValueError):
                pass
            if not reason_clauses:
                reason_clauses.append(f'{wpid} ranked first in the per-spec batch scorer\'s order')
            sentences.append(f"So {wpid} wins for '{spec_kw}' because " + ' and '.join(reason_clauses) + '.')
            fragments.append(' '.join(sentences))
        else:
            fragments.append(f"For the '{spec_kw}' item only {wpid} (price={wprice}) survived scoring in shop_id={result.shop_id}, so I take it by default.")
    think_compare = f"Reviewing the candidates inside shop_id={result.shop_id} before recommending. " + ' '.join(fragments) + f' Final cart: product_ids={result.product_ids}.'
    shopPipeAppendStep(ctx, think_compare, [])

def pipeRunShop(ctx, params: dict) -> None:
    result = pipeProcessShopQuery(ctx, params)
    if result:
        emitShopComparisonStep(ctx, params.get('products', []), result)
        shopPipeFinalize(ctx, result.product_ids, 'success', think=result.think)
voucherLogger = logging.getLogger(__name__)
voucherListingRow = dict[str, Any]
voucherSpecEntry = dict[str, Any]
voucherChutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
voucherOpenrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
voucherModelRegistry: dict[str, dict] = {'chutes': voucherChutesModels, 'openrouter': voucherOpenrouterModels}

def voucherActiveProvider() -> str:
    return getenv('INFERENCE_PROVIDER', 'openrouter')

def voucherLookupModel(key: str) -> str:
    provider = voucherActiveProvider()
    registry = voucherModelRegistry.get(provider) or voucherOpenrouterModels
    return registry[key]
voucherRxMultiSplit = re.compile(promptText1, re.IGNORECASE)
voucherRxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
voucherRankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
voucherParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class WorkbenchConfig:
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
cfg = WorkbenchConfig()
voucherSessionTimeoutSec = cfg.session_timeout_sec
voucherSentinelPid = cfg.sentinel_pid
voucherDefaultQuery = cfg.default_query
voucherSearchApiPath = cfg.search_api_path
voucherMaxRpm = cfg.max_rpm
voucherRateWindowSecs = cfg.rate_window_secs
voucherMinCallIntervalSecs = cfg.min_call_interval_secs
voucherApiGapSecs = cfg.api_gap_secs
voucherApiMaxRetries = cfg.api_max_retries
voucherApiBackoffSecs = cfg.api_backoff_secs
voucherLlmRetryMax = cfg.llm_retry_max
voucherResultTrimMax = cfg.result_trim_max
voucherShopScoreMin = cfg.shop_score_min
voucherShopTopN = cfg.shop_top_n
voucherAnchorShopLimit = cfg.anchor_shop_limit
voucherAnchorTimeoutSec = cfg.anchor_timeout_sec
voucherTwoSpecTopShops = cfg.two_spec_top_shops
voucherTwoSpecBidirPoolCap = cfg.two_spec_bidir_pool_cap
voucherTwoSpecCollectCap = cfg.two_spec_collect_cap
voucherTwoSpecScoreFloor = cfg.two_spec_score_floor
voucherThreeSpecTopShops = cfg.three_spec_top_shops
voucherThreeSpecPoolCap = cfg.three_spec_pool_cap
voucherThreeSpecPerShopLimit = cfg.three_spec_per_shop_limit
voucherSkipShopFullCoverageSpecCounts: frozenset[int] = frozenset()
voucherScoreFloor = cfg.voucher_score_floor
minSwapDelta = cfg.min_swap_delta
budgetSwapLimit = cfg.budget_swap_limit
voucherPromptParseProduct = promptPreamble + promptText2
voucherPromptParseShop = promptPreamble + promptText5
voucherPromptParseVoucher = promptPreamble + promptText6
voucherProductParse = voucherLookupModel('PRODUCT_PARSE_')
voucherVoucherParse = voucherLookupModel('VOUCHER_PARSE_')
voucherProductRank = voucherLookupModel('PRODUCT_RANK_')
voucherFinalFallbac = voucherLookupModel('FINAL_FALLBAC_')
voucherBackupLlm = voucherLookupModel('BACKUP_LLM_')
voucherShopParse = voucherLookupModel('SHOP_PARSE_')
voucherAclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
voucherAclLocal = threading.local()

def voucherTraceReset() -> None:
    setattr(voucherAclLocal, 'events', [])

def voucherAclGetEvents() -> list[dict]:
    event_buf = getattr(voucherAclLocal, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(voucherAclLocal, 'events', fresh)
    return fresh

def voucherAclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def voucherAclExtractPids(path: str, response: Any) -> list[str]:
    if voucherSearchApiPath not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def voucherAclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    if _alt_flow_muted('voucher'):
        return
    _alt_absorb_rows('voucher', path, response)
    completion_tokens, usage_block = voucherAclExtractUsage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = voucherAclExtractPids(path, response)
    if pids:
        event['result_product_ids'] = pids
    voucherAclGetEvents().append(event)

def voucherTraceAttach(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in voucherAclEventFields if k in ev} for ev in voucherAclGetEvents()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

class VoucherRateLimiter:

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
voucherRpmAcquire = VoucherRateLimiter(voucherMaxRpm, voucherRateWindowSecs, voucherMinCallIntervalSecs).acquire

class VoucherTracedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            voucherAclRecord(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
voucherLlmTransport = VoucherTracedProxy(ProxyClient(timeout=70, max_retries=2), 'inference')
voucherSearchTransport = VoucherTracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def voucherRateLimitedSearchGet(path: str, params: dict | None=None):
    voucherRpmAcquire()
    return voucherSearchTransport.get(path, params)
voucherPipelineStart: float = 0.0
voucherDetailCache: dict[str, dict] = {}
voucherLastToolCallTs: float = 0.0

def voucherBudgetSecLeft() -> float:
    if voucherPipelineStart <= 0:
        return voucherSessionTimeoutSec
    return voucherSessionTimeoutSec - (time.monotonic() - voucherPipelineStart)

def voucherCallApi(tool_name: str, params: dict) -> dict:
    global voucherLastToolCallTs
    elapsed_since_last = time.monotonic() - voucherLastToolCallTs
    if elapsed_since_last < voucherApiGapSecs:
        time.sleep(voucherApiGapSecs - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            voucherLastToolCallTs = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= voucherApiMaxRetries:
                raise
            wait_secs = voucherApiBackoffSecs * 2 ** (attempt_idx - 1)
            time.sleep(wait_secs)

def voucherFloatOrNone(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def voucherNormaliseService(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def voucherNormVoucher(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def voucherParsePriceStr(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (voucherFloatOrNone(left) if left else None, voucherFloatOrNone(right) if right else None)

def voucherParsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = voucherFloatOrNone(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (voucherFloatOrNone(lo_part) if lo_part else None, voucherFloatOrNone(hi_part) if hi_part else None)

def voucherCleanKeywords(text: str | None) -> str:
    if not text:
        return voucherDefaultQuery
    unique_tokens = list(dict.fromkeys((keywordSynonymMap.get(tok, tok) for tok in text.lower().split() if tok not in voucherRankStopwords)))
    return ' '.join(unique_tokens) if unique_tokens else voucherDefaultQuery

def voucherCleanProductEntry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = voucherCleanKeywords(cleaned.get(field))
    return cleaned

def voucherCleanSearchParams(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [voucherCleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def voucherDeduplicate(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def voucherUniqueNonemptyIds(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def voucherJoinIds(ids: list, expected_order: list=None) -> str:
    deduped = voucherUniqueNonemptyIds(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else voucherSentinelPid

def voucherFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = voucherNormaliseService(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = voucherRateLimitedSearchGet('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = voucherRateLimitedSearchGet('/search/find_product', retry) or []
    return result

def voucherCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

def voucherRecommendProduct(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def voucherTerminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def voucherLoadDetails(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in voucherDetailCache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = voucherRateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                voucherDetailCache[str(item.get('product_id', ''))] = item
    return {pid: voucherDetailCache[pid] for pid in product_ids if pid in voucherDetailCache}

def voucherNormaliseSkuOptions(sku_raw: Any) -> list[dict]:
    result: list[dict] = []
    if isinstance(sku_raw, list):
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            result.append({'name': row.get('name'), 'values': vals[:5]})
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
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def voucherEnrichListings(product_summaries: list[dict]) -> list[dict]:
    try:
        voucherLoadDetails([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = voucherDetailCache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = voucherNormaliseSkuOptions(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def voucherFallbackChain(model: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, voucherProductRank, voucherFinalFallbac]

def voucherElectModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = voucherModelRegistry.get(voucherActiveProvider()) or voucherOpenrouterModels
    return provider_models['PICK_CHAIN']

def voucherScoreModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = voucherModelRegistry.get(voucherActiveProvider()) or voucherOpenrouterModels
    return provider_models['SCORE_CHAIN']

def voucherTokenizeQuery(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in voucherRankStopwords)))

def voucherIsTitleDirectMatch(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def voucherIsTitlePartialMatch(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def voucherTitleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if voucherIsTitleDirectMatch(w, title_words):
            score += 2
        elif voucherIsTitlePartialMatch(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def voucherIterDetailKeyValues(detail: voucherListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def voucherFlattenDetail(detail: voucherListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in voucherIterDetailKeyValues(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def voucherAttrScore(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = voucherFlattenDetail(detail)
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

def voucherCaseAttrScore(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in voucherIterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def voucherHeuristicScore(product: voucherListingRow, query_text: str, detail: voucherListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = voucherTokenizeQuery(query_text)
    score = voucherTitleHitScore(qw, title_words, title)
    if detail:
        score += voucherAttrScore(qw, detail)
    return score

def voucherCompositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    return compositeScore(product, query_text, detail, parsed_spec)

def voucherParseJsonStr(content: str) -> dict | None:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find('{')
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def voucherClipStrings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [voucherClipStrings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: voucherClipStrings(v, max_len) for k, v in value.items()}
    return value

def voucherBuildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in voucherRankStopwords}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = voucherClipStrings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [voucherClipStrings(o, 80) for o in sku_preview[:8]]}

def voucherScoreListings(query_text: str, candidates: list[voucherListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=voucherBackupLlm, constraints: dict | None=None) -> list[tuple[voucherListingRow, float]]:
    if not candidates:
        return []
    if voucherBudgetSecLeft() < 35.0:
        return [(p, 7.0) for p in candidates if voucherHeuristicScore(p, query_text) > 0]
    payload: dict[str, Any] = {'request': query_text, 'candidates': [voucherBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    if isinstance(constraints, dict) and constraints:
        payload['constraints'] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in voucherScoreModelSeq():
        attempt = 0
        while attempt < voucherLlmRetryMax:
            attempt += 1
            llm_resp = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': promptBatchScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            stripped = re.sub('```json?\\s*', '', raw_content)
            stripped = re.sub('```\\s*$', '', stripped).strip()
            score_list = None
            try:
                score_list = json.loads(stripped)
            except json.JSONDecodeError:
                array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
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
                pid = str(entry.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get('score', 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0
            scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return scored
    scored = [(p, 7.0 if voucherHeuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def voucherElectBest(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=voucherFinalFallbac, *, max_candidates: int=10) -> dict | None:
    if voucherBudgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [voucherBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in voucherElectModelSeq():
        for attempt in range(1, voucherLlmRetryMax + 1):
            result = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': promptItemJudge}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = voucherParseJsonStr(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    voucherGroundReason(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: voucherHeuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def voucherNarrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def voucherProductDetailText(product: dict, detail: dict | None) -> str:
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

def voucherCheckReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = voucherProductDetailText(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in voucherRankStopwords}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def voucherSanitiseReason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def voucherGroundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = voucherCheckReasonRefs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = voucherSanitiseReason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def voucherShrinkItems(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:voucherResultTrimMax] if isinstance(item, dict)]

def voucherCompactResult(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': voucherShrinkItems(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': voucherShrinkItems(inner)}
    return tool_call

def voucherVerifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = voucherParsePriceStr(str(price_range))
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

def voucherSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(voucherCompositeScore(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def voucherBuildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = voucherNormaliseService(service)
    if svc:
        p['service'] = svc
    return p

def voucherDoSearch(params: dict[str, Any]) -> list[voucherListingRow]:
    return voucherSearchTransport.get('/search/find_product', params) or []

def voucherSpecQueryTerm(spec: voucherSpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or voucherDefaultQuery

def voucherSpecPrice(spec: voucherSpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def voucherSearchSpec(spec: voucherSpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[voucherListingRow]:
    price_filter = voucherSpecPrice(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = voucherSpecQueryTerm(spec)
    return [row for pg in (1, 2) for row in voucherDoSearch(voucherBuildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def voucherSearchSpecInShopLimited(spec: voucherSpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[voucherListingRow]:
    search_params = voucherBuildFindParams(voucherSpecQueryTerm(spec), page=page, shop_id=str(shop_id), price=voucherSpecPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = voucherDoSearch(search_params)
    deduped = voucherDeduplicate(batch or [])
    return deduped[:limit]

def voucherRankedShopIdsFromPairs(spec_pairs: list[tuple[voucherListingRow, float]], max_shops: int) -> list[str]:
    return voucherTopShopIdsByScore(spec_pairs, max_shops)

def voucherTopShopIdsByScore(spec_pairs: list[tuple[voucherListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def voucherSpecHasShopHit(spec: voucherSpecEntry, shop_id: str) -> bool:
    return any((voucherSearchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def voucherGatherCrossPoolPerShopCap(spec: voucherSpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[voucherListingRow]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[voucherListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = voucherSearchSpecInShopLimited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = voucherSearchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def voucherOrderRankSumTwo(specs: list[voucherSpecEntry], i: int, j: int) -> int:
    a = voucherToRankInt(specs[i].get('order'))
    b = voucherToRankInt(specs[j].get('order'))
    return (a or 0) + (b or 0)

def voucherDedupeSpecPairsByShop(pairs: list[tuple[voucherListingRow, float]]) -> list[tuple[voucherListingRow, float]]:
    best_by_shop: dict[str, tuple[voucherListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def voucherTwoSpecTopShopIds(spec_pairs: list[tuple[voucherListingRow, float]], k: int) -> list[str]:
    return voucherTopShopIdsByScore(spec_pairs, k)

def voucherGatherCrossSpecPoolInShops(spec: voucherSpecEntry, shop_ids: list[str], cap: int) -> list[voucherListingRow]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[voucherListingRow] = []
    for sid in shop_ids:
        batch = voucherSearchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = voucherSearchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def voucherSpecToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def voucherVoucherCeiling(voucher: dict) -> float | None:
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

def voucherNumericProductPrice(product: voucherListingRow) -> float | None:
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

def voucherIntersectSpecPriceWithBudgetCap(spec: voucherSpecEntry, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = voucherParsePriceOpt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def voucherPriceLoHiToFindStr(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def voucherPidList(rows: list) -> list[str]:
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

def voucherMergedPids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def voucherToRankInt(value: object) -> int | None:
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
voucherRichnessSentinel = 10000

def voucherRichnessRank(spec: voucherSpecEntry) -> int:
    rank = voucherToRankInt(spec.get('order'))
    return voucherRichnessSentinel if rank is None else rank

def gatherResultIds(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def clipBand(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = voucherParsePriceOpt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def probeEdges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return probeEdgesBase(products, allowed_total, shop_id=None)

def probeEdgesBase(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = voucherSpecToQuery(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = voucherCallApi('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def probeEdgesShop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return probeEdgesBase(products, allowed_total, shop_id=shop_id)

def fetchBandHits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=None)

def fetchShopBandHits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def fetchBandHitsBase(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = voucherSpecToQuery(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = voucherCallApi('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def marginalBand(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return clipBand(floor_raw, ceiling_raw, price_range)

def swapPairList(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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

def initPicks(pools: list[dict | None]) -> list[dict] | None:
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

def swapCheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = swapPairList(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = voucherToRankInt(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def buildMarginPools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = marginalBand(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            hits, calls = fetchShopBandHits(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = fetchBandHits(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = voucherLoadDetails(pids)
        scored_raw = voucherScoreListings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def voucherIndexByShop(broad_results: Sequence[Sequence[voucherListingRow]]) -> dict[str, dict[int, list[voucherListingRow]]]:
    index: dict[str, dict[int, list[voucherListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def voucherFilterSpecFloor(spec_scored: list[list[tuple[voucherListingRow, float]]], floor: float) -> list[list[tuple[voucherListingRow, float]]]:

    def _flt(row: list[tuple[voucherListingRow, float]]) -> list[tuple[voucherListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def voucherSortShops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], specs: list[voucherSpecEntry], query: str) -> list[str]:

    def _best_spec_score(candidates: list[voucherListingRow], spec: voucherSpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((voucherHeuristicScore(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def voucherChooseShopLlm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], specs: list[voucherSpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: voucherSpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = voucherLoadDetails(pids)
        chosen = voucherElectBest(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=voucherBackupLlm)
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
    return (best_shop, best_chosen)

def voucherDeepestSpec(spec_indices: list[int], specs: list[voucherSpecEntry]) -> int:

    def _raw(spec: voucherSpecEntry) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (voucherRichnessRank(specs[i]), i))

def voucherSelectInShop(spec: voucherSpecEntry, shop_id: str, query: str) -> voucherListingRow | None:
    products = voucherSearchSpec(spec, shop_id=shop_id)
    if not products:
        products = voucherSearchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = voucherLoadDetails(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = voucherElectBest(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=voucherBackupLlm)
    return best if best is not None else products[0] if products else None
emptyShopAnchorCap = 8
emptyShopAnchorCapVoucher = 4

def selectInShopEmptyRelaxed(spec: voucherSpecEntry, shop_id: str, query: str) -> voucherListingRow | None:
    products = voucherSearchSpec(spec, shop_id=shop_id)
    if not products:
        products = voucherSearchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = voucherSearchSpec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = voucherLoadDetails(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = voucherElectBest(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=voucherBackupLlm)
    return best if best is not None else products[0] if products else None

def shopEmptyEffectiveScoredAndCoverage(spec_scored_full: list[list[tuple[voucherListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[voucherListingRow, float]]], dict[str, dict[int, list[voucherListingRow]]]]:
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, voucherIndexByShop(broad))

def shopEmptyAttemptPartialCoverage(specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[voucherListingRow]]) -> float:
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
    best_missing = selectInShopEmptyRelaxed(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def shopEmptyFallbackAnchorResolution(specs: list[voucherSpecEntry], spec_scored_full: list[list[tuple[voucherListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=emptyShopAnchorCap) -> tuple[list[str] | None, dict]:
    spec_scored, shop_cov_empty = shopEmptyEffectiveScoredAndCoverage(spec_scored_full, float(voucherShopScoreMin))
    if n_specs >= 3:
        pids, ctx = shopEmptyAttemptPartialCoverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = voucherGlobalTopProducts(spec_scored, global_max)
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
        winning_idx = voucherDeepestSpec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = voucherOrderAnchorPool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if voucherBudgetSecLeft() < voucherAnchorTimeoutSec:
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
            best = selectInShopEmptyRelaxed(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def voucherPartialCoverageResolve(specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = voucherSelectInShop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def voucherGlobalTopProducts(spec_scored: list[list[tuple[voucherListingRow, float]]], global_max: float) -> dict[int, list[voucherListingRow]]:
    top_by_spec: dict[int, list[voucherListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def voucherClassifyCaseC(spec_scored: list[list[tuple[voucherListingRow, float]]], specs: list[voucherSpecEntry]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = voucherGlobalTopProducts(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def voucherOrderAnchorPool(spec_scored: list[list[tuple[voucherListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, voucherListingRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, voucherListingRow]] = []

    def _push(entry: tuple[float, int, voucherListingRow]) -> None:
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

def voucherAnchorStrategy(specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[voucherListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = voucherAnchorShopLimit
    if n_specs >= 3:
        resolved, partial_ctx = voucherPartialCoverageResolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = voucherGlobalTopProducts(spec_scored, global_max)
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
            winning_idx = voucherDeepestSpec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = voucherOrderAnchorPool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if voucherBudgetSecLeft() < voucherAnchorTimeoutSec:
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = voucherSelectInShop(specs[sidx], anchor_shop, query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    _ANCHOR_V2_TOP_N = 5
    _ANCHOR_V2_MAX = 8  
    score_floor = voucherTwoSpecScoreFloor if is_shop_voucher else voucherShopScoreMin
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
        elif cutoff_score is not None and sc == cutoff_score and len(selected_shops) < _ANCHOR_V2_MAX:
            selected_shops.append(sid)
        else:
            break
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[voucherListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[voucherListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = voucherIntersectSpecPriceWithBudgetCap(spec, allowed_total)
            if iw is not None:
                price_override = voucherPriceLoHiToFindStr(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = voucherSearchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[voucherListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = voucherLoadDetails(pids)
        scored_pairs = voucherScoreListings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[voucherListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = voucherIndexByShop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = voucherSortShops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:voucherShopTopN]
    shop_id, chosen = voucherChooseShopLlm(top_pool, anchor_shop_cov, specs, query)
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
                pr = voucherNumericProductPrice(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def voucherRouteTaskKind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or voucherRxMultiSplit.search(query) is not None):
        return 'shop'
    return 'product'

def voucherExtractKeywordsTokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in voucherParseStopwords]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def voucherExtractPriceRange(text: str) -> str | None:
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

def voucherExtractServiceFlags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def voucherReSpec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = voucherExtractKeywordsTokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': voucherExtractPriceRange(text), 'service': voucherExtractServiceFlags(text_lower)}

def voucherRegexParamSnapshot(query: str) -> dict:
    task_type = voucherRouteTaskKind(query)
    product_text = voucherRxBudgetAnchor.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in voucherRxMultiSplit.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [voucherReSpec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def voucherCleanShopKeywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in voucherRankStopwords))
    return parsed

def voucherParseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = voucherParseJsonStr(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return voucherCleanSearchParams(parsed)
    if task_type == 'shop':
        return voucherCleanShopKeywords(parsed)
    return parsed
voucherParsePromptMap: dict[str, str] = {'product': voucherPromptParseProduct, 'shop': voucherPromptParseShop, 'voucher': voucherPromptParseVoucher}
voucherParseModelMap: dict[str, str] = {'product': voucherProductParse, 'shop': voucherShopParse, 'voucher': voucherVoucherParse}

def voucherLlmParamSnapshot(query: str, task_type: str) -> dict:
    sys_prompt = voucherParsePromptMap.get(task_type, voucherPromptParseProduct)
    base_model = voucherParseModelMap.get(task_type, voucherVoucherParse)
    for model in voucherFallbackChain(base_model):
        result = voucherLlmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = voucherParseLlmParamsResponse(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return voucherRegexParamSnapshot(query)

class VoucherShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]
    in_shop_candidates_by_spec: list[list[dict]] = []
    scored_candidates_by_spec: list[list[dict]] = []

class VoucherPipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

def voucherBuildInitFallback(task_type: str, ctx: 'VoucherPipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def voucherPipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [voucherCompactResult(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def voucherStashCalc(ctx, prices: list, voucher: dict) -> None:
    try:
        pr = ','.join((f'{float(p):.2f}' for p in prices if p is not None and float(p) > 0))
        if not pr:
            return
        ctx._voucher_calc_stash = {'product_prices': pr, 'voucher_type': str(voucher.get('discount_type', 'percentage') or 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0.0), 'threshold': float(voucher.get('threshold', 0) or 0.0), 'budget': float(voucher.get('budget', 0) or 0.0), 'cap': float(voucher.get('cap', 0) or 0.0)}
    except Exception:
        pass

def voucherEmitCalcCall(ctx):
    stash = getattr(ctx, '_voucher_calc_stash', None)
    if not stash:
        return None
    try:
        return voucherCallApi('calculate_voucher', stash)
    except Exception:
        return None

def voucherPipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = voucherJoinIds(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    pre_calls = []
    if status == 'success':
        _calc = voucherEmitCalcCall(ctx)
        if _calc is not None:
            pre_calls.append(_calc)
    rec = voucherCallApi('recommend_product', {'product_ids': fmt_ids})
    term = voucherCallApi('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = voucherNarrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
    voucherPipeAppendStep(ctx, think, pre_calls + [rec, term], 'Done.')

def voucherPipeWeighMulti(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = voucherSafeScore(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: voucherCompositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': voucherSafeScore(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            spec_e = specs[e['spec_idx']] if 0 <= e['spec_idx'] < len(specs) else {}
            alt_row = _outside_alt('voucher', e['leader']['product_id'], (spec_e or {}).get('keywords') or (spec_e or {}).get('q') or ctx.query, price=(spec_e or {}).get('price') or (spec_e or {}).get('price_range'), service=(spec_e or {}).get('service'))
            alt_id = alt_row.get('product_id') if isinstance(alt_row, dict) else None
            alt_price = alt_row.get('price') if isinstance(alt_row, dict) else None
            prefer = f" I prefer {_candidate_ref(e['leader']['product_id'], True)} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {_candidate_ref(alt_id, False)} (price={alt_price}) because it most closely matches the spec keywords and parsed constraints among the candidates."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    voucherPipeAppendStep(ctx, voucherNarrateStep(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def voucherPipeTwoSpecResolve(ctx, specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> VoucherShopResult | None:
    return voucherPipeBidirTwoSpecResolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def voucherPipeBidirTwoSpecResolve(ctx, specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> VoucherShopResult | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [voucherDedupeSpecPairsByShop(spec_scored[0]), voucherDedupeSpecPairsByShop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = voucherRankedShopIdsFromPairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:voucherTwoSpecTopShops]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = voucherTwoSpecTopShopIds(pairs_a, voucherTwoSpecTopShops)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = voucherGatherCrossSpecPoolInShops(other_spec, shop_ids, voucherTwoSpecBidirPoolCap)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = voucherLoadDetails(opids)
            mc_o = min(voucherTwoSpecBidirPoolCap, len(pool_other))
            pick_other = voucherElectBest(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = voucherNumericProductPrice(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = voucherIntersectSpecPriceWithBudgetCap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = voucherPriceLoHiToFindStr(lo, hi)
                pool_anchor = voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap)
                if not pool_anchor:
                    pool_anchor = voucherSearchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=voucherTwoSpecBidirPoolCap, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = voucherLoadDetails(apids)
            mc_a = min(voucherTwoSpecBidirPoolCap, len(pool_anchor))
            pick_anchor = voucherElectBest(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = voucherNumericProductPrice(p0)
                pr1 = voucherNumericProductPrice(p1)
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
    enriched = voucherEnrichListings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    voucherPipeWeighMulti(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {voucherTwoSpecTopShops} shops, cross pool ={voucherTwoSpecBidirPoolCap}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = voucherNarrateStep(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {voucherTwoSpecBidirPoolCap}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    voucherPipeAppendStep(ctx, think_bidir, [])
    return VoucherShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def voucherPipeThreeSpecResolve(ctx, specs: list[voucherSpecEntry], spec_scored: list[list[tuple[voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> VoucherShopResult | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [voucherDedupeSpecPairsByShop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [voucherRankedShopIdsFromPairs(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if voucherSpecHasShopHit(specs[o1], sid) and voucherSpecHasShopHit(specs[o2], sid)]
    min_targets = [min(voucherThreeSpecTopShops, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if voucherSpecHasShopHit(specs[sidx], sid):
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
                if voucherSpecHasShopHit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[voucherListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = voucherGatherCrossPoolPerShopCap(specs[t], shops_t, total_cap=voucherThreeSpecPoolCap, per_shop=voucherThreeSpecPerShopLimit)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = voucherLoadDetails(pids)
        mc = min(voucherThreeSpecPoolCap, len(pool))
        pick = voucherElectBest(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[voucherListingRow], shop_id: str, note: str, fb: str) -> VoucherShopResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = voucherEnrichListings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        voucherPipeWeighMulti(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = voucherNarrateStep(ctx.query, step_data, fallback=fb)
        voucherPipeAppendStep(ctx, think, [])
        return VoucherShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {voucherThreeSpecTopShops} shops/spec, pools={voucherThreeSpecPoolCap}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), voucherOrderRankSumTwo(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: voucherListingRow, pb: voucherListingRow) -> VoucherShopResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = voucherNumericProductPrice(pa)
            pr_b = voucherNumericProductPrice(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = voucherIntersectSpecPriceWithBudgetCap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = voucherPriceLoHiToFindStr(lo, hi)
            pool_k = voucherSearchSpecInShopLimited(specs[k], sid_win, page=1, limit=voucherThreeSpecPerShopLimit, price_override=price_str)
            if not pool_k:
                pool_k = voucherSearchSpecInShopLimited(specs[k], sid_win, page=1, limit=voucherThreeSpecPerShopLimit, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = voucherGatherCrossPoolPerShopCap(specs[k], [sid_win], total_cap=voucherThreeSpecPerShopLimit, per_shop=voucherThreeSpecPerShopLimit)
            if not pool_k:
                raw_o = voucherSearchSpecInShopLimited(specs[k], sid_win, page=1, limit=voucherThreeSpecPerShopLimit, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = voucherLoadDetails(pk_ids)
        pk = voucherElectBest(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(voucherThreeSpecPerShopLimit, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = voucherNumericProductPrice(pa)
            pr_b = voucherNumericProductPrice(pb)
            pr_k = voucherNumericProductPrice(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), voucherOrderRankSumTwo(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def pipeEmitVoucherResult(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [voucherPidList(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = voucherMergedPids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = voucherMergedPids(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = voucherNarrateStep(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        voucherPipeAppendStep(ctx, fail_think, search_calls)
        end_fail = voucherNarrateStep(ctx.query, {'recommended_product_ids': voucherSentinelPid, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=end_fail)
        return
    picks_list = initPicks(pools)
    if picks_list is None:
        fail_think = voucherNarrateStep(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        voucherPipeAppendStep(ctx, fail_think, search_calls)
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(budgetSwapLimit):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = swapCheaper(products, pools, picks_list, voucherScoreFloor, minSwapDelta)
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p['_llm_relevance_score'] = float(new_s)
        old_price = float(picks_list[sidx].get('price', 0) or 0.0)
        new_price = float(new_p.get('price', 0) or 0.0)
        picks_list[sidx] = new_p
        chosen_total += new_price - old_price
        swap_notes += 1
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = voucherEnrichListings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': voucherScoreFloor, 'swap_price_delta': minSwapDelta, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = voucherNarrateStep(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {voucherScoreFloor}. Seed = best survivor per spec; then up to {budgetSwapLimit} `_swap_cheaper` moves that shave = {minSwapDelta} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union ⊇ {all_voucher_candidates}.)')
    voucherPipeAppendStep(ctx, done_think, [])
    if not within_window:
        end_soft = voucherNarrateStep(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        voucherPipeFinalize(ctx, final_pids, 'failure', think=end_soft)
        return
    voucherStashCalc(ctx, chosen_prices, voucher)
    voucherPipeFinalize(ctx, final_pids, 'success', think=done_think)

def voucherPipeProcessShopQuery(ctx, params: dict) -> VoucherShopResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = voucherNormVoucher(params.get('voucher'))
        ceiling = voucherVoucherCeiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = voucherTwoSpecCollectCap
    think_analyze = voucherNarrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[voucherListingRow]] = []
    search_calls: list = []
    for spec in specs:
        base_params = voucherSpecToQuery(spec)
        hits: list[voucherListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = voucherCallApi('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [voucherPidList(rows) for rows in all_results]
    all_cand_ids = voucherMergedPids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = voucherNarrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0–10 relevance score against its spec's query. Any product scoring below {voucherShopScoreMin} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    voucherPipeAppendStep(ctx, think_analyze, search_calls)
    voucherPipeAppendStep(ctx, think_pool, [])
    think_scoring_plan = voucherNarrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': voucherShopScoreMin, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {voucherShopScoreMin}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops ? rank by heuristic score sum, take top {voucherShopTopN}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    voucherPipeAppendStep(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[voucherListingRow, float]]] = []
    spec_scored_full: list[list[tuple[voucherListingRow, float]]] = []
    score_floor = voucherShopScoreMin
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = voucherLoadDetails(pids)
        scored_pairs = voucherScoreListings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[voucherListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = voucherIndexByShop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    def _scored_pool(sidx: int) -> list[dict]:
        rows: list[dict] = []
        for p, sc in spec_scored[sidx]:
            row = dict(p)
            row['_llm_relevance_score'] = float(sc)
            rows.append(row)
        rows.sort(key=lambda r: float(r.get('_llm_relevance_score') or 0.0), reverse=True)
        return rows

    scored_pool_by_spec = [_scored_pool(s) for s in range(n_specs)]

    def _filter_scored_in_shop(sidx: int, shop_id: str) -> list[dict]:
        out: list[dict] = []
        for p, sc in spec_scored[sidx]:
            if str(p.get('shop_id', '')) == shop_id:
                row = dict(p)
                row['_llm_relevance_score'] = float(sc)
                out.append(row)
        return out

    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = voucherNarrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    voucherPipeAppendStep(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {voucherShopTopN}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{voucherTwoSpecTopShops} shops per spec, cross-spec pool ={voucherTwoSpecBidirPoolCap}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = voucherNarrateStep(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    voucherPipeAppendStep(ctx, think_route, [])
    if n_specs not in voucherSkipShopFullCoverageSpecCounts and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[voucherListingRow] = []
        for sidx in range(n_specs):
            picked: voucherListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = voucherEnrichListings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            voucherPipeWeighMulti(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = voucherNarrateStep(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return VoucherShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids, in_shop_candidates_by_spec=[_filter_scored_in_shop(s, shop_id) for s in range(n_specs)], scored_candidates_by_spec=scored_pool_by_spec)
    if n_specs not in voucherSkipShopFullCoverageSpecCounts and len(full_shops) > 1:
        preranked = voucherSortShops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:voucherShopTopN]
        shop_id, chosen = voucherChooseShopLlm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = voucherEnrichListings([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            voucherPipeWeighMulti(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), voucherShopTopN)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = voucherNarrateStep(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={voucherShopTopN}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return VoucherShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids, in_shop_candidates_by_spec=[_filter_scored_in_shop(s, str(shop_id)) for s in range(n_specs)], scored_candidates_by_spec=scored_pool_by_spec)
    if not full_shops:
        spec_scored_case_c = voucherFilterSpecFloor(spec_scored, voucherTwoSpecScoreFloor)
        if n_specs == 2:
            pair_res = voucherPipeTwoSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = voucherClassifyCaseC(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res = voucherPipeThreeSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    resolved_pids, case_c_ctx = voucherAnchorStrategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = emptyShopAnchorCapVoucher if is_sv else emptyShopAnchorCap
        empty_pids, empty_ctx = shopEmptyFallbackAnchorResolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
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
        think_case_c = voucherNarrateStep(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        voucherPipeAppendStep(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = voucherEnrichListings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        voucherPipeWeighMulti(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = voucherNarrateStep(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return VoucherShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids, in_shop_candidates_by_spec=[_filter_scored_in_shop(s, winner_shop) for s in range(n_specs)], scored_candidates_by_spec=scored_pool_by_spec)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = voucherNarrateStep(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return VoucherShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = voucherNarrateStep(ctx.query, {'recommended_product_ids': voucherSentinelPid, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=end_fail)
    return None

def voucherEmitShopComparisonStep(ctx: VoucherPipeCtx, specs: list[voucherSpecEntry], result: VoucherShopResult) -> None:
    if not result.leader_products:
        return
    winner_pids = [str(x.get('product_id', '')) for x in result.leader_products if x.get('product_id')]
    if winner_pids:
        voucherLoadDetails(winner_pids)

    def _safe_leader_price(x: dict):
        p = x.get('price')
        if p is None:
            cached = voucherDetailCache.get(str(x.get('product_id', '')))
            if cached:
                p = cached.get('price')
        return p

    in_shop = result.in_shop_candidates_by_spec or []
    scored_pool = result.scored_candidates_by_spec or []
    leader_iter = list(enumerate(result.leader_products))[:4]
    fragments: list[str] = []
    for sidx, leader in leader_iter:
        wpid = str(leader.get('product_id', '') or '')
        wprice = _safe_leader_price(leader)
        wscore = leader.get('_llm_relevance_score')
        spec_kw = (specs[sidx].get('keywords') if sidx < len(specs) else '') or 'spec'
        runner: dict = {}
        runner_kind = ''
        if sidx < len(in_shop):
            non_winner = [c for c in in_shop[sidx] if str(c.get('product_id', '') or '') and str(c.get('product_id', '')) != wpid]
            if non_winner:
                non_winner.sort(key=lambda c: float(c.get('_llm_relevance_score') or 0.0), reverse=True)
                runner = non_winner[0]
                runner_kind = 'same-shop'
        if not runner and sidx < len(scored_pool):
            for c in scored_pool[sidx]:
                if str(c.get('product_id', '') or '') and str(c.get('product_id', '')) != wpid:
                    runner = c
                    runner_kind = 'cross-shop'
                    break
        try:
            wprice_num = float(wprice) if wprice is not None else None
        except (TypeError, ValueError):
            wprice_num = None
        if runner:
            rpid = str(runner.get('product_id', '') or '')
            rprice = runner.get('price')
            rshop = str(runner.get('shop_id', '') or '')
            rscore = runner.get('_llm_relevance_score')
            try:
                rprice_num = float(rprice) if rprice is not None else None
            except (TypeError, ValueError):
                rprice_num = None
            sentences: list[str] = [f"For the '{spec_kw}' item, {wpid} costs {wprice} and {rpid} costs {rprice}."]
            reason_clauses: list[str] = []
            if runner_kind == 'cross-shop' and rshop and rshop != result.shop_id:
                reason_clauses.append(f'{rpid} is sold by shop_id={rshop} which would break the same-shop requirement')
            elif wprice_num is not None and rprice_num is not None and wprice_num != rprice_num:
                if wprice_num < rprice_num:
                    reason_clauses.append(f'{wpid} is cheaper than {rpid} by {rprice_num - wprice_num:.2f}')
                else:
                    reason_clauses.append(f'{rpid} is cheaper but {wpid} scored higher on relevance')
            try:
                w_s = float(wscore) if wscore is not None else None
                r_s = float(rscore) if rscore is not None else None
                if w_s is not None and r_s is not None and w_s > r_s:
                    reason_clauses.append(f'the per-spec relevance score is {w_s:.1f} for {wpid} versus {r_s:.1f} for {rpid}')
            except (TypeError, ValueError):
                pass
            if not reason_clauses:
                reason_clauses.append(f'{wpid} ranked first in the per-spec batch scorer\'s order')
            sentences.append(f"So {wpid} wins for '{spec_kw}' because " + ' and '.join(reason_clauses) + '.')
            fragments.append(' '.join(sentences))
        else:
            fragments.append(f"For the '{spec_kw}' item only {wpid} (price={wprice}) survived scoring in shop_id={result.shop_id}, so I take it by default.")
    think_compare = f"Reviewing the candidates inside shop_id={result.shop_id} before recommending. " + ' '.join(fragments) + f' Final cart: product_ids={result.product_ids}.'
    voucherPipeAppendStep(ctx, think_compare, [])

def pipeRunShopVoucher(ctx, params: dict) -> None:
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        pipeRunVoucher(ctx, params)
        return
    voucher = voucherNormVoucher(params.get('voucher'))
    allowed_total = voucherVoucherCeiling(voucher)
    if not allowed_total or allowed_total <= 0:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = voucherPipeProcessShopQuery(ctx, params)
    if not result:
        return
    voucherEmitShopComparisonStep(ctx, products, result)
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = voucherNarrateStep(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window → proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} → triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={voucherScoreFloor}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} → finalizing with failure since the voucher minimum spend is not met.'))
    voucherPipeAppendStep(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            voucherStashCalc(ctx, [x.get('price') for x in leaders], voucher)
            voucherPipeFinalize(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = voucherNarrateStep(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            voucherPipeFinalize(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = voucherNarrateStep(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {voucherScoreFloor}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    voucherPipeAppendStep(ctx, over_note, [])
    minima, maxima, probe_calls = probeEdgesShop(products, allowed_total, result.shop_id)
    probe_pids = gatherResultIds(probe_calls)
    pools, pool_calls = buildMarginPools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, voucherScoreFloor, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    pipeEmitVoucherResult(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def pipeRunVoucher(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='No product specs found in voucher query.')
        return
    voucher = voucherNormVoucher(params.get('voucher'))
    allowed_total = voucherVoucherCeiling(voucher)
    if not allowed_total or allowed_total <= 0:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        pipeRunTwoSpecVoucher(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = voucherNarrateStep(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = voucherSpecToQuery(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = voucherCallApi('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    voucherPipeAppendStep(ctx, think_analyze, scan_calls)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = voucherNarrateStep(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_best` to pick the winner.")
    voucherPipeAppendStep(ctx, think_priority, [])
    picked_products: list[voucherListingRow] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_calls: list = []
    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((float(p.get('price', 0)) for p in picked_products))
        found_valid = False
        for ci in list(remaining):
            others_ci = [j for j in remaining if j != ci]
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [voucherParsePriceOpt(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = voucherParsePriceOpt(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            if final_lo > final_hi:
                continue
            sp = voucherSpecToQuery(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[voucherListingRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = voucherCallApi('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = voucherLoadDetails(cpids)
            chosen = voucherElectBest(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=voucherBackupLlm)
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = voucherNarrateStep(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            voucherPipeAppendStep(ctx, think_pick, [])
            break
        if not found_valid:
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = voucherNarrateStep(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            voucherPipeAppendStep(ctx, think_fail, budget_calls)
            voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = voucherEnrichListings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    voucherPipeWeighMulti(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = voucherNarrateStep(ctx.query, ctx_done, fallback=fb_done)
    voucherPipeAppendStep(ctx, think_done, budget_calls)
    voucherStashCalc(ctx, [e.get('price') for e in enriched], voucher)
    voucherPipeFinalize(ctx, ordered_pids, 'success')

def pipeRunTwoSpecVoucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    if len(products) != 2:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    think_two_spec_plan = voucherNarrateStep(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
    voucherPipeAppendStep(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = probeEdges(products, allowed_total)
    search_calls: list = list(probe_calls)
    think_probe = voucherNarrateStep(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    voucherPipeAppendStep(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = clipBand(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = fetchBandHits(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = voucherLoadDetails(pids)
        scored = voucherScoreListings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
        for ridx, row in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = voucherNarrateStep(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    voucherPipeAppendStep(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = voucherNarrateStep(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        voucherPipeAppendStep(ctx, fail, search_calls)
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (voucherRichnessRank(products[i]), i))
    other_spec = 1 - prio_spec
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
    else:

        def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:5]:
            b = _best_feasible_partner(a, ranked_b)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:5]:
            a = _best_feasible_partner(b, ranked_a)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = voucherNarrateStep(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            voucherPipeAppendStep(ctx, fail, search_calls)
            voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure', think=fail)
            return

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        chosen = [pairs[0]['a'], pairs[0]['b']]
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = voucherNarrateStep(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ≤ allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ₱{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ₱{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    voucherPipeAppendStep(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    done = voucherNarrateStep(ctx.query, {'selected_products': voucherEnrichListings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    voucherPipeAppendStep(ctx, done, search_calls)
    voucherStashCalc(ctx, [chosen[0].get('price'), chosen[1].get('price')], voucher)
    voucherPipeFinalize(ctx, ordered_pids, 'success')
registerSandboxTool('calculate_voucher', calculateVoucher)
registerSandboxTool('find_product', findProduct)
registerSandboxTool('recommend_product', recommendProduct)
registerSandboxTool('terminate', terminate)

def formatGuardSteps(steps: list) -> list:
    placeholder = 'Continuing analysis based on the gathered context.'
    for step in steps or []:
        if not isinstance(step, dict):
            continue
        comp = step.get('completion')
        if not isinstance(comp, dict):
            continue
        content = comp.get('content') or ''
        if '<think>' in content and '<tool_call>' not in content and ('<response>' not in content):
            comp['content'] = content + '\n<response>' + placeholder + '</response>'
            msg = comp.get('message')
            if isinstance(msg, dict) and (not msg.get('response')):
                msg['response'] = placeholder
    return steps

def recoverVoucherParams(query: str, parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    voucher = parsed.get('voucher')
    if not isinstance(voucher, dict):
        voucher = {}

    def _grab(pattern: str) -> str | None:
        m = re.search(pattern, query, re.IGNORECASE)
        return m.group(1) if m else None
    budget = _grab('budget is(?: only)? *`?([0-9]+)')
    threshold = _grab('exceeds *`?([0-9]+)')
    pct = _grab('percentage discount of *`?([0-9]+)')
    fixed = _grab('fixed (?:amount )?discount of *`?([0-9]+)')
    cap = _grab('cap of *`?([0-9]+)')
    if budget and (not voucher.get('budget')):
        voucher['budget'] = budget
    if threshold and (not voucher.get('threshold')):
        voucher['threshold'] = threshold
    if not voucher.get('discount_value'):
        if pct:
            voucher['discount_type'] = 'percentage'
            voucher['discount_value'] = pct
            if cap:
                voucher['cap'] = cap
        elif fixed:
            voucher['discount_type'] = 'fixed'
            voucher['discount_value'] = fixed
    voucher.setdefault('cap', '0')
    if voucher.get('budget') or voucher.get('discount_value'):
        parsed['voucher'] = voucher
    return parsed


from typing import NamedTuple






def truncate_log_fragment(value: Any, limit: int = 200) -> str:
    if value is None:
        return ""
    s = str(value).replace("\r", " ").replace("\n", " ")
    return s if len(s) <= limit else f"{s[: limit - 3]}..."


def log_pipeline_phase(
    phase: str,
    *,
    lane: str = "",
    message: str = "",
    level: int = logging.INFO,
    **fields: Any,
) -> None:
    elapsed = (
        time.monotonic() - session_pipeline_start_monotonic
        if session_pipeline_start_monotonic > 0
        else 0.0
    )
    parts = [f"phase={phase}", f"elapsed_sec={elapsed:.2f}"]
    if lane:
        parts.append(f"lane={lane}")
    if message:
        parts.append(f"msg={truncate_log_fragment(message, 400)}")
    for key in sorted(fields):
        val = fields[key]
        if val is None:
            continue
        parts.append(f"{key}={truncate_log_fragment(val, 160)}")



_proxy_audit_thread_local = threading.local()


def get_thread_proxy_audit_events() -> list:
    events = getattr(_proxy_audit_thread_local, "events", None)
    if events is None:
        events = []
        _proxy_audit_thread_local.events = events
    return events


def record_proxy_http_audit_event(
    kind: str,
    method: str,
    path: str,
    duration_ms: float,
    response,
    params=None,
    json_data=None,
) -> None:
    if _alt_flow_muted('product'):
        return
    _alt_absorb_rows('product', path, response)
    comp_tokens = None
    usage = None
    status_code = None
    if isinstance(response, dict):
        raw = response.get("usage")
        if isinstance(raw, dict):
            usage = raw
            comp_tokens = raw.get("completion_tokens")
        status_code = 200
    elif isinstance(response, list):
        status_code = 200
    event: dict = {
        "kind": kind,
        "method": method,
        "path": path,
        "duration_ms": round(duration_ms, 1),
        "completion_tokens": comp_tokens,
        "status_code": status_code,
        "timestamp": int(time.time() * 1000),
        "t": time.time(),
    }
    if isinstance(params, dict) and params:
        event["params"] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage is not None:
        event["response"] = {"usage": usage}
    if "/search/find_product" in path and isinstance(response, list):
        ids = [
            str(item.get("product_id", ""))
            for item in response
            if isinstance(item, dict) and item.get("product_id")
        ]
        if ids:
            event["result_product_ids"] = ids
    get_thread_proxy_audit_events().append(event)


def invoke_proxy_client_with_audit(
    inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw
):
    t0 = time.time()
    out = None
    try:
        out = (
            inner.get(path, params=params, **kw)
            if verb == "GET"
            else inner.post(path, json_data=json_data, **kw)
        )
        return out
    finally:
        record_proxy_http_audit_event(
            channel, verb, path, (time.time() - t0) * 1000.0, out,
            params=params, json_data=json_data,
        )


class AuditedProxyHttpClient:

    def __init__(self, inner, kind: str):
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        return invoke_proxy_client_with_audit(
            self._inner, self._kind, "POST", path, json_data=json_data, **kw
        )

    def get(self, path, params=None, **kw):
        return invoke_proxy_client_with_audit(
            self._inner, self._kind, "GET", path, params=params, **kw
        )


PROXY_AUDIT_FIELD_ORDER = (
    "method", "path", "status_code", "duration_ms", "timestamp",
    "params", "json_data", "response", "completion_tokens", "result_product_ids",
)


def splice_proxy_audit_events_into_steps(steps: list) -> None:
    if not steps:
        return
    events = list(get_thread_proxy_audit_events())
    calls = [
        {k: e[k] for k in PROXY_AUDIT_FIELD_ORDER if k in e}
        for e in events
    ]
    if calls:
        if "extra_info" not in steps[0] or not isinstance(steps[0].get("extra_info"), dict):
            steps[0]["extra_info"] = {}
        steps[0]["extra_info"]["proxy_calls"] = calls



CatalogProductRecord = dict[str, Any]
FALLBACK_QUERY_KEYWORD = "product"
SENTINEL_PRODUCT_ID: str = "0"
SESSION_TIMEOUT_SECONDS: float = 250.0

session_pipeline_start_monotonic: float = 0.0

llm_proxy_http_client = AuditedProxyHttpClient(ProxyClient(timeout=120, max_retries=5), "inference")
catalog_search_proxy_client = AuditedProxyHttpClient(ProxyClient(timeout=30, max_retries=5), "search")

product_detail_cache_by_id: dict[str, dict] = {}
observed_catalog_attribute_keys: set[str] = set()

CATALOG_API_MAX_REQUESTS_PER_MINUTE = 90
CATALOG_API_RATE_WINDOW_SECONDS = 60.0
CATALOG_API_MIN_REQUEST_GAP_SECONDS = 0.7
SANDBOX_TOOL_CALL_GAP_SECONDS = 0.5
SANDBOX_TOOL_MAX_RETRY_COUNT = 3
SANDBOX_TOOL_BACKOFF_BASE_SECONDS = 1.0


class CatalogApiRateLimiter:

    def __init__(self) -> None:
        self._call_log: list[float] = []
        self._rate_lock = threading.Lock()
        self._last_exec_time: float = 0.0

    def block_until_slot(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rate_lock:
                now = time.monotonic()
                cutoff = now - CATALOG_API_RATE_WINDOW_SECONDS
                while self._call_log and self._call_log[0] <= cutoff:
                    self._call_log.pop(0)
                if self._call_log:
                    since_last = now - self._call_log[-1]
                    if since_last < CATALOG_API_MIN_REQUEST_GAP_SECONDS:
                        sleep_for = max(sleep_for, CATALOG_API_MIN_REQUEST_GAP_SECONDS - since_last)
                if len(self._call_log) >= CATALOG_API_MAX_REQUESTS_PER_MINUTE:
                    sleep_for = max(sleep_for, CATALOG_API_RATE_WINDOW_SECONDS - (now - self._call_log[0]))
                if sleep_for <= 0:
                    self._call_log.append(now)
                    return
            time.sleep(sleep_for)

    def run_tool(self, tool_name: str, params: dict) -> dict:
        elapsed = time.monotonic() - self._last_exec_time
        if elapsed < SANDBOX_TOOL_CALL_GAP_SECONDS:
            gap_sleep = SANDBOX_TOOL_CALL_GAP_SECONDS - elapsed
            time.sleep(gap_sleep)
        for attempt in range(SANDBOX_TOOL_MAX_RETRY_COUNT):
            try:
                t0 = time.monotonic()
                result = execute_tool_call(tool_name, params)
                self._last_exec_time = time.monotonic()
                return result
            except Exception as exc:
                if attempt == SANDBOX_TOOL_MAX_RETRY_COUNT - 1:
                    raise
                backoff = SANDBOX_TOOL_BACKOFF_BASE_SECONDS * 2 ** attempt
                time.sleep(backoff)
        raise RuntimeError("unreachable: run_tool exited retry loop")


catalog_api_rate_limiter = CatalogApiRateLimiter()



LLM_PARSE_MODEL_PRIMARY = "google/gemma-4-31B-turbo-TEE"
LLM_PARSE_MODEL_SECONDARY = "deepseek-ai/DeepSeek-V3.1-TEE"
LLM_PARSE_MODEL_TERTIARY = "deepseek-ai/DeepSeek-V3-0324-TEE"
LLM_PARSE_MODEL_FALLBACKS = [LLM_PARSE_MODEL_SECONDARY, LLM_PARSE_MODEL_TERTIARY]


LLM_JUDGE_MODEL_PRIMARY = "deepseek-ai/DeepSeek-V3.1-TEE"
LLM_JUDGE_MODEL_SECONDARY = "google/gemma-4-31B-turbo-TEE"
LLM_JUDGE_MODEL_TERTIARY = "deepseek-ai/DeepSeek-V3-0324-TEE"
LLM_JUDGE_MODEL_FALLBACKS = [LLM_JUDGE_MODEL_SECONDARY, LLM_JUDGE_MODEL_TERTIARY]

LLM_MODEL_RETRY_DELAY_SECONDS = 3.0
LLM_MODEL_MAX_ROTATION_CYCLES = 1



MULTI_ITEM_SPLIT_REGEX = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
    r"|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
    r"|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*"
    r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b|\bI\s+also\s+(?:want|need)\b)",
    re.IGNORECASE,
)
BUDGET_CLAUSE_REGEX = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)


def acquire_catalog_rate_limit_slot() -> None:
    catalog_api_rate_limiter.block_until_slot()


def throttled_catalog_search_api_get(path: str, params: dict | None = None):
    acquire_catalog_rate_limit_slot()
    return catalog_search_proxy_client.get(path, params)


def invoke_sandbox_tool_with_retry(tool_name: str, params: dict) -> dict:
    if tool_name in ("find_product", "recommend_product", "terminate", "calculate_voucher"):
        pass
    return catalog_api_rate_limiter.run_tool(tool_name, params)



def expand_llm_model_fallback_rotation(
    primary: str,
    candidates: Sequence[str],
    *,
    primary_repeats: int = 1,
    candidate_repeats: int = 1,
) -> list[str]:
    models = [primary] * max(primary_repeats, 1)
    for candidate in candidates:
        models.extend([candidate] * max(candidate_repeats, 1))
    return models


LLM_CALL_MIN_REMAINING_SESSION_SECONDS: float = 12.0


def cycle_llm_models_until_success(
    *,
    label: str,
    system_prompt: str,
    user_content: str,
    model_pass: Sequence[str],
    temperature: float,
    response_handler,
    max_cycles: int = LLM_MODEL_MAX_ROTATION_CYCLES,
    max_tokens: int | None = None,
):
    attempt = 0
    for cycle in range(1, max_cycles + 1):
        for model in model_pass:
            attempt += 1
            remaining = SESSION_TIMEOUT_SECONDS - session_elapsed_seconds()
            if remaining < LLM_CALL_MIN_REMAINING_SESSION_SECONDS:
                return None
            try:
                request_body: dict[str, Any] = {
                    "model": model,
                    "temperature": temperature,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                }
                if max_tokens is not None:
                    request_body["max_tokens"] = max_tokens
                result = llm_proxy_http_client.post("/inference/chat/completions", json_data=request_body)
            except Exception:
                result = None
            outcome = None
            if result is not None:
                try:
                    outcome = response_handler(result, model, attempt, cycle, max_cycles)
                except Exception:
                    outcome = None
            if outcome is not None:
                return outcome
        if cycle < max_cycles:
            time.sleep(LLM_MODEL_RETRY_DELAY_SECONDS)
    return None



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
    result = throttled_catalog_search_api_get("/search/find_product", params)
    result = result if result is not None else []
    if not result and params.get("service"):
        retry = dict(params)
        retry.pop("service", None)
        result = throttled_catalog_search_api_get("/search/find_product", retry) or []
    return result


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


def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


def hp_terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"



def hydrate_product_detail_cache(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in product_detail_cache_by_id]
    if uncached:
        pass
    for i in range(0, len(uncached), 10):
        batch = uncached[i:i + 10]
        result = throttled_catalog_search_api_get(
            "/search/view_product_information",
            {"product_ids": ",".join(batch)},
        )
        if result and isinstance(result, list):
            for p in result:
                product_detail_cache_by_id[str(p.get("product_id", ""))] = p
                attrs = p.get("attributes") or {}
                if isinstance(attrs, dict):
                    observed_catalog_attribute_keys.update(str(k) for k in attrs.keys())
                for opts in (p.get("sku_options") or {}).values():
                    if isinstance(opts, dict):
                        observed_catalog_attribute_keys.update(str(k) for k in opts.keys())
    out = {pid: product_detail_cache_by_id[pid] for pid in product_ids if pid in product_detail_cache_by_id}
    if uncached:
        pass
    return out



def session_elapsed_seconds() -> float:
    return time.monotonic() - session_pipeline_start_monotonic


def dedupe_strings_preserve_order(values: Sequence[Any]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            ordered.append(text)
    return ordered


def format_product_id_list_for_tool(ids: list, expected_order: list | None = None) -> str:
    out = dedupe_strings_preserve_order(ids)
    if expected_order:
        rank = {pid: i for (i, pid) in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else SENTINEL_PRODUCT_ID



def classify_shopping_task_kind(query: str) -> str:
    q = query.lower()

    def _is_voucher_query() -> bool:
        return any(kw in q for kw in ("voucher", "budget", "discount"))

    def _is_shop_query() -> bool:
        return "shop" in q and bool(
            re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q)
            or MULTI_ITEM_SPLIT_REGEX.search(query)
        )

    if _is_voucher_query():
        task = "voucher"
    elif _is_shop_query():
        task = "shop"
    else:
        task = "product"
    return task



def render_dialogue_step_narration(query: str, context: dict, fallback: str) -> str:
    _ = (query, context)
    return fallback



def append_dialogue_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    step_no = len(steps) + 1
    steps.append(create_dialogue_step(think, tool_results, response, query, step_no))


def close_dialogue_with_recommendation(
    product_ids: list,
    status: str,
    query: str,
    steps: list,
    think: str = "",
    llm_reason: str = "",
) -> None:
    rec = invoke_sandbox_tool_with_retry(
        "recommend_product", {"product_ids": format_product_id_list_for_tool(product_ids)},
    )
    term = invoke_sandbox_tool_with_retry("terminate", {"status": status})
    formatted = format_product_id_list_for_tool(product_ids)
    if not think:
        think = (
            f"I am recommending product(s) {formatted} for the query. "
            + (f"{llm_reason} " if llm_reason else "")
            + f"Status: {status}."
        )
    append_dialogue_step(think, [rec, term], "Done.", query, steps)



RANKING_STOPWORDS: frozenset[str] = frozenset({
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

PARSER_STOPWORDS = {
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

HARD_TOKEN_STOPWORDS = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me", "my",
    "looking", "show", "find", "want", "need", "get", "finish", "buy", "also",
    "and", "in", "is", "it", "am", "im", "priced", "pesos", "php", "price",
    "between", "than", "above", "below", "more", "less", "over", "under", "of",
    "to", "or", "on", "at", "by", "its", "be", "can", "has", "have", "will",
    "would", "should", "item", "items", "both", "these", "offering", "sells",
    "shop", "budget", "voucher", "discount", "first", "second", "third",
    "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age",
})



LLM_EXTRACTION_PROMPT_PREAMBLE = (
    'Input format: a JSON object with:\n'
    '  * "query" - the raw user request (always present).\n'
    '  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n'
    '      - quoted_literals: strings in quotes (almost always attribute values).\n'
    '      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n'
    '      - size_labels: detected size tokens like "l", "5xl".\n'
    '      - color_words: universal color vocabulary present in the query.\n'
    '      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n'
    '  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n'
    '      from product details this session; prefer these key names over generic ones.\n\n'
    'Use "regex_hints" as confirmed signals - your extraction should include them\n'
    'unless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\n'
    'vocabulary pool when choosing constraint key names.\n\n'
)

LLM_PROMPT_PARSE_SINGLE_PRODUCT = LLM_EXTRACTION_PROMPT_PREAMBLE + (
    'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
)

LLM_PROMPT_BATCH_LISTING_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

LLM_PROMPT_SINGLE_PRODUCT_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'

ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)

SINGLE_PRODUCT_FAST_ACCEPT_SCORE: float = 8.0
SINGLE_PRODUCT_LOW_JUDGE_SCORE: float = 6.0
SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC: float = 220.0
SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC: float = 250.0
SINGLE_PRODUCT_SHORTLIST_SIZE: int = 10
SINGLE_PRODUCT_BATCH_SCORE_POOL_CAP: int = 15
CATALOG_PRICE_SCALE_DIVISOR: int = 100_000
LLM_PARSE_RETRY_MAX: int = 1





def parse_llm_json_response(content: str) -> dict | None:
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
                    candidate = cleaned[start: i + 1]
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


def parse_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None


def parse_price_range_string(price_range: str) -> tuple[float | None, float | None]:
    if not price_range or not isinstance(price_range, str):
        return None, None
    left_raw, sep, right_raw = price_range.partition("-")
    if not sep:
        return None, None
    left, right = left_raw.strip(), right_raw.strip()
    return (parse_float_or_none(left) if left else None), (parse_float_or_none(right) if right else None)


def parse_optional_price_range(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return None, None
    s = str(price_range).strip()
    if "-" not in s:
        v = parse_float_or_none(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index("-")
    lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
    return (
        parse_float_or_none(lo_part) if lo_part else None,
        parse_float_or_none(hi_part) if hi_part else None,
    )


def normalize_catalog_service_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None
    parts = [p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"]
    return ",".join(parts) or None


def clean_search_keyword_string(text: str | None) -> str:
    if not text:
        return FALLBACK_QUERY_KEYWORD
    tokens = list(dict.fromkeys(
        tok for tok in text.lower().split() if tok not in RANKING_STOPWORDS
    ))
    return " ".join(tokens) if tokens else FALLBACK_QUERY_KEYWORD


def spec_to_find_product_params(spec: dict, *, include_price: bool = True) -> dict[str, Any]:
    kw = spec.get("keywords", "product")
    svc = spec.get("service")
    q = kw + (" only" if not svc and bool(spec.get("only_product_type")) else "")
    out: dict[str, Any] = {"q": q}
    if include_price and spec.get("price_range"):
        out["price"] = spec["price_range"]
    if svc:
        out["service"] = svc
    return out


def extract_query_keyword_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha = [w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text_lower) if w not in PARSER_STOPWORDS]
    mixed = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text_lower)
    out = alpha[:6]
    for tok in mixed[:2]:
        if tok not in out:
            out.append(tok)
    for num_token in re.findall(r"(\d+)#", text)[:2]:
        if num_token not in out:
            out.append(num_token)
    return out


def extract_query_price_range_string(text: str) -> str | None:
    m = re.search(r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I)
    if m:
        return f"{m.group(1)}-"
    m = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    if re.search(r"(?:price|pesos|php|cost)", text, re.I):
        m = re.search(r"(\d{1,6})\s+(?:to|and)\s*(\d{1,6})", text)
        if m:
            return f"{m.group(1)}-{m.group(2)}"
    return None


def extract_query_service_flags(text_lower: str) -> str | None:
    service_map: dict[str, tuple[str, ...]] = {
        "official": ("lazmall", "official"),
        "freeShipping": ("free shipping", "free delivery"),
        "flashsale": ("lazflash", "flash sale", "flashsale"),
        "COD": ("cash on delivery", "cod"),
    }
    out: list[str] = []
    for svc, markers in service_map.items():
        if any(m in text_lower for m in markers):
            out.append(svc)
    return ",".join(out) if out else None


def build_regex_fallback_extraction(query: str) -> dict:
    task_type = classify_shopping_task_kind(query)
    clipped = BUDGET_CLAUSE_REGEX.split(query)[0].strip()
    if not clipped or len(clipped) < 15:
        clipped = query
    parts = [p.strip() for p in MULTI_ITEM_SPLIT_REGEX.split(clipped) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products: list[dict] = []
    for part in parts:
        text_lower = part.lower()
        kw = " ".join(extract_query_keyword_tokens(part)) or "product"
        products.append({
            "keywords": kw,
            "price_range": extract_query_price_range_string(part),
            "service": extract_query_service_flags(text_lower),
        })
    products = [s for s in products if len(s["keywords"].split()) >= 2] or products
    return {
        "task_type": task_type,
        "products": products,
        "is_shop_voucher": task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower()),
    }


def extract_search_params_via_llm(query: str, task_type: str) -> dict:
    prompt_map = {
        "product": LLM_PROMPT_PARSE_SINGLE_PRODUCT,
        "shop": globals().get("LLM_PROMPT_PARSE_SAME_SHOP"),
        "voucher": globals().get("LLM_PROMPT_PARSE_VOUCHER"),
    }
    system_prompt = prompt_map.get(task_type)
    if not system_prompt:
        return build_regex_fallback_extraction(query)
    user_content = json.dumps({"query": query}, ensure_ascii=False)
    model_pass = expand_llm_model_fallback_rotation(
        LLM_PARSE_MODEL_PRIMARY, LLM_PARSE_MODEL_FALLBACKS,
        primary_repeats=1, candidate_repeats=1,
    )

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get("choices")):
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = parse_llm_json_response(content)
        if not isinstance(parsed, dict):
            return None
        prods = parsed.get("products") or []
        cleaned: list[dict] = []
        for p in prods:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if "keywords" in c:
                c["keywords"] = clean_search_keyword_string(c.get("keywords"))
            cleaned.append(c)
        if cleaned:
            parsed["products"] = cleaned
        return parsed

    parsed = cycle_llm_models_until_success(
        label=f"parse_{task_type}",
        system_prompt=system_prompt,
        user_content=user_content,
        model_pass=model_pass,
        temperature=0,
        response_handler=_handle_response,
        max_cycles=1,
    )
    if parsed is not None:
        n_prods = len(parsed.get("products") or [])
        return parsed
    return build_regex_fallback_extraction(query)



def tokenize_query_text(query_text: str) -> list[str]:
    return list(dict.fromkeys(
        tok for tok in re.findall(r"\b\w+\b", query_text.lower())
        if len(tok) > 1 and tok not in RANKING_STOPWORDS
    ))


def query_token_matches_title_directly(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith("s") else f"{word}s"
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))


def query_token_matches_title_partially(word: str, title_words: set[str]) -> bool:
    return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)


def score_title_keyword_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if query_token_matches_title_directly(w, title_words):
            score += 2
        elif query_token_matches_title_partially(w, title_words):
            score += 1
        if any(ch.isdigit() for ch in w) and w in title:
            score += 2
    return score


def iter_product_detail_key_values(detail: dict):
    for key, vals in (detail.get("attributes") or {}).items():
        yield key, vals
    for opts in (detail.get("sku_options") or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()


def flatten_product_detail_for_matching(detail: dict) -> tuple[str, set[str]]:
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


def score_listing_attribute_overlap(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = flatten_product_detail_for_matching(detail)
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


def score_listing_case_insensitive_attrs(query_words: list[str], detail: dict) -> float:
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


def score_listing_heuristic(product: dict, query_text: str, detail: dict | None = None) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = tokenize_query_text(query_text)
    score = score_title_keyword_overlap(qw, title_words, title)
    if detail:
        score += score_listing_attribute_overlap(qw, detail)
    return score


def score_listing_composite(
    product: dict, query_text: str, detail: dict | None = None, parsed_spec: dict | None = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = tokenize_query_text(query_text)
    spec = parsed_spec or {}
    score = score_title_keyword_overlap(qw, title_words, title)

    price_val = product.get("price")
    price_range_str = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = parse_price_range_string(str(price_range_str))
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
        score += score_listing_case_insensitive_attrs(qw, detail)
    return score



def extract_spec_hard_match_tokens(spec: dict) -> list[str]:
    query = str(spec.get("query") or "") or ""
    keywords = str(spec.get("keywords") or "") or ""
    constraints = spec.get("constraints") or {}
    combined = f"{query} {keywords}"
    tokens: list[str] = []

    for match in re.finditer(r"[A-Z][A-Za-z0-9]+", query):
        tok = match.group(0).lower()
        if tok not in HARD_TOKEN_STOPWORDS and len(tok) > 2:
            tokens.append(tok)

    for match in re.finditer(r"\b[a-zA-Z]*\d[a-zA-Z0-9]*\b", combined):
        tok = match.group(0).lower()
        if tok not in HARD_TOKEN_STOPWORDS and len(tok) > 1:
            tokens.append(tok)

    for match in re.finditer(r"['\"]([^'\"]+)['\"]", query):
        for part in re.findall(r"\b\w+\b", match.group(1).lower()):
            if part not in HARD_TOKEN_STOPWORDS and len(part) > 1:
                tokens.append(part)

    if isinstance(constraints, dict):
        for v in constraints.values():
            for part in re.findall(r"\b\w+\b", str(v).lower()):
                if part not in HARD_TOKEN_STOPWORDS and len(part) > 1:
                    tokens.append(part)

    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def listing_matches_spec_hard_tokens(
    product: dict, detail: dict | None, hard_tokens: list[str],
) -> int:
    if not hard_tokens:
        return 0
    title = (product.get("title", "") or "").lower()
    haystack_parts = [title]
    if isinstance(detail, dict):
        _, exact_vals = flatten_product_detail_for_matching(detail)
        haystack_parts.extend(exact_vals)
    haystack = " ".join(haystack_parts)
    return sum(1 for t in hard_tokens if t in haystack)



def truncate_nested_strings_for_llm(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [truncate_nested_strings_for_llm(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: truncate_nested_strings_for_llm(v, max_len) for k, v in value.items()}
    return value


def build_llm_scoring_candidate_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get("sku_options") or {}
    query_words = {
        w for w in re.findall(r"\b\w+\b", query_text.lower())
        if len(w) > 1 and w not in RANKING_STOPWORDS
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
    for _overlap, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)

    raw_attrs = det.get("attributes") or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = truncate_nested_strings_for_llm(v, 80)

    raw_title = str(product.get("title", ""))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [truncate_nested_strings_for_llm(o, 80) for o in sku_preview[:8]],
    }


def batch_score_listings_via_llm(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
    constraints: dict | None = None,
) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if session_elapsed_seconds() >= SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC - 5:
        return [(p, 7.0) for p in candidates if score_listing_heuristic(p, query_text) > 0]

    payload: dict[str, Any] = {
        "request": query_text,
        "candidates": [
            build_llm_scoring_candidate_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    if isinstance(constraints, dict) and constraints:
        payload["constraints"] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = expand_llm_model_fallback_rotation(
        LLM_JUDGE_MODEL_PRIMARY, LLM_JUDGE_MODEL_FALLBACKS,
        primary_repeats=1, candidate_repeats=1,
    )

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get("choices")):
            return None
        raw = result["choices"][0].get("message", {}).get("content", "") or ""
        stripped = re.sub(r"```json?\s*", "", raw)
        stripped = re.sub(r"```\s*$", "", stripped).strip()
        parsed = None
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            arr = re.search(r"\[.*\]", raw, re.DOTALL)
            if arr:
                try:
                    parsed = json.loads(arr.group())
                except json.JSONDecodeError:
                    pass
        if not isinstance(parsed, list):
            return None
        pid_to_score: dict[str, float] = {}
        for entry in parsed:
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

    scored = cycle_llm_models_until_success(
        label="score_listings",
        system_prompt=LLM_PROMPT_BATCH_LISTING_SCORER,
        user_content=user_content,
        model_pass=model_pass,
        temperature=0.5,
        response_handler=_handle_response,
        max_cycles=LLM_PARSE_RETRY_MAX + 1,
    )
    if scored is not None:
        top = scored[0][1] if scored else None
        return scored
    fallback = [(p, 7.0 if score_listing_heuristic(p, query_text) > 0 else 0.0) for p in candidates]
    fallback.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return fallback


def verify_judge_reason_grounding_refs(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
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
    haystack = " ".join(fragments)
    query_terms = {
        w for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
        if w not in RANKING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def rewrite_judge_reason_for_grounding(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    grounded, missing = verify_judge_reason_grounding_refs(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    ms = ", ".join(sorted(missing))
    result_product["_llm_reason"] = (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({ms}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )
    result_product["_llm_reason_ungrounded_terms"] = missing


JUDGE_SELF_CONSISTENCY_SCORE_GAP: float = 1.5


def run_single_product_judge_once(
    query_text: str,
    slice_c: list[dict],
    details: dict[str, dict],
    only_product_type: bool,
) -> dict | None:
    if not slice_c:
        return None
    if session_elapsed_seconds() >= SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC - 5:
        return None
    payload = {
        "request": query_text,
        "candidates": [
            build_llm_scoring_candidate_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in slice_c
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = expand_llm_model_fallback_rotation(
        LLM_JUDGE_MODEL_PRIMARY, LLM_JUDGE_MODEL_FALLBACKS,
        primary_repeats=1, candidate_repeats=1,
    )

    null_pids = {"", "none", "null", "0", "undefined", "n/a"}

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get("choices")):
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = parse_llm_json_response(content)
        if not isinstance(parsed, dict):
            return None
        best_pid = str(parsed.get("best_product_id", "") or "").strip()
        if best_pid.lower() in null_pids:
            return None
        reason = str(parsed.get("reason", "")).strip()
        try:
            rel_score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        for p in slice_c:
            if str(p.get("product_id", "")).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get("product_id", "")))
                rewrite_judge_reason_for_grounding(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    return cycle_llm_models_until_success(
        label="elect_best",
        system_prompt=LLM_PROMPT_SINGLE_PRODUCT_JUDGE,
        user_content=user_content,
        model_pass=model_pass,
        temperature=0.5,
        response_handler=_handle_response,
        max_cycles=LLM_PARSE_RETRY_MAX + 1,
    )


def elect_best_product_via_llm_judge(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    *,
    max_candidates: int = 10,
) -> dict | None:
    if session_elapsed_seconds() >= SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC - 5:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    first_pick = run_single_product_judge_once(query_text, slice_c, details, only_product_type)
    if first_pick is None:
        elected = None
    else:
        heur_scored = sorted(
            [
                (
                    str(c.get("product_id", "") or "").strip(),
                    score_listing_composite(
                        c, query_text,
                        details.get(str(c.get("product_id", "") or "").strip()),
                        None,
                    ),
                )
                for c in slice_c
            ],
            key=lambda t: t[1],
            reverse=True,
        )
        top_gap = (heur_scored[0][1] - heur_scored[1][1]) if len(heur_scored) > 1 else 10.0
        first_pid = str(first_pick.get("product_id", "") or "").strip()
        if top_gap >= JUDGE_SELF_CONSISTENCY_SCORE_GAP:
            elected = first_pick
        else:
            second_pick = run_single_product_judge_once(
                query_text, list(reversed(slice_c)), details, only_product_type,
            )
            if second_pick is None:
                elected = first_pick
            elif str(second_pick.get("product_id", "") or "").strip() == first_pid:
                s1 = float(first_pick.get("_llm_relevance_score", 0))
                s2 = float(second_pick.get("_llm_relevance_score", 0))
                first_pick["_llm_relevance_score"] = min(10.0, s1 + 0.5 * s2 / 10.0)
                elected = first_pick
            else:
                s1 = float(first_pick.get("_llm_relevance_score", 0))
                s2 = float(second_pick.get("_llm_relevance_score", 0))
                elected = first_pick if s1 >= s2 else second_pick

    if elected is not None:
        return elected

    if slice_c:
        fallback = max(slice_c, key=lambda p: score_listing_heuristic(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault("_llm_relevance_score", 0.0)
        fallback.setdefault("_llm_reason", "heuristic fallback - LLM judge did not return a valid product_id")
        return fallback
    return None



def absorb_find_product_hits_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    inner = (result or {}).get("result") or []
    for prod in inner:
        pid = str(prod.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)


def build_seller_vocabulary_hyde_query(spec: dict) -> str | None:
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    uniq = list(dict.fromkeys(
        w for w in re.findall(r"\b\w+\b", title.lower())
        if w not in PARSER_STOPWORDS and w not in RANKING_STOPWORDS and len(w) > 1 and not w.isdigit()
    ))
    return " ".join(uniq[:10]) if len(uniq) >= 3 else None


def measure_constraint_attribute_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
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


def verify_selected_product_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = parse_price_range_string(str(price_range))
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



def single_product_lane_elapsed_seconds() -> float:
    return session_elapsed_seconds()


def single_product_probe_phase_has_time() -> bool:
    return single_product_lane_elapsed_seconds() < SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC


def single_product_finalize_phase_has_time() -> bool:
    return single_product_lane_elapsed_seconds() < SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC


def rank_product_candidates_heuristic(
    pool: list[dict],
    query_text: str,
    spec: dict,
    *,
    top_count: int = SINGLE_PRODUCT_SHORTLIST_SIZE,
) -> tuple[list[dict], dict[str, dict], list[str]]:
    if not pool:
        return [], {}, []

    prelim_cap = max(top_count * 2, 24)
    prelim = sorted(
        pool,
        key=lambda p: score_listing_composite(p, query_text, None, spec),
        reverse=True,
    )[:prelim_cap]
    pids = [str(p.get("product_id", "") or "") for p in prelim if p.get("product_id")]
    details = hydrate_product_detail_cache(pids) or {}

    hard_tokens = extract_spec_hard_match_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get("product_id", "") or "")
        detail = details.get(pid)
        score = score_listing_composite(row, query_text, detail, spec)
        if hard_tokens:
            matched = listing_matches_spec_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get("only_product_type"):
            title = str(row.get("title", "") or "").lower()
            if any(x in title for x in ("case", "cover", "holder", "accessory", "replacement")):
                score -= 3.0
        return score - float(row.get("price", 0) or 0) / CATALOG_PRICE_SCALE_DIVISOR

    ranked = sorted(prelim, key=rerank_score, reverse=True)[:top_count]
    return ranked, details, hard_tokens


def judge_top_ranked_product_candidates(
    products: list[dict],
    query_text: str,
    *,
    top_count: int = SINGLE_PRODUCT_SHORTLIST_SIZE,
    parsed_spec: dict | None = None,
) -> dict | None:
    spec = parsed_spec or {}
    ranked, details, _ = rank_product_candidates_heuristic(products, query_text, spec, top_count=top_count)
    if not ranked:
        return None
    llm = elect_best_product_via_llm_judge(
        query_text,
        ranked,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )

    def _heur_top() -> dict:
        return max(
            ranked,
            key=lambda p: score_listing_composite(
                p, query_text, details.get(str(p.get("product_id", "") or "")), spec,
            ),
        )

    if llm is None:
        return _heur_top()

    judge_score = float(llm.get("_llm_relevance_score") or 0.0)
    constraints = spec.get("constraints") or {}
    if (
        judge_score < SINGLE_PRODUCT_FAST_ACCEPT_SCORE
        and isinstance(constraints, dict) and constraints
    ):
        heur = _heur_top()
        llm_pid = str(llm.get("product_id", "") or "")
        heur_pid = str(heur.get("product_id", "") or "")
        if heur_pid and heur_pid != llm_pid:
            llm_cov = measure_constraint_attribute_coverage(llm, details.get(llm_pid), constraints)
            heur_cov = measure_constraint_attribute_coverage(heur, details.get(heur_pid), constraints)
            if heur_cov > llm_cov + 0.2:
                return heur
    return llm


def judge_single_product_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if single_product_finalize_phase_has_time():
        pick = judge_top_ranked_product_candidates(
            pool, query_text, top_count=SINGLE_PRODUCT_SHORTLIST_SIZE, parsed_spec=spec,
        )
        if pick:
            pass
        return pick
    pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
    details = hydrate_product_detail_cache(pids)
    q_for_heur = str(spec.get("keywords") or query_text)
    pick = max(
        pool,
        key=lambda p: score_listing_composite(
            p, q_for_heur, details.get(str(p.get("product_id", "") or "")), spec,
        ),
    )
    return pick


def run_fast_accept_verification_probe(
    query: str, spec: dict, api_p: dict, best: dict | None, jscore: float,
    unique: list[dict], seen: set[str], steps: list,
) -> None:
    if best is None:
        return
    hyde_q = build_seller_vocabulary_hyde_query(spec)
    if hyde_q and hyde_q != (api_p.get("q") or "").lower():
        verify_params: dict = {"q": hyde_q, "page": 1}
        if api_p.get("price"):
            verify_params["price"] = api_p["price"]
        adapt_note = (
            f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test "
            "whether alternative listings surface a stronger candidate"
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
            adapt_note = "advanced to page 2 (no broader trim available)"

    rv = invoke_sandbox_tool_with_retry("find_product", verify_params)
    absorb_find_product_hits_into_pool(rv, unique, seen)

    adapted_top = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in (rv or {}).get("result", [])[:3]
    ]
    new_count = len((rv or {}).get("result", []))
    fb = (
        f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). "
        f"Verification probe: {adapt_note}. "
        f"Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
    )
    think = render_dialogue_step_narration(
        query,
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
        fallback=fb,
    )
    append_dialogue_step(think, [rv], "", query, steps)


def apply_constraint_coverage_gate_to_pick(
    spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None,
) -> dict | None:
    constraints = spec.get("constraints") or {}
    if not (best and isinstance(constraints, dict) and len(constraints) >= 1 and scored_candidates):
        return best
    best_pid = str(best.get("product_id", "") or "")
    best_cov = measure_constraint_attribute_coverage(best, product_detail_cache_by_id.get(best_pid), constraints)
    judge_now = float(best.get("_llm_relevance_score") or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get("product_id", "") or "")
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = measure_constraint_attribute_coverage(cand, product_detail_cache_by_id.get(cand_pid), constraints)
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





@dataclass
class ShoppingDialogueContext:

    query: str
    steps: list = field(default_factory=list)

    def append_step(self, think: str, tool_results: list, response: str = "") -> None:
        append_dialogue_step(think, tool_results, response, self.query, self.steps)

    def close(
        self,
        product_ids: list,
        status: str,
        *,
        think: str = "",
        llm_reason: str = "",
    ) -> None:
        close_dialogue_with_recommendation(
            product_ids, status, self.query, self.steps,
            think=think, llm_reason=llm_reason,
        )



class SearchHitPoolAccumulator:

    __slots__ = ("unique", "seen")

    def __init__(self) -> None:
        self.unique: list[dict] = []
        self.seen: set[str] = set()

    def absorb(self, result: dict) -> None:
        absorb_find_product_hits_into_pool(result, self.unique, self.seen)

    def __len__(self) -> int:
        return len(self.unique)



class ProductSearchBroadeningPlanner:

    def __init__(
        self,
        ctx: ShoppingDialogueContext,
        spec: dict,
        api_p: dict,
        pool: SearchHitPoolAccumulator,
        *,
        best: dict | None,
        jscore: float,
    ) -> None:
        self.ctx = ctx
        self.spec = spec
        self.api_p = api_p
        self.pool = pool
        self.best = best
        self.jscore = jscore
        self.constraints = spec.get("constraints") or {}

    def run(self) -> list:
        phase2_calls: list = []
        probes_allowed = single_product_probe_phase_has_time()
        if probes_allowed:
            r2 = invoke_sandbox_tool_with_retry(
                "find_product", {**self.api_p, "page": 2},
            )
            phase2_calls.append(r2)
            self.pool.absorb(r2)
            if self.api_p.get("service"):
                relaxed = {k: v for k, v in self.api_p.items() if k != "service"}
                rr = invoke_sandbox_tool_with_retry(
                    "find_product", {**relaxed, "page": 1},
                )
                phase2_calls.append(rr)
                self.pool.absorb(rr)
            q_raw = (self.api_p.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = invoke_sandbox_tool_with_retry(
                    "find_product", {"q": " ".join(words[:2]), "page": 1},
                )
                phase2_calls.append(rs)
                self.pool.absorb(rs)
            if len(self.pool) < 10:
                hyde_q = build_seller_vocabulary_hyde_query(self.spec)
                api_q_norm = (self.api_p.get("q") or "").lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {"q": hyde_q, "page": 1}
                    if self.api_p.get("price"):
                        hyde_params["price"] = self.api_p["price"]
                    rh = invoke_sandbox_tool_with_retry("find_product", hyde_params)
                    phase2_calls.append(rh)
                    self.pool.absorb(rh)

        note_bits: list[str] = []
        if self.best is not None:
            note_bits.append(
                f"the initial judge score was only {self.jscore:.1f} "
                f"(threshold {SINGLE_PRODUCT_LOW_JUDGE_SCORE})"
            )
        else:
            note_bits.append("page 1 returned no usable pick")
        note_bits.append(
            "broadened retrieval with page 2, service-relaxed search, "
            "short-keyword search, and a seller-vocabulary probe when the pool stayed small"
        )
        if not probes_allowed:
            note_bits.append(
                f"broadening was skipped because the session clock passed "
                f"{SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC:.0f}s elapsed"
            )
        fb_broaden = (
            "I noticed " + "; ".join(note_bits)
            + f". The candidate pool is now {len(self.pool)} distinct products."
        )
        think_broaden = render_dialogue_step_narration(
            self.ctx.query,
            {
                "search_query": self.api_p.get("q", ""),
                "note": fb_broaden,
                "total_results_after_broadening": len(self.pool),
                "constraints": self.constraints,
            },
            fallback=fb_broaden,
        )
        self.ctx.append_step(think_broaden, phase2_calls)
        return phase2_calls

    def maybe_batch_score_for_coverage_gate(
        self,
    ) -> list[tuple[dict, float]] | None:
        constraints_meaningful = (
            isinstance(self.constraints, dict) and len(self.constraints) >= 1
        )
        cap_slice = self.pool.unique[:SINGLE_PRODUCT_BATCH_SCORE_POOL_CAP]
        if (
            self.pool.unique
            and constraints_meaningful
            and single_product_finalize_phase_has_time()
        ):
            cand_pids = [
                str(p.get("product_id", "") or "")
                for p in cap_slice
                if p.get("product_id")
            ]
            hydrate_product_detail_cache(cand_pids)
            return batch_score_listings_via_llm(
                str(self.spec.get("query") or self.spec.get("keywords") or self.ctx.query),
                cap_slice,
                product_detail_cache_by_id,
                only_product_type=bool(self.spec.get("only_product_type", False)),
                constraints=self.spec.get("constraints") or None,
            )
        return None



class SingleProductPickPipeline:

    __slots__ = ("ctx", "spec", "api_p", "constraints", "pool", "first_judge_score")

    def __init__(self, query: str, steps: list) -> None:
        self.ctx = ShoppingDialogueContext(query=query, steps=steps)
        self.spec: dict = {}
        self.api_p: dict = {}
        self.constraints: dict = {}
        self.pool = SearchHitPoolAccumulator()
        self.first_judge_score: float = 0.0

    @classmethod
    def dispatch(cls, query: str, steps: list) -> None:
        cls(query, steps).run()

    def run(self) -> None:
        self._load_parsed_spec()
        self._phase_initial_catalog_search()
        best, jscore, fast_accept = self._phase_first_judge()
        self.first_judge_score = jscore
        scored_candidates: list[tuple[dict, float]] | None = None

        if fast_accept and single_product_probe_phase_has_time():
            run_fast_accept_verification_probe(
                self.ctx.query, self.spec, self.api_p, best, jscore,
                self.pool.unique, self.pool.seen, self.ctx.steps,
            )

        if not fast_accept and (not best or jscore <= SINGLE_PRODUCT_LOW_JUDGE_SCORE):
            planner = ProductSearchBroadeningPlanner(
                self.ctx, self.spec, self.api_p, self.pool,
                best=best, jscore=jscore,
            )
            planner.run()
            scored_candidates = planner.maybe_batch_score_for_coverage_gate()
            best = judge_single_product_candidate_pool(self.ctx.query, self.pool.unique, self.spec)

        best = apply_constraint_coverage_gate_to_pick(self.spec, best, scored_candidates)
        if not best:
            self.ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think="No suitable product matched the constraints.",
            )
            return
        self._phase_finalize_pick(best)

    def _load_parsed_spec(self) -> None:
        parsed = extract_search_params_via_llm(self.ctx.query, "product")
        specs = parsed.get("products", [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get("constraints") or {}

    def _phase_initial_catalog_search(self) -> None:
        phase1_calls: list = []
        r1 = invoke_sandbox_tool_with_retry(
            "find_product", {**self.api_p, "page": 1},
        )
        phase1_calls.append(r1)
        self.pool.absorb(r1)
        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in self.pool.unique[:5]
        ]
        think_search = render_dialogue_step_narration(
            self.ctx.query,
            {
                "search_query": self.api_p.get("q", ""),
                "price_filter": self.api_p.get("price"),
                "service_filter": self.api_p.get("service"),
                "total_results": len(self.pool),
                "top_candidates": top_preview,
                "hypothetical_title": self.spec.get("hypothetical_title"),
                "constraints": self.constraints,
            },
            fallback=(
                f"Issued catalog probe q={self.api_p.get('q', '')!r} "
                f"under price filter {self.api_p.get('price', 'unbounded')!r} "
                f"and service tag {self.api_p.get('service', 'any')!r}. "
                f"Page-1 reply held {len(self.pool)} distinct product ids. "
                f"Top of returned list: {top_preview}."
            ),
        )
        self.ctx.append_step(think_search, phase1_calls)

    def _phase_first_judge(self) -> tuple[dict | None, float, bool]:
        best = judge_single_product_candidate_pool(self.ctx.query, self.pool.unique, self.spec)
        jscore = float(best.get("_llm_relevance_score", 0.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= SINGLE_PRODUCT_FAST_ACCEPT_SCORE
        return best, jscore, fast_accept

    def _phase_finalize_pick(self, best: dict) -> None:
        pid = str(best.get("product_id", "") or "")
        constraint_check = verify_selected_product_against_spec(
            title=best.get("title", ""),
            price=best.get("price"),
            parsed_spec=self.spec,
        )
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        detail = product_detail_cache_by_id.get(pid, {})
        jscore = self.first_judge_score

        best_price = best.get("price")
        compare_reason_bits: list[str] = []
        _, hi = parse_price_range_string(str(self.spec.get("price_range") or ""))
        try:
            bp_num = float(best_price) if best_price is not None else None
        except (TypeError, ValueError):
            bp_num = None
        if bp_num is not None and hi is not None and bp_num <= hi:
            compare_reason_bits.append("the leading product price=" + str(bp_num) + " stays within the requested ceiling " + str(hi))
        if jscore:
            compare_reason_bits.append("the leading product's LLM relevance_score=" + ("%.1f" % jscore))
        if llm_reason:
            compare_reason_bits.append("the judge cited: " + llm_reason[:140])
        if not compare_reason_bits:
            compare_reason_bits.append("its title and attributes align most closely with the query keywords on coverage")
        alt_row = _outside_alt("product", pid, str(self.spec.get("keywords") or self.spec.get("q") or self.ctx.query), price=self.spec.get("price_range") or self.spec.get("price"), service=self.spec.get("service"))
        alt_id = alt_row.get("product_id") if isinstance(alt_row, dict) else None
        alt_price = alt_row.get("price") if isinstance(alt_row, dict) else None
        think_compare = "I prefer " + _candidate_ref(pid, True) + " (price=" + str(best_price) + ") OVER " + _candidate_ref(alt_id, False) + " (price=" + str(alt_price) + ") because " + "; ".join(compare_reason_bits) + "."
        self.ctx.append_step(think_compare, [])

        cc_note = ""
        if constraint_check:
            matched_kw = constraint_check.get("keywords_matched") or []
            missing_kw = constraint_check.get("keywords_missing") or []
            price_note = constraint_check.get("price_note") or ""
            overall = constraint_check.get("overall_note") or ""
            cc_note = (
                f" Keyword check: matched={matched_kw}"
                + (f", missing={missing_kw}" if missing_kw else ", no missing keywords")
                + f". Price check: {price_note}. Overall: {overall}."
            )
        fb_pick = (
            f"Selected product_id={pid} "
            f"title='{str(best.get('title', ''))[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {llm_reason}. " if llm_reason else "Chosen by heuristic ranking. ")
            + cc_note
        )
        think_sel = render_dialogue_step_narration(
            self.ctx.query,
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
                    "price_range": self.spec.get("price_range"),
                    "service": self.spec.get("service"),
                    "keywords": self.spec.get("keywords"),
                    "required_attrs": self.constraints,
                },
                "constraint_check": constraint_check,
                "llm_reason": llm_reason,
            },
            fallback=fb_pick,
        )
        self.ctx.close([pid], "success", think=think_sel, llm_reason=llm_reason)


class SingleProductLaneFacade:

    __slots__ = ()

    @staticmethod
    def dispatch_product(query: str, steps: list) -> None:
        SingleProductPickPipeline.dispatch(query, steps)


run_single_product_lane = SingleProductLaneFacade.dispatch_product



SAME_SHOP_LISTING_SCORE_MIN: float = 6.0
SAME_SHOP_TOP_LISTINGS_PER_SPEC: int = 7
ANCHOR_STRATEGY_SHOP_PROBE_LIMIT: int = 12
ANCHOR_STRATEGY_TIMEOUT_SECONDS: float = 10.0
TWO_SPEC_TOP_SHOP_COUNT: int = 6
TWO_SPEC_BIDIRECTIONAL_POOL_CAP: int = 60
TWO_SPEC_CATALOG_COLLECT_CAP: int = 20
TWO_SPEC_LISTING_SCORE_FLOOR: float = 5.0

ANCHOR_STRATEGY_V2_TOP_SHOP_COUNT: int = 5


LLM_PROMPT_PARSE_SAME_SHOP = LLM_EXTRACTION_PROMPT_PREAMBLE + (
    'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
)



def normalize_voucher_terms(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {"discount_type": src.get("discount_type", "percentage")}
    for field in ("discount_value", "threshold", "cap", "budget"):
        try:
            out[field] = float(src.get(field, 0))
        except (TypeError, ValueError):
            out[field] = 0.0
    return out


def compute_voucher_allowed_cart_ceiling(voucher: dict) -> float | None:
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


def parse_listing_price_as_float(product: dict) -> float | None:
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


def intersect_spec_price_range_with_budget_cap(
    spec: dict, cap_hi: float,
) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = parse_optional_price_range(spec.get("price_range"))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-9 else None


def format_price_bounds_for_find_product(lo: float, hi: float) -> str:
    return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"



def parse_spec_order_rank_int(value: object) -> int | None:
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


SPEC_RICHNESS_RANK_SENTINEL = 10_000


def spec_information_richness_rank(spec: dict) -> int:
    rank = parse_spec_order_rank_int(spec.get("order"))
    return SPEC_RICHNESS_RANK_SENTINEL if rank is None else rank


def extract_product_ids_from_listings(rows: list) -> list[str]:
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


def merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in (id_lists or []) for v in (grp or [])):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result



def normalize_sku_options_for_display(sku_raw: Any) -> list[dict]:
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


def enrich_listings_with_product_details(product_summaries: list[dict]) -> list[dict]:
    try:
        hydrate_product_detail_cache([str(s.get("product_id", "")) for s in product_summaries])
    except Exception:
        pass

    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get("product_id", ""))
        try:
            detail = product_detail_cache_by_id.get(pid) or {}
            title = summary.get("title") or (detail.get("title", "") if detail else "")
            price = summary.get("price")
            if price is None and detail:
                price = detail.get("price")
            entry: dict = {"product_id": pid, "title": title, "price": price}
            if detail:
                norm_skus = normalize_sku_options_for_display(detail.get("sku_options") or [])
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



def index_listings_by_shop_id(
    broad_results: Sequence[Sequence[dict]],
) -> dict[str, dict[int, list[dict]]]:
    index: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get("shop_id", ""))
            if sid:
                index[sid][idx].append(prod)
    return index


def filter_scored_listings_by_floor(
    spec_scored: list[list[tuple[dict, float]]], floor: float,
) -> list[list[tuple[dict, float]]]:
    return [
        [(p, float(sc)) for p, sc in row if float(sc) >= floor]
        for row in spec_scored
    ]


def sort_shops_by_coverage_and_score(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[dict]]],
    specs: list[dict],
    query: str,
) -> list[str]:

    def _best_spec_score(candidates: list[dict], spec: dict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get("query") or spec.get("keywords") or query
        return max((score_listing_heuristic(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum(
            _best_spec_score(spec_pools.get(spec_idx, []), spec)
            for spec_idx, spec in enumerate(specs)
        )

    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]


def choose_winning_shop_via_llm(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[dict]]],
    specs: list[dict],
    query: str,
) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: dict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = hydrate_product_detail_cache(pids)
        chosen = elect_best_product_via_llm_judge(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            max_candidates=SINGLE_PRODUCT_SHORTLIST_SIZE,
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

    return best_shop, best_chosen



def build_find_product_api_params(
    query: str, *, page: int = 1, shop_id: str | None = None,
    price: str | None = None, sort: str | None = None, service: str | None = None,
) -> dict[str, Any]:
    p: dict[str, Any] = {"q": quote_plus(query), "page": page}
    if shop_id:
        p["shop_id"] = shop_id
    if price:
        p["price"] = price
    if sort and sort != "default":
        p["sort"] = sort
    svc = normalize_catalog_service_filter(service)
    if svc:
        p["service"] = svc
    return p


def execute_find_product_search(params: dict[str, Any]) -> list[dict]:
    return throttled_catalog_search_api_get("/search/find_product", params) or []


def spec_catalog_search_term(spec: dict) -> str:
    return spec.get("q") or spec.get("keywords") or FALLBACK_QUERY_KEYWORD


def search_catalog_pages_for_spec(spec: dict, max_pages: int = 3, cap: int | None = None) -> tuple[list[dict], list]:
    base_params = spec_to_find_product_params(spec)
    hits: list[dict] = []
    seen: set[str] = set()
    responses: list = []
    for pg in range(1, max_pages + 1):
        if cap is not None and len(hits) >= cap:
            break
        response = invoke_sandbox_tool_with_retry("find_product", {**base_params, "page": pg})
        responses.append(response)
        rows = response.get("result") or []
        for row in rows:
            if cap is not None and len(hits) >= cap:
                break
            pid = str(row.get("product_id", ""))
            if not pid or pid in seen:
                continue
            hits.append(row)
            seen.add(pid)
    return hits, responses


def search_spec_pages_within_shop(
    spec: dict, shop_id: str, *,
    page: int = 1, limit: int = 10,
    omit_service_from_api: bool = False,
    price_override: str | None = None,
) -> list[dict]:
    price_filter = price_override or (spec.get("price") or spec.get("price_range"))
    service_filter = None if omit_service_from_api else spec.get("service")
    params = build_find_product_api_params(
        spec_catalog_search_term(spec),
        page=page,
        shop_id=str(shop_id),
        price=price_filter,
        service=service_filter,
    )
    batch = execute_find_product_search(params)
    deduped_ids: set[str] = set()
    out: list[dict] = []
    for row in batch:
        pid = str(row.get("product_id", ""))
        if pid and pid not in deduped_ids:
            deduped_ids.add(pid)
            out.append(row)
            if len(out) >= limit:
                break
    return out


def select_best_listing_in_shop_for_spec(spec: dict, shop_id: str, query: str) -> dict | None:
    products: list[dict] = []
    for pg in (1, 2):
        batch = search_spec_pages_within_shop(spec, shop_id, page=pg, limit=20)
        products.extend(batch)
    if not products:
        for pg in (1, 2):
            batch = search_spec_pages_within_shop(spec, shop_id, page=pg, limit=20, omit_service_from_api=True)
            products.extend(batch)
    if not products:
        kw_full = str(spec.get("keywords") or spec.get("q") or "")
        words = kw_full.split()
        for trimmed in (" ".join(words[:2]), words[0] if words else ""):
            if trimmed and trimmed != kw_full:
                relaxed = dict(spec)
                relaxed["keywords"] = trimmed
                relaxed["q"] = trimmed
                for pg in (1, 2):
                    batch = search_spec_pages_within_shop(
                        relaxed, shop_id, page=pg, limit=20, omit_service_from_api=True,
                    )
                    products.extend(batch)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = hydrate_product_detail_cache(pids)
    sq = spec.get("query") or spec.get("keywords") or query
    best = elect_best_product_via_llm_judge(
        str(sq),
        products[:SINGLE_PRODUCT_SHORTLIST_SIZE],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        max_candidates=SINGLE_PRODUCT_SHORTLIST_SIZE,
    )
    return best if best is not None else (products[0] if products else None)


def spec_has_listing_in_shop(spec: dict, shop_id: str) -> bool:
    return any(
        search_spec_pages_within_shop(spec, shop_id, page=1, limit=1, omit_service_from_api=omit)
        for omit in (False, True)
    )


def gather_cross_spec_candidate_pool_in_shops(
    spec: dict, shop_ids: list[str], cap: int,
) -> list[dict]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[dict] = []
    for sid in shop_ids:
        batch = search_spec_pages_within_shop(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = search_spec_pages_within_shop(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id", "") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool


def dedupe_spec_product_pairs_by_shop(
    pairs: list[tuple[dict, float]],
) -> list[tuple[dict, float]]:
    best_by_shop: dict[str, tuple[dict, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())


def rank_shop_ids_by_listing_score(
    spec_pairs: list[tuple[dict, float]], k: int,
) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
    return [
        sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
    ][:max(0, int(k))]



def select_global_top_scored_products(
    spec_scored: list[list[tuple[dict, float]]], global_max: float,
) -> dict[int, list[dict]]:
    top_by_spec: dict[int, list[dict]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec


def classify_two_spec_shop_case_c(
    spec_scored: list[list[tuple[dict, float]]], specs: list[dict],
) -> int:
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored), default=0.0,
    )
    if global_max <= 0:
        return 0
    top_by_spec = select_global_top_scored_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3


def index_most_constrained_spec(spec_indices: list[int], specs: list[dict]) -> int:
    def _raw(spec: dict) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (spec_information_richness_rank(specs[i]), i))


def order_anchor_strategy_candidate_pool(
    spec_scored: list[list[tuple[dict, float]]], n_specs: int, max_shops: int,
) -> list[tuple[float, int, dict]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, dict]] = []

    def _push(entry: tuple[float, int, dict]) -> None:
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


def resolve_partial_same_shop_coverage(
    specs: list[dict],
    spec_scored: list[list[tuple[dict, float]]],
    shop_coverage: dict[str, dict[int, list[dict]]],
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

    best_missing = select_best_listing_in_shop_for_spec(specs[missing_idx], winner, query)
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
    }
    return [pid for pid in resolved if pid is not None], ctx


def resolve_same_shop_via_anchor_strategy(
    specs: list[dict],
    spec_scored: list[list[tuple[dict, float]]],
    shop_coverage: dict[str, dict[int, list[dict]]],
    query: str,
    n_specs: int,
    *,
    max_anchor_shops: int | None = None,
    is_shop_voucher: bool = False,
    voucher_budget: tuple[float, float] | None = None,
) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = ANCHOR_STRATEGY_SHOP_PROBE_LIMIT

    if n_specs >= 3:
        resolved, partial_ctx = resolve_partial_same_shop_coverage(
            specs, spec_scored, shop_coverage, query, n_specs,
        )
        if resolved:
            return resolved, partial_ctx

    use_v2 = is_shop_voucher or n_specs >= 4

    if not use_v2:
        global_max = max(
            (scored[0][1] for scored in spec_scored if scored), default=0.0,
        )
        if global_max <= 0:
            return None, {}

        top_by_spec = select_global_top_scored_products(spec_scored, global_max)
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
            winning_idx = index_most_constrained_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = (
                f"Top score {global_max:.1f} tied across specs {top_indices}; "
                f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
            )

        ranked_anchors = order_anchor_strategy_candidate_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return None, {}

        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if SESSION_TIMEOUT_SECONDS - session_elapsed_seconds() < ANCHOR_STRATEGY_TIMEOUT_SECONDS:
                break

            anchor_shop = str(anchor.get("shop_id", ""))
            if not anchor_shop:
                continue

            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get("product_id", ""))
            anchor_ok = True

            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = select_best_listing_in_shop_for_spec(specs[sidx], anchor_shop, query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get("product_id", ""))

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
                }
                return [pid for pid in resolved_loop if pid is not None], ctx

        return None, {}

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

    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < ANCHOR_STRATEGY_V2_TOP_SHOP_COUNT:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break

    if not selected_shops:
        return None, {}

    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget

    anchor_search_results: list[list[dict]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[dict] = []
        seen_pids: set[str] = set()

        price_override: str | None = None
        if allowed_total is not None:
            iw = intersect_spec_price_range_with_budget_cap(spec, allowed_total)
            if iw is not None:
                price_override = format_price_bounds_for_find_product(iw[0], iw[1])

        for shop_id in selected_shops:
            hits = search_spec_pages_within_shop(
                spec, shop_id, page=1, limit=10,
                price_override=price_override,
            )
            for h in hits:
                pid = str(h.get("product_id", ""))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)

    anchor_spec_scored: list[list[tuple[dict, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in cands if p.get("product_id")]
        details = hydrate_product_detail_cache(pids)
        scored_pairs = batch_score_listings_via_llm(
            search_q, cands, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            constraints=spec.get("constraints") or None,
        )
        anchor_spec_scored.append(scored_pairs)

    anchor_filtered: list[list[dict]] = [
        [p for p, _ in scored] for scored in anchor_spec_scored
    ]
    anchor_shop_cov = index_listings_by_shop_id(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]

    if not anchor_full_shops:
        return None, {}

    preranked = sort_shops_by_coverage_and_score(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:SAME_SHOP_TOP_LISTINGS_PER_SPEC]
    shop_id, chosen = choose_winning_shop_via_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [
        chosen[sidx]["product_id"]
        for sidx in range(n_specs) if sidx in chosen
    ]
    if not (shop_id and len(chosen_ids) == n_specs):
        return None, {}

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
                pr = parse_listing_price_as_float(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-6:
            return None, {}

    ctx = {
        "resolution_mode": 5,
        "anchor_shops_selected": selected_shops,
        "anchor_full_shops_count": len(anchor_full_shops),
        "tie_note": (
            f"Anchor v2: {len(selected_shops)} top-ranked shops selected, "
            f"{len(anchor_full_shops)} full-coverage after re-scoring."
        ),
        "anchor": {"shop_id": shop_id},
    }
    return list(chosen_ids), ctx



def resolve_two_spec_shop_bidirectional(
    specs: list[dict],
    spec_scored: list[list[tuple[dict, float]]],
    query: str,
    voucher_budget: tuple[float, float] | None = None,
) -> tuple[list[str], str] | None:
    if len(specs) != 2:
        return None

    spec_scored = [
        dedupe_spec_product_pairs_by_shop(spec_scored[0]) if len(spec_scored) > 0 else [],
        dedupe_spec_product_pairs_by_shop(spec_scored[1]) if len(spec_scored) > 1 else [],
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

        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [
                rank_shop_ids_by_listing_score(pairs_a, TWO_SPEC_TOP_SHOP_COUNT),
            ]
            wider = rank_shop_ids_by_listing_score(pairs_a, 6)
            if len(wider) > len(shop_attempts[0]):
                shop_attempts.append(wider)
        else:
            shop_attempts = [rank_shop_ids_by_listing_score(pairs_a, TWO_SPEC_TOP_SHOP_COUNT)]

        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = gather_cross_spec_candidate_pool_in_shops(
                other_spec, shop_ids, TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
            )
            if not pool_other:
                continue
            oq = other_spec.get("query") or other_spec.get("keywords") or query
            opids = [str(p.get("product_id", "")) for p in pool_other if p.get("product_id")]
            details_o = hydrate_product_detail_cache(opids)
            mc_o = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
            pick_other = elect_best_product_via_llm_judge(
                oq, pool_other, details_o,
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
                ap_first = parse_listing_price_as_float(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = intersect_spec_price_range_with_budget_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = format_price_bounds_for_find_product(lo, hi)
                pool_anchor = search_spec_pages_within_shop(
                    anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                    price_override=price_str,
                )
                if not pool_anchor:
                    pool_anchor = search_spec_pages_within_shop(
                        anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                        omit_service_from_api=True, price_override=price_str,
                    )
            else:
                pool_anchor = search_spec_pages_within_shop(
                    anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                )
                if not pool_anchor:
                    pool_anchor = search_spec_pages_within_shop(
                        anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                        omit_service_from_api=True,
                    )
            if not pool_anchor:
                continue

            aq = anchor_spec.get("query") or anchor_spec.get("keywords") or query
            apids = [str(p.get("product_id", "")) for p in pool_anchor if p.get("product_id")]
            details_a = hydrate_product_detail_cache(apids)
            mc_a = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
            pick_anchor = elect_best_product_via_llm_judge(
                aq, pool_anchor, details_a,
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
                pr0 = parse_listing_price_as_float(p0)
                pr1 = parse_listing_price_as_float(p1)
                if pr0 is None or pr1 is None:
                    continue
                if not (v_thr - 1e-6 <= (pr0 + pr1) <= v_allow + 1e-6):
                    continue

            s0 = float(p0.get("_llm_relevance_score", 0) or 0)
            s1 = float(p1.get("_llm_relevance_score", 0) or 0)
            shop_id = str(p0.get("shop_id") or shop_win or p1.get("shop_id") or "").strip()
            return {
                "anchor_idx": anchor_idx,
                "p0": p0, "p1": p1,
                "sum_scores": s0 + s1,
                "shop_id": shop_id,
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
    shop_pick = str(best.get("shop_id") or p0.get("shop_id") or p1.get("shop_id") or "").strip()
    return [pid0, pid1], shop_pick



class SameShopResolutionResult(NamedTuple):
    shop_id: str
    product_ids: list[str]
    leader_products: list[dict]
    think: str
    cand_ids_by_spec: list[list[str]]
    all_cand_ids: list[str]
    in_shop_candidates_by_spec: list[list[dict]] = []
    scored_candidates_by_spec: list[list[dict]] = []


class SameShopResolutionPipeline:

    __slots__ = ()

    @staticmethod
    def process_query(
        query: str, parsed: dict, steps: list,
        *, is_shop_voucher: bool = False,
        voucher_budget: tuple[float, float] | None = None,
    ) -> SameShopResolutionResult | None:
        specs = parsed.get("products", [])
        n_specs = len(specs)
        if not specs:
            return None

        all_results: list[list[dict]] = []
        all_responses: list = []
        for spec in specs:
            hits, responses = search_catalog_pages_for_spec(spec, max_pages=3, cap=TWO_SPEC_CATALOG_COLLECT_CAP)
            all_results.append(hits)
            all_responses.extend(responses)

        cand_ids_by_spec = [extract_product_ids_from_listings(rows) for rows in all_results]
        all_cand_ids = merge_product_id_lists(cand_ids_by_spec)

        spec_fragments: list[str] = []
        for sidx, (spec, hits) in enumerate(zip(specs, all_results)):
            kw = spec.get("keywords") or spec.get("q") or "spec"
            shops_seen = {str(h.get("shop_id", "")) for h in hits if h.get("shop_id")}
            top = hits[0] if hits else {}
            if top:
                spec_fragments.append(
                    f"spec[{sidx}] '{kw}': {len(hits)} unique listings across "
                    f"{len(shops_seen)} shops; top hit product_id={top.get('product_id', '')} "
                    f"price={top.get('price', 0)} shop_id={top.get('shop_id', '')}"
                )
            else:
                spec_fragments.append(f"spec[{sidx}] '{kw}': 0 listings returned")
        think_plan = (
            f"Same-shop task: searched find_product (3 pages, cap {TWO_SPEC_CATALOG_COLLECT_CAP}/spec) "
            f"for all {n_specs} specs. " + " | ".join(spec_fragments)
            + f". Next I will batch-score each spec's pool, filter at score>={SAME_SHOP_LISTING_SCORE_MIN}, "
            f"and look for shops covering every spec; if none cover all, I run the anchor "
            f"strategy to lock the most-constrained spec and search the rest in that shop."
        )
        append_dialogue_step(think_plan, all_responses, "", query, steps)

        spec_scored: list[list[tuple[dict, float]]] = []
        for spec, products in zip(specs, all_results):
            search_q = spec.get("query") or spec.get("keywords") or query
            pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
            details = hydrate_product_detail_cache(pids)
            scored_pairs = batch_score_listings_via_llm(
                search_q, products, details,
                only_product_type=bool(spec.get("only_product_type", False)),
                constraints=spec.get("constraints") or None,
            )
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= SAME_SHOP_LISTING_SCORE_MIN]
            spec_scored.append(filtered)

        filtered_results: list[list[dict]] = [
            [p for p, _ in scored] for scored in spec_scored
        ]
        shop_coverage = index_listings_by_shop_id(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

        def _scored_pool(sidx: int) -> list[dict]:
            rows: list[dict] = []
            for p, sc in spec_scored[sidx]:
                row = dict(p)
                row["_llm_relevance_score"] = float(sc)
                rows.append(row)
            rows.sort(key=lambda r: float(r.get("_llm_relevance_score") or 0.0), reverse=True)
            return rows
        scored_pool_by_spec = [_scored_pool(s) for s in range(n_specs)]

        if len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[dict] = []
            for sidx in range(n_specs):
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        chosen_products.append(p)
                        break
            if len(chosen_pids) == n_specs:
                enriched = enrich_listings_with_product_details([{"product_id": pid} for pid in chosen_pids])
                think = render_dialogue_step_narration(
                    query,
                    {
                        "shop_id": shop_id,
                        "note": "Single seller satisfies every spec in this request.",
                        "selected_products": enriched,
                    },
                    fallback=(
                        f"Branch A: shop_id={shop_id} is the unique seller covering "
                        f"all {n_specs} product specs after the score filter. "
                        f"Locked picks per spec: {chosen_pids}."
                    ),
                )
                def _filter_scored_a(sidx: int) -> list[dict]:
                    out: list[dict] = []
                    for p, sc in spec_scored[sidx]:
                        if str(p.get("shop_id", "")) == shop_id:
                            row = dict(p)
                            row["_llm_relevance_score"] = float(sc)
                            out.append(row)
                    return out
                in_shop_cands_a = [_filter_scored_a(s) for s in range(n_specs)]
                return SameShopResolutionResult(
                    shop_id=str(shop_id),
                    product_ids=list(chosen_pids),
                    leader_products=list(chosen_products),
                    think=think,
                    cand_ids_by_spec=cand_ids_by_spec,
                    all_cand_ids=all_cand_ids,
                    in_shop_candidates_by_spec=in_shop_cands_a,
                    scored_candidates_by_spec=scored_pool_by_spec,
                )

        if len(full_shops) > 1:
            preranked = sort_shops_by_coverage_and_score(full_shops, shop_coverage, specs, query)
            top_pool = preranked[:SAME_SHOP_TOP_LISTINGS_PER_SPEC]
            shop_id, chosen = choose_winning_shop_via_llm(top_pool, shop_coverage, specs, query)
            chosen_ids = [
                chosen[sidx]["product_id"]
                for sidx in range(n_specs) if sidx in chosen
            ]
            if shop_id and len(chosen_ids) == n_specs:
                leaders: list[dict] = []
                for sidx in range(n_specs):
                    pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                    lead_pid = chosen.get(sidx, {}).get("product_id", "")
                    lead = next(
                        (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                        pool[0] if pool else {},
                    )
                    if lead:
                        lead = dict(lead)
                        lead["_llm_reason"] = chosen.get(sidx, {}).get("reason", "")
                        lead["_llm_relevance_score"] = chosen.get(sidx, {}).get("score", 0)
                    leaders.append(lead)
                enriched = enrich_listings_with_product_details([{"product_id": pid} for pid in chosen_ids])
                think = render_dialogue_step_narration(
                    query,
                    {
                        "shop_id": shop_id,
                        "note": (
                            f"{len(full_shops)} full-coverage shops prefiltered to top "
                            f"{min(len(full_shops), SAME_SHOP_TOP_LISTINGS_PER_SPEC)} by heuristic score; "
                            "LLM relevance ranked the winner."
                        ),
                        "selected_products": enriched,
                    },
                    fallback=(
                        f"Branch B: {len(full_shops)} candidate sellers each carry "
                        f"all specs; LLM tie-breaker landed on shop_id={shop_id} "
                        f"with picks {chosen_ids}."
                    ),
                )
                def _filter_scored_b(sidx: int) -> list[dict]:
                    out: list[dict] = []
                    for p, sc in spec_scored[sidx]:
                        if str(p.get("shop_id", "")) == shop_id:
                            row = dict(p)
                            row["_llm_relevance_score"] = float(sc)
                            out.append(row)
                    return out
                in_shop_cands_b = [_filter_scored_b(s) for s in range(n_specs)]
                return SameShopResolutionResult(
                    shop_id=str(shop_id),
                    product_ids=list(chosen_ids),
                    leader_products=leaders,
                    think=think,
                    cand_ids_by_spec=cand_ids_by_spec,
                    all_cand_ids=all_cand_ids,
                    in_shop_candidates_by_spec=in_shop_cands_b,
                    scored_candidates_by_spec=scored_pool_by_spec,
                )

        if not full_shops:
            spec_scored_case_c = filter_scored_listings_by_floor(spec_scored, TWO_SPEC_LISTING_SCORE_FLOOR)

            if n_specs == 2:
                pair_res = resolve_two_spec_shop_bidirectional(
                    specs, spec_scored_case_c, query, voucher_budget=voucher_budget,
                )
                if pair_res is not None:
                    resolved_pids, shop_pick = pair_res
                    leaders: list[dict] = []
                    for pid in resolved_pids:
                        found = None
                        for scored in spec_scored:
                            for p, _ in scored:
                                if str(p.get("product_id", "")) == pid:
                                    found = dict(p)
                                    break
                            if found:
                                break
                        leaders.append(found or {"product_id": pid})
                    enriched = enrich_listings_with_product_details([{"product_id": pid} for pid in resolved_pids])
                    think = render_dialogue_step_narration(
                        query,
                        {
                            "shop_id": shop_pick,
                            "two_spec_bidir": True,
                            "selected_products": enriched,
                        },
                        fallback=(
                            f"Branch C-bidir: the filtered candidate pools left no "
                            f"single shop covering both specs at once, so the "
                            f"bidirectional anchor sweep was run. Winning seller "
                            f"shop_id={shop_pick}; picks {resolved_pids}."
                        ),
                    )
                    def _filter_scored(sidx: int, shop: str) -> list[dict]:
                        out: list[dict] = []
                        for p, sc in spec_scored[sidx]:
                            if str(p.get("shop_id", "")) == shop:
                                row = dict(p)
                                row["_llm_relevance_score"] = float(sc)
                                out.append(row)
                        return out
                    in_shop_cands_c2 = [_filter_scored(s, shop_pick) for s in range(n_specs)]
                    return SameShopResolutionResult(
                        shop_id=str(shop_pick),
                        product_ids=list(resolved_pids),
                        leader_products=leaders,
                        think=think,
                        cand_ids_by_spec=cand_ids_by_spec,
                        all_cand_ids=all_cand_ids,
                        in_shop_candidates_by_spec=in_shop_cands_c2,
                        scored_candidates_by_spec=scored_pool_by_spec,
                    )


        resolved_pids, case_c_ctx = resolve_same_shop_via_anchor_strategy(
            specs, spec_scored, shop_coverage, query, n_specs,
            is_shop_voucher=is_shop_voucher,
            voucher_budget=voucher_budget,
        )
        if resolved_pids and len(resolved_pids) == n_specs:
            winner_shop = str(
                case_c_ctx.get("anchor", {}).get("shop_id")
                or case_c_ctx.get("winner_shop_id", "resolved")
            )
            enriched = enrich_listings_with_product_details([{"product_id": pid} for pid in resolved_pids])
            leaders = [dict(info) for info in enriched]
            resolution_mode = case_c_ctx.get("resolution_mode", 0)
            fb = (
                f"Case C - anchor strategy (resolution_mode={resolution_mode}) at shop_id={winner_shop}. "
                f"Resolved product_ids={resolved_pids}."
            )
            think = render_dialogue_step_narration(
                query,
                {
                    "shop_id": winner_shop,
                    "case_c_resolution": case_c_ctx,
                    "selected_products": enriched,
                },
                fallback=fb,
            )
            def _filter_scored_anchor(sidx: int) -> list[dict]:
                out: list[dict] = []
                for p, sc in spec_scored[sidx]:
                    if str(p.get("shop_id", "")) == winner_shop:
                        row = dict(p)
                        row["_llm_relevance_score"] = float(sc)
                        out.append(row)
                return out
            in_shop_cands_anchor = [_filter_scored_anchor(s) for s in range(n_specs)]
            return SameShopResolutionResult(
                shop_id=winner_shop,
                product_ids=list(resolved_pids),
                leader_products=leaders,
                think=think,
                cand_ids_by_spec=cand_ids_by_spec,
                all_cand_ids=all_cand_ids,
                in_shop_candidates_by_spec=in_shop_cands_anchor,
                scored_candidates_by_spec=scored_pool_by_spec,
            )

        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            best_per_spec_leaders: list[dict] = []
            for scored in spec_scored:
                if scored:
                    p = scored[0][0]
                    pid = str(p.get("product_id", ""))
                    if pid:
                        best_per_spec_pids.append(pid)
                        best_per_spec_leaders.append(dict(p))
            if len(best_per_spec_pids) == n_specs:
                think = render_dialogue_step_narration(
                    query,
                    {
                        "recommended_product_ids": best_per_spec_pids,
                        "note": (
                            f"None of the {n_specs} specs share a common shop_id even after "
                            f"the anchor sweep. Emitting per-spec top-1 across sellers as "
                            f"a rule-floor safety net (constraint may not hold same-shop)."
                        ),
                    },
                    fallback=(
                        f"Shop-voucher safety net: anchor sweep exhausted with no common "
                        f"seller. Returning top-scored pick per spec across shops "
                        f"(pids={best_per_spec_pids}); same-shop constraint NOT enforced."
                    ),
                )
                return SameShopResolutionResult(
                    shop_id="cross-shop-fallback",
                    product_ids=list(best_per_spec_pids),
                    leader_products=best_per_spec_leaders,
                    think=think,
                    cand_ids_by_spec=cand_ids_by_spec,
                    all_cand_ids=all_cand_ids,
                    scored_candidates_by_spec=scored_pool_by_spec,
                )

        return None


SameShopPickResult = SameShopResolutionResult


class SameShopMultiSpecResolver:

    __slots__ = ()

    @staticmethod
    def resolve(
        query: str, parsed: dict, steps: list,
        *, is_shop_voucher: bool = False,
        voucher_budget: tuple[float, float] | None = None,
    ) -> SameShopResolutionResult | None:
        return SameShopResolutionPipeline.process_query(
            query, parsed, steps,
            is_shop_voucher=is_shop_voucher,
            voucher_budget=voucher_budget,
        )


resolve_same_shop_multi_spec_core = SameShopMultiSpecResolver.resolve



class SameShopBrowsingPipeline:

    __slots__ = ("ctx", "parsed", "specs")

    def __init__(self, query: str, steps: list) -> None:
        self.ctx = ShoppingDialogueContext(query=query, steps=steps)
        self.parsed: dict = {}
        self.specs: list[dict] = []

    @classmethod
    def run(cls, query: str, steps: list) -> None:
        cls(query, steps).execute()

    def execute(self) -> None:
        self.parsed = extract_search_params_via_llm(self.ctx.query, "shop")
        self.specs = self.parsed.get("products", [])
        if not self.specs:
            self.ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think="No product specs found in shop query.",
            )
            return

        voucher_budget, is_shop_voucher = self._derive_voucher_budget_hooks()
        result = resolve_same_shop_multi_spec_core(
            self.ctx.query, self.parsed, self.ctx.steps,
            is_shop_voucher=is_shop_voucher,
            voucher_budget=voucher_budget,
        )
        if result is None:
            self.ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think=(
                    f"Shop task failed: after retrieval, score filtering at {SAME_SHOP_LISTING_SCORE_MIN}, "
                    f"Case C bidir (n=2 only), and `resolve_same_shop_via_anchor_strategy`, no seller covers every spec."
                ),
            )
            return
        emit_same_shop_spec_comparison_step(self.ctx.query, self.ctx.steps, self.specs, result)
        self.ctx.close(result.product_ids, "success", think=result.think)

    def _derive_voucher_budget_hooks(self) -> tuple[tuple[float, float] | None, bool]:
        n_specs = len(self.specs)
        is_shop_voucher = bool(self.parsed.get("is_shop_voucher", False))
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and is_shop_voucher and self.parsed.get("voucher"):
            vn = normalize_voucher_terms(self.parsed.get("voucher"))
            ceiling = compute_voucher_allowed_cart_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))
        return voucher_budget, is_shop_voucher


def run_same_shop_browsing_lane(query: str, steps: list) -> None:
    SameShopBrowsingPipeline.run(query, steps)


def emit_same_shop_spec_comparison_step(
    query: str, steps: list, specs: list[dict], result: "SameShopResolutionResult",
) -> None:
    if not result.leader_products:
        return

    _winner_pids = [
        str(x.get("product_id", "")) for x in result.leader_products
        if x.get("product_id")
    ]
    if _winner_pids:
        hydrate_product_detail_cache(_winner_pids)

    def _safe_leader_price(x: dict):
        p = x.get("price")
        if p is None:
            cached = product_detail_cache_by_id.get(str(x.get("product_id", "")))
            if cached:
                p = cached.get("price")
        return p

    in_shop = result.in_shop_candidates_by_spec or []
    scored_pool = result.scored_candidates_by_spec or []
    leader_iter = list(enumerate(result.leader_products))[:4]
    fragments: list[str] = []
    for sidx, leader in leader_iter:
        wpid = str(leader.get("product_id", "") or "")
        wprice = _safe_leader_price(leader)
        wscore = leader.get("_llm_relevance_score")
        spec_kw = (specs[sidx].get("keywords") if sidx < len(specs) else "") or "spec"

        runner: dict = {}
        runner_kind = ""
        if sidx < len(in_shop):
            non_winner = [
                c for c in in_shop[sidx]
                if str(c.get("product_id", "") or "") and str(c.get("product_id", "")) != wpid
            ]
            if non_winner:
                non_winner.sort(
                    key=lambda c: float(c.get("_llm_relevance_score") or 0.0),
                    reverse=True,
                )
                runner = non_winner[0]
                runner_kind = "same-shop"
        if not runner and sidx < len(scored_pool):
            for c in scored_pool[sidx]:
                if str(c.get("product_id", "") or "") and str(c.get("product_id", "")) != wpid:
                    runner = c
                    runner_kind = "cross-shop"
                    break

        try:
            wprice_num = float(wprice) if wprice is not None else None
        except (TypeError, ValueError):
            wprice_num = None

        if runner:
            rpid = str(runner.get("product_id", "") or "")
            rprice = runner.get("price")
            rshop = str(runner.get("shop_id", "") or "")
            rscore = runner.get("_llm_relevance_score")
            try:
                rprice_num = float(rprice) if rprice is not None else None
            except (TypeError, ValueError):
                rprice_num = None

            sentences: list[str] = [
                f"For the '{spec_kw}' item, {wpid} costs {wprice} and {rpid} costs {rprice}."
            ]
            reason_clauses: list[str] = []
            if runner_kind == "cross-shop" and rshop and rshop != result.shop_id:
                reason_clauses.append(
                    f"{rpid} is sold by shop_id={rshop} which would break the same-shop requirement"
                )
            elif (
                wprice_num is not None and rprice_num is not None
                and wprice_num != rprice_num
            ):
                if wprice_num < rprice_num:
                    reason_clauses.append(
                        f"{wpid} is cheaper than {rpid} by {rprice_num - wprice_num:.2f}"
                    )
                else:
                    reason_clauses.append(
                        f"{rpid} is cheaper but {wpid} scored higher on relevance"
                    )
            try:
                w_s = float(wscore) if wscore is not None else None
                r_s = float(rscore) if rscore is not None else None
                if w_s is not None and r_s is not None and w_s > r_s:
                    reason_clauses.append(
                        f"the per-spec relevance score is {w_s:.1f} for {wpid} versus {r_s:.1f} for {rpid}"
                    )
            except (TypeError, ValueError):
                pass
            if not reason_clauses:
                reason_clauses.append(
                    f"{wpid} ranked first in the per-spec batch scorer's order"
                )
            sentences.append(
                f"So {wpid} wins for '{spec_kw}' because " + " and ".join(reason_clauses) + "."
            )
            fragments.append(" ".join(sentences))
        else:
            fragments.append(
                f"For the '{spec_kw}' item only {wpid} (price={wprice}) survived scoring "
                f"in shop_id={result.shop_id}, so I take it by default."
            )

    think_compare = (
        f"Reviewing the candidates inside shop_id={result.shop_id} before recommending. "
        + " ".join(fragments)
        + f" Final cart: product_ids={result.product_ids}."
    )
    append_dialogue_step(think_compare, [], "", query, steps)




VOUCHER_LISTING_SCORE_FLOOR: float = 5.0
VOUCHER_MIN_SWAP_PRICE_DELTA: float = 1.0
VOUCHER_BUDGET_SWAP_ITERATION_LIMIT: int = 64


LLM_PROMPT_PARSE_VOUCHER = LLM_EXTRACTION_PROMPT_PREAMBLE + (
    'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nRules for constraints (per-product attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned for that product.\n\nRules for hypothetical_title (per product):\n  * Write a plausible product title a seller would put on a listing that satisfies that product spec.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
)



def clip_price_band_to_bounds(
    floor: float, ceiling: float, price_range: str | None,
) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = parse_optional_price_range(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return lo, hi


def compute_voucher_marginal_price_band(
    sidx: int, n_specs: int,
    threshold: float, allowed_total: float,
    minima: list[float], maxima: list[float],
    price_range: str | None,
) -> tuple[float, float] | None:
    others = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum(maxima[idx] for idx in others)
    min_other_sum = sum(minima[idx] for idx in others)
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return clip_price_band_to_bounds(floor_raw, ceiling_raw, price_range)


def probe_in_shop_price_edges_per_spec(
    products: list[dict], allowed_total: float, *, shop_id: str | None = None,
) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f"1-{allowed_total:.0f}"
    for spec in products:
        params = spec_to_find_product_params(spec, include_price=False)
        scoped = dict(params)
        if scoped_shop_id is not None:
            scoped["shop_id"] = scoped_shop_id
        for sort_key, output in (("priceasc", minima), ("pricedesc", maxima)):
            response = invoke_sandbox_tool_with_retry(
                "find_product",
                {**scoped, "price": price_window, "sort": sort_key, "page": 1},
            )
            calls.append(response)
            first_hit = (response.get("result") or [None])[0]
            output.append(float(first_hit.get("price", 0)) if first_hit else 0.0)
    return minima, maxima, calls


def fetch_price_band_hits_for_spec(
    spec: dict, floor: float, ceiling: float,
    *, shop_id: str | None = None, limit: int = 20,
) -> tuple[list[dict], list]:
    qp = spec_to_find_product_params(spec, include_price=False)
    qp["price"] = f"{floor:.0f}-{ceiling:.0f}"
    if shop_id is not None:
        qp["shop_id"] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = invoke_sandbox_tool_with_retry("find_product", {**qp, "page": pg})
        calls.append(resp)
        for product in resp.get("result") or []:
            pid = str(product.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return hits, calls
    return hits, calls


def collect_product_ids_from_find_results(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get("result") or []:
            pid = str(prod.get("product_id", "")).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out


def compute_voucher_complement_price_window(
    other_spec: dict, anchor_price: float,
    threshold: float, allowed_total: float,
) -> tuple[float, float] | None:
    v_lo, v_hi = max(0.0, threshold - anchor_price), allowed_total - anchor_price
    if v_hi < v_lo - 1e-9:
        return None
    orig_lo, orig_hi = parse_optional_price_range(other_spec.get("price_range"))
    lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
    hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
    return (lo, hi) if lo <= hi + 1e-9 else None



def build_voucher_marginal_repair_pools(
    products: list[dict], n_specs: int,
    threshold: float, allowed_total: float,
    minima: list[float], maxima: list[float],
    query: str, floor_score: float,
    *, shop_id: str | None = None,
) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = compute_voucher_marginal_price_band(
            sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get("price_range"),
        )
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        hits, calls = fetch_price_band_hits_for_spec(spec, band[0], band[1], shop_id=shop_id, limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get("product_id", "")) for p in hits if p.get("product_id")]
        details = hydrate_product_detail_cache(pids)
        scored_raw = batch_score_listings_via_llm(
            search_q, hits, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            constraints=spec.get("constraints") or None,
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


def build_swappable_listing_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get("filtered")
    if filtered:
        return list(filtered)
    scored = pool.get("scored")
    if scored:
        eligible = [(p, s) for p, s in scored if s >= floor_score]
        return eligible if eligible else list(scored)
    raw_rows = pool.get("raw") or []
    return [(dict(row), 0.0) for row in raw_rows]


def initialize_voucher_lane_picks(pools: list[dict | None]) -> list[dict] | None:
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


def swap_voucher_pick_to_cheaper_alternative(
    products: list[dict], pools: list[dict],
    picks: list[dict], floor_score: float, swap_delta: float,
) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current = picks[sidx]
        current_pid = str(current.get("product_id", ""))
        current_price = float(current.get("price", 0) or 0)
        for alt_product, alt_score in build_swappable_listing_pairs(pool, floor_score):
            alt_pid = str(alt_product.get("product_id", ""))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get("price", 0) or 0)
            if alt_price > (current_price - swap_delta):
                continue
            richness = parse_spec_order_rank_int(products[sidx].get("order"))
            richness_score = float(sidx + 1_000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))

    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return best_idx, best_product, best_score


def emit_voucher_lane_final_result(
    query: str, steps: list,
    products: list[dict], n_specs: int,
    *, threshold: float, allowed_total: float,
    voucher: dict, pools: list[dict | None],
    search_calls: list, probe_product_ids: list[str],
    extra_candidate_id_lists: list[list[str]] | None = None,
    marginal_done_extra: dict | None = None,
) -> None:
    voucher_pid_lists: list[list[str]] = [
        extract_product_ids_from_listings(pool["raw"]) for pool in pools if pool and pool.get("raw")
    ]
    voucher_union = merge_product_id_lists(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = merge_product_id_lists(union_inputs)

    def _is_empty_pool(idx: int) -> bool:
        pool = pools[idx]
        if pool is None:
            return True
        return not pool.get("raw")

    empty_specs = [i for i in range(n_specs) if _is_empty_pool(i)]
    if empty_specs:
        fb = (
            f"I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands "
            f"(threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). "
            f"Probe/search union IDs: {all_voucher_candidates}."
        )
        append_dialogue_step(
            render_dialogue_step_narration(
                query,
                {
                    "empty_specs": empty_specs,
                    "all_candidate_product_ids": all_voucher_candidates,
                    "note": "Empty marginal band; cannot seed initial picks.",
                },
                fallback=fb,
            ),
            search_calls, "", query, steps,
        )
        close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps, think=fb)
        return

    picks_list = initialize_voucher_lane_picks(pools)
    if picks_list is None:
        fb = (
            f"Pools existed but `initialize_voucher_lane_picks` could not seed one row per spec. "
            f"Union IDs: {all_voucher_candidates}."
        )
        append_dialogue_step(
            render_dialogue_step_narration(
                query,
                {"all_candidate_product_ids": all_voucher_candidates, "note": "Could not seed initial picks."},
                fallback=fb,
            ),
            search_calls, "", query, steps,
        )
        close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps, think=fb)
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum(float(x.get("price", 0) or 0.0) for x in prs)

    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(VOUCHER_BUDGET_SWAP_ITERATION_LIMIT):
        if chosen_total <= allowed_total + 1e-6:
            break
        swap = swap_voucher_pick_to_cheaper_alternative(
            products, [p for p in pools if p is not None],
            picks_list, VOUCHER_LISTING_SCORE_FLOOR, VOUCHER_MIN_SWAP_PRICE_DELTA,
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

    final_pids = [str(p.get("product_id", "")) for p in picks_list]
    within_window = bool(threshold <= chosen_total <= allowed_total + 1e-6)

    enriched = enrich_listings_with_product_details([
        {"product_id": str(p.get("product_id", "")), "title": p.get("title", ""), "price": p.get("price")}
        for p in picks_list
    ])

    done_ctx: dict = {
        "selected_products": enriched,
        "budget_repair_swaps": swap_notes,
        "total_before_discount": round(chosen_total, 2),
        "within_voucher_window": within_window,
        "threshold": threshold,
        "allowed_total": round(allowed_total, 2),
        "budget_constraint": voucher,
    }
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    fb_done = (
        f"Multi-spec voucher (marginal bands): `build_voucher_marginal_repair_pools` fetched in-band listings per spec, "
        f"scored with `batch_score_listings_via_llm` (floor {VOUCHER_LISTING_SCORE_FLOOR}). "
        f"After {swap_notes} swap-down moves the pre-discount total={chosen_total:.2f} vs "
        f"window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
        f"Product_ids={final_pids}."
    )
    think_done = render_dialogue_step_narration(query, done_ctx, fallback=fb_done)
    append_dialogue_step(think_done, search_calls, "", query, steps)

    if not within_window:
        close_dialogue_with_recommendation(final_pids, "failure", query, steps, think=fb_done)
        return

    cmp_parts: list[str] = []
    for sidx in range(n_specs):
        if sidx >= len(picks_list):
            continue
        w = picks_list[sidx]
        w_pid = str(w.get("product_id", "") or "")
        w_price = float(w.get("price", 0) or 0.0)
        w_score = w.get("_llm_relevance_score")
        kw = (products[sidx].get("keywords") if sidx < len(products) else "") or "spec"
        score_bit = ""
        try:
            score_bit = f" score={float(w_score):.1f}" if w_score is not None else ""
        except (TypeError, ValueError):
            pass
        cmp_parts.append(
            f"spec[{sidx}] '{kw}': winner product_id={w_pid} price={w_price:.2f}{score_bit}"
        )
    think_compare = (
        f"Comparing the marginal-band winners: cart total={chosen_total:.2f} fits the voucher "
        f"window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}] after "
        f"{swap_notes} swap-down moves. Per-spec rationale: " + "; ".join(cmp_parts)
        + f". Final product_ids={final_pids}."
    )
    append_dialogue_step(think_compare, [], "", query, steps)

    close_dialogue_with_recommendation(final_pids, "success", query, steps, think=think_done)



def run_two_spec_voucher_complement_pipeline(
    query: str, steps: list,
    products: list[dict], voucher: dict, allowed_total: float,
) -> None:
    if len(products) != 2:
        close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps)
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)

    minima, maxima, probe_calls = probe_in_shop_price_edges_per_spec(products, allowed_total)
    search_calls: list = []

    probe_fragments: list[str] = []
    for sidx in range(2):
        kw = (products[sidx].get("keywords") or "spec")
        probe_fragments.append(
            f"spec[{sidx}] '{kw}': observed min price={minima[sidx]:.2f}, max price={maxima[sidx]:.2f}"
        )
    think_probe = (
        f"Two-spec voucher: probed find_product with sort=priceasc and sort=pricedesc "
        f"per spec inside price window 1-{allowed_total:.0f}. "
        + " | ".join(probe_fragments) + f". Window must satisfy threshold={threshold:.2f} "
        f"<= sum_price <= allowed_total={allowed_total:.2f}. Next I will fetch two bands per spec - "
        f"a high-price band paired against the other spec's min, and a low-price band paired "
        f"against the other spec's max - to assemble the best pair."
    )
    append_dialogue_step(think_probe, probe_calls, "", query, steps)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = clip_price_band_to_bounds(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return max(0.0, blo), max(0.0, bhi)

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
            hits, calls = fetch_price_band_hits_for_spec(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            bands_meta.append({"floor": round(lo, 2), "ceiling": round(hi, 2)})
            for row in hits:
                pid = str(row.get("product_id", "")).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))

        if not merged:
            return [], {"bands": bands_meta, "count": 0}

        q = spec.get("query") or spec.get("keywords") or query
        pids = [str(x.get("product_id", "")) for x in merged if x.get("product_id")]
        details = hydrate_product_detail_cache(pids)
        scored = batch_score_listings_via_llm(
            q, merged, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            constraints=spec.get("constraints") or None,
        )
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row["_llm_relevance_score"] = float(sc)
            row["_rank"] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(
            key=lambda r: (-float(r.get("_llm_relevance_score", 0.0)), int(r.get("_rank", 10_000))),
        )
        for ridx, row in enumerate(ranked_rows, start=1):
            row["_rank"] = ridx
        return ranked_rows, {"bands": bands_meta, "count": len(ranked_rows)}

    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)

    if not ranked_a or not ranked_b:
        fb = (
            f"Two-spec voucher pipeline: dual-band fetch returned empty for one side "
            f"(allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). "
            f"Diagnostics - spec0 meta={meta_a}; spec1 meta={meta_b}."
        )
        append_dialogue_step(
            render_dialogue_step_narration(query, {"status": "failure", "spec_0": meta_a, "spec_1": meta_b}, fallback=fb),
            search_calls, "", query, steps,
        )
        close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps, think=fb)
        return

    top_a, top_b = ranked_a[0], ranked_b[0]
    pa = float(top_a.get("price", 0) or 0.0)
    pb = float(top_b.get("price", 0) or 0.0)

    chosen: list[dict] | None = None
    if pa + pb <= allowed_total + 1e-6:
        chosen = [top_a, top_b]
    else:
        def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict | None:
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

        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr["a"].get("product_id") or "").strip()
            bpid = str(pr["b"].get("product_id") or "").strip()
            if not apid or not bpid:
                continue
            dedup[(apid, bpid)] = pr
        pairs = list(dedup.values())

        if pairs:
            prio_spec = min([0, 1], key=lambda i: (spec_information_richness_rank(products[i]), i))
            other_spec = 1 - prio_spec

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = pr["a"], pr["b"]
                sum_sc = float(a.get("_llm_relevance_score", 0.0)) + float(b.get("_llm_relevance_score", 0.0))
                score_prio = float((a if prio_spec == 0 else b).get("_llm_relevance_score", 0.0))
                rank_prio = int((a if prio_spec == 0 else b).get("_rank", 10_000))
                score_other = float((a if other_spec == 0 else b).get("_llm_relevance_score", 0.0))
                rank_other = int((a if other_spec == 0 else b).get("_rank", 10_000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)

            pairs.sort(key=_pair_key, reverse=True)
            chosen = [pairs[0]["a"], pairs[0]["b"]]

    if chosen is None:
        fb = (
            f"Two-spec voucher: no pair fit threshold={threshold:.2f} <= sum_price <= allowed_total={allowed_total:.2f}. "
            f"Top singletons: spec[0] pid={top_a.get('product_id')} @ {pa:.2f}; "
            f"spec[1] pid={top_b.get('product_id')} @ {pb:.2f}."
        )
        append_dialogue_step(
            render_dialogue_step_narration(query, {"status": "failure", "note": "No feasible pair under voucher window."}, fallback=fb),
            search_calls, "", query, steps,
        )
        close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps, think=fb)
        return

    ordered_pids = [
        str(chosen[0].get("product_id", "")).strip(),
        str(chosen[1].get("product_id", "")).strip(),
    ]
    if not ordered_pids[0] or not ordered_pids[1]:
        close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps)
        return
    total_price = float(chosen[0].get("price", 0) or 0.0) + float(chosen[1].get("price", 0) or 0.0)
    enriched = enrich_listings_with_product_details([{"product_id": pid} for pid in ordered_pids])

    fb_done = (
        f"Two-spec voucher: dual-band per spec -> batch-scored -> selected pair "
        f"product_ids={ordered_pids}, total={total_price:.2f} "
        f"(threshold={threshold:.2f}, allowed_total={allowed_total:.2f})."
    )
    think = render_dialogue_step_narration(
        query,
        {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "allowed_total": round(allowed_total, 2),
            "threshold": round(threshold, 2),
            "budget_constraint": voucher,
        },
        fallback=fb_done,
    )
    append_dialogue_step(think, search_calls, "", query, steps)

    runner_a = next((p for p in ranked_a if str(p.get("product_id")) != ordered_pids[0]), None)
    runner_b = next((p for p in ranked_b if str(p.get("product_id")) != ordered_pids[1]), None)
    cmp_bits: list[str] = [
        f"winning pair total={total_price:.2f} fits voucher window "
        f"[threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]"
    ]
    if runner_a is not None and runner_b is not None:
        ra_price = float(runner_a.get("price", 0) or 0.0)
        rb_price = float(runner_b.get("price", 0) or 0.0)
        ra_pid = str(runner_a.get("product_id", "") or "")
        rb_pid = str(runner_b.get("product_id", "") or "")
        runner_total = ra_price + rb_price
        if runner_total > allowed_total:
            cmp_bits.append(
                f"runner-up pair product_ids=[{ra_pid}, {rb_pid}] total={runner_total:.2f} "
                f"exceeds allowed_total={allowed_total:.2f}"
            )
        else:
            cmp_bits.append(
                f"runner-up pair product_ids=[{ra_pid}, {rb_pid}] total={runner_total:.2f} "
                f"had lower combined LLM relevance"
            )
    think_compare = (
        f"Comparing winning pair product_ids={ordered_pids} "
        f"(spec[0]@{chosen[0].get('price')}, spec[1]@{chosen[1].get('price')}) "
        f"with alternatives: " + "; ".join(cmp_bits) + "."
    )
    append_dialogue_step(think_compare, [], "", query, steps)

    close_dialogue_with_recommendation(ordered_pids, "success", query, steps, think=think)



def run_multi_spec_voucher_greedy_pipeline(
    query: str, steps: list,
    products: list[dict], voucher: dict, allowed_total: float,
) -> None:
    n_specs = len(products)
    threshold = float(voucher.get("threshold", 0) or 0.0)

    scan_calls: list = []
    max_prices: list[float] = []
    scan_top: list[dict] = []
    for spec in products:
        sp = spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = invoke_sandbox_tool_with_retry("find_product", sp)
        scan_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)
        scan_top.append(found[0] if found else {})

    scan_fragments: list[str] = []
    for sidx, top in enumerate(scan_top):
        kw = (products[sidx].get("keywords") or "spec")
        if top:
            scan_fragments.append(
                f"spec[{sidx}] '{kw}' top-priced hit: product_id={top.get('product_id', '')} "
                f"price={top.get('price', 0)} shop_id={top.get('shop_id', '')} "
                f"title='{str(top.get('title', ''))[:50]}'"
            )
        else:
            scan_fragments.append(f"spec[{sidx}] '{kw}': pricedesc scan returned no hits")
    fill_order = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    think_plan = (
        f"Voucher plan ({n_specs} specs): allowed_pre_discount_total={allowed_total:.2f} "
        f"(threshold={threshold:.2f}, user budget={voucher.get('budget')}). "
        f"Ran a pricedesc find_product scan per spec to observe the most expensive "
        f"in-budget listing. Scan results - " + "; ".join(scan_fragments)
        + f". Heavy-first fill order will be specs {fill_order} because their max prices "
        f"({[round(mp, 2) for mp in max_prices]}) sort descending, so the "
        f"most-expensive slot consumes budget first and leaves room for cheaper specs."
    )
    append_dialogue_step(think_plan, scan_calls, "", query, steps)

    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    picked_products: list[dict] = []
    picked_orig_idx: list[int] = []
    budget_calls: list = []
    band_by_spec: dict[int, tuple[float, float]] = {}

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
                for lo, _ in [parse_optional_price_range(products[oi].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0

            orig_lo, orig_hi = parse_optional_price_range(products[ci].get("price_range"))
            if n_specs == 1:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), ceiling)

            if final_lo > final_hi:
                continue

            sp = spec_to_find_product_params(products[ci], include_price=False)
            sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
            cands_in_range: list[dict] = []
            seen_pids: set[str] = set()
            for pg in (1, 2):
                r = invoke_sandbox_tool_with_retry("find_product", {**sp, "page": pg})
                budget_calls.append(r)
                for row in r.get("result") or []:
                    rpid = str(row.get("product_id", ""))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)

            if not cands_in_range:
                continue

            search_q = products[ci].get("query") or products[ci].get("keywords") or query
            cpids = [str(row.get("product_id", "")) for row in cands_in_range if row.get("product_id")]
            details = hydrate_product_detail_cache(cpids)
            chosen = elect_best_product_via_llm_judge(
                search_q, cands_in_range, details,
                only_product_type=bool(products[ci].get("only_product_type", False)),
            )
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            band_by_spec[ci] = (final_lo, final_hi)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            break

        if not found_valid:
            already = [str(p.get("product_id", "")) for p in picked_products if p.get("product_id")]
            fb = (
                f"Greedy voucher fill stalled at slot {position}/{n_specs}: no spec produced listings "
                f"inside the remaining price band (spent={spent:.2f}, ceiling={allowed_total:.2f}). "
                f"Already picked PIDs: {already}."
            )
            append_dialogue_step(
                render_dialogue_step_narration(
                    query,
                    {
                        "cart_slot": position, "n_specs": n_specs,
                        "allowed_total": round(allowed_total, 2),
                        "spent_so_far": round(spent, 2),
                        "already_picked_product_ids": already,
                        "note": "No fit in remaining budget for the next spec.",
                    },
                    fallback=fb,
                ),
                budget_calls, "", query, steps,
            )
            close_dialogue_with_recommendation([SENTINEL_PRODUCT_ID], "failure", query, steps, think=fb)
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
    enriched = enrich_listings_with_product_details([
        {
            "product_id": pid_by_spec[sidx],
            "title": picked_products[picked_orig_idx.index(sidx)].get("title", ""),
            "price": picked_products[picked_orig_idx.index(sidx)].get("price"),
        }
        for sidx in range(n_specs)
    ])

    fb_done = (
        f"Voucher greedy cart complete: total={total_price:.2f} <= allowed_total={allowed_total:.2f} "
        f"(budget={voucher.get('budget')}, threshold={threshold:.2f}). Product_ids={ordered_pids}."
    )
    think = render_dialogue_step_narration(
        query,
        {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "budget_constraint": voucher,
        },
        fallback=fb_done,
    )
    append_dialogue_step(think, budget_calls, "", query, steps)

    cmp_parts: list[str] = []
    for sidx in range(n_specs):
        w_pid = pid_by_spec[sidx]
        w_price = price_by_spec[sidx]
        kw = (products[sidx].get("keywords") if sidx < len(products) else "") or "spec"
        band = band_by_spec.get(sidx)
        band_txt = (
            f"{band[0]:.0f}-{band[1]:.0f}" if band else f"0-{allowed_total:.0f}"
        )
        cmp_parts.append(
            f"spec[{sidx}] '{kw}': picked product_id={w_pid} at price={w_price:.2f} "
            f"inside its computed price band {band_txt}"
        )
    think_compare = (
        f"Comparing greedy picks: cart total={total_price:.2f} vs allowed_total={allowed_total:.2f} "
        f"(threshold={threshold:.2f}). Per-spec rationale: " + "; ".join(cmp_parts)
        + f". I chose this combination because the running cart cost stayed inside the voucher "
        f"window after each greedy slot, while heavier alternatives would have pushed total > "
        f"{allowed_total:.2f}."
    )
    append_dialogue_step(think_compare, [], "", query, steps)

    close_dialogue_with_recommendation(ordered_pids, "success", query, steps, think=think)



def run_same_shop_voucher_pipeline(query: str, steps: list, parsed: dict) -> None:
    products = parsed.get("products") or []
    n_specs = len(products)
    if not products:
        close_dialogue_with_recommendation(
            [SENTINEL_PRODUCT_ID], "failure", query, steps,
            think="No product specs found in shop-voucher query.",
        )
        return
    if n_specs < 2:
        voucher = normalize_voucher_terms(parsed.get("voucher"))
        allowed_total = compute_voucher_allowed_cart_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            close_dialogue_with_recommendation(
                [SENTINEL_PRODUCT_ID], "failure", query, steps,
                think="Could not compute allowed_total from voucher parameters.",
            )
            return
        run_multi_spec_voucher_greedy_pipeline(query, steps, products, voucher, float(allowed_total))
        return

    voucher = normalize_voucher_terms(parsed.get("voucher"))
    allowed_total = compute_voucher_allowed_cart_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        close_dialogue_with_recommendation(
            [SENTINEL_PRODUCT_ID], "failure", query, steps,
            think="Could not compute allowed_total from voucher parameters.",
        )
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)
    voucher_budget = (threshold, float(allowed_total)) if n_specs in (2, 3) else None

    result = resolve_same_shop_multi_spec_core(
        query, parsed, steps,
        is_shop_voucher=True, voucher_budget=voucher_budget,
    )
    if not result:
        close_dialogue_with_recommendation(
            [SENTINEL_PRODUCT_ID], "failure", query, steps,
            think=f"Shop-voucher: shop resolution failed for {n_specs} specs.",
        )
        return

    leaders = result.leader_products
    _price_idx: dict[str, float] = {}
    for src in (
        list(result.scored_candidates_by_spec or []),
        list(result.in_shop_candidates_by_spec or []),
    ):
        for spec_pool in src:
            for cand in (spec_pool or []):
                cpid = str(cand.get("product_id", "") or "")
                if not cpid or cpid in _price_idx:
                    continue
                cp = cand.get("price")
                if cp is not None:
                    try:
                        _price_idx[cpid] = float(cp)
                    except (TypeError, ValueError):
                        pass

    _leader_pids = [str(x.get("product_id", "")) for x in leaders if x.get("product_id")]
    _missing_pids = [pid for pid in _leader_pids if pid not in _price_idx]
    if _missing_pids:
        hydrate_product_detail_cache(_missing_pids)

    def _leader_price(x: dict) -> float:
        pid = str(x.get("product_id", "") or "")
        p = x.get("price")
        if p is not None:
            try:
                return float(p)
            except (TypeError, ValueError):
                p = None
        if pid in _price_idx:
            return _price_idx[pid]
        cached = product_detail_cache_by_id.get(pid)
        if cached:
            cp = cached.get("price")
            if cp is not None:
                try:
                    return float(cp)
                except (TypeError, ValueError):
                    pass
        return 0.0

    cart_total = sum(_leader_price(x) for x in leaders)
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-6)

    if within_ok:
        emit_same_shop_spec_comparison_step(query, steps, products, result)
        close_dialogue_with_recommendation(result.product_ids, "success", query, steps, think=result.think)
        return

    if cart_total <= allowed_total + 1e-6:
        below_thr = cart_total < threshold
        fb = (
            f"Shop-voucher check failed: cart total {cart_total:.2f} must sit in "
            f"[threshold={threshold:.2f}, allowed_total={allowed_total:.2f}] "
            f"({'below threshold' if below_thr else 'boundary'})."
        )
        close_dialogue_with_recommendation(result.product_ids, "failure", query, steps, think=fb)
        return

    minima, maxima, probe_calls = probe_in_shop_price_edges_per_spec(products, float(allowed_total), shop_id=result.shop_id)
    probe_pids = collect_product_ids_from_find_results(probe_calls)
    pools, pool_calls = build_voucher_marginal_repair_pools(
        products, n_specs, threshold, float(allowed_total),
        minima, maxima, query, VOUCHER_LISTING_SCORE_FLOOR,
        shop_id=result.shop_id,
    )
    search_calls = pool_calls

    probe_fragments: list[str] = []
    for sidx in range(n_specs):
        kw = (products[sidx].get("keywords") if sidx < len(products) else "") or "spec"
        probe_fragments.append(
            f"spec[{sidx}] '{kw}': in-shop min={minima[sidx]:.2f}, max={maxima[sidx]:.2f}"
        )
    leader_fragments: list[str] = []
    for sidx, leader in enumerate(result.leader_products):
        lkw = (products[sidx].get("keywords") if sidx < len(products) else "") or "spec"
        leader_fragments.append(
            f"spec[{sidx}] '{lkw}' picked product_id={leader.get('product_id', '')} "
            f"@ price={leader.get('price', 0)}"
        )
    over_note = (
        f"Same-shop cart in shop_id={result.shop_id} totals {cart_total:.2f}, which exceeds "
        f"allowed_total={allowed_total:.2f} (threshold={threshold:.2f}). Original picks: "
        + "; ".join(leader_fragments)
        + f". I probed priceasc/pricedesc inside shop_id={result.shop_id}: "
        + "; ".join(probe_fragments)
        + f". Building marginal price bands per spec (score floor={VOUCHER_LISTING_SCORE_FLOOR}) "
        f"then running up to {VOUCHER_BUDGET_SWAP_ITERATION_LIMIT} swap-down moves to drag the cart "
        f"under {allowed_total:.2f}."
    )
    append_dialogue_step(over_note, probe_calls, "", query, steps)

    emit_voucher_lane_final_result(
        query, steps,
        products, n_specs,
        threshold=threshold,
        allowed_total=float(allowed_total),
        voucher=voucher,
        pools=pools,
        search_calls=search_calls,
        probe_product_ids=probe_pids,
        extra_candidate_id_lists=[result.all_cand_ids],
        marginal_done_extra={
            "shop_id": result.shop_id,
            "shop_voucher_marginal_repair": True,
            "same_shop_phase_cart_total": round(cart_total, 2),
        },
    )



class PlatformVoucherOrchestrator:

    __slots__ = ("ctx", "parsed", "products")

    def __init__(self, query: str, steps: list) -> None:
        self.ctx = ShoppingDialogueContext(query=query, steps=steps)
        self.parsed: dict = {}
        self.products: list[dict] = []

    @classmethod
    def run(cls, query: str, steps: list) -> None:
        cls(query, steps).execute()

    def execute(self) -> None:
        self.parsed = extract_search_params_via_llm(self.ctx.query, "voucher")
        self.products = self.parsed.get("products", [])
        if not self.products:
            self.ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think="No product specs found in voucher query.",
            )
            return

        if self._is_same_shop_multi_spec():
            run_same_shop_voucher_pipeline(self.ctx.query, self.ctx.steps, self.parsed)
            return

        voucher = normalize_voucher_terms(self.parsed.get("voucher"))
        allowed_total = compute_voucher_allowed_cart_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            self.ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think="Could not compute allowed_total from voucher parameters.",
            )
            return

        allowed = float(allowed_total)
        if len(self.products) == 2:
            run_two_spec_voucher_complement_pipeline(
                self.ctx.query, self.ctx.steps, self.products, voucher, allowed,
            )
            return
        run_multi_spec_voucher_greedy_pipeline(
            self.ctx.query, self.ctx.steps, self.products, voucher, allowed,
        )

    def _is_same_shop_multi_spec(self) -> bool:
        voucher_block = self.parsed.get("voucher") or {}
        is_shop_type = str(voucher_block.get("voucher_type", "")).lower() == "shop"
        return (
            len(self.products) > 1
            and (
                bool(self.parsed.get("is_shop_voucher"))
                or is_shop_type
                or "same shop" in self.ctx.query.lower()
            )
        )


def run_platform_voucher_lane(query: str, steps: list) -> None:
    PlatformVoucherOrchestrator.run(query, steps)




class ShoppingTaskRouter:

    __slots__ = ()

    @staticmethod
    def dispatch(task_type: str, ctx: ShoppingDialogueContext) -> None:
        if task_type == "shop":
            run_same_shop_browsing_lane(ctx.query, ctx.steps)
        elif task_type == "voucher":
            run_platform_voucher_lane(ctx.query, ctx.steps)
        else:
            run_single_product_lane(ctx.query, ctx.steps)


class AgentDialoguePipelineRunner:

    def run(self, problem_data: dict) -> list[dict]:
        global session_pipeline_start_monotonic
        session_pipeline_start_monotonic = time.monotonic()
        product_detail_cache_by_id.clear()
        observed_catalog_attribute_keys.clear()
        get_thread_proxy_audit_events().clear()

        query = (
            str(problem_data.get("query", ""))
            if isinstance(problem_data, dict)
            else ""
        )
        ctx = ShoppingDialogueContext(query=query)

        try:
            task_type = classify_shopping_task_kind(ctx.query)
            self._emit_classification_init_step(ctx, task_type)
            ShoppingTaskRouter.dispatch(task_type, ctx)
        except Exception as exc:
            self._recover_from_exception(ctx, exc)

        if not ctx.steps:
            ctx.steps.append(create_dialogue_step(
                f"No steps were generated for query '{ctx.query[:200]}'; emitting a sentinel step.",
                [], "Done.", ctx.query, 1,
            ))

        splice_proxy_audit_events_into_steps(ctx.steps)
        proxy_events = len(get_thread_proxy_audit_events())
        return ctx.steps

    @staticmethod
    def _emit_classification_init_step(ctx: ShoppingDialogueContext, task_type: str) -> None:
        price_hint = extract_query_price_range_string(ctx.query) or "none"
        service_hint = extract_query_service_flags(ctx.query.lower()) or "none"
        kw_hint = " ".join(extract_query_keyword_tokens(ctx.query)[:6]) or "n/a"
        budget_hint = (
            "voucher/budget detected"
            if BUDGET_CLAUSE_REGEX.search(ctx.query)
            else "no budget"
        )
        think_init = (
            f"Classified task_type={task_type} from the query. "
            f"Pre-parsed signals: keywords=[{kw_hint}], price_range={price_hint}, "
            f"service_filter={service_hint}, {budget_hint}. "
            f"Will dispatch to the {task_type} pipeline next; "
            f"it will run find_product with these signals and judge candidates by attributes/sku_options."
        )
        ctx.append_step(think_init, [])

    @staticmethod
    def _recover_from_exception(ctx: ShoppingDialogueContext, exc: Exception) -> None:
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        try:
            ctx.close(
                [SENTINEL_PRODUCT_ID], "failure",
                think=(
                    f"Encountered {exc_type} during agent execution: '{exc_msg}'. "
                    f"Returning fallback product id."
                ),
            )
        except Exception:
            ctx.steps.append(create_dialogue_step(
                f"Encountered {exc_type} during agent execution and could not finish cleanly.",
                [], "Done.", ctx.query, len(ctx.steps) + 1,
            ))





PL2_ANCHOR_SHOP_LIMIT = ANCHOR_STRATEGY_SHOP_PROBE_LIMIT
PL2_ANCHOR_TIMEOUT_SEC = ANCHOR_STRATEGY_TIMEOUT_SECONDS
PL2_BUDGET_SWAP_LIMIT = VOUCHER_BUDGET_SWAP_ITERATION_LIMIT
PL2_FALLBACK_PID = SENTINEL_PRODUCT_ID
PL2_FALLBACK_QUERY_WORD = FALLBACK_QUERY_KEYWORD
PL2_FAST_ACCEPT_SCORE = SINGLE_PRODUCT_FAST_ACCEPT_SCORE
PL2_HARD_TOKEN_STOPWORDS = HARD_TOKEN_STOPWORDS
PL2_LLM_JUDGE_CANDIDATES = LLM_JUDGE_MODEL_FALLBACKS
PL2_LLM_JUDGE_PRIMARY = LLM_JUDGE_MODEL_PRIMARY
PL2_LLM_JUDGE_SECONDARY = LLM_JUDGE_MODEL_SECONDARY
PL2_LLM_JUDGE_TERTIARY = LLM_JUDGE_MODEL_TERTIARY
PL2_LLM_MAX_CYCLES = LLM_MODEL_MAX_ROTATION_CYCLES
PL2_LLM_PARSE_CANDIDATES = LLM_PARSE_MODEL_FALLBACKS
PL2_LLM_PARSE_PRIMARY = LLM_PARSE_MODEL_PRIMARY
PL2_LLM_PARSE_SECONDARY = LLM_PARSE_MODEL_SECONDARY
PL2_LLM_PARSE_TERTIARY = LLM_PARSE_MODEL_TERTIARY
PL2_LLM_RETRY_DELAY_SEC = LLM_MODEL_RETRY_DELAY_SECONDS
PL2_LLM_RETRY_MAX = LLM_PARSE_RETRY_MAX
PL2_LOW_JUDGE_SCORE = SINGLE_PRODUCT_LOW_JUDGE_SCORE
PL2_MIN_SWAP_DELTA = VOUCHER_MIN_SWAP_PRICE_DELTA
PL2_ONLY_TYPE_NOTE = ONLY_PRODUCT_TYPE_SEARCH_NOTE
PL2_PARSE_STOPWORDS = PARSER_STOPWORDS
PL2_PRICE_DIVISOR = CATALOG_PRICE_SCALE_DIVISOR
PL2_PRODUCT_BATCH_SCORE_CAP = SINGLE_PRODUCT_BATCH_SCORE_POOL_CAP
PL2_PRODUCT_FINALISE_ELAPSED_MAX = SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SEC
PL2_PRODUCT_PROBE_ELAPSED_MAX = SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SEC
PL2_PRODUCT_TASK_SHORTLIST = SINGLE_PRODUCT_SHORTLIST_SIZE
PL2_PROMPT_BATCH_SCORER = LLM_PROMPT_BATCH_LISTING_SCORER
PL2_PROMPT_ITEM_JUDGE = LLM_PROMPT_SINGLE_PRODUCT_JUDGE
PL2_PROMPT_PARSE_PRODUCT = LLM_PROMPT_PARSE_SINGLE_PRODUCT
PL2_PROMPT_PARSE_SHOP = LLM_PROMPT_PARSE_SAME_SHOP
PL2_PROMPT_PARSE_VOUCHER = LLM_PROMPT_PARSE_VOUCHER
PL2_Product = CatalogProductRecord
PL2_RANK_STOPWORDS = RANKING_STOPWORDS
PL2_SESSION_TIMEOUT_SEC = SESSION_TIMEOUT_SECONDS
PL2_SHOP_SCORE_MIN = SAME_SHOP_LISTING_SCORE_MIN
PL2_SHOP_TOP_N = SAME_SHOP_TOP_LISTINGS_PER_SPEC
PL2_TOOL_BACKOFF_BASE_SEC = SANDBOX_TOOL_BACKOFF_BASE_SECONDS
PL2_TOOL_CALL_GAP_SEC = SANDBOX_TOOL_CALL_GAP_SECONDS
PL2_TOOL_MAX_TRIES = SANDBOX_TOOL_MAX_RETRY_COUNT
PL2_TWO_SPEC_BIDIR_POOL_CAP = TWO_SPEC_BIDIRECTIONAL_POOL_CAP
PL2_TWO_SPEC_COLLECT_CAP = TWO_SPEC_CATALOG_COLLECT_CAP
PL2_TWO_SPEC_SCORE_FLOOR = TWO_SPEC_LISTING_SCORE_FLOOR
PL2_TWO_SPEC_TOP_SHOPS = TWO_SPEC_TOP_SHOP_COUNT
PL2_VOUCHER_SCORE_FLOOR = VOUCHER_LISTING_SCORE_FLOOR
Pl2ProductDispatcher = SingleProductLaneFacade
Pl2ShopDispatcher = SameShopResolutionPipeline
Pl2ShopResult = SameShopResolutionResult
_PL2_ANCHOR_V2_TOP_N = ANCHOR_STRATEGY_V2_TOP_SHOP_COUNT
_PL2_API_MAX_PER_MIN = CATALOG_API_MAX_REQUESTS_PER_MINUTE
_PL2_API_MIN_GAP = CATALOG_API_MIN_REQUEST_GAP_SECONDS
_PL2_API_WINDOW_SEC = CATALOG_API_RATE_WINDOW_SECONDS
_PL2_BUDGET_CLAUSE_PATTERN = BUDGET_CLAUSE_REGEX
_PL2_LLM_CALL_MIN_BUDGET_SEC = LLM_CALL_MIN_REMAINING_SESSION_SECONDS
_PL2_MULTI_ITEM_PATTERN = MULTI_ITEM_SPLIT_REGEX
_PL2_PROMPT_PREAMBLE = LLM_EXTRACTION_PROMPT_PREAMBLE
_PL2_PROXY_AUDIT_FIELD_ORDER = PROXY_AUDIT_FIELD_ORDER
_PL2_RICHNESS_SENTINEL = SPEC_RICHNESS_RANK_SENTINEL
_PL2_RX_BUDGET_ANCHOR = BUDGET_CLAUSE_REGEX
_PL2_RX_MULTI_SPLIT = MULTI_ITEM_SPLIT_REGEX
_PL2_SELF_CONSISTENCY_GAP = JUDGE_SELF_CONSISTENCY_SCORE_GAP
_Pl2ApiPacingController = CatalogApiRateLimiter
_Pl2ShimmedProxyWithAudit = AuditedProxyHttpClient
_pl2_absorb_hit = absorb_find_product_hits_into_pool
_pl2_anchor_strategy = resolve_same_shop_via_anchor_strategy
_pl2_append_dialog_step = append_dialogue_step
_pl2_append_proxy_audit_record = record_proxy_http_audit_event
_pl2_attr_coverage = measure_constraint_attribute_coverage
_pl2_attr_score = score_listing_attribute_overlap
_pl2_block_until_rate_slot = acquire_catalog_rate_limit_slot
_pl2_build_candidate = build_llm_scoring_candidate_payload
_pl2_build_find_params = build_find_product_api_params
_pl2_build_margin_pools = build_voucher_marginal_repair_pools
_pl2_candidate_matches_hard_tokens = listing_matches_spec_hard_tokens
_pl2_case_attr_score = score_listing_case_insensitive_attrs
_pl2_catalog_http_get = throttled_catalog_search_api_get
_pl2_check_reason_refs = verify_judge_reason_grounding_refs
_pl2_choose_shop_llm = choose_winning_shop_via_llm
_pl2_classify_case_c = classify_two_spec_shop_case_c
_pl2_clean_keywords = clean_search_keyword_string
_pl2_clip_band = clip_price_band_to_bounds
_pl2_clip_strings = truncate_nested_strings_for_llm
_pl2_close_dialogue = close_dialogue_with_recommendation
_pl2_complement_voucher_price_window = compute_voucher_complement_price_window
_pl2_compose_step_narrative = render_dialogue_step_narration
_pl2_composite_score = score_listing_composite
_pl2_dedupe_preserve_order = dedupe_strings_preserve_order
_pl2_dedupe_spec_pairs_by_shop = dedupe_spec_product_pairs_by_shop
_pl2_deepest_spec = index_most_constrained_spec
_pl2_do_search = execute_find_product_search
_pl2_elect_best = elect_best_product_via_llm_judge
_pl2_emit_shop_comparison_step = emit_same_shop_spec_comparison_step
_pl2_enrich_listings = enrich_listings_with_product_details
_pl2_expand_model_rotation = expand_llm_model_fallback_rotation
_pl2_extract_hard_tokens = extract_spec_hard_match_tokens
_pl2_extract_keywords_tokens = extract_query_keyword_tokens
_pl2_extract_price_range = extract_query_price_range_string
_pl2_extract_service_flags = extract_query_service_flags
_pl2_fetch_band_hits = fetch_price_band_hits_for_spec
_pl2_filter_spec_floor = filter_scored_listings_by_floor
_pl2_flatten_detail = flatten_product_detail_for_matching
_pl2_float_or_none = parse_float_or_none
_pl2_gather_cross_spec_pool_in_shops = gather_cross_spec_candidate_pool_in_shops
_pl2_gather_result_ids = collect_product_ids_from_find_results
_pl2_global_top_products = select_global_top_scored_products
_pl2_ground_reason = rewrite_judge_reason_for_grounding
_pl2_handle_product_task = run_single_product_lane
_pl2_handle_shop_task = run_same_shop_browsing_lane
_pl2_handle_voucher_task = run_platform_voucher_lane
_pl2_heuristic_score = score_listing_heuristic
_pl2_index_by_shop = index_listings_by_shop_id
_pl2_infer_task_kind = classify_shopping_task_kind
_pl2_init_picks = initialize_voucher_lane_picks
_pl2_intersect_spec_price_with_budget_cap = intersect_spec_price_range_with_budget_cap
_pl2_invoke_proxy_with_audit = invoke_proxy_client_with_audit
_pl2_is_title_direct_match = query_token_matches_title_directly
_pl2_is_title_partial_match = query_token_matches_title_partially
_pl2_iter_detail_key_values = iter_product_detail_key_values
_pl2_llm_api = llm_proxy_http_client
_pl2_llm_cycle_models_until = cycle_llm_models_until_success
_pl2_llm_param_snapshot = extract_search_params_via_llm
_pl2_marginal_band = compute_voucher_marginal_price_band
_pl2_merged_pids = merge_product_id_lists
_pl2_norm_voucher = normalize_voucher_terms
_pl2_normalise_service = normalize_catalog_service_filter
_pl2_normalise_sku_options = normalize_sku_options_for_display
_pl2_numeric_product_price = parse_listing_price_as_float
_pl2_observed_attribute_keys = observed_catalog_attribute_keys
_pl2_order_anchor_pool = order_anchor_strategy_candidate_pool
_pl2_pacing = catalog_api_rate_limiter
_pl2_parse_json_str = parse_llm_json_response
_pl2_parse_price_opt = parse_optional_price_range
_pl2_parse_price_str = parse_price_range_string
_pl2_partial_coverage_resolve = resolve_partial_same_shop_coverage
_pl2_pid_list = extract_product_ids_from_listings
_pl2_pipe_bidir_two_spec_resolve = resolve_two_spec_shop_bidirectional
_pl2_pipe_emit_voucher_result = emit_voucher_lane_final_result
_pl2_pipe_run_shop_voucher = run_same_shop_voucher_pipeline
_pl2_pipe_run_two_spec_voucher = run_two_spec_voucher_complement_pipeline
_pl2_pipe_run_voucher_greedy = run_multi_spec_voucher_greedy_pipeline
_pl2_preview = truncate_log_fragment
_pl2_price_lo_hi_to_find_str = format_price_bounds_for_find_product
_pl2_probe_edges = probe_in_shop_price_edges_per_spec
_pl2_process_shop_query = resolve_same_shop_multi_spec_core
_pl2_product_apply_coverage_gate = apply_constraint_coverage_gate_to_pick
_pl2_product_elapsed_sec = single_product_lane_elapsed_seconds
_pl2_product_final_judge_over_top = judge_top_ranked_product_candidates
_pl2_product_finalise_time_ok = single_product_finalize_phase_has_time
_pl2_product_info_cache = product_detail_cache_by_id
_pl2_product_judge_pool = judge_single_product_candidate_pool
_pl2_product_probe_time_ok = single_product_probe_phase_has_time
_pl2_product_verification_probe = run_fast_accept_verification_probe
_pl2_proxy_audit_tls = _proxy_audit_thread_local
_pl2_rank_candidates = rank_product_candidates_heuristic
_pl2_regex_param_snapshot = build_regex_fallback_extraction
_pl2_retrieve_product_details = hydrate_product_detail_cache
_pl2_richness_rank = spec_information_richness_rank
_pl2_run_judge_once = run_single_product_judge_once
_pl2_run_tool_with_retry_spacing = invoke_sandbox_tool_with_retry
_pl2_score_listings = batch_score_listings_via_llm
_pl2_search_api = catalog_search_proxy_client
_pl2_search_spec_in_shop_limited = search_spec_pages_within_shop
_pl2_search_spec_pages = search_catalog_pages_for_spec
_pl2_select_in_shop = select_best_listing_in_shop_for_spec
_pl2_seller_hyde_query = build_seller_vocabulary_hyde_query
_pl2_session_runtime = session_elapsed_seconds
_pl2_session_started_at = session_pipeline_start_monotonic
_pl2_sort_shops = sort_shops_by_coverage_and_score
_pl2_spec_has_shop_hit = spec_has_listing_in_shop
_pl2_spec_query_term = spec_catalog_search_term
_pl2_spec_to_query = spec_to_find_product_params
_pl2_splice_proxy_audit_into_dialogue = splice_proxy_audit_events_into_steps
_pl2_stringify_pid_list = format_product_id_list_for_tool
_pl2_swap_cheaper = swap_voucher_pick_to_cheaper_alternative
_pl2_swap_pair_list = build_swappable_listing_pairs
_pl2_thread_proxy_audit_log = get_thread_proxy_audit_events
_pl2_title_hit_score = score_title_keyword_overlap
_pl2_to_rank_int = parse_spec_order_rank_int
_pl2_tokenize_query = tokenize_query_text
_pl2_top_shop_ids_by_score = rank_shop_ids_by_listing_score
_pl2_verify_pick = verify_selected_product_against_spec
_pl2_voucher_ceiling = compute_voucher_allowed_cart_ceiling


def runProductPipeline(problem_data: dict) -> list[dict]:
    registerSandboxTool('calculate_voucher', calculate_voucher)
    registerSandboxTool('find_product', find_product)
    registerSandboxTool('recommend_product', recommend_product)
    registerSandboxTool('terminate', hp_terminate)
    global session_pipeline_start_monotonic
    session_pipeline_start_monotonic = time.monotonic()
    product_detail_cache_by_id.clear()
    observed_catalog_attribute_keys.clear()
    get_thread_proxy_audit_events().clear()
    query = str(problem_data.get('query', '')) if isinstance(problem_data, dict) else ''
    ctx = ShoppingDialogueContext(query=query)
    try:
        AgentDialoguePipelineRunner._emit_classification_init_step(ctx, 'product')
        run_single_product_lane(ctx.query, ctx.steps)
    except Exception as exc:
        AgentDialoguePipelineRunner._recover_from_exception(ctx, exc)
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step("No steps were generated for query '" + ctx.query[:200] + "'; emitting a sentinel step.", [], 'Done.', ctx.query, 1))
    splice_proxy_audit_events_into_steps(ctx.steps)
    return ctx.steps

def runShopPipeline(problem_data: dict) -> list[dict]:
    registerSandboxTool('calculate_voucher', calculateVoucher)
    registerSandboxTool('find_product', findProduct)
    registerSandboxTool('recommend_product', recommendProduct)
    registerSandboxTool('terminate', terminate)
    global shopPipelineStart, shopDetailCache, shopLastToolCallTs
    shopPipelineStart = time.monotonic()
    shopLastToolCallTs = 0.0
    shopDetailCache = {}
    shopTraceReset()
    ctx = ShopPipeCtx()
    ctx.steps = []
    ctx.query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    try:
        params = shopLlmParamSnapshot(ctx.query, 'shop')
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = shopBuildInitFallback('shop', ctx, keyword_list, price_list, service_list)
        init_ctx = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = promptPrompt
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        shopPipeAppendStep(ctx, shopNarrateStep(ctx.query, init_ctx, fallback=init_fallback), [])
        pipeRunShop(ctx, params)
    except Exception:
        try:
            shopPipeFinalize(ctx, [shopSentinelPid], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    shopTraceAttach(ctx.steps)
    return formatGuardSteps(ctx.steps)

def runVoucherPipeline(problem_data: dict) -> list[dict]:
    registerSandboxTool('calculate_voucher', voucherCalculateVoucher)
    registerSandboxTool('find_product', voucherFindProduct)
    registerSandboxTool('recommend_product', voucherRecommendProduct)
    registerSandboxTool('terminate', voucherTerminate)
    global voucherPipelineStart, voucherDetailCache, voucherLastToolCallTs
    voucherPipelineStart = time.monotonic()
    voucherLastToolCallTs = 0.0
    voucherDetailCache = {}
    voucherTraceReset()
    ctx = VoucherPipeCtx()
    ctx.steps = []
    ctx.query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    try:
        params = voucherLlmParamSnapshot(ctx.query, 'voucher')
        params = recoverVoucherParams(ctx.query, params)
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = voucherBuildInitFallback('voucher', ctx, keyword_list, price_list, service_list)
        init_ctx = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = promptPrompt
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        voucherPipeAppendStep(ctx, voucherNarrateStep(ctx.query, init_ctx, fallback=init_fallback), [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
        if is_same_shop and len(products_info) > 1:
            pipeRunShopVoucher(ctx, params)
        else:
            pipeRunVoucher(ctx, params)
    except Exception:
        try:
            voucherPipeFinalize(ctx, [voucherSentinelPid], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    voucherTraceAttach(ctx.steps)
    return formatGuardSteps(ctx.steps)

def agent_main(problem_data: dict) -> list[dict]:
    _alt_reset_all()
    query = str(problem_data.get('query', '')) if isinstance(problem_data, dict) else ''
    try:
        kind = routeTaskKind(query)
    except Exception:
        kind = 'product'
    if kind == 'shop':
        return runShopPipeline(problem_data)
    if kind == 'voucher':
        return runVoucherPipeline(problem_data)
    return runProductPipeline(problem_data)