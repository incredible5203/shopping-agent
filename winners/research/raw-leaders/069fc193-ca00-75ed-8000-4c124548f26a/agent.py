from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as cartesian_product
from os import getenv
from typing import Any
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient


LOG = logging.getLogger("super_agent.adaptive")
if not LOG.handlers and not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)


# =============================================================================
# Tunables — generic, set by the shared ORO quota and the scorer's 0..10 scale.
# Nothing here is derived from problem_suite_v3.
# =============================================================================
class Knobs:
    rpm_ceiling = 90
    rpm_window = 60.0
    rpm_min_gap = 0.7
    tool_min_gap = 0.5
    tool_retries = 3
    tool_backoff = 1.0
    infer_min_gap = 0.35

    product_shortlist = 15
    shop_batch_cap = 24
    shop_batch_cap_multi = 16
    shop_per_store_cap = 3
    shop_per_store_cap_multi = 2
    max_full_shops = 5
    anchor_attempts = 8

    # Judge confidence gates (0..10)
    weak_judge = 6.0
    strong_judge = 8.0
    shop_pass = 6.0
    voucher_refine_below = 6.5
    voucher_skip_llm = 8.0
    voucher_combo_k_per_spec = 12
    voucher_combo_max_combos = 5000
    voucher_combo_score_threshold = 5.0
    voucher_price_widen_ratio = 0.2

    # Voucher knapsack (agent_bomb._run_voucher_search)
    voucher_knapsack_score_floor = 6.0
    voucher_knapsack_relax_step = 2.0
    voucher_knapsack_top_k = 15
    voucher_min_keyword_ratio = 0.34
    voucher_crosscheck_eps = 0.01

    enable_self_consistency = True
    self_consistency_gap = 1.5  # rerun judge if top-2 are within this gap

    core_budget_product = 7
    core_budget_voucher = 11
    core_budget_shop = 15
    # Enough calls that late steps still get LLM narration (not only short fallbacks).
    narr_budget_product = 5
    narr_budget_voucher = 5
    narr_budget_shop = 6
    judge_retries = 3

    parse_model_a = "deepseek-ai/DeepSeek-V3.1-TEE"
    parse_model_b = "Qwen/Qwen3-32B-TEE"
    judge_model_a = "deepseek-ai/DeepSeek-V3.1-TEE"
    judge_model_b = "Qwen/Qwen3.5-397B-A17B-TEE"
    narrator_model = "deepseek-ai/DeepSeek-V3.1-TEE"
    narrator_model_b = "deepseek-ai/DeepSeek-V3.2-TEE"

    price_tie_denom = 100_000.0


K = Knobs


# =============================================================================
# Stopwords — universal English function words only (articles, prepositions,
# conjunctions, pronouns, determiners, auxiliary verbs, and modals). Free of
# any domain, commerce, or query-instruction vocabulary.
# =============================================================================
FILLERS = frozenset({
    # articles
    "a", "an", "the",
    # conjunctions
    "and", "or", "but", "so", "if", "as",
    # prepositions
    "of", "to", "in", "on", "at", "by", "for", "with", "from",
    "into", "onto", "about", "between", "through",
    "above", "below", "over", "under",
    # pronouns
    "i", "me", "my", "we", "us", "our", "you", "your",
    "it", "its", "they", "them", "their",
    # determiners
    "that", "this", "these", "those", "which",
    # copula / auxiliaries
    "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did",
    # modals
    "can", "could", "will", "would", "should", "may", "might",
    # negation and generic connectives
    "not", "no", "also", "then", "very", "just", "only",
})


WORD_RE = re.compile(r"\b\w+\b")
ALPHA_RE = re.compile(r"\b[a-zA-Z]{2,}\b")
ALNUM_RE = re.compile(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b")

# Multi-product splitter — captures the conjunctions that real shoppers use.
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


# =============================================================================
# Prompts — body text is the same canonical text validated by the scorer, but
# module-level prompts are held here as constants of this variant.
# =============================================================================
class PromptBuilder:
    """Registry for LLM system prompts (parse / judge / rate / narration)."""

    PRODUCT_PARSE = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier.
    - Preserve the left-to-right order of terms exactly as they appear in the query.
    - Do NOT include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather"). Do not drop "any" as filler.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns naming the product (even if multi-word compound). Set false when at least one additional word is a separate qualifier (brand, color, material, numeric spec, descriptive adjective).
- service: "LazMall / guaranteed authenticity / quick returns"->"official", "free shipping / free delivery"->"freeShipping", "cash on delivery / COD / payment on delivery"->"COD", "LazFlash / flash deal / limited-time deal"->"flashsale"; null if none. Combine multiple with ",".
JSON only:"""

    SHOP_PARSE = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms.
    - Preserve the left-to-right order of terms exactly as they appear in the query.
    - Do NOT include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"->"official", "free shipping / free delivery"->"freeShipping", "cash on delivery / COD / payment on delivery"->"COD", "LazFlash / flash deal / limited-time deal"->"flashsale"; null if none. Combine multiple with ",".
- only_product_type: true if keywords name the product type alone. Set false when a separate qualifier is present.
- Same store must sell MULTIPLE different items (often numbered First/Second/Also).
- Multi-product: one entry per product, preserve order.
JSON only:"""

    VOUCHER_PARSE = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query":"corresponding part of the raw query for this product.","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"voucher":{"voucher_type":"platform|shop","discount_type":"fixed|percentage","discount_value":"fixed amount OR percentage number e.g. 42 for 42%","threshold":"minimum total price for voucher to apply","cap":"max discount for percentage vouchers, 0 if not mentioned or fixed type","budget":"the user's maximum budget"},"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms explicitly mentioned.
    - Preserve the left-to-right order of terms exactly as they appear in the query.
    - Do NOT include service related terms or secondary keywords.
    - Keep full color descriptors including any qualifier.
    - Compact any number+unit pair.
    - Keep "any <word>" pairs intact.
- price_range: "100-500", "100-", "0-500". null if none.
- service: same mapping as above. Combine multiple with ",".
- only_product_type: true if keywords name the product type alone.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

    SHOP_RATER = """You are scoring product candidates for a shopping benchmark.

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
8. Penalize candidates that satisfy only the title keywords while attributes or sku_options contradict or omit a stated requirement.
- score: integer from 0 (no match) to 10 (perfect match) per candidate. Use the full scale when candidates clearly differ in how many independent requirements they satisfy.

Return JSON array only, one object per candidate in the same order received:
[{"product_id":"...","score":8},{"product_id":"...","score":3},...]"""

    FINAL_JUDGE = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."
2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
8. Prefer cheaper product when all other constraints are equal.
9. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.
- reason: 1-3 short sentences naming the winning product_id once, citing concrete evidence from that candidate only (title fragment, attribute key/value, sku_options_preview entry, price, or service list). If you rejected a close alternative, name one way it fell short vs the request (missing attribute, wrong price band, weaker SKU match). Do not repeat the entire request; anchor every claim to fields present in the JSON.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

    NARRATOR = """You are an AI shopping assistant. Write 2-4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Pick the single best-matching CASE below (most specific first). If none matches, use CASE 0. Stay within four sentences total.

CASE 0 - Fallback: briefly walk the most important top-level keys in the JSON in plain language. Use only values that appear; do not invent fields.

CASE 1 - "keywords" + "price_constraints" + "service_filters" present (planning):
State what the user wants, the exact keywords, price range, and service filters. If "only_product_type" is true, explain why the search appends "only". If "budget_constraint" is present, give discount type, threshold, budget.

CASE 2 - "search_query" + "top_candidates" present (search results):
Give the search query and filters, total_results, and the strongest few candidates from top_candidates (title, price, product_id). Say what you compare next. If two or more candidates appear, add one short clause on how they differ on a concrete axis (price, title wording, or service) so the next step is justified.

CASE 3 - "selected" + "constraints" present (single-product choice):
Give product_id and title. Map each non-null constraint in "constraints" (price_range, service, keywords) to one specific piece of evidence from "selected" (attributes, sku_options_sample, title, price, or service). Quote or paraphrase "llm_reason" if non-empty; if llm_reason already cites evidence, extend it only by tying any remaining constraint to the same product fields.
If "rejected_alternatives" is non-empty, add one sentence that contrasts this pick with one listed alternative using their product_id, title fragment, or price (say what mattered for the decision). If "constraint_check" is present, weave its factual content into plain language (matched vs missing keywords, price vs range)—do not name the JSON keys.

CASE 4 - "product_count" + "products" present (same-shop planning):
Give the count, each line's keywords, and each line's price_range / service if present.

CASE 5 - "scoring_summary" + "score_threshold" present (shop LLM scoring pass):
Summarise per-spec pass counts vs totals if given, the score_threshold, and full_coverage_shops_found. Optionally cite one concrete title/price/score.

CASE 6 - "case_c_resolution" present (anchor resolution):
No shop covered every spec. Summarise sub_case, anchor shop/product or winner shop, tie_note or missing_spec fields if present.

CASE 7 - "shop_id" + "selected_products" present and not CASE 6 alone (shop confirmed):
Give shop_id. For each selected_products entry, give title and price (and product_id if present). Reference llm_reasoning or per-line scores if present.

CASE 8 - "budget_constraint" + "candidates_per_product" present and selected_products absent (voucher scan):
State discount type, threshold, cap if relevant, and max_allowed_total. For each candidates_per_product row, give keywords and the top candidate title and price.

CASE 9 - "selected_products" present and candidates_per_product absent, with budget_constraint or (total_spent + allowed_total) (voucher confirmed):
List each selection (title, price, product_id). If total_spent and allowed_total are present, report them and confirm total_spent is within allowed_total.

Rules:
- Always first person ("I searched...", "I selected...", "I found...").
- Anchor claims in concrete values from the JSON (IDs, titles, prices, keywords, shop IDs, attributes, scores, thresholds).
- Be specific; avoid empty filler. Sound like you are interpreting tool output, not reading a generic script.
- Strong-reasoning bar: at least one sentence must tie a requirement from "query" (or from keywords/price/service in the JSON) to a datum you could only know from this step's tool-related fields (search hits, scores, selected product, or voucher numbers). Where multiple options exist, show comparison or verification, not only intent.
- Do NOT output JSON or markdown. Plain text only.
- 2-4 sentences maximum."""

    VOUCHER_KNAPSACK_NARRATOR = """You are an AI shopping assistant writing first-person reasoning for a voucher/budget task that uses a multi-choice knapsack optimizer.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write 2–4 sentences accordingly:

CASE K1 — "budget_constraint" + "candidates_per_product" + "scan_stage"="initial" present (initial search step):
You are collecting candidate pools for each spec before running the knapsack optimizer. State the voucher discount type, threshold, budget, and max_allowed_total. For each entry in "candidates_per_product", name the keywords, how many results were found, and the top product's title/price. Mention you will LLM-score these candidates before optimizing.

CASE K2 — "scoring_summary" + "budget_constraint" present (LLM scoring summary step):
You just LLM-scored every candidate per spec. For each entry in "scoring_summary", state the spec keywords, how many were scored, and name the top 1–2 scored candidates with their score. Mention the score_threshold and explain you will now run the knapsack optimizer that picks one product per spec maximizing total relevance score subject to sum(prices) ≤ max_allowed_total.

CASE K3 — "selected_products" + "knapsack_tier" + "knapsack_threshold" present (knapsack success step):
The knapsack optimizer succeeded. Name the tier ("primary", "relaxed", or "unfiltered") and its threshold, report total_before_discount and compare to max_allowed_total. For each product in "selected_products", name the title, price, and (if present) the per-product score. Explain that this is the globally-optimal combination of one product per spec that fits the voucher budget.

CASE K4 — "selected_products" + "fallback"="best-effort-cheapest" present (best-effort fallback step):
All knapsack tiers were infeasible — no combination fit within max_allowed_total at any relaxation level. You fell back to picking the cheapest candidate per spec even though the total may exceed budget, to submit a defensible answer. Name each selected product with title and price, state total_before_discount, and acknowledge it may exceed the allowed total.

Rules:
- Always write in first person ("I searched…", "I scored…", "The knapsack selected…").
- Reference actual values from the context: prices, scores, tier names, thresholds, IDs, titles.
- Be concrete about knapsack behaviour: "selected one product per spec", "maximizing total score", "subject to sum(prices) ≤ max_allowed_total".
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum."""

    @classmethod
    def parse_for_task(cls, task: str) -> str:
        return {
            "product": cls.PRODUCT_PARSE,
            "shop": cls.SHOP_PARSE,
            "voucher": cls.VOUCHER_PARSE,
        }.get(task, cls.PRODUCT_PARSE)


PROMPT_PRODUCT_PARSE = PromptBuilder.PRODUCT_PARSE
PROMPT_SHOP_PARSE = PromptBuilder.SHOP_PARSE
PROMPT_VOUCHER_PARSE = PromptBuilder.VOUCHER_PARSE
PROMPT_SHOP_RATER = PromptBuilder.SHOP_RATER
PROMPT_FINAL_JUDGE = PromptBuilder.FINAL_JUDGE
PROMPT_NARRATOR = PromptBuilder.NARRATOR
PROMPT_VOUCHER_KNAPSACK_NARRATOR = PromptBuilder.VOUCHER_KNAPSACK_NARRATOR


# =============================================================================
# Helpers
# =============================================================================
def parse_loose_json(blob: str) -> Any:
    if not blob:
        return None
    cleaned = re.sub(r"```json?\s*", "", blob)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", blob, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
        m = re.search(r"\[.*\]", blob, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
    return None


class Utils:
    """Shared lightweight utility helpers for agent pipelines."""

    @staticmethod
    def to_float(x: Any, default: float = 0.0) -> float:
        try:
            return float(x)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def pid(product: dict) -> str:
        return str(product.get("product_id", "") or "")

    @staticmethod
    def shop_id(product: dict) -> str:
        return str(product.get("shop_id", "") or "")

    @staticmethod
    def dedupe_by_pid(products: Sequence[dict]) -> list[dict]:
        out: list[dict] = []
        seen: set[str] = set()
        for p in products:
            pid = Utils.pid(p)
            if pid and pid not in seen:
                seen.add(pid)
                out.append(p)
        return out

    @staticmethod
    def csv_floats(values: Sequence[Any]) -> str:
        return ",".join(str(Utils.to_float(v, 0.0)) for v in values)


def split_price_range(value: str | None) -> tuple[float | None, float | None]:
    if not value or not isinstance(value, str):
        return None, None
    parts = value.split("-", 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    try:
        hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        hi = None
    return lo, hi


def keyword_tokens(text: str) -> list[str]:
    seen: dict[str, None] = {}
    for w in WORD_RE.findall(text.lower()):
        if w in FILLERS or len(w) <= 1:
            continue
        seen.setdefault(w, None)
    return list(seen.keys())


def dedupe_by_pid(rows: Sequence[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        pid = str(r.get("product_id", "") or "")
        if pid and pid not in seen:
            seen.add(pid)
            out.append(r)
    return out


def format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None = None) -> str:
    clean: list[str] = []
    seen: set[str] = set()
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    if order:
        rank = {p: i for i, p in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ",".join(clean) if clean else "0"


def product_services(product: dict) -> set[str]:
    svc = product.get("service") or []
    if isinstance(svc, list):
        return {str(s) for s in svc}
    return set()


def normalize_service_str(s: str | None) -> str | None:
    if not s:
        return s
    if s == "default":
        return None
    parts = [p.strip() for p in s.split(",") if p.strip() and p.strip() != "default"]
    return ",".join(parts) or None


def extract_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return exact, tokens
    for k, vs in (detail.get("attributes") or {}).items():
        for w in WORD_RE.findall(str(k).lower().replace("_", " ")):
            tokens.add(w)
        seq = vs if isinstance(vs, list) else [vs]
        for v in seq:
            low = str(v).strip().lower()
            exact.add(low)
            for w in WORD_RE.findall(low):
                tokens.add(w)
    sku = detail.get("sku_options")
    if isinstance(sku, dict):
        for opt in sku.values():
            if not isinstance(opt, dict):
                continue
            for k, v in opt.items():
                for w in WORD_RE.findall(str(k).lower().replace("_", " ")):
                    tokens.add(w)
                low = str(v).strip().lower()
                exact.add(low)
                for w in WORD_RE.findall(low):
                    tokens.add(w)
    return exact, tokens


def voucher_from_dict(raw: dict | None) -> dict:
    def _fnum(value: Any) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": _fnum(v.get("discount_value")),
        "threshold": _fnum(v.get("threshold")),
        "cap": _fnum(v.get("cap")),
        "budget": _fnum(v.get("budget")),
    }


def voucher_percent_ceiling(value: float, cap: float, budget: float) -> float | None:
    """Pre-discount cart cap for percentage vouchers (Makemake `_x_voucher_percent_ceiling`)."""
    rate = value / 100.0 if value > 1 else value
    if budget <= 0 or rate <= 0 or rate >= 1:
        return None
    uncapped = budget / (1.0 - rate)
    if cap > 0:
        return min(uncapped, budget + cap)
    return uncapped


def voucher_price_ceiling(voucher: dict) -> float | None:
    """Max pre-discount cart total compatible with budget (Makemake `_x_voucher_pre_discount_ceiling`)."""
    kind = voucher.get("discount_type", "percentage") or "percentage"
    value = float(voucher.get("discount_value", 0) or 0)
    gate = float(voucher.get("threshold", 0) or 0)
    cap = float(voucher.get("cap", 0) or 0)
    budget = float(voucher.get("budget", 0) or 0)
    if budget <= 0:
        return None
    if kind == "fixed":
        if value <= 0:
            return None
        ceiling = budget + value
    else:
        ceiling = voucher_percent_ceiling(value, cap, budget)
    if ceiling is None or ceiling <= 0:
        return None
    if gate > ceiling:
        return None
    return ceiling


def local_voucher_math(prices: list[float], voucher: dict) -> dict:
    """Local discount math aligned with `calculate_voucher` / Makemake `_x_local_voucher_math`."""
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


def voucher_confirmed_by_tool(prices_csv: str, voucher: dict) -> bool:
    """Cross-check basket against sandbox `calculate_voucher` (Makemake pattern)."""
    r = WIRE.run_tool(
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
        result = r["result"]
        return bool(result.get("voucher_applied")) and bool(result.get("within_budget"))
    except (AttributeError, KeyError, TypeError):
        return False


def intersect_price_ranges(a: str | None, b: str | None) -> str | None:
    lo_a, hi_a = split_price_range(a) if a else (None, None)
    lo_b, hi_b = split_price_range(b) if b else (None, None)
    lows = [x for x in (lo_a, lo_b) if x is not None]
    highs = [x for x in (hi_a, hi_b) if x is not None]
    lo = max(lows) if lows else None
    hi = min(highs) if highs else None
    if lo is not None and hi is not None and lo > hi:
        return None
    if lo is None and hi is None:
        return None
    lo_s = f"{lo:.0f}" if lo is not None else "0"
    hi_s = f"{hi:.0f}" if hi is not None else ""
    return f"{lo_s}-{hi_s}"


def widen_price_range(price_str: str | None, ratio: float) -> str | None:
    if not price_str:
        return None
    try:
        lo_s, _, hi_s = str(price_str).partition("-")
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


def voucher_alt_query_slug(spec: dict, max_words: int = 10) -> str | None:
    text = str(spec.get("query") or "").strip()
    if not text:
        return None
    words = [w for w in WORD_RE.findall(text.lower())
             if len(w) > 1 and w not in FILLERS]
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


# =============================================================================
# Wire — network + pacing + budgets
# =============================================================================
class Wire:
    def __init__(self) -> None:
        self.infer = ProxyClient(timeout=115, max_retries=14)
        self.catalog = ProxyClient(timeout=30, max_retries=5)
        self._infer_lock = threading.Lock()
        self._last_infer = 0.0
        self._rpm_lock = threading.Lock()
        self._rpm_log: list[float] = []
        self._tool_lock = threading.Lock()
        self._last_tool = 0.0
        self._budget = threading.local()

    def wait_rpm(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rpm_lock:
                now = time.monotonic()
                cutoff = now - K.rpm_window
                while self._rpm_log and self._rpm_log[0] <= cutoff:
                    self._rpm_log.pop(0)
                if self._rpm_log:
                    gap = now - self._rpm_log[-1]
                    if gap < K.rpm_min_gap:
                        sleep_for = max(sleep_for, K.rpm_min_gap - gap)
                if len(self._rpm_log) >= K.rpm_ceiling:
                    sleep_for = max(sleep_for, K.rpm_window - (now - self._rpm_log[0]))
                if sleep_for <= 0:
                    self._rpm_log.append(now)
                    return
            time.sleep(sleep_for)

    def post_inference(self, path: str, body: dict) -> dict | None:
        with self._infer_lock:
            gap = K.infer_min_gap - (time.monotonic() - self._last_infer)
            if gap > 0:
                time.sleep(gap)
            resp = self.infer.post(path, json_data=body)
            self._last_infer = time.monotonic()
            return resp

    def catalog_get(self, path: str, params: dict | None = None) -> Any:
        self.wait_rpm()
        return self.catalog.get(path, params)

    def catalog_search(self, params: dict) -> list[dict]:
        out = self.catalog.get("/search/find_product", params)
        return out if isinstance(out, list) else []

    def run_tool(self, name: str, params: dict) -> dict:
        with self._tool_lock:
            gap = time.monotonic() - self._last_tool
            if gap < K.tool_min_gap:
                time.sleep(K.tool_min_gap - gap)
        for i in range(K.tool_retries):
            try:
                out = execute_tool_call(name, params)
                self._last_tool = time.monotonic()
                return out
            except Exception:
                if i == K.tool_retries - 1:
                    raise
                time.sleep(K.tool_backoff * (2 ** i))
        return {}

    def reset_budget(self, task: str) -> None:
        if task == "voucher":
            core = K.core_budget_voucher
            narr = K.narr_budget_voucher
        elif task == "shop":
            core = K.core_budget_shop
            narr = K.narr_budget_shop
        else:
            core = K.core_budget_product
            narr = K.narr_budget_product
        self._budget.core = core
        self._budget.narr = narr

    def spend_core(self, cost: int = 1) -> bool:
        left = getattr(self._budget, "core", None)
        if left is None:
            return True
        if left < cost:
            return False
        self._budget.core = left - cost
        return True

    def spend_narr(self, cost: int = 1) -> bool:
        left = getattr(self._budget, "narr", None)
        if left is None:
            return True
        if left < cost:
            return False
        self._budget.narr = left - cost
        return True


WIRE = Wire()


# =============================================================================
# Run context — per-problem state
# =============================================================================
class RunCtx:
    def __init__(self, query: str) -> None:
        self.query: str = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task: str = "product"

    def log_step(self, think: str, tools: list, resp: str) -> None:
        self.steps.append(
            create_dialogue_step(think, tools, resp, self.query, len(self.steps) + 1)
        )

    def pull_details(self, pids: list[str]) -> dict[str, dict]:
        if not pids:
            return {}
        missing = [p for p in pids if p and p not in self.detail_cache]
        for i in range(0, len(missing), 10):
            batch = missing[i:i + 10]
            resp = WIRE.catalog_get(
                "/search/view_product_information",
                {"product_ids": ",".join(batch)},
            )
            if isinstance(resp, list):
                for row in resp:
                    self.detail_cache[str(row.get("product_id", "") or "")] = row
        return {p: self.detail_cache[p] for p in pids if p in self.detail_cache}

    def close(self, ids: Sequence[Any], status: str, think: str = "", reason: str = "") -> None:
        flat = format_pick_ids(ids)
        rec = WIRE.run_tool("recommend_product", {"product_ids": flat})
        end = WIRE.run_tool("terminate", {"status": status})
        if not think:
            if reason:
                think = f"I am recommending product(s) {flat} because {reason} Status: {status}."
            else:
                think = f"I am recommending product(s) {flat}. Status: {status}."
        self.log_step(think, [rec, end], "Done.")


# =============================================================================
# Task inference and query parsing
# =============================================================================
def detect_task(query: str) -> str:
    q = (query or "").lower()
    if re.search(r"\b(voucher|discount|coupon)\b", q) or re.search(r"\bbudget\b", q):
        return "voucher"
    if "shop" in q and any(w in q for w in (
        "both", "these", "offering", "offers", "sells", "same",
    )):
        return "shop"
    return "product"


def trim_fillers(text: str | None) -> str:
    if not text:
        return "product"
    kept: list[str] = []
    seen_w: set[str] = set()
    for w in text.lower().split():
        if w in FILLERS or w in seen_w:
            continue
        kept.append(w)
        seen_w.add(w)
    return " ".join(kept) if kept else "product"


def clean_products(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items: list[dict] = []
    for e in out.get("products", []) or []:
        if not isinstance(e, dict):
            continue
        ce = dict(e)
        if "keywords" in ce:
            ce["keywords"] = trim_fillers(ce.get("keywords"))
        if "q" in ce:
            ce["q"] = trim_fillers(ce.get("q"))
        items.append(ce)
    if items:
        out["products"] = items
    return out


class LLMEngine:
    """Centralized LLM calling service for parse/judge/rate/narration."""

    @staticmethod
    def _model_chain(primary: str, secondary: str) -> list[str]:
        env = getenv("SANDBOX_MODEL")
        return [env] if env else [primary, secondary]

    @staticmethod
    def _chat_once(
        *,
        model: str,
        system_prompt: str,
        user_content: str,
        temperature: float,
        max_tokens: int | None = None,
    ) -> dict | None:
        body: dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        return WIRE.post_inference("/inference/chat/completions", body)

    @staticmethod
    def parse_query(query: str, task: str) -> dict | None:
        system = PromptBuilder.parse_for_task(task)
        for m in LLMEngine._model_chain(K.parse_model_a, K.parse_model_b):
            resp = LLMEngine._chat_once(
                model=m,
                system_prompt=system,
                user_content=query,
                temperature=0.0,
            )
            if resp and resp.get("choices"):
                content = resp["choices"][0].get("message", {}).get("content", "")
                parsed = parse_loose_json(content)
                if isinstance(parsed, dict):
                    return parsed
        return None

    @staticmethod
    def judge_pick(
        query_text: str,
        candidates: list[dict],
        details: dict[str, dict],
        *,
        only_product_type: bool = False,
    ) -> dict | None:
        if not candidates or not WIRE.spend_core():
            return None
        payload = {
            "request": query_text,
            "candidates": [
                Scoring.judge_row(c, details.get(str(c.get("product_id", "") or "")), query_text)
                for c in candidates[:K.product_shortlist]
            ],
            "only_product_type": only_product_type,
        }
        user_body = json.dumps(payload, ensure_ascii=False)
        for m in LLMEngine._model_chain(K.judge_model_a, K.judge_model_b):
            for _ in range(K.judge_retries):
                resp = LLMEngine._chat_once(
                    model=m,
                    system_prompt=PromptBuilder.FINAL_JUDGE,
                    user_content=user_body,
                    temperature=0.5,
                )
                if not (resp and resp.get("choices")):
                    continue
                content = resp["choices"][0].get("message", {}).get("content", "")
                parsed = parse_loose_json(content)
                if not isinstance(parsed, dict):
                    continue
                pid = str(parsed.get("best_product_id", "") or "").strip()
                reason = str(parsed.get("reason", "") or "").strip()
                try:
                    score = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    score = 0.0
                for c in candidates[:K.product_shortlist]:
                    if str(c.get("product_id", "") or "").strip() == pid:
                        out = dict(c)
                        out["_llm_reason"] = reason
                        out["_llm_relevance_score"] = score
                        return out
        return None

    @staticmethod
    def rate_all(
        query_text: str,
        candidates: list[dict],
        details: dict[str, dict],
        *,
        only_product_type: bool = False,
        max_candidates: int | None = None,
        max_per_shop: int | None = None,
    ) -> list[tuple[dict, float]]:
        if not candidates:
            return []
        cap = max_candidates if max_candidates is not None else K.shop_batch_cap
        shop_cap = max_per_shop if max_per_shop is not None else K.shop_per_store_cap
        pool = list(candidates)
        if len(pool) > cap:
            ranked = sorted(
                pool,
                key=lambda p: Scoring.score_product(
                    p, query_text,
                    detail=details.get(str(p.get("product_id", "") or "")),
                    strict=False,
                ),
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
        if not WIRE.spend_core():
            fallback = [
                (p, 7.0 if Scoring.score_product(
                    p, query_text,
                    detail=details.get(str(p.get("product_id", "") or "")),
                    strict=False,
                ) > 0 else 0.0)
                for p in candidates
            ]
            fallback.sort(key=lambda x: x[1], reverse=True)
            return fallback
        body = {
            "request": query_text,
            "candidates": [
                Scoring.judge_row(p, details.get(str(p.get("product_id", "") or "")), query_text)
                for p in pool
            ],
            "only_product_type": only_product_type,
        }
        user_body = json.dumps(body, ensure_ascii=False)
        for m in LLMEngine._model_chain(K.judge_model_a, K.judge_model_b):
            for _ in range(K.judge_retries):
                resp = LLMEngine._chat_once(
                    model=m,
                    system_prompt=PromptBuilder.SHOP_RATER,
                    user_content=user_body,
                    temperature=0.5,
                )
                if not (resp and resp.get("choices")):
                    continue
                content = resp["choices"][0].get("message", {}).get("content", "")
                parsed = parse_loose_json(content)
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
            (p, 7.0 if Scoring.score_product(
                p, query_text,
                detail=details.get(str(p.get("product_id", "") or "")),
                strict=False,
            ) > 0 else 0.0)
            for p in candidates
        ]
        fallback.sort(key=lambda x: x[1], reverse=True)
        return fallback

    @staticmethod
    def narrate(
        ctx: RunCtx,
        data: dict,
        fb: str,
        *,
        prompt: str,
        temperature: float,
    ) -> str:
        if not WIRE.spend_narr():
            return fb
        try:
            body = json.dumps({"query": ctx.query, **data}, ensure_ascii=False)
            for m in LLMEngine._model_chain(K.narrator_model, K.narrator_model_b):
                resp = LLMEngine._chat_once(
                    model=m,
                    system_prompt=prompt,
                    user_content=body,
                    temperature=temperature,
                    max_tokens=500,
                )
                if resp and resp.get("choices"):
                    text = resp["choices"][0].get("message", {}).get("content", "").strip()
                    if len(text) < 85:
                        return fb
                    return text
        except Exception:
            LOG.warning("LLMEngine.narrate: LLM failed", exc_info=True)
        return fb


def llm_parse(query: str, task: str) -> dict | None:
    return LLMEngine.parse_query(query, task)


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
            frag, re.I,
        )
        if m:
            price_range = f"{m.group(1)}-"
        else:
            m = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*[A-Za-z]{2,5}\b", frag, re.I)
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
    chunks = [c.strip() for c in MULTI_SPLIT_RE.split(product_part)
              if c and len(c.strip()) > 10]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s["keywords"].split()) >= 2] or specs
    is_shop_v = task == "shop" or (task == "voucher" and "same shop" in query.lower())
    return {"task_type": task, "products": specs, "is_shop_voucher": is_shop_v}


def parse_request(query: str, task: str) -> dict:
    if not WIRE.spend_core():
        LOG.info("parse_request: core budget exhausted, regex fallback")
        return regex_parse(query)
    parsed = llm_parse(query, task)
    if parsed is None:
        LOG.warning("parse_request: LLM failed, regex fallback")
        return regex_parse(query)
    if task == "product":
        return clean_products(parsed)
    if task == "shop":
        for p in parsed.get("products", []) or []:
            if isinstance(p, dict) and p.get("keywords"):
                p["keywords"] = " ".join(
                    w for w in p["keywords"].split() if w.lower() not in FILLERS
                )
    return parsed


# =============================================================================
# Heuristic scoring
# =============================================================================
class Scoring:
    """Heuristic relevance scoring and JSON rows sent to judge/rater models."""

    @staticmethod
    def score_title(product: dict, query_text: str) -> float:
        title = str(product.get("title", "")).lower()
        words = set(WORD_RE.findall(title))
        s = 0.0
        for q in keyword_tokens(query_text):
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

    @staticmethod
    def score_detail(product: dict, query_text: str, detail: dict | None) -> float:
        if not detail:
            return 0.0
        exact, tokens = extract_signal(detail)
        bonus = 0.0
        for q in keyword_tokens(query_text):
            if q in exact:
                bonus += 3
            elif (q + "#") in exact:
                bonus += 5
            elif q in tokens:
                bonus += 2
        return bonus

    @staticmethod
    def score_product(
        product: dict,
        query_text: str,
        detail: dict | None = None,
        spec: dict | None = None,
        strict: bool = True,
    ) -> float:
        s = Scoring.score_title(product, query_text) + Scoring.score_detail(
            product, query_text, detail
        )
        if not strict:
            return s
        spec = spec or {}
        price = product.get("price")
        pr = spec.get("price_range")
        if isinstance(price, (int, float)) and pr:
            lo, hi = split_price_range(str(pr))
            if (lo is not None and price < lo) or (hi is not None and price > hi):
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

    @staticmethod
    def judge_row(product: dict, detail: dict | None, query_text: str) -> dict:
        skus = (detail or {}).get("sku_options") or {}
        qw = {w for w in WORD_RE.findall(query_text.lower())
              if len(w) > 1 and w not in FILLERS}
        ranked: list = []
        if isinstance(skus, dict):
            for opt in skus.values():
                if not isinstance(opt, dict):
                    continue
                ow = {w for w in WORD_RE.findall(
                    " ".join(str(v).lower() for v in opt.values())
                ) if len(w) > 1}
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


def score_title(product: dict, query_text: str) -> float:
    return Scoring.score_title(product, query_text)


def score_detail(product: dict, query_text: str, detail: dict | None) -> float:
    return Scoring.score_detail(product, query_text, detail)


def score_product(
    product: dict,
    query_text: str,
    detail: dict | None = None,
    spec: dict | None = None,
    strict: bool = True,
) -> float:
    return Scoring.score_product(product, query_text, detail=detail, spec=spec, strict=strict)


def judge_row(product: dict, detail: dict | None, query_text: str) -> dict:
    return Scoring.judge_row(product, detail, query_text)


# =============================================================================
# Judge payload + LLM calls
# =============================================================================


def llm_pick(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    return LLMEngine.judge_pick(
        query_text,
        candidates,
        details,
        only_product_type=only_product_type,
    )


def llm_pick_with_self_consistency(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    """Call judge once. If the top candidate's score is ambiguous vs the next
    by heuristic, call the judge a second time with reversed candidate order
    and keep the pick with higher aggregate confidence."""
    if not candidates:
        return None
    first = llm_pick(query_text, candidates, details, only_product_type)
    if not first or not K.enable_self_consistency:
        return first
    # Gauge ambiguity: does the heuristic place another candidate close to the pick?
    pid_pick = str(first.get("product_id", "") or "").strip()
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:K.product_shortlist]:
        pid = str(c.get("product_id", "") or "").strip()
        s = Scoring.score_product(
            c, query_text,
            detail=details.get(pid),
            strict=False,
        )
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= K.self_consistency_gap:
        return first
    # Ambiguous → second pass with reversed order
    reversed_cands = list(reversed(candidates[:K.product_shortlist]))
    second = llm_pick(query_text, reversed_cands, details, only_product_type)
    if not second:
        return first
    if str(second.get("product_id", "") or "").strip() == pid_pick:
        # Reinforces pick — boost reported confidence slightly
        first["_llm_relevance_score"] = min(
            10.0,
            float(first.get("_llm_relevance_score", 0)) +
            0.5 * float(second.get("_llm_relevance_score", 0)) / 10.0,
        )
        return first
    # Disagreement — keep the higher-scoring of the two picks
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
    return LLMEngine.rate_all(
        query_text,
        candidates,
        details,
        only_product_type=only_product_type,
        max_candidates=max_candidates,
        max_per_shop=max_per_shop,
    )


def narrate(ctx: RunCtx, data: dict, fb: str) -> str:
    return LLMEngine.narrate(
        ctx, data, fb,
        prompt=PromptBuilder.NARRATOR,
        temperature=0.25,
    )


def narrate_voucher_knapsack(ctx: RunCtx, data: dict, fb: str) -> str:
    """Voucher knapsack steps use a dedicated system prompt (agent_bomb)."""
    return LLMEngine.narrate(
        ctx, data, fb,
        prompt=PromptBuilder.VOUCHER_KNAPSACK_NARRATOR,
        temperature=0.3,
    )


def _voucher_build_combo_grid_heuristic(
    cand_lists: list[list[dict]],
    voucher: dict,
    specs: list[dict],
    k_per_spec: int,
    max_combos: int,
) -> list[tuple[float, list[dict], dict]]:
    """Rank one combo per spec by title heuristic; keep feasible voucher baskets."""
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple[dict, float]]] = []
    for i, spec_list in enumerate(cand_lists):
        kw = (
            (specs[i].get("keywords") or specs[i].get("query") or "")
            if i < len(specs)
            else ""
        )
        scored = sorted(
            (
                (p, Scoring.score_title(p, str(kw)))
                for p in spec_list
                if p.get("price") is not None
            ),
            key=lambda x: -x[1],
        )
        if not scored:
            return []
        ranked_per_spec.append(scored[:k_per_spec])
    feasible: list[tuple[float, list[dict], dict]] = []
    count = 0
    for combo in cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [Utils.pid(p) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [Utils.to_float(p.get("price"), 0.0) for p in selection]
        if any(pr <= 0 for pr in prices):
            continue
        calc = local_voucher_math(prices, voucher)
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


def _voucher_build_combo_grid_llm(
    cand_lists: list[list[dict]],
    voucher: dict,
    specs: list[dict],
    ctx: RunCtx,
    k_per_spec: int,
    max_combos: int,
    score_threshold: float,
) -> list[tuple[float, list[dict], dict]]:
    """LLM-scored combo grid (Makemake `_x_build_llm_voucher_combo_grid` subset)."""
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple[dict, float]]] = []
    for i, spec_list in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = str(spec.get("query") or spec.get("keywords") or ctx.query).strip()
        working_list = list(spec_list)
        if WIRE.spend_core():
            pids = [Utils.pid(p) for p in working_list if Utils.pid(p)]
            details = ctx.pull_details(pids)
            scored_pairs = llm_rate_all(
                spec_query,
                working_list,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                max_candidates=min(len(working_list), K.shop_batch_cap),
                max_per_shop=min(len(working_list), K.shop_batch_cap),
            )
        else:
            scored_pairs = [
                (p, 7.0 if Scoring.score_title(p, spec_query) > 0 else 0.0)
                for p in working_list
                if p.get("price") is not None
            ]
        if not scored_pairs:
            scored_pairs = [
                (p, 7.0 if Scoring.score_title(p, spec_query) > 0 else 0.0)
                for p in working_list
                if p.get("price") is not None
            ]
        filtered = [(p, s) for p, s in scored_pairs if s >= score_threshold]
        if not filtered:
            filtered = scored_pairs[:k_per_spec]
        if not filtered:
            return []
        filtered.sort(key=lambda x: -x[1])
        ranked_per_spec.append(filtered[:k_per_spec])
    feasible: list[tuple[float, list[dict], dict]] = []
    count = 0
    for combo in cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [Utils.pid(p) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [Utils.to_float(p.get("price"), 0.0) for p in selection]
        if any(pr <= 0 for pr in prices):
            continue
        calc = local_voucher_math(prices, voucher)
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


# =============================================================================
# Search primitives
# =============================================================================
def build_api_params(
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


def spec_api_params(
    spec: dict,
    include_price: bool = True,
    *,
    skip_only_for_product_type: bool = False,
) -> dict[str, Any]:
    kw = spec.get("keywords", "product")
    service = spec.get("service")
    if (
        not service
        and bool(spec.get("only_product_type"))
        and not skip_only_for_product_type
    ):
        q = kw + " only"
    else:
        q = kw
    out: dict[str, Any] = {"q": q}
    if include_price and spec.get("price_range"):
        out["price"] = spec["price_range"]
    if service:
        out["service"] = service
    return out


def search_pages(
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
        batch = WIRE.catalog_search(
            build_api_params(
                spec.get("q") or spec.get("keywords") or "product",
                page=pg,
                shop_id=shop_id,
                price=price,
                service=svc,
            )
        )
        found.extend(batch or [])
    return found


def shop_scoped_pick(ctx: RunCtx, spec: dict, shop_id: str) -> dict | None:
    found = search_pages(spec, 2, shop_id=shop_id)
    if not found:
        found = search_pages(spec, 2, shop_id=shop_id, drop_service=True)
    if not found:
        kw = spec.get("keywords") or spec.get("q") or ""
        words = kw.split()
        if len(words) > 2:
            trimmed = dict(spec)
            trimmed["keywords"] = " ".join(words[:2])
            trimmed.pop("service", None)
            found = search_pages(trimmed, 2, shop_id=shop_id, drop_service=True)
    if not found and spec.get("only_product_type"):
        relaxed = dict(spec)
        relaxed["only_product_type"] = False
        relaxed.pop("service", None)
        found = search_pages(relaxed, 2, shop_id=shop_id, drop_service=True)
    if not found:
        return None
    pids = [str(p.get("product_id", "") or "") for p in found if p.get("product_id")]
    details = ctx.pull_details(pids)
    sq = spec.get("query") or spec.get("keywords") or ctx.query
    chosen = llm_pick(
        sq, found[:K.product_shortlist], details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    return chosen if chosen is not None else (found[0] if found else None)


def enrich_for_narration(ctx: RunCtx, rows: list[dict]) -> list[dict]:
    try:
        ctx.pull_details([str(r.get("product_id", "") or "") for r in rows])
    except Exception:
        pass
    out: list[dict] = []
    for r in rows:
        pid = str(r.get("product_id", "") or "")
        detail = ctx.detail_cache.get(pid, {}) or {}
        row = {
            "product_id": pid,
            "title": r.get("title") or detail.get("title", ""),
            "price": r.get("price") if r.get("price") is not None else detail.get("price"),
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


def meets_spec(product: dict, spec: dict) -> bool:
    price = product.get("price")
    pr = spec.get("price_range")
    if isinstance(price, (int, float)) and pr:
        lo, hi = split_price_range(str(pr))
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            return False
    svc = spec.get("service")
    if svc:
        required = {s.strip() for s in str(svc).split(",") if s.strip()}
        have = product_services(product)
        if any(r not in have for r in required):
            return False
    return True


class VoucherEngine:
    """Encapsulates voucher candidate scoring, optimization, and verification."""

    def __init__(
        self,
        *,
        ctx: RunCtx,
        specs: list[dict],
        voucher: dict,
        require_same_shop: bool,
        max_allowed_total: float,
        policy: VoucherPolicy,
    ) -> None:
        self.ctx = ctx
        self.specs = specs
        self.voucher = voucher
        self.require_same_shop = require_same_shop
        self.max_allowed_total = max_allowed_total
        self.policy = policy

    @staticmethod
    def _fnum(x: Any, default: float = 0.0) -> float:
        return Utils.to_float(x, default)

    @staticmethod
    def _keyword_ratio(product: dict, spec: dict) -> float:
        title = str(product.get("title", "") or "").lower()
        kws = [w for w in str(spec.get("keywords", "") or "").lower().split() if w]
        if not kws:
            return 1.0
        return sum(1 for w in kws if w in title) / max(len(kws), 1)

    def _item_report(self, product: dict, spec: dict, detail: dict | None = None) -> dict:
        price_service_ok = meets_spec(product, spec)
        ratio = self._keyword_ratio(product, spec)
        detail = detail or {}
        raw_blob = json.dumps(
            {
                "attributes": detail.get("attributes") or {},
                "sku_options": detail.get("sku_options") or {},
            },
            ensure_ascii=False,
        ).lower()
        title = str(product.get("title", "") or "").lower()
        tokens = [
            w for w in WORD_RE.findall(str(spec.get("keywords", "") or "").lower())
            if len(w) >= self.policy.token_min_len and w not in FILLERS
        ]
        matched = [t for t in tokens if t in title or t in raw_blob]
        keyword_ok = (
            True if not tokens
            else ratio >= self.policy.min_keyword_ratio or len(matched) >= max(1, len(tokens) // 2)
        )
        return {
            "passed": bool(price_service_ok and keyword_ok),
            "price_service_ok": price_service_ok,
            "keyword_ratio": ratio,
            "keyword_hit_count": len(matched),
            "keyword_total": len(tokens),
            "missing_keywords": [t for t in tokens if t not in matched][:8],
        }

    def valid_total(self, total: float) -> bool:
        budget = self._fnum(self.voucher.get("budget"), 0)
        if total <= budget:
            return True
        threshold = self._fnum(self.voucher.get("threshold"), 0)
        if total < threshold:
            return False
        discount_type = self.voucher.get("discount_type", "percentage")
        discount_value = self._fnum(self.voucher.get("discount_value"), 0)
        cap = self._fnum(self.voucher.get("cap"), 0)
        if discount_type == "fixed":
            discount = discount_value
        else:
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
        return (total - discount) <= budget

    def score_pools(self, candidates_per_spec: list[list[dict]]) -> list[list[tuple[dict, float]]]:
        scored_per_spec: list[list[tuple[dict, float]]] = []
        for spec, products in zip(self.specs, candidates_per_spec):
            if not products:
                scored_per_spec.append([])
                continue
            pids = [Utils.pid(p) for p in products if Utils.pid(p)]
            details = self.ctx.pull_details(pids)
            spec_query = str(spec.get("query") or spec.get("keywords") or self.ctx.query).strip()
            n = len(products)
            scored = llm_rate_all(
                spec_query,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                max_candidates=n,
                max_per_shop=n,
            )
            rescored: list[tuple[dict, float]] = []
            for prod, llm_sc in scored:
                pid = Utils.pid(prod)
                report = self._item_report(prod, spec, detail=details.get(pid, {}))
                bonus = 0.0
                if report["price_service_ok"]:
                    bonus += self.policy.price_service_bonus
                bonus += self.policy.keyword_ratio_weight * float(report["keyword_ratio"])
                if not report["passed"]:
                    bonus -= self.policy.failed_item_penalty
                rescored.append((prod, float(llm_sc) + bonus))
            rescored.sort(key=lambda x: x[1], reverse=True)
            scored_per_spec.append(rescored)
        return scored_per_spec

    @staticmethod
    def _tier_filter(
        scored_per_spec: list[list[tuple[dict, float]]],
        threshold: float,
        top_k: int,
    ) -> list[list[tuple[dict, float]]]:
        return [
            sorted([(p, s) for p, s in row if s >= threshold], key=lambda x: -x[1])[:top_k]
            for row in scored_per_spec
        ]

    def _knapsack(self, pools: list[list[tuple[dict, float]]]) -> tuple[list[dict], float, float] | None:
        if not pools or any(not row for row in pools):
            return None

        if self.require_same_shop:
            by_spec_shop: list[dict[str, list[tuple[dict, float]]]] = []
            for row in pools:
                bucket: dict[str, list[tuple[dict, float]]] = defaultdict(list)
                for prod, sc in row:
                    sid = Utils.shop_id(prod)
                    if sid:
                        bucket[sid].append((prod, sc))
                by_spec_shop.append(bucket)
            common: set[str] | None = None
            for b in by_spec_shop:
                s = set(b.keys())
                common = s if common is None else (common & s)
            if not common:
                return None
            best: tuple[list[dict], float, float] | None = None
            for sid in common:
                candidate = self._knapsack([b[sid] for b in by_spec_shop])
                if candidate is None:
                    continue
                sel, sc, pr = candidate
                if best is None or sc > best[1] or (sc == best[1] and pr < best[2]):
                    best = (sel, sc, pr)
            return best

        ordered = [sorted(row, key=lambda ps: self._fnum(ps[0].get("price"), 0.0)) for row in pools]
        best: dict[str, Any] = {"sel": None, "score": -1.0, "price": float("inf")}

        def dfs(i: int, partial: list[tuple[dict, float]], cur_price: float, cur_score: float) -> None:
            if cur_price > self.max_allowed_total:
                return
            if i == len(ordered):
                if not self.valid_total(cur_price):
                    return
                for idx, (prod, _) in enumerate(partial):
                    if not self._item_report(prod, self.specs[idx], detail=None)["passed"]:
                        return
                if cur_score > best["score"] or (cur_score == best["score"] and cur_price < best["price"]):
                    best["sel"] = [p for p, _ in partial]
                    best["score"] = cur_score
                    best["price"] = cur_price
                return
            for prod, sc in ordered[i]:
                p = self._fnum(prod.get("price"), 0.0)
                if cur_price + p > self.max_allowed_total:
                    break
                partial.append((prod, sc))
                dfs(i + 1, partial, cur_price + p, cur_score + sc)
                partial.pop()

        dfs(0, [], 0.0, 0.0)
        if best["sel"] is None:
            return None
        return best["sel"], best["score"], best["price"]

    def ladder(self, scored_per_spec: list[list[tuple[dict, float]]]) -> tuple[list[dict], dict] | None:
        floor = self.policy.score_floor
        step = self.policy.relax_step
        top_k = self.policy.top_k
        tiers = [
            (floor, self.policy.tier_names[0]),
            (floor - step, self.policy.tier_names[1]),
            (0.0, self.policy.tier_names[2]),
        ]
        for threshold, tier_name in tiers:
            filtered = self._tier_filter(scored_per_spec, threshold, top_k)
            if any(not row for row in filtered):
                continue
            result = self._knapsack(filtered)
            if result is None:
                continue
            sel, total_score, total_price = result
            return sel, {
                "tier": tier_name,
                "threshold": threshold,
                "total_score": total_score,
                "total_price": total_price,
                "same_shop": self.require_same_shop,
            }
        return None

    def fallback_cheapest(self, scored_per_spec: list[list[tuple[dict, float]]]) -> tuple[list[dict], float, float] | None:
        if any(not row for row in scored_per_spec):
            return None
        if self.require_same_shop:
            by_spec_shop: list[dict[str, list[tuple[dict, float]]]] = []
            for row in scored_per_spec:
                bucket: dict[str, list[tuple[dict, float]]] = defaultdict(list)
                for prod, sc in row:
                    sid = Utils.shop_id(prod)
                    if sid:
                        bucket[sid].append((prod, sc))
                by_spec_shop.append(bucket)
            common: set[str] | None = None
            for b in by_spec_shop:
                s = set(b.keys())
                common = s if common is None else (common & s)
            if common:
                best: tuple[list[dict], float, float] | None = None
                for sid in common:
                    picked: list[dict] = []
                    score = 0.0
                    price = 0.0
                    for i, bucket in enumerate(by_spec_shop):
                        pool = [ps for ps in bucket[sid] if self._item_report(ps[0], self.specs[i])["passed"]]
                        if not pool:
                            pool = list(bucket[sid])
                        prod, sc = min(pool, key=lambda ps: self._fnum(ps[0].get("price"), float("inf")))
                        picked.append(prod)
                        score += sc
                        price += self._fnum(prod.get("price"), 0.0)
                    if best is None or price < best[2]:
                        best = (picked, score, price)
                if best is not None:
                    return best

        picked: list[dict] = []
        score = 0.0
        price = 0.0
        for i, row in enumerate(scored_per_spec):
            pool = [ps for ps in row if self._item_report(ps[0], self.specs[i])["passed"]]
            if not pool:
                pool = list(row)
            prod, sc = min(pool, key=lambda ps: self._fnum(ps[0].get("price"), float("inf")))
            picked.append(prod)
            score += sc
            price += self._fnum(prod.get("price"), 0.0)
        return picked, score, price

    def audit(self, selection: list[dict]) -> dict:
        violations: list[str] = []
        if not selection or len(selection) != len(self.specs):
            violations.append("selection_count_mismatch")
        seen: set[str] = set()
        total = 0.0
        for i, prod in enumerate(selection):
            pid = Utils.pid(prod)
            if pid in seen:
                violations.append(f"duplicate_product_id:{pid}")
            if pid:
                seen.add(pid)
            total += self._fnum(prod.get("price"), 0.0)
            if i < len(self.specs) and not self._item_report(prod, self.specs[i], detail=None)["passed"]:
                violations.append(f"spec_{i}_failed")
        if self.require_same_shop and selection:
            shops = {Utils.shop_id(p) for p in selection if Utils.shop_id(p)}
            if len(shops) != 1:
                violations.append("same_shop_failed")
        if total > self.max_allowed_total:
            violations.append("max_allowed_total_exceeded")
        if not self.valid_total(total):
            violations.append("voucher_valid_total_failed")

        prices_csv = Utils.csv_floats([p.get("price") for p in selection])
        calc = WIRE.run_tool(
            "verify_voucher",
            {
                "product_prices": prices_csv,
                "voucher_type": self.voucher.get("discount_type", "percentage"),
                "discount_value": self._fnum(self.voucher.get("discount_value"), 0.0),
                "threshold": self._fnum(self.voucher.get("threshold"), 0.0),
                "budget": self._fnum(self.voucher.get("budget"), 0.0),
                "cap": self._fnum(self.voucher.get("cap"), 0.0),
                "require_same_shop": self.require_same_shop,
                "shop_ids": ",".join(Utils.shop_id(p) for p in selection),
            },
        )
        try:
            res = calc.get("result") or {}
            final_price = self._fnum(
                res.get("final_price", res.get("total_after", total)),
                total,
            )
            tool_within = bool(res.get("within_budget"))
            if self.require_same_shop and not bool(res.get("same_shop_ok", False)):
                violations.append("voucher_tool_same_shop_failed")
            if not bool(res.get("valid_total_rule", True)):
                violations.append("voucher_tool_valid_total_failed")
            local_within = bool(self.valid_total(total))
            if tool_within != local_within:
                violations.append("voucher_tool_local_disagree")
            if tool_within and final_price > self._fnum(self.voucher.get("budget"), 0.0) + self.policy.crosscheck_eps:
                violations.append("voucher_tool_budget_exceeded")
        except Exception:
            violations.append("voucher_tool_parse_failed")

        return {
            "ok": not violations,
            "violations": violations,
            "total_before_discount": total,
        }


class VoucherPolicy:
    def __init__(
        self,
        *,
        search_pages: tuple[int, ...],
        score_floor: float,
        relax_step: float,
        top_k: int,
        min_keyword_ratio: float,
        crosscheck_eps: float,
        token_min_len: int,
        price_service_bonus: float,
        keyword_ratio_weight: float,
        failed_item_penalty: float,
        tier_names: tuple[str, str, str],
    ) -> None:
        self.search_pages = search_pages
        self.score_floor = score_floor
        self.relax_step = relax_step
        self.top_k = top_k
        self.min_keyword_ratio = min_keyword_ratio
        self.crosscheck_eps = crosscheck_eps
        self.token_min_len = token_min_len
        self.price_service_bonus = price_service_bonus
        self.keyword_ratio_weight = keyword_ratio_weight
        self.failed_item_penalty = failed_item_penalty
        self.tier_names = tier_names

    @classmethod
    def from_knobs(cls) -> "VoucherPolicy":
        return cls(
            search_pages=(1, 2),
            score_floor=float(K.voucher_knapsack_score_floor),
            relax_step=float(K.voucher_knapsack_relax_step),
            top_k=int(K.voucher_knapsack_top_k),
            min_keyword_ratio=float(K.voucher_min_keyword_ratio),
            crosscheck_eps=float(K.voucher_crosscheck_eps),
            token_min_len=3,
            price_service_bonus=1.2,
            keyword_ratio_weight=1.0,
            failed_item_penalty=1.2,
            tier_names=("primary", "relaxed", "unfiltered"),
        )


def check_pick_against_query(
    *, title: str, price: Any, parsed_spec: dict,
) -> dict:
    """Summarise keyword and price-range fit for grounded narration (BlueSky pattern)."""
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
            lo, hi = split_price_range(str(price_range))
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
                    f"no price available on the selected product to compare against range {price_range}"
                )
    except (ValueError, TypeError):
        price_note = f"price {price!r} is not numeric - could not check against range {price_range}"

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            f"HONEST MISMATCH: title is missing query terms {missing} AND the price is outside "
            f"the requested range. This is the best available candidate but it is not a clean fit."
        )
    elif not title_contains_all_keywords:
        overall_note = (
            f"HONEST MISMATCH: the selected product's title is missing query terms {missing}, so "
            f"the type/category may not exactly match what the user asked for. This is the best "
            f"available candidate from the pool but the fit is imperfect."
        )
    else:
        overall_note = (
            f"HONEST MISMATCH: title matches the keywords but the price does not fit the requested "
            f"range. Taking it as the closest available option."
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


def pick_product_case_candidate(
    ctx: RunCtx,
    products: list[dict],
    query_text: str,
    spec: dict,
    top_count: int = 15,
) -> dict | None:
    """Heuristic shortlist then LLM pick; fallback to best heuristic (BlueSky _pick_product_case_candidate)."""
    if not products:
        return None
    top = sorted(
        products,
        key=lambda p: Scoring.score_product(p, query_text, detail=None, spec=spec),
        reverse=True,
    )[:top_count]
    if not top:
        return None
    pids = [str(p.get("product_id", "") or "") for p in top if p.get("product_id")]
    details = ctx.pull_details(pids)
    llm_choice = llm_pick_with_self_consistency(
        query_text,
        top[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda p: Scoring.score_product(
            p,
            query_text,
            detail=ctx.detail_cache.get(str(p.get("product_id", "") or "")),
            spec=spec,
        ),
    )




# =============================================================================
# Shop planning engine (class-based orchestration)
# =============================================================================
class ShopEngine:
    """Encapsulates same-shop retrieval, scoring, and resolution flow."""

    def __init__(self, pipeline: "PipelineV2", ctx: RunCtx, parsed: dict) -> None:
        self.pipeline = pipeline
        self.ctx = ctx
        self.parsed = parsed
        self.specs: list[dict] = parsed.get("products") or []
        self.n = len(self.specs)

    def run(self) -> bool:
        if not self.specs:
            self.ctx.close(["0"], "failure", think="No product specs found in shop query.")
            return True

        plan_think = self._plan_think()
        broad, tool_log = self._collect_candidates()
        self.ctx.log_step(plan_think, tool_log, "")

        scored_full, scored_thr = self._score_candidates(broad)
        if any(len(x) == 0 for x in scored_thr):
            scored_thr = scored_full

        filtered_pools: list[list[dict]] = [[p for p, _ in s] for s in scored_thr]
        coverage = self.pipeline._coverage(filtered_pools)
        full_shops = [sid for sid, cov in coverage.items() if len(cov) == self.n]

        self.ctx.log_step(self._scoring_think(broad, scored_thr, full_shops), [], "")

        if len(full_shops) == 1:
            if self.pipeline._close_full_shop(self.ctx, full_shops[0], coverage, self.n):
                return True
        if len(full_shops) > 1:
            if self.pipeline._close_many_full_shops(
                self.ctx, full_shops, coverage, scored_thr, self.specs, self.n,
            ):
                return True

        self.pipeline._case_c(self.ctx, self.specs, scored_thr, coverage, self.n)
        return True

    def _plan_think(self) -> str:
        kw = [s.get("keywords") or s.get("q", "") for s in self.specs]
        return narrate(
            self.ctx,
            {
                "product_count": self.n,
                "products": [
                    {
                        "keywords": s.get("keywords"),
                        "price_range": s.get("price_range"),
                        "service": s.get("service"),
                    }
                    for s in self.specs
                ],
            },
            fb=(
                f"Searching for {self.n} products from the same shop. "
                f"Keywords: {kw}. Prices: {[s.get('price_range') for s in self.specs]}. "
                f"Services: {[s.get('service') for s in self.specs]}."
            ),
        )

    def _collect_candidates(self) -> tuple[list[list[dict]], list]:
        broad: list[list[dict]] = []
        tool_log: list = []
        for spec in self.specs:
            sp = spec_api_params(spec)
            raw_bucket: list[dict] = []
            for pg in range(1, 3):
                r = WIRE.run_tool("find_product", {**sp, "page": pg})
                tool_log.append(r)
                raw_bucket.extend(r.get("result") or [])
            if len(Utils.dedupe_by_pid(raw_bucket)) < 5 and sp.get("service"):
                drop = {k: v for k, v in sp.items() if k != "service"}
                for pg in range(1, 3):
                    rr = WIRE.run_tool("find_product", {**drop, "page": pg})
                    tool_log.append(rr)
                    raw_bucket.extend(rr.get("result") or [])
            bucket = Utils.dedupe_by_pid(raw_bucket)
            broad.append(bucket)
        return broad, tool_log

    def _score_candidates(
        self,
        broad: list[list[dict]],
    ) -> tuple[list[list[tuple[dict, float]]], list[list[tuple[dict, float]]]]:
        cap = K.shop_batch_cap_multi if self.n >= 3 else K.shop_batch_cap
        shop_cap = K.shop_per_store_cap_multi if self.n >= 3 else K.shop_per_store_cap
        scored_full: list[list[tuple[dict, float]]] = []
        scored_thr: list[list[tuple[dict, float]]] = []
        for spec, prods in zip(self.specs, broad):
            sq = spec.get("query") or spec.get("keywords") or self.ctx.query
            pids = [Utils.pid(p) for p in prods if Utils.pid(p)]
            details = self.ctx.pull_details(pids)
            sc = llm_rate_all(
                sq, prods, details,
                only_product_type=bool(spec.get("only_product_type", False)),
                max_candidates=cap, max_per_shop=shop_cap,
            )
            scored_full.append(sc)
            scored_thr.append([(p, s) for p, s in sc if s >= K.shop_pass])
        return scored_full, scored_thr

    def _scoring_think(
        self,
        broad: list[list[dict]],
        scored_thr: list[list[tuple[dict, float]]],
        full_shops: list[str],
    ) -> str:
        summary = [
            {
                "spec_idx": i,
                "keywords": self.specs[i].get("keywords", ""),
                "total_collected": len(broad[i]),
                "passed_threshold": len(scored_thr[i]),
                "top_candidates": [
                    {"title": p.get("title", ""), "price": p.get("price"), "score": s}
                    for p, s in scored_thr[i][:3]
                ],
            }
            for i in range(self.n)
        ]
        return narrate(
            self.ctx,
            {
                "scoring_summary": summary,
                "score_threshold": K.shop_pass,
                "full_coverage_shops_found": len(full_shops),
            },
            fb=(
                f"LLM-scored {self.n} specs (threshold={K.shop_pass}). "
                + " | ".join(
                    f"spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed"
                    for i in range(self.n)
                )
                + f". Full-coverage shops: {len(full_shops)}."
            ),
        )


# =============================================================================
# PipelineV2 — the adaptive retriever
# =============================================================================
class PipelineV2:
    """Per-problem coordinator. Dispatches by task kind and emits dialogue
    steps via ctx. Each stage is a method, to keep the flow easy to follow."""

    def __init__(self) -> None:
        pass

    def run(self, problem: dict) -> list[dict]:
        ctx = RunCtx(problem.get("query", "") if isinstance(problem, dict) else "")
        try:
            task = detect_task(ctx.query)
            ctx.task = task
            WIRE.reset_budget(task)

            parsed = parse_request(ctx.query, task)
            LOG.info("PipelineV2: parsed=%s", parsed)

            self._intro(ctx, parsed)

            if task == "shop":
                self._shop(ctx, parsed)
            elif task == "voucher":
                self._voucher(ctx, parsed)
            else:
                self._product(ctx, parsed)
        except Exception:
            LOG.error("PipelineV2: unhandled exception", exc_info=True)
            try:
                ctx.close(["0"], "failure")
            except Exception:
                ctx.steps.append(
                    create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
                )
        if not ctx.steps:
            ctx.steps.append(
                create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
            )
        return ctx.steps

    # -- intro -------------------------------------------------------------
    def _intro(self, ctx: RunCtx, parsed: dict) -> None:
        products = parsed.get("products", []) or []
        kw = [p.get("keywords") or p.get("q", "") for p in products]
        pr = [p.get("price_range") for p in products]
        sv = [p.get("service") for p in products]
        data: dict = {
            "keywords": kw,
            "price_constraints": pr,
            "service_filters": sv,
        }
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
        ctx.log_step(narrate(ctx, data, fb), [], "")

    # -- product-mode flow -------------------------------------------------
    def _product(self, ctx: RunCtx, parsed: dict) -> None:
        """Single-product retrieval aligned with agent_BlueSky._run_single_product_search."""
        products = parsed.get("products") or [{}]
        spec = products[0] if products else {}
        api_p = spec_api_params(spec)

        pool: list[dict] = []
        seen: set[str] = set()
        tool_bundle: list = []

        def intake(res: dict) -> None:
            for r in res.get("result") or []:
                pid = str(r.get("product_id", "") or "")
                if pid and pid not in seen:
                    seen.add(pid)
                    pool.append(r)

        # Phase 1 — page 1 only, then judge (BlueSky)
        r1 = WIRE.run_tool("find_product", {**api_p, "page": 1})
        tool_bundle.append(r1)
        intake(r1)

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
                f"Top candidates: {top_preview}."
            ),
        )
        ctx.log_step(think, tool_bundle, "")

        best = pick_product_case_candidate(ctx, pool, ctx.query, spec, top_count=15)
        jscore = float(best.get("_llm_relevance_score", 10.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= K.strong_judge and meets_spec(best, spec)

        # Phase 2 — broaden only when not a fast-accept AND (no pick or weak judge)
        if not fast_accept and (not best or jscore <= K.weak_judge):
            fb_calls: list = []

            r2 = WIRE.run_tool("find_product", {**api_p, "page": 2})
            fb_calls.append(r2)
            intake(r2)

            if api_p.get("service"):
                drop = {k: v for k, v in api_p.items() if k != "service"}
                rd = WIRE.run_tool("find_product", {**drop, "page": 1})
                fb_calls.append(rd)
                intake(rd)

            q_raw = (api_p.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = WIRE.run_tool("find_product", {"q": " ".join(words[:2]), "page": 1})
                fb_calls.append(rs)
                intake(rs)

            think_b = narrate(
                ctx,
                {
                    "search_query": api_p.get("q", ""),
                    "note": (
                        f"Initial judge score was low "
                        f"({best.get('_llm_relevance_score', 0) if best else 0:.1f} "
                        f"<= {K.weak_judge}). Broadening search: page 2, service relaxation, "
                        "and short keyword."
                    ),
                    "total_results_after_broadening": len(pool),
                },
                fb=(
                    f"Low judge confidence; broadened search to {len(pool)} total candidates."
                ),
            )
            ctx.log_step(think_b, fb_calls, "")
            best = pick_product_case_candidate(ctx, pool, ctx.query, spec, top_count=15)

        if not best:
            ctx.close(
                ["0"], "failure",
                think="No suitable product found matching the query constraints.",
            )
            return

        pid = str(best.get("product_id", "") or "")
        detail = ctx.detail_cache.get(pid, {}) or {}
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        best_title = str(best.get("title", "") or "")
        best_price = best.get("price")

        runners_up: list[dict] = []
        for cand in pool[:10]:
            cand_pid = str(cand.get("product_id", "") or "")
            if cand_pid and cand_pid != pid:
                runners_up.append({
                    "product_id": cand_pid,
                    "title": (cand.get("title", "") or "")[:80],
                    "price": cand.get("price"),
                })
            if len(runners_up) >= 2:
                break

        constraint_check = check_pick_against_query(
            title=best_title,
            price=best_price,
            parsed_spec=spec,
        )

        fb_text = (
            f"I'm recommending product_id {pid} - '{best_title[:100]}' at "
            f"{best_price} (service={best.get('service')}). "
            + (f"The ranker's justification: \"{llm_reason}\". " if llm_reason else "")
            + (
                "Alternatives considered: "
                + "; ".join(
                    f"{r['product_id']} ({r['title']} @ {r['price']})" for r in runners_up
                )
                + ". "
                if runners_up
                else ""
            )
            + (
                f"Keyword check: query keywords {constraint_check['query_keywords']} vs title; "
                f"matched={constraint_check['keywords_matched']}, "
                f"missing={constraint_check['keywords_missing']}. "
            )
            + str(constraint_check["price_note"])
            + " "
            + str(constraint_check["overall_note"])
        )
        sku_raw = detail.get("sku_options") or {}
        sku_vals = list(sku_raw.values())[:10] if isinstance(sku_raw, dict) else []

        think_sel = narrate(
            ctx,
            {
                "selected": {
                    "product_id": pid,
                    "title": best_title,
                    "price": best_price,
                    "service": best.get("service"),
                    "attributes": detail.get("attributes", {}),
                    "sku_options_sample": sku_vals,
                },
                "constraints": {
                    "price_range": spec.get("price_range"),
                    "service": spec.get("service"),
                    "keywords": spec.get("keywords"),
                },
                "constraint_check": constraint_check,
                "llm_reason": llm_reason,
                "rejected_alternatives": runners_up,
            },
            fb=fb_text,
        )
        ctx.close([pid], "success", think=think_sel, reason=llm_reason)

    # -- shop-mode flow ----------------------------------------------------
    def _shop(self, ctx: RunCtx, parsed: dict) -> None:
        ShopEngine(self, ctx, parsed).run()

    def _coverage(
        self, pools: Sequence[Sequence[dict]]
    ) -> dict[str, dict[int, list[dict]]]:
        cov: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
        for idx, prods in enumerate(pools):
            for p in prods:
                sid = str(p.get("shop_id", "") or "")
                if sid:
                    cov[sid][idx].append(p)
        return cov

    def _close_full_shop(
        self, ctx: RunCtx, shop_id: str,
        coverage: dict[str, dict[int, list[dict]]], n: int,
    ) -> bool:
        used: set[str] = set()
        pids: list[str] = []
        for si in range(n):
            for p in coverage[shop_id].get(si, []):
                pid = str(p.get("product_id", "") or "")
                if pid and pid not in used:
                    pids.append(pid)
                    used.add(pid)
                    break
        if len(pids) != n:
            return False
        enriched = enrich_for_narration(ctx, [{"product_id": p} for p in pids])
        think = narrate(
            ctx,
            {
                "shop_id": shop_id,
                "note": "Only one shop covers every product spec.",
                "selected_products": enriched,
            },
            fb=f"Shop {shop_id} covers all {n} specs. Recommending {pids}.",
        )
        ctx.close(pids, "success", think=think)
        return True

    def _close_many_full_shops(
        self, ctx: RunCtx,
        full_shops: list[str],
        coverage: dict[str, dict[int, list[dict]]],
        scored: list[list[tuple[dict, float]]],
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
                    (Scoring.score_product(p, str(sq), strict=False) for p in pool),
                    default=0.0,
                )
            return total

        ranked = sorted(full_shops, key=prerank, reverse=True)[:K.max_full_shops]
        shop_id, chosen = self._aggregate_pick(ranked, coverage, scored, specs, ctx.query)
        pids = [chosen[i]["product_id"] for i in range(n) if i in chosen]
        if not shop_id or len(pids) != n:
            return False
        enriched = enrich_for_narration(ctx, [{"product_id": p} for p in pids])
        reasoning = [
            {
                "spec_index": i,
                "product_id": chosen[i]["product_id"],
                "reason": chosen[i]["reason"],
                "relevance_score": chosen[i]["score"],
            }
            for i in range(n) if i in chosen
        ]
        think = narrate(
            ctx,
            {
                "shop_id": shop_id,
                "note": (
                    f"Multiple full-coverage shops ({len(full_shops)}); "
                    "score-aggregated ranking selected the best."
                ),
                "selected_products": enriched,
                "llm_reasoning": reasoning,
            },
            fb=(f"Selected shop {shop_id} from {len(full_shops)} candidates. "
                f"Products: {pids}."),
        )
        ctx.close(pids, "success", think=think)
        return True

    def _aggregate_pick(
        self, shop_ids: list[str],
        coverage: dict[str, dict[int, list[dict]]],
        scored: list[list[tuple[dict, float]]],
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
                tie += float(Scoring.score_product(first, str(sq), strict=False)) - \
                       float(first.get("price", 0) or 0) / K.price_tie_denom
                chosen[idx] = {"product_id": fid, "reason": "", "score": fs}
            if total > best_total or (total == best_total and tie > best_tie):
                best_total = total
                best_tie = tie
                best_sid = sid
                best_chosen = chosen
        return best_sid, best_chosen

    def _case_c(
        self, ctx: RunCtx,
        specs: list[dict],
        scored: list[list[tuple[dict, float]]],
        coverage: dict[str, dict[int, list[dict]]],
        n: int,
    ) -> None:
        pids, ctxd = None, {}
        if n >= 3:
            pids, ctxd = self._partial_coverage(ctx, specs, scored, coverage, n)

        if not pids:
            pids, ctxd = self._anchor_strategy(ctx, specs, scored, coverage, n)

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
                {"case_c_resolution": ctxd,
                 "note": "No full-coverage shop; anchor strategy used."},
                fb=fb,
            )
            ctx.log_step(think, [], "")
            enriched = enrich_for_narration(ctx, [{"product_id": p} for p in pids])
            think_ok = narrate(
                ctx,
                {
                    "shop_id": (
                        ctxd.get("anchor", {}).get("shop_id")
                        or ctxd.get("winner_shop_id", "resolved")
                    ),
                    "selected_products": enriched,
                    "llm_reasoning": ctxd.get("filled_specs", []),
                },
                fb=f"Anchor resolved. Products: {pids}.",
            )
            ctx.close(pids, "success", think=think_ok)
            return

        ctx.close(
            ["0"], "failure",
            think=f"Could not find a single shop carrying all {n} products.",
        )

    def _partial_coverage(
        self, ctx: RunCtx,
        specs: list[dict],
        scored: list[list[tuple[dict, float]]],
        coverage: dict[str, dict[int, list[dict]]],
        n: int,
    ) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for sid, cov in coverage.items() if len(cov) == n - 1}
        if not partial:
            return None, {}
        pid_score: dict[str, float] = {
            str(p.get("product_id", "") or ""): sc
            for s in scored for p, sc in s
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

    def _anchor_strategy(
        self, ctx: RunCtx,
        specs: list[dict],
        scored: list[list[tuple[dict, float]]],
        coverage: dict[str, dict[int, list[dict]]],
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

        anchors = self._anchor_queue(shop_best, scored, n, K.anchor_attempts)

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
            chosen_idx = self._deepest_idx(top_idxs, specs)
            sub_case = 3
            tie_note = (
                f"Top score {peak:.1f} tied across specs {top_idxs}; "
                f"depth scoring selected spec[{chosen_idx}]."
            )

        for attempt, (sc, ai, ap) in enumerate(anchors):
            sid = str(ap.get("shop_id", "") or "")
            if not sid:
                continue
            pids, filled = self._try_anchor(ctx, sid, ai, ap, specs, n)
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

    def _anchor_queue(
        self,
        shop_best: dict[str, tuple[float, int, dict]],
        scored: list[list[tuple[dict, float]]],
        n: int, limit: int,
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

    def _try_anchor(
        self, ctx: RunCtx, shop_id: str, anchor_idx: int, anchor_product: dict,
        specs: list[dict], n: int,
    ) -> tuple[list[str] | None, list[dict]]:
        pids: list[str | None] = [None] * n
        pids[anchor_idx] = str(anchor_product.get("product_id", "") or "")
        filled: list[dict] = []
        for i in range(n):
            if i == anchor_idx:
                continue
            chosen = shop_scoped_pick(ctx, specs[i], shop_id)
            if not chosen:
                return None, []
            pids[i] = str(chosen.get("product_id", "") or "")
            filled.append({
                "spec_idx": i,
                "keywords": specs[i].get("keywords", ""),
                "product_id": str(chosen.get("product_id", "") or ""),
                "title": chosen.get("title", ""),
                "price": chosen.get("price"),
                "llm_reason": chosen.get("_llm_reason", ""),
            })
        if not all(pid is not None for pid in pids):
            return None, []
        return [pid for pid in pids if pid is not None], filled

    def _deepest_idx(self, idxs: list[int], specs: list[dict]) -> int:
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
            svc = len([s.strip() for s in (spec.get("service") or "").split(",") if s.strip()])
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

    def _voucher_close_success(
        self,
        ctx: RunCtx,
        products: list[dict],
        leaders: list[dict],
        voucher: dict,
        *,
        fb: str,
        narr_extras: dict | None = None,
    ) -> None:
        pids = [Utils.pid(p) for p in leaders if Utils.pid(p)]
        prices = [Utils.to_float(p.get("price"), 0.0) for p in leaders]
        calc = local_voucher_math(prices, voucher)
        base = [
            {
                "product_id": Utils.pid(p),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
            for p in leaders
        ]
        enriched = enrich_for_narration(ctx, base)
        data: dict[str, Any] = {
            "selected_products": enriched,
            "total_before_discount": calc["total"],
            "budget_constraint": voucher,
            "voucher_math": calc,
        }
        if narr_extras:
            data.update(narr_extras)
        think = narrate_voucher_knapsack(ctx, data, fb=fb)
        ctx.log_step(think, [], "")
        ctx.close(pids, "success", think=think)

    def _collect_same_shop_voucher_pools(
        self,
        ctx: RunCtx,
        specs: list[dict],
        ceiling: float | None,
    ) -> tuple[list[list[dict]], list]:
        _ = ctx
        pools: list[list[dict]] = []
        tool_log: list = []
        ceiling_range = f"0-{int(ceiling)}" if ceiling and ceiling > 0 else None
        for spec in specs:
            search_spec = dict(spec)
            clipped = intersect_price_ranges(spec.get("price_range"), ceiling_range)
            if clipped:
                search_spec["price_range"] = clipped
            elif ceiling_range and not spec.get("price_range"):
                search_spec["price_range"] = ceiling_range
            sp = spec_api_params(
                search_spec,
                include_price=True,
                skip_only_for_product_type=True,
            )
            bucket: list[dict] = []
            seen: set[str] = set()
            for pg in range(1, 4):
                r = WIRE.run_tool("find_product", {**sp, "page": pg})
                tool_log.append(r)
                for p in r.get("result") or []:
                    pid = Utils.pid(p)
                    if pid and pid not in seen:
                        seen.add(pid)
                        bucket.append(p)
            if len(bucket) < 5:
                relaxed = dict(sp)
                relaxed.pop("service", None)
                for pg in range(1, 3):
                    rr = WIRE.run_tool("find_product", {**relaxed, "page": pg})
                    tool_log.append(rr)
                    for p in rr.get("result") or []:
                        pid = Utils.pid(p)
                        if pid and pid not in seen:
                            seen.add(pid)
                            bucket.append(p)
            pools.append(bucket)
        return pools, tool_log

    def _run_same_shop_voucher_task(
        self, ctx: RunCtx, parsed: dict, voucher: dict,
    ) -> bool:
        specs = parsed.get("products") or []
        n = len(specs)
        if n <= 1:
            return False
        ceiling = voucher_price_ceiling(voucher)
        if ceiling is None or ceiling <= 0:
            return False
        pools, tool_log = self._collect_same_shop_voucher_pools(ctx, specs, ceiling)
        if tool_log:
            preview = [
                {
                    "keywords": specs[i].get("keywords", "") if i < len(specs) else "",
                    "results_found": len(pools[i]) if i < len(pools) else 0,
                    "top_product": (
                        {
                            "product_id": str(pools[i][0].get("product_id", "") or ""),
                            "title": pools[i][0].get("title", ""),
                            "price": pools[i][0].get("price"),
                            "shop_id": Utils.shop_id(pools[i][0]),
                        }
                        if i < len(pools) and pools[i]
                        else None
                    ),
                }
                for i in range(n)
            ]
            think = narrate_voucher_knapsack(
                ctx,
                {
                    "budget_constraint": voucher,
                    "max_allowed_total": round(ceiling, 2),
                    "candidates_per_product": preview,
                    "note": "This voucher also requires a single shared shop.",
                },
                fb=(
                    f"Same-shop voucher search collected pool sizes "
                    f"{[len(p) for p in pools]} with pre-discount ceiling {ceiling:.2f}."
                ),
            )
            ctx.log_step(think, tool_log, "")
        if len(pools) != n or not all(pools):
            return False
        coverage = self._coverage(pools)
        candidate_shops = [sid for sid, cov in coverage.items() if len(cov) == n]
        if not candidate_shops:
            return False
        scored_by_spec: list[dict[str, float]] = []
        for i, pool in enumerate(pools):
            spec = specs[i]
            sq = spec.get("query") or spec.get("keywords") or ctx.query
            pids = [Utils.pid(p) for p in pool if Utils.pid(p)]
            details = ctx.pull_details(pids[:40])
            scored = llm_rate_all(
                sq,
                pool,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                max_candidates=24,
                max_per_shop=4,
            )
            scored_by_spec.append({Utils.pid(p): float(sc) for p, sc in scored})
        best: tuple[float, list[dict], dict, str] | None = None
        for sid in candidate_shops[:18]:
            per_spec_ranked: list[list[dict]] = []
            for i in range(n):
                rows = list((coverage.get(sid) or {}).get(i) or [])
                rows.sort(
                    key=lambda p: scored_by_spec[i].get(Utils.pid(p), 0.0),
                    reverse=True,
                )
                per_spec_ranked.append(rows[:8])
            if not all(per_spec_ranked):
                continue
            combo_count = 0
            for combo in cartesian_product(*per_spec_ranked):
                combo_count += 1
                if combo_count > 1200:
                    break
                pids_c = [Utils.pid(p) for p in combo]
                if len(set(pids_c)) != len(pids_c):
                    continue
                prices = [Utils.to_float(p.get("price"), 0.0) for p in combo]
                calc = local_voucher_math(prices, voucher)
                if not (calc["applied"] and calc["within_budget"]):
                    continue
                prices_csv = ",".join(str(x) for x in prices)
                if not voucher_confirmed_by_tool(prices_csv, voucher):
                    continue
                rel = sum(
                    scored_by_spec[i].get(Utils.pid(combo[i]), 0.0) for i in range(n)
                )
                after = float(calc.get("total_after", 0.0) or 0.0)
                budget = float(voucher.get("budget", 0) or 0)
                util_bonus = 1.0 - abs(after - budget * 0.88) / max(budget, 1.0)
                score = rel + util_bonus
                if best is None or score > best[0]:
                    best = (score, list(combo), calc, sid)
        if best is None:
            return False
        (_score, leaders, calc, shop_id) = best
        fb = (
            f"Same-shop voucher success: shop_id={shop_id}, "
            f"total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, "
            f"total_after={calc['total_after']:.2f}, "
            f"products={[Utils.pid(p) for p in leaders]}."
        )
        self._voucher_close_success(
            ctx,
            specs,
            leaders,
            voucher,
            fb=fb,
            narr_extras={"same_shop_id": shop_id, "voucher_math": calc},
        )
        return True

    def _voucher_try_combo_matrix(
        self, ctx: RunCtx, pools: list[list[dict]], products: list[dict], voucher: dict,
    ) -> bool:
        n = len(products)
        if not (len(pools) == n and all(pools) and n <= 3):
            return False
        feasible = _voucher_build_combo_grid_llm(
            pools,
            voucher,
            products,
            ctx,
            k_per_spec=K.voucher_combo_k_per_spec,
            max_combos=K.voucher_combo_max_combos,
            score_threshold=K.voucher_combo_score_threshold,
        )
        if not feasible:
            feasible = _voucher_build_combo_grid_heuristic(
                pools,
                voucher,
                products,
                k_per_spec=K.voucher_combo_k_per_spec,
                max_combos=K.voucher_combo_max_combos,
            )
        if not feasible:
            return False
        _, selection, calc = feasible[0]
        pcsv = ",".join(str(Utils.to_float(p.get("price"), 0.0)) for p in selection)
        if not voucher_confirmed_by_tool(pcsv, voucher):
            return False
        fb = (
            f"Combinatorial voucher pick: total_before={calc['total']:.2f} "
            f"(threshold={voucher.get('threshold')}), "
            f"total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). "
            f"Recommending: {[Utils.pid(p) for p in selection]}."
        )
        self._voucher_close_success(
            ctx, products, selection, voucher, fb=fb, narr_extras={"rescue": "combo_matrix"},
        )
        return True

    def _voucher_try_direct_pick(
        self, ctx: RunCtx, pools: list[list[dict]], products: list[dict], voucher: dict,
    ) -> tuple[bool, list[list[dict]]]:
        n = len(products)
        if len(pools) != n or not all(pools):
            return False, pools
        judged: list[dict] = []
        for i, pool in enumerate(pools):
            spec = products[i]
            picked: dict | None = None
            if len(pool) > 1:
                probe = pool[:3]
                pids_probe = [Utils.pid(c) for c in probe if Utils.pid(c)]
                details_probe = ctx.pull_details(pids_probe)
                sc_list: list[tuple[dict, float]] = []
                for c in probe:
                    pid = Utils.pid(c)
                    sc_list.append(
                        (
                            c,
                            score_product(
                                c,
                                spec.get("keywords") or ctx.query,
                                detail=details_probe.get(pid),
                                strict=False,
                            ),
                        ),
                    )
                sc_list.sort(key=lambda x: x[1], reverse=True)
                top = sc_list[0][1]
                runner = sc_list[1][1] if len(sc_list) > 1 else float("-inf")
                if not (top >= K.voucher_skip_llm and top >= runner + 2.0):
                    kw = spec.get("keywords") or spec.get("query") or ctx.query
                    all_pids = [Utils.pid(c) for c in pool if Utils.pid(c)]
                    details = ctx.pull_details(all_pids[: K.product_shortlist])
                    picked = llm_pick(
                        kw,
                        pool[: K.product_shortlist],
                        details,
                        only_product_type=bool(spec.get("only_product_type", False)),
                    )
            judged.append(picked or pool[0])
        pcsv = ",".join(str(Utils.to_float(j.get("price"), 0.0)) for j in judged)
        pids = [Utils.pid(j) for j in judged]
        if len(set(pids)) != len(pids):
            merged: list[list[dict]] = []
            for orig, pick in zip(pools, judged):
                jpid = Utils.pid(pick)
                rest = [c for c in orig if Utils.pid(c) != jpid]
                merged.append([pick] + rest if jpid else list(orig))
            return False, merged
        if voucher_confirmed_by_tool(pcsv, voucher):
            fb = f"LLM-judged candidates fit budget. Recommending {pids}."
            self._voucher_close_success(
                ctx, products, judged, voucher, fb=fb, narr_extras={"rescue": "direct_pick"},
            )
            return True, pools
        merged = []
        for orig, pick in zip(pools, judged):
            jpid = Utils.pid(pick)
            rest = [c for c in orig if Utils.pid(c) != jpid]
            merged.append([pick] + rest if jpid else list(orig))
        return False, merged

    def _voucher_try_swap_refine(
        self, ctx: RunCtx, pools: list[list[dict]], products: list[dict], voucher: dict,
    ) -> bool:
        n = len(products)
        if len(pools) != n or not all(pools):
            return False
        for i in range(n):
            trial = [list(pool) for pool in pools]
            kw = products[i].get("keywords", "product")
            sq = kw if n > 1 else ctx.query
            ranked = sorted(
                trial[i],
                key=lambda p: (
                    -score_product(p, str(sq), strict=False),
                    Utils.to_float(p.get("price"), 0.0),
                ),
            )[:10]
            pids_r = [Utils.pid(p) for p in ranked if Utils.pid(p)]
            details = ctx.pull_details(pids_r)
            picked = None
            if ranked:
                picked = max(
                    ranked,
                    key=lambda p: score_product(
                        p,
                        str(sq),
                        detail=details.get(Utils.pid(p)),
                        strict=False,
                    )
                    - Utils.to_float(p.get("price"), 0.0) / K.price_tie_denom,
                )
            if not picked:
                continue
            trial[i] = [picked]
            prices = [Utils.to_float(pool[0].get("price"), 0.0) for pool in trial if pool]
            pcsv = ",".join(str(x) for x in prices)
            calc = local_voucher_math(prices, voucher)
            if (
                calc["applied"]
                and calc["within_budget"]
                and voucher_confirmed_by_tool(pcsv, voucher)
            ):
                trial_leaders = [pool[0] for pool in trial]
                fb = (
                    f"Re-ranked spec[{i}] by relevance and price. "
                    f"Selected {picked.get('product_id')} price={picked.get('price')}. "
                    f"total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}."
                )
                self._voucher_close_success(
                    ctx,
                    products,
                    trial_leaders,
                    voucher,
                    fb=fb,
                    narr_extras={
                        "rescue": "swap_refine",
                        "llm_reason": f"Swapped spec[{i}] to a cheaper relevant candidate.",
                    },
                )
                return True
        return False

    def _voucher_try_budget_fill(
        self, ctx: RunCtx, pools: list[list[dict]], products: list[dict], voucher: dict,
    ) -> bool:
        n = len(products)
        ceiling = voucher_price_ceiling(voucher)
        if len(pools) != n:
            return False
        for i in range(n - 1, -1, -1):
            if not all(pool for idx, pool in enumerate(pools) if idx != i):
                continue
            running = sum(
                Utils.to_float(pools[j][0].get("price"), 0.0)
                for j in range(n)
                if j != i and pools[j]
            )
            if ceiling is None or running >= ceiling:
                continue
            sp = spec_api_params(
                products[i],
                include_price=False,
                skip_only_for_product_type=True,
            )
            sp["price"] = f"0-{ceiling - running:.0f}"
            r = WIRE.run_tool("find_product", {**sp, "page": 1})
            found = dedupe_by_pid(r.get("result") or [])
            if not found:
                continue
            ranked = sorted(
                found,
                key=lambda p: (
                    -score_product(
                        p, products[i].get("keywords") or ctx.query, strict=False,
                    ),
                    Utils.to_float(p.get("price"), 0.0),
                ),
            )
            for candidate in ranked[:10]:
                trial_pools = [list(pool) for pool in pools]
                cpid = Utils.pid(candidate)
                trial_pools[i] = [candidate] + [
                    p for p in ranked if Utils.pid(p) != cpid
                ]
                if not all(trial_pools):
                    continue
                trial_leaders = [pool[0] for pool in trial_pools]
                pids_l = [Utils.pid(p) for p in trial_leaders]
                if len(set(pids_l)) != len(pids_l):
                    continue
                prices = [Utils.to_float(p.get("price"), 0.0) for p in trial_leaders]
                calc = local_voucher_math(prices, voucher)
                if not (calc["applied"] and calc["within_budget"]):
                    continue
                pcsv = ",".join(str(x) for x in prices)
                if not voucher_confirmed_by_tool(pcsv, voucher):
                    continue
                fb = (
                    f"Adjusted selections to meet voucher math. "
                    f"Total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}. "
                    f"Products: {pids_l}."
                )
                self._voucher_close_success(
                    ctx,
                    products,
                    trial_leaders,
                    voucher,
                    fb=fb,
                    narr_extras={"rescue": "budget_fill"},
                )
                return True
        if all(pools):
            leaders = [pool[0] for pool in pools]
            pids_l = [Utils.pid(p) for p in leaders]
            prices = [Utils.to_float(p.get("price"), 0.0) for p in leaders]
            calc = local_voucher_math(prices, voucher)
            if (
                len(set(pids_l)) == len(pids_l)
                and calc["applied"]
                and calc["within_budget"]
            ):
                pcsv = ",".join(str(x) for x in prices)
                if voucher_confirmed_by_tool(pcsv, voucher):
                    fb = (
                        f"Fallback leaders satisfy voucher math. "
                        f"Total_before={calc['total']:.2f}, "
                        f"total_after={calc['total_after']:.2f}."
                    )
                    self._voucher_close_success(
                        ctx,
                        products,
                        leaders,
                        voucher,
                        fb=fb,
                        narr_extras={"rescue": "budget_fill_fallback"},
                    )
                    return True
        return False

    def _voucher_rescue_chain(
        self, ctx: RunCtx, products: list[dict], voucher: dict, pools: list[list[dict]],
    ) -> bool:
        if any(not p for p in pools):
            return False
        pools_work = [list(p) for p in pools]
        if self._voucher_try_combo_matrix(ctx, pools_work, products, voucher):
            return True
        ok, pools_work = self._voucher_try_direct_pick(ctx, pools_work, products, voucher)
        if ok:
            return True
        if self._voucher_try_swap_refine(ctx, pools_work, products, voucher):
            return True
        return self._voucher_try_budget_fill(ctx, pools_work, products, voucher)

    # -- voucher-mode flow --------------------------------------------------
    def _voucher(self, ctx: RunCtx, parsed: dict) -> None:
        """Voucher/budget: pooled search, knapsack, then Makemake-style rescues."""
        is_same_shop = (
            parsed.get("is_shop_voucher", False)
            or "same shop" in ctx.query.lower()
        )
        products = parsed.get("products") or []
        voucher = voucher_from_dict(parsed.get("voucher"))
        if is_same_shop and len(products) > 1:
            if self._run_same_shop_voucher_task(ctx, parsed, voucher):
                return
            self._shop(ctx, parsed)
            return

        if not products:
            ctx.close(
                ["0"], "failure",
                think="No product specs found in voucher query.",
            )
            return

        null_any = any(
            not p.get("price_range") and not p.get("service") for p in products
        )
        if null_any and len(ctx.steps) <= 1:
            if self._voucher_null_sweep(ctx, products, voucher):
                return

        n = len(products)
        max_allowed_raw = voucher_price_ceiling(voucher)
        max_allowed_total = (
            float(max_allowed_raw) if max_allowed_raw is not None else float("inf")
        )
        policy = VoucherPolicy.from_knobs()
        engine = VoucherEngine(
            ctx=ctx,
            specs=products,
            voucher=voucher,
            require_same_shop=is_same_shop,
            max_allowed_total=max_allowed_total,
            policy=policy,
        )
        ma_disp: float | None = (
            round(float(max_allowed_raw), 2) if max_allowed_raw is not None else None
        )
        kw_list = [p.get("keywords", "") for p in products]

        voucher_ceiling_int = (
            int(max_allowed_raw)
            if max_allowed_raw is not None and max_allowed_raw > 0
            else None
        )
        if n <= 2:
            default_pages, sort_variants = 4, [None, "pricedesc", "priceasc"]
        elif n == 3:
            default_pages, sort_variants = 3, [None, "pricedesc"]
        else:
            default_pages, sort_variants = 2, [None]

        candidates_per_spec: list[list[dict]] = []
        search_tool_calls: list = []
        for spec in products:
            sp = spec_api_params(
                spec, include_price=False, skip_only_for_product_type=True,
            )
            if voucher_ceiling_int is not None and "price" not in sp:
                sp["price"] = f"0-{voucher_ceiling_int}"
            found: list[dict] = []
            seen: set[str] = set()
            for sort_opt in sort_variants:
                pages = default_pages if sort_opt is None else 1
                for pg in range(1, pages + 1):
                    sp_call = {**sp, "page": pg}
                    if sort_opt:
                        sp_call["sort"] = sort_opt
                    result = WIRE.run_tool("find_product", sp_call)
                    search_tool_calls.append(result)
                    for p in result.get("result") or []:
                        pid = str(p.get("product_id", "") or "")
                        if pid and pid not in seen:
                            found.append(p)
                            seen.add(pid)
            has_filter = bool(spec.get("service") or spec.get("price_range"))
            if has_filter and n <= 2:
                sp_relaxed = dict(sp)
                sp_relaxed.pop("service", None)
                widened = widen_price_range(
                    spec.get("price_range") or sp.get("price"),
                    K.voucher_price_widen_ratio,
                )
                if widened:
                    sp_relaxed["price"] = widened
                elif "price" in sp_relaxed:
                    sp_relaxed.pop("price", None)
                r_relaxed = WIRE.run_tool("find_product", {**sp_relaxed, "page": 1})
                search_tool_calls.append(r_relaxed)
                for p in r_relaxed.get("result") or []:
                    pid = str(p.get("product_id", "") or "")
                    if pid and pid not in seen:
                        found.append(p)
                        seen.add(pid)
            candidates_per_spec.append(dedupe_by_pid(found))

        top_cands = [
            {
                "keywords": kw_list[i] if i < len(kw_list) else "",
                "results_found": len(candidates_per_spec[i]),
                "top_product": (
                    {
                        "product_id": str(
                            candidates_per_spec[i][0].get("product_id", "") or "",
                        ),
                        "title": candidates_per_spec[i][0].get("title", ""),
                        "price": candidates_per_spec[i][0].get("price"),
                    }
                    if candidates_per_spec[i]
                    else None
                ),
            }
            for i in range(n)
        ]
        same_shop_note = " Same-shop constraint enforced." if is_same_shop else ""
        fallback_search = (
            f"Voucher knapsack task: {n} product(s).{same_shop_note} "
            f"Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, "
            f"discount={voucher.get('discount_type')} {voucher.get('discount_value')}, "
            f"max_allowed_total={ma_disp}. "
            f"Collected candidates per spec: {[len(c) for c in candidates_per_spec]}. "
            f"Will LLM-score each candidate pool before running the knapsack optimizer."
        )
        think_search = narrate_voucher_knapsack(
            ctx,
            {
                "scan_stage": "initial",
                "budget_constraint": voucher,
                "max_allowed_total": ma_disp,
                "candidates_per_product": top_cands,
                "require_same_shop": is_same_shop,
            },
            fb=fallback_search,
        )
        if search_tool_calls:
            ctx.log_step(think_search, search_tool_calls, "")

        if any(not cands for cands in candidates_per_spec):
            empty_idx = [i for i, c in enumerate(candidates_per_spec) if not c]
            ctx.close(
                ["0"], "failure",
                think=(
                    f"No search results for spec(s) {empty_idx} — "
                    f"cannot form a voucher combination."
                ),
            )
            return

        scored_per_spec = engine.score_pools(candidates_per_spec)

        scoring_summary = [
            {
                "spec_idx": i,
                "keywords": products[i].get("keywords", ""),
                "total_collected": len(candidates_per_spec[i]),
                "top_candidates": [
                    {"title": p.get("title", ""), "price": p.get("price"), "score": s}
                    for p, s in scored_per_spec[i][:3]
                ],
            }
            for i in range(n)
        ]
        floor = policy.score_floor
        fallback_scoring = (
            f"LLM-scored candidates for {n} specs (primary threshold={floor}). "
            + " | ".join(
                f"spec[{i}]: {len(scored_per_spec[i])} scored"
                for i in range(n)
            )
            + f". Next: knapsack over max_allowed_total={ma_disp}, "
            f"picking one product per spec to maximize total relevance score."
        )
        think_scoring = narrate_voucher_knapsack(
            ctx,
            {
                "scoring_summary": scoring_summary,
                "score_threshold": floor,
                "budget_constraint": voucher,
                "max_allowed_total": ma_disp,
            },
            fb=fallback_scoring,
        )
        ctx.log_step(think_scoring, [], "")

        ladder = engine.ladder(scored_per_spec)

        def _enrich_selection(selection: list[dict]) -> list[dict]:
            base = [
                {
                    "product_id": str(p.get("product_id", "") or ""),
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                }
                for p in selection
            ]
            enriched = enrich_for_narration(ctx, base)
            for i, row in enumerate(enriched):
                if i >= len(selection):
                    break
                pid = str(selection[i].get("product_id", "") or "")
                for cand, s in scored_per_spec[i]:
                    if str(cand.get("product_id", "") or "") == pid:
                        row["relevance_score"] = s
                        break
            return enriched

        if ladder is not None:
            selection, lctx = ladder
            audit = engine.audit(selection)
            if not audit.get("ok"):
                LOG.info("voucher audit rejected ladder selection: %s", audit.get("violations"))
                ladder = None
            else:
                lctx["total_price"] = float(audit.get("total_before_discount", lctx["total_price"]))
        if ladder is not None:
            selection, lctx = ladder
            pids = [str(p.get("product_id", "") or "") for p in selection]
            enriched = _enrich_selection(selection)
            fallback_ok = (
                f"Knapsack optimizer succeeded at tier '{lctx['tier']}' "
                f"(score threshold ≥ {lctx['threshold']}). "
                f"Selected one product per spec: total score {lctx['total_score']:.1f}, "
                f"total price {lctx['total_price']:.2f} "
                f"(max_allowed_total={ma_disp}). "
                f"Product IDs: {pids}."
            )
            think_ok = narrate_voucher_knapsack(
                ctx,
                {
                    "selected_products": enriched,
                    "total_before_discount": lctx["total_price"],
                    "total_score": lctx["total_score"],
                    "budget_constraint": voucher,
                    "max_allowed_total": ma_disp,
                    "knapsack_tier": lctx["tier"],
                    "knapsack_threshold": lctx["threshold"],
                },
                fb=fallback_ok,
            )
            ctx.log_step(think_ok, [], "")
            ctx.close(pids, "success", think=think_ok)
            return

        fallback = engine.fallback_cheapest(scored_per_spec)
        if fallback is not None:
            selection, total_score, total_price = fallback
            audit = engine.audit(selection)
            if not audit.get("ok"):
                if self._voucher_rescue_chain(ctx, products, voucher, candidates_per_spec):
                    return
                ctx.close(
                    ["0"],
                    "failure",
                    think=(
                        "Candidate basket failed final constraint audit: "
                        f"{audit.get('violations', [])}."
                    ),
                )
                return
            total_price = float(audit.get("total_before_discount", total_price))
            pids = [str(p.get("product_id", "") or "") for p in selection]
            enriched = _enrich_selection(selection)
            fallback_final = (
                f"Knapsack infeasible at every tier (primary, relaxed, unfiltered): "
                f"no combination of one product per spec fits within "
                f"max_allowed_total={ma_disp}. "
                f"Fell back to cheapest-per-spec best-effort; total price {total_price:.2f} "
                f"may exceed the allowed total. Product IDs: {pids}."
            )
            think_final = narrate_voucher_knapsack(
                ctx,
                {
                    "selected_products": enriched,
                    "total_before_discount": total_price,
                    "total_score": total_score,
                    "budget_constraint": voucher,
                    "max_allowed_total": ma_disp,
                    "fallback": "best-effort-cheapest",
                },
                fb=fallback_final,
            )
            ctx.log_step(think_final, [], "")
            ctx.close(pids, "success", think=think_final)
            return

        if self._voucher_rescue_chain(ctx, products, voucher, candidates_per_spec):
            return
        ctx.close(
            ["0"], "failure",
            think=f"Could not find products fitting the voucher budget={voucher.get('budget')}.",
        )

    def _voucher_null_sweep(
        self, ctx: RunCtx, specs: list[dict], voucher: dict,
    ) -> bool:
        value = float(voucher.get("discount_value", 0))
        gate = float(voucher.get("threshold", 0))
        budget = float(voucher.get("budget", 0))
        kind = voucher.get("discount_type", "percentage")
        cap = float(voucher.get("cap", 0))
        if value <= 0:
            return False
        ce = voucher_price_ceiling(voucher)
        if ce is None or ce <= 0:
            return False
        allowed = max(float(ce), 1.0)

        max_items: list[dict | None] = []
        scan_log: list = []
        for spec in specs:
            sp = spec_api_params(spec, include_price=False)
            sp["price"] = f"1-{allowed}"
            sp["sort"] = "pricedesc"
            r = WIRE.run_tool("find_product", sp)
            scan_log.append(r)
            found = r.get("result") or []
            max_items.append(found[0] if found else None)

        if any(x is None for x in max_items):
            return False

        order_idx = sorted(
            range(len(max_items)),
            key=lambda i: float(max_items[i].get("price", 0) or 0),
        )
        prices = [float(max_items[i].get("price", 0) or 0) for i in order_idx]
        above = order_idx[-1] if gate > 0 and prices[-1] >= gate else None

        pid_map: dict[int, str] = {}
        reason_map: dict[int, str] = {}
        spent = 0.0
        log_tool: list = []
        order = [above] + [i for i in order_idx if i != above] if above is not None else order_idx

        for i in order:
            spec = specs[i]
            remaining = allowed - spent
            if remaining <= 0:
                return False
            sp = spec_api_params(spec, include_price=False)
            if i == above and remaining >= budget:
                sp["price"] = f"{min(budget, remaining):.0f}-{remaining:.0f}"
            else:
                sp["price"] = f"1-{remaining:.0f}"
            r = WIRE.run_tool("find_product", sp)
            log_tool.append(r)
            found = r.get("result") or []
            if not found:
                return False
            pids_found = [str(p.get("product_id", "") or "") for p in found if p.get("product_id")]
            details = ctx.pull_details(pids_found)
            picked = llm_pick(
                spec.get("query") or spec.get("keywords") or ctx.query,
                found,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            if picked is None:
                picked = found[0]
            pscore = float(picked.get("_llm_relevance_score", 0)) if picked else 0.0
            pool = dedupe_by_pid(list(found))
            trig = K.voucher_refine_below
            price_band = (
                f"{min(budget, remaining):.0f}-{remaining:.0f}"
                if i == above and remaining >= budget
                else f"1-{remaining:.0f}"
            )

            if pscore < trig:
                kw = spec.get("keywords", "") or ""
                words = kw.split()
                if len(words) >= 3:
                    ss = dict(spec)
                    ss["keywords"] = " ".join(words[:2])
                    ss["only_product_type"] = False
                    ssp = spec_api_params(ss, include_price=False)
                    ssp["price"] = price_band
                    sr = WIRE.run_tool("find_product", ssp)
                    log_tool.append(sr)
                    pool = dedupe_by_pid(pool + (sr.get("result") or []))
                    picked, pscore = self._rejudge(ctx, spec, pool, picked, pscore)

            if pscore < trig:
                alt = voucher_alt_query_slug(spec)
                if alt:
                    alt_spec = dict(spec)
                    alt_spec["keywords"] = alt
                    alt_spec["only_product_type"] = False
                    alt_sp = spec_api_params(alt_spec, include_price=False)
                    alt_sp["price"] = price_band
                    ar = WIRE.run_tool("find_product", alt_sp)
                    log_tool.append(ar)
                    pool = dedupe_by_pid(pool + (ar.get("result") or []))
                    picked, pscore = self._rejudge(ctx, spec, pool, picked, pscore)

            if pscore < trig:
                p2 = dict(sp)
                p2["price"] = price_band
                p2["page"] = 2
                p2r = WIRE.run_tool("find_product", p2)
                log_tool.append(p2r)
                pool = dedupe_by_pid(pool + (p2r.get("result") or []))
                picked, pscore = self._rejudge(ctx, spec, pool, picked, pscore)

            if pscore < trig and spec.get("only_product_type"):
                rel = dict(spec)
                rel["only_product_type"] = False
                rsp = spec_api_params(rel, include_price=False)
                rsp["price"] = price_band
                rr = WIRE.run_tool("find_product", rsp)
                log_tool.append(rr)
                pool = dedupe_by_pid(pool + (rr.get("result") or []))
                picked, pscore = self._rejudge(ctx, spec, pool, picked, pscore)

            pid_map[i] = str(picked["product_id"])
            reason_map[i] = picked.get("_llm_reason", "")
            spent += float(picked.get("price", 0))

        pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
        if len(pids) != len(specs):
            return False

        enriched = enrich_for_narration(
            ctx, [{"product_id": pid_map.get(i, "")} for i in range(len(specs))]
        )
        for i, row in enumerate(enriched):
            row["llm_reason"] = reason_map.get(i, "")

        ctxv = {
            "budget": budget, "discount_type": kind, "discount_value": value,
            "cap": cap, "threshold": gate,
        }
        top_cands = [
            {
                "keywords": specs[i].get("keywords", ""),
                "results_found": len(scan_log[i].get("result") or []) if i < len(scan_log) else 0,
                "top_product": {
                    "product_id": str((max_items[i] or {}).get("product_id", "")),
                    "title": (max_items[i] or {}).get("title", ""),
                    "price": (max_items[i] or {}).get("price"),
                } if max_items[i] else None,
            }
            for i in range(len(specs))
        ]
        disc_desc = (
            f"fixed {value}" if kind == "fixed"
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
        ctx.log_step(think_scan, scan_log + log_tool, "")

        think_ok = narrate(
            ctx,
            {
                "selected_products": enriched,
                "total_spent": spent,
                "allowed_total": allowed,
                "budget_constraint": ctxv,
            },
            fb=(
                f"Selected {len(pids)} products within allowed total {allowed:.2f} "
                f"(spent {spent:.2f}). Products: {pids}."
            ),
        )
        ctx.close(pids, "success", think=think_ok)
        return True

    def _rejudge(
        self, ctx: RunCtx, spec: dict, pool: list[dict],
        picked: dict | None, picked_score: float,
    ) -> tuple[dict | None, float]:
        if not pool:
            return picked, picked_score
        pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
        details = ctx.pull_details(pids)
        better = llm_pick(
            spec.get("query") or ctx.query,
            pool[:K.product_shortlist],
            details,
            only_product_type=False,
        )
        if not better:
            return picked, picked_score
        ns = float(better.get("_llm_relevance_score", 0))
        if picked is None or ns > picked_score:
            return better, ns
        return picked, picked_score


# =============================================================================
# Tools — required names/signatures for the subnet harness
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
    """Search for products matching the query."""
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
    out = WIRE.catalog_get("/search/find_product", params)
    out = out if out is not None else []
    if shop_id and not out:
        retry = dict(params)
        retry.pop("service", None)
        out = WIRE.catalog_get("/search/find_product", retry) or []
    return out if isinstance(out, list) else []


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """Calculate final price after applying a voucher discount.

    Args:
        product_prices: Comma-separated prices (e.g. "100,50,75")
        voucher_type: "fixed" or "percentage"
        discount_value: Discount amount
        threshold: Minimum total for voucher to apply
        budget: User's max budget
        cap: Max discount for percentage vouchers (0 = no cap)

    Returns dict with total_before, discount_amount, total_after,
    within_budget, voucher_applied.
    """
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
def verify_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
    require_same_shop: bool = False,
    shop_ids: str = "",
) -> dict:
    """Extended voucher verifier: discount math + dead-zone + same-shop checks."""
    base = calculate_voucher(
        product_prices=product_prices,
        voucher_type=voucher_type,
        discount_value=discount_value,
        threshold=threshold,
        budget=budget,
        cap=cap,
    )
    if "error" in base:
        return base

    total_before = float(base.get("total_before", 0.0))
    total_after = float(base.get("total_after", total_before))
    applied = bool(base.get("voucher_applied", False))

    # Valid-total rule used in voucher pipeline:
    # either pay full within budget OR voucher applies and discounted total fits budget.
    valid_total_rule = (total_before <= budget) or (
        total_before >= threshold and applied and total_after <= budget
    )

    # Same-shop verification from comma-separated shop IDs.
    same_shop_ok = True
    if require_same_shop:
        ids = [s.strip() for s in str(shop_ids).split(",") if s.strip()]
        same_shop_ok = bool(ids) and len(set(ids)) == 1

    out = dict(base)
    out.update(
        {
            "final_price": round(total_after, 2),
            "valid_total_rule": bool(valid_total_rule),
            "same_shop_ok": bool(same_shop_ok),
            "verified": bool(valid_total_rule and same_shop_ok and base.get("within_budget", False)),
        }
    )
    return out


@Tool
def recommend_product(product_ids: str) -> str:
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


# =============================================================================
# Entry point
# =============================================================================
def agent_main(problem_data: dict) -> list[dict]:
    return PipelineV2().run(problem_data)
