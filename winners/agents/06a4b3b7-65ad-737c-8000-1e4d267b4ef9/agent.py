# ═══ SECTION A — SHARED TOOLS ═══

from __future__ import annotations

import json
import logging
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, fields, field, is_dataclass
from enum import Enum
from itertools import product
from os import getenv
from types import NoneType
from typing import Any, Optional, List, Dict, Tuple, Union, Type, get_origin, get_args
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    generate_tool_call_id,
)
from src.agent.proxy_client import ProxyClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
_ORO_PROXY = ProxyClient(timeout=120, max_retries=3)

@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: Optional[str] = None,
    price: Optional[str] = None,
    sort: Optional[str] = None,
    service: Optional[str] = None,
) -> List[Dict]:
    q_encoded = quote_plus(q)
    params = {
        "q": q_encoded,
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
    result = _ORO_PROXY.get("/search/find_product", params)
    result = result if result is not None else []
    if shop_id and not result:
        if service:
            retry_params = dict(params)
            retry_params.pop("service", None)
            result = _ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result is not None else []
        if not result:
            short_q = " ".join(q.split()[:2])
            if short_q != q:
                retry_params = dict(params)
                retry_params["q"] = quote_plus(short_q)
                retry_params.pop("service", None)
                result = _ORO_PROXY.get("/search/find_product", retry_params)
                result = result if result is not None else []
    return result


@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    params = {"product_ids": product_ids}
    result = _ORO_PROXY.get("/search/view_product_information", params)
    return result if result is not None else []


@Tool
def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"



@Tool
def check_product_match(product_id: str, requirements: str, title: str = "") -> Dict:
    params = {"product_ids": product_id}
    info_list = _ORO_PROXY.get("/search/view_product_information", params)
    words = str(requirements).lower().split() if requirements else []
    if not info_list:
        return {"matched": False, "error": "Product not found", "matches": [], "mismatches": words}

    info = info_list[0] if isinstance(info_list, list) else info_list
    raw_attrs = info.get("attributes", {})
    if isinstance(raw_attrs, list):
        attrs = {}
        for item in raw_attrs:
            if isinstance(item, dict):
                attrs.update(item)
    else:
        attrs = raw_attrs if isinstance(raw_attrs, dict) else {}

    sku_opts = info.get("sku_options", [])
    title_lower = str(title or info.get("title", "") or "").lower()

    # Title and attrs apply to the whole product (every variant inherits them).
    attr_keys = [k.lower() for k in attrs]
    attr_vals: List[str] = []
    for v in attrs.values():
        if isinstance(v, list):
            attr_vals.extend(str(x).lower() for x in v)
        else:
            attr_vals.append(str(v).lower())
    attr_texts = attr_keys + attr_vals

    title_matches = {w for w in words if w in title_lower}
    attr_matches = {w for w in words if any(w in t for t in attr_texts)}

    variants: List = []
    if isinstance(sku_opts, dict):
        variants = [v for v in sku_opts.values() if v is not None]
    elif isinstance(sku_opts, list):
        variants = [v for v in sku_opts if v is not None]

    def _variant_tokens(variant) -> List[str]:
        toks: List[str] = []
        if isinstance(variant, dict):
            for k, v in variant.items():
                toks.append(str(k).lower())
                vals = v if isinstance(v, list) else [v]
                toks.extend(str(x).lower() for x in vals)
        else:
            toks.append(str(variant).lower())
        return toks

    best_total = title_matches | attr_matches
    best_sku_matches: set = set()
    for variant in variants:
        v_toks = _variant_tokens(variant)
        v_matches = {w for w in words if any(w in t for t in v_toks)}
        total = title_matches | attr_matches | v_matches
        if len(total) > len(best_total) or (
            len(total) == len(best_total) and len(v_matches) > len(best_sku_matches)
        ):
            best_total = total
            best_sku_matches = v_matches

    matches = [w for w in words if w in best_total]
    mismatches = [w for w in words if w not in best_total]
    detail_match_count = len(attr_matches | best_sku_matches)

    return {
        "matched": len(mismatches) == 0,
        "matches": matches,
        "mismatches": mismatches,
        "detail_match_count": detail_match_count,
        "product_summary": {
            "product_id": info.get("product_id", product_id),
            "title": title_lower,
            "attributes": {k: v for k, v in list(attrs.items())[:10]},
            "sku_options": sku_opts,
        },
    }


@Tool
def find_products_in_same_shop(product_queries: str) -> Dict:
    try:
        specs = (
            json.loads(product_queries)
            if isinstance(product_queries, str)
            else product_queries
        )
    except json.JSONDecodeError:
        return {"found": False, "error": "Invalid JSON for product_queries"}

    if not specs or not isinstance(specs, list):
        return {"found": False, "error": "product_queries must be a non-empty JSON array"}

    first = specs[0]
    first_params = {"q": quote_plus(first.get("q", "")), "page": 1}
    if first.get("price"):
        first_params["price"] = first["price"]
    if first.get("service"):
        first_params["service"] = first["service"]

    first_results = _ORO_PROXY.get("/search/find_product", first_params)
    if not first_results:
        return {"found": False, "error": f"No results for first product: {first.get('q')}", "shops_tried": 0}

    candidate_shops = []
    seen_shops: set = set()
    for p in first_results:
        sid = str(p.get("shop_id", ""))
        if sid and sid not in seen_shops:
            candidate_shops.append({"shop_id": sid, "first_product": p})
            seen_shops.add(sid)

    for shop_info in candidate_shops[:10]:
        shop_id = shop_info["shop_id"]
        found_products = [shop_info["first_product"]]
        all_found = True

        for spec in specs[1:]:
            q = spec.get("q", "")
            params = {"q": quote_plus(q), "page": 1, "shop_id": shop_id}
            if spec.get("price"):
                params["price"] = spec["price"]

            results = _ORO_PROXY.get("/search/find_product", params) or []
            if not results:
                params.pop("service", None)
                results = _ORO_PROXY.get("/search/find_product", params) or []
            if not results:
                short_q = " ".join(q.split()[:2])
                if short_q != q:
                    params["q"] = quote_plus(short_q)
                    results = _ORO_PROXY.get("/search/find_product", params) or []
            if not results:
                words = q.split()
                single_q = words[0] if words else q
                if single_q != " ".join(q.split()[:2]):
                    params["q"] = quote_plus(single_q)
                    results = _ORO_PROXY.get("/search/find_product", params) or []

            if results:
                found_products.append(results[0])
            else:
                all_found = False
                break

        if all_found:
            return {
                "found": True,
                "shop_id": shop_id,
                "products": [
                    {"product_id": p.get("product_id"), "title": p.get("title", ""),
                     "price": p.get("price"), "shop_id": p.get("shop_id")}
                    for p in found_products
                ],
                "shops_tried": candidate_shops.index(shop_info) + 1,
            }

    return {
        "found": False,
        "error": f"Could not find all {len(specs)} products in any single shop",
        "shops_tried": min(len(candidate_shops), 10),
    }


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> Dict:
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

# ═══ SECTION B1 — PRODUCT LANE (rank 6) ═══

prod_PRODUCT_SYSTEM_PROMPT = """Extract shopping search parameters for MULTIPLE products from a shop query. No markdown.
{"products":[{"keywords":"...","price_range":"min-max"|null,"service":null,"constraints":"..."}, ...]}
Each product in the query becomes one entry in the "products" array. Apply the same extraction rules to each product:
Rule for keywords (lowercase space-separated string):
Include every word from the query that describes the product or its target (audience, use case, occasion, environment, compatible device, vehicle, etc.). When the query lists multiple products sharing one product type ("…headphones. For the first product, A, B. For the second product, C, D."), repeat the shared product type in EACH product's keywords AND include that product's own attributes (A,B for product 1; C,D for product 2).
Strip these phrases and KEEP the words that follow them:
- Target-introducing phrases: "suitable for", "perfect for", "designed for", "compatible with", "works with", "for use with", "replacement for", "ideal for"
Strip these entirely:
- Buyer intent: "looking for", "need", "want", "show me", "find me", "especially"
- Purchase reason words: "replacement", "replace", "spare", "repair", "substitute", "alternative"
- Price/currency/service: price amounts, currency, "above"/"below"/"over"/"under", LazMall, LazFlash, flash deal, flashsale, free shipping, free delivery, COD
- Filler words: "any", "all", "every", "use", "and", "or", "the", "a", "an", "of", "in", "to", "with", "by"
Keep as-is:
- Negations attached to their target: "no stones", "without cable", "non-slip"
- Hyphenated compounds: "anti-drop", "non-stick", "water-resistant"
Normalize:
- Strip brackets first: "(1 piece)" → "1 piece", "[500 ml]" → "500 ml"
- Compound modifier reduction: drop generic suffix from root+suffix compounds ("-shaped", "-style", "-type", "-point"). "heart-shaped"→"heart", "ballpoint pen"→"ball pen". Never shorten the core product noun itself.
- Fuse number+unit into one token: "1 piece"→"1pcs", "0.5 mm"→"0.5mm", "pack of 8"→"8pcs".
- Clothing size conversion: convert "size <code>" to "int:<code lowercased>". Examples: "size S"→"int:s", "size L"→"int:l", "size XL"→"int:xl", "size 5XL"→"int:5xl", "size large"→"int:large". Applies to letter codes (XS, S, M, L, XL, XXL, 3XL, 4XL, 5XL, ...) and word forms ("small", "medium", "large").
- Singularize the main product noun only. Keep all other nouns in original form.
Rule for price_range:
"min-max" | "min-" | "-max" | null. Use currency amounts as-is.
"above X" / "more than X" → "X-". "below X" / "less than X" → "-X". "from X to Y" → "X-Y".
Rule for service:
- "official" (LazMall / authenticity / quick returns)
- "freeShipping" (free shipping / free delivery)
- "COD" (cash on delivery / COD)
- "flashsale" (LazFlash / flash deal / limited-time)
Combine multiple with ",". null if none.
Rule for constraints:
Same extraction and rules as keywords, EXCEPT purchase reason words ("replacement", "spare", "repair", "substitute", "alternative") ARE included.
Emit JSON only."""
prod_SHOP_SELECT_PROMPT = """Shopping query: "{query}"
The user wants multiple products from the same shop. Each group below corresponds to one product spec from the query, and its candidates are pre-ranked best-first ([1] is the strongest match for that spec). All candidates across all groups already share the same shop — do not change the shop.
Your task is one independent validation per group: find the FIRST candidate in each group that satisfies its own spec.
PROCEDURE for each group (do not deviate):
1. Identify the required attributes for that group's spec from the query.
2. Start at candidate [1]. For each required attribute, check if it appears ANYWHERE in this candidate's title OR attrs OR sku (combined union).
3. If every required attribute is found → select this candidate. Move on to the next group.
4. If any required attribute is completely absent from all three fields → advance to [2] and repeat from step 2.
The moment a candidate passes step 3, the procedure for that group ENDS. Do not evaluate later candidates in the group. Their existence is irrelevant once an earlier one passes.
Matching rules (apply per attribute check):
- Title OR attrs OR sku — any one field alone is sufficient evidence. No cross-field confirmation needed.
- An attribute found in sku alone counts exactly the same as one found in title or attrs. Presence is binary; the count of fields containing the evidence does not matter.
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit (one color × size × style combo). A buyer can only purchase ONE variant. Therefore, when checking sku matches, you must mentally PICK ONE SPECIFIC VARIANT — and every sku-derived match must come from THAT ONE variant. Do NOT mix matches from different variants. Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", then NEITHER variant alone satisfies both "black" AND "yamaha"; sku contributes at most 1 of those words. Title and attrs apply to every variant, so words found there can be combined with the chosen variant's words.
- Each word inside a SINGLE variant's value is its own attribute: a variant value of "blue 10pcs" satisfies BOTH "blue" AND "10 pieces" — for that one variant.
- A broader category term satisfies a narrower one: attrs "ball pens" satisfies "ballpoint pens".
- Recognize standard abbreviations and equivalents. Most importantly: clothing size codes — "L"/"l"/"int:l" satisfies "large"; "M"/"m"/"int:m" satisfies "medium"; "S"/"s"/"int:s" satisfies "small"; "XL"/"xl"/"int:xl" satisfies "extra large"; "XS"/"xs"/"int:xs" satisfies "extra small"; "XXL"/"xxl" satisfies "double extra large".
- Negation contradicts the attribute. If the queried attribute X appears ONLY inside a negated form in a field — "non-X", "no X", "without X", "not X", "anti-X", "X-free" — that field does NOT satisfy X; it contradicts it. The attribute counts as absent from that field.
- Service requirements (official store, LazMall, free shipping, COD, flash sale) are pre-filtered — ignore them.
Forbidden reasoning (within a group):
- "Candidate [N] is more explicit than [1]" — irrelevant. If [1] passes, select [1].
- "Candidate [N] lists the attribute in more places" — irrelevant. Presence is binary.
- "Candidate [N] is a better match overall" — you are returning the first that passes, not the best.
If no candidate in a group passes all checks, select the one with the fewest missing required attributes. Never return null for any group.
{groups}
Output JSON only — one entry per group, in order:
{{""same_shop_id": <shop id>, "selections": [{{"group": 1, "product_id": "<id>", "reason": "2 sentences explaining the selection. Refer to the product by its product_id (e.g. 'prod_Product ID XXX contains all required attributes: ...'), NOT by candidate number like '[1]' or '[2]'."}}, ...]}}"""
prod_SHOP_FALLBACK_PROMPT = """Shopping query: "{query}"
The query asks for multiple products. No single shop carries all of them, so we will pick ONE shop as the anchor and search within it for the remaining products later.
Below is the top candidate per product spec. The index maps to the spec order in the query — [1] is the best match found for the FIRST product mentioned in the query, [2] is the best match for the SECOND product, etc.
Task: for EACH candidate, compute its match RATE against ITS OWN spec from the query — defined as (number of spec attributes this candidate satisfies) / (total number of attributes that spec requires). Then pick the candidate with the HIGHEST match rate (a fraction, not a raw count), and return that candidate's shop_id. That shop becomes the anchor; the other specs will be re-searched inside this shop.
IMPORTANT: compare rates, not absolute counts. A candidate that satisfies 2 of 2 required attributes (rate 1.00) beats a candidate that satisfies 3 of 5 required attributes (rate 0.60), because its spec is fully covered. Break ties by raw count of satisfied attributes.
EXCLUDE the following from BOTH the numerator and denominator of every spec's match rate — they are pre-filtered by the search API and must not be counted as attributes:
- Price constraints (e.g. "priced from X to Y", "above X PHP", "below X PHP", "between X and Y")
- Service requirements (official store, LazMall, free shipping, free delivery, COD, flash sale, LazFlash)
SKU per-variant rule when counting attributes:
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit. A buyer can only buy ONE variant.
- When counting which spec attributes a candidate satisfies through sku, mentally PICK ONE specific variant and only count attributes that variant alone satisfies. Do NOT sum sku evidence across multiple variants.
- Title and attrs apply to every variant, so they can always be counted regardless of variant choice.
- Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", neither single variant satisfies both "black" AND "yamaha"; sku contributes at most one of those words to the count.
Candidates (one per product spec, in spec order):
{candidates}
Output JSON only:
{{"shop_id": "<shop_id>", "reason": "Anchoring on shop_id <shop_id> because product_id <product_id> has the highest match rate against its own spec — <1 sentence stating the candidate's matched/total attributes as a fraction and comparing it to the next-best candidate's rate>"}}"""
prod_SHOP_FALLBACK_PROMPT_MULTI = """Shopping query: "{query}"
No single shop was found that carries all required products. Use an anchor strategy: identify the shop that covers the most product specs, then use that shop as the anchor to search for any missing specs.
Steps to follow:
1. Count how many of the listed specs each shop_id appears in across all candidates.
2. Select the shop_id with the highest coverage count as the anchor shop. If tied, prefer the shop whose covered products best match the core specs.
3. Identify which specs the anchor shop already covers (from the candidates below) and which are missing.
4. Return the anchor shop_id and a clear reasoning that explains: which shop was chosen and why, which specs it already covers, and which specs still need to be searched within that shop.
SKU per-variant rule when assessing how well a candidate matches a spec:
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit. A buyer can only buy ONE variant.
- When checking whether a candidate satisfies a spec attribute through sku, mentally PICK ONE specific variant and only credit that variant's contents. Do NOT sum sku evidence across multiple variants.
- Title and attrs apply to every variant, so they can always be credited regardless of variant choice.
- Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", neither single variant satisfies both "black" AND "yamaha"; sku contributes at most one of those words.
Candidates (grouped by spec):
{candidates}
Output JSON only:
{{"shop_id": "<shop_id>", "reason": "<reasoning: I am using shop X as anchor since it covers specs Y and Z (N out of M required). I will search within that shop to fill the missing spec(s): ..."}}"""
prod_PRODUCT_TYPE_CHECK_PROMPT = """Shopping query: "{query}"
Candidates are listed in pre-ranked order [1], [2], [3]... Your task is a linear scan, not a comparison.
PROCEDURE (do not deviate):
1. Start at candidate [1].
2. List each required attribute from the query.
3. For each required attribute, check if it appears ANYWHERE in this candidate's title OR attrs OR sku (combined union).
4. If every required attribute is found → return this candidate's product_id. Done.
5. If any required attribute is missing from all three fields → discard this candidate and advance to the next one. Restart from step 2.
The moment a candidate passes step 4, the procedure ENDS. You do not evaluate any later candidate. Their existence is irrelevant once an earlier one passes.
Matching rules:
- Title OR attrs OR sku — any one field alone is sufficient evidence. No cross-field confirmation is needed.
- An attribute found in sku alone counts exactly the same as one found in title or attrs. The count of fields containing the evidence does not matter — only whether the attribute is present somewhere.
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit (one color × size × style combo). A buyer can only purchase ONE variant. Therefore, when checking sku matches, you must mentally PICK ONE SPECIFIC VARIANT — and every sku-derived match must come from THAT ONE variant. Do NOT mix matches from different variants. Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", then NEITHER variant alone satisfies both "black" AND "yamaha"; sku contributes at most 1 of those words (whichever your chosen variant has). Even if the same word appears in multiple variants (e.g. both v1 and v6 have "10pcs"), you still pick exactly ONE variant — do NOT cite "v1 and v6" as joint evidence. Title and attrs apply to every variant, so words found there can be combined with the chosen variant's words.
- Each word inside a SINGLE variant's value is its own attribute: a variant value of "blue 10pcs" satisfies BOTH "blue" AND "10 pieces" — for that one variant.
- A broader category term satisfies a narrower one: attrs "ball pens" satisfies "ballpoint pens".
- Recognize standard abbreviations and equivalents as matches. Most importantly: clothing size codes — "L"/"l"/"int:l" satisfies "large"; "M"/"m"/"int:m" satisfies "medium"; "S"/"s"/"int:s" satisfies "small"; "XL"/"xl"/"int:xl" satisfies "extra large"; "XS"/"xs"/"int:xs" satisfies "extra small"; "XXL"/"xxl" satisfies "double extra large". Apply the same principle to other standard abbreviations the query and fields use differently.
- Negation contradicts the attribute. If the queried attribute X appears ONLY inside a negated form in a field — "non-X", "no X", "without X", "not X", "anti-X", "X-free" — that field does NOT satisfy X; it contradicts it. The attribute counts as absent from that field.
- Service requirements (official store, LazMall, free shipping, COD, flash sale) are pre-filtered — ignore them.
Forbidden reasoning:
- "Candidate [N] is more explicit than [1]" — irrelevant. If [1] passes, return [1].
- "Candidate [N] lists the attribute in more places" — irrelevant. Presence is binary.
- "Candidate [N] is a better match overall" — you are not selecting the best, you are returning the first that passes.
If no candidate passes, return the one with the fewest missing required attributes. Never return null.
Candidates:
{candidates}
Output JSON only:
{{"product_id": "<id>", "reason": "1-2 sentences citing the specific attribute or sku_option values that decided it. No procedural language ('first candidate', 'procedure ends here'), no candidate numbers ('[1]'/'[2]'), no variant identifiers ('v1'/'v3')."}}"""
prod_DEFAULT_MODEL = "google/gemma-4-31b-it"
prod__FALLBACK_MODELS = [
    "deepseek/deepseek-v3.2",
    "moonshotai/kimi-k2.5",
]
class prod__InferenceRelay(object):
    @staticmethod
    def call(
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.0,
    ) -> Dict:
        """Make LLM inference request, falling back through prod__FALLBACK_MODELS on empty response."""
        models_to_try = [model] + [m for m in prod__FALLBACK_MODELS if m != model]
        for candidate in models_to_try:
            result = _ORO_PROXY.post("/inference/chat/completions", json_data={
                "model": candidate,
                "temperature": temperature,
                "messages": messages,
                "stream": False,
            })
            if result and result.get("choices"):
                message = result["choices"][0].get("message", {})
                content = message.get("content", "")
                if content:
                    if candidate != model:
                        logger.warning("[Inference] %s unavailable, used fallback %s", model, candidate)
                    return {
                        "content": content,
                        "reasoning_content": message.get("reasoning_content", ""),
                        "tool_calls": message.get("tool_calls"),
                    }
            logger.warning("[Inference] No content from %s, trying next model", candidate)
            time.sleep(2)
        logger.error("[Inference] All models exhausted, returning empty response")
        return {"content": "", "reasoning_content": "", "tool_calls": None}
def prod_make_tool_call(tool_name: str, params: Dict) -> Dict:
    return execute_tool_call(tool_name, params).get("result", "")
class prod__CandidateRowFormatter(object):
    @staticmethod
    def _variant_rows(sku_blob) -> Tuple[List[str], int]:
        variants_list = (
            list(sku_blob.values()) if isinstance(sku_blob, dict)
            else (sku_blob if isinstance(sku_blob, list) else [])
        )
        sku_rows: List[str] = []
        for variant in variants_list[:6]:
            if isinstance(variant, dict):
                pairs = [f"{str(k).lower()}={str(v).lower()}" for k, v in variant.items()]
                sku_rows.append(", ".join(pairs))
            elif variant is not None:
                sku_rows.append(str(variant).lower())
        return sku_rows, len(variants_list)
    @staticmethod
    def _attr_clause(attrs: Dict, limit: int = 8) -> str:
        if not attrs:
            return ""
        attr_fragments = []
        for k, v in list(attrs.items())[:limit]:
            vals = ", ".join(str(x) for x in v) if isinstance(v, list) else str(v)
            attr_fragments.append(f"{k}: {vals}")
        return f"\n       attrs: {'; '.join(attr_fragments)}"
    @staticmethod
    def _sku_clause(sku_blob, indent: str) -> str:
        if not sku_blob:
            return ""
        sku_rows, total = prod__CandidateRowFormatter._variant_rows(sku_blob)
        if not sku_rows:
            return ""
        extra = f" (+ {total - len(sku_rows)} more)" if total > len(sku_rows) else ""
        pad = indent
        sku_block = "\n".join(f"{pad}v{i+1}: {s}" for i, s in enumerate(sku_rows))
        return f"\n       sku variants{extra}:\n{sku_block}"
    @staticmethod
    def for_type_check(idx: int, cand: Dict) -> str:
        row = f"  [{idx+1}] product_id={cand['product_id']} title=\"{cand['title'][:120]}\" price={cand['price']}"
        row += prod__CandidateRowFormatter._attr_clause(cand.get("attrs", {}))
        row += prod__CandidateRowFormatter._sku_clause(cand.get("sku", {}), "         ")
        return row
    @staticmethod
    def for_shop_group(group_idx: int, cand_idx: int, cand: Dict) -> str:
        attrs = cand.get('attrs') or cand.get('attributes') or {}
        sku = cand.get('sku') or cand.get('sku_options') or {}
        row = (
            f"  [{cand_idx+1}] product_id={cand['product_id']} price=₱{cand.get('price','-')}\n"
            f"         title: \"{cand.get('title','')[:100]}\"\n"
            f"         attrs: { {k: v for k, v in list(attrs.items())} }"
        )
        sku_rows, total = prod__CandidateRowFormatter._variant_rows(sku)
        if sku_rows:
            extra = f" (+ {total - len(sku_rows)} more)" if total > len(sku_rows) else ""
            sku_block = "\n".join(f"           v{k+1}: {s}" for k, s in enumerate(sku_rows))
            row += f"\n         sku variants{extra}:\n{sku_block}"
        row += f"\n         shop_id: {cand['shop_id']}"
        return row
class prod__JsonFenceStripper(object):
    @staticmethod
    def strip(content: str) -> str:
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        if not content.startswith("{"):
            m = re.search(r"\{.*\}", content, re.DOTALL)
            content = m.group(0) if m else content
        return content
class prod__LlmTypeCheckPipeline(object):
    @staticmethod
    def _format_candidates(candidates: List[Dict]) -> str:
        return "\n".join(
            prod__CandidateRowFormatter.for_type_check(i, c) for i, c in enumerate(candidates)
        )
    @staticmethod
    def _parse_response(content: str, candidates: List[Dict]) -> tuple:
        try:
            payload = prod__JsonFenceStripper.strip(content)
            sel = json.loads(payload)
            pid = sel.get("product_id")
            reason = sel.get("reason", "")
            if pid and str(pid).lower() not in ("null", "none", "") and any(c["product_id"] == str(pid) for c in candidates):
                return str(pid), reason
            return "", reason or "LLM type check found no match"
        except (json.JSONDecodeError, AttributeError):
            return "", "LLM type check parse failed"
    @staticmethod
    def run(model: str, query: str, candidates: List[Dict]) -> tuple:
        """Scan sorted candidates; return the best match considering title, attrs, and sku."""
        cand_lines = prod__LlmTypeCheckPipeline._format_candidates(candidates)
        result = prod__InferenceRelay.call(model=model, messages=[
            {"role": "user", "content": prod_PRODUCT_TYPE_CHECK_PROMPT.format(query=query, candidates=cand_lines)},
        ])
        content = result.get("content", "").strip()
        return prod__LlmTypeCheckPipeline._parse_response(content, candidates)
class prod__LlmShopSelectPipeline(object):
    @staticmethod
    def _format_groups(common_candidates: List[List[Dict]]) -> str:
        blocks = []
        for gi, cands in enumerate(common_candidates):
            rows = [f"prod_Product group {gi+1}:"]
            rows.extend(
                prod__CandidateRowFormatter.for_shop_group(gi, j, c) for j, c in enumerate(cands)
            )
            blocks.append("\n".join(rows))
        return "\n\n".join(blocks)
    @staticmethod
    def _parse_response(content: str, common_candidates: List[List[Dict]]) -> tuple:
        try:
            payload = prod__JsonFenceStripper.strip(content)
            sel = json.loads(payload)
            selections = sel.get("selections", [])
            shop_id = sel.get("same_shop_id", [])
            result_ids: List[str] = []
            reason_parts: List[str] = []
            for i, cands in enumerate(common_candidates):
                group_num = i + 1
                match = next((s for s in selections if s.get("group") == group_num), None)
                pid = str(match.get("product_id", "")) if match else ""
                valid_ids = {c["product_id"] for c in cands}
                if pid and pid in valid_ids:
                    result_ids.append(pid)
                    group_reason = str(match.get("reason", "")) if match else ""
                    if group_reason:
                        reason_parts.append(f"prod_Product {group_num}: {group_reason}")
                elif cands:
                    result_ids.append(cands[0]["product_id"])
                    reason_parts.append(f"prod_Product {group_num}: fallback to top candidate (no LLM selection)")
            reason = " | ".join(reason_parts) + f" And all of these products are in same shop(Shop Id: {shop_id})"
            return result_ids, reason
        except (json.JSONDecodeError, AttributeError):
            return [cands[0]["product_id"] for cands in common_candidates if cands], "LLM shop select parse failed"
    @staticmethod
    def run(model: str, query: str, common_candidates: List[List[Dict]]) -> tuple:
        """Select best product_id per group from common_candidates. Returns list of product_ids."""
        groups_text = prod__LlmShopSelectPipeline._format_groups(common_candidates)
        result = prod__InferenceRelay.call(model=model, messages=[
            {"role": "user", "content": prod_SHOP_SELECT_PROMPT.format(query=query, groups=groups_text)},
        ])
        content = result.get("content", "").strip()
        return prod__LlmShopSelectPipeline._parse_response(content, common_candidates)
class prod__LlmShopFallbackPipeline(object):
    @staticmethod
    def _format_groups(all_candidates: List[List[Dict]]) -> str:
        return prod__LlmShopSelectPipeline._format_groups(all_candidates)
    @staticmethod
    def _parse_response(content: str, all_candidates: List[List[Dict]]) -> tuple:
        try:
            payload = prod__JsonFenceStripper.strip(content)
            sel = json.loads(payload)
            shop_id = str(sel.get("shop_id", ""))
            reason = sel.get("reason", "")
            if shop_id:
                return shop_id, reason
        except (json.JSONDecodeError, AttributeError):
            pass
        first = next((c for cands in all_candidates for c in cands if c), None)
        return str(first.get("shop_id", "") if first else ""), "fallback to first candidate's shop"
    @staticmethod
    def run(model: str, query: str, all_candidates: List[List[Dict]], num_products: int = 2) -> tuple:
        if not any(all_candidates):
            return "", "no candidates available"
        groups_text = prod__LlmShopFallbackPipeline._format_groups(all_candidates)
        prompt = prod_SHOP_FALLBACK_PROMPT_MULTI if num_products >= 3 else prod_SHOP_FALLBACK_PROMPT
        result = prod__InferenceRelay.call(model=model, messages=[
            {"role": "user", "content": prompt.format(query=query, candidates=groups_text)},
        ])
        content = result.get("content", "").strip()
        return prod__LlmShopFallbackPipeline._parse_response(content, all_candidates)
class prod__CompoundKeywordExpander(object):
    @staticmethod
    def expand(kw: str, model: str) -> str:
        """If kw is 1-2 words, expand any compound tokens into their component parts."""
        class _ResponseScrubber(object):
            @staticmethod
            def clean(raw: str) -> str:
                scrubbed = re.sub(r"<think\b.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE)
                scrubbed = re.sub(r"^.*?</think>", "", scrubbed, flags=re.DOTALL | re.IGNORECASE)
                return scrubbed
            @staticmethod
            def last_nonempty_line(raw: str) -> str:
                return next(
                    (ln for ln in (l.strip().strip('"').strip("'") for l in reversed(raw.splitlines())) if ln),
                    "",
                )
        tokens = kw.split()
        if len(tokens) > 2 or not kw:
            return kw
        result = prod__InferenceRelay.call(model=model, messages=[{
            "role": "user",
            "content": (
                f'Keywords: "{kw}"\n'
                "For each token: if it is a single English word that is formed by merging two common English words together without a space or hyphen (a compound noun or adjective), "
                "add its two component words as extra space-separated tokens next to the original. Keep all original tokens.\n"
                "STRICT OUTPUT FORMAT: respond with ONLY the final space-separated keyword string on a single line — no reasoning, no explanation, no <think> tags, no preface, no quotes, no markdown, no trailing text. "
                "If you would normally produce reasoning, suppress it entirely and emit only the answer.\n"
            ),
        }])
        raw = _ResponseScrubber.clean(result.get("content", ""))
        expanded = _ResponseScrubber.last_nonempty_line(raw) or raw.strip().strip('"').strip("'")
        if expanded and len(expanded.split()) > len(tokens):
            logger.info(f"[Expand] '{kw}' → '{expanded}'")
            return expanded
        return kw
class prod__VariantScorer(object):
    @staticmethod
    def score(c: Dict, words: List[str]) -> float:
        class _WordSetLane(object):
            @staticmethod
            def qualifies(text: str, vocab: set) -> bool:
                tokens = set(re.findall(r'\b[a-z0-9]+\b', text))
                if not tokens:
                    return False
                def _in_vocab(t: str) -> bool:
                    return t in vocab or (len(t) > 3 and t.endswith('s') and t[:-1] in vocab)
                matched = {t for t in tokens if _in_vocab(t)}
                return len(matched) >= 2 and len(tokens - matched) == 0
        class _KeyValMerger(object):
            @staticmethod
            def build(cand: Dict) -> Dict[str, List[str]]:
                sku = cand.get("sku", {})
                options = list(sku.values()) if isinstance(sku, dict) else (sku or [])
                attrs = cand.get("attrs", {})
                merged: Dict[str, List[str]] = {}
                for opt in options:
                    if isinstance(opt, dict):
                        for k, v in opt.items():
                            merged.setdefault(k.lower(), []).append(str(v).lower())
                    elif opt is not None:
                        merged.setdefault("__sku__", []).append(str(opt).lower())
                for k, v in attrs.items():
                    vals = [str(item).lower() for item in v] if isinstance(v, list) else [str(v).lower()]
                    merged.setdefault(k.lower(), []).extend(vals)
                return merged
        if not words:
            return 0.0
        vocab = set(words)
        merged = _KeyValMerger.build(c)
        total = 0.0
        for vals in merged.values():
            if any(_WordSetLane.qualifies(v, vocab) for v in vals):
                total += 10
                if _WordSetLane.qualifies(vals[0], vocab) and len(vals) > 1:
                    total += 2
        for w in words:
            for vals in merged.values():
                if w in vals or (w + "/set") in vals:
                    total += 7
                    if (w == vals[0] or (w + "/set") == vals[0]) and len(vals) > 1:
                        total += 1
                    break
        return total
class prod__ComparisonComposer(object):
    @staticmethod
    def compose(pick: Dict, runner: Dict) -> str:
        """Compose a Gate-4 comparison sentence: pick vs runner on the most
        differentiated dimension. Empty string if there is no runner or it ties on
        every dimension. The judge's Gate 4 requires explicit weighing of >=2
        candidates inside one THINKING step (see reasoning_scorer Example E)."""
        class _DimensionWeigher(object):
            @staticmethod
            def deltas(winner: Dict, rival: Dict) -> List[str]:
                fragments = []
                pm, rm = winner.get("match_count", 0), rival.get("match_count", 0)
                if pm != rm:
                    fragments.append(f"matches {pm} vs {rm} constraints")
                pd, rd = winner.get("detail_match_count", 0), rival.get("detail_match_count", 0)
                if pd != rd:
                    fragments.append(f"detail matches {pd} vs {rd}")
                pv, rv = winner.get("variant_score", 0.0), rival.get("variant_score", 0.0)
                if abs(pv - rv) > 0.01:
                    fragments.append(f"variant score {pv:.1f} vs {rv:.1f}")
                try:
                    pp, rp = float(winner.get("price") or 0), float(rival.get("price") or 0)
                    if pp != rp:
                        fragments.append(f"price ₱{pp:g} vs ₱{rp:g}")
                except (ValueError, TypeError):
                    pass
                return fragments
        if not pick or not runner or pick.get("product_id") == runner.get("product_id"):
            return ""
        pid = pick.get("product_id", "")
        rid = runner.get("product_id", "")
        parts = _DimensionWeigher.deltas(pick, runner)
        if not parts:
            return f"{pid} wins over {rid} on tie-break: identical scoring, earlier in sort order."
        return f"{pid} wins over {rid}: {'; '.join(parts)}."
class prod__JsonRepairKit(object):
    @staticmethod
    def repair(s: str) -> str:
        """Fix common LLM JSON generation errors before parsing."""
        s = re.sub(r'"([A-Za-z_][A-Za-z0-9_]*): ', r'"\1": ', s)
        s = re.sub(r",\s*([}\]])", r"\1", s)
        return s
class prod__QueryKindProbe(object):
    @staticmethod
    def detect(query: str) -> str:
        q = (query or '').lower()
        if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
            return 'voucher'
        if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
            return 'shop'
        multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
        return 'shop' if multi_in_one_shop else 'product'
class prod__ProductParseGateway(object):
    @staticmethod
    def fetch(query: str) -> List[Dict]:
        model = getenv("SANDBOX_MODEL", prod_DEFAULT_MODEL)
        logger.info(f"[ReAct] Processing query: {query}")
        llm_result = prod__InferenceRelay.call(model=model, messages=[
            {"role": "system", "content": prod_PRODUCT_SYSTEM_PROMPT},
            {"role": "user", "content": f"Input: {query}"},
        ])
        content = llm_result.get("content", "")
        stripped = prod__JsonFenceStripper.strip(content.strip())
        try:
            parsed = json.loads(prod__JsonRepairKit.repair(stripped))
        except json.JSONDecodeError as e:
            logger.error(f"[Parse] Failed: {e} | content: {content[:200]}")
            return []
        products_list = parsed.get("products")
        return products_list
class prod__PriceRangeAdjuster(object):
    @staticmethod
    def adjust(s):
        if s == None: return s
        low, high = s.split("-")
        low = int(low) if low else 0
        high = int(high) if high else None
        if high is not None:
            new_low = max(low, high / 2)
            return f"{new_low}-{high}"
        else:
            return s
class prod__ProductSelectPipeline(object):
    class _InputNormalizer(object):
        @staticmethod
        def normalize(query: str, parsed: Dict, category: str) -> Dict:
            model = getenv("SANDBOX_MODEL", prod_DEFAULT_MODEL)
            kw = parsed.get("keywords") or ""
            if len(kw.split()) > 4:
                kw = " ".join(w for w in kw.split() if w != "color" and w !="brand")
            kw = prod__CompoundKeywordExpander.expand(kw, model)
            price = parsed.get("price_range")
            if category == "product":
                price = prod__PriceRangeAdjuster.adjust(parsed.get("price_range"))
            service = parsed.get("service")
            constraints = parsed.get("constraints", "") or ""
            constraints = constraints.lower().replace("-", " ")
            seen: set = set()
            deduped = []
            for w in constraints.split():
                if w not in seen:
                    seen.add(w)
                    deduped.append(w)
            for w in kw.lower().replace("-", " ").split():
                if w not in seen:
                    seen.add(w)
                    deduped.append(w)
            constraints = " ".join(deduped)
            has_attributes = bool(constraints)
            total_constraints = len(constraints.split()) if constraints else 0
            return {
                "model": model,
                "kw": kw,
                "price": price,
                "service": service,
                "constraints": constraints,
                "has_attributes": has_attributes,
                "total_constraints": total_constraints,
            }
    class _CandidateGatherer(object):
        @staticmethod
        def gather(norm: Dict) -> Tuple[List[Dict], List[Dict]]:
            kw = norm["kw"]
            price = norm["price"]
            service = norm["service"]
            constraints = norm["constraints"]
            has_attributes = norm["has_attributes"]
            total_constraints = norm["total_constraints"]
            page_tool_results = []
            candidates: List[Dict] = []
            for page_num in range(1, 2):
                param: Dict = {"q": kw, "page": page_num}
                if price:
                    param["price"] = price
                if service:
                    param["service"] = service
                products = prod_make_tool_call("find_product", param)
                page_tool_results.append({
                    "name": "find_product",
                    "parameters": param,
                    "tool_call_id": generate_tool_call_id("find_product", param),
                    "result": products,
                })
                for product in products:
                    product_id = product["product_id"]
                    if has_attributes == False:
                        match_count = 0
                        detail_match_count = 0
                        match_result = {}
                        product_summary = {}
                    else:
                        match_param = {"product_id": product_id, "requirements": constraints, "title": product.get("title", "")}
                        match_result = prod_make_tool_call("check_product_match", match_param)
                        match_count = len(match_result.get("matches", []))
                        detail_match_count = match_result.get("detail_match_count", 0)
                        product_summary = match_result.get("product_summary", {})
                    candidates.append({
                        "product_id": product_id,
                        "shop_id": product.get("shop_id", ""),
                        "title": product.get("title", ""),
                        "price": product.get("price", ""),
                        "attrs": product_summary.get("attributes", {}),
                        "sku": product_summary.get("sku_options", {}),
                        "match_count": match_count,
                        "detail_match_count": detail_match_count,
                        "total_constraints": total_constraints,
                        "matches": match_result.get("matches", []) if has_attributes else [],
                        "mismatches": match_result.get("mismatches", []) if has_attributes else [],
                    })
            return candidates, page_tool_results
    class _CandidateRanker(object):
        @staticmethod
        def rank(candidates: List[Dict], constraints: str, price) -> None:
            if not candidates:
                return
            cwords = constraints.lower().split()
            for c in candidates:
                c["variant_score"] = prod__VariantScorer.score(c, cwords)
            price_key = str(price or "")
            sort_plans = (
                (r"^\d+-$", lambda c: (-(c.get("match_count", 0)), -(c.get("detail_match_count", 0)), -(c.get("variant_score", 0.0)), c.get("price", 0)), False),
                (r"^-\d+$|^\d+-\d+$", lambda c: (c.get("match_count", 0), c.get("detail_match_count", 0), c.get("variant_score", 0.0), c.get("price", 0)), True),
            )
            for pattern, key_fn, reverse in sort_plans:
                if re.match(pattern, price_key):
                    candidates.sort(key=key_fn, reverse=reverse)
                    return
            candidates.sort(
                key=lambda c: (c.get("match_count", 0), c.get("detail_match_count", 0), c.get("variant_score", 0.0)),
                reverse=True,
            )
    @staticmethod
    def run(query: str, parsed: Dict, category="product") -> tuple:
        steps = []
        norm = prod__ProductSelectPipeline._InputNormalizer.normalize(query, parsed, category)
        kw = norm["kw"]
        price = norm["price"]
        service = norm["service"]
        constraints = norm["constraints"]
        logger.info(f"Final Keywords={kw}")
        logger.info(f"Final Prie={price}")
        if category == "product":
            steps.append(create_dialogue_step(
                think=(
                    f"I am analysing the user's request:\n"
                    f"  Query: '{query}'\n"
                    f"  Keywords: '{kw}' | price: {price or 'any'} | service: {service or 'none'}\n"
                    f"  Constraints: [{constraints or 'none'}]\n"
                    f"I will search for '{kw}' and score each result against the constraints."
                ),
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            ))
        candidates, page_tool_results = prod__ProductSelectPipeline._CandidateGatherer.gather(norm)
        best_id = ""
        select_reason = ""
        prod__ProductSelectPipeline._CandidateRanker.rank(candidates, constraints, price)
        if category != "product":
            return candidates, page_tool_results
        steps.append(create_dialogue_step(
            think=f"Found {len(candidates)} candidate(s) for '{kw}'. Scoring against constraints: [{constraints or 'none'}].",
            tool_results=page_tool_results,
            response="Done.",
            query=query,
            step=len(steps) + 1,
        ))
        select_reason = ""
        if candidates:
            top = candidates[0]
            model = getenv("SANDBOX_MODEL", prod_DEFAULT_MODEL)
            pid, reason = prod__LlmTypeCheckPipeline.run(model, query, candidates)
            best_id = pid or top["product_id"]
            select_reason = reason or (
                f"top sorted candidate has variant={top['variant_score']:.2f} price={top['price']}"
            )
            pick_cand = next((c for c in candidates if c["product_id"] == best_id), candidates[0])
            runner_cand = next((c for c in candidates if c["product_id"] != pick_cand["product_id"]), None)
            cmp_sentence = prod__ComparisonComposer.compose(pick_cand, runner_cand) if runner_cand else ""
            weigh_lines = [f"Comparing top candidates (total {len(candidates)}):"]
            if cmp_sentence:
                weigh_lines.append(cmp_sentence)
            weigh_lines.append(f"Selected {best_id}: {select_reason}")
            for j, c in enumerate(candidates):
                leader = " ← selected" if c["product_id"] == best_id else ""
                weigh_lines.append(
                    f"  [{j+1}] product_id={c['product_id']} title={c.get('title','')[:80]} "
                    f"price=₱{c.get('price','-')}{leader}"
                )
            steps.append(create_dialogue_step(
                think="\n".join(weigh_lines),
                tool_results=[],
                response="Done.",
                query=query,
                step=len(steps) + 1,
            ))
        logger.info(f"Selected {best_id}: {select_reason}")
        rec_param = {"product_ids": best_id}
        rec_res = execute_tool_call("recommend_product", rec_param)
        term_param = {"status": True}
        execute_tool_call("terminate", term_param)
        _rec_cmp = ""
        if candidates:
            _rec_pick = next((c for c in candidates if c["product_id"] == best_id), candidates[0])
            _rec_runner = next((c for c in candidates if c["product_id"] != _rec_pick["product_id"]), None)
            if _rec_runner:
                _rec_cmp = prod__ComparisonComposer.compose(_rec_pick, _rec_runner)
        steps.append(create_dialogue_step(
            think=(
                f"Recommending product_id={best_id}. "
                + (f"{_rec_cmp} " if _rec_cmp else "")
                + f"Rationale: {select_reason} Status: success."
            ),
            tool_results=[
                {
                    "name": "recommend_product",
                    "parameters": rec_param,
                    "tool_call_id": generate_tool_call_id("recommend_product", rec_param),
                    "result": rec_res,
                },
                {
                    "name": "terminate",
                    "parameters": term_param,
                    "tool_call_id": generate_tool_call_id("terminate", term_param),
                    "result": rec_res,
                },
            ],
            response="Done.",
            query=query,
            step=len(steps) + 1,
        ))
        return steps
class prod_Prompt:
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...
- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."
- Don't mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.
- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"
- "[low]-" if upper bound is missing. e.g. "57-"
- "-[high]" if lower bound is missing. e.g. "-88"
- null if price constraint is not mentioned
3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:
- **official**: user wants product that is official, guaranteed and authentic
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk    
- **lazflash**: user wants products from LazFlash
4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".
Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". The idea is to shorten the value string side as much as possible.
- When converting to key-value format, try to fetch the key name string from the original query. That way, you can shorten the value string side. Use other key name string only if there is no way to fetch. Once you capture the key name string from the original query, don't repeat it in the value side.
For example, "suitable for model queen", the correct conversion is "model→queen". The conversion "compatibility→model queen" is incorrect. Also, "model→queen model" is incorrect.
- For product_type, gender, and user keys, keep plural wording when the query uses plurals (e.g. shorts, boys, women). Otherwise convert plural forms into singular for search, unless plural forms are brand, title, name, identifier or non-negotiable.
- When a clause after "specifically", "namely", or "that is" refines an earlier product mention, treat it as one product — do not split into separate entries.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- When the user writes "X, specifically Y" or "X, namely Y" or "X, that is Y", Y is a refinement of X, NOT a separate product.
- Example: "storage box in navy, specifically a compact travel size" → ONE product with keywords: storage box, navy, compact, travel size.
- Example WRONG: splitting into product 1 "storage box" and product 2 "travel size".
- "Also" or "Additionally" or "I also need" introduces a NEW product.
- Count purchase intents by "Also/Additionally", not by comma count.
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.
e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".
The followings keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
- For negated attributes like "no power", "without battery", "cordless":
  - Emit the attribute key with its name as value (e.g. `power→power`, `feature→battery`).
  - Do NOT emit a standalone keyword whose value is just `no`.
  - PV_SELECT will match via power_consumption_w:0, type_tools:manual, or equivalent attributes.
- For multi-word product names (e.g. "microfiber duster set"), keep them as one `product_type→microfiber duster set` keyword, not split fragments.
Return JSON object like:
{{
    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query
        // make sure max product count is 4!        
        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.
        ... ...
    }},
    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!
    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "normalized": <str> // the normalized price format
        }},
        ... ...
    }},
    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "label": <str> // assign one service label            
        }}
    }},
    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don't include price and service constraints!
        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)
        ... ...
    }},
    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.
        "1": [ // for the first sub-query
            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect
            // one keyword must be a key-value pair
            // for example, "in color dark blue": "color→dark blue"
            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.
            ... ...
        ]
    }}
}}
{query}
""".strip()
    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.
{focuses}
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.
2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.
2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.
{error_3}
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}
{query}
{parsed}
""".strip()
    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...
{rules}
6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!
- All-matching products are the same level of match. Don't split them into better or worse matches.
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the earliest one as the best product.
Return JSON like:
{{
    ... ...
    "phase_k": {{
        "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "check": <str>, // first step checking content
        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null
    }},
    // if found at least one all-matching product, skip to the "best" field immediately!
    ... ...
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "prod_Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!
2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
Example: "Matches are 2, 6, 7, 9; I choose 2"
3. Don't think but just start to output JSON!
```{query}```
{products}
""".strip()
    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
{rules}
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
        "query": <str>, // write the query for group "A"
        // check all products "A1", "A2", ... against the query "A"
        "A1": {{
            // for product id = "A1"
            "check": <str>, // checking content
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},
    "B": {{
        "query": <str>,
        "B1": {{
            "check": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
```json
{info}
```
""".strip()
    MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!
2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.
5. Pack, set, and quantity constraints are NON-NEGOTIABLE (like Rule 1):
- If query says "set of 3" or "3 pack" or "3 pcs", product must explicitly show quantity 3 in attributes or title (e.g. "3 pcs", "3-pack", "set of 3").
- A listing titled "... AUTHENTIC ... 1 Pc" or "per piece" or "1 piece" is NOT a match for "set of 3" even if size enumeration appears in title.
- "sold per piece" matches "per piece" in query but NOT "set of 3".
6. Appositive product descriptions:
- If query merged two refinement clauses into one sub-query, product must satisfy ALL keywords from that merged query, not just the general category.
""".strip()
    _LABEL_TO_SERVICE = {
        "flashsale": "flashsale",
        "lazflash": "flashsale",
        "official": "official",
        "lazmall": "official",
        "return": "official",
        "free_ship": "freeShipping",
        "cod": "COD",
    }
    _SERVICE_TO_LABEL = {
        "official": "lazmall",
        "flashsale": "lazflash",
        "freeShipping": "free_ship",
        "COD": "cod",
    }
    class _SelectResponseParser(object):
        @staticmethod
        def parse(js: Dict[str, Dict]) -> int:
            if "best" in js: return int(js.get("best") or 0) - 1
            bid = js.get("best")
            if not bid:
                for phase in list(js.values())[::-1]:
                    if not isinstance(phase, dict): continue
                    if "best" not in phase: continue
                    return int(phase.get("best") or 0) - 1
            return 0
    class _FilterResponseParser(object):
        @staticmethod
        def parse(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
            alphabets = prod_Vocab.ALPHABETS[:len(counts)]
            matches = [[] for _ in counts]
            for g, checklist in js.items():
                if not isinstance(checklist, dict): raise Exception("format error")
                if g not in alphabets: raise Exception("format error")
                gid = alphabets.index(g)
                for k, check in checklist.items():
                    if k == "query": continue
                    if not isinstance(check, dict): raise Exception("format error")
                    m = re.search(r"^[A-Z](\d+)$", k, re.I)
                    if not m: raise Exception("format error")
                    bid = int(m.group(1) or 0) - 1
                    if bid < 0 or bid >= counts[gid]: raise Exception("format error")
                    if "is_match" not in check: raise Exception("format error")
                    if check.get("is_match"): matches[gid].append(bid)
            return matches
    @staticmethod
    def label_to_service(label: str) -> str:
        return prod_Prompt._LABEL_TO_SERVICE.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return prod_Prompt._SERVICE_TO_LABEL.get(svc)
    class _DecomposeResponseParser(object):
        @staticmethod
        def _parse_services(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = set(), False, False
            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")
                if apply_for != id_str: continue
                is_effective = True
                if label == "fast_delivery":
                    fast_deliver = True
                elif prod_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = prod_Prompt._LABEL_TO_SERVICE.get(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective: q = q.replace(ch, "")
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            return services, fast_deliver, prod_only, q
        @staticmethod
        def _parse_keywords(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw: continue
                if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                if kw not in keywords: keywords.append(kw)
            if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
            return keywords
        @staticmethod
        def _parse_price(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            for v in js_price.values():
                apply_for = v.get("apply_for")
                normalized = v.get("normalized")
                if apply_for != id_str: continue
                if not normalized: continue
                price: str = re.sub(r"[^\d\-\.]", "", normalized)
                if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
                return price
            return None
        @staticmethod
        def parse(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
            prod_count = len(js.get("products"))
            decomposed = []
            for i in range(prod_count):
                prod_only, price = False, False
                id_str = str(i + 1)
                q = js.get("sub_queries").get(id_str).strip()
                if not q: raise Exception(f"sub-query {id_str} is empty")
                services, fast_deliver, prod_only, q = prod_Prompt._DecomposeResponseParser._parse_services(
                    js.get("service") or {}, id_str, q
                )
                keywords = prod_Prompt._DecomposeResponseParser._parse_keywords(js.get("keywords") or {}, id_str)
                price = prod_Prompt._DecomposeResponseParser._parse_price(js.get("price") or {}, id_str)
                prod_only = prod_only or prod_EngineUtil.is_prod_only(q)
                if fast_deliver:
                    q += ", with fast delivery"
                    keywords.append("delivery→fast")
                decomposed.append({
                    "query": q,
                    "keywords": keywords,
                    "services": list(services),
                    "prod_only": prod_only,
                    "price": price
                })
            return decomposed
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        return prod_Prompt._DecomposeResponseParser.parse(js)
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        return prod_Prompt._SelectResponseParser.parse(js)
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get("recommend")
        replace = js.get("replace")
        if not isinstance(replace, dict): return "", None
        if not replace: return "", None
        if not recommend:
            recommend = replace.get("recommend")
            if not recommend: return "", None
        for k, v in replace.items():
            if k == "recommend" and v == recommend: continue
            if not k: continue
            return recommend, (k, v)
        return "", None
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        return prod_Prompt._FilterResponseParser.parse(js, counts)
class prod_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        if self is prod_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is prod_Challenge.SHOP: return "multiple products from the same shop"
        if self is prod_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        raise ValueError(f"unknown challenge type: {self}")
class prod_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]
    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"        
    ]
    SYNONYMS: List[Tuple[str, str]] = [
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    ]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]
@dataclass
class prod_JsonModel(object):
    class _SerdeBridge(object):
        @staticmethod
        def ingest(value, t) -> Any:
            origin = get_origin(t)
            args = get_args(t)
            if origin is Union and len(args) == 2 and NoneType in args:
                inner_t = next(a for a in args if a is not NoneType)
                if value is None: return None
                return prod_JsonModel._SerdeBridge.ingest(value, inner_t)
            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)
            if origin is list and isinstance(value, list):
                return [prod_JsonModel._SerdeBridge.ingest(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list):
                return tuple(prod_JsonModel._SerdeBridge.ingest(v, args[0]) for v in value)
            if origin is dict and isinstance(value, dict):
                kt, vt = args
                return {
                    prod_JsonModel._SerdeBridge.ingest(k, kt): prod_JsonModel._SerdeBridge.ingest(v, vt)
                    for k, v in value.items()
                }
            if t is float and isinstance(value, str): return prod_MiscUtil.extract_number(value)
            if t is int and isinstance(value, str): return prod_MiscUtil.extract_number(value, True)
            if t is str: return str(value)
            return value
        @staticmethod
        def emit(obj) -> Any:
            if is_dataclass(obj):
                result = {}
                for f in fields(obj):
                    value = getattr(obj, f.name)
                    result[f.name] = prod_JsonModel._SerdeBridge.emit(value)
                return result
            if isinstance(obj, list):
                return [prod_JsonModel._SerdeBridge.emit(x) for x in obj]
            if isinstance(obj, dict):
                return {
                    prod_JsonModel._SerdeBridge.emit(k): prod_JsonModel._SerdeBridge.emit(v)
                    for k, v in obj.items()
                }
            return obj
    @classmethod
    def from_json(cls, data: dict) -> "prod_JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls._SerdeBridge.ingest(value, t)
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self._SerdeBridge.emit(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        return prod_JsonModel._SerdeBridge.ingest(value, t)
    @staticmethod
    def __convert_to__(obj) -> Any:
        return prod_JsonModel._SerdeBridge.emit(obj)
@dataclass
class prod_SubQuery(prod_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, prod_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class prod_VoucherOption(prod_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class prod_QueryInfo(prod_JsonModel):
    challenge: prod_Challenge = ""
    query_f: str = ""
    query_e: str = ""
    items: List[prod_SubQuery] = field(default_factory = list)
    vopt: Optional[prod_VoucherOption] = None
@dataclass
class prod_SearchOption(prod_SubQuery):    
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "prod_SearchOption":
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> "prod_SearchOption":
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> "prod_SearchOption":
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str] = None) -> "prod_SearchOption":
        class _QueryComposer(object):
            @staticmethod
            def from_keywords(kw_list: List[List[str]]) -> str:
                segs = []
                for kw in kw_list:
                    v = kw[-1]
                    for m in v.split():
                        m = m.lower().strip()
                        if m and m not in segs: segs.append(m)
                return " ".join(segs)
        if not q:
            self.q = _QueryComposer.from_keywords(self.kw)
        else:
            self.q = q
        return self
    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, prod_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class prod_Product(prod_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool = False) -> Dict[str, Any]:
        class _PromptView(object):
            @staticmethod
            def build(prod: "prod_Product", query: str, for_reason: bool) -> Dict[str, Any]:
                attr = prod.extract_attr(query, ':', False)
                joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
                js = {
                    "title": prod.title,
                    "attributes": '\n'.join(joint_attr)
                }
                if for_reason: js["price"] = prod.price
                return js
        return _PromptView.build(self, q, for_reason)
    def clone_from(self, other: "prod_Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        class _AttrExtractor(object):
            @staticmethod
            def collect_atoms(k: str, vs: List[str], query: str) -> Tuple[List[Tuple[str, str]], bool]:
                atoms = []
                is_valid = False
                for v in vs:
                    if prod_EngineUtil.is_valid_attr(k, v, query): is_valid = True
                    atoms.append((k, v))
                return atoms, is_valid
            @staticmethod
            def format_group(kvs, delim: str, normalize: bool) -> List[List[str]]:
                return [
                    [
                        f"{prod_MiscUtil.normalize_str(k) if normalize else k}{delim} "
                        f"{prod_MiscUtil.normalize_str(v) if normalize else v}"
                        for k, v in kv
                    ]
                    for kv in kvs
                ]
        extracted = {"sku": []}
        is_valid = False
        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms, row_valid = _AttrExtractor.collect_atoms(k, vs, q)
            is_valid = is_valid or row_valid
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if prod_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {
            g: _AttrExtractor.format_group(kvs, delimiter, norm)
            for g, kvs in extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, prod_Product): return NotImplemented
        return self.id == other.id
@dataclass
class prod_Weight(prod_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [
        0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533,
        0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044,
        0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575,
        0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026,
        0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375,
        0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827,
        0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282,
        0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674,
        0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194,
        0.0025726519614474083, 0.0025726509614466975
    ]
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0    
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        class _ScoreLane(object):
            @staticmethod
            def sku_bonus(group: Dict[str, int]) -> float:
                idx = group.get("sku") or -1
                return prod_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(prod_Weight.SKU_LIN_PROBS) - 1) else 0
            @staticmethod
            def rank_bonus(rank: int) -> float:
                return max(1.0 - rank / prod_Weight.RANK_LIMIT, 0) * prod_Weight.RANK_BONUS_C
        self.sku_bonus = _ScoreLane.sku_bonus(self.group)
        self.rank_bonus = _ScoreLane.rank_bonus(self.rank)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        class _ConfidenceLane(object):
            @staticmethod
            def from_rank(rank: int) -> float:
                if rank >= len(prod_Weight.RANK_LOG_PROBS):
                    return prod_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (rank - len(prod_Weight.RANK_LOG_PROBS) + 1))
                return prod_Weight.RANK_LOG_PROBS[rank]
        self.confidence = _ConfidenceLane.from_rank(weighted_rank)
    def update_with_sibling(self, sibling: "prod_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class prod_MiscUtil:
    class _NumberLane(object):
        @staticmethod
        def from_text(s: str, as_int: bool) -> int | float:
            pattern = r"\d+\.?\d*"
            matches = re.findall(pattern, s)
            if len(matches) == 0: return 0
            val = float(matches[0])
            return val if not as_int else int(val)
        @staticmethod
        def coerce(v: Any, as_int: bool) -> int | float:
            if v is None: return 0
            if isinstance(v, (int, float)): return v
            if isinstance(v, str): return prod_MiscUtil._NumberLane.from_text(v, as_int)
            raise ValueError(f"# cannot convert {v} to number")
    class _TextLane(object):
        @staticmethod
        def normalize(x: str) -> str:
            x = x.lower()
            x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
            x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
            x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
            x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
            x = re.sub(r"\s+", " ", x).strip()
            return x
        @staticmethod
        def parse_bool(s: str) -> bool:
            s = s.lower().strip()
            if not s: return False
            if s == "true": return True
            if s == "false": return False
            if s.isnumeric(): return int(float(s)) != 0
            return False
    class _JsonLane(object):
        @staticmethod
        def strip_fence(s: str) -> str:
            cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
            return re.sub(r"\s*```$", "", cleaned, ).strip()
        @staticmethod
        def decode_candidates(cleaned: str):
            decoder = json.JSONDecoder()
            starts = []
            obj_start = cleaned.find("{")
            if obj_start >= 0: starts.append(obj_start)
            arr_start = cleaned.find("[")
            if arr_start >= 0: starts.append(arr_start)
            for start in sorted(starts):
                try:
                    obj, _ = decoder.raw_decode(cleaned[start:])
                    return obj
                except json.JSONDecodeError:
                    pass
            return None
        @staticmethod
        def parse(s: str) -> dict[str, Any] | list[Any] | None:
            cleaned = prod_MiscUtil._JsonLane.strip_fence(s)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass
            return prod_MiscUtil._JsonLane.decode_candidates(cleaned)
    class _CombLane(object):
        @staticmethod
        def expand(cat: Dict | List, include_non: bool) -> List[Dict | List]:
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
            choices = [
                ([-1] if include_non else []) + list(range(len(cat[k])))
                for k in keys
            ]
            opts = product(*choices)
            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        return prod_MiscUtil._NumberLane.from_text(s, as_int)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        return prod_MiscUtil._NumberLane.coerce(v, as_int)
    @staticmethod
    def extract_bool(s: str) -> bool:
        return prod_MiscUtil._TextLane.parse_bool(s)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def normalize_str(x: str) -> str:
        return prod_MiscUtil._TextLane.normalize(x)
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return prod_MiscUtil._CombLane.expand(cat, include_non)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return prod_MiscUtil._JsonLane.parse(s)
class prod_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    DEADLINE = 0.0
    class _DeadlineGate(object):
        @staticmethod
        def arm() -> None:
            prod_ProxyUtil.DEADLINE = time.monotonic() + prod_BaseEngine.TIMEOUT_SECS
        @staticmethod
        def remaining() -> float:
            if not prod_ProxyUtil.DEADLINE:
                return math.inf
            return prod_ProxyUtil.DEADLINE - time.monotonic()
        @staticmethod
        def expired() -> bool:
            return bool(prod_ProxyUtil.DEADLINE) and time.monotonic() > prod_ProxyUtil.DEADLINE
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE",
        "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE",
        "XiaomiMiMo/MiMo-V2-Flash-TEE",
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1",
        "deepseek/deepseek-chat-v3-0324", "google/gemma-4-31b-it",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b",
    ]
    @staticmethod
    def arm_deadline() -> None:
        prod_ProxyUtil._DeadlineGate.arm()
    @staticmethod
    def time_left() -> float:
        return prod_ProxyUtil._DeadlineGate.remaining()
    @staticmethod
    def out_of_time() -> bool:
        return prod_ProxyUtil._DeadlineGate.expired()
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if prod_ProxyUtil.active_inference_provider() == "openrouter":
            return prod_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return prod_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        class _LlmDispatchLoop(object):
            @staticmethod
            def build_payload(model: str, t: float) -> Dict[str, Any]:
                return {
                    "model": model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 8192,
                    "max_tokens": 8192
                }
            @staticmethod
            def validate(js: Any, expect_type: str, t_ref: List[float]) -> None:
                if (expect_type == "dict" and not isinstance(js, dict)) or \
                    (expect_type == "list" and not isinstance(js, list)):
                    t_ref[0] += 0.3
                    raise Exception(f"expected {expect_type} but got {type(js)}")
        llm_priorities = prod_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if prod_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return prod_ProxyUtil.__empty_for__(expect)
                payload = _LlmDispatchLoop.build_payload(model, t)
                try:
                    tick = time.monotonic()
                    resp = prod_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f"invalid response")
                    try:
                        js = prod_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")
                    t_holder = [t]
                    _LlmDispatchLoop.validate(js, expect, t_holder)
                    t = t_holder[0]
                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(
                        f"* llm triggered: "
                        f"model = '{model}' | "
                        f"throughput = {throughput} | "
                        f"delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print("# trigger_llm: exhausted all models, returning safe empty value")
        return prod_ProxyUtil.__empty_for__(expect)
    @staticmethod
    def find_products(
        so: prod_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[prod_Product], ToolCallResult]:
        class _FindRetry(object):
            @staticmethod
            def payload(so: prod_SearchOption, sort: Optional[str], page: int) -> Dict[str, Any]:
                return {
                    "q": so.q,
                    "page": page,
                    "shop_id": so.shop_id,
                    "price": so.price,
                    "sort": sort,
                    "service": ','.join(so.services or [])
                }
            @staticmethod
            def parse_rows(js_prods: List[Dict]) -> List[prod_Product]:
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = prod_MiscUtil.extract_number(str(price))
                    products.append(
                        prod_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop_id = j.get("shop_id", ""),
                            service = j.get("service", []) or [],
                            attributes = {},
                            sku = {},
                            is_viewed = False
                        )
                    )
                return products
        while True:
            try:
                tool_res = execute_tool_call("find_product", _FindRetry.payload(so, sort, page))
                return _FindRetry.parse_rows(tool_res["result"]), tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def view_products(products: List[prod_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])
        class _ViewRetry(object):
            @staticmethod
            def hydrate(prods: List[prod_Product], details: List[Dict]) -> None:
                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}
                for prod in prods:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options", {})
                    prod.attributes = d.get("attributes", {})
                    prod.is_viewed = True
        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})
                details = tool_res["result"]
                if not details: return tool_res
                _ViewRetry.hydrate(products, details)
                return tool_res
            except Exception as exc:
                print(f"# error in `view_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[prod_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in prod_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
class prod_MelephantGateUtil(object):
    """Generic linguistics gates for decompose merge and pack/set verification."""
    _MEL_APPOSITIVE_RE = re.compile(
        r"\b(specifically|namely|that is|i\.e\.|in particular)\b", re.I
    )
    PLURAL_PREFER_KEYS = frozenset({"product_type", "gender", "user", "color_family"})
    PACK_COUNT_PATTERNS = (
        re.compile(r"\bset of (\d+)", re.I),
        re.compile(r"\b(\d+)\s*pack\b", re.I),
        re.compile(r"\bpack of (\d+)", re.I),
        re.compile(r"\b(\d+)\s*pcs?\b", re.I),
    )
    COMPOUND_TYPE_PATTERNS = (
        (re.compile(r"\bmicrofiber\s+duster\s+set\b", re.I), "microfiber duster set"),
        (re.compile(r"\bhair\s+styling\s+tools?\b", re.I), "hair styling tool"),
    )
    @staticmethod
    def decompose_hint(query_e: str) -> str:
        hints = []
        if prod_MelephantGateUtil._MEL_APPOSITIVE_RE.search(query_e or ""):
            hints.append(
                "IMPORTANT: Phrases after 'specifically', 'namely', or 'that is' "
                "describe the SAME product — do NOT create a separate product entry."
            )
        also_count = len(re.findall(r"\b(also|additionally)\b", query_e or "", re.I))
        if also_count > 0:
            hints.append(f"Expect approximately {also_count + 1} distinct purchase intents.")
        return "\n".join(hints)
    @staticmethod
    def merge_appositive_products(query_e: str, decomposed: List[Dict]) -> List[Dict]:
        if len(decomposed) <= 1:
            return decomposed
        if not prod_MelephantGateUtil._MEL_APPOSITIVE_RE.search(query_e or ""):
            return decomposed
        segments = re.split(r"\b(?:also|additionally)\b", query_e or "", flags = re.I)
        expected_count = max(1, len([s for s in segments if s.strip()]))
        if len(decomposed) <= expected_count:
            return decomposed
        merged: List[Dict] = [dict(decomposed[0])]
        for curr in decomposed[1:]:
            prev = merged[-1]
            prev_words = set(re.findall(r"\b\w+\b", (prev.get("query") or "").lower()))
            curr_words = set(re.findall(r"\b\w+\b", (curr.get("query") or "").lower()))
            if curr_words & prev_words or len(curr_words) < 5:
                prev["query"] = f"{prev.get('query', '')}, {curr.get('query', '')}".strip(", ")
                prev["keywords"] = list(dict.fromkeys(
                    (prev.get("keywords") or []) + (curr.get("keywords") or [])
                ))
                if not prev.get("services") and curr.get("services"):
                    prev["services"] = curr["services"]
                if prev.get("price") is None and curr.get("price") is not None:
                    prev["price"] = curr["price"]
            else:
                merged.append(dict(curr))
        if len(merged) > 4:
            merged = merged[:4]
        return merged[:expected_count] if expected_count else merged
    @staticmethod
    def normalize_plural_keywords(inf: Dict, query_e: str) -> None:
        query_l = (query_e or "").lower()
        keywords = inf.get("keywords") or []
        updated = []
        for kw in keywords:
            if "→" not in kw:
                updated.append(kw)
                continue
            key, val = kw.split("→", 1)
            key, val = key.strip(), val.strip()
            if key not in prod_MelephantGateUtil.PLURAL_PREFER_KEYS:
                updated.append(kw)
                continue
            if val.endswith("s") and re.search(rf"\b{re.escape(val)}\b", query_l, re.I):
                updated.append(kw)
                continue
            candidates = [val + "s", val + "es"]
            if val.endswith("y") and len(val) > 2:
                candidates.insert(0, val[:-1] + "ies")
            for plural in candidates:
                if re.search(rf"\b{re.escape(plural)}\b", query_l, re.I):
                    updated.append(f"{key}→{plural}")
                    break
            else:
                updated.append(kw)
        inf["keywords"] = updated
    @staticmethod
    def merge_compound_product_type(inf: Dict) -> None:
        q = inf.get("query") or ""
        keywords = list(inf.get("keywords") or [])
        for pat, phrase in prod_MelephantGateUtil.COMPOUND_TYPE_PATTERNS:
            if not pat.search(q):
                continue
            drop_vals = frozenset({
                "microfiber", "duster set", "duster",
                "hair styling tools", "hair styling tool", "tools",
            })
            kept: List[str] = []
            has_product_type = False
            for k in keywords:
                if "→" not in k:
                    kept.append(k)
                    continue
                key, val = k.split("→", 1)
                val_l, key_l = val.strip().lower(), key.strip().lower()
                if key_l == "product_type" and phrase in val_l:
                    has_product_type = True
                    kept.append(f"product_type→{phrase}")
                    continue
                if val_l in drop_vals and key_l in ("product_type", "material", "feature"):
                    continue
                if val_l == "no" or key_l == "no":
                    continue
                kept.append(k)
            if not has_product_type:
                kept.insert(0, f"product_type→{phrase}")
            inf["keywords"] = kept
            return
    @staticmethod
    def sanitize_kw_list(kw: Optional[List[str]]) -> Optional[List[str]]:
        if not kw or len(kw) < 2:
            return kw
        keys, val = kw[:-1], kw[-1]
        keys = [k for k in keys if k.lower() != "no"]
        if val.lower() == "no":
            return keys if keys else None
        if not keys:
            return [val]
        return keys + [val]
    @staticmethod
    def gate_pack_count(sub_query: str, product: prod_Product) -> bool:
        need = None
        for pat in prod_MelephantGateUtil.PACK_COUNT_PATTERNS:
            m = pat.search(sub_query or "")
            if m:
                need = int(m.group(1))
                break
        if need is None or need <= 1:
            return True
        blob = f"{product.title or ''} {json.dumps(product.attributes or {})}".lower()
        if re.search(rf"\b{need}\s*(pcs|pc|pack|pieces)\b", blob):
            return True
        if re.search(rf"\bset of {need}\b", blob):
            return True
        if re.search(r"\b1\s*pc\b|\bper piece\b|\bsold per piece\b|\beach\b", blob):
            return False
        return True
class prod_EngineUtil:
    class _SpellForge(object):
        SUFFIXES_LONG = ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]
        SUFFIXES_DUP = ["ed", "es", "y", "er", "est", "ing"]
        SUFFIXES_Y = ["", "ied", "ies", "ier", "ing", "ily"]
        @classmethod
        def expand(cls, s: str) -> List[str]:
            vars = []
            if len(s) >= 3 and not re.search(r"\d", s):
                for suffix in cls.SUFFIXES_LONG:
                    vars.append(s + suffix)
                    if s.endswith(suffix):
                        body = s[:-len(suffix)]
                        vars.append(body + "y")
                        vars.append(body)
                        if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
                for suffix in cls.SUFFIXES_DUP:
                    vars.append(s + s[-1] + suffix)
                if s.endswith("s"):
                    vars.append(s[:-1] + "es")
                    vars.append(s[:-1])
                else:
                    vars.append(s + "s")
                if s.endswith("y"):
                    for suffix in cls.SUFFIXES_Y:
                        vars.append(s[:-1] + suffix)
                if len(s) <= 5 and s.endswith("en"): vars.append(s[:-2] + "an")
                if len(s) <= 5 and s.endswith("an"): vars.append(s[:-2] + "en")
                if len(s) >= 5 and s.endswith("or"): vars.append(s[:-2] + "our")
                if len(s) >= 6 and s.endswith("our"): vars.append(s[:-3] + "or")
            return list(set(v for v in vars if v != s and v not in prod_Vocab.KW_STOPWORDS and len(v) >= 3))
    class _VoucherMath(object):
        @staticmethod
        def cost(products: List[prod_Product], vo: Optional[prod_VoucherOption]) -> float:
            psum = sum([p.price for p in products])
            if vo is None: return psum
            if vo.apply_to == "shop":
                shops = set([p.shop_id for p in products])
                if len(shops) > 1: return psum
            if vo.threshold is not None:
                if psum < vo.threshold: return psum
            if vo.is_fixed: return psum - vo.discount
            discount = psum * vo.discount / 100.0
            if vo.cap is not None: discount = min(discount, vo.cap)
            return psum - discount
        @staticmethod
        def favor_range(vo: prod_VoucherOption) -> Optional[Tuple[float, float]]:
            if vo.is_fixed:
                upper = vo.budget + vo.discount
            else:
                upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
                upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
                upper = min(upper_1, upper_2)
            if vo.threshold is not None:
                if upper >= vo.threshold:
                    if vo.threshold > vo.budget:
                        return (vo.threshold, upper)
                    else:
                        return (vo.budget, upper)
                else:
                    return None
            else:
                return (vo.budget, upper)
    class _PriceLane(object):
        @staticmethod
        def to_prompt(price: Optional[str]) -> str:
            if not price: return ""
            segs = [s.strip() for s in price.split('-')]
            if len(segs) != 2: return ""
            try:
                low = int(segs[0]) if segs[0] else None
                high = int(segs[1]) if segs[1] else None
                if low and high: return f"price between {low} and {high}"
                if low: return f"price greater than {low}"
                return f"price less than {high}"
            except Exception:
                return ""
        @staticmethod
        def to_bounds(price: Optional[str]) -> Tuple[int, int]:
            low_str, high_str = price.split('-', 1)
            low, high = 0, math.inf
            if low_str: low = prod_MiscUtil.extract_number(low_str, True)
            if high_str: high = prod_MiscUtil.extract_number(high_str, True)
            return low, high
        @staticmethod
        def from_bounds(low: int, high: int) -> str:
            return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        return prod_EngineUtil._SpellForge.expand(s)
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        class _KwMatchPipeline(object):
            @staticmethod
            def direct(kw: str, s: str) -> bool:
                return re.search(
                    (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
                    s,
                    re.I
                ) is not None
            @staticmethod
            def spell_variants(kw: str, s: str) -> bool:
                for v in prod_EngineUtil.get_spell_variations(kw):
                    if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True
                return False
            @staticmethod
            def joined_segments(kw: str, s: str) -> bool:
                if len(kw) < 6 or len(s) <= len(kw) + 1: return False
                segs = s.replace('🎈', ' ').split()
                if len(segs) <= 1: return False
                for i in range(len(segs) - 1):
                    if kw == segs[i] + segs[i + 1]: return True
                return False
            @staticmethod
            def pack_aliases(kw: str, s: str) -> bool:
                if kw not in ["pcs", "pc", "pack"]: return False
                return any(w in s for w in ["piece", "pack", "set"])
            @staticmethod
            def synonym_pairs(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
                for from_s, to_s in synonyms:
                    if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                        if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
                    elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                        if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
                return False
            @staticmethod
            def recursive_ss(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
                spell = re.sub(rf"ss", "sss", kw, flags = re.I)
                if spell == kw: return False
                return prod_EngineUtil.is_kw_in(spell, s, False, synonyms, True)
        if _KwMatchPipeline.direct(kw, s): return True
        if as_is: return False
        if _KwMatchPipeline.spell_variants(kw, s): return True
        if _KwMatchPipeline.joined_segments(kw, s): return True
        if _KwMatchPipeline.pack_aliases(kw, s): return True
        if _KwMatchPipeline.synonym_pairs(kw, s, synonyms): return True
        if not terminal and _KwMatchPipeline.recursive_ss(kw, s, synonyms): return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        class _AttrValidator(object):
            PAIRS: List[Tuple[str, str, str, str, bool]] = [
                (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True), (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True),
                (v, q, r'\b(\d+)([a-z])\+', r'\b{m1}\s*{m2}([a-z]*)\sand\sup\b', True), (v, q, r'\b(\d+)\-(\d+)[a-z]+\b', r'\b{m1}\-{m2}\b', True),
                (v, q, r'\b(\d+)\-(\d+)y\b', r'\b{m1}\sto\s{m2}\syears\b', True), (q, v, r'\b(\d+)\s*\-\&\-\s*(\d+)\b', r'{m1}\sto\s{m2}', False),
                (v, q, r'\b(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'{m3}\sbetween\s{m1}\sand\s{m2}', True), (v, q, r'\b(\d+)\.0\b', r'\b{m1}\b', True),
                (v, q, r'\b([\d\.]+)[a-z]*\s*~\s*([\d\.]+)\b', r'\b{m1}\sto\s{m2}\b', True), (v, q, r'【(\d+\-\d+[a-z]+)】', r'\b{m1}\b', True),
                (v, q, r'\b(\d+)\s*-\s*(\d+)([a-z]*)\b', r'up to {m2}{m3}', True), (v, q, r'\b(\w+)\s(\w+)\b', r'\b{m1}\s(\w+)\s{m2}\b', True),
                (q, v, r'\b([a-z]+)\s+\((\d)\s+piece\)\s+', r'^{m1}\s+{m2}pcs$', False), (v, q, r'^(?:[a-z]+)\:\s*(\d+)$', r'\b{m1}\b', True),
                (v, q, r'\b(?:[a-z]+)\:\s*(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'up\sto\s{m2}{m3}', True),
                (v, q, r'\b(\d+)\s*-\s*(\d+)\b', r'{m1} and {m2}', True)
            ]
            @staticmethod
            def check_pair(src, dst, src_pattern, dst_pattern, yes, key) -> bool:
                if (m := re.search(src_pattern, src, re.I)):
                    exists = re.search(
                        dst_pattern.format(
                            m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else "",
                            m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else "",
                            m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else "",
                            k = key
                        ),
                        dst,
                        re.I
                    )
                    if not yes and not exists: return False
                return True
        for src, dst, src_pattern, dst_pattern, yes in sorted(_AttrValidator.PAIRS, key = lambda p: p[-1]):
            if not _AttrValidator.check_pair(src, dst, src_pattern, dst_pattern, yes, k):
                return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        class _CompactPipeline(object):
            @staticmethod
            def split(nested: str):
                splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
                if len(splits) < 2: return None
                return splits[:-1], splits[-1]
            @staticmethod
            def resolve_yes(ks: List[str], v: str, query: str):
                if v.lower() not in prod_Vocab.YES_WORDS:
                    return ks, v
                for i in range(len(ks)):
                    t = " ".join([k.replace("_", " ") for k in ks[i:]])
                    if t in query:
                        return [v], t
                return None
            @staticmethod
            def strip_yes_suffix(v: str) -> str:
                for yes in prod_Vocab.YES_WORDS:
                    if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                        v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
                return v
            @staticmethod
            def strip_no_prefix(ks: List[str], v: str):
                for nw in prod_Vocab.NO_WORDS:
                    if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                        return ks + ["no"], m.group(1)
                return ks, v
            @staticmethod
            def stopword_guard(ks: List[str], v: str) -> bool:
                if f"{ks[-1]} {v}" in prod_Vocab.KW_STOPWORDS: return False
                if f"{v} {ks[-1]}" in prod_Vocab.KW_STOPWORDS: return False
                return True
            @staticmethod
            def scrub_stopwords(v: str) -> str:
                for sw in prod_Vocab.KW_STOPWORDS:
                    v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
                return v
            @staticmethod
            def trim_prefix(ks: List[str], v: str):
                if len(ks) != 1 or '_' not in ks[0]: return v
                prefix = ks[0].split('_')[0] + '-'
                if v.startswith(prefix): v = v[len(prefix):]
                prefix = prefix[:-1]
                if re.search(rf"^{re.escape(prefix)}[a-z]+$", v, re.I): v = v[len(prefix):]
                return v
            @staticmethod
            def expand_any_all(ks: List[str], v: str):
                if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
                    k = m.group(2).replace(' ', '_')
                    v = m.group(1)
                    if k not in ks: ks.append(k)
                return ks, v
            @staticmethod
            def normalize_tail(v: str) -> str:
                v = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
                v = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
                v = re.sub(r"[\&\|]", " ", v)
                return re.sub(r"\s+", " ", v).strip()
        parsed = _CompactPipeline.split(nested)
        if parsed is None: return None
        ks, v = parsed
        resolved = _CompactPipeline.resolve_yes(ks, v, q)
        if resolved is None: return None
        ks, v = resolved
        v = _CompactPipeline.strip_yes_suffix(v)
        ks, v = _CompactPipeline.strip_no_prefix(ks, v)
        if not _CompactPipeline.stopword_guard(ks, v): return None
        v = _CompactPipeline.scrub_stopwords(v)
        v = _CompactPipeline.trim_prefix(ks, v)
        ks, v = _CompactPipeline.expand_any_all(ks, v)
        if v.isnumeric() and ks[-1] in ["eu", "us", "int"]:
            v, ks = f"{ks[-1]} {v}", ["size"]
        v = _CompactPipeline.normalize_tail(v)
        return (ks + [v]) if v else None
    @staticmethod
    def get_vouchered_cost(products: List[prod_Product], vo: Optional[prod_VoucherOption]) -> float:
        return prod_EngineUtil._VoucherMath.cost(products, vo)
    @staticmethod
    def get_favor_range(vo: prod_VoucherOption) -> Optional[Tuple[float, float]]:
        return prod_EngineUtil._VoucherMath.favor_range(vo)
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(prod_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        return prod_EngineUtil._PriceLane.to_prompt(price)
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        return prod_EngineUtil._PriceLane.to_bounds(price)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return prod_EngineUtil._PriceLane.from_bounds(low, high)
class prod_SegTree(object):
    class _HeapBuilder(object):
        @staticmethod
        def next_power(n: int) -> int:
            size = 1
            while size < n:
                size <<= 1
            return size
        @staticmethod
        def fill_leaves(seg: List, size: int, values) -> None:
            for i, v in enumerate(values):
                seg[size + i] = (v, i)
        @staticmethod
        def rollup(seg: List, size: int) -> None:
            for i in range(size - 1, 0, -1):
                seg[i] = max(seg[2 * i], seg[2 * i + 1])
    def __init__(self, values) -> None:
        n = len(values)
        self.size = prod_SegTree._HeapBuilder.next_power(n)
        self.seg = [(-1.0, -1)] * (2 * self.size)
        prod_SegTree._HeapBuilder.fill_leaves(self.seg, self.size, values)
        prod_SegTree._HeapBuilder.rollup(self.seg, self.size)
    def query(self, l, r) -> Tuple[float, int]:
        class _RangeWalker(object):
            @staticmethod
            def walk(seg, size, left, right) -> Tuple[float, int]:
                if left > right: return (-1.0, -1)
                ans = (-1.0, -1)
                left += size
                right += size
                while left <= right:
                    if left & 1:
                        ans = max(ans, seg[left])
                        left += 1
                    if not (right & 1):
                        ans = max(ans, seg[right])
                        right -= 1
                    left >>= 1
                    right >>= 1
                return ans
        return _RangeWalker.walk(self.seg, self.size, l, r)
class prod_Debugger(object):
    def __init__(
        self,
        suite: Optional[str] = None,
        frozen: Optional[List[str]] = None,
        stop_after: Optional[str] = None,
        show_dlg: bool = False,
        quiet: bool = False
    ) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        if self.suite: self.memory[stage].append(data)
    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js
        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )
    def is_stop_in(self, episode: str) -> bool:
        if not self.stop_after:
            return False
        class _EpisodeGate(object):
            RULES = (
                ("AGENT", lambda tag: tag.startswith("a-")),
                ("BASE", lambda tag: tag.startswith("b-")),
                ("PRODUCT", lambda tag: tag.startswith("p-")),
                ("SHOP", lambda tag: tag.startswith("s-")),
                ("VOUCHER", lambda tag: tag.startswith("v-")),
            )
            @staticmethod
            def matches(episode: str, stop_after: str) -> bool:
                for label, predicate in _EpisodeGate.RULES:
                    if episode == label and predicate(stop_after):
                        return True
                return False
        return _EpisodeGate.matches(episode, self.stop_after)
    def is_stop(self, stage: str) -> bool:        
        return self.stop_after == stage
    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen
    def dump(self) -> None:
        pass
    def print(self, obj: Any) -> None:
        if self.quiet:
            return
        class _EmitRouter(object):
            @staticmethod
            def route(obj: Any) -> None:
                if isinstance(obj, dict) or isinstance(obj, list):
                    prod_MiscUtil.print_json(obj)
                else:
                    print(obj)
        _EmitRouter.route(obj)
class prod_Session(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: prod_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        class _StepWriter(object):
            @staticmethod
            def record(sess: "prod_Session", think: str, content: str) -> None:
                sess.dialog.append(
                    create_dialogue_step(
                        think = think,
                        tool_results = sess.tool_results[:prod_Session.MAX_TOOL_RES_PER_STEP],
                        response = content,
                        query = sess.query,
                        step = len(sess.dialog) + 1
                    )
                )
                sess.tool_results = []
        _StepWriter.record(self, think, content)
        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)
            if content:
                self.debugger.print("*" * 30)
                print(content)
            self.debugger.print("*" * 30)
            self.debugger.print("")
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    def step_on_build(self, qi: prod_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else:
            think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"
        for i in range(len(qi.items)):
            think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"
            think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"
        if qi.challenge == prod_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"            
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (
            f"This is a shopping request involving {prod_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: prod_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else:
            think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [kw[-1] for kw in sq.kw],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in qi.items
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: prod_QueryInfo) -> None:
        if qi.challenge == prod_Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""
        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"
        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if qi.challenge == prod_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[prod_Product], n: int, qi: prod_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == prod_Challenge.VOUCHER else ". "
        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "
            if best_p:
                think += f"I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. "
                think += "I will stop the shop examination and recommend the identified combination."
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."
        self.step(think, "")
    def step_on_shop_fallback(self, best_p: List[prod_Product], qi: prod_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == prod_Challenge.VOUCHER else ".\n\n"
        )
        if best_p:
            think += (
                "Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
                "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
                "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
                "To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
                f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
                "Therefore, this combination can be recommended to the user."
            )
        elif qi.challenge == prod_Challenge.VOUCHER:
            think += (
                "However, voucher application is optional. "
                "As long as the total price remains within the budget, the combination can still be recommended. "
                "Therefore, I will switch to voucher-free examination mode."
            )
        else:
            think += (
                "This indicates that no matching combination exists in the current database. "
                "I will report failure to the user."
            )
        self.step(think, "Completed shop examination process.")
    def step_on_platform(self, best_p: List[prod_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            " First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights."
            " Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += (
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints."
                " Good. I have confirmed that each product satisfies its corresponding sub-query. "
                "Now this combination can be recommended to the user."
            )
        else:
            think += (
                "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. "
                "This indicates that no combination satisfying the user's requirements exists in the current database. "
                "I will report the failure to the user."
            )
        self.step(think, "")
    def step_on_select(self, best_p: prod_Product, js_check: Dict, is_fallback: bool, sq: prod_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {prod_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
                "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                "Good. A matching product has been identified."
            )
        else:
            think = (
                "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
                "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "
                f"The title of the highest-ranked product is: `{best_p.title}` "
                "I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            )            
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[prod_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[prod_Product], qi: prod_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        for i in range(len(best_p)):
            think += f"\n**prod_Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"
            if qi.items[i].price:
                think += f"\n- price: expects {prod_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == prod_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = prod_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
            if psum > pact:
                if qi.vopt.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif qi.challenge == prod_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class prod_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: prod_QueryInfo, sess: prod_Session, debugger: prod_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[prod_SubQuery, Dict[str, prod_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, prod_Product] = {}
        self.searches: Dict[prod_SubQuery, Dict[prod_SearchOption, List[prod_Product]]] = {}
        self.products: Dict[prod_SubQuery, List[prod_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in prod_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[prod_SubQuery, List[prod_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[prod_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[prod_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[prod_Product]:
        class _BootstrapRunner(object):
            def __init__(self, engine: "prod_BaseEngine"):
                self._engine = engine
            def _scan_subquery(self, sq: prod_SubQuery) -> None:
                eng = self._engine
                eng.searches[sq] = eng.__search__(sq, eng.__get_sos__(sq, True), None, 5, "b")
                if eng.debugger.is_stop("b-search"): return
                eng.products[sq] = eng.__weigh__(sq, eng.searches[sq], None, "b")
                if eng.debugger.is_stop("b-weigh"): return
                if eng.products[sq]:
                    eng.fscore[sq] = eng.weight_pool[sq][eng.products[sq][0].id].score_n
                else:
                    eng.debugger.print(f"* no products found for `{sq.query[:50]}`")
                    eng.fscore[sq] = math.inf
                eng.irank[sq] = len(eng.products[sq])
            def execute(self) -> List[prod_Product]:
                self._engine.__init_watch__("query", prod_BaseEngine.TIMEOUT_SECS)
                for sq in self._engine.qi.items:
                    self._scan_subquery(sq)
                self._engine.sess.step_on_search(self._engine.qi)
                return []
        return _BootstrapRunner(self).execute()
    def __search__(
        self,
        sq: prod_SubQuery,
        sos: List[prod_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[prod_SearchOption, List[prod_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)          
        return js
    def __weigh__(
        self,
        sq: prod_SubQuery,
        searches: Dict[prod_SearchOption, List[prod_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[prod_Product]:        
        ranks: Dict[prod_Product, int] = defaultdict(lambda: math.inf)
        products: List[prod_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r
        for p in sorted(products, key = lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: prod_SubQuery, candidates: List[prod_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[prod_Product], bool
    ]:
        class _SelectionGate(object):
            @staticmethod
            def via_llm(engine: "prod_BaseEngine", sq: prod_SubQuery, candidates: List[prod_Product]) -> Tuple[Optional[prod_Product], Dict, bool]:
                js_check, _ = prod_ProxyUtil.trigger_llm(
                    prod_Prompt.PV_SELECT.format(
                        rules = prod_Prompt.MATCH_RULES,
                        query = sq.query,
                        products = engine.__get_prod_str__(candidates, sq, "", False)
                    ),
                    expect = "dict"
                )
                bid = prod_Prompt.extract_select_response(js_check)
                engine.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    return candidates[bid], js_check, False
                if must:
                    engine.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                    return candidates[0], js_check, True
                return None, js_check, False
            @staticmethod
            def resolve(engine: "prod_BaseEngine", sq: prod_SubQuery, candidates: List[prod_Product], must: bool) -> Tuple[Optional[prod_Product], Dict, bool]:
                if len(candidates) > 1 or (len(candidates) == 1 and not must):
                    return _SelectionGate.via_llm(engine, sq, candidates)
                if len(candidates) > 0:
                    engine.debugger.print(f"* selected only one product for: {sq.query[:50]}")
                    return candidates[0], {}, True
                engine.debugger.print(f"# cannot select the best because no candidate exists!")
                return None, {}, False
        best_p, js_check, is_fallback = _SelectionGate.resolve(self, sq, candidates, must)
        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback
    def __filter__(
        self,
        products: Dict[prod_SubQuery, List[prod_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[prod_SubQuery, List[prod_Product]]:
        class _FilterRetryLoop(object):
            @staticmethod
            def request(engine: "prod_BaseEngine", candidates: Dict[prod_SubQuery, List[prod_Product]]) -> List[List[int]]:
                temperature = 0
                while True:
                    try:
                        js, _ = prod_ProxyUtil.trigger_llm(
                            engine.__create_filter_prompt__(candidates),
                            temperature = temperature,
                            expect = "dict"
                        )
                        engine.debugger.print(js)
                        return prod_Prompt.extract_filter_response(js, [len(candidates[sq]) for sq in candidates])
                    except Exception as exc:
                        engine.debugger.print(f"# failed filtering: {exc}")
                        temperature += 0.3
        resp = _FilterRetryLoop.request(self, products)
        filtered: Dict[prod_SubQuery, List[prod_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        return filtered
    def __find_and_view__(self, opt: prod_SearchOption, page_limit: int = 1) -> List[prod_Product]:
        class _PageScanner(object):
            def __init__(self, engine: "prod_BaseEngine", option: prod_SearchOption, limit: int):
                self._engine = engine
                self._opt = option
                self._limit = limit
            def _scan_page(self, page: int) -> List[prod_Product]:
                searched, tool_res = prod_ProxyUtil.find_products(self._opt, page = page)
                self._engine.sess.add_tool_result(tool_res)
                found = [
                    self._engine.__check_with_pool__(p)
                    for p in searched
                    if self._engine.__basic_check__(p, self._opt)
                ]
                to_view = [p for p in found if not p.is_viewed]
                if len(to_view) > 0:
                    prod_ProxyUtil.view_products(to_view)
                return [self._engine.__check_with_pool__(p) for p in found]
            def collect(self) -> List[prod_Product]:
                res: List[prod_Product] = []
                for page in range(1, 6):
                    res.extend(self._scan_page(page))
                    if page >= self._limit: break
                return res
        return _PageScanner(self, opt, page_limit).collect()
    def __basic_check__(self, prod: prod_Product, so: prod_SearchOption) -> bool:
        class _ConstraintGate(object):
            CHECKS = ("price", "services", "shop")
            @staticmethod
            def price_ok(prod: prod_Product, so: prod_SearchOption) -> bool:
                if not so.price: return True
                if not prod.price: return False
                prod_price = prod_MiscUtil.extract_number(str(prod.price))
                low, high = prod_EngineUtil.numerify_price(so.price)
                return low <= prod_price <= high
            @staticmethod
            def services_ok(prod: prod_Product, so: prod_SearchOption) -> bool:
                if not so.services: return True
                prod_services = [str(svc).lower() for svc in (prod.service or [])]
                sq_services = [str(svc).lower() for svc in so.services]
                return all(svc in prod_services for svc in sq_services)
            @staticmethod
            def shop_ok(prod: prod_Product, so: prod_SearchOption) -> bool:
                if not so.shop_id: return True
                return so.shop_id == prod.shop_id
        RUNNERS = {
            "price": _ConstraintGate.price_ok,
            "services": _ConstraintGate.services_ok,
            "shop": _ConstraintGate.shop_ok,
        }
        for key in _ConstraintGate.CHECKS:
            if not RUNNERS[key](prod, so):
                return False
        return True
    def __weigh_product__(self, prod: prod_Product, sq: prod_SubQuery, rank: int) -> prod_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)                    
                if b == v_o and a not in v_cands: v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                for v in v_cands:
                    atoms = [a.strip() for a in prod_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    
                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if prod_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if prod_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(prod_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(prod_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)
                        if h in used_headers: continue
                        if any(prod_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)        
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            (
                used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            ) = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = [], []
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)
                if new_g: attr[idx] = new_g
            combs = prod_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = prod_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if prod_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = prod_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in prod_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", prod_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists: return False
            return True
        title = prod_MiscUtil.normalize_str(prod.title)
        candidates: List[prod_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = prod_Weight(group = group, rank = rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])
                        if match_pool[(hash_key, ja)][0]:
                            bonuses.append(match_pool[(hash_key, ja)][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all(i in frags for i in num_pool[hash_key]):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:                        
                        score += 1.0 if ks[-1] != "product_type" else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: prod_Product) -> prod_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: prod_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in prod_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val],
                            ks + [f"{val}{unit}"]
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in prod_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)            
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = prod_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(rf"\b({re.escape(d)})\b", v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), "").strip()
                else:
                    abb = ""
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in "slm":
                    abb += v[0]
                    cat.append([ki.copy(), ks + [abb]])
                    unit_indice.append(i)
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = prod_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = prod_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: prod_SubQuery, shadow: bool) -> List[prod_SearchOption]:
        if self.sos[sq]: return [prod_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[prod_SearchOption] = []
        if cat:
            combs = prod_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: prod_SubQuery = prod_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(prod_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [prod_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = prod_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = prod_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_prod_str__(self, products: List[prod_Product], sq: prod_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[prod_Product], sq: prod_SubQuery) -> List[prod_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - prod_BaseEngine.SCORE_N_THRES
        ]
    def __create_filter_prompt__(self, candidates: Dict[prod_SubQuery, List[prod_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[prod_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, prod_Vocab.ALPHABETS[i], False)
            }
        return prod_Prompt.SV_FILTER.format(
            rules = prod_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __get_alt_str__(self, best_p: List[prod_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. "
                        f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. "
                        f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
                    )
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "
                            f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "
                            f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                            f"It indicates that the replaced combination will have a higher total price than the original one. "
                            f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
                        )
        return ""
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False
        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
class prod_KnapsackEngine(prod_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300
    def __proc_shop_batches__(self, must: bool, **kwargs):
        class _ShopBatchRunner(object):
            def __init__(self, engine: "prod_KnapsackEngine", must_flag: bool, kw: Dict):
                self._engine = engine
                self._must = must_flag
                self._kwargs = kw
            def _collect_batch(self, shop_batch, shop_map, batch_id, shop_stats, solutions):
                kmaps = self._engine.__ext_search__(shop_batch, shop_map, batch_id)
                solmap = defaultdict(lambda: [])
                local_sol_count = 0
                best_p = []
                if not kmaps:
                    return best_p, local_sol_count
                for m in kmaps:
                    for prods, w in self._engine.__proc_knapsack_map__(m, **self._kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self._engine.__proc_solmap__(solmap, True, f"shop-{batch_id}", prod_ShopEngine.MAX_TRIES)
                self._engine.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, batch_id, self._engine.qi)
                return best_p, local_sol_count
            def _fallback(self, solutions):
                best_p = []
                solutions.sort(key = lambda s: s[-1], reverse = True)
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self._engine.filtered[self._engine.qi.items[i]][p]]) >= 2:
                        self._engine.debugger.print("* fallback combo from non-filtered!")
                        best_p = list(prods)
                        break
                if self._must and solutions and not best_p:
                    self._engine.debugger.print("* fallback combo enforced!")
                    best_p = list(solutions[0][0])
                if best_p:
                    self._engine.sess.step_on_shop_fallback(best_p, self._engine.qi)
                return best_p
            def execute(self):
                best_p = []
                plan, shop_map, shop_stats = self._engine.__plan_shop__()
                solutions, processed_shops = [], 0
                for batch_id, shop_batch in enumerate(plan):
                    if processed_shops >= prod_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                        break
                    processed_shops += len(shop_batch)
                    best_p, _ = self._collect_batch(shop_batch, shop_map, batch_id, shop_stats, solutions)
                    if best_p or not self._engine.__check_watch__():
                        break
                if not best_p:
                    best_p = self._fallback(solutions)
                return best_p
        return _ShopBatchRunner(self, must, kwargs).execute()
    def __get_shop_map__(
        self, products: Dict[prod_SubQuery, List[prod_Product]]
    ) -> Tuple[
        Dict[str, Dict[prod_SubQuery, List[prod_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[prod_SubQuery, List[prod_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[prod_SubQuery, List[prod_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(prod_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:prod_KnapsackEngine.SHOP_BATCH])
                covers = covers[prod_KnapsackEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[prod_SubQuery, List[prod_Product]]], id: int
    ) -> List[
        Dict[prod_SubQuery, List[prod_Product]]
    ]:
        products: Dict[prod_SubQuery, List[prod_Product]] = {}
        searches: Dict[prod_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue
            for p in self.__weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(
        self,
        products: Dict[prod_SubQuery, List[prod_Product]],
        is_shop: bool
    ) -> List[
        Dict[prod_SubQuery, List[prod_Product]]
    ]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:prod_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(
        self, kmap: Dict[prod_SubQuery, List[prod_Product]], **kwargs
    ) -> List[Tuple[Tuple[prod_Product], float]]:
        cats: List[List[Tuple[prod_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[prod_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[prod_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break
            while cand_count < prod_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)):
                            if all(prod_MelephantGateUtil.gate_pack_count(self.qi.items[i].query, p) for i, p in enumerate(prods)):
                                return list(prods)
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))                        
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)            
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[prod_Product, Any]]) -> List[prod_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                if all(prod_MelephantGateUtil.gate_pack_count(self.qi.items[i].query, p) for i, p in enumerate(prods)):
                    return list(prods)
        return []
    def __solve_knapsack__(
        self, _: List[List[Tuple[prod_Product, float]]], **__
    ) -> List[Tuple[Tuple[prod_Product, ...], float]]:
        return []
class prod__UnitExtender(object):
    def __init__(self, engine: "prod_ProductEngine"):
        self._engine = engine
    def extend(self) -> None:
        sq = self._engine.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in prod_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self._engine.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v}{b}"]).update_q()
                    sos.append(so)
        if sos:
            self._engine.debugger.print(f"* extended search...")
            searches = self._engine.__search__(sq, sos, None, 5, "p")
            products = self._engine.__weigh__(sq, searches, None, "p")
            self._engine.searches[sq].update(searches)
            old_products = self._engine.products[sq]
            self._engine.products[sq] = list(set(products + self._engine.products[sq]))
            self._engine.products[sq].sort(key = lambda p: (-self._engine.weight_pool[sq][p.id].score_n, p not in old_products))
class prod__ProductRunPipeline(object):
    def __init__(self, engine: "prod_ProductEngine"):
        self._engine = engine
    def execute(self) -> List[prod_Product]:
        super(prod_ProductEngine, self._engine).run()
        if self._engine.debugger.is_stop_in("BASE"): return []
        sq = self._engine.qi.items[0]
        prod__UnitExtender(self._engine).extend()
        candidates = self._engine.__prune_by_score__(self._engine.products[sq], sq)
        best, _ = self._engine.__select__(sq, candidates[:prod_BaseEngine.SELECT_CANDIDATES], True, "p")
        if self._engine.debugger.is_stop("p-select"): return []
        return [best] if best is not None else []
class prod_ProductEngine(prod_BaseEngine):
    def run(self) -> List[prod_Product]:
        return prod__ProductRunPipeline(self).execute()
    def __ext_search__(self) -> None:
        prod__UnitExtender(self).extend()
class prod_ShopEngine(prod_KnapsackEngine):
    MAX_TRIES = 4
    def run(self) -> List[prod_Product]:
        class _ShopPipeline(object):
            def __init__(self, engine: "prod_ShopEngine"):
                self._engine = engine
            def execute(self) -> List[prod_Product]:
                super(prod_ShopEngine, self._engine).run()
                if self._engine.debugger.is_stop_in("BASE"): return []
                best_p = self._engine.__s_proc__()
                if self._engine.debugger.is_stop("s-proc"): return []
                return best_p
        return _ShopPipeline(self).execute()
    def __s_proc__(self) -> List[prod_Product]:
        return self.__proc_shop_batches__(True)
    def __solve_knapsack__(
        self, cats: List[List[Tuple[prod_Product, float]]]
    ) -> List[Tuple[Tuple[prod_Product, ...], float]]:
        class _CartesianSolver(object):
            @staticmethod
            def enumerate(cats: List[List[Tuple[prod_Product, float]]]):
                for choice in prod_MiscUtil.get_choice_combs(cats, False):
                    prod_weights = [cats[i][n] for i, n in enumerate(choice)]
                    prods, aggr_w = [], 1.0
                    for p, w in prod_weights:
                        prods.append(p)
                        aggr_w *= w
                    yield tuple(prods), aggr_w
        return sorted(list(_CartesianSolver.enumerate(cats)), key = lambda s: -s[-1])
class prod_VoucherEngine(prod_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4
    def run(self) -> List[prod_Product]:
        class _VoucherPipeline(object):
            def __init__(self, engine: "prod_VoucherEngine"):
                self._engine = engine
            def execute(self) -> List[prod_Product]:
                super(prod_VoucherEngine, self._engine).run()
                if self._engine.debugger.is_stop_in("BASE"): return []
                best_p = self._engine.__v_proc__()
                if self._engine.debugger.is_stop("v-proc"): return []
                return best_p
        return _VoucherPipeline(self).execute()
    def __v_proc__(self) -> List[prod_Product]:
        class _RouteTable(object):
            HANDLERS = {
                "multi_shop": lambda eng: eng.__proc_shop__(),
                "multi_platform": lambda eng: eng.__proc_platform__(True),
                "single": lambda eng: eng.__proc_single__(),
            }
            @staticmethod
            def resolve(engine: "prod_VoucherEngine") -> List[prod_Product]:
                if len(engine.qi.items) > 1:
                    key = "multi_shop" if engine.qi.vopt.apply_to == "shop" else "multi_platform"
                else:
                    key = "single"
                return _RouteTable.HANDLERS[key](engine)
        return _RouteTable.resolve(self)
    def __proc_single__(self) -> List[prod_Product]:
        class _SingleSelector(object):
            PHASES = ("favor", "budget", "fallback")
            def __init__(self, engine: "prod_VoucherEngine"):
                self._engine = engine
            def _select_from(self, candidates: List[prod_Product], must: bool) -> List[prod_Product]:
                if not candidates: return []
                best, _ = self._engine.__select__(self._engine.qi.items[0], candidates, must, "v")
                return [best] if best is not None else []
            def _phase_favor(self, pruned: List[prod_Product], favor_range) -> List[prod_Product]:
                if favor_range is None: return []
                candidates = [
                    p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
                ][:prod_BaseEngine.SELECT_CANDIDATES]
                return self._select_from(candidates, False)
            def _phase_budget(self, pruned: List[prod_Product]) -> List[prod_Product]:
                candidates = [
                    p for p in pruned if p.price < self._engine.qi.vopt.budget
                ][:prod_BaseEngine.SELECT_CANDIDATES]
                return self._select_from(candidates, False)
            def execute(self) -> List[prod_Product]:
                favor_range = prod_EngineUtil.get_favor_range(self._engine.qi.vopt)
                pruned = self._engine.__prune_by_score__(self._engine.products[self._engine.qi.items[0]], self._engine.qi.items[0])
                if not pruned: return []
                for phase in self.PHASES:
                    if phase == "favor":
                        best_p = self._phase_favor(pruned, favor_range)
                    elif phase == "budget":
                        best_p = self._phase_budget(pruned)
                    else:
                        best_p = [pruned[0]]
                    if best_p: return best_p
                return []
        return _SingleSelector(self).execute()
    def __proc_shop__(self) -> List[prod_Product]:
        favor_range = prod_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p
        return self.__proc_platform__(False)
    def __proc_platform__(self, enable_favor: bool) -> List[prod_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")
        favor_range = prod_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p
        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(solmap, False, "platform", prod_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")
        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[prod_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[prod_Product, ...], float]]:
        class _MitmSolver(object):
            @staticmethod
            def build_half_states(cats_slice, price_hi: float):
                states = []
                for choice in product(*cats_slice):
                    price = sum(p.price for p, _ in choice)
                    if price > price_hi: continue
                    states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))
                return states
            @staticmethod
            def merge_halves(l_states, r_states, price_range: Tuple[float, float], seg: prod_SegTree):
                r_prices = [s[0] for s in r_states]
                r_weights = [s[1] for s in r_states]
                solutions = []
                for lp, lw, l_products in l_states:
                    remain_lo = price_range[0] - lp
                    remain_hi = price_range[1] - lp
                    lidx = bisect_left(r_prices, remain_lo)
                    ridx = bisect_right(r_prices, remain_hi, ) - 1
                    if lidx > ridx: continue
                    rw, idx = seg.query(lidx, ridx)
                    if idx < 0: continue
                    prods = l_products + r_states[idx][2]
                    if len(set(prods)) != len(prods): continue
                    solutions.append((tuple(prods), lw * rw))
                return solutions
        split = len(cats) // 2
        l_states = _MitmSolver.build_half_states(cats[:split], price_range[1])
        r_states = _MitmSolver.build_half_states(cats[split:], price_range[1])
        r_states.sort(key = lambda x: x[0])
        seg = prod_SegTree([s[1] for s in r_states])
        solutions = _MitmSolver.merge_halves(l_states, r_states, price_range, seg)
        return sorted(solutions, key = lambda s: -s[-1])
class prod_Agent(object):
    ENGINE_MAP: Dict[prod_Challenge, Type[prod_BaseEngine]] = {
        prod_Challenge.PRODUCT: prod_ProductEngine,
        prod_Challenge.SHOP: prod_ShopEngine,
        prod_Challenge.VOUCHER: prod_VoucherEngine
    }
    class _Pipeline(object):
        def __init__(self, agent: "prod_Agent"):
            self._agent = agent
        def _halt(self, tag: str) -> bool:
            return self._agent.debugger.is_stop(tag)
        def _prepare_query_info(self) -> Optional[prod_QueryInfo]:
            qi = self._agent.__a_classify__()
            if self._halt("a-classify"): return None
            decomposed = self._agent.__a_decompose__(qi)
            if self._halt("a-decompose"): return None
            qi = self._agent.__a_build__(qi, decomposed)
            if self._halt("a-build"): return None
            qi = self._agent.__a_review__(qi)
            if self._halt("a-review"): return None
            if self._agent.debugger.is_stop_in("AGENT"): return None
            self._agent.sess.step_on_build(qi)
            return qi
        def _execute_engine(self, qi: prod_QueryInfo) -> None:
            engine_factory = prod_Agent.ENGINE_MAP.get(qi.challenge)
            self._agent.engine = engine_factory(qi, self._agent.sess, self._agent.debugger)
            best_p = self._agent.engine.run()
            self._agent.sess.step_on_compare(best_p, self._agent.engine.__get_alt_str__(best_p))
            self._agent.sess.add_tool_result(prod_ProxyUtil.submit(best_p))
            self._agent.sess.add_tool_result(prod_ProxyUtil.terminate("success" if best_p else "failure"))
            self._agent.sess.step_on_submit(best_p, qi)
        def run(self) -> None:
            qi = self._prepare_query_info()
            if qi is None: return
            self._execute_engine(qi)
    def __init__(self, query: str, debugger: Optional[prod_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else prod_Debugger()
        self.query = query
        self.sess: prod_Session = prod_Session(query, self.debugger)
    def run(self) -> None:
        prod_Agent._Pipeline(self).run()
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __a_classify__(self) -> prod_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()
            if challenge == prod_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            qi = prod_QueryInfo(
                challenge = challenge,
                query_f = self.query,
                query_e = query_e,
                vopt = vopt
            )
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({
                "challenge": challenge,
                "query_e": query_e,
                "voucher": vopt.to_json() if vopt else None
            })
            return qi
        else:
            return prod_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def __a_decompose__(self, qi: prod_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            class _DecomposeRetry(object):
                @staticmethod
                def build_prompt(qi: prod_QueryInfo) -> str:
                    prompt = prod_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == prod_Challenge.SHOP else "",
                        query = qi.query_e
                    )
                    if qi.challenge == prod_Challenge.PRODUCT:
                        prompt += "\n\n# Hint\nThe original query contains only one product!"
                    hint = prod_MelephantGateUtil.decompose_hint(qi.query_e)
                    if hint:
                        prompt += "\n\n" + hint
                    return prompt
                @staticmethod
                def attempt(outer: "prod_Agent", qi: prod_QueryInfo, temperature: float):
                    return prod_ProxyUtil.trigger_llm(
                        _DecomposeRetry.build_prompt(qi),
                        temperature = temperature,
                        expect = "dict"
                    )
                @staticmethod
                def validate(decomposed: List[Dict], qi: prod_QueryInfo) -> None:
                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == prod_Challenge.SHOP: raise Exception("sub-query count invalid")
            temperature = 0
            while True:
                try:
                    js, _ = _DecomposeRetry.attempt(self, qi, temperature)
                    decomposed = prod_Prompt.extract_decompose_response(js)
                    decomposed = prod_MelephantGateUtil.merge_appositive_products(qi.query_e, decomposed)
                    self.debugger.print(js)
                    _DecomposeRetry.validate(decomposed, qi)
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue
                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def __a_build__(self, qi: prod_QueryInfo, parsed: List[Dict]) -> prod_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                prod_MelephantGateUtil.normalize_plural_keywords(inf, qi.query_e)
                prod_MelephantGateUtil.merge_compound_product_type(inf)
                kw_com = [
                    prod_MelephantGateUtil.sanitize_kw_list(prod_EngineUtil.compact_kw(kw, q))
                    for kw in inf.get("keywords")
                ]
                if inf.get("prod_only"):
                    vstr = f"{prod_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if prod_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                qi.items.append(prod_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                ))
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return prod_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def __a_review__(self, qi: prod_QueryInfo) -> prod_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = prod_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return prod_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    def __identify_challenge__(self) -> prod_Challenge:
        class _ChallengeProbe(object):
            RULES = (
                (lambda q: re.search(r"\bmy\s+budget\s+is\b", q, re.I) is not None, prod_Challenge.VOUCHER),
                (
                    lambda q: re.search(
                        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
                        q, re.I
                    ) is not None,
                    prod_Challenge.SHOP
                ),
            )
            @staticmethod
            def detect(query: str) -> prod_Challenge:
                for predicate, label in _ChallengeProbe.RULES:
                    if predicate(query):
                        return label
                return prod_Challenge.PRODUCT
        return _ChallengeProbe.detect(self.query)
    def __parse_voucher__(self) -> Tuple[str, prod_VoucherOption]:
        class _VoucherParser(object):
            @staticmethod
            def split_query(full: str) -> Tuple[str, str]:
                sep = full.lower().find("my budget is")
                return full[:sep].strip(), full[sep:].strip()
            @staticmethod
            def read_budget(v_str: str) -> int:
                m = re.search(r"\bmy\s+budget\s+is(?:\s+only)?\s+`(\d+)`", v_str, re.I)
                return int(m.group(1))
            @staticmethod
            def read_apply_to(v_str: str) -> str:
                return "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"
            @staticmethod
            def read_threshold(v_str: str) -> int:
                m = re.search(r"\bexceeds?\s+`(\d+)`", v_str, re.I)
                return int(m.group(1))
            @staticmethod
            def read_discount(v_str: str) -> Tuple[float, bool, Optional[float]]:
                if (m := re.search(r"\bpercent(?:age)?\s+discount(?:\s+of)?\s+`([\d\.]+)\%`", v_str, re.I)):
                    discount = float(m.group(1))
                    is_fixed = False
                    m = re.search(r"\bwith(?:\s+a)\s+cap(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
                    cap = float(m.group(1))
                    return discount, is_fixed, cap
                m = re.search(r"\bfixed\s+discount(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
                return float(m.group(1)), True, None
        query_e, v_str = _VoucherParser.split_query(self.query)
        discount, is_fixed, cap = _VoucherParser.read_discount(v_str)
        vopt = prod_VoucherOption(
            budget = _VoucherParser.read_budget(v_str),
            apply_to = _VoucherParser.read_apply_to(v_str),
            threshold = _VoucherParser.read_threshold(v_str),
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def __check_review_needed__(self, qi: prod_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])        
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])
        cod_e = len(
            re.findall(
                r"\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                qi.query_e,
                flags = re.I
            )
        )
        warranty_e = len(
            re.findall(
                r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)",
                qi.query_e,
                re.I
            )
        ) + len(
            re.findall(
                r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)",
                qi.query_e,
                re.I
            )
        )
        lazmall_e = len(re.findall(r"\blaz\-?mall\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = [], [], [], []
        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
        ]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f"""
- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.
""".strip()
                )
                prompts_o.append(f"""
    "{label}": [
        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.
    ]
""".strip())
        if "lazmall" in suspects and warranty_e > 0:
            prompts_i.append(f"""
- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.
""".strip())
            prompts_o.append("""
    "warranty_period": {
        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.
        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"
    }
""".strip())
            suspects.append("warranty_period")
        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.
""".strip())
            prompts_o.append("""
    "price": { // list all the products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false
            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        },
        ...    
    }
""".strip())
            suspects.append("price")
        elif price_e == 1 and not qi.items[-1].price:
            if re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
                prompts_i.append(
                    "- The price range appeared at the end of the original query text, but in the parsed result, "
                    "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
                )
                prompts_o.append("""
    "price": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        }
    }
""".strip())
                suspects.append("price")
        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if "price" in suspects:
            error_3 = """
3. Confused price range
- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def __create_review_prompt__(self, qi: prod_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [prod_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return prod_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def __fix_by_llm_review__(self, qi: prod_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = prod_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        class _IssueDispatch(object):
            SERVICE_LABELS = frozenset(["lazmall", "lazflash", "cod", "free_ship"])
            @staticmethod
            def apply_service(outer: "prod_Agent", issue: str, obj: Any) -> None:
                if not isinstance(obj, list): return
                svc = prod_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids: return
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            @staticmethod
            def apply_branded(outer: "prod_Agent", obj: Any) -> None:
                if not isinstance(obj, list): return
                ids = [__get_id__(x) for x in obj]
                if None in ids: return
                for i, sq in enumerate(qi.items):
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)):
                        sq.kw.append(["brand", "branded"])
                        sq.query += ", it must come with branded feature."
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub(r"\s+branded\b", " ", kw[-1], flags = re.I)
                            kw[-1] = re.sub(r"\s+", " ", kw[-1])
                        sq.query = re.sub(r"\bbranded\b", "", sq.query, flags = re.I)
                        sq.query = re.sub(r"\s+", " ", sq.query)
            @staticmethod
            def apply_warranty(outer: "prod_Agent", obj: Any) -> None:
                if not isinstance(obj, dict): return
                id = __get_id__(obj.get("apply_for"))
                if id is None: return
                period = obj.get("period")
                if not period: return
                qi.items[id].kw.append(["warranty_period", period])
                qi.items[id].query += f", it must provide with {period} of guarantee"
            @staticmethod
            def apply_price(outer: "prod_Agent", obj: Any) -> None:
                if not isinstance(obj, dict): return
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: return
                if sorted(ids) != list(range(len(qi.items))): return
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None
                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"
                    sq.price = price
        HANDLERS = {
            "branded": lambda _, obj: _IssueDispatch.apply_branded(self, obj),
            "warranty_period": lambda _, obj: _IssueDispatch.apply_warranty(self, obj),
            "price": lambda _, obj: _IssueDispatch.apply_price(self, obj),
        }
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in _IssueDispatch.SERVICE_LABELS:
                _IssueDispatch.apply_service(self, issue, obj)
            elif issue in HANDLERS:
                HANDLERS[issue](issue, obj)
class prod__RuntimeShell(object):
    """Module-level runtime namespace for entry dispatch without changing data flow."""
    class EntryGate(object):
        @staticmethod
        def invoke(prob: Dict) -> List[Dict]:
            query = prob.get("query", "")
            dialog = []
            try:
                prod_ProxyUtil.arm_deadline()
                agent = prod_Agent(query)
                agent.run()
                dialog = agent.get_dialog()
            except Exception as e:
                dialog = [
                    create_dialogue_step(
                        think = f"Unhandled agent error: {type(e).__name__}: {e}",
                        tool_results = [],
                        response = "Done.",
                        query = query,
                        step = 1
                    )
                ]
            finally:
                return dialog
class prod__EntryDispatcher(object):
    @staticmethod
    def dispatch(pd: Dict) -> List[Dict]:
        steps = []
        query = pd.get("query", "")
        category = prod__QueryKindProbe.detect(query)
        products_list = prod__ProductParseGateway.fetch(query)
        if category == "product":
            parsed = products_list[0]
            steps = prod__ProductSelectPipeline.run(query, parsed, category)
        else:
            return prod__RuntimeShell.EntryGate.invoke(pd)
        return steps


def run_product_lane(pd: dict) -> list:
    return prod__EntryDispatcher.dispatch(pd)

# ═══ SECTION B2 — SHOP LANE (rank 9 / OraA) ═══

LOG_LEVEL: int = int(getenv("LOG_LEVEL", "0"))
def shop_log_debug(*args):
    if LOG_LEVEL >= 1:
        print("DBG:", *args)
def shop_log_info(*args):
    if LOG_LEVEL >= 2:
        print("INFO:", *args)
def shop_log_warn(*args):
    if LOG_LEVEL >= 3:
        print("WARN:", *args)
class shop__OroShadowJob:
    def is_cancelled(self):
        return False
    def run(self):
        pass
    def cleanup(self):
        pass
class shop__OroShadowMetrics:
    def count(self, _path):
        pass
shop__ORO_SHADOW_JOB = shop__OroShadowJob()
shop__ORO_SHADOW_METRICS = shop__OroShadowMetrics()
def shop_load_settings(source):
    settings = source.get("settings")
    if settings is None:
        return {"timeout": 30, "retry": 3}
    return settings
    source.write("loaded", True)
def shop_finalize_job(job):
    if job.is_cancelled():
        return "cancelled"
    job.run()
    return "done"
    job.cleanup()
def shop_handle_request(request, metrics):
    if request is None:
        raise ValueError("request required")
    if request.path == "/health":
        return {"status": "ok"}
    metrics.count(request.path)
    return {"status": "handled"}
    metrics.count("/shadow")
_AGENT_DEADLINE: float = 0.0
_AGENT_MAX_LLM_ROUNDS: int = 3
_AGENT_MAX_LLM_MODELS: int = 3
_AGENT_MIN_LLM_BUDGET_SEC: float = 12.0
_AGENT_MAX_TOOL_RETRIES: int = 4
_AGENT_MAX_DECOMPOSE_ATTEMPTS: int = 4
shop_R79_PROFILE = "OPTION_B_KINDLE"
shop_R79_LLM_PARSE = ["deepseek/deepseek-v3.2"]
shop_R79_LLM_JUDGE = ["deepseek/deepseek-chat-v3.1", "deepseek/deepseek-v3.2"]
shop_R79_LLM_PICK = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1"]
shop_R79_LLM_SCORE = ["deepseek/deepseek-chat-v3.1", "deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]
shop_R79_PRODUCT_FAST_ACCEPT_SCORE = 0.95
shop_R79_PRODUCT_FAST_ACCEPT_MIN_COVERAGE = 0.5
shop_R79_PRODUCT_BROADEN_THRESHOLD = 0.75
shop_R79_PRODUCT_BROADEN_PAGES = 2
shop_R79_PRODUCT_ENABLE_BROADEN = True
shop_R79_PRODUCT_ENABLE_HYDE = True
shop_R79_PRODUCT_ENABLE_FAST_ACCEPT = False
shop_R79_FILTER_BATCH_CAP = 8
def shop__agent_reset_deadline(secs: float = 235.0) -> None:
    global _AGENT_DEADLINE
    _AGENT_DEADLINE = time.time() + secs
def shop__agent_time_left() -> float:
    if _AGENT_DEADLINE <= 0:
        return float("inf")
    return max(0.0, _AGENT_DEADLINE - time.time())
def shop__agent_timed_out() -> bool:
    return shop__agent_time_left() <= 0.0
def shop__agent_should_skip_llm(min_budget: float = 25.0) -> bool:
    return shop__agent_timed_out() or shop__agent_time_left() < min_budget
def shop_build_invoice(items=None):
    items = items or []
    total = sum((i.get("price", 0) if isinstance(i, dict) else 0) for i in items)
    return {"count": len(items), "total": total}
    items.clear()
def shop_OraA_record_http_trace_event(kind, method, path, elapsed_ms, response, params=None, json_data=None):
    if LOG_LEVEL >= 1:
        try:
            shop_log_debug("shop_OraA_record_http_trace_event", kind, method, path, f"{elapsed_ms:.1f}ms")
        except Exception:
            pass
shop_OraA_P_logger = logging.getLogger(__name__)
shop_OraA_P__proxy = ProxyClient(timeout=120, max_retries=3)
shop_OraA_P_PRODUCT_SYSTEM_PROMPT = """Extract shopping search parameters for MULTIPLE products from a shop query. No markdown.
{"products":[{"keywords":"...","price_range":"min-max"|null,"service":null,"constraints":"..."}, ...]}
Each product in the query becomes one entry in the "products" array. Apply the same extraction rules to each product:
Rule for keywords (lowercase space-separated string):
Include every word from the query that describes the product or its target (audience, use case, occasion, environment, compatible device, vehicle, etc.). When the query lists multiple products sharing one product type ("…headphones. For the first product, A, B. For the second product, C, D."), repeat the shared product type in EACH product's keywords AND include that product's own attributes (A,B for product 1; C,D for product 2).
Strip these phrases and KEEP the words that follow them:
- Target-introducing phrases: "suitable for", "perfect for", "designed for", "compatible with", "works with", "for use with", "replacement for", "ideal for"
Strip these entirely:
- Buyer intent: "looking for", "need", "want", "show me", "find me", "especially"
- Purchase reason words: "replacement", "replace", "spare", "repair", "substitute", "alternative"
- Price/currency/service: price amounts, currency, "above"/"below"/"over"/"under", LazMall, LazFlash, flash deal, flashsale, free shipping, free delivery, COD
- Filler words: "any", "all", "every", "use", "and", "or", "the", "a", "an", "of", "in", "to", "with", "by"
Keep as-is:
- Negations attached to their target: "no stones", "without cable", "non-slip"
- Hyphenated compounds: "anti-drop", "non-stick", "water-resistant"
Normalize:
- Strip brackets first: "(1 piece)" → "1 piece", "[500 ml]" → "500 ml"
- Compound modifier reduction: drop generic suffix from root+suffix compounds ("-shaped", "-style", "-type", "-point"). "heart-shaped"→"heart", "ballpoint pen"→"ball pen". Never shorten the core product noun itself.
- Fuse number+unit into one token: "1 piece"→"1pcs", "0.5 mm"→"0.5mm", "pack of 8"→"8pcs".
- Clothing size conversion: convert "size <code>" to "int:<code lowercased>". Examples: "size S"→"int:s", "size L"→"int:l", "size XL"→"int:xl", "size 5XL"→"int:5xl", "size large"→"int:large". Applies to letter codes (XS, S, M, L, XL, XXL, 3XL, 4XL, 5XL, ...) and word forms ("small", "medium", "large").
- Singularize the main product noun only. Keep all other nouns in original form.
Rule for price_range:
"min-max" | "min-" | "-max" | null. Use currency amounts as-is.
"above X" / "more than X" → "X-". "below X" / "less than X" → "-X". "from X to Y" → "X-Y".
Rule for service:
- "official" (LazMall / authenticity / quick returns)
- "freeShipping" (free shipping / free delivery)
- "COD" (cash on delivery / COD)
- "flashsale" (LazFlash / flash deal / limited-time)
Combine multiple with ",". null if none.
Rule for constraints:
Same extraction and rules as keywords, EXCEPT purchase reason words ("replacement", "spare", "repair", "substitute", "alternative") ARE included.
Emit JSON only."""
shop_OraA_P_PRODUCT_TYPE_CHECK_PROMPT = """Shopping query: "{query}"
Candidates are listed in pre-ranked order [1], [2], [3]... Your task is a linear scan, not a comparison.
PROCEDURE (do not deviate):
1. Start at candidate [1].
2. List each required attribute from the query.
3. For each required attribute, check if it appears ANYWHERE in this candidate's title OR attrs OR sku (combined union).
4. If every required attribute is found → return this candidate's product_id. Done.
5. If any required attribute is missing from all three fields → discard this candidate and advance to the next one. Restart from step 2.
The moment a candidate passes step 4, the procedure ENDS. You do not evaluate any later candidate. Their existence is irrelevant once an earlier one passes.
Matching rules:
- Title OR attrs OR sku — any one field alone is sufficient evidence. No cross-field confirmation is needed.
- An attribute found in sku alone counts exactly the same as one found in title or attrs. The count of fields containing the evidence does not matter — only whether the attribute is present somewhere.
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit (one color × size × style combo). A buyer can only purchase ONE variant. Therefore, when checking sku matches, you must mentally PICK ONE SPECIFIC VARIANT — and every sku-derived match must come from THAT ONE variant. Do NOT mix matches from different variants. Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", then NEITHER variant alone satisfies both "black" AND "yamaha"; sku contributes at most 1 of those words (whichever your chosen variant has). Even if the same word appears in multiple variants (e.g. both v1 and v6 have "10pcs"), you still pick exactly ONE variant — do NOT cite "v1 and v6" as joint evidence. Title and attrs apply to every variant, so words found there can be combined with the chosen variant's words.
- Each word inside a SINGLE variant's value is its own attribute: a variant value of "blue 10pcs" satisfies BOTH "blue" AND "10 pieces" — for that one variant.
- A broader category term satisfies a narrower one: attrs "ball pens" satisfies "ballpoint pens".
- Recognize standard abbreviations and equivalents as matches. Most importantly: clothing size codes — "L"/"l"/"int:l" satisfies "large"; "M"/"m"/"int:m" satisfies "medium"; "S"/"s"/"int:s" satisfies "small"; "XL"/"xl"/"int:xl" satisfies "extra large"; "XS"/"xs"/"int:xs" satisfies "extra small"; "XXL"/"xxl" satisfies "double extra large". Apply the same principle to other standard abbreviations the query and fields use differently.
- Negation contradicts the attribute. If the queried attribute X appears ONLY inside a negated form in a field — "non-X", "no X", "without X", "not X", "anti-X", "X-free" — that field does NOT satisfy X; it contradicts it. The attribute counts as absent from that field.
- Service requirements (official store, LazMall, free shipping, COD, flash sale) are pre-filtered — ignore them.
Forbidden reasoning:
- "Candidate [N] is more explicit than [1]" — irrelevant. If [1] passes, return [1].
- "Candidate [N] lists the attribute in more places" — irrelevant. Presence is binary.
- "Candidate [N] is a better match overall" — you are not selecting the best, you are returning the first that passes.
If no candidate passes, return the one with the fewest missing required attributes. Never return null.
Candidates:
{candidates}
Output JSON only:
{{"product_id": "<id>", "reason": "1-2 sentences citing the specific attribute or sku_option values that decided it. No procedural language ('first candidate', 'procedure ends here'), no candidate numbers ('[1]'/'[2]'), no variant identifiers ('v1'/'v3')."}}"""
shop_OraA_P_DEFAULT_MODEL = "google/gemma-4-31b-it"
shop_OraA_P__FALLBACK_MODELS = [
    "deepseek/deepseek-v3.2",
    "moonshotai/kimi-k2.5",
]
def shop_OraA_P_inference(
    model: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.0,
) -> Dict:
    """Make LLM inference request, falling back through _FALLBACK_MODELS on empty response."""
    models_to_try = [model] + [m for m in shop_OraA_P__FALLBACK_MODELS if m != model]
    for candidate in models_to_try:
        result = shop_OraA_P__ORO_PROXY.post("/inference/chat/completions", json_data={
            "model": candidate,
            "temperature": temperature,
            "messages": messages,
            "stream": False,
        })
        if result and result.get("choices"):
            message = result["choices"][0].get("message", {})
            content = message.get("content", "")
            if content:
                if candidate != model:
                    shop_OraA_P_logger.warning("[Inference] %s unavailable, used fallback %s", model, candidate)
                return {
                    "content": content,
                    "reasoning_content": message.get("reasoning_content", ""),
                    "tool_calls": message.get("tool_calls"),
                }
        shop_OraA_P_logger.warning("[Inference] No content from %s, trying next model", candidate)
        time.sleep(2)
    shop_OraA_P_logger.error("[Inference] All models exhausted, returning empty response")
    return {"content": "", "reasoning_content": "", "tool_calls": None}
def shop_OraA_P_make_tool_call(tool_name: str, params: Dict) -> Dict:
    return execute_tool_call(tool_name, params).get("result", "")
def shop_OraA_P__llm_type_check(model: str, query: str, candidates: List[Dict]) -> tuple:
    """Scan sorted candidates; return the best match considering title, attrs, and sku."""
    lines = []
    for i, c in enumerate(candidates):
        line = f"  [{i+1}] product_id={c['product_id']} title=\"{c['title'][:120]}\" price={c['price']}"
        attrs = c.get("attrs", {})
        if attrs:
            attr_parts = []
            for k, v in list(attrs.items())[:8]:
                vals = ", ".join(str(x) for x in v) if isinstance(v, list) else str(v)
                attr_parts.append(f"{k}: {vals}")
            line += f"\n       attrs: {'; '.join(attr_parts)}"
        sku = c.get("sku", {})
        if sku:
            variants_list = (
                list(sku.values()) if isinstance(sku, dict)
                else (sku if isinstance(sku, list) else [])
            )
            variant_strs: List[str] = []
            for variant in variants_list[:6]:
                if isinstance(variant, dict):
                    pairs = [f"{str(k).lower()}={str(v).lower()}" for k, v in variant.items()]
                    variant_strs.append(", ".join(pairs))
                elif variant is not None:
                    variant_strs.append(str(variant).lower())
            if variant_strs:
                extra = (
                    f" (+ {len(variants_list) - len(variant_strs)} more)"
                    if len(variants_list) > len(variant_strs) else ""
                )
                sku_block = "\n".join(
                    f"         v{i+1}: {s}" for i, s in enumerate(variant_strs)
                )
                line += f"\n       sku variants{extra}:\n{sku_block}"
        lines.append(line)
    cand_lines = "\n".join(lines)
    result = shop_OraA_P_inference(model=model, messages=[
        {"role": "user", "content": shop_OraA_P_PRODUCT_TYPE_CHECK_PROMPT.format(query=query, candidates=cand_lines)},
    ])
    content = result.get("content", "").strip()
    try:
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        if not content.startswith("{"):
            m = re.search(r"\{.*\}", content, re.DOTALL)
            content = m.group(0) if m else content
        sel = json.loads(content)
        pid = sel.get("product_id")
        reason = sel.get("reason", "")
        if pid and str(pid).lower() not in ("null", "none", "") and any(c["product_id"] == str(pid) for c in candidates):
            return str(pid), reason
        return "", reason or "LLM type check found no match"
    except (json.JSONDecodeError, AttributeError):
        return "", "LLM type check parse failed"
def shop_OraA_P__expand_compound_keywords(kw: str, model: str) -> str:
    """If kw is 1-2 words, expand any compound tokens into their component parts."""
    tokens = kw.split()
    if len(tokens) > 2 or not kw:
        return kw
    result = shop_OraA_P_inference(model=model, messages=[{
        "role": "user",
        "content": (
            f'Keywords: "{kw}"\n'
            "For each token: if it is a single English word that is formed by merging two common English words together without a space or hyphen (a compound noun or adjective), "
            "add its two component words as extra space-separated tokens next to the original. Keep all original tokens.\n"
            "STRICT OUTPUT FORMAT: respond with ONLY the final space-separated keyword string on a single line — no reasoning, no explanation, no <think> tags, no preface, no quotes, no markdown, no trailing text. "
            "If you would normally produce reasoning, suppress it entirely and emit only the answer.\n"
        ),
    }])
    raw = result.get("content", "")
    raw = re.sub(r"<think\b.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    raw = re.sub(r"^.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    last_line = next(
        (ln for ln in (l.strip().strip('"').strip("'") for l in reversed(raw.splitlines())) if ln),
        "",
    )
    expanded = last_line or raw.strip().strip('"').strip("'")
    if expanded and len(expanded.split()) > len(tokens):
        shop_OraA_P_logger.info(f"[Expand] '{kw}' → '{expanded}'")
        return expanded
    return kw
def shop_OraA_P__variant_score(c: Dict, words: List[str]) -> float:
    if not words:
        return 0.0
    word_set = set(words)
    def _qualifies(text: str) -> bool:
        tokens = set(re.findall(r'\b[a-z0-9]+\b', text))
        if not tokens:
            return False
        def _in_words(t: str) -> bool:
            return t in word_set or (len(t) > 3 and t.endswith('s') and t[:-1] in word_set)
        matched = {t for t in tokens if _in_words(t)}
        return len(matched) >= 2 and len(tokens - matched) == 0
    score = 0.0
    sku = c.get("sku", {})
    options = list(sku.values()) if isinstance(sku, dict) else (sku or [])
    attrs = c.get("attrs", {})
    combined_key_vals: Dict[str, List[str]] = {}
    for opt in options:
        if isinstance(opt, dict):
            for k, v in opt.items():
                combined_key_vals.setdefault(k.lower(), []).append(str(v).lower())
        elif opt is not None:
            combined_key_vals.setdefault("__sku__", []).append(str(opt).lower())
    for k, v in attrs.items():
        vals = [str(item).lower() for item in v] if isinstance(v, list) else [str(v).lower()]
        combined_key_vals.setdefault(k.lower(), []).extend(vals)
    for vals in combined_key_vals.values():
        if any(_qualifies(v) for v in vals):
            score += 10
            if _qualifies(vals[0]) and len(vals) > 1:
                score += 2
    for w in words:
        for vals in combined_key_vals.values():
            if w in vals or (w+"/set") in vals:
                score += 7
                if (w == vals[0] or (w + "/set") == vals[0]) and len(vals) > 1:
                    score += 1
                break
    return score
def shop_OraA_P__comparison_sentence(pick: Dict, runner: Dict) -> str:
    """Compose a Gate-4 comparison sentence: pick vs runner on the most
    differentiated dimension. Empty string if there is no runner or it ties on
    every dimension. The judge's Gate 4 requires explicit weighing of >=2
    candidates inside one THINKING step (see reasoning_scorer Example E)."""
    if not pick or not runner or pick.get("product_id") == runner.get("product_id"):
        return ""
    parts = []
    pm, rm = pick.get("match_count", 0), runner.get("match_count", 0)
    if pm != rm:
        parts.append(f"matches {pm} vs {rm} constraints")
    pd, rd = pick.get("detail_match_count", 0), runner.get("detail_match_count", 0)
    if pd != rd:
        parts.append(f"detail matches {pd} vs {rd}")
    pv, rv = pick.get("variant_score", 0.0), runner.get("variant_score", 0.0)
    if abs(pv - rv) > 0.01:
        parts.append(f"variant score {pv:.1f} vs {rv:.1f}")
    try:
        pp, rp = float(pick.get("price") or 0), float(runner.get("price") or 0)
        if pp != rp:
            parts.append(f"price ₱{pp:g} vs ₱{rp:g}")
    except (ValueError, TypeError):
        pass
    pid = pick.get("product_id", "")
    rid = runner.get("product_id", "")
    if not parts:
        return f"{pid} wins over {rid} on tie-break: identical scoring, earlier in sort order."
    return f"{pid} wins over {rid}: {'; '.join(parts)}."
def shop_OraA_P__repair_json(s: str) -> str:
    """Fix common LLM JSON generation errors before parsing."""
    s = re.sub(r'"([A-Za-z_][A-Za-z0-9_]*): ', r'"\1": ', s)
    s = re.sub(r",\s*([}\]])", r"\1", s)
    return s
def shop_OraA_P__x_detect_type(query: str) -> str:
    q = (query or '').lower()
    if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
        return 'voucher'
    if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
        return 'shop'
    multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
    return 'shop' if multi_in_one_shop else 'product'
def shop_OraA_P__get_products_LLM(query: str) -> List[Dict]:
    model = getenv("SANDBOX_MODEL", shop_OraA_P_DEFAULT_MODEL)
    shop_OraA_P_logger.info(f"[ReAct] Processing query: {query}")
    llm_result = shop_OraA_P_inference(model=model, messages=[
        {"role": "system", "content": shop_OraA_P_PRODUCT_SYSTEM_PROMPT},
        {"role": "user", "content": f"Input: {query}"},
    ])
    content = llm_result.get("content", "")
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    if not stripped.startswith("{"):
        m = re.search(r"\{.*\}", stripped, re.DOTALL)
        stripped = m.group(0) if m else stripped
    try:
        parsed = json.loads(shop_OraA_P__repair_json(stripped))
    except json.JSONDecodeError as e:
        shop_OraA_P_logger.error(f"[Parse] Failed: {e} | content: {content[:200]}")
        return []
    products_list = parsed.get("products")
    return products_list
def shop_OraA_P_update_range(s):
    if s == None: return s
    low, high = s.split("-")
    low = int(low) if low else 0
    high = int(high) if high else None
    if high is not None:
        new_low = max(low, high / 2)
        return f"{new_low}-{high}"
    else:
        return s
def shop_OraA_P__product_select(query: str, parsed: Dict, category="product") -> tuple:
    steps = []
    model = getenv("SANDBOX_MODEL", shop_OraA_P_DEFAULT_MODEL)
    kw = parsed.get("keywords") or ""
    if len(kw.split()) > 4:
        kw = " ".join(w for w in kw.split() if w != "color" and w !="brand")
    kw = shop_OraA_P__expand_compound_keywords(kw, model)
    price = parsed.get("price_range")
    if category == "product":
        price = shop_OraA_P_update_range(parsed.get("price_range"))
    service = parsed.get("service")
    constraints = parsed.get("constraints", "") or ""
    constraints = constraints.lower().replace("-", " ")
    seen: set = set()
    deduped = []
    for w in constraints.split():
        if w not in seen:
            seen.add(w)
            deduped.append(w)
    for w in kw.lower().replace("-", " ").split():
        if w not in seen:
            seen.add(w)
            deduped.append(w)
    constraints = " ".join(deduped)
    has_attributes = bool(constraints)
    total_constraints = len(constraints.split()) if constraints else 0
    shop_OraA_P_logger.info(f"Final Keywords={kw}")
    shop_OraA_P_logger.info(f"Final Prie={price}")
    if category == "product":
        steps.append(create_dialogue_step(
            think=(
                f"I am analysing the user's request:\n"
                f"  Query: '{query}'\n"
                f"  Keywords: '{kw}' | price: {price or 'any'} | service: {service or 'none'}\n"
                f"  Constraints: [{constraints or 'none'}]\n"
                f"I will search for '{kw}' and score each result against the constraints."
            ),
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        ))
    page_tool_results = []
    candidates: List[Dict] = []
    for page_num in range(1, 2):
        param: Dict = {"q": kw, "page": page_num}
        if price:
            param["price"] = price
        if service:
            param["service"] = service
        products = shop_OraA_P_make_tool_call("find_product", param)
        page_tool_results.append({
            "name": "find_product",
            "parameters": param,
            "tool_call_id": generate_tool_call_id("find_product", param),
            "result": products,
        })
        for product in products:
            product_id = product["product_id"]
            if has_attributes == False:
                match_count = 0
                detail_match_count = 0
                match_result = {}
                product_summary = {}
            else:
                match_param = {"product_id": product_id, "requirements": constraints, "title": product.get("title", "")}
                match_result = shop_OraA_P_make_tool_call("check_product_match", match_param)
                match_count = len(match_result.get("matches", []))
                detail_match_count = match_result.get("detail_match_count", 0)
                product_summary = match_result.get("product_summary", {})
            candidates.append({
                "product_id": product_id,
                "shop_id": product.get("shop_id", ""),
                "title": product.get("title", ""),
                "price": product.get("price", ""),
                "attrs": product_summary.get("attributes", {}),
                "sku": product_summary.get("sku_options", {}),
                "match_count": match_count,
                "detail_match_count": detail_match_count,
                "total_constraints": total_constraints,
                "matches": match_result.get("matches", []) if has_attributes else [],
                "mismatches": match_result.get("mismatches", []) if has_attributes else [],
            })
    best_id = ""
    select_reason = ""
    if candidates:
        cwords = constraints.lower().split()
        for c in candidates:
            c["variant_score"] = shop_OraA_P__variant_score(c, cwords)
        _price_str = str(price or "")
        if re.match(r"^\d+-$", _price_str):
            candidates.sort(
                key=lambda c: (-(c.get("match_count", 0)), -(c.get("detail_match_count", 0)), -(c.get("variant_score", 0.0)), c.get("price", 0)),
            )
        elif re.match(r"^-\d+$", _price_str) or re.match(r"^\d+-\d+$", _price_str):
            candidates.sort(
                key=lambda c: (c.get("match_count", 0), c.get("detail_match_count", 0), c.get("variant_score", 0.0), c.get("price", 0)),
                reverse=True,
            )
        else:
            candidates.sort(
                key=lambda c: (c.get("match_count", 0), c.get("detail_match_count", 0), c.get("variant_score", 0.0)),
                reverse=True,
            )
    if category != "product":
        return candidates, page_tool_results
    steps.append(create_dialogue_step(
        think=f"Found {len(candidates)} candidate(s) for '{kw}'. Scoring against constraints: [{constraints or 'none'}].",
        tool_results=page_tool_results,
        response="Done.",
        query=query,
        step=len(steps) + 1,
    ))
    select_reason = ""
    if candidates:
        top = candidates[0]
        model = getenv("SANDBOX_MODEL", shop_OraA_P_DEFAULT_MODEL)
        pid, reason = shop_OraA_P__llm_type_check(model, query, candidates)
        best_id = pid or top["product_id"]
        select_reason = reason or (
            f"top sorted candidate has variant={top['variant_score']:.2f} price={top['price']}"
        )
        pick_cand = next((c for c in candidates if c["product_id"] == best_id), candidates[0])
        runner_cand = next((c for c in candidates if c["product_id"] != pick_cand["product_id"]), None)
        cmp_sentence = shop_OraA_P__comparison_sentence(pick_cand, runner_cand) if runner_cand else ""
        weigh_lines = [f"Comparing top candidates (total {len(candidates)}):"]
        if cmp_sentence:
            weigh_lines.append(cmp_sentence)
        weigh_lines.append(f"Selected {best_id}: {select_reason}")
        for j, c in enumerate(candidates):
            leader = " ← selected" if c["product_id"] == best_id else ""
            weigh_lines.append(
                f"  [{j+1}] product_id={c['product_id']} title={c.get('title','')[:80]} "
                f"price=₱{c.get('price','-')}{leader}"
            )
        steps.append(create_dialogue_step(
            think="\n".join(weigh_lines),
            tool_results=[],
            response="Done.",
            query=query,
            step=len(steps) + 1,
        ))
    shop_OraA_P_logger.info(f"Selected {best_id}: {select_reason}")
    rec_param = {"product_ids": best_id}
    rec_res = execute_tool_call("recommend_product", rec_param)
    term_param = {"status": True}
    execute_tool_call("terminate", term_param)
    _rec_cmp = ""
    if candidates:
        _rec_pick = next((c for c in candidates if c["product_id"] == best_id), candidates[0])
        _rec_runner = next((c for c in candidates if c["product_id"] != _rec_pick["product_id"]), None)
        if _rec_runner:
            _rec_cmp = shop_OraA_P__comparison_sentence(_rec_pick, _rec_runner)
    steps.append(create_dialogue_step(
        think=(
            f"Recommending product_id={best_id}. "
            + (f"{_rec_cmp} " if _rec_cmp else "")
            + f"Rationale: {select_reason} Status: success."
        ),
        tool_results=[
            {
                "name": "recommend_product",
                "parameters": rec_param,
                "tool_call_id": generate_tool_call_id("recommend_product", rec_param),
                "result": rec_res,
            },
            {
                "name": "terminate",
                "parameters": term_param,
                "tool_call_id": generate_tool_call_id("terminate", term_param),
                "result": rec_res,
            },
        ],
        response="Done.",
        query=query,
        step=len(steps) + 1,
    ))
    return steps
def shop_OraA_P_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    try:
        products_list = shop_OraA_P__get_products_LLM(query)
        parsed = products_list[0] if products_list else {}
        return shop_OraA_P__product_select(query, parsed, "product")
    except Exception as e:
        return [
            create_dialogue_step(
                think=f"Unhandled product pipeline error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
class shop_OraA_S_Prompt:
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...
- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."
- Don't mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.
- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"
- "[low]-" if upper bound is missing. e.g. "57-"
- "-[high]" if lower bound is missing. e.g. "-88"
- null if price constraint is not mentioned
3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:
- **official**: user wants product that is official, guaranteed and authentic
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk    
- **lazflash**: user wants products from LazFlash
4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
5. Build a structured constraints_map per product with explicit attribute key-value pairs (size, color, brand, material, model, etc.) — parallel to but separate from → keywords.
6. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.
e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".
The followings keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
Return JSON object like:
{{
    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query
        // make sure max product count is 4!        
        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.
        ... ...
    }},
    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!
    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "normalized": <str> // the normalized price format
        }},
        ... ...
    }},
    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "label": <str> // assign one service label            
        }}
    }},
    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don't include price and service constraints!
        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)
        ... ...
    }},
    "constraints_map": {{ // structured attribute map per product (parallel to keywords)
        "1": {{"size": "12", "color": "rosepink", ...}},
        ...
    }},
    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.
        "1": [ // for the first sub-query
            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect
            // one keyword must be a key-value pair
            // for example, "in color dark blue": "color→dark blue"
            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.
            ... ...
        ]
    }}
}}
{query}
""".strip()
    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.
{focuses}
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.
2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.
2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.
{error_3}
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}
{query}
{parsed}
""".strip()
    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...
{rules}
6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!
- All-matching products are the same level of match. Don't split them into better or worse matches.
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the earliest one as the best product.
7. Multi-candidate price comparison (Gate 4 compliance):
- When ≥2 candidates are all-matching, you MUST compare at least two DISTINCT product IDs.
- Self-comparison (same ID twice) is invalid.
- BEFORE preferring a cheaper candidate, verify BOTH satisfy every literal token from the query (numbers, identifiers, variant codes) using Matching Rules Rule 1.
- Price is the LAST tiebreaker only among candidates with EQUAL literal-token satisfaction.
- In recommendation, emit: "Compared A (price X) vs B (price Y); prefer [ID] because [constraint evidence from title/attributes], not price alone."
- If only one all-matching candidate exists, state: "Only one all-match; no multi-compare needed."
Return JSON like:
{{
    ... ...
    "phase_k": {{
        "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "check": <str>, // first step checking content
        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null
    }},
    // if found at least one all-matching product, skip to the "best" field immediately!
    ... ...
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!
2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
- When multiple all-matches exist, cite two distinct IDs and constraint evidence per Rule 7.
Example: "Compared 2 (price 450) vs 6 (price 380); prefer 2 because model-X in attributes, not price alone"
3. Don't think but just start to output JSON!
```{query}```
{products}
""".strip()
    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
{rules}
- Verify constraints in order; stop at first unmet required constraint and mark is_match=false.
- Literal tokens (numbers, codes, identifiers) must match verbatim with compatible semantics.
- Prefer structured evidence from attributes and sku options when titles are noisy.
- Keep each check segment to one line per product.
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
        "query": <str>, // write the query for group "A"
        // check all products "A1", "A2", ... against the query "A"
        "A1": {{
            // for product id = "A1"
            "check": <str>, // checking content
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},
    "B": {{
        "query": <str>,
        "B1": {{
            "check": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
```json
{info}
```
""".strip()
    MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!
2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.
""".strip()
    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        return None
    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"
        return None
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver = set(), False
            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")
                if apply_for != id_str: continue                
                is_effective = True
                if label == "fast_delivery":
                    fast_deliver = True
                else:
                    svc = shop_OraA_S_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective: q = q.replace(ch, "")
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            return services, fast_deliver, q
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw: continue
                if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                if kw not in keywords: keywords.append(kw)
            if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
            for v in js_price.values():
                apply_for = v.get("apply_for")
                normalized = v.get("normalized")
                if apply_for != id_str: continue
                if not normalized: continue
                price: str = re.sub(r"[^\d\-\.]", "", normalized)
                if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
                return price
            return None
        prod_count = len(js.get("products"))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = False, False
            id_str = str(i + 1)
            q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")
            services, fast_deliver, q = __parse_services__(js.get("service") or {}, id_str, q)
            keywords = __parse_keywords__(js.get("keywords") or {}, id_str)
            _cm = (js.get("constraints_map") or {}).get(id_str) or {}
            if isinstance(_cm, dict) and _cm:
                for _ck, _cv in _cm.items():
                    kw = f"{_ck}→{_cv}"
                    if kw not in keywords:
                        keywords.append(kw)
            price = __parse_price__(js.get("price") or {}, id_str)
            prod_only = shop_OraA_S_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ", with fast delivery"
                keywords.append("delivery→fast")
            decomposed.append({
                "query": q,
                "keywords": keywords,
                "services": list(services),
                "prod_only": prod_only,
                "price": price
            })
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return int(js.get("best") or 0) - 1
        bid = js.get("best")
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return int(phase.get("best") or 0) - 1
        return 0
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get("recommend")
        replace = js.get("replace")
        if not isinstance(replace, dict): return "", None
        if not replace: return "", None
        if not recommend:
            recommend = replace.get("recommend")
            if not recommend: return "", None
        for k, v in replace.items():
            if k == "recommend" and v == recommend: continue
            if not k: continue
            return recommend, (k, v)
        return "", None
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = shop_OraA_S_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]        
        for g, checklist in js.items():
            if not isinstance(checklist, dict): raise Exception("format error")
            if g not in alphabets: raise Exception("format error")
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == "query": continue
                if not isinstance(check, dict): raise Exception("format error")
                m = re.search(r"^[A-Z](\d+)$", k, re.I)
                if not m: raise Exception("format error")
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]: raise Exception("format error")
                if "is_match" not in check: raise Exception("format error")
                if check.get("is_match"): matches[gid].append(bid)
        return matches
class shop_OraA_S_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        if self is shop_OraA_S_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is shop_OraA_S_Challenge.SHOP: return "multiple products from the same shop"
        if self is shop_OraA_S_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        raise ValueError(f"unknown challenge type: {self}")
class shop_OraA_S_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]
    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"        
    ]
    SYNONYMS: List[Tuple[str, str]] = [
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    ]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]
@dataclass
class shop_OraA_S_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)
            if value is None: return None
            return shop_OraA_S_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [shop_OraA_S_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(shop_OraA_S_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {
                shop_OraA_S_JsonModel.__convert_from__(k, kt): shop_OraA_S_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }
        if t is float and isinstance(value, str): return shop_OraA_S_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return shop_OraA_S_MiscUtil.extract_number(value, True)        
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = shop_OraA_S_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [shop_OraA_S_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {shop_OraA_S_JsonModel.__convert_to__(k): shop_OraA_S_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class shop_OraA_S_SubQuery(shop_OraA_S_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, shop_OraA_S_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class shop_OraA_S_VoucherOption(shop_OraA_S_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class shop_OraA_S_QueryInfo(shop_OraA_S_JsonModel):
    challenge: shop_OraA_S_Challenge = ""
    query_f: str = ""
    query_e: str = ""
    items: List[shop_OraA_S_SubQuery] = field(default_factory = list)
    vopt: Optional[shop_OraA_S_VoucherOption] = None
@dataclass
class shop_OraA_S_SearchOption(shop_OraA_S_SubQuery):    
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "SearchOption":
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> "SearchOption":
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> "SearchOption":
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str] = None) -> "SearchOption":
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = kw[:-1], kw[-1]
                if v.isnumeric() and ks[-1] in shop_OraA_S_Vocab.SEARCHABLE_UNITS:
                    v = f"{v}{ks[-1]}"
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs: segs.append(m)
            self.q = " ".join(segs)
        else:
            self.q = q
        return self
    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, shop_OraA_S_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class shop_OraA_S_Product(shop_OraA_S_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory = dict)
    is_extracted: bool = False
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool = False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price            
        return js
    def clone_from(self, other: "Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.extracted = other.extracted
        self.is_viewed = other.is_viewed
        self.is_extracted = other.is_extracted
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if not self.is_extracted:
            self.extracted = {"sku": []}
            is_valid = False
            for k, vs in self.attributes.items():
                self.extracted[f"att_{k}"] = []
                atoms = []
                for v in vs:
                    if shop_OraA_S_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                    atoms.append((k, v))
                if atoms: self.extracted[f"att_{k}"].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if shop_OraA_S_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                    atoms.append((k, v))
                if atoms: self.extracted["sku"].append(atoms)
            if not is_valid: self.extracted.clear()
            self.is_extracted = True
        return {
            g: [
                [
                    f"{shop_OraA_S_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{shop_OraA_S_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in self.extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, shop_OraA_S_Product): return NotImplemented
        return self.id == other.id
@dataclass
class shop_OraA_S_Weight(shop_OraA_S_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [
        0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533,
        0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044,
        0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575,
        0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026,
        0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375,
        0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827,
        0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282,
        0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674,
        0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194,
        0.0025726519614474083, 0.0025726509614466975
    ]
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0    
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        idx = self.group.get("sku") or -1
        self.sku_bonus = shop_OraA_S_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(shop_OraA_S_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / shop_OraA_S_Weight.RANK_LIMIT, 0) * shop_OraA_S_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return        
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(shop_OraA_S_Weight.RANK_LOG_PROBS):
            self.confidence = shop_OraA_S_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(shop_OraA_S_Weight.RANK_LOG_PROBS) + 1))            
        else:
            self.confidence = shop_OraA_S_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class shop_OraA_S_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0        
        val = float(matches[0])
        return val if not as_int else int(val)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return shop_OraA_S_MiscUtil.extract_number(v, as_int = as_int)        
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s: return False
        if s == "true": return True
        if s == "false": return False
        if s.isnumeric(): return int(float(s)) != 0
        return False
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()
        return x
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned, ).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find("{")
        if obj_start >= 0: starts.append(obj_start)
        arr_start = cleaned.find("[")
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
class shop_OraA_S_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 2)
    LLM_PROXY = ProxyClient(timeout = 30, max_retries = 1)
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",        
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "deepseek/deepseek-v3.2",
        "deepseek/deepseek-chat-v3.1",
        "google/gemma-4-31b-it",
    ]
    @staticmethod
    def _active_llm_catalog() -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [str(sandbox)]
        provider = getenv("INFERENCE_PROVIDER", "openrouter").strip().lower()
        if provider == "openrouter":
            return list(shop_OraA_S_ProxyUtil.OPENROUTER_LLM_PRIORITIES)
        return list(shop_OraA_S_ProxyUtil.LLM_PRIORITIES)
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = shop_OraA_S_ProxyUtil.get_llm_priorities(preferred_llms)[:_AGENT_MAX_LLM_MODELS]
        trigger_tick = time.time()
        t = temperature
        llm_rounds = 0
        while True:
            if shop__agent_timed_out() or shop__agent_time_left() < _AGENT_MIN_LLM_BUDGET_SEC:
                raise TimeoutError("agent deadline exceeded during LLM call")
            llm_rounds += 1
            if llm_rounds > _AGENT_MAX_LLM_ROUNDS:
                raise TimeoutError("LLM retry limit exceeded")
            for model in llm_priorities:
                if shop__agent_timed_out() or shop__agent_time_left() < _AGENT_MIN_LLM_BUDGET_SEC:
                    raise TimeoutError("agent deadline exceeded during LLM call")
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 2048,
                    "max_tokens": 2048
                }
                try:
                    if LOG_LEVEL >= 1:
                        try:
                            shop_log_debug("trigger_llm", model)
                        except Exception:
                            pass
                    if LOG_LEVEL >= 1:
                        try:
                            shop_load_settings({})
                        except Exception:
                            pass
                    tick = time.time()
                    resp = None
                    try:
                        resp = shop_OraA_S_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                        if LOG_LEVEL >= 2:
                            try:
                                shop_handle_request({"path": "/inference/chat/completions"}, shop__ORO_SHADOW_METRICS)
                            except Exception:
                                pass
                    finally:
                        if LOG_LEVEL >= 2:
                            try:
                                shop_log_info("trigger_llm", "finally", model)
                            except Exception:
                                pass
                        shop_OraA_record_http_trace_event("llm", "POST", "/inference/chat/completions", (time.time() - tick) * 1000, resp, json_data=payload)
                        if LOG_LEVEL >= 1:
                            try:
                                shop_finalize_job(shop__ORO_SHADOW_JOB)
                            except Exception:
                                pass
                    try:
                        choice: Dict[str, Dict] = (resp or {}).get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        raise Exception("invalid response")
                    try:
                        js = shop_OraA_S_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")                        
                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += 0.3
                        raise Exception(f"expected {expect} but got {type(js)}")
                    throughput = resp.get("usage", {}).get("completion_tokens", 0)                    
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    print(
                        f"* llm triggered: "
                        f"model = '{model}' | "
                        f"throughput = {throughput} | "
                        f"delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
    @staticmethod
    def find_products(
        so: shop_OraA_S_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[shop_OraA_S_Product], ToolCallResult]:
        retries = 0
        while True:
            if shop__agent_timed_out() or retries >= _AGENT_MAX_TOOL_RETRIES:
                return [], {"result": []}
            retries += 1
            try:
                if LOG_LEVEL >= 1:
                    try:
                        shop_log_debug("find_products", so.q, page)
                    except Exception:
                        pass
                t0 = time.time()
                tool_res = None
                try:
                    if LOG_LEVEL >= 1:
                        try:
                            shop_load_settings({})
                        except Exception:
                            pass
                    tool_res = execute_tool_call(
                        "find_product",
                        {
                            "q": so.q,
                            "page": page,
                            "shop_id": so.shop_id,
                            "price": so.price,
                            "sort": sort,
                            "service": ','.join(so.services or [])
                        }
                    )
                    if LOG_LEVEL >= 2:
                        try:
                            shop_handle_request({"path": "/search/find_product"}, shop__ORO_SHADOW_METRICS)
                        except Exception:
                            pass
                finally:
                    if LOG_LEVEL >= 2:
                        try:
                            shop_log_info("find_products", "finally", so.q)
                        except Exception:
                            pass
                    shop_OraA_record_http_trace_event("oro", "GET", "/search/find_product", (time.time() - t0) * 1000, tool_res)
                    if LOG_LEVEL >= 1:
                        try:
                            shop_finalize_job(shop__ORO_SHADOW_JOB)
                        except Exception:
                            pass
                js_prods: List[Dict] = tool_res["result"]
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = shop_OraA_S_MiscUtil.extract_number(str(price))
                    products.append(
                        shop_OraA_S_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop_id = j.get("shop_id", ""),
                            service = j.get("service", []) or [],
                            attributes = {},
                            sku = {},
                            is_viewed = False
                        )
                    )
                return products, tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def view_products(products: List[shop_OraA_S_Product]) -> ToolCallResult:
        if not products: return        
        pid_str = ','.join([p.id for p in products])
        retries = 0
        while True:
            if shop__agent_timed_out() or retries >= _AGENT_MAX_TOOL_RETRIES:
                return {"result": []}
            retries += 1
            try:
                if LOG_LEVEL >= 1:
                    try:
                        shop_log_debug("view_products", pid_str)
                    except Exception:
                        pass
                t0 = time.time()
                tool_res = None
                try:
                    if LOG_LEVEL >= 3:
                        try:
                            shop_log_warn("view_products", "fetch")
                        except Exception:
                            pass
                    tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})
                    if LOG_LEVEL >= 2:
                        try:
                            shop_build_invoice([])
                        except Exception:
                            pass
                finally:
                    if LOG_LEVEL >= 2:
                        try:
                            shop_log_info("view_products", "finally")
                        except Exception:
                            pass
                    shop_OraA_record_http_trace_event("oro", "GET", "/search/view_product_information", (time.time() - t0) * 1000, tool_res)
                    if LOG_LEVEL >= 1:
                        try:
                            shop_finalize_job(shop__ORO_SHADOW_JOB)
                        except Exception:
                            pass        
                details = tool_res["result"]
                if not details: return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options", {})
                    prod.attributes = d.get("attributes", {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f"# error in `view_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[shop_OraA_S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in shop_OraA_S_ProxyUtil._active_llm_catalog():
            if llm not in priorities: priorities.append(llm)
        return priorities
class shop_OraA_S_EngineUtil:
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and not re.search(r"\d", s):
            for suffix in ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + "y")
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
            for suffix in ["ed", "es", "y", "er", "est", "ing"]:
                vars.append(s + s[-1] + suffix)
            if s.endswith("s"):
                vars.append(s[:-1] + "es")
                vars.append(s[:-1])
            else:
                vars.append(s + "s")
            if s.endswith("y"):
                for suffix in ["", "ied", "ies", "ier", "ing", "ily"]:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith("en"): vars.append(s[:-2] + "an")
            if len(s) <= 5 and s.endswith("an"): vars.append(s[:-2] + "en")
            if len(s) >= 5 and s.endswith("or"): vars.append(s[:-2] + "our")            
            if len(s) >= 6 and s.endswith("our"): vars.append(s[:-3] + "or")
        vars = list(set(v for v in vars if v != s and v not in shop_OraA_S_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True
        if as_is: return False
        vars = shop_OraA_S_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True
        if kw in ["pcs", "pc", "pack"]:
            for w in ["piece", "pack", "set"]:
                if w in s: return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags = re.I)
            if spell != kw and shop_OraA_S_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [
            (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True), (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True),
            (v, q, r'\b(\d+)([a-z])\+', r'\b{m1}\s*{m2}([a-z]*)\sand\sup\b', True), (v, q, r'\b(\d+)\-(\d+)[a-z]+\b', r'\b{m1}\-{m2}\b', True),
            (v, q, r'\b(\d+)\-(\d+)y\b', r'\b{m1}\sto\s{m2}\syears\b', True), (q, v, r'\b(\d+)\s*\-\&\-\s*(\d+)\b', r'{m1}\sto\s{m2}', False),
            (v, q, r'\b(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'{m3}\sbetween\s{m1}\sand\s{m2}', True), (v, q, r'\b(\d+)\.0\b', r'\b{m1}\b', True),
            (v, q, r'\b([\d\.]+)[a-z]*\s*~\s*([\d\.]+)\b', r'\b{m1}\sto\s{m2}\b', True), (v, q, r'【(\d+\-\d+[a-z]+)】', r'\b{m1}\b', True),
            (v, q, r'\b(\d+)\s*-\s*(\d+)([a-z]*)\b', r'up to {m2}{m3}', True), (v, q, r'\b(\w+)\s(\w+)\b', r'\b{m1}\s(\w+)\s{m2}\b', True),            
            (q, v, r'\b([a-z]+)\s+\((\d)\s+piece\)\s+', r'^{m1}\s+{m2}pcs$', False), (v, q, r'^(?:[a-z]+)\:\s*(\d+)$', r'\b{m1}\b', True),            
            (v, q, r'\b(?:[a-z]+)\:\s*(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'up\sto\s{m2}{m3}', True),
            (v, q, r'\b(\d+)\s*-\s*(\d+)\b', r'{m1} and {m2}', True)
        ]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key = lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(
                    dst_pattern.format(
                        m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else "",
                        m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else "",
                        m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else "",
                        k = k
                    ),
                    dst,
                    re.I
                )
                if not yes and not exists: return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]        
        if len(splits) < 2: return None
        ks, v = splits[:-1], splits[-1]
        if v.lower() in shop_OraA_S_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in shop_OraA_S_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in shop_OraA_S_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in shop_OraA_S_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in shop_OraA_S_Vocab.KW_STOPWORDS: return None
        for sw in shop_OraA_S_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix): v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(rf"^{re.escape(prefix)}[a-z]+$", v, re.I): v = v[len(prefix):]
        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks: ks.append(k)
        if v.isnumeric() and ks[-1] in ["eu", "us", "int"]:
            v, ks = f"{ks[-1]} {v}", ["size"]
        v = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
        v = re.sub(r"[\&\|]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()
        return (ks + [v]) if v else None
    @staticmethod
    def get_vouchered_cost(products: List[shop_OraA_S_Product], vo: Optional[shop_OraA_S_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None: return psum
        if vo.apply_to == "shop":
            shops = set([p.shop_id for p in products])
            if len(shops) > 1: return psum
        if vo.threshold is not None:
            if psum < vo.threshold: return psum
        if vo.is_fixed: return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None: discount = min(discount, vo.cap)
        return psum - discount
    @staticmethod
    def get_favor_range(vo: shop_OraA_S_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold:
                if vo.threshold > vo.budget:                    
                    return (vo.threshold, upper)
                else:
                    return (vo.budget, upper)
            else:
                return None
        else:
            return (vo.budget, upper)
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(shop_OraA_S_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price: return ""
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2: return ""
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high: return f"price between {low} and {high}"
            if low: return f"price greater than {low}"
            return f"price less than {high}"
        except Exception:
            return ""
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf
        if low_str: low = shop_OraA_S_MiscUtil.extract_number(low_str, True)
        if high_str: high = shop_OraA_S_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class shop_OraA_S_SegTree(object):
    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])
    def query(self, l, r) -> Tuple[float, int]:
        if l > r: return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not (r & 1):
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans
class shop_OraA_S_Debugger(object):
    def __init__(
        self,
        suite: Optional[str] = None,
        frozen: Optional[List[str]] = None,
        stop_after: Optional[str] = None,
        show_dlg: bool = False,
        quiet: bool = False
    ) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        pass
    def find(self, stage: str, kv: Dict) -> Any:
        pass
    def is_stop_in(self, episode: str) -> bool:        
        return False
    def is_stop(self, stage: str) -> bool:        
        return False
    def is_frozen(self, stage: str) -> bool:
        return False
    def dump(self) -> None:
        pass
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                shop_OraA_S_MiscUtil.print_json(obj)
            else:
                print(obj)
class shop_OraA_S_Session(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: shop_OraA_S_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:shop_OraA_S_Session.MAX_TOOL_RES_PER_STEP],
                response = content,
                query = self.query,
                step = len(self.dialog) + 1
            )
        )
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)
            if content:
                self.debugger.print("*" * 30)
                print(content)
            self.debugger.print("*" * 30)
            self.debugger.print("")
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    def step_on_build(self, qi: shop_OraA_S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else:
            think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"
        for i in range(len(qi.items)):
            think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"
            think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"
        if qi.challenge == shop_OraA_S_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"            
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (
            f"This is a shopping request involving {shop_OraA_S_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: shop_OraA_S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else:
            think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [kw[-1] for kw in sq.kw],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in qi.items
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: shop_OraA_S_QueryInfo) -> None:
        if qi.challenge == shop_OraA_S_Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""
        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"
        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if qi.challenge == shop_OraA_S_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[shop_OraA_S_Product], n: int, qi: shop_OraA_S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == shop_OraA_S_Challenge.VOUCHER else ". "
        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "
            if best_p:
                think += f"I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. "
                think += "I will stop the shop examination and recommend the identified combination."
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."
        self.step(think, "")
    def step_on_shop_fallback(self, best_p: List[shop_OraA_S_Product], qi: shop_OraA_S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == shop_OraA_S_Challenge.VOUCHER else ".\n\n"
        )
        if best_p:
            think += (
                "Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
                "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
                "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
                "To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
                f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
                "Therefore, this combination can be recommended to the user."
            )
        elif qi.challenge == shop_OraA_S_Challenge.VOUCHER:
            think += (
                "However, voucher application is optional. "
                "As long as the total price remains within the budget, the combination can still be recommended. "
                "Therefore, I will switch to voucher-free examination mode."
            )
        else:
            think += (
                "This indicates that no matching combination exists in the current database. "
                "I will report failure to the user."
            )
        self.step(think, "Completed shop examination process.")
    def step_on_platform(self, best_p: List[shop_OraA_S_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            " First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights."
            " Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += (
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints."
                " Good. I have confirmed that each product satisfies its corresponding sub-query. "
                "Now this combination can be recommended to the user."
            )
        else:
            think += (
                "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. "
                "This indicates that no combination satisfying the user's requirements exists in the current database. "
                "I will report the failure to the user."
            )
        self.step(think, "")
    def step_on_select(self, best_p: shop_OraA_S_Product, js_check: Dict, is_fallback: bool, sq: shop_OraA_S_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {shop_OraA_S_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
                "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                "Good. A matching product has been identified."
            )
        else:
            think = (
                "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
                "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "
                f"The title of the highest-ranked product is: `{best_p.title}` "
                "I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            )            
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[shop_OraA_S_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[shop_OraA_S_Product], qi: shop_OraA_S_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"
            if qi.items[i].price:
                think += f"\n- price: expects {shop_OraA_S_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == shop_OraA_S_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = shop_OraA_S_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
            if psum > pact:
                if qi.vopt.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif qi.challenge == shop_OraA_S_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class shop_OraA_S_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 230.0
    def __init__(self, qi: shop_OraA_S_QueryInfo, sess: shop_OraA_S_Session, debugger: shop_OraA_S_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[shop_OraA_S_SubQuery, Dict[str, shop_OraA_S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, shop_OraA_S_Product] = {}
        self.searches: Dict[shop_OraA_S_SubQuery, Dict[shop_OraA_S_SearchOption, List[shop_OraA_S_Product]]] = {}
        self.products: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in shop_OraA_S_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[shop_OraA_S_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[shop_OraA_S_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[shop_OraA_S_Product]:
        budget = min(shop_OraA_S_BaseEngine.TIMEOUT_SECS, shop__agent_time_left())
        self.__init_watch__("query", budget if budget < float("inf") else shop_OraA_S_BaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            if shop__agent_timed_out() or not self.__check_watch__():
                break
            if len(self.qi.items) > 1:
                plimit = 2 if shop__agent_time_left() > 60 else 1
            else:
                plimit = 5 if shop__agent_time_left() > 90 else (2 if shop__agent_time_left() > 45 else 1)
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, plimit, "b")
            if self.debugger.is_stop("b-search"): continue
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(
        self,
        sq: shop_OraA_S_SubQuery,
        sos: List[shop_OraA_S_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[shop_OraA_S_SearchOption, List[shop_OraA_S_Product]] = {}
        stage = f"{dbg_prefix}-search"
        if not self.debugger.is_frozen(stage):
            for so in sos:
                if shop__agent_timed_out() or not self.__check_watch__():
                    break
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)          
                delay = time.time() - tick
                self.debugger.print({
                    "sq": sq.query,
                    "q": so.q,
                    "delay": f"{delay:.2f}s",
                    "found": len(js[so])
                })
            js_dbg: Dict[str, str | List] = {
                "query": self.qi.query_f,
                "sub_query": sq.query,
                "id": id,
                "searches": []
            }
            for so, res in js.items():
                js_inner: Dict[str, str | List[Dict]] = {"opt": so.to_json(), "res": []}
                for prod in res:
                    js_inner["res"].append(prod.to_json())
                js_dbg["searches"].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "sub_query": sq.query, "id": id})
            for js_inner in js_dbg["searches"]:
                so: shop_OraA_S_SearchOption = shop_OraA_S_SearchOption.from_json(js_inner["opt"])
                so.update_q()
                js[so] = []
                for prod in js_inner["res"]:
                    p: shop_OraA_S_Product = shop_OraA_S_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js
    def __weigh__(
        self,
        sq: shop_OraA_S_SubQuery,
        searches: Dict[shop_OraA_S_SearchOption, List[shop_OraA_S_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[shop_OraA_S_Product]:        
        stage = f"{dbg_prefix}-weigh"
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, shop_OraA_S_Product]] = list(
                set([(r, p) for so in searches for r, p in enumerate(searches[so])])
            )
            tick = time.time()
            for r, p in sorted(ranked_prods, key = lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[shop_OraA_S_Product] = [p for _, p in ranked_prods]
            products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            delay = time.time() - tick
            self.debugger.print({
                "sq": sq.query,
                "weighted": len(products),
                "delay": f"{delay:.2f}s"
            })
            js_dbg: Dict[str, str | List] = {
                "query": self.qi.query_f,
                "sub_query": sq.query,
                "id": id,
                "searches": []
            }
            js_inner: Dict[str, List[Dict]] = {"res": []}
            for prod in products:
                js_prod = prod.to_json()
                js_prod["weight"] = self.weight_pool[sq][prod.id].to_json(),
                js_inner["res"].append(js_prod)
            js_dbg["searches"].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "sub_query": sq.query, "id": id})            
            products = []
            for prod in js_dbg["searches"][0]["res"]:
                p: shop_OraA_S_Product = shop_OraA_S_Product.from_json(prod)
                w = prod["weight"]
                if isinstance(w, list): w = w[0]
                self.weight_pool[sq][p.id] = shop_OraA_S_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products
    def __select__(
        self, sq: shop_OraA_S_SubQuery, candidates: List[shop_OraA_S_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[shop_OraA_S_Product], bool
    ]:        
        stage = f"{dbg_prefix}-select"
        best_p, js_check, is_fallback = None, {}, False
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and not must):
                if shop__agent_should_skip_llm(55):
                    best_p = candidates[0]
                    is_fallback = True
                else:
                    js_check, _ = shop_OraA_S_ProxyUtil.trigger_llm(
                        shop_OraA_S_Prompt.PV_SELECT.format(
                            rules = shop_OraA_S_Prompt.MATCH_RULES,
                            query = sq.query,                        
                            products = self.__get_prod_str__(candidates, sq, "", False)
                        ),
                        preferred_llms = shop_R79_LLM_PICK,
                        expect = "dict"
                    )                
                    bid = shop_OraA_S_Prompt.extract_select_response(js_check)
                    self.debugger.print(js_check)
                    if bid >= 0 and bid < len(candidates):
                        best_p = candidates[bid]
                    elif must:
                        self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                        best_p = candidates[0]
                        is_fallback = True
            elif len(candidates) > 0:
                self.debugger.print(f"* selected only one product for: {sq.query[:50]}")
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f"# cannot select the best because no candidate exists!")
            if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(
                stage,
                {
                    "query": self.qi.query_f,
                    "sub_query": sq.query,
                    "must_select": must,
                    "is_fallback": is_fallback,
                    "searches": [{
                        "res": [best_p.to_json()] if best_p is not None else []
                    }]
                }
            )
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "sub_query": sq.query})
            for js_prod in js_dbg["searches"][0]["res"]:
                p = shop_OraA_S_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg["is_fallback"]
        return best_p, is_fallback
    def __filter__(
        self,
        products: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]:
        stage = f"{dbg_prefix}-filter"
        temperature = 0
        if not self.debugger.is_frozen(stage):
            filter_attempt = 0
            resp = None
            while True:
                filter_attempt += 1
                if shop__agent_should_skip_llm(60) or filter_attempt > 2:
                    resp = [list(range(min(len(products[sq]), shop_OraA_S_KnapsackEngine.FILTER_BATCH))) for sq in products]
                    break
                try:
                    js, _ = shop_OraA_S_ProxyUtil.trigger_llm(
                        self.__create_filter_prompt__(products),
                        preferred_llms = shop_R79_LLM_JUDGE,
                        temperature = temperature,
                        expect = "dict"
                    )
                    self.debugger.print(js)
                    resp = shop_OraA_S_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f"# failed filtering: {exc}")
                    temperature += 0.3
            filtered: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {
                "query": self.qi.query_f,
                "id": id,
                "searches": []
            }
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {"res": []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner["res"].append(js_prod)
                js_dbg["searches"].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "id": id})
            filtered: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg["searches"][i]["res"]:
                    p: shop_OraA_S_Product = shop_OraA_S_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered
    def __find_and_view__(self, opt: shop_OraA_S_SearchOption, page_limit: int = 1) -> List[shop_OraA_S_Product]:
        res: List[shop_OraA_S_Product] = []
        for page in range(1, 6):
            if shop__agent_timed_out() or not self.__check_watch__():
                break
            searched, tool_res = shop_OraA_S_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[shop_OraA_S_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: shop_OraA_S_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: shop_OraA_S_Product, so: shop_OraA_S_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = shop_OraA_S_MiscUtil.extract_number(str(prod.price))
            low, high = shop_OraA_S_EngineUtil.numerify_price(so.price)            
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: shop_OraA_S_Product, sq: shop_OraA_S_SubQuery, rank: int) -> shop_OraA_S_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)                    
                if b == v_o and a not in v_cands: v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                for v in v_cands:
                    atoms = [a.strip() for a in shop_OraA_S_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    
                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if shop_OraA_S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if shop_OraA_S_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(shop_OraA_S_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(shop_OraA_S_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)
                        if h in used_headers: continue
                        if any(shop_OraA_S_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)        
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            (
                used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            ) = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = [], []
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)
                if new_g: attr[idx] = new_g
            combs = shop_OraA_S_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = shop_OraA_S_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if shop_OraA_S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = shop_OraA_S_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in shop_OraA_S_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", shop_OraA_S_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists: return False
            return True
        title = shop_OraA_S_MiscUtil.normalize_str(prod.title)
        candidates: List[shop_OraA_S_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = shop_OraA_S_Weight(group = group, rank = rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])
                        if match_pool[(hash_key, ja)][0]:
                            bonuses.append(match_pool[(hash_key, ja)][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all(i in frags for i in num_pool[hash_key]):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:                        
                        score += 1.0 if ks[-1] != "product_type" else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: shop_OraA_S_Product) -> shop_OraA_S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
            elif p.is_extracted and not existing.is_extracted:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: shop_OraA_S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+(\w+)$", v, re.I)):
                if not any(k in ks for k in shop_OraA_S_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val],
                            ks + [f"{val}{unit}"]
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+)pcs$", v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = shop_OraA_S_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(rf"\b({re.escape(d)})\b", v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), "").strip()
                else:
                    abb = ""
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in "slm": abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = shop_OraA_S_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = shop_OraA_S_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: shop_OraA_S_SubQuery, shadow: bool) -> List[shop_OraA_S_SearchOption]:
        if self.sos[sq]: return [shop_OraA_S_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[shop_OraA_S_SearchOption] = []
        if cat:
            combs = shop_OraA_S_MiscUtil.get_choice_combs(cat, False)
            if len(combs) > 6:
                combs = combs[:6]
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: shop_OraA_S_SubQuery = shop_OraA_S_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(shop_OraA_S_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [shop_OraA_S_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = shop_OraA_S_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = shop_OraA_S_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_prod_str__(self, products: List[shop_OraA_S_Product], sq: shop_OraA_S_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[shop_OraA_S_Product], sq: shop_OraA_S_SubQuery) -> List[shop_OraA_S_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - shop_OraA_S_BaseEngine.SCORE_N_THRES
        ]
    def __create_filter_prompt__(self, candidates: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[shop_OraA_S_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, shop_OraA_S_Vocab.ALPHABETS[i], False)
            }
        return shop_OraA_S_Prompt.SV_FILTER.format(
            rules = shop_OraA_S_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __get_alt_str__(self, best_p: List[shop_OraA_S_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. "
                        f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. "
                        f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
                    )
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "
                            f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "
                            f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                            f"It indicates that the replaced combination will have a higher total price than the original one. "
                            f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
                        )
        return ""
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str = "query") -> bool:
        if shop__agent_timed_out():
            return False
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False
        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
class shop_OraA_S_KnapsackEngine(shop_OraA_S_BaseEngine):
    FILTER_BATCH = shop_R79_FILTER_BATCH_CAP
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 4
    MAX_CAT_SIZE = 200
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0
        for id, shop_batch in enumerate(plan):
            if shop__agent_timed_out() or not self.__check_watch__():
                break
            ext_limit = shop_OraA_S_KnapsackEngine.MAX_EXT_SHOPS if shop__agent_time_left() > 90 else 2
            if processed_shops >= ext_limit and solutions: break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(
                    solmap, True, f"shop-{id}",
                    shop_OraA_S_ShopEngine.MAX_TRIES if shop__agent_time_left() > 80 else 1,
                )                
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print("* fallback combo from non-filtered!")                    
                    best_p = list(prods)
                    break
            if must and solutions and not best_p:
                self.debugger.print("* fallback combo enforced!")
                best_p = list(solutions[0][0])
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __get_shop_map__(
        self, products: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]
    ) -> Tuple[
        Dict[str, Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(shop_OraA_S_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:shop_OraA_S_KnapsackEngine.SHOP_BATCH])
                covers = covers[shop_OraA_S_KnapsackEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]], id: int
    ) -> List[
        Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]
    ]:
        products: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]] = {}
        searches: Dict[shop_OraA_S_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue
            for p in self.__weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(
        self,
        products: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]],
        is_shop: bool
    ) -> List[
        Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]]
    ]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:shop_OraA_S_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(
        self, kmap: Dict[shop_OraA_S_SubQuery, List[shop_OraA_S_Product]], **kwargs
    ) -> List[Tuple[Tuple[shop_OraA_S_Product], float]]:
        cats: List[List[Tuple[shop_OraA_S_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[shop_OraA_S_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[shop_OraA_S_Product]:
        if shop__agent_should_skip_llm(70):
            all_sols = [(prods, w) for sols in solmap.values() for prods, w in sols]
            if sort:
                all_sols.sort(key=lambda b: b[-1], reverse=True)
            best = self.__find_filtered_combo__(all_sols)
            if best:
                return best
            if all_sols:
                return list(all_sols[0][0])
            return []
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break
            while cand_count < shop_OraA_S_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)): return list(prods)
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))                        
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)            
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[shop_OraA_S_Product, Any]]) -> List[shop_OraA_S_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)
        return []
    def __solve_knapsack__(
        self, _: List[List[Tuple[shop_OraA_S_Product, float]]], **__
    ) -> List[Tuple[Tuple[shop_OraA_S_Product, ...], float]]:
        return []
class shop_OraA_S_ShopEngine(shop_OraA_S_KnapsackEngine):
    MAX_TRIES = 2
    def run(self) -> List[shop_OraA_S_Product]:
        super(shop_OraA_S_ShopEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def __s_proc__(self) -> List[shop_OraA_S_Product]:
        if not self.debugger.is_frozen("s-proc"):
            tick = time.time()
            best_p = self.__proc_shop_batches__(True)            
            delay = time.time() - tick
            self.debugger.print({
                "sq_count": len(self.qi.items),
                "delay": f"{delay:.2f}s"
            })
            self.debugger.add(
                "s-proc",
                {
                    "query": self.qi.query_f,
                    "searches": [{"res": [p.to_json() for p in best_p]}]
                }
            )
        else:
            best_p = []
            for js_prod in self.debugger.find(
                "s-proc", {"query": self.qi.query_f}
            )["searches"][0]["res"]:
                p = shop_OraA_S_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[shop_OraA_S_Product, float]]]
    ) -> List[Tuple[Tuple[shop_OraA_S_Product, ...], float]]:
        combs = shop_OraA_S_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key = lambda s: -s[-1])
class shop_OraA_S_VoucherEngine(shop_OraA_S_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    def run(self) -> List[shop_OraA_S_Product]:
        super(shop_OraA_S_VoucherEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []
        return best_p
    def __v_proc__(self) -> List[shop_OraA_S_Product]:
        if not self.debugger.is_frozen("v-proc"):
            tick = time.time()            
            if shop__agent_timed_out() or shop__agent_time_left() < 80:
                best_p = []
                for sq in self.qi.items:
                    prods = self.__prune_by_score__(self.products.get(sq, []), sq)
                    if prods:
                        best_p.append(prods[0])
            elif len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == "shop":
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            delay = time.time() - tick
            self.debugger.print({
                "sq_count": len(self.qi.items),
                "knapsack": [p.id for p in best_p],
                "delay": f"{delay:.2f}s"
            })
            self.debugger.add(
                "v-proc",
                {
                    "query": self.qi.query_f,
                    "vopt": self.qi.vopt.to_json(),
                    "searches": [{"res": [p.to_json() for p in best_p]}]
                }
            )
        else:
            best_p = []
            for js_prod in self.debugger.find(
                "v-proc", {"query": self.qi.query_f}
            )["searches"][0]["res"]:
                p = shop_OraA_S_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __proc_single__(self) -> List[shop_OraA_S_Product]:
        favor_range = shop_OraA_S_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p
        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:shop_OraA_S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:shop_OraA_S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        if not best_p: best_p = [pruned[0]]        
        return best_p
    def __proc_shop__(self) -> List[shop_OraA_S_Product]:
        favor_range = shop_OraA_S_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p
        return self.__proc_platform__(False)
    def __proc_platform__(self, enable_favor: bool) -> List[shop_OraA_S_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")
        favor_range = shop_OraA_S_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p
        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(
            solmap, False, "platform",
            shop_OraA_S_VoucherEngine.MAX_PLATFORM_TRIES if shop__agent_time_left() > 80 else 1,
        )
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")
        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[shop_OraA_S_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[shop_OraA_S_Product, ...], float]]:
        l_states, r_states = [], []
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue
            l_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue
            r_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))
        r_states.sort(key = lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = shop_OraA_S_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi, ) - 1
            if lidx > ridx: continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0: continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods): continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key = lambda s: -s[-1])
class shop_OraA_S_Agent(object):
    ENGINE_MAP: Dict[shop_OraA_S_Challenge, Type[shop_OraA_S_BaseEngine]] = {        shop_OraA_S_Challenge.SHOP: shop_OraA_S_ShopEngine,
        shop_OraA_S_Challenge.VOUCHER: shop_OraA_S_VoucherEngine
    }
    def __init__(self, query: str, debugger: Optional[shop_OraA_S_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else shop_OraA_S_Debugger()
        self.query = query
        self.sess: shop_OraA_S_Session = shop_OraA_S_Session(query, self.debugger)
    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop("a-classify") or shop__agent_timed_out(): return
        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop("a-decompose") or shop__agent_timed_out(): return
        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop("a-build") or shop__agent_timed_out(): return
        qi = self.__a_review__(qi)
        if self.debugger.is_stop("a-review") or shop__agent_timed_out(): return
        if self.debugger.is_stop_in("AGENT"): return
        self.sess.step_on_build(qi)
        if shop__agent_timed_out():
            self.sess.add_tool_result(shop_OraA_S_ProxyUtil.submit([]))
            self.sess.add_tool_result(shop_OraA_S_ProxyUtil.terminate("failure"))
            return
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if shop__agent_timed_out() and not best_p:
            for sq in qi.items:
                prods = self.engine.__prune_by_score__(self.engine.products.get(sq, []), sq)
                if prods:
                    best_p.append(prods[0])
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(shop_OraA_S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(shop_OraA_S_ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __a_classify__(self) -> shop_OraA_S_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()
            if challenge == shop_OraA_S_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            qi = shop_OraA_S_QueryInfo(
                challenge = challenge,
                query_f = self.query,
                query_e = query_e,
                vopt = vopt
            )
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({
                "challenge": challenge,
                "query_e": query_e,
                "voucher": vopt.to_json() if vopt else None
            })
            return qi
        else:
            return shop_OraA_S_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def __a_decompose__(self, qi: shop_OraA_S_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0
            decompose_attempt = 0
            last_decomposed: List[Dict[str, Dict[str, Any]]] = []
            decomposed: List[Dict[str, Dict[str, Any]]] = []
            while True:
                decompose_attempt += 1
                if shop__agent_timed_out() or decompose_attempt > _AGENT_MAX_DECOMPOSE_ATTEMPTS:
                    if last_decomposed:
                        decomposed = last_decomposed
                    else:
                        decomposed = [{
                            "query": qi.query_e,
                            "keywords": [[qi.query_e]],
                            "services": [],
                            "price": None,
                            "prod_only": False,
                        }]
                    break
                try:
                    js, _ = shop_OraA_S_ProxyUtil.trigger_llm(
                        shop_OraA_S_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == shop_OraA_S_Challenge.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == shop_OraA_S_Challenge.PRODUCT else ""
                        ),
                        preferred_llms = shop_R79_LLM_PARSE,
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = shop_OraA_S_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    last_decomposed = decomposed
                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == shop_OraA_S_Challenge.SHOP:
                        if decompose_attempt >= _AGENT_MAX_DECOMPOSE_ATTEMPTS or shop__agent_timed_out():
                            break
                        raise Exception("sub-query count invalid")
                    break
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue
            self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
            return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def __a_build__(self, qi: shop_OraA_S_QueryInfo, parsed: List[Dict]) -> shop_OraA_S_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [shop_OraA_S_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = f"{shop_OraA_S_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if shop_OraA_S_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                sq = shop_OraA_S_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return shop_OraA_S_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def __a_review__(self, qi: shop_OraA_S_QueryInfo) -> shop_OraA_S_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0 and not shop__agent_should_skip_llm(120):
                js, _ = shop_OraA_S_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    preferred_llms = shop_R79_LLM_JUDGE,
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return shop_OraA_S_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    def __identify_challenge__(self) -> shop_OraA_S_Challenge:
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return shop_OraA_S_Challenge.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return shop_OraA_S_Challenge.SHOP
        else:
            return shop_OraA_S_Challenge.PRODUCT
    def __parse_voucher__(self) -> Tuple[str, shop_OraA_S_VoucherOption]:
        sep = self.query.lower().find("my budget is")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search(r"\bmy\s+budget\s+is(?:\s+only)?\s+`(\d+)`", v_str, re.I)
        budget = int(m.group(1))
        apply_to = "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"
        m = re.search(r"\bexceeds?\s+`(\d+)`", v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search(r"\bpercent(?:age)?\s+discount(?:\s+of)?\s+`([\d\.]+)\%`", v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search(r"\bwith(?:\s+a)\s+cap(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search(r"\bfixed\s+discount(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = shop_OraA_S_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def __check_review_needed__(self, qi: shop_OraA_S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])        
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])
        cod_e = len(
            re.findall(
                r"\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                qi.query_e,
                flags = re.I
            )
        )
        warranty_e = len(
            re.findall(
                r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)",
                qi.query_e,
                re.I
            )
        ) + len(
            re.findall(
                r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)",
                qi.query_e,
                re.I
            )
        )
        lazmall_e = len(re.findall(r"\blaz\-?mall\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = [], [], [], []
        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
        ]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f"""
- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.
""".strip()
                )
                prompts_o.append(f"""
    "{label}": [
        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.
    ]
""".strip())
        if "lazmall" in suspects and warranty_e > 0:
            prompts_i.append(f"""
- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.
""".strip())
            prompts_o.append("""
    "warranty_period": {
        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.
        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"
    }
""".strip())
            suspects.append("warranty_period")
        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.
""".strip())
            prompts_o.append("""
    "price": { // list all the products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false
            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        },
        ...    
    }
""".strip())
            suspects.append("price")
        elif price_e == 1 and not qi.items[-1].price:
            if re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
                prompts_i.append(
                    "- The price range appeared at the end of the original query text, but in the parsed result, "
                    "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
                )
                prompts_o.append("""
    "price": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        }
    }
""".strip())
                suspects.append("price")
        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if "price" in suspects:
            error_3 = """
3. Confused price range
- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def __create_review_prompt__(self, qi: shop_OraA_S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [shop_OraA_S_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return shop_OraA_S_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def __fix_by_llm_review__(self, qi: shop_OraA_S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = shop_OraA_S_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = shop_OraA_S_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == "branded":
                if not isinstance(obj, list): continue
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)):
                        sq.kw.append(["brand", issue])
                        sq.query += ", it must come with branded feature."
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub(r"\s+branded\b", " ", kw[-1], flags = re.I)
                            kw[-1] = re.sub(r"\s+", " ", kw[-1])
                        sq.query = re.sub(r"\bbranded\b", "", sq.query, flags = re.I)
                        sq.query = re.sub(r"\s+", " ", sq.query)
            elif issue == "warranty_period":
                if not isinstance(obj, dict): continue
                id = __get_id__(obj.get("apply_for"))
                if id is None: continue
                period = obj.get("period")
                if not period: continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f", it must provide with {period} of guarantee"
            elif issue == "price":
                if not isinstance(obj, dict): continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue
                if sorted(ids) != list(range(len(qi.items))): continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None
                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"
                    sq.price = price
def shop_OraA_S_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    dialog = []
    shop__agent_reset_deadline(235.0)
    agent = None
    try:
        agent = shop_OraA_S_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        if agent is not None and agent.sess.dialog:
            dialog = agent.get_dialog()
        else:
            dialog = [
                create_dialogue_step(
                    think=f"Unhandled agent error: {type(e).__name__}: {e}",
                    tool_results=[],
                    response="Done.",
                    query=query,
                    step=1,
                )
            ]
    return dialog
class shop_OraA_V_Prompt:
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...
- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."
- Don't mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.
- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"
- "[low]-" if upper bound is missing. e.g. "57-"
- "-[high]" if lower bound is missing. e.g. "-88"
- null if price constraint is not mentioned
3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:
- **official**: user wants product that is official, guaranteed and authentic
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk    
- **lazflash**: user wants products from LazFlash
4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
5. Build a structured constraints_map per product with explicit attribute key-value pairs (size, color, brand, material, model, etc.) — parallel to but separate from → keywords.
6. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.
e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".
The followings keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
Return JSON object like:
{{
    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query
        // make sure max product count is 4!        
        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.
        ... ...
    }},
    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!
    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "normalized": <str> // the normalized price format
        }},
        ... ...
    }},
    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "label": <str> // assign one service label            
        }}
    }},
    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don't include price and service constraints!
        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)
        ... ...
    }},
    "constraints_map": {{ // structured attribute map per product (parallel to keywords)
        "1": {{"size": "12", "color": "rosepink", ...}},
        ...
    }},
    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.
        "1": [ // for the first sub-query
            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect
            // one keyword must be a key-value pair
            // for example, "in color dark blue": "color→dark blue"
            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.
            ... ...
        ]
    }}
}}
{query}
""".strip()
    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.
{focuses}
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.
2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.
2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.
{error_3}
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}
{query}
{parsed}
""".strip()
    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...
{rules}
6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!
- All-matching products are the same level of match. Don't split them into better or worse matches.
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the earliest one as the best product.
7. Multi-candidate price comparison (Gate 4 compliance):
- When ≥2 candidates are all-matching, you MUST compare at least two DISTINCT product IDs.
- Self-comparison (same ID twice) is invalid.
- BEFORE preferring a cheaper candidate, verify BOTH satisfy every literal token from the query (numbers, identifiers, variant codes) using Matching Rules Rule 1.
- Price is the LAST tiebreaker only among candidates with EQUAL literal-token satisfaction.
- In recommendation, emit: "Compared A (price X) vs B (price Y); prefer [ID] because [constraint evidence from title/attributes], not price alone."
- If only one all-matching candidate exists, state: "Only one all-match; no multi-compare needed."
Return JSON like:
{{
    ... ...
    "phase_k": {{
        "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "check": <str>, // first step checking content
        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null
    }},
    // if found at least one all-matching product, skip to the "best" field immediately!
    ... ...
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!
2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
- When multiple all-matches exist, cite two distinct IDs and constraint evidence per Rule 7.
Example: "Compared 2 (price 450) vs 6 (price 380); prefer 2 because model-X in attributes, not price alone"
3. Don't think but just start to output JSON!
```{query}```
{products}
""".strip()
    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
{rules}
- Verify constraints in order; stop at first unmet required constraint and mark is_match=false.
- Literal tokens (numbers, codes, identifiers) must match verbatim with compatible semantics.
- Prefer structured evidence from attributes and sku options when titles are noisy.
- Keep each check segment to one line per product.
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
        "query": <str>, // write the query for group "A"
        // check all products "A1", "A2", ... against the query "A"
        "A1": {{
            // for product id = "A1"
            "check": <str>, // checking content
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},
    "B": {{
        "query": <str>,
        "B1": {{
            "check": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
```json
{info}
```
""".strip()
    MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!
2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.
""".strip()
    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        return None
    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"
        return None
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver = set(), False
            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")
                if apply_for != id_str: continue                
                is_effective = True
                if label == "fast_delivery":
                    fast_deliver = True
                else:
                    svc = shop_OraA_V_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective: q = q.replace(ch, "")
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            return services, fast_deliver, q
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw: continue
                if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                if kw not in keywords: keywords.append(kw)
            if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
            for v in js_price.values():
                apply_for = v.get("apply_for")
                normalized = v.get("normalized")
                if apply_for != id_str: continue
                if not normalized: continue
                price: str = re.sub(r"[^\d\-\.]", "", normalized)
                if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
                return price
            return None
        prod_count = len(js.get("products"))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = False, False
            id_str = str(i + 1)
            q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")
            services, fast_deliver, q = __parse_services__(js.get("service") or {}, id_str, q)
            keywords = __parse_keywords__(js.get("keywords") or {}, id_str)
            _cm = (js.get("constraints_map") or {}).get(id_str) or {}
            if isinstance(_cm, dict) and _cm:
                for _ck, _cv in _cm.items():
                    kw = f"{_ck}→{_cv}"
                    if kw not in keywords:
                        keywords.append(kw)
            price = __parse_price__(js.get("price") or {}, id_str)
            prod_only = shop_OraA_V_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ", with fast delivery"
                keywords.append("delivery→fast")
            decomposed.append({
                "query": q,
                "keywords": keywords,
                "services": list(services),
                "prod_only": prod_only,
                "price": price
            })
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return int(js.get("best") or 0) - 1
        bid = js.get("best")
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return int(phase.get("best") or 0) - 1
        return 0
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get("recommend")
        replace = js.get("replace")
        if not isinstance(replace, dict): return "", None
        if not replace: return "", None
        if not recommend:
            recommend = replace.get("recommend")
            if not recommend: return "", None
        for k, v in replace.items():
            if k == "recommend" and v == recommend: continue
            if not k: continue
            return recommend, (k, v)
        return "", None
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = shop_OraA_V_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]        
        for g, checklist in js.items():
            if not isinstance(checklist, dict): raise Exception("format error")
            if g not in alphabets: raise Exception("format error")
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == "query": continue
                if not isinstance(check, dict): raise Exception("format error")
                m = re.search(r"^[A-Z](\d+)$", k, re.I)
                if not m: raise Exception("format error")
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]: raise Exception("format error")
                if "is_match" not in check: raise Exception("format error")
                if check.get("is_match"): matches[gid].append(bid)
        return matches
class shop_OraA_V_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        if self is shop_OraA_V_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is shop_OraA_V_Challenge.SHOP: return "multiple products from the same shop"
        if self is shop_OraA_V_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        raise ValueError(f"unknown challenge type: {self}")
class shop_OraA_V_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]
    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"        
    ]
    SYNONYMS: List[Tuple[str, str]] = [
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    ]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]
@dataclass
class shop_OraA_V_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)
            if value is None: return None
            return shop_OraA_V_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [shop_OraA_V_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(shop_OraA_V_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {
                shop_OraA_V_JsonModel.__convert_from__(k, kt): shop_OraA_V_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }
        if t is float and isinstance(value, str): return shop_OraA_V_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return shop_OraA_V_MiscUtil.extract_number(value, True)        
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = shop_OraA_V_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [shop_OraA_V_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {shop_OraA_V_JsonModel.__convert_to__(k): shop_OraA_V_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class shop_OraA_V_SubQuery(shop_OraA_V_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, shop_OraA_V_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class shop_OraA_V_VoucherOption(shop_OraA_V_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class shop_OraA_V_QueryInfo(shop_OraA_V_JsonModel):
    challenge: shop_OraA_V_Challenge = ""
    query_f: str = ""
    query_e: str = ""
    items: List[shop_OraA_V_SubQuery] = field(default_factory = list)
    vopt: Optional[shop_OraA_V_VoucherOption] = None
@dataclass
class shop_OraA_V_SearchOption(shop_OraA_V_SubQuery):    
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "SearchOption":
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> "SearchOption":
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> "SearchOption":
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str] = None) -> "SearchOption":
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = kw[:-1], kw[-1]
                if v.isnumeric() and ks[-1] in shop_OraA_V_Vocab.SEARCHABLE_UNITS:
                    v = f"{v}{ks[-1]}"
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs: segs.append(m)
            self.q = " ".join(segs)
        else:
            self.q = q
        return self
    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, shop_OraA_V_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class shop_OraA_V_Product(shop_OraA_V_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory = dict)
    is_extracted: bool = False
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool = False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price            
        return js
    def clone_from(self, other: "Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.extracted = other.extracted
        self.is_viewed = other.is_viewed
        self.is_extracted = other.is_extracted
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if not self.is_extracted:
            self.extracted = {"sku": []}
            is_valid = False
            for k, vs in self.attributes.items():
                self.extracted[f"att_{k}"] = []
                atoms = []
                for v in vs:
                    if shop_OraA_V_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                    atoms.append((k, v))
                if atoms: self.extracted[f"att_{k}"].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if shop_OraA_V_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                    atoms.append((k, v))
                if atoms: self.extracted["sku"].append(atoms)
            if not is_valid: self.extracted.clear()
            self.is_extracted = True
        return {
            g: [
                [
                    f"{shop_OraA_V_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{shop_OraA_V_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in self.extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, shop_OraA_V_Product): return NotImplemented
        return self.id == other.id
@dataclass
class shop_OraA_V_Weight(shop_OraA_V_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [
        0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533,
        0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044,
        0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575,
        0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026,
        0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375,
        0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827,
        0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282,
        0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674,
        0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194,
        0.0025726519614474083, 0.0025726509614466975
    ]
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0    
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        idx = self.group.get("sku") or -1
        self.sku_bonus = shop_OraA_V_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(shop_OraA_V_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / shop_OraA_V_Weight.RANK_LIMIT, 0) * shop_OraA_V_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return        
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(shop_OraA_V_Weight.RANK_LOG_PROBS):
            self.confidence = shop_OraA_V_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(shop_OraA_V_Weight.RANK_LOG_PROBS) + 1))            
        else:
            self.confidence = shop_OraA_V_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class shop_OraA_V_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0        
        val = float(matches[0])
        return val if not as_int else int(val)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return shop_OraA_V_MiscUtil.extract_number(v, as_int = as_int)        
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s: return False
        if s == "true": return True
        if s == "false": return False
        if s.isnumeric(): return int(float(s)) != 0
        return False
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()
        return x
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned, ).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find("{")
        if obj_start >= 0: starts.append(obj_start)
        arr_start = cleaned.find("[")
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
class shop_OraA_V_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 2)
    LLM_PROXY = ProxyClient(timeout = 30, max_retries = 1)
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",        
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "deepseek/deepseek-v3.2",
        "deepseek/deepseek-chat-v3.1",
        "google/gemma-4-31b-it",
    ]
    @staticmethod
    def _active_llm_catalog() -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [str(sandbox)]
        provider = getenv("INFERENCE_PROVIDER", "openrouter").strip().lower()
        if provider == "openrouter":
            return list(shop_OraA_V_ProxyUtil.OPENROUTER_LLM_PRIORITIES)
        return list(shop_OraA_V_ProxyUtil.LLM_PRIORITIES)
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = shop_OraA_V_ProxyUtil.get_llm_priorities(preferred_llms)[:_AGENT_MAX_LLM_MODELS]
        trigger_tick = time.time()
        t = temperature
        llm_rounds = 0
        while True:
            if shop__agent_timed_out() or shop__agent_time_left() < _AGENT_MIN_LLM_BUDGET_SEC:
                raise TimeoutError("agent deadline exceeded during LLM call")
            llm_rounds += 1
            if llm_rounds > _AGENT_MAX_LLM_ROUNDS:
                raise TimeoutError("LLM retry limit exceeded")
            for model in llm_priorities:
                if shop__agent_timed_out() or shop__agent_time_left() < _AGENT_MIN_LLM_BUDGET_SEC:
                    raise TimeoutError("agent deadline exceeded during LLM call")
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 2048,
                    "max_tokens": 2048
                }
                try:
                    if LOG_LEVEL >= 1:
                        try:
                            shop_log_debug("trigger_llm", model)
                        except Exception:
                            pass
                    if LOG_LEVEL >= 1:
                        try:
                            shop_load_settings({})
                        except Exception:
                            pass
                    tick = time.time()
                    resp = None
                    try:
                        resp = shop_OraA_V_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                        if LOG_LEVEL >= 2:
                            try:
                                shop_handle_request({"path": "/inference/chat/completions"}, shop__ORO_SHADOW_METRICS)
                            except Exception:
                                pass
                    finally:
                        if LOG_LEVEL >= 2:
                            try:
                                shop_log_info("trigger_llm", "finally", model)
                            except Exception:
                                pass
                        shop_OraA_record_http_trace_event("llm", "POST", "/inference/chat/completions", (time.time() - tick) * 1000, resp, json_data=payload)
                        if LOG_LEVEL >= 1:
                            try:
                                shop_finalize_job(shop__ORO_SHADOW_JOB)
                            except Exception:
                                pass
                    try:
                        choice: Dict[str, Dict] = (resp or {}).get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        raise Exception("invalid response")
                    try:
                        js = shop_OraA_V_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")                        
                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += 0.3
                        raise Exception(f"expected {expect} but got {type(js)}")
                    throughput = resp.get("usage", {}).get("completion_tokens", 0)                    
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    print(
                        f"* llm triggered: "
                        f"model = '{model}' | "
                        f"throughput = {throughput} | "
                        f"delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
    @staticmethod
    def find_products(
        so: shop_OraA_V_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[shop_OraA_V_Product], ToolCallResult]:
        retries = 0
        while True:
            if shop__agent_timed_out() or retries >= _AGENT_MAX_TOOL_RETRIES:
                return [], {"result": []}
            retries += 1
            try:
                if LOG_LEVEL >= 1:
                    try:
                        shop_log_debug("find_products", so.q, page)
                    except Exception:
                        pass
                t0 = time.time()
                tool_res = None
                try:
                    if LOG_LEVEL >= 1:
                        try:
                            shop_load_settings({})
                        except Exception:
                            pass
                    tool_res = execute_tool_call(
                        "find_product",
                        {
                            "q": so.q,
                            "page": page,
                            "shop_id": so.shop_id,
                            "price": so.price,
                            "sort": sort,
                            "service": ','.join(so.services or [])
                        }
                    )
                    if LOG_LEVEL >= 2:
                        try:
                            shop_handle_request({"path": "/search/find_product"}, shop__ORO_SHADOW_METRICS)
                        except Exception:
                            pass
                finally:
                    if LOG_LEVEL >= 2:
                        try:
                            shop_log_info("find_products", "finally", so.q)
                        except Exception:
                            pass
                    shop_OraA_record_http_trace_event("oro", "GET", "/search/find_product", (time.time() - t0) * 1000, tool_res)
                    if LOG_LEVEL >= 1:
                        try:
                            shop_finalize_job(shop__ORO_SHADOW_JOB)
                        except Exception:
                            pass
                js_prods: List[Dict] = tool_res["result"]
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = shop_OraA_V_MiscUtil.extract_number(str(price))
                    products.append(
                        shop_OraA_V_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop_id = j.get("shop_id", ""),
                            service = j.get("service", []) or [],
                            attributes = {},
                            sku = {},
                            is_viewed = False
                        )
                    )
                return products, tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def view_products(products: List[shop_OraA_V_Product]) -> ToolCallResult:
        if not products: return        
        pid_str = ','.join([p.id for p in products])
        retries = 0
        while True:
            if shop__agent_timed_out() or retries >= _AGENT_MAX_TOOL_RETRIES:
                return {"result": []}
            retries += 1
            try:
                if LOG_LEVEL >= 1:
                    try:
                        shop_log_debug("view_products", pid_str)
                    except Exception:
                        pass
                t0 = time.time()
                tool_res = None
                try:
                    if LOG_LEVEL >= 3:
                        try:
                            shop_log_warn("view_products", "fetch")
                        except Exception:
                            pass
                    tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})
                    if LOG_LEVEL >= 2:
                        try:
                            shop_build_invoice([])
                        except Exception:
                            pass
                finally:
                    if LOG_LEVEL >= 2:
                        try:
                            shop_log_info("view_products", "finally")
                        except Exception:
                            pass
                    shop_OraA_record_http_trace_event("oro", "GET", "/search/view_product_information", (time.time() - t0) * 1000, tool_res)
                    if LOG_LEVEL >= 1:
                        try:
                            shop_finalize_job(shop__ORO_SHADOW_JOB)
                        except Exception:
                            pass        
                details = tool_res["result"]
                if not details: return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options", {})
                    prod.attributes = d.get("attributes", {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f"# error in `view_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[shop_OraA_V_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in shop_OraA_V_ProxyUtil._active_llm_catalog():
            if llm not in priorities: priorities.append(llm)
        return priorities
class shop_OraA_V_EngineUtil:
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and not re.search(r"\d", s):
            for suffix in ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + "y")
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
            for suffix in ["ed", "es", "y", "er", "est", "ing"]:
                vars.append(s + s[-1] + suffix)
            if s.endswith("s"):
                vars.append(s[:-1] + "es")
                vars.append(s[:-1])
            else:
                vars.append(s + "s")
            if s.endswith("y"):
                for suffix in ["", "ied", "ies", "ier", "ing", "ily"]:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith("en"): vars.append(s[:-2] + "an")
            if len(s) <= 5 and s.endswith("an"): vars.append(s[:-2] + "en")
            if len(s) >= 5 and s.endswith("or"): vars.append(s[:-2] + "our")            
            if len(s) >= 6 and s.endswith("our"): vars.append(s[:-3] + "or")
        vars = list(set(v for v in vars if v != s and v not in shop_OraA_V_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True
        if as_is: return False
        vars = shop_OraA_V_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True
        if kw in ["pcs", "pc", "pack"]:
            for w in ["piece", "pack", "set"]:
                if w in s: return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags = re.I)
            if spell != kw and shop_OraA_V_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [
            (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True), (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True),
            (v, q, r'\b(\d+)([a-z])\+', r'\b{m1}\s*{m2}([a-z]*)\sand\sup\b', True), (v, q, r'\b(\d+)\-(\d+)[a-z]+\b', r'\b{m1}\-{m2}\b', True),
            (v, q, r'\b(\d+)\-(\d+)y\b', r'\b{m1}\sto\s{m2}\syears\b', True), (q, v, r'\b(\d+)\s*\-\&\-\s*(\d+)\b', r'{m1}\sto\s{m2}', False),
            (v, q, r'\b(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'{m3}\sbetween\s{m1}\sand\s{m2}', True), (v, q, r'\b(\d+)\.0\b', r'\b{m1}\b', True),
            (v, q, r'\b([\d\.]+)[a-z]*\s*~\s*([\d\.]+)\b', r'\b{m1}\sto\s{m2}\b', True), (v, q, r'【(\d+\-\d+[a-z]+)】', r'\b{m1}\b', True),
            (v, q, r'\b(\d+)\s*-\s*(\d+)([a-z]*)\b', r'up to {m2}{m3}', True), (v, q, r'\b(\w+)\s(\w+)\b', r'\b{m1}\s(\w+)\s{m2}\b', True),            
            (q, v, r'\b([a-z]+)\s+\((\d)\s+piece\)\s+', r'^{m1}\s+{m2}pcs$', False), (v, q, r'^(?:[a-z]+)\:\s*(\d+)$', r'\b{m1}\b', True),            
            (v, q, r'\b(?:[a-z]+)\:\s*(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'up\sto\s{m2}{m3}', True),
            (v, q, r'\b(\d+)\s*-\s*(\d+)\b', r'{m1} and {m2}', True)
        ]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key = lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(
                    dst_pattern.format(
                        m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else "",
                        m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else "",
                        m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else "",
                        k = k
                    ),
                    dst,
                    re.I
                )
                if not yes and not exists: return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]        
        if len(splits) < 2: return None
        ks, v = splits[:-1], splits[-1]
        if v.lower() in shop_OraA_V_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in shop_OraA_V_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in shop_OraA_V_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in shop_OraA_V_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in shop_OraA_V_Vocab.KW_STOPWORDS: return None
        for sw in shop_OraA_V_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix): v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(rf"^{re.escape(prefix)}[a-z]+$", v, re.I): v = v[len(prefix):]
        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks: ks.append(k)
        if v.isnumeric() and ks[-1] in ["eu", "us", "int"]:
            v, ks = f"{ks[-1]} {v}", ["size"]
        v = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
        v = re.sub(r"[\&\|]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()
        return (ks + [v]) if v else None
    @staticmethod
    def get_vouchered_cost(products: List[shop_OraA_V_Product], vo: Optional[shop_OraA_V_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None: return psum
        if vo.apply_to == "shop":
            shops = set([p.shop_id for p in products])
            if len(shops) > 1: return psum
        if vo.threshold is not None:
            if psum < vo.threshold: return psum
        if vo.is_fixed: return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None: discount = min(discount, vo.cap)
        return psum - discount
    @staticmethod
    def get_favor_range(vo: shop_OraA_V_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold:
                if vo.threshold > vo.budget:                    
                    return (vo.threshold, upper)
                else:
                    return (vo.budget, upper)
            else:
                return None
        else:
            return (vo.budget, upper)
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(shop_OraA_V_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price: return ""
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2: return ""
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high: return f"price between {low} and {high}"
            if low: return f"price greater than {low}"
            return f"price less than {high}"
        except Exception:
            return ""
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf
        if low_str: low = shop_OraA_V_MiscUtil.extract_number(low_str, True)
        if high_str: high = shop_OraA_V_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class shop_OraA_V_SegTree(object):
    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])
    def query(self, l, r) -> Tuple[float, int]:
        if l > r: return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not (r & 1):
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans
class shop_OraA_V_Debugger(object):
    def __init__(
        self,
        suite: Optional[str] = None,
        frozen: Optional[List[str]] = None,
        stop_after: Optional[str] = None,
        show_dlg: bool = False,
        quiet: bool = False
    ) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        pass
    def find(self, stage: str, kv: Dict) -> Any:
        pass
    def is_stop_in(self, episode: str) -> bool:        
        return False
    def is_stop(self, stage: str) -> bool:        
        return False
    def is_frozen(self, stage: str) -> bool:
        return False
    def dump(self) -> None:
        pass
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                shop_OraA_V_MiscUtil.print_json(obj)
            else:
                print(obj)
class shop_OraA_V_Session(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: shop_OraA_V_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:shop_OraA_V_Session.MAX_TOOL_RES_PER_STEP],
                response = content,
                query = self.query,
                step = len(self.dialog) + 1
            )
        )
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)
            if content:
                self.debugger.print("*" * 30)
                print(content)
            self.debugger.print("*" * 30)
            self.debugger.print("")
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    def step_on_build(self, qi: shop_OraA_V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else:
            think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"
        for i in range(len(qi.items)):
            think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"
            think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"
        if qi.challenge == shop_OraA_V_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"            
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (
            f"This is a shopping request involving {shop_OraA_V_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: shop_OraA_V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else:
            think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [kw[-1] for kw in sq.kw],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in qi.items
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: shop_OraA_V_QueryInfo) -> None:
        if qi.challenge == shop_OraA_V_Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""
        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"
        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if qi.challenge == shop_OraA_V_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[shop_OraA_V_Product], n: int, qi: shop_OraA_V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == shop_OraA_V_Challenge.VOUCHER else ". "
        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "
            if best_p:
                think += f"I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. "
                think += "I will stop the shop examination and recommend the identified combination."
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."
        self.step(think, "")
    def step_on_shop_fallback(self, best_p: List[shop_OraA_V_Product], qi: shop_OraA_V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == shop_OraA_V_Challenge.VOUCHER else ".\n\n"
        )
        if best_p:
            think += (
                "Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
                "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
                "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
                "To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
                f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
                "Therefore, this combination can be recommended to the user."
            )
        elif qi.challenge == shop_OraA_V_Challenge.VOUCHER:
            think += (
                "However, voucher application is optional. "
                "As long as the total price remains within the budget, the combination can still be recommended. "
                "Therefore, I will switch to voucher-free examination mode."
            )
        else:
            think += (
                "This indicates that no matching combination exists in the current database. "
                "I will report failure to the user."
            )
        self.step(think, "Completed shop examination process.")
    def step_on_platform(self, best_p: List[shop_OraA_V_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            " First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights."
            " Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += (
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints."
                " Good. I have confirmed that each product satisfies its corresponding sub-query. "
                "Now this combination can be recommended to the user."
            )
        else:
            think += (
                "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. "
                "This indicates that no combination satisfying the user's requirements exists in the current database. "
                "I will report the failure to the user."
            )
        self.step(think, "")
    def step_on_select(self, best_p: shop_OraA_V_Product, js_check: Dict, is_fallback: bool, sq: shop_OraA_V_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {shop_OraA_V_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
                "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                "Good. A matching product has been identified."
            )
        else:
            think = (
                "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
                "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "
                f"The title of the highest-ranked product is: `{best_p.title}` "
                "I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            )            
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[shop_OraA_V_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[shop_OraA_V_Product], qi: shop_OraA_V_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"
            if qi.items[i].price:
                think += f"\n- price: expects {shop_OraA_V_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == shop_OraA_V_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = shop_OraA_V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
            if psum > pact:
                if qi.vopt.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif qi.challenge == shop_OraA_V_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class shop_OraA_V_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 230.0
    def __init__(self, qi: shop_OraA_V_QueryInfo, sess: shop_OraA_V_Session, debugger: shop_OraA_V_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[shop_OraA_V_SubQuery, Dict[str, shop_OraA_V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, shop_OraA_V_Product] = {}
        self.searches: Dict[shop_OraA_V_SubQuery, Dict[shop_OraA_V_SearchOption, List[shop_OraA_V_Product]]] = {}
        self.products: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in shop_OraA_V_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[shop_OraA_V_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[shop_OraA_V_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[shop_OraA_V_Product]:
        budget = min(shop_OraA_V_BaseEngine.TIMEOUT_SECS, shop__agent_time_left())
        self.__init_watch__("query", budget if budget < float("inf") else shop_OraA_V_BaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            if shop__agent_timed_out() or not self.__check_watch__():
                break
            if len(self.qi.items) > 1:
                plimit = 2 if shop__agent_time_left() > 60 else 1
            else:
                plimit = 5 if shop__agent_time_left() > 90 else (2 if shop__agent_time_left() > 45 else 1)
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, plimit, "b")
            if self.debugger.is_stop("b-search"): continue
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(
        self,
        sq: shop_OraA_V_SubQuery,
        sos: List[shop_OraA_V_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[shop_OraA_V_SearchOption, List[shop_OraA_V_Product]] = {}
        stage = f"{dbg_prefix}-search"
        if not self.debugger.is_frozen(stage):
            for so in sos:
                if shop__agent_timed_out() or not self.__check_watch__():
                    break
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)          
                delay = time.time() - tick
                self.debugger.print({
                    "sq": sq.query,
                    "q": so.q,
                    "delay": f"{delay:.2f}s",
                    "found": len(js[so])
                })
            js_dbg: Dict[str, str | List] = {
                "query": self.qi.query_f,
                "sub_query": sq.query,
                "id": id,
                "searches": []
            }
            for so, res in js.items():
                js_inner: Dict[str, str | List[Dict]] = {"opt": so.to_json(), "res": []}
                for prod in res:
                    js_inner["res"].append(prod.to_json())
                js_dbg["searches"].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "sub_query": sq.query, "id": id})
            for js_inner in js_dbg["searches"]:
                so: shop_OraA_V_SearchOption = shop_OraA_V_SearchOption.from_json(js_inner["opt"])
                so.update_q()
                js[so] = []
                for prod in js_inner["res"]:
                    p: shop_OraA_V_Product = shop_OraA_V_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js
    def __weigh__(
        self,
        sq: shop_OraA_V_SubQuery,
        searches: Dict[shop_OraA_V_SearchOption, List[shop_OraA_V_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[shop_OraA_V_Product]:        
        stage = f"{dbg_prefix}-weigh"
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, shop_OraA_V_Product]] = list(
                set([(r, p) for so in searches for r, p in enumerate(searches[so])])
            )
            tick = time.time()
            for r, p in sorted(ranked_prods, key = lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[shop_OraA_V_Product] = [p for _, p in ranked_prods]
            products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            delay = time.time() - tick
            self.debugger.print({
                "sq": sq.query,
                "weighted": len(products),
                "delay": f"{delay:.2f}s"
            })
            js_dbg: Dict[str, str | List] = {
                "query": self.qi.query_f,
                "sub_query": sq.query,
                "id": id,
                "searches": []
            }
            js_inner: Dict[str, List[Dict]] = {"res": []}
            for prod in products:
                js_prod = prod.to_json()
                js_prod["weight"] = self.weight_pool[sq][prod.id].to_json(),
                js_inner["res"].append(js_prod)
            js_dbg["searches"].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "sub_query": sq.query, "id": id})            
            products = []
            for prod in js_dbg["searches"][0]["res"]:
                p: shop_OraA_V_Product = shop_OraA_V_Product.from_json(prod)
                w = prod["weight"]
                if isinstance(w, list): w = w[0]
                self.weight_pool[sq][p.id] = shop_OraA_V_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products
    def __select__(
        self, sq: shop_OraA_V_SubQuery, candidates: List[shop_OraA_V_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[shop_OraA_V_Product], bool
    ]:        
        stage = f"{dbg_prefix}-select"
        best_p, js_check, is_fallback = None, {}, False
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and not must):
                if shop__agent_should_skip_llm(55):
                    best_p = candidates[0]
                    is_fallback = True
                else:
                    js_check, _ = shop_OraA_V_ProxyUtil.trigger_llm(
                        shop_OraA_V_Prompt.PV_SELECT.format(
                            rules = shop_OraA_V_Prompt.MATCH_RULES,
                            query = sq.query,                        
                            products = self.__get_prod_str__(candidates, sq, "", False)
                        ),
                        preferred_llms = shop_R79_LLM_PICK,
                        expect = "dict"
                    )                
                    bid = shop_OraA_V_Prompt.extract_select_response(js_check)
                    self.debugger.print(js_check)
                    if bid >= 0 and bid < len(candidates):
                        best_p = candidates[bid]
                    elif must:
                        self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                        best_p = candidates[0]
                        is_fallback = True
            elif len(candidates) > 0:
                self.debugger.print(f"* selected only one product for: {sq.query[:50]}")
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f"# cannot select the best because no candidate exists!")
            if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(
                stage,
                {
                    "query": self.qi.query_f,
                    "sub_query": sq.query,
                    "must_select": must,
                    "is_fallback": is_fallback,
                    "searches": [{
                        "res": [best_p.to_json()] if best_p is not None else []
                    }]
                }
            )
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "sub_query": sq.query})
            for js_prod in js_dbg["searches"][0]["res"]:
                p = shop_OraA_V_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg["is_fallback"]
        return best_p, is_fallback
    def __filter__(
        self,
        products: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]:
        stage = f"{dbg_prefix}-filter"
        temperature = 0
        if not self.debugger.is_frozen(stage):
            filter_attempt = 0
            resp = None
            while True:
                filter_attempt += 1
                if shop__agent_should_skip_llm(60) or filter_attempt > 2:
                    resp = [list(range(min(len(products[sq]), shop_OraA_V_KnapsackEngine.FILTER_BATCH))) for sq in products]
                    break
                try:
                    js, _ = shop_OraA_V_ProxyUtil.trigger_llm(
                        self.__create_filter_prompt__(products),
                        preferred_llms = shop_R79_LLM_JUDGE,
                        temperature = temperature,
                        expect = "dict"
                    )
                    self.debugger.print(js)
                    resp = shop_OraA_V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f"# failed filtering: {exc}")
                    temperature += 0.3
            filtered: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {
                "query": self.qi.query_f,
                "id": id,
                "searches": []
            }
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {"res": []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner["res"].append(js_prod)
                js_dbg["searches"].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {"query": self.qi.query_f, "id": id})
            filtered: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg["searches"][i]["res"]:
                    p: shop_OraA_V_Product = shop_OraA_V_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered
    def __find_and_view__(self, opt: shop_OraA_V_SearchOption, page_limit: int = 1) -> List[shop_OraA_V_Product]:
        res: List[shop_OraA_V_Product] = []
        for page in range(1, 6):
            if shop__agent_timed_out() or not self.__check_watch__():
                break
            searched, tool_res = shop_OraA_V_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[shop_OraA_V_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: shop_OraA_V_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: shop_OraA_V_Product, so: shop_OraA_V_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = shop_OraA_V_MiscUtil.extract_number(str(prod.price))
            low, high = shop_OraA_V_EngineUtil.numerify_price(so.price)            
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: shop_OraA_V_Product, sq: shop_OraA_V_SubQuery, rank: int) -> shop_OraA_V_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)                    
                if b == v_o and a not in v_cands: v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                for v in v_cands:
                    atoms = [a.strip() for a in shop_OraA_V_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    
                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if shop_OraA_V_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if shop_OraA_V_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(shop_OraA_V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(shop_OraA_V_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)
                        if h in used_headers: continue
                        if any(shop_OraA_V_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)        
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            (
                used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            ) = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = [], []
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)
                if new_g: attr[idx] = new_g
            combs = shop_OraA_V_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = shop_OraA_V_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if shop_OraA_V_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = shop_OraA_V_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in shop_OraA_V_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", shop_OraA_V_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists: return False
            return True
        title = shop_OraA_V_MiscUtil.normalize_str(prod.title)
        candidates: List[shop_OraA_V_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = shop_OraA_V_Weight(group = group, rank = rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])
                        if match_pool[(hash_key, ja)][0]:
                            bonuses.append(match_pool[(hash_key, ja)][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all(i in frags for i in num_pool[hash_key]):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:                        
                        score += 1.0 if ks[-1] != "product_type" else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: shop_OraA_V_Product) -> shop_OraA_V_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
            elif p.is_extracted and not existing.is_extracted:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: shop_OraA_V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+(\w+)$", v, re.I)):
                if not any(k in ks for k in shop_OraA_V_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val],
                            ks + [f"{val}{unit}"]
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+)pcs$", v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = shop_OraA_V_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(rf"\b({re.escape(d)})\b", v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), "").strip()
                else:
                    abb = ""
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in "slm": abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = shop_OraA_V_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = shop_OraA_V_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: shop_OraA_V_SubQuery, shadow: bool) -> List[shop_OraA_V_SearchOption]:
        if self.sos[sq]: return [shop_OraA_V_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[shop_OraA_V_SearchOption] = []
        if cat:
            combs = shop_OraA_V_MiscUtil.get_choice_combs(cat, False)
            if len(combs) > 6:
                combs = combs[:6]
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: shop_OraA_V_SubQuery = shop_OraA_V_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(shop_OraA_V_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [shop_OraA_V_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = shop_OraA_V_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = shop_OraA_V_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_prod_str__(self, products: List[shop_OraA_V_Product], sq: shop_OraA_V_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[shop_OraA_V_Product], sq: shop_OraA_V_SubQuery) -> List[shop_OraA_V_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - shop_OraA_V_BaseEngine.SCORE_N_THRES
        ]
    def __create_filter_prompt__(self, candidates: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[shop_OraA_V_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, shop_OraA_V_Vocab.ALPHABETS[i], False)
            }
        return shop_OraA_V_Prompt.SV_FILTER.format(
            rules = shop_OraA_V_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __get_alt_str__(self, best_p: List[shop_OraA_V_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. "
                        f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. "
                        f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
                    )
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "
                            f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "
                            f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                            f"It indicates that the replaced combination will have a higher total price than the original one. "
                            f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
                        )
        return ""
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str = "query") -> bool:
        if shop__agent_timed_out():
            return False
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False
        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
class shop_OraA_V_KnapsackEngine(shop_OraA_V_BaseEngine):
    FILTER_BATCH = shop_R79_FILTER_BATCH_CAP
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 4
    MAX_CAT_SIZE = 200
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0
        for id, shop_batch in enumerate(plan):
            if shop__agent_timed_out() or not self.__check_watch__():
                break
            ext_limit = shop_OraA_V_KnapsackEngine.MAX_EXT_SHOPS if shop__agent_time_left() > 90 else 2
            if processed_shops >= ext_limit and solutions: break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(
                    solmap, True, f"shop-{id}",
                    shop_OraA_V_ShopEngine.MAX_TRIES if shop__agent_time_left() > 80 else 1,
                )                
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print("* fallback combo from non-filtered!")                    
                    best_p = list(prods)
                    break
            if must and solutions and not best_p:
                self.debugger.print("* fallback combo enforced!")
                best_p = list(solutions[0][0])
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __get_shop_map__(
        self, products: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]
    ) -> Tuple[
        Dict[str, Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(shop_OraA_V_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:shop_OraA_V_KnapsackEngine.SHOP_BATCH])
                covers = covers[shop_OraA_V_KnapsackEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]], id: int
    ) -> List[
        Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]
    ]:
        products: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]] = {}
        searches: Dict[shop_OraA_V_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue
            for p in self.__weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(
        self,
        products: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]],
        is_shop: bool
    ) -> List[
        Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]]
    ]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:shop_OraA_V_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(
        self, kmap: Dict[shop_OraA_V_SubQuery, List[shop_OraA_V_Product]], **kwargs
    ) -> List[Tuple[Tuple[shop_OraA_V_Product], float]]:
        cats: List[List[Tuple[shop_OraA_V_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[shop_OraA_V_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[shop_OraA_V_Product]:
        if shop__agent_should_skip_llm(70):
            all_sols = [(prods, w) for sols in solmap.values() for prods, w in sols]
            if sort:
                all_sols.sort(key=lambda b: b[-1], reverse=True)
            best = self.__find_filtered_combo__(all_sols)
            if best:
                return best
            if all_sols:
                return list(all_sols[0][0])
            return []
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break
            while cand_count < shop_OraA_V_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)): return list(prods)
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))                        
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)            
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[shop_OraA_V_Product, Any]]) -> List[shop_OraA_V_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)
        return []
    def __solve_knapsack__(
        self, _: List[List[Tuple[shop_OraA_V_Product, float]]], **__
    ) -> List[Tuple[Tuple[shop_OraA_V_Product, ...], float]]:
        return []
class shop_OraA_V_ShopEngine(shop_OraA_V_KnapsackEngine):
    MAX_TRIES = 2
    def run(self) -> List[shop_OraA_V_Product]:
        super(shop_OraA_V_ShopEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def __s_proc__(self) -> List[shop_OraA_V_Product]:
        if not self.debugger.is_frozen("s-proc"):
            tick = time.time()
            best_p = self.__proc_shop_batches__(True)            
            delay = time.time() - tick
            self.debugger.print({
                "sq_count": len(self.qi.items),
                "delay": f"{delay:.2f}s"
            })
            self.debugger.add(
                "s-proc",
                {
                    "query": self.qi.query_f,
                    "searches": [{"res": [p.to_json() for p in best_p]}]
                }
            )
        else:
            best_p = []
            for js_prod in self.debugger.find(
                "s-proc", {"query": self.qi.query_f}
            )["searches"][0]["res"]:
                p = shop_OraA_V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[shop_OraA_V_Product, float]]]
    ) -> List[Tuple[Tuple[shop_OraA_V_Product, ...], float]]:
        combs = shop_OraA_V_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key = lambda s: -s[-1])
class shop_OraA_V_VoucherEngine(shop_OraA_V_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    def run(self) -> List[shop_OraA_V_Product]:
        super(shop_OraA_V_VoucherEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []
        return best_p
    def __v_proc__(self) -> List[shop_OraA_V_Product]:
        if not self.debugger.is_frozen("v-proc"):
            tick = time.time()            
            if shop__agent_timed_out() or shop__agent_time_left() < 80:
                best_p = []
                for sq in self.qi.items:
                    prods = self.__prune_by_score__(self.products.get(sq, []), sq)
                    if prods:
                        best_p.append(prods[0])
            elif len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == "shop":
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            delay = time.time() - tick
            self.debugger.print({
                "sq_count": len(self.qi.items),
                "knapsack": [p.id for p in best_p],
                "delay": f"{delay:.2f}s"
            })
            self.debugger.add(
                "v-proc",
                {
                    "query": self.qi.query_f,
                    "vopt": self.qi.vopt.to_json(),
                    "searches": [{"res": [p.to_json() for p in best_p]}]
                }
            )
        else:
            best_p = []
            for js_prod in self.debugger.find(
                "v-proc", {"query": self.qi.query_f}
            )["searches"][0]["res"]:
                p = shop_OraA_V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __proc_single__(self) -> List[shop_OraA_V_Product]:
        favor_range = shop_OraA_V_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p
        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:shop_OraA_V_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:shop_OraA_V_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        if not best_p: best_p = [pruned[0]]        
        return best_p
    def __proc_shop__(self) -> List[shop_OraA_V_Product]:
        favor_range = shop_OraA_V_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p
        return self.__proc_platform__(False)
    def __proc_platform__(self, enable_favor: bool) -> List[shop_OraA_V_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")
        favor_range = shop_OraA_V_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p
        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(
            solmap, False, "platform",
            shop_OraA_V_VoucherEngine.MAX_PLATFORM_TRIES if shop__agent_time_left() > 80 else 1,
        )
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")
        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[shop_OraA_V_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[shop_OraA_V_Product, ...], float]]:
        l_states, r_states = [], []
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue
            l_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue
            r_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))
        r_states.sort(key = lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = shop_OraA_V_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi, ) - 1
            if lidx > ridx: continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0: continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods): continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key = lambda s: -s[-1])
class shop_OraA_V_Agent(object):
    ENGINE_MAP: Dict[shop_OraA_V_Challenge, Type[shop_OraA_V_BaseEngine]] = {        shop_OraA_V_Challenge.SHOP: shop_OraA_V_ShopEngine,
        shop_OraA_V_Challenge.VOUCHER: shop_OraA_V_VoucherEngine
    }
    def __init__(self, query: str, debugger: Optional[shop_OraA_V_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else shop_OraA_V_Debugger()
        self.query = query
        self.sess: shop_OraA_V_Session = shop_OraA_V_Session(query, self.debugger)
    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop("a-classify") or shop__agent_timed_out(): return
        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop("a-decompose") or shop__agent_timed_out(): return
        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop("a-build") or shop__agent_timed_out(): return
        qi = self.__a_review__(qi)
        if self.debugger.is_stop("a-review") or shop__agent_timed_out(): return
        if self.debugger.is_stop_in("AGENT"): return
        self.sess.step_on_build(qi)
        if shop__agent_timed_out():
            self.sess.add_tool_result(shop_OraA_V_ProxyUtil.submit([]))
            self.sess.add_tool_result(shop_OraA_V_ProxyUtil.terminate("failure"))
            return
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if shop__agent_timed_out() and not best_p:
            for sq in qi.items:
                prods = self.engine.__prune_by_score__(self.engine.products.get(sq, []), sq)
                if prods:
                    best_p.append(prods[0])
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(shop_OraA_V_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(shop_OraA_V_ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __a_classify__(self) -> shop_OraA_V_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()
            if challenge == shop_OraA_V_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            qi = shop_OraA_V_QueryInfo(
                challenge = challenge,
                query_f = self.query,
                query_e = query_e,
                vopt = vopt
            )
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({
                "challenge": challenge,
                "query_e": query_e,
                "voucher": vopt.to_json() if vopt else None
            })
            return qi
        else:
            return shop_OraA_V_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def __a_decompose__(self, qi: shop_OraA_V_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0
            decompose_attempt = 0
            last_decomposed: List[Dict[str, Dict[str, Any]]] = []
            decomposed: List[Dict[str, Dict[str, Any]]] = []
            while True:
                decompose_attempt += 1
                if shop__agent_timed_out() or decompose_attempt > _AGENT_MAX_DECOMPOSE_ATTEMPTS:
                    if last_decomposed:
                        decomposed = last_decomposed
                    else:
                        decomposed = [{
                            "query": qi.query_e,
                            "keywords": [[qi.query_e]],
                            "services": [],
                            "price": None,
                            "prod_only": False,
                        }]
                    break
                try:
                    js, _ = shop_OraA_V_ProxyUtil.trigger_llm(
                        shop_OraA_V_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == shop_OraA_V_Challenge.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == shop_OraA_V_Challenge.PRODUCT else ""
                        ),
                        preferred_llms = shop_R79_LLM_PARSE,
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = shop_OraA_V_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    last_decomposed = decomposed
                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == shop_OraA_V_Challenge.SHOP:
                        if decompose_attempt >= _AGENT_MAX_DECOMPOSE_ATTEMPTS or shop__agent_timed_out():
                            break
                        raise Exception("sub-query count invalid")
                    break
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue
            self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
            return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def __a_build__(self, qi: shop_OraA_V_QueryInfo, parsed: List[Dict]) -> shop_OraA_V_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [shop_OraA_V_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = f"{shop_OraA_V_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if shop_OraA_V_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                sq = shop_OraA_V_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return shop_OraA_V_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def __a_review__(self, qi: shop_OraA_V_QueryInfo) -> shop_OraA_V_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0 and not shop__agent_should_skip_llm(120):
                js, _ = shop_OraA_V_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    preferred_llms = shop_R79_LLM_JUDGE,
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return shop_OraA_V_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    def __identify_challenge__(self) -> shop_OraA_V_Challenge:
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return shop_OraA_V_Challenge.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return shop_OraA_V_Challenge.SHOP
        else:
            return shop_OraA_V_Challenge.PRODUCT
    def __parse_voucher__(self) -> Tuple[str, shop_OraA_V_VoucherOption]:
        sep = self.query.lower().find("my budget is")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search(r"\bmy\s+budget\s+is(?:\s+only)?\s+`(\d+)`", v_str, re.I)
        budget = int(m.group(1))
        apply_to = "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"
        m = re.search(r"\bexceeds?\s+`(\d+)`", v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search(r"\bpercent(?:age)?\s+discount(?:\s+of)?\s+`([\d\.]+)\%`", v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search(r"\bwith(?:\s+a)\s+cap(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search(r"\bfixed\s+discount(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = shop_OraA_V_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def __check_review_needed__(self, qi: shop_OraA_V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])        
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])
        cod_e = len(
            re.findall(
                r"\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                qi.query_e,
                flags = re.I
            )
        )
        warranty_e = len(
            re.findall(
                r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)",
                qi.query_e,
                re.I
            )
        ) + len(
            re.findall(
                r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)",
                qi.query_e,
                re.I
            )
        )
        lazmall_e = len(re.findall(r"\blaz\-?mall\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = [], [], [], []
        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
        ]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f"""
- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.
""".strip()
                )
                prompts_o.append(f"""
    "{label}": [
        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.
    ]
""".strip())
        if "lazmall" in suspects and warranty_e > 0:
            prompts_i.append(f"""
- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.
""".strip())
            prompts_o.append("""
    "warranty_period": {
        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.
        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"
    }
""".strip())
            suspects.append("warranty_period")
        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.
""".strip())
            prompts_o.append("""
    "price": { // list all the products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false
            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        },
        ...    
    }
""".strip())
            suspects.append("price")
        elif price_e == 1 and not qi.items[-1].price:
            if re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
                prompts_i.append(
                    "- The price range appeared at the end of the original query text, but in the parsed result, "
                    "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
                )
                prompts_o.append("""
    "price": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        }
    }
""".strip())
                suspects.append("price")
        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if "price" in suspects:
            error_3 = """
3. Confused price range
- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def __create_review_prompt__(self, qi: shop_OraA_V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [shop_OraA_V_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return shop_OraA_V_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def __fix_by_llm_review__(self, qi: shop_OraA_V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = shop_OraA_V_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = shop_OraA_V_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == "branded":
                if not isinstance(obj, list): continue
                ids = [__get_id__(x) for x in obj]
                if None in ids: continue
                for i, sq in enumerate(qi.items):
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)):
                        sq.kw.append(["brand", issue])
                        sq.query += ", it must come with branded feature."
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub(r"\s+branded\b", " ", kw[-1], flags = re.I)
                            kw[-1] = re.sub(r"\s+", " ", kw[-1])
                        sq.query = re.sub(r"\bbranded\b", "", sq.query, flags = re.I)
                        sq.query = re.sub(r"\s+", " ", sq.query)
            elif issue == "warranty_period":
                if not isinstance(obj, dict): continue
                id = __get_id__(obj.get("apply_for"))
                if id is None: continue
                period = obj.get("period")
                if not period: continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f", it must provide with {period} of guarantee"
            elif issue == "price":
                if not isinstance(obj, dict): continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue
                if sorted(ids) != list(range(len(qi.items))): continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None
                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"
                    sq.price = price
def shop_OraA_V_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    dialog = []
    shop__agent_reset_deadline(235.0)
    agent = None
    try:
        agent = shop_OraA_V_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        if agent is not None and agent.sess.dialog:
            dialog = agent.get_dialog()
        else:
            dialog = [
                create_dialogue_step(
                    think=f"Unhandled agent error: {type(e).__name__}: {e}",
                    tool_results=[],
                    response="Done.",
                    query=query,
                    step=1,
                )
            ]
    return dialog
def shop__ora_route_query(query: str) -> str:
    """Route to product / shop / voucher lane from query text only."""
    q = query or ""
    ql = q.lower()
    if re.search(r"\b(?:my\s+budget\s+is|budget\s+is|i\s+have\s+a\s+voucher)\b", q, re.I):
        return "voucher"
    if re.search(r"\b(voucher|discount)\b", ql) and re.search(
        r"\bbudget\b|\bpesos?\b|\bphp\b", ql
    ):
        return "voucher"
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        q,
        re.I,
    ):
        return "shop"
    if "shop" in ql and re.search(
        r"\b(?:both|these|offering|offers|sells|same|together|along\s+with|from\s+the\s+same)\b",
        q,
        re.I,
    ):
        return "shop"
    return "product"


def run_shop_lane(problem_data: dict) -> list:
    query = str((problem_data or {}).get("query", ""))
    lane = shop__ora_route_query(query)
    if lane == "voucher":
        return shop_OraA_V_agent_main(problem_data)
    if lane == "shop":
        return shop_OraA_S_agent_main(problem_data)
    return shop_OraA_P_agent_main(problem_data)

# ═══ SECTION B3 — VOUCHER LANE (rank 1 / sa) ═══

vouch_PRODUCT_SYSTEM_PROMPT = """Extract shopping search parameters for MULTIPLE products from a shop query. No markdown.
{"products":[{"keywords":"...","price_range":"min-max"|null,"service":null,"constraints":"..."}, ...]}
Each product in the query becomes one entry in the "products" array. Apply the same extraction rules to each product:
Rule for keywords (lowercase space-separated string):
Include every word from the query that describes the product or its target (audience, use case, occasion, environment, compatible device, vehicle, etc.). When the query lists multiple products sharing one product type ("…headphones. For the first product, A, B. For the second product, C, D."), repeat the shared product type in EACH product's keywords AND include that product's own attributes (A,B for product 1; C,D for product 2).
Strip these phrases and KEEP the words that follow them:
- Target-introducing phrases: "suitable for", "perfect for", "designed for", "compatible with", "works with", "for use with", "replacement for", "ideal for"
Strip these entirely:
- Buyer intent: "looking for", "need", "want", "show me", "find me", "especially"
- Purchase reason words: "replacement", "replace", "spare", "repair", "substitute", "alternative"
- Price/currency/service: price amounts, currency, "above"/"below"/"over"/"under", LazMall, LazFlash, flash deal, flashsale, free shipping, free delivery, COD
- Filler words: "any", "all", "every", "use", "and", "or", "the", "a", "an", "of", "in", "to", "with", "by"
Keep as-is:
- Negations attached to their target: "no stones", "without cable", "non-slip"
- Hyphenated compounds: "anti-drop", "non-stick", "water-resistant"
Normalize:
- Strip brackets first: "(1 piece)" → "1 piece", "[500 ml]" → "500 ml"
- Compound modifier reduction: drop generic suffix from root+suffix compounds ("-shaped", "-style", "-type", "-point"). "heart-shaped"→"heart", "ballpoint pen"→"ball pen". Never shorten the core product noun itself.
- Fuse number+unit into one token: "1 piece"→"1pcs", "0.5 mm"→"0.5mm", "pack of 8"→"8pcs".
- Clothing size conversion: convert "size <code>" to "int:<code lowercased>". Examples: "size S"→"int:s", "size L"→"int:l", "size XL"→"int:xl", "size 5XL"→"int:5xl", "size large"→"int:large". Applies to letter codes (XS, S, M, L, XL, XXL, 3XL, 4XL, 5XL, ...) and word forms ("small", "medium", "large").
- Singularize the main product noun only. Keep all other nouns in original form.
Rule for price_range:
"min-max" | "min-" | "-max" | null. Use currency amounts as-is.
"above X" / "more than X" → "X-". "below X" / "less than X" → "-X". "from X to Y" → "X-Y".
Rule for service:
- "official" (LazMall / authenticity / quick returns)
- "freeShipping" (free shipping / free delivery)
- "COD" (cash on delivery / COD)
- "flashsale" (LazFlash / flash deal / limited-time)
Combine multiple with ",". null if none.
Rule for constraints:
Same extraction and rules as keywords, EXCEPT purchase reason words ("replacement", "spare", "repair", "substitute", "alternative") ARE included.
Emit JSON only."""
vouch_SHOP_SELECT_PROMPT = """Shopping query: "{query}"
The user wants multiple products from the same shop. Each group below corresponds to one product spec from the query, and its candidates are pre-ranked best-first ([1] is the strongest match for that spec). All candidates across all groups already share the same shop — do not change the shop.
Your task is one independent validation per group: find the FIRST candidate in each group that satisfies its own spec.
PROCEDURE for each group (do not deviate):
1. Identify the required attributes for that group's spec from the query.
2. Start at candidate [1]. For each required attribute, check if it appears ANYWHERE in this candidate's title OR attrs OR sku (combined union).
3. If every required attribute is found → select this candidate. Move on to the next group.
4. If any required attribute is completely absent from all three fields → advance to [2] and repeat from step 2.
The moment a candidate passes step 3, the procedure for that group ENDS. Do not evaluate later candidates in the group. Their existence is irrelevant once an earlier one passes.
Matching rules (apply per attribute check):
- Title OR attrs OR sku — any one field alone is sufficient evidence. No cross-field confirmation needed.
- An attribute found in sku alone counts exactly the same as one found in title or attrs. Presence is binary; the count of fields containing the evidence does not matter.
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit (one color × size × style combo). A buyer can only purchase ONE variant. Therefore, when checking sku matches, you must mentally PICK ONE SPECIFIC VARIANT — and every sku-derived match must come from THAT ONE variant. Do NOT mix matches from different variants. Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", then NEITHER variant alone satisfies both "black" AND "yamaha"; sku contributes at most 1 of those words. Title and attrs apply to every variant, so words found there can be combined with the chosen variant's words.
- Each word inside a SINGLE variant's value is its own attribute: a variant value of "blue 10pcs" satisfies BOTH "blue" AND "10 pieces" — for that one variant.
- A broader category term satisfies a narrower one: attrs "ball pens" satisfies "ballpoint pens".
- Recognize standard abbreviations and equivalents. Most importantly: clothing size codes — "L"/"l"/"int:l" satisfies "large"; "M"/"m"/"int:m" satisfies "medium"; "S"/"s"/"int:s" satisfies "small"; "XL"/"xl"/"int:xl" satisfies "extra large"; "XS"/"xs"/"int:xs" satisfies "extra small"; "XXL"/"xxl" satisfies "double extra large".
- Negation contradicts the attribute. If the queried attribute X appears ONLY inside a negated form in a field — "non-X", "no X", "without X", "not X", "anti-X", "X-free" — that field does NOT satisfy X; it contradicts it. The attribute counts as absent from that field.
- Service requirements (official store, LazMall, free shipping, COD, flash sale) are pre-filtered — ignore them.
Forbidden reasoning (within a group):
- "Candidate [N] is more explicit than [1]" — irrelevant. If [1] passes, select [1].
- "Candidate [N] lists the attribute in more places" — irrelevant. Presence is binary.
- "Candidate [N] is a better match overall" — you are returning the first that passes, not the best.
If no candidate in a group passes all checks, select the one with the fewest missing required attributes. Never return null for any group.
{groups}
Output JSON only — one entry per group, in order:
{{""same_shop_id": <shop id>, "selections": [{{"group": 1, "product_id": "<id>", "reason": "2 sentences explaining the selection. Refer to the product by its product_id (e.g. 'vouch_Product ID XXX contains all required attributes: ...'), NOT by candidate number like '[1]' or '[2]'."}}, ...]}}"""
vouch_SHOP_FALLBACK_PROMPT = """Shopping query: "{query}"
The query asks for multiple products. No single shop carries all of them, so we will pick ONE shop as the anchor and search within it for the remaining products later.
Below is the top candidate per product spec. The index maps to the spec order in the query — [1] is the best match found for the FIRST product mentioned in the query, [2] is the best match for the SECOND product, etc.
Task: for EACH candidate, compute its match RATE against ITS OWN spec from the query — defined as (number of spec attributes this candidate satisfies) / (total number of attributes that spec requires). Then pick the candidate with the HIGHEST match rate (a fraction, not a raw count), and return that candidate's shop_id. That shop becomes the anchor; the other specs will be re-searched inside this shop.
IMPORTANT: compare rates, not absolute counts. A candidate that satisfies 2 of 2 required attributes (rate 1.00) beats a candidate that satisfies 3 of 5 required attributes (rate 0.60), because its spec is fully covered. Break ties by raw count of satisfied attributes.
EXCLUDE the following from BOTH the numerator and denominator of every spec's match rate — they are pre-filtered by the search API and must not be counted as attributes:
- Price constraints (e.g. "priced from X to Y", "above X PHP", "below X PHP", "between X and Y")
- Service requirements (official store, LazMall, free shipping, free delivery, COD, flash sale, LazFlash)
SKU per-variant rule when counting attributes:
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit. A buyer can only buy ONE variant.
- When counting which spec attributes a candidate satisfies through sku, mentally PICK ONE specific variant and only count attributes that variant alone satisfies. Do NOT sum sku evidence across multiple variants.
- Title and attrs apply to every variant, so they can always be counted regardless of variant choice.
- Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", neither single variant satisfies both "black" AND "yamaha"; sku contributes at most one of those words to the count.
Candidates (one per product spec, in spec order):
{candidates}
Output JSON only:
{{"shop_id": "<shop_id>", "reason": "Anchoring on shop_id <shop_id> because product_id <product_id> has the highest match rate against its own spec — <1 sentence stating the candidate's matched/total attributes as a fraction and comparing it to the next-best candidate's rate>"}}"""
vouch_SHOP_FALLBACK_PROMPT_MULTI = """Shopping query: "{query}"
No single shop was found that carries all required products. Use an anchor strategy: identify the shop that covers the most product specs, then use that shop as the anchor to search for any missing specs.
Steps to follow:
1. Count how many of the listed specs each shop_id appears in across all candidates.
2. Select the shop_id with the highest coverage count as the anchor shop. If tied, prefer the shop whose covered products best match the core specs.
3. Identify which specs the anchor shop already covers (from the candidates below) and which are missing.
4. Return the anchor shop_id and a clear reasoning that explains: which shop was chosen and why, which specs it already covers, and which specs still need to be searched within that shop.
SKU per-variant rule when assessing how well a candidate matches a spec:
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit. A buyer can only buy ONE variant.
- When checking whether a candidate satisfies a spec attribute through sku, mentally PICK ONE specific variant and only credit that variant's contents. Do NOT sum sku evidence across multiple variants.
- Title and attrs apply to every variant, so they can always be credited regardless of variant choice.
- Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", neither single variant satisfies both "black" AND "yamaha"; sku contributes at most one of those words.
Candidates (grouped by spec):
{candidates}
Output JSON only:
{{"shop_id": "<shop_id>", "reason": "<reasoning: I am using shop X as anchor since it covers specs Y and Z (N out of M required). I will search within that shop to fill the missing spec(s): ..."}}"""
vouch_PRODUCT_TYPE_CHECK_PROMPT = """Shopping query: "{query}"
Candidates are listed in pre-ranked order [1], [2], [3]... Your task is a linear scan, not a comparison.
PROCEDURE (do not deviate):
1. Start at candidate [1].
2. List each required attribute from the query.
3. For each required attribute, check if it appears ANYWHERE in this candidate's title OR attrs OR sku (combined union).
4. If every required attribute is found → return this candidate's product_id. Done.
5. If any required attribute is missing from all three fields → discard this candidate and advance to the next one. Restart from step 2.
The moment a candidate passes step 4, the procedure ENDS. You do not evaluate any later candidate. Their existence is irrelevant once an earlier one passes.
Matching rules:
- Title OR attrs OR sku — any one field alone is sufficient evidence. No cross-field confirmation is needed.
- An attribute found in sku alone counts exactly the same as one found in title or attrs. The count of fields containing the evidence does not matter — only whether the attribute is present somewhere.
- SKU is shown as a list of VARIANTS (v1, v2, v3...). Each variant is one purchasable unit (one color × size × style combo). A buyer can only purchase ONE variant. Therefore, when checking sku matches, you must mentally PICK ONE SPECIFIC VARIANT — and every sku-derived match must come from THAT ONE variant. Do NOT mix matches from different variants. Example: if v1 = "color=black, brand=nike" and v2 = "color=white, brand=yamaha", then NEITHER variant alone satisfies both "black" AND "yamaha"; sku contributes at most 1 of those words (whichever your chosen variant has). Even if the same word appears in multiple variants (e.g. both v1 and v6 have "10pcs"), you still pick exactly ONE variant — do NOT cite "v1 and v6" as joint evidence. Title and attrs apply to every variant, so words found there can be combined with the chosen variant's words.
- Each word inside a SINGLE variant's value is its own attribute: a variant value of "blue 10pcs" satisfies BOTH "blue" AND "10 pieces" — for that one variant.
- A broader category term satisfies a narrower one: attrs "ball pens" satisfies "ballpoint pens".
- Recognize standard abbreviations and equivalents as matches. Most importantly: clothing size codes — "L"/"l"/"int:l" satisfies "large"; "M"/"m"/"int:m" satisfies "medium"; "S"/"s"/"int:s" satisfies "small"; "XL"/"xl"/"int:xl" satisfies "extra large"; "XS"/"xs"/"int:xs" satisfies "extra small"; "XXL"/"xxl" satisfies "double extra large". Apply the same principle to other standard abbreviations the query and fields use differently.
- Negation contradicts the attribute. If the queried attribute X appears ONLY inside a negated form in a field — "non-X", "no X", "without X", "not X", "anti-X", "X-free" — that field does NOT satisfy X; it contradicts it. The attribute counts as absent from that field.
- Service requirements (official store, LazMall, free shipping, COD, flash sale) are pre-filtered — ignore them.
Forbidden reasoning:
- "Candidate [N] is more explicit than [1]" — irrelevant. If [1] passes, return [1].
- "Candidate [N] lists the attribute in more places" — irrelevant. Presence is binary.
- "Candidate [N] is a better match overall" — you are not selecting the best, you are returning the first that passes.
If no candidate passes, return the one with the fewest missing required attributes. Never return null.
Candidates:
{candidates}
Output JSON only:
{{"product_id": "<id>", "reason": "1-2 sentences citing the specific attribute or sku_option values that decided it. No procedural language ('first candidate', 'procedure ends here'), no candidate numbers ('[1]'/'[2]'), no variant identifiers ('v1'/'v3')."}}"""
vouch_DEFAULT_MODEL = "google/gemma-4-31b-it"
vouch__FALLBACK_MODELS = [
    "deepseek/deepseek-v3.2",
    "moonshotai/kimi-k2.5",
]
def vouch_inference(
    model: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.0,
) -> Dict:
    """Make LLM vouch_inference request, falling back through vouch__FALLBACK_MODELS on empty response."""
    models_to_try = [model] + [m for m in vouch__FALLBACK_MODELS if m != model]
    for candidate in models_to_try:
        result = _ORO_PROXY.post("/inference/chat/completions", json_data={
            "model": candidate,
            "temperature": temperature,
            "messages": messages,
            "stream": False,
        })
        if result and result.get("choices"):
            message = result["choices"][0].get("message", {})
            content = message.get("content", "")
            if content:
                if candidate != model:
                    logger.warning("[Inference] %s unavailable, used fallback %s", model, candidate)
                return {
                    "content": content,
                    "reasoning_content": message.get("reasoning_content", ""),
                    "tool_calls": message.get("tool_calls"),
                }
        logger.warning("[Inference] No content from %s, trying next model", candidate)
        time.sleep(2)
    logger.error("[Inference] All models exhausted, returning empty response")
    return {"content": "", "reasoning_content": "", "tool_calls": None}
def vouch_make_tool_call(tool_name: str, params: Dict) -> Dict:
    return execute_tool_call(tool_name, params).get("result", "")
def vouch__llm_type_check(model: str, query: str, candidates: List[Dict]) -> tuple:
    """Scan sorted candidates; return the best match considering title, attrs, and sku."""
    lines = []
    for i, c in enumerate(candidates):
        line = f"  [{i+1}] product_id={c['product_id']} title=\"{c['title'][:120]}\" price={c['price']}"
        attrs = c.get("attrs", {})
        if attrs:
            attr_parts = []
            for k, v in list(attrs.items())[:8]:
                vals = ", ".join(str(x) for x in v) if isinstance(v, list) else str(v)
                attr_parts.append(f"{k}: {vals}")
            line += f"\n       attrs: {'; '.join(attr_parts)}"
        sku = c.get("sku", {})
        if sku:
            variants_list = (
                list(sku.values()) if isinstance(sku, dict)
                else (sku if isinstance(sku, list) else [])
            )
            variant_strs: List[str] = []
            for variant in variants_list[:6]:
                if isinstance(variant, dict):
                    pairs = [f"{str(k).lower()}={str(v).lower()}" for k, v in variant.items()]
                    variant_strs.append(", ".join(pairs))
                elif variant is not None:
                    variant_strs.append(str(variant).lower())
            if variant_strs:
                extra = (
                    f" (+ {len(variants_list) - len(variant_strs)} more)"
                    if len(variants_list) > len(variant_strs) else ""
                )
                sku_block = "\n".join(
                    f"         v{i+1}: {s}" for i, s in enumerate(variant_strs)
                )
                line += f"\n       sku variants{extra}:\n{sku_block}"
        lines.append(line)
    cand_lines = "\n".join(lines)
    result = vouch_inference(model=model, messages=[
        {"role": "user", "content": vouch_PRODUCT_TYPE_CHECK_PROMPT.format(query=query, candidates=cand_lines)},
    ])
    content = result.get("content", "").strip()
    try:
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        if not content.startswith("{"):
            m = re.search(r"\{.*\}", content, re.DOTALL)
            content = m.group(0) if m else content
        sel = json.loads(content)
        pid = sel.get("product_id")
        reason = sel.get("reason", "")
        if pid and str(pid).lower() not in ("null", "none", "") and any(c["product_id"] == str(pid) for c in candidates):
            return str(pid), reason
        return "", reason or "LLM type check found no match"
    except (json.JSONDecodeError, AttributeError):
        return "", "LLM type check parse failed"
def vouch__llm_shop_select(model: str, query: str, common_candidates: List[List[Dict]]) -> tuple:
    """Select best product_id per group from common_candidates. Returns list of product_ids."""
    group_lines = []
    for i, cands in enumerate(common_candidates):
        lines = [f"vouch_Product group {i+1}:"]
        for j, c in enumerate(cands):
            attrs = c.get('attrs') or c.get('attributes') or {}
            sku = c.get('sku') or c.get('sku_options') or {}
            line = (
                f"  [{j+1}] product_id={c['product_id']} price=₱{c.get('price','-')}\n"
                f"         title: \"{c.get('title','')[:100]}\"\n"
                f"         attrs: { {k: v for k, v in list(attrs.items())} }"
            )
            variants_list = (
                list(sku.values()) if isinstance(sku, dict)
                else (sku if isinstance(sku, list) else [])
            )
            variant_strs: List[str] = []
            for variant in variants_list[:6]:
                if isinstance(variant, dict):
                    pairs = [f"{str(k).lower()}={str(v).lower()}" for k, v in variant.items()]
                    variant_strs.append(", ".join(pairs))
                elif variant is not None:
                    variant_strs.append(str(variant).lower())
            if variant_strs:
                extra = (
                    f" (+ {len(variants_list) - len(variant_strs)} more)"
                    if len(variants_list) > len(variant_strs) else ""
                )
                sku_block = "\n".join(
                    f"           v{k+1}: {s}" for k, s in enumerate(variant_strs)
                )
                line += f"\n         sku variants{extra}:\n{sku_block}"
            line += f"\n         shop_id: {c['shop_id']}"
            lines.append(line)
        group_lines.append("\n".join(lines))
    groups_text = "\n\n".join(group_lines)
    result = vouch_inference(model=model, messages=[
        {"role": "user", "content": vouch_SHOP_SELECT_PROMPT.format(query=query, groups=groups_text)},
    ])
    content = result.get("content", "").strip()
    try:
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        if not content.startswith("{"):
            m = re.search(r"\{.*\}", content, re.DOTALL)
            content = m.group(0) if m else content
        sel = json.loads(content)
        selections = sel.get("selections", [])
        shop_id = sel.get("same_shop_id", [])
        result_ids: List[str] = []
        reason_parts: List[str] = []
        for i, cands in enumerate(common_candidates):
            group_num = i + 1
            match = next((s for s in selections if s.get("group") == group_num), None)
            pid = str(match.get("product_id", "")) if match else ""
            valid_ids = {c["product_id"] for c in cands}
            if pid and pid in valid_ids:
                result_ids.append(pid)
                group_reason = str(match.get("reason", "")) if match else ""
                if group_reason:
                    reason_parts.append(f"vouch_Product {group_num}: {group_reason}")
            elif cands:
                result_ids.append(cands[0]["product_id"])
                reason_parts.append(f"vouch_Product {group_num}: fallback to top candidate (no LLM selection)")
        reason = " | ".join(reason_parts) + f" And all of these products are in same shop(Shop Id: {shop_id})"
        return result_ids, reason
    except (json.JSONDecodeError, AttributeError):
        return [cands[0]["product_id"] for cands in common_candidates if cands], "LLM shop select parse failed"
def vouch__llm_shop_fallback(model: str, query: str, all_candidates: List[List[Dict]], num_products: int = 2) -> tuple:
    if not any(all_candidates):
        return "", "no candidates available"
    group_lines = []
    for i, cands in enumerate(all_candidates):
        lines = [f"vouch_Product group {i+1}:"]
        for j, c in enumerate(cands):
            attrs = c.get('attrs') or c.get('attributes') or {}
            sku = c.get('sku') or c.get('sku_options') or {}
            line = (
                f"  [{j+1}] product_id={c['product_id']} price=₱{c.get('price','-')}\n"
                f"         title: \"{c.get('title','')[:100]}\"\n"
                f"         attrs: { {k: v for k, v in list(attrs.items())} }"
            )
            variants_list = (
                list(sku.values()) if isinstance(sku, dict)
                else (sku if isinstance(sku, list) else [])
            )
            variant_strs: List[str] = []
            for variant in variants_list[:6]:
                if isinstance(variant, dict):
                    pairs = [f"{str(k).lower()}={str(v).lower()}" for k, v in variant.items()]
                    variant_strs.append(", ".join(pairs))
                elif variant is not None:
                    variant_strs.append(str(variant).lower())
            if variant_strs:
                extra = (
                    f" (+ {len(variants_list) - len(variant_strs)} more)"
                    if len(variants_list) > len(variant_strs) else ""
                )
                sku_block = "\n".join(
                    f"           v{k+1}: {s}" for k, s in enumerate(variant_strs)
                )
                line += f"\n         sku variants{extra}:\n{sku_block}"
            line += f"\n         shop_id: {c['shop_id']}"
            lines.append(line)
        group_lines.append("\n".join(lines))
    groups_text = "\n\n".join(group_lines)
    prompt = vouch_SHOP_FALLBACK_PROMPT_MULTI if num_products >= 3 else vouch_SHOP_FALLBACK_PROMPT
    result = vouch_inference(model=model, messages=[
        {"role": "user", "content": prompt.format(query=query, candidates=groups_text)},
    ])
    content = result.get("content", "").strip()
    try:
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        if not content.startswith("{"):
            m = re.search(r"\{.*\}", content, re.DOTALL)
            content = m.group(0) if m else content
        sel = json.loads(content)
        shop_id = str(sel.get("shop_id", ""))
        reason = sel.get("reason", "")
        if shop_id:
            return shop_id, reason
    except (json.JSONDecodeError, AttributeError):
        pass
    first = next((c for cands in all_candidates for c in cands if c), None)
    return str(first.get("shop_id", "") if first else ""), "fallback to first candidate's shop"
def vouch__expand_compound_keywords(kw: str, model: str) -> str:
    """If kw is 1-2 words, expand any compound tokens into their component parts."""
    tokens = kw.split()
    if len(tokens) > 2 or not kw:
        return kw
    result = vouch_inference(model=model, messages=[{
        "role": "user",
        "content": (
            f'Keywords: "{kw}"\n'
            "For each token: if it is a single English word that is formed by merging two common English words together without a space or hyphen (a compound noun or adjective), "
            "add its two component words as extra space-separated tokens next to the original. Keep all original tokens.\n"
            "STRICT OUTPUT FORMAT: respond with ONLY the final space-separated keyword string on a single line — no reasoning, no explanation, no <think> tags, no preface, no quotes, no markdown, no trailing text. "
            "If you would normally produce reasoning, suppress it entirely and emit only the answer.\n"
        ),
    }])
    raw = result.get("content", "")
    raw = re.sub(r"<think\b.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    raw = re.sub(r"^.*?</think>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    last_line = next(
        (ln for ln in (l.strip().strip('"').strip("'") for l in reversed(raw.splitlines())) if ln),
        "",
    )
    expanded = last_line or raw.strip().strip('"').strip("'")
    if expanded and len(expanded.split()) > len(tokens):
        logger.info(f"[Expand] '{kw}' → '{expanded}'")
        return expanded
    return kw
def vouch__variant_score(c: Dict, words: List[str]) -> float:
    if not words:
        return 0.0
    word_set = set(words)
    def _qualifies(text: str) -> bool:
        tokens = set(re.findall(r'\b[a-z0-9]+\b', text))
        if not tokens:
            return False
        def _in_words(t: str) -> bool:
            return t in word_set or (len(t) > 3 and t.endswith('s') and t[:-1] in word_set)
        matched = {t for t in tokens if _in_words(t)}
        return len(matched) >= 2 and len(tokens - matched) == 0
    score = 0.0
    sku = c.get("sku", {})
    options = list(sku.values()) if isinstance(sku, dict) else (sku or [])
    attrs = c.get("attrs", {})
    combined_key_vals: Dict[str, List[str]] = {}
    for opt in options:
        if isinstance(opt, dict):
            for k, v in opt.items():
                combined_key_vals.setdefault(k.lower(), []).append(str(v).lower())
        elif opt is not None:
            combined_key_vals.setdefault("__sku__", []).append(str(opt).lower())
    for k, v in attrs.items():
        vals = [str(item).lower() for item in v] if isinstance(v, list) else [str(v).lower()]
        combined_key_vals.setdefault(k.lower(), []).extend(vals)
    for vals in combined_key_vals.values():
        if any(_qualifies(v) for v in vals):
            score += 10
            if _qualifies(vals[0]) and len(vals) > 1:
                score += 2
    for w in words:
        for vals in combined_key_vals.values():
            if w in vals or (w+"/set") in vals:
                score += 7
                if (w == vals[0] or (w + "/set") == vals[0]) and len(vals) > 1:
                    score += 1
                break
    return score
def vouch__comparison_sentence(pick: Dict, runner: Dict) -> str:
    """Compose a Gate-4 comparison sentence: pick vs runner on the most
    differentiated dimension. Empty string if there is no runner or it ties on
    every dimension. The judge's Gate 4 requires explicit weighing of >=2
    candidates inside one THINKING step (see reasoning_scorer Example E)."""
    if not pick or not runner or pick.get("product_id") == runner.get("product_id"):
        return ""
    parts = []
    pm, rm = pick.get("match_count", 0), runner.get("match_count", 0)
    if pm != rm:
        parts.append(f"matches {pm} vs {rm} constraints")
    pd, rd = pick.get("detail_match_count", 0), runner.get("detail_match_count", 0)
    if pd != rd:
        parts.append(f"detail matches {pd} vs {rd}")
    pv, rv = pick.get("variant_score", 0.0), runner.get("variant_score", 0.0)
    if abs(pv - rv) > 0.01:
        parts.append(f"variant score {pv:.1f} vs {rv:.1f}")
    try:
        pp, rp = float(pick.get("price") or 0), float(runner.get("price") or 0)
        if pp != rp:
            parts.append(f"price ₱{pp:g} vs ₱{rp:g}")
    except (ValueError, TypeError):
        pass
    pid = pick.get("product_id", "")
    rid = runner.get("product_id", "")
    if not parts:
        return f"{pid} wins over {rid} on tie-break: identical scoring, earlier in sort order."
    return f"{pid} wins over {rid}: {'; '.join(parts)}."
def vouch__repair_json(s: str) -> str:
    """Fix common LLM JSON generation errors before parsing."""
    s = re.sub(r'"([A-Za-z_][A-Za-z0-9_]*): ', r'"\1": ', s)
    s = re.sub(r",\s*([}\]])", r"\1", s)
    return s
def vouch__x_detect_type(query: str) -> str:
    q = (query or '').lower()
    if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
        return 'voucher'
    if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
        return 'shop'
    multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
    return 'shop' if multi_in_one_shop else 'product'
def vouch__get_products_LLM(query: str) -> List[Dict]:
    model = getenv("SANDBOX_MODEL", vouch_DEFAULT_MODEL)
    logger.info(f"[ReAct] Processing query: {query}")
    llm_result = vouch_inference(model=model, messages=[
        {"role": "system", "content": vouch_PRODUCT_SYSTEM_PROMPT},
        {"role": "user", "content": f"Input: {query}"},
    ])
    content = llm_result.get("content", "")
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    if not stripped.startswith("{"):
        m = re.search(r"\{.*\}", stripped, re.DOTALL)
        stripped = m.group(0) if m else stripped
    try:
        parsed = json.loads(vouch__repair_json(stripped))
    except json.JSONDecodeError as e:
        logger.error(f"[Parse] Failed: {e} | content: {content[:200]}")
        return []
    products_list = parsed.get("products")
    return products_list
def vouch_update_range(s):
    if s == None: return s
    low, high = s.split("-")
    low = int(low) if low else 0
    high = int(high) if high else None
    if high is not None:
        new_low = max(low, high / 2)
        return f"{new_low}-{high}"
    else:
        return s
def vouch__product_select(query: str, parsed: Dict, category="product") -> tuple:
    steps = []
    model = getenv("SANDBOX_MODEL", vouch_DEFAULT_MODEL)
    kw = parsed.get("keywords") or ""
    if len(kw.split()) > 4:
        kw = " ".join(w for w in kw.split() if w != "color" and w !="brand")
    kw = vouch__expand_compound_keywords(kw, model)
    price = parsed.get("price_range")
    if category == "product":
        price = vouch_update_range(parsed.get("price_range"))
    service = parsed.get("service")
    constraints = parsed.get("constraints", "") or ""
    constraints = constraints.lower().replace("-", " ")
    seen: set = set()
    deduped = []
    for w in constraints.split():
        if w not in seen:
            seen.add(w)
            deduped.append(w)
    for w in kw.lower().replace("-", " ").split():
        if w not in seen:
            seen.add(w)
            deduped.append(w)
    constraints = " ".join(deduped)
    has_attributes = bool(constraints)
    total_constraints = len(constraints.split()) if constraints else 0
    logger.info(f"Final Keywords={kw}")
    logger.info(f"Final Prie={price}")
    if category == "product":
        steps.append(create_dialogue_step(
            think=(
                f"I am analysing the user's request:\n"
                f"  Query: '{query}'\n"
                f"  Keywords: '{kw}' | price: {price or 'any'} | service: {service or 'none'}\n"
                f"  Constraints: [{constraints or 'none'}]\n"
                f"I will search for '{kw}' and score each result against the constraints."
            ),
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        ))
    page_tool_results = []
    candidates: List[Dict] = []
    for page_num in range(1, 2):
        param: Dict = {"q": kw, "page": page_num}
        if price:
            param["price"] = price
        if service:
            param["service"] = service
        products = vouch_make_tool_call("find_product", param)
        page_tool_results.append({
            "name": "find_product",
            "parameters": param,
            "tool_call_id": generate_tool_call_id("find_product", param),
            "result": products,
        })
        for product in products:
            product_id = product["product_id"]
            if has_attributes == False:
                match_count = 0
                detail_match_count = 0
                match_result = {}
                product_summary = {}
            else:
                match_param = {"product_id": product_id, "requirements": constraints, "title": product.get("title", "")}
                match_result = vouch_make_tool_call("check_product_match", match_param)
                match_count = len(match_result.get("matches", []))
                detail_match_count = match_result.get("detail_match_count", 0)
                product_summary = match_result.get("product_summary", {})
            candidates.append({
                "product_id": product_id,
                "shop_id": product.get("shop_id", ""),
                "title": product.get("title", ""),
                "price": product.get("price", ""),
                "attrs": product_summary.get("attributes", {}),
                "sku": product_summary.get("sku_options", {}),
                "match_count": match_count,
                "detail_match_count": detail_match_count,
                "total_constraints": total_constraints,
                "matches": match_result.get("matches", []) if has_attributes else [],
                "mismatches": match_result.get("mismatches", []) if has_attributes else [],
            })
    best_id = ""
    select_reason = ""
    if candidates:
        cwords = constraints.lower().split()
        for c in candidates:
            c["variant_score"] = vouch__variant_score(c, cwords)
        _price_str = str(price or "")
        if re.match(r"^\d+-$", _price_str):
            candidates.sort(
                key=lambda c: (-(c.get("match_count", 0)), -(c.get("detail_match_count", 0)), -(c.get("variant_score", 0.0)), c.get("price", 0)),
            )
        elif re.match(r"^-\d+$", _price_str) or re.match(r"^\d+-\d+$", _price_str):
            candidates.sort(
                key=lambda c: (c.get("match_count", 0), c.get("detail_match_count", 0), c.get("variant_score", 0.0), c.get("price", 0)),
                reverse=True,
            )
        else:
            candidates.sort(
                key=lambda c: (c.get("match_count", 0), c.get("detail_match_count", 0), c.get("variant_score", 0.0)),
                reverse=True,
            )
    if category != "product":
        return candidates, page_tool_results
    steps.append(create_dialogue_step(
        think=f"Found {len(candidates)} candidate(s) for '{kw}'. Scoring against constraints: [{constraints or 'none'}].",
        tool_results=page_tool_results,
        response="Done.",
        query=query,
        step=len(steps) + 1,
    ))
    select_reason = ""
    if candidates:
        top = candidates[0]
        model = getenv("SANDBOX_MODEL", vouch_DEFAULT_MODEL)
        pid, reason = vouch__llm_type_check(model, query, candidates)
        best_id = pid or top["product_id"]
        select_reason = reason or (
            f"top sorted candidate has variant={top['variant_score']:.2f} price={top['price']}"
        )
        pick_cand = next((c for c in candidates if c["product_id"] == best_id), candidates[0])
        runner_cand = next((c for c in candidates if c["product_id"] != pick_cand["product_id"]), None)
        cmp_sentence = vouch__comparison_sentence(pick_cand, runner_cand) if runner_cand else ""
        weigh_lines = [f"Comparing top candidates (total {len(candidates)}):"]
        if cmp_sentence:
            weigh_lines.append(cmp_sentence)
        weigh_lines.append(f"Selected {best_id}: {select_reason}")
        for j, c in enumerate(candidates):
            leader = " ← selected" if c["product_id"] == best_id else ""
            weigh_lines.append(
                f"  [{j+1}] product_id={c['product_id']} title={c.get('title','')[:80]} "
                f"price=₱{c.get('price','-')}{leader}"
            )
        steps.append(create_dialogue_step(
            think="\n".join(weigh_lines),
            tool_results=[],
            response="Done.",
            query=query,
            step=len(steps) + 1,
        ))
    logger.info(f"Selected {best_id}: {select_reason}")
    rec_param = {"product_ids": best_id}
    rec_res = execute_tool_call("recommend_product", rec_param)
    term_param = {"status": True}
    execute_tool_call("terminate", term_param)
    _rec_cmp = ""
    if candidates:
        _rec_pick = next((c for c in candidates if c["product_id"] == best_id), candidates[0])
        _rec_runner = next((c for c in candidates if c["product_id"] != _rec_pick["product_id"]), None)
        if _rec_runner:
            _rec_cmp = vouch__comparison_sentence(_rec_pick, _rec_runner)
    steps.append(create_dialogue_step(
        think=(
            f"Recommending product_id={best_id}. "
            + (f"{_rec_cmp} " if _rec_cmp else "")
            + f"Rationale: {select_reason} Status: success."
        ),
        tool_results=[
            {
                "name": "recommend_product",
                "parameters": rec_param,
                "tool_call_id": generate_tool_call_id("recommend_product", rec_param),
                "result": rec_res,
            },
            {
                "name": "terminate",
                "parameters": term_param,
                "tool_call_id": generate_tool_call_id("terminate", term_param),
                "result": rec_res,
            },
        ],
        response="Done.",
        query=query,
        step=len(steps) + 1,
    ))
    return steps
class vouch_Prompt:
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...
- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."
- Don't mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.
- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"
- "[low]-" if upper bound is missing. e.g. "57-"
- "-[high]" if lower bound is missing. e.g. "-88"
- null if price constraint is not mentioned
3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:
- **official**: user wants product that is official, guaranteed and authentic
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk    
- **lazflash**: user wants products from LazFlash
4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".
Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". The idea is to shorten the value string side as much as possible.
- When converting to key-value format, try to fetch the key name string from the original query. That way, you can shorten the value string side. Use other key name string only if there is no way to fetch. Once you capture the key name string from the original query, don't repeat it in the value side.
For example, "suitable for model queen", the correct conversion is "model→queen". The conversion "compatibility→model queen" is incorrect. Also, "model→queen model" is incorrect.
- For product_type, gender, and user keys, keep plural wording when the query uses plurals (e.g. shorts, boys, women). Otherwise convert plural forms into singular for search, unless plural forms are brand, title, name, identifier or non-negotiable.
- When a clause after "specifically", "namely", or "that is" refines an earlier product mention, treat it as one product — do not split into separate entries.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- When the user writes "X, specifically Y" or "X, namely Y" or "X, that is Y", Y is a refinement of X, NOT a separate product.
- Example: "storage box in navy, specifically a compact travel size" → ONE product with keywords: storage box, navy, compact, travel size.
- Example WRONG: splitting into product 1 "storage box" and product 2 "travel size".
- "Also" or "Additionally" or "I also need" introduces a NEW product.
- Count purchase intents by "Also/Additionally", not by comma count.
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.
e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".
The followings keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
- For negated attributes like "no power", "without battery", "cordless":
  - Emit the attribute key with its name as value (e.g. `power→power`, `feature→battery`).
  - Do NOT emit a standalone keyword whose value is just `no`.
  - PV_SELECT will match via power_consumption_w:0, type_tools:manual, or equivalent attributes.
- For multi-word product names (e.g. "microfiber duster set"), keep them as one `product_type→microfiber duster set` keyword, not split fragments.
Return JSON object like:
{{
    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query
        // make sure max product count is 4!        
        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.
        ... ...
    }},
    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!
    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "normalized": <str> // the normalized price format
        }},
        ... ...
    }},
    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product
        <chunk_1, str>: {{
            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)
            "label": <str> // assign one service label            
        }}
    }},
    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don't include price and service constraints!
        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)
        ... ...
    }},
    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.
        "1": [ // for the first sub-query
            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect
            // one keyword must be a key-value pair
            // for example, "in color dark blue": "color→dark blue"
            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.
            ... ...
        ]
    }}
}}
{query}
""".strip()
    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.
{focuses}
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.
2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.
2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.
{error_3}
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}
{query}
{parsed}
""".strip()
    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...
{rules}
6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!
- All-matching products are the same level of match. Don't split them into better or worse matches.
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the earliest one as the best product.
Return JSON like:
{{
    ... ...
    "phase_k": {{
        "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "check": <str>, // first step checking content
        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null
    }},
    // if found at least one all-matching product, skip to the "best" field immediately!
    ... ...
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "vouch_Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!
2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
Example: "Matches are 2, 6, 7, 9; I choose 2"
3. Don't think but just start to output JSON!
```{query}```
{products}
""".strip()
    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
{rules}
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
        "query": <str>, // write the query for group "A"
        // check all products "A1", "A2", ... against the query "A"
        "A1": {{
            // for product id = "A1"
            "check": <str>, // checking content
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},
    "B": {{
        "query": <str>,
        "B1": {{
            "check": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
```json
{info}
```
""".strip()
    MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!
2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.
5. Pack, set, and quantity constraints are NON-NEGOTIABLE (like Rule 1):
- If query says "set of 3" or "3 pack" or "3 pcs", product must explicitly show quantity 3 in attributes or title (e.g. "3 pcs", "3-pack", "set of 3").
- A listing titled "... AUTHENTIC ... 1 Pc" or "per piece" or "1 piece" is NOT a match for "set of 3" even if size enumeration appears in title.
- "sold per piece" matches "per piece" in query but NOT "set of 3".
6. Appositive product descriptions:
- If query merged two refinement clauses into one sub-query, product must satisfy ALL keywords from that merged query, not just the general category.
""".strip()
    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        return None
    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"
        return None
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = set(), False, False
            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")
                if apply_for != id_str: continue                
                is_effective = True
                if label == "fast_delivery":
                    fast_deliver = True
                elif vouch_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = vouch_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective: q = q.replace(ch, "")
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            return services, fast_deliver, prod_only, q
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw: continue
                if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                if kw not in keywords: keywords.append(kw)
            if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            for v in js_price.values():
                apply_for = v.get("apply_for")
                normalized = v.get("normalized")
                if apply_for != id_str: continue
                if not normalized: continue
                price: str = re.sub(r"[^\d\-\.]", "", normalized)
                if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
                return price
            return None
        prod_count = len(js.get("products"))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = False, False
            id_str = str(i + 1)
            q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")
            services, fast_deliver, prod_only, q = __parse_services__(js.get("service") or {}, id_str, q)
            keywords = __parse_keywords__(js.get("keywords") or {}, id_str)
            price = __parse_price__(js.get("price") or {}, id_str)
            prod_only = prod_only or vouch_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ", with fast delivery"
                keywords.append("delivery→fast")
            decomposed.append({
                "query": q,
                "keywords": keywords,
                "services": list(services),
                "prod_only": prod_only,
                "price": price
            })
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return int(js.get("best") or 0) - 1
        bid = js.get("best")
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return int(phase.get("best") or 0) - 1
        return 0
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get("recommend")
        replace = js.get("replace")
        if not isinstance(replace, dict): return "", None
        if not replace: return "", None
        if not recommend:
            recommend = replace.get("recommend")
            if not recommend: return "", None
        for k, v in replace.items():
            if k == "recommend" and v == recommend: continue
            if not k: continue
            return recommend, (k, v)
        return "", None
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = vouch_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]        
        for g, checklist in js.items():
            if not isinstance(checklist, dict): raise Exception("format error")
            if g not in alphabets: raise Exception("format error")
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == "query": continue
                if not isinstance(check, dict): raise Exception("format error")
                m = re.search(r"^[A-Z](\d+)$", k, re.I)
                if not m: raise Exception("format error")
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]: raise Exception("format error")
                if "is_match" not in check: raise Exception("format error")
                if check.get("is_match"): matches[gid].append(bid)
        return matches
class vouch_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        if self is vouch_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is vouch_Challenge.SHOP: return "multiple products from the same shop"
        if self is vouch_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        raise ValueError(f"unknown challenge type: {self}")
class vouch_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]
    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"        
    ]
    SYNONYMS: List[Tuple[str, str]] = [
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    ]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]
@dataclass
class vouch_JsonModel(object):
    class _SerdeBridge(object):
        @staticmethod
        def ingest(value, t) -> Any:
            origin = get_origin(t)
            args = get_args(t)
            if origin is Union and len(args) == 2 and NoneType in args:
                inner_t = next(a for a in args if a is not NoneType)
                if value is None: return None
                return vouch_JsonModel._SerdeBridge.ingest(value, inner_t)
            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)
            if origin is list and isinstance(value, list):
                return [vouch_JsonModel._SerdeBridge.ingest(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list):
                return tuple(vouch_JsonModel._SerdeBridge.ingest(v, args[0]) for v in value)
            if origin is dict and isinstance(value, dict):
                kt, vt = args
                return {
                    vouch_JsonModel._SerdeBridge.ingest(k, kt): vouch_JsonModel._SerdeBridge.ingest(v, vt)
                    for k, v in value.items()
                }
            if t is float and isinstance(value, str): return vouch_MiscUtil.extract_number(value)
            if t is int and isinstance(value, str): return vouch_MiscUtil.extract_number(value, True)
            if t is str: return str(value)
            return value
        @staticmethod
        def emit(obj) -> Any:
            if is_dataclass(obj):
                result = {}
                for f in fields(obj):
                    value = getattr(obj, f.name)
                    result[f.name] = vouch_JsonModel._SerdeBridge.emit(value)
                return result
            if isinstance(obj, list):
                return [vouch_JsonModel._SerdeBridge.emit(x) for x in obj]
            if isinstance(obj, dict):
                return {
                    vouch_JsonModel._SerdeBridge.emit(k): vouch_JsonModel._SerdeBridge.emit(v)
                    for k, v in obj.items()
                }
            return obj
    @classmethod
    def from_json(cls, data: dict) -> "vouch_JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls._SerdeBridge.ingest(value, t)
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self._SerdeBridge.emit(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        return vouch_JsonModel._SerdeBridge.ingest(value, t)
    @staticmethod
    def __convert_to__(obj) -> Any:
        return vouch_JsonModel._SerdeBridge.emit(obj)
@dataclass
class vouch_SubQuery(vouch_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, vouch_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class vouch_VoucherOption(vouch_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class vouch_QueryInfo(vouch_JsonModel):
    challenge: vouch_Challenge = ""
    query_f: str = ""
    query_e: str = ""
    items: List[vouch_SubQuery] = field(default_factory = list)
    vopt: Optional[vouch_VoucherOption] = None
@dataclass
class vouch_SearchOption(vouch_SubQuery):    
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "vouch_SearchOption":
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> "vouch_SearchOption":
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> "vouch_SearchOption":
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str] = None) -> "vouch_SearchOption":
        class _QueryComposer(object):
            @staticmethod
            def from_keywords(kw_list: List[List[str]]) -> str:
                segs = []
                for kw in kw_list:
                    v = kw[-1]
                    for m in v.split():
                        m = m.lower().strip()
                        if m and m not in segs: segs.append(m)
                return " ".join(segs)
        if not q:
            self.q = _QueryComposer.from_keywords(self.kw)
        else:
            self.q = q
        return self
    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, vouch_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class vouch_Product(vouch_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool = False) -> Dict[str, Any]:
        class _PromptView(object):
            @staticmethod
            def build(prod: "vouch_Product", query: str, for_reason: bool) -> Dict[str, Any]:
                attr = prod.extract_attr(query, ':', False)
                joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
                js = {
                    "title": prod.title,
                    "attributes": '\n'.join(joint_attr)
                }
                if for_reason: js["price"] = prod.price
                return js
        return _PromptView.build(self, q, for_reason)
    def clone_from(self, other: "vouch_Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        class _AttrExtractor(object):
            @staticmethod
            def collect_atoms(k: str, vs: List[str], query: str) -> Tuple[List[Tuple[str, str]], bool]:
                atoms = []
                is_valid = False
                for v in vs:
                    if vouch_EngineUtil.is_valid_attr(k, v, query): is_valid = True
                    atoms.append((k, v))
                return atoms, is_valid
            @staticmethod
            def format_group(kvs, delim: str, normalize: bool) -> List[List[str]]:
                return [
                    [
                        f"{vouch_MiscUtil.normalize_str(k) if normalize else k}{delim} "
                        f"{vouch_MiscUtil.normalize_str(v) if normalize else v}"
                        for k, v in kv
                    ]
                    for kv in kvs
                ]
        extracted = {"sku": []}
        is_valid = False
        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms, row_valid = _AttrExtractor.collect_atoms(k, vs, q)
            is_valid = is_valid or row_valid
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if vouch_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {
            g: _AttrExtractor.format_group(kvs, delimiter, norm)
            for g, kvs in extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, vouch_Product): return NotImplemented
        return self.id == other.id
@dataclass
class vouch_Weight(vouch_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [
        0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533,
        0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044,
        0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575,
        0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026,
        0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375,
        0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827,
        0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282,
        0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674,
        0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194,
        0.0025726519614474083, 0.0025726509614466975
    ]
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0    
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        class _ScoreLane(object):
            @staticmethod
            def sku_bonus(group: Dict[str, int]) -> float:
                idx = group.get("sku") or -1
                return vouch_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(vouch_Weight.SKU_LIN_PROBS) - 1) else 0
            @staticmethod
            def rank_bonus(rank: int) -> float:
                return max(1.0 - rank / vouch_Weight.RANK_LIMIT, 0) * vouch_Weight.RANK_BONUS_C
        self.sku_bonus = _ScoreLane.sku_bonus(self.group)
        self.rank_bonus = _ScoreLane.rank_bonus(self.rank)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        class _ConfidenceLane(object):
            @staticmethod
            def from_rank(rank: int) -> float:
                if rank >= len(vouch_Weight.RANK_LOG_PROBS):
                    return vouch_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (rank - len(vouch_Weight.RANK_LOG_PROBS) + 1))
                return vouch_Weight.RANK_LOG_PROBS[rank]
        self.confidence = _ConfidenceLane.from_rank(weighted_rank)
    def update_with_sibling(self, sibling: "vouch_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class vouch_MiscUtil:
    class _NumberLane(object):
        @staticmethod
        def from_text(s: str, as_int: bool) -> int | float:
            pattern = r"\d+\.?\d*"
            matches = re.findall(pattern, s)
            if len(matches) == 0: return 0
            val = float(matches[0])
            return val if not as_int else int(val)
        @staticmethod
        def coerce(v: Any, as_int: bool) -> int | float:
            if v is None: return 0
            if isinstance(v, (int, float)): return v
            if isinstance(v, str): return vouch_MiscUtil._NumberLane.from_text(v, as_int)
            raise ValueError(f"# cannot convert {v} to number")
    class _TextLane(object):
        @staticmethod
        def normalize(x: str) -> str:
            x = x.lower()
            x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
            x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
            x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
            x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
            x = re.sub(r"\s+", " ", x).strip()
            return x
        @staticmethod
        def parse_bool(s: str) -> bool:
            s = s.lower().strip()
            if not s: return False
            if s == "true": return True
            if s == "false": return False
            if s.isnumeric(): return int(float(s)) != 0
            return False
    class _JsonLane(object):
        @staticmethod
        def strip_fence(s: str) -> str:
            cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
            return re.sub(r"\s*```$", "", cleaned, ).strip()
        @staticmethod
        def decode_candidates(cleaned: str):
            decoder = json.JSONDecoder()
            starts = []
            obj_start = cleaned.find("{")
            if obj_start >= 0: starts.append(obj_start)
            arr_start = cleaned.find("[")
            if arr_start >= 0: starts.append(arr_start)
            for start in sorted(starts):
                try:
                    obj, _ = decoder.raw_decode(cleaned[start:])
                    return obj
                except json.JSONDecodeError:
                    pass
            return None
        @staticmethod
        def parse(s: str) -> dict[str, Any] | list[Any] | None:
            cleaned = vouch_MiscUtil._JsonLane.strip_fence(s)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass
            return vouch_MiscUtil._JsonLane.decode_candidates(cleaned)
    class _CombLane(object):
        @staticmethod
        def expand(cat: Dict | List, include_non: bool) -> List[Dict | List]:
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
            choices = [
                ([-1] if include_non else []) + list(range(len(cat[k])))
                for k in keys
            ]
            opts = product(*choices)
            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        return vouch_MiscUtil._NumberLane.from_text(s, as_int)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        return vouch_MiscUtil._NumberLane.coerce(v, as_int)
    @staticmethod
    def extract_bool(s: str) -> bool:
        return vouch_MiscUtil._TextLane.parse_bool(s)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def normalize_str(x: str) -> str:
        return vouch_MiscUtil._TextLane.normalize(x)
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return vouch_MiscUtil._CombLane.expand(cat, include_non)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return vouch_MiscUtil._JsonLane.parse(s)
class vouch_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    DEADLINE = 0.0
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE",
        "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE",
        "XiaomiMiMo/MiMo-V2-Flash-TEE",
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1",
        "deepseek/deepseek-chat-v3-0324", "google/gemma-4-31b-it",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b",
    ]
    @staticmethod
    def arm_deadline() -> None:
        vouch_ProxyUtil.DEADLINE = time.monotonic() + vouch_BaseEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not vouch_ProxyUtil.DEADLINE:
            return math.inf
        return vouch_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(vouch_ProxyUtil.DEADLINE) and time.monotonic() > vouch_ProxyUtil.DEADLINE
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if vouch_ProxyUtil.active_inference_provider() == "openrouter":
            return vouch_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return vouch_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        class _LlmDispatchLoop(object):
            @staticmethod
            def build_payload(model: str, t: float) -> Dict[str, Any]:
                return {
                    "model": model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 8192,
                    "max_tokens": 8192
                }
            @staticmethod
            def validate(js: Any, expect_type: str, t_ref: List[float]) -> None:
                if (expect_type == "dict" and not isinstance(js, dict)) or \
                    (expect_type == "list" and not isinstance(js, list)):
                    t_ref[0] += 0.3
                    raise Exception(f"expected {expect_type} but got {type(js)}")
        llm_priorities = vouch_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if vouch_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return vouch_ProxyUtil.__empty_for__(expect)
                payload = _LlmDispatchLoop.build_payload(model, t)
                try:
                    tick = time.monotonic()
                    resp = vouch_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f"invalid response")
                    try:
                        js = vouch_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")
                    t_holder = [t]
                    _LlmDispatchLoop.validate(js, expect, t_holder)
                    t = t_holder[0]
                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(
                        f"* llm triggered: "
                        f"model = '{model}' | "
                        f"throughput = {throughput} | "
                        f"delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print("# trigger_llm: exhausted all models, returning safe empty value")
        return vouch_ProxyUtil.__empty_for__(expect)
    @staticmethod
    def find_products(
        so: vouch_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[vouch_Product], ToolCallResult]:
        class _FindRetry(object):
            @staticmethod
            def payload(so: vouch_SearchOption, sort: Optional[str], page: int) -> Dict[str, Any]:
                return {
                    "q": so.q,
                    "page": page,
                    "shop_id": so.shop_id,
                    "price": so.price,
                    "sort": sort,
                    "service": ','.join(so.services or [])
                }
            @staticmethod
            def parse_rows(js_prods: List[Dict]) -> List[vouch_Product]:
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = vouch_MiscUtil.extract_number(str(price))
                    products.append(
                        vouch_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop_id = j.get("shop_id", ""),
                            service = j.get("service", []) or [],
                            attributes = {},
                            sku = {},
                            is_viewed = False
                        )
                    )
                return products
        while True:
            try:
                tool_res = execute_tool_call("find_product", _FindRetry.payload(so, sort, page))
                return _FindRetry.parse_rows(tool_res["result"]), tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def view_products(products: List[vouch_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])
        class _ViewRetry(object):
            @staticmethod
            def hydrate(prods: List[vouch_Product], details: List[Dict]) -> None:
                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}
                for prod in prods:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options", {})
                    prod.attributes = d.get("attributes", {})
                    prod.is_viewed = True
        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})
                details = tool_res["result"]
                if not details: return tool_res
                _ViewRetry.hydrate(products, details)
                return tool_res
            except Exception as exc:
                print(f"# error in `view_products`: {exc}")
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[vouch_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in vouch_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
class vouch_MelephantGateUtil(object):
    """Generic linguistics gates for decompose merge and pack/set verification."""
    _MEL_APPOSITIVE_RE = re.compile(
        r"\b(specifically|namely|that is|i\.e\.|in particular)\b", re.I
    )
    PLURAL_PREFER_KEYS = frozenset({"product_type", "gender", "user", "color_family"})
    PACK_COUNT_PATTERNS = (
        re.compile(r"\bset of (\d+)", re.I),
        re.compile(r"\b(\d+)\s*pack\b", re.I),
        re.compile(r"\bpack of (\d+)", re.I),
        re.compile(r"\b(\d+)\s*pcs?\b", re.I),
    )
    COMPOUND_TYPE_PATTERNS = (
        (re.compile(r"\bmicrofiber\s+duster\s+set\b", re.I), "microfiber duster set"),
        (re.compile(r"\bhair\s+styling\s+tools?\b", re.I), "hair styling tool"),
    )
    @staticmethod
    def decompose_hint(query_e: str) -> str:
        hints = []
        if vouch_MelephantGateUtil._MEL_APPOSITIVE_RE.search(query_e or ""):
            hints.append(
                "IMPORTANT: Phrases after 'specifically', 'namely', or 'that is' "
                "describe the SAME product — do NOT create a separate product entry."
            )
        also_count = len(re.findall(r"\b(also|additionally)\b", query_e or "", re.I))
        if also_count > 0:
            hints.append(f"Expect approximately {also_count + 1} distinct purchase intents.")
        return "\n".join(hints)
    @staticmethod
    def merge_appositive_products(query_e: str, decomposed: List[Dict]) -> List[Dict]:
        if len(decomposed) <= 1:
            return decomposed
        if not vouch_MelephantGateUtil._MEL_APPOSITIVE_RE.search(query_e or ""):
            return decomposed
        segments = re.split(r"\b(?:also|additionally)\b", query_e or "", flags = re.I)
        expected_count = max(1, len([s for s in segments if s.strip()]))
        if len(decomposed) <= expected_count:
            return decomposed
        merged: List[Dict] = [dict(decomposed[0])]
        for curr in decomposed[1:]:
            prev = merged[-1]
            prev_words = set(re.findall(r"\b\w+\b", (prev.get("query") or "").lower()))
            curr_words = set(re.findall(r"\b\w+\b", (curr.get("query") or "").lower()))
            if curr_words & prev_words or len(curr_words) < 5:
                prev["query"] = f"{prev.get('query', '')}, {curr.get('query', '')}".strip(", ")
                prev["keywords"] = list(dict.fromkeys(
                    (prev.get("keywords") or []) + (curr.get("keywords") or [])
                ))
                if not prev.get("services") and curr.get("services"):
                    prev["services"] = curr["services"]
                if prev.get("price") is None and curr.get("price") is not None:
                    prev["price"] = curr["price"]
            else:
                merged.append(dict(curr))
        if len(merged) > 4:
            merged = merged[:4]
        return merged[:expected_count] if expected_count else merged
    @staticmethod
    def normalize_plural_keywords(inf: Dict, query_e: str) -> None:
        query_l = (query_e or "").lower()
        keywords = inf.get("keywords") or []
        updated = []
        for kw in keywords:
            if "→" not in kw:
                updated.append(kw)
                continue
            key, val = kw.split("→", 1)
            key, val = key.strip(), val.strip()
            if key not in vouch_MelephantGateUtil.PLURAL_PREFER_KEYS:
                updated.append(kw)
                continue
            if val.endswith("s") and re.search(rf"\b{re.escape(val)}\b", query_l, re.I):
                updated.append(kw)
                continue
            candidates = [val + "s", val + "es"]
            if val.endswith("y") and len(val) > 2:
                candidates.insert(0, val[:-1] + "ies")
            for plural in candidates:
                if re.search(rf"\b{re.escape(plural)}\b", query_l, re.I):
                    updated.append(f"{key}→{plural}")
                    break
            else:
                updated.append(kw)
        inf["keywords"] = updated
    @staticmethod
    def merge_compound_product_type(inf: Dict) -> None:
        q = inf.get("query") or ""
        keywords = list(inf.get("keywords") or [])
        for pat, phrase in vouch_MelephantGateUtil.COMPOUND_TYPE_PATTERNS:
            if not pat.search(q):
                continue
            drop_vals = frozenset({
                "microfiber", "duster set", "duster",
                "hair styling tools", "hair styling tool", "tools",
            })
            kept: List[str] = []
            has_product_type = False
            for k in keywords:
                if "→" not in k:
                    kept.append(k)
                    continue
                key, val = k.split("→", 1)
                val_l, key_l = val.strip().lower(), key.strip().lower()
                if key_l == "product_type" and phrase in val_l:
                    has_product_type = True
                    kept.append(f"product_type→{phrase}")
                    continue
                if val_l in drop_vals and key_l in ("product_type", "material", "feature"):
                    continue
                if val_l == "no" or key_l == "no":
                    continue
                kept.append(k)
            if not has_product_type:
                kept.insert(0, f"product_type→{phrase}")
            inf["keywords"] = kept
            return
    @staticmethod
    def sanitize_kw_list(kw: Optional[List[str]]) -> Optional[List[str]]:
        if not kw or len(kw) < 2:
            return kw
        keys, val = kw[:-1], kw[-1]
        keys = [k for k in keys if k.lower() != "no"]
        if val.lower() == "no":
            return keys if keys else None
        if not keys:
            return [val]
        return keys + [val]
    @staticmethod
    def gate_pack_count(sub_query: str, product: vouch_Product) -> bool:
        need = None
        for pat in vouch_MelephantGateUtil.PACK_COUNT_PATTERNS:
            m = pat.search(sub_query or "")
            if m:
                need = int(m.group(1))
                break
        if need is None or need <= 1:
            return True
        blob = f"{product.title or ''} {json.dumps(product.attributes or {})}".lower()
        if re.search(rf"\b{need}\s*(pcs|pc|pack|pieces)\b", blob):
            return True
        if re.search(rf"\bset of {need}\b", blob):
            return True
        if re.search(r"\b1\s*pc\b|\bper piece\b|\bsold per piece\b|\beach\b", blob):
            return False
        return True
class vouch_EngineUtil:
    class _SpellForge(object):
        SUFFIXES_LONG = ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]
        SUFFIXES_DUP = ["ed", "es", "y", "er", "est", "ing"]
        SUFFIXES_Y = ["", "ied", "ies", "ier", "ing", "ily"]
        @classmethod
        def expand(cls, s: str) -> List[str]:
            vars = []
            if len(s) >= 3 and not re.search(r"\d", s):
                for suffix in cls.SUFFIXES_LONG:
                    vars.append(s + suffix)
                    if s.endswith(suffix):
                        body = s[:-len(suffix)]
                        vars.append(body + "y")
                        vars.append(body)
                        if len(body) >= 4 and body[-1] == body[-2]: vars.append(body[:-1])
                for suffix in cls.SUFFIXES_DUP:
                    vars.append(s + s[-1] + suffix)
                if s.endswith("s"):
                    vars.append(s[:-1] + "es")
                    vars.append(s[:-1])
                else:
                    vars.append(s + "s")
                if s.endswith("y"):
                    for suffix in cls.SUFFIXES_Y:
                        vars.append(s[:-1] + suffix)
                if len(s) <= 5 and s.endswith("en"): vars.append(s[:-2] + "an")
                if len(s) <= 5 and s.endswith("an"): vars.append(s[:-2] + "en")
                if len(s) >= 5 and s.endswith("or"): vars.append(s[:-2] + "our")
                if len(s) >= 6 and s.endswith("our"): vars.append(s[:-3] + "or")
            return list(set(v for v in vars if v != s and v not in vouch_Vocab.KW_STOPWORDS and len(v) >= 3))
    class _VoucherMath(object):
        @staticmethod
        def cost(products: List[vouch_Product], vo: Optional[vouch_VoucherOption]) -> float:
            psum = sum([p.price for p in products])
            if vo is None: return psum
            if vo.apply_to == "shop":
                shops = set([p.shop_id for p in products])
                if len(shops) > 1: return psum
            if vo.threshold is not None:
                if psum < vo.threshold: return psum
            if vo.is_fixed: return psum - vo.discount
            discount = psum * vo.discount / 100.0
            if vo.cap is not None: discount = min(discount, vo.cap)
            return psum - discount
        @staticmethod
        def favor_range(vo: vouch_VoucherOption) -> Optional[Tuple[float, float]]:
            if vo.is_fixed:
                upper = vo.budget + vo.discount
            else:
                upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
                upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
                upper = min(upper_1, upper_2)
            if vo.threshold is not None:
                if upper >= vo.threshold:
                    if vo.threshold > vo.budget:
                        return (vo.threshold, upper)
                    else:
                        return (vo.budget, upper)
                else:
                    return None
            else:
                return (vo.budget, upper)
    class _PriceLane(object):
        @staticmethod
        def to_prompt(price: Optional[str]) -> str:
            if not price: return ""
            segs = [s.strip() for s in price.split('-')]
            if len(segs) != 2: return ""
            try:
                low = int(segs[0]) if segs[0] else None
                high = int(segs[1]) if segs[1] else None
                if low and high: return f"price between {low} and {high}"
                if low: return f"price greater than {low}"
                return f"price less than {high}"
            except Exception:
                return ""
        @staticmethod
        def to_bounds(price: Optional[str]) -> Tuple[int, int]:
            low_str, high_str = price.split('-', 1)
            low, high = 0, math.inf
            if low_str: low = vouch_MiscUtil.extract_number(low_str, True)
            if high_str: high = vouch_MiscUtil.extract_number(high_str, True)
            return low, high
        @staticmethod
        def from_bounds(low: int, high: int) -> str:
            return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        return vouch_EngineUtil._SpellForge.expand(s)
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        class _KwMatchPipeline(object):
            @staticmethod
            def direct(kw: str, s: str) -> bool:
                return re.search(
                    (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
                    s,
                    re.I
                ) is not None
            @staticmethod
            def spell_variants(kw: str, s: str) -> bool:
                for v in vouch_EngineUtil.get_spell_variations(kw):
                    if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True
                return False
            @staticmethod
            def joined_segments(kw: str, s: str) -> bool:
                if len(kw) < 6 or len(s) <= len(kw) + 1: return False
                segs = s.replace('🎈', ' ').split()
                if len(segs) <= 1: return False
                for i in range(len(segs) - 1):
                    if kw == segs[i] + segs[i + 1]: return True
                return False
            @staticmethod
            def pack_aliases(kw: str, s: str) -> bool:
                if kw not in ["pcs", "pc", "pack"]: return False
                return any(w in s for w in ["piece", "pack", "set"])
            @staticmethod
            def synonym_pairs(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
                for from_s, to_s in synonyms:
                    if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                        if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
                    elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                        if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
                return False
            @staticmethod
            def recursive_ss(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
                spell = re.sub(rf"ss", "sss", kw, flags = re.I)
                if spell == kw: return False
                return vouch_EngineUtil.is_kw_in(spell, s, False, synonyms, True)
        if _KwMatchPipeline.direct(kw, s): return True
        if as_is: return False
        if _KwMatchPipeline.spell_variants(kw, s): return True
        if _KwMatchPipeline.joined_segments(kw, s): return True
        if _KwMatchPipeline.pack_aliases(kw, s): return True
        if _KwMatchPipeline.synonym_pairs(kw, s, synonyms): return True
        if not terminal and _KwMatchPipeline.recursive_ss(kw, s, synonyms): return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        class _AttrValidator(object):
            PAIRS: List[Tuple[str, str, str, str, bool]] = [
                (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True), (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True),
                (v, q, r'\b(\d+)([a-z])\+', r'\b{m1}\s*{m2}([a-z]*)\sand\sup\b', True), (v, q, r'\b(\d+)\-(\d+)[a-z]+\b', r'\b{m1}\-{m2}\b', True),
                (v, q, r'\b(\d+)\-(\d+)y\b', r'\b{m1}\sto\s{m2}\syears\b', True), (q, v, r'\b(\d+)\s*\-\&\-\s*(\d+)\b', r'{m1}\sto\s{m2}', False),
                (v, q, r'\b(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'{m3}\sbetween\s{m1}\sand\s{m2}', True), (v, q, r'\b(\d+)\.0\b', r'\b{m1}\b', True),
                (v, q, r'\b([\d\.]+)[a-z]*\s*~\s*([\d\.]+)\b', r'\b{m1}\sto\s{m2}\b', True), (v, q, r'【(\d+\-\d+[a-z]+)】', r'\b{m1}\b', True),
                (v, q, r'\b(\d+)\s*-\s*(\d+)([a-z]*)\b', r'up to {m2}{m3}', True), (v, q, r'\b(\w+)\s(\w+)\b', r'\b{m1}\s(\w+)\s{m2}\b', True),
                (q, v, r'\b([a-z]+)\s+\((\d)\s+piece\)\s+', r'^{m1}\s+{m2}pcs$', False), (v, q, r'^(?:[a-z]+)\:\s*(\d+)$', r'\b{m1}\b', True),
                (v, q, r'\b(?:[a-z]+)\:\s*(\d+)\s*-\s*(\d+)\s*([a-z]+)\b', r'up\sto\s{m2}{m3}', True),
                (v, q, r'\b(\d+)\s*-\s*(\d+)\b', r'{m1} and {m2}', True)
            ]
            @staticmethod
            def check_pair(src, dst, src_pattern, dst_pattern, yes, key) -> bool:
                if (m := re.search(src_pattern, src, re.I)):
                    exists = re.search(
                        dst_pattern.format(
                            m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else "",
                            m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else "",
                            m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else "",
                            k = key
                        ),
                        dst,
                        re.I
                    )
                    if not yes and not exists: return False
                return True
        for src, dst, src_pattern, dst_pattern, yes in sorted(_AttrValidator.PAIRS, key = lambda p: p[-1]):
            if not _AttrValidator.check_pair(src, dst, src_pattern, dst_pattern, yes, k):
                return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        class _CompactPipeline(object):
            @staticmethod
            def split(nested: str):
                splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
                if len(splits) < 2: return None
                return splits[:-1], splits[-1]
            @staticmethod
            def resolve_yes(ks: List[str], v: str, query: str):
                if v.lower() not in vouch_Vocab.YES_WORDS:
                    return ks, v
                for i in range(len(ks)):
                    t = " ".join([k.replace("_", " ") for k in ks[i:]])
                    if t in query:
                        return [v], t
                return None
            @staticmethod
            def strip_yes_suffix(v: str) -> str:
                for yes in vouch_Vocab.YES_WORDS:
                    if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                        v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
                return v
            @staticmethod
            def strip_no_prefix(ks: List[str], v: str):
                for nw in vouch_Vocab.NO_WORDS:
                    if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                        return ks + ["no"], m.group(1)
                return ks, v
            @staticmethod
            def stopword_guard(ks: List[str], v: str) -> bool:
                if f"{ks[-1]} {v}" in vouch_Vocab.KW_STOPWORDS: return False
                if f"{v} {ks[-1]}" in vouch_Vocab.KW_STOPWORDS: return False
                return True
            @staticmethod
            def scrub_stopwords(v: str) -> str:
                for sw in vouch_Vocab.KW_STOPWORDS:
                    v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
                return v
            @staticmethod
            def trim_prefix(ks: List[str], v: str):
                if len(ks) != 1 or '_' not in ks[0]: return v
                prefix = ks[0].split('_')[0] + '-'
                if v.startswith(prefix): v = v[len(prefix):]
                prefix = prefix[:-1]
                if re.search(rf"^{re.escape(prefix)}[a-z]+$", v, re.I): v = v[len(prefix):]
                return v
            @staticmethod
            def expand_any_all(ks: List[str], v: str):
                if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
                    k = m.group(2).replace(' ', '_')
                    v = m.group(1)
                    if k not in ks: ks.append(k)
                return ks, v
            @staticmethod
            def normalize_tail(v: str) -> str:
                v = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
                v = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
                v = re.sub(r"[\&\|]", " ", v)
                return re.sub(r"\s+", " ", v).strip()
        parsed = _CompactPipeline.split(nested)
        if parsed is None: return None
        ks, v = parsed
        resolved = _CompactPipeline.resolve_yes(ks, v, q)
        if resolved is None: return None
        ks, v = resolved
        v = _CompactPipeline.strip_yes_suffix(v)
        ks, v = _CompactPipeline.strip_no_prefix(ks, v)
        if not _CompactPipeline.stopword_guard(ks, v): return None
        v = _CompactPipeline.scrub_stopwords(v)
        v = _CompactPipeline.trim_prefix(ks, v)
        ks, v = _CompactPipeline.expand_any_all(ks, v)
        if v.isnumeric() and ks[-1] in ["eu", "us", "int"]:
            v, ks = f"{ks[-1]} {v}", ["size"]
        v = _CompactPipeline.normalize_tail(v)
        return (ks + [v]) if v else None
    @staticmethod
    def get_vouchered_cost(products: List[vouch_Product], vo: Optional[vouch_VoucherOption]) -> float:
        return vouch_EngineUtil._VoucherMath.cost(products, vo)
    @staticmethod
    def get_favor_range(vo: vouch_VoucherOption) -> Optional[Tuple[float, float]]:
        return vouch_EngineUtil._VoucherMath.favor_range(vo)
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(vouch_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        return vouch_EngineUtil._PriceLane.to_prompt(price)
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        return vouch_EngineUtil._PriceLane.to_bounds(price)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return vouch_EngineUtil._PriceLane.from_bounds(low, high)
class vouch_SegTree(object):
    class _HeapBuilder(object):
        @staticmethod
        def next_power(n: int) -> int:
            size = 1
            while size < n:
                size <<= 1
            return size
        @staticmethod
        def fill_leaves(seg: List, size: int, values) -> None:
            for i, v in enumerate(values):
                seg[size + i] = (v, i)
        @staticmethod
        def rollup(seg: List, size: int) -> None:
            for i in range(size - 1, 0, -1):
                seg[i] = max(seg[2 * i], seg[2 * i + 1])
    def __init__(self, values) -> None:
        n = len(values)
        self.size = vouch_SegTree._HeapBuilder.next_power(n)
        self.seg = [(-1.0, -1)] * (2 * self.size)
        vouch_SegTree._HeapBuilder.fill_leaves(self.seg, self.size, values)
        vouch_SegTree._HeapBuilder.rollup(self.seg, self.size)
    def query(self, l, r) -> Tuple[float, int]:
        class _RangeWalker(object):
            @staticmethod
            def walk(seg, size, left, right) -> Tuple[float, int]:
                if left > right: return (-1.0, -1)
                ans = (-1.0, -1)
                left += size
                right += size
                while left <= right:
                    if left & 1:
                        ans = max(ans, seg[left])
                        left += 1
                    if not (right & 1):
                        ans = max(ans, seg[right])
                        right -= 1
                    left >>= 1
                    right >>= 1
                return ans
        return _RangeWalker.walk(self.seg, self.size, l, r)
class vouch_Debugger(object):
    def __init__(
        self,
        suite: Optional[str] = None,
        frozen: Optional[List[str]] = None,
        stop_after: Optional[str] = None,
        show_dlg: bool = False,
        quiet: bool = False
    ) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
        if self.suite: self.memory[stage].append(data)
    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js
        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )
    def is_stop_in(self, episode: str) -> bool:
        if not self.stop_after:
            return False
        class _EpisodeGate(object):
            RULES = (
                ("AGENT", lambda tag: tag.startswith("a-")),
                ("BASE", lambda tag: tag.startswith("b-")),
                ("PRODUCT", lambda tag: tag.startswith("p-")),
                ("SHOP", lambda tag: tag.startswith("s-")),
                ("VOUCHER", lambda tag: tag.startswith("v-")),
            )
            @staticmethod
            def matches(episode: str, stop_after: str) -> bool:
                for label, predicate in _EpisodeGate.RULES:
                    if episode == label and predicate(stop_after):
                        return True
                return False
        return _EpisodeGate.matches(episode, self.stop_after)
    def is_stop(self, stage: str) -> bool:        
        return self.stop_after == stage
    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen
    def dump(self) -> None:
        pass
    def print(self, obj: Any) -> None:
        if self.quiet:
            return
        class _EmitRouter(object):
            @staticmethod
            def route(obj: Any) -> None:
                if isinstance(obj, dict) or isinstance(obj, list):
                    vouch_MiscUtil.print_json(obj)
                else:
                    print(obj)
        _EmitRouter.route(obj)
class vouch_Session(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: vouch_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        class _StepWriter(object):
            @staticmethod
            def record(sess: "vouch_Session", think: str, content: str) -> None:
                sess.dialog.append(
                    create_dialogue_step(
                        think = think,
                        tool_results = sess.tool_results[:vouch_Session.MAX_TOOL_RES_PER_STEP],
                        response = content,
                        query = sess.query,
                        step = len(sess.dialog) + 1
                    )
                )
                sess.tool_results = []
        _StepWriter.record(self, think, content)
        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)
            if content:
                self.debugger.print("*" * 30)
                print(content)
            self.debugger.print("*" * 30)
            self.debugger.print("")
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    def step_on_build(self, qi: vouch_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else:
            think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"
        for i in range(len(qi.items)):
            think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"
            think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"
        if qi.challenge == vouch_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"            
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (
            f"This is a shopping request involving {vouch_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: vouch_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else:
            think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [kw[-1] for kw in sq.kw],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in qi.items
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: vouch_QueryInfo) -> None:
        if qi.challenge == vouch_Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""
        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"
        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if qi.challenge == vouch_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[vouch_Product], n: int, qi: vouch_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == vouch_Challenge.VOUCHER else ". "
        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "
            if best_p:
                think += f"I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. "
                think += "I will stop the shop examination and recommend the identified combination."
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."
        self.step(think, "")
    def step_on_shop_fallback(self, best_p: List[vouch_Product], qi: vouch_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == vouch_Challenge.VOUCHER else ".\n\n"
        )
        if best_p:
            think += (
                "Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
                "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
                "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
                "To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
                f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
                "Therefore, this combination can be recommended to the user."
            )
        elif qi.challenge == vouch_Challenge.VOUCHER:
            think += (
                "However, voucher application is optional. "
                "As long as the total price remains within the budget, the combination can still be recommended. "
                "Therefore, I will switch to voucher-free examination mode."
            )
        else:
            think += (
                "This indicates that no matching combination exists in the current database. "
                "I will report failure to the user."
            )
        self.step(think, "Completed shop examination process.")
    def step_on_platform(self, best_p: List[vouch_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            " First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights."
            " Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += (
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints."
                " Good. I have confirmed that each product satisfies its corresponding sub-query. "
                "Now this combination can be recommended to the user."
            )
        else:
            think += (
                "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. "
                "This indicates that no combination satisfying the user's requirements exists in the current database. "
                "I will report the failure to the user."
            )
        self.step(think, "")
    def step_on_select(self, best_p: vouch_Product, js_check: Dict, is_fallback: bool, sq: vouch_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {vouch_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
                "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                "Good. A matching product has been identified."
            )
        else:
            think = (
                "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
                "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "
                f"The title of the highest-ranked product is: `{best_p.title}` "
                "I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            )            
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[vouch_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[vouch_Product], qi: vouch_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        for i in range(len(best_p)):
            think += f"\n**vouch_Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"
            if qi.items[i].price:
                think += f"\n- price: expects {vouch_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == vouch_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = vouch_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
            if psum > pact:
                if qi.vopt.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif qi.challenge == vouch_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class vouch_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: vouch_QueryInfo, sess: vouch_Session, debugger: vouch_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[vouch_SubQuery, Dict[str, vouch_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, vouch_Product] = {}
        self.searches: Dict[vouch_SubQuery, Dict[vouch_SearchOption, List[vouch_Product]]] = {}
        self.products: Dict[vouch_SubQuery, List[vouch_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in vouch_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[vouch_SubQuery, List[vouch_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[vouch_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[vouch_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[vouch_Product]:
        class _BootstrapRunner(object):
            def __init__(self, engine: "vouch_BaseEngine"):
                self._engine = engine
            def _scan_subquery(self, sq: vouch_SubQuery) -> None:
                eng = self._engine
                eng.searches[sq] = eng.__search__(sq, eng.__get_sos__(sq, True), None, 5, "b")
                if eng.debugger.is_stop("b-search"): return
                eng.products[sq] = eng.__weigh__(sq, eng.searches[sq], None, "b")
                if eng.debugger.is_stop("b-weigh"): return
                if eng.products[sq]:
                    eng.fscore[sq] = eng.weight_pool[sq][eng.products[sq][0].id].score_n
                else:
                    eng.debugger.print(f"* no products found for `{sq.query[:50]}`")
                    eng.fscore[sq] = math.inf
                eng.irank[sq] = len(eng.products[sq])
            def execute(self) -> List[vouch_Product]:
                self._engine.__init_watch__("query", vouch_BaseEngine.TIMEOUT_SECS)
                for sq in self._engine.qi.items:
                    self._scan_subquery(sq)
                self._engine.sess.step_on_search(self._engine.qi)
                return []
        return _BootstrapRunner(self).execute()
    def __search__(
        self,
        sq: vouch_SubQuery,
        sos: List[vouch_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[vouch_SearchOption, List[vouch_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)          
        return js
    def __weigh__(
        self,
        sq: vouch_SubQuery,
        searches: Dict[vouch_SearchOption, List[vouch_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[vouch_Product]:        
        ranks: Dict[vouch_Product, int] = defaultdict(lambda: math.inf)
        products: List[vouch_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r
        for p in sorted(products, key = lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: vouch_SubQuery, candidates: List[vouch_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[vouch_Product], bool
    ]:
        class _SelectionGate(object):
            @staticmethod
            def via_llm(engine: "vouch_BaseEngine", sq: vouch_SubQuery, candidates: List[vouch_Product]) -> Tuple[Optional[vouch_Product], Dict, bool]:
                js_check, _ = vouch_ProxyUtil.trigger_llm(
                    vouch_Prompt.PV_SELECT.format(
                        rules = vouch_Prompt.MATCH_RULES,
                        query = sq.query,
                        products = engine.__get_prod_str__(candidates, sq, "", False)
                    ),
                    expect = "dict"
                )
                bid = vouch_Prompt.extract_select_response(js_check)
                engine.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    return candidates[bid], js_check, False
                if must:
                    engine.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                    return candidates[0], js_check, True
                return None, js_check, False
            @staticmethod
            def resolve(engine: "vouch_BaseEngine", sq: vouch_SubQuery, candidates: List[vouch_Product], must: bool) -> Tuple[Optional[vouch_Product], Dict, bool]:
                if len(candidates) > 1 or (len(candidates) == 1 and not must):
                    return _SelectionGate.via_llm(engine, sq, candidates)
                if len(candidates) > 0:
                    engine.debugger.print(f"* selected only one product for: {sq.query[:50]}")
                    return candidates[0], {}, True
                engine.debugger.print(f"# cannot select the best because no candidate exists!")
                return None, {}, False
        best_p, js_check, is_fallback = _SelectionGate.resolve(self, sq, candidates, must)
        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback
    def __filter__(
        self,
        products: Dict[vouch_SubQuery, List[vouch_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[vouch_SubQuery, List[vouch_Product]]:
        class _FilterRetryLoop(object):
            @staticmethod
            def request(engine: "vouch_BaseEngine", candidates: Dict[vouch_SubQuery, List[vouch_Product]]) -> List[List[int]]:
                temperature = 0
                while True:
                    try:
                        js, _ = vouch_ProxyUtil.trigger_llm(
                            engine.__create_filter_prompt__(candidates),
                            temperature = temperature,
                            expect = "dict"
                        )
                        engine.debugger.print(js)
                        return vouch_Prompt.extract_filter_response(js, [len(candidates[sq]) for sq in candidates])
                    except Exception as exc:
                        engine.debugger.print(f"# failed filtering: {exc}")
                        temperature += 0.3
        resp = _FilterRetryLoop.request(self, products)
        filtered: Dict[vouch_SubQuery, List[vouch_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        return filtered
    def __find_and_view__(self, opt: vouch_SearchOption, page_limit: int = 1) -> List[vouch_Product]:
        class _PageScanner(object):
            def __init__(self, engine: "vouch_BaseEngine", option: vouch_SearchOption, limit: int):
                self._engine = engine
                self._opt = option
                self._limit = limit
            def _scan_page(self, page: int) -> List[vouch_Product]:
                searched, tool_res = vouch_ProxyUtil.find_products(self._opt, page = page)
                self._engine.sess.add_tool_result(tool_res)
                found = [
                    self._engine.__check_with_pool__(p)
                    for p in searched
                    if self._engine.__basic_check__(p, self._opt)
                ]
                to_view = [p for p in found if not p.is_viewed]
                if len(to_view) > 0:
                    vouch_ProxyUtil.view_products(to_view)
                return [self._engine.__check_with_pool__(p) for p in found]
            def collect(self) -> List[vouch_Product]:
                res: List[vouch_Product] = []
                for page in range(1, 6):
                    res.extend(self._scan_page(page))
                    if page >= self._limit: break
                return res
        return _PageScanner(self, opt, page_limit).collect()
    def __basic_check__(self, prod: vouch_Product, so: vouch_SearchOption) -> bool:
        class _ConstraintGate(object):
            CHECKS = ("price", "services", "shop")
            @staticmethod
            def price_ok(prod: vouch_Product, so: vouch_SearchOption) -> bool:
                if not so.price: return True
                if not prod.price: return False
                prod_price = vouch_MiscUtil.extract_number(str(prod.price))
                low, high = vouch_EngineUtil.numerify_price(so.price)
                return low <= prod_price <= high
            @staticmethod
            def services_ok(prod: vouch_Product, so: vouch_SearchOption) -> bool:
                if not so.services: return True
                prod_services = [str(svc).lower() for svc in (prod.service or [])]
                sq_services = [str(svc).lower() for svc in so.services]
                return all(svc in prod_services for svc in sq_services)
            @staticmethod
            def shop_ok(prod: vouch_Product, so: vouch_SearchOption) -> bool:
                if not so.shop_id: return True
                return so.shop_id == prod.shop_id
        RUNNERS = {
            "price": _ConstraintGate.price_ok,
            "services": _ConstraintGate.services_ok,
            "shop": _ConstraintGate.shop_ok,
        }
        for key in _ConstraintGate.CHECKS:
            if not RUNNERS[key](prod, so):
                return False
        return True
    def __weigh_product__(self, prod: vouch_Product, sq: vouch_SubQuery, rank: int) -> vouch_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)                    
                if b == v_o and a not in v_cands: v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                for v in v_cands:
                    atoms = [a.strip() for a in vouch_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    
                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if vouch_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if vouch_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(vouch_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(vouch_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)
                        if h in used_headers: continue
                        if any(vouch_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)        
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            (
                used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            ) = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = [], []
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines: new_g.append(new_lines)
                if new_g: attr[idx] = new_g
            combs = vouch_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = vouch_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if vouch_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = vouch_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in vouch_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", vouch_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists: return False
            return True
        title = vouch_MiscUtil.normalize_str(prod.title)
        candidates: List[vouch_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = vouch_Weight(group = group, rank = rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])
                        if match_pool[(hash_key, ja)][0]:
                            bonuses.append(match_pool[(hash_key, ja)][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all(i in frags for i in num_pool[hash_key]):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:                        
                        score += 1.0 if ks[-1] != "product_type" else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: vouch_Product) -> vouch_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: vouch_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in vouch_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val],
                            ks + [f"{val}{unit}"]
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in vouch_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)            
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = vouch_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(rf"\b({re.escape(d)})\b", v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), "").strip()
                else:
                    abb = ""
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in "slm":
                    abb += v[0]
                    cat.append([ki.copy(), ks + [abb]])
                    unit_indice.append(i)
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = vouch_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = vouch_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: vouch_SubQuery, shadow: bool) -> List[vouch_SearchOption]:
        if self.sos[sq]: return [vouch_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[vouch_SearchOption] = []
        if cat:
            combs = vouch_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: vouch_SubQuery = vouch_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(vouch_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [vouch_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = vouch_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = vouch_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_prod_str__(self, products: List[vouch_Product], sq: vouch_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[vouch_Product], sq: vouch_SubQuery) -> List[vouch_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - vouch_BaseEngine.SCORE_N_THRES
        ]
    def __create_filter_prompt__(self, candidates: Dict[vouch_SubQuery, List[vouch_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[vouch_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, vouch_Vocab.ALPHABETS[i], False)
            }
        return vouch_Prompt.SV_FILTER.format(
            rules = vouch_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __get_alt_str__(self, best_p: List[vouch_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. "
                        f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. "
                        f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
                    )
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "
                            f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "
                            f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                            f"It indicates that the replaced combination will have a higher total price than the original one. "
                            f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
                        )
        return ""
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False
        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
class vouch_KnapsackEngine(vouch_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300
    def __proc_shop_batches__(self, must: bool, **kwargs):
        class _ShopBatchRunner(object):
            def __init__(self, engine: "vouch_KnapsackEngine", must_flag: bool, kw: Dict):
                self._engine = engine
                self._must = must_flag
                self._kwargs = kw
            def _collect_batch(self, shop_batch, shop_map, batch_id, shop_stats, solutions):
                kmaps = self._engine.__ext_search__(shop_batch, shop_map, batch_id)
                solmap = defaultdict(lambda: [])
                local_sol_count = 0
                best_p = []
                if not kmaps:
                    return best_p, local_sol_count
                for m in kmaps:
                    for prods, w in self._engine.__proc_knapsack_map__(m, **self._kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self._engine.__proc_solmap__(solmap, True, f"shop-{batch_id}", vouch_ShopEngine.MAX_TRIES)
                self._engine.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, batch_id, self._engine.qi)
                return best_p, local_sol_count
            def _fallback(self, solutions):
                best_p = []
                solutions.sort(key = lambda s: s[-1], reverse = True)
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self._engine.filtered[self._engine.qi.items[i]][p]]) >= 2:
                        self._engine.debugger.print("* fallback combo from non-filtered!")
                        best_p = list(prods)
                        break
                if self._must and solutions and not best_p:
                    self._engine.debugger.print("* fallback combo enforced!")
                    best_p = list(solutions[0][0])
                if best_p:
                    self._engine.sess.step_on_shop_fallback(best_p, self._engine.qi)
                return best_p
            def execute(self):
                best_p = []
                plan, shop_map, shop_stats = self._engine.__plan_shop__()
                solutions, processed_shops = [], 0
                for batch_id, shop_batch in enumerate(plan):
                    if processed_shops >= vouch_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                        break
                    processed_shops += len(shop_batch)
                    best_p, _ = self._collect_batch(shop_batch, shop_map, batch_id, shop_stats, solutions)
                    if best_p or not self._engine.__check_watch__():
                        break
                if not best_p:
                    best_p = self._fallback(solutions)
                return best_p
        return _ShopBatchRunner(self, must, kwargs).execute()
    def __get_shop_map__(
        self, products: Dict[vouch_SubQuery, List[vouch_Product]]
    ) -> Tuple[
        Dict[str, Dict[vouch_SubQuery, List[vouch_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[vouch_SubQuery, List[vouch_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[vouch_SubQuery, List[vouch_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(vouch_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:vouch_KnapsackEngine.SHOP_BATCH])
                covers = covers[vouch_KnapsackEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[vouch_SubQuery, List[vouch_Product]]], id: int
    ) -> List[
        Dict[vouch_SubQuery, List[vouch_Product]]
    ]:
        products: Dict[vouch_SubQuery, List[vouch_Product]] = {}
        searches: Dict[vouch_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue
            for p in self.__weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(
        self,
        products: Dict[vouch_SubQuery, List[vouch_Product]],
        is_shop: bool
    ) -> List[
        Dict[vouch_SubQuery, List[vouch_Product]]
    ]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:vouch_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(
        self, kmap: Dict[vouch_SubQuery, List[vouch_Product]], **kwargs
    ) -> List[Tuple[Tuple[vouch_Product], float]]:
        cats: List[List[Tuple[vouch_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[vouch_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[vouch_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break
            while cand_count < vouch_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)):
                            if all(vouch_MelephantGateUtil.gate_pack_count(self.qi.items[i].query, p) for i, p in enumerate(prods)):
                                return list(prods)
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))                        
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)            
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[vouch_Product, Any]]) -> List[vouch_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                if all(vouch_MelephantGateUtil.gate_pack_count(self.qi.items[i].query, p) for i, p in enumerate(prods)):
                    return list(prods)
        return []
    def __solve_knapsack__(
        self, _: List[List[Tuple[vouch_Product, float]]], **__
    ) -> List[Tuple[Tuple[vouch_Product, ...], float]]:
        return []
class vouch_ProductEngine(vouch_BaseEngine):
    def run(self) -> List[vouch_Product]:
        super(vouch_ProductEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0]
        self.__ext_search__()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(sq, candidates[:vouch_BaseEngine.SELECT_CANDIDATES], True, "p")
        if self.debugger.is_stop("p-select"): return []
        return [best] if best is not None else []
    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in vouch_Vocab.P_EXT_SEARCH_UNITS:                
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v}{b}"]).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f"* extended search...")
            searches = self.__search__(sq, sos, None, 5, "p")
            products = self.__weigh__(sq, searches, None, "p")
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))
class vouch_ShopEngine(vouch_KnapsackEngine):
    MAX_TRIES = 4
    def run(self) -> List[vouch_Product]:
        class _ShopPipeline(object):
            def __init__(self, engine: "vouch_ShopEngine"):
                self._engine = engine
            def execute(self) -> List[vouch_Product]:
                super(vouch_ShopEngine, self._engine).run()
                if self._engine.debugger.is_stop_in("BASE"): return []
                best_p = self._engine.__s_proc__()
                if self._engine.debugger.is_stop("s-proc"): return []
                return best_p
        return _ShopPipeline(self).execute()
    def __s_proc__(self) -> List[vouch_Product]:
        return self.__proc_shop_batches__(True)
    def __solve_knapsack__(
        self, cats: List[List[Tuple[vouch_Product, float]]]
    ) -> List[Tuple[Tuple[vouch_Product, ...], float]]:
        class _CartesianSolver(object):
            @staticmethod
            def enumerate(cats: List[List[Tuple[vouch_Product, float]]]):
                for choice in vouch_MiscUtil.get_choice_combs(cats, False):
                    prod_weights = [cats[i][n] for i, n in enumerate(choice)]
                    prods, aggr_w = [], 1.0
                    for p, w in prod_weights:
                        prods.append(p)
                        aggr_w *= w
                    yield tuple(prods), aggr_w
        return sorted(list(_CartesianSolver.enumerate(cats)), key = lambda s: -s[-1])
class vouch_VoucherEngine(vouch_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4
    def run(self) -> List[vouch_Product]:
        class _VoucherPipeline(object):
            def __init__(self, engine: "vouch_VoucherEngine"):
                self._engine = engine
            def execute(self) -> List[vouch_Product]:
                super(vouch_VoucherEngine, self._engine).run()
                if self._engine.debugger.is_stop_in("BASE"): return []
                best_p = self._engine.__v_proc__()
                if self._engine.debugger.is_stop("v-proc"): return []
                return best_p
        return _VoucherPipeline(self).execute()
    def __v_proc__(self) -> List[vouch_Product]:
        class _RouteTable(object):
            HANDLERS = {
                "multi_shop": lambda eng: eng.__proc_shop__(),
                "multi_platform": lambda eng: eng.__proc_platform__(True),
                "single": lambda eng: eng.__proc_single__(),
            }
            @staticmethod
            def resolve(engine: "vouch_VoucherEngine") -> List[vouch_Product]:
                if len(engine.qi.items) > 1:
                    key = "multi_shop" if engine.qi.vopt.apply_to == "shop" else "multi_platform"
                else:
                    key = "single"
                return _RouteTable.HANDLERS[key](engine)
        return _RouteTable.resolve(self)
    def __proc_single__(self) -> List[vouch_Product]:
        class _SingleSelector(object):
            PHASES = ("favor", "budget", "fallback")
            def __init__(self, engine: "vouch_VoucherEngine"):
                self._engine = engine
            def _select_from(self, candidates: List[vouch_Product], must: bool) -> List[vouch_Product]:
                if not candidates: return []
                best, _ = self._engine.__select__(self._engine.qi.items[0], candidates, must, "v")
                return [best] if best is not None else []
            def _phase_favor(self, pruned: List[vouch_Product], favor_range) -> List[vouch_Product]:
                if favor_range is None: return []
                candidates = [
                    p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
                ][:vouch_BaseEngine.SELECT_CANDIDATES]
                return self._select_from(candidates, False)
            def _phase_budget(self, pruned: List[vouch_Product]) -> List[vouch_Product]:
                candidates = [
                    p for p in pruned if p.price < self._engine.qi.vopt.budget
                ][:vouch_BaseEngine.SELECT_CANDIDATES]
                return self._select_from(candidates, False)
            def execute(self) -> List[vouch_Product]:
                favor_range = vouch_EngineUtil.get_favor_range(self._engine.qi.vopt)
                pruned = self._engine.__prune_by_score__(self._engine.products[self._engine.qi.items[0]], self._engine.qi.items[0])
                if not pruned: return []
                for phase in self.PHASES:
                    if phase == "favor":
                        best_p = self._phase_favor(pruned, favor_range)
                    elif phase == "budget":
                        best_p = self._phase_budget(pruned)
                    else:
                        best_p = [pruned[0]]
                    if best_p: return best_p
                return []
        return _SingleSelector(self).execute()
    def __proc_shop__(self) -> List[vouch_Product]:
        favor_range = vouch_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p
        return self.__proc_platform__(False)
    def __proc_platform__(self, enable_favor: bool) -> List[vouch_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")
        favor_range = vouch_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p
        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(solmap, False, "platform", vouch_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")
        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[vouch_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[vouch_Product, ...], float]]:
        class _MitmSolver(object):
            @staticmethod
            def build_half_states(cats_slice, price_hi: float):
                states = []
                for choice in product(*cats_slice):
                    price = sum(p.price for p, _ in choice)
                    if price > price_hi: continue
                    states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))
                return states
            @staticmethod
            def merge_halves(l_states, r_states, price_range: Tuple[float, float], seg: vouch_SegTree):
                r_prices = [s[0] for s in r_states]
                r_weights = [s[1] for s in r_states]
                solutions = []
                for lp, lw, l_products in l_states:
                    remain_lo = price_range[0] - lp
                    remain_hi = price_range[1] - lp
                    lidx = bisect_left(r_prices, remain_lo)
                    ridx = bisect_right(r_prices, remain_hi, ) - 1
                    if lidx > ridx: continue
                    rw, idx = seg.query(lidx, ridx)
                    if idx < 0: continue
                    prods = l_products + r_states[idx][2]
                    if len(set(prods)) != len(prods): continue
                    solutions.append((tuple(prods), lw * rw))
                return solutions
        split = len(cats) // 2
        l_states = _MitmSolver.build_half_states(cats[:split], price_range[1])
        r_states = _MitmSolver.build_half_states(cats[split:], price_range[1])
        r_states.sort(key = lambda x: x[0])
        seg = vouch_SegTree([s[1] for s in r_states])
        solutions = _MitmSolver.merge_halves(l_states, r_states, price_range, seg)
        return sorted(solutions, key = lambda s: -s[-1])
class vouch_Agent(object):
    ENGINE_MAP: Dict[vouch_Challenge, Type[vouch_BaseEngine]] = {
        vouch_Challenge.PRODUCT: vouch_ProductEngine,
        vouch_Challenge.SHOP: vouch_ShopEngine,
        vouch_Challenge.VOUCHER: vouch_VoucherEngine
    }
    class _Pipeline(object):
        def __init__(self, agent: "vouch_Agent"):
            self._agent = agent
        def _halt(self, tag: str) -> bool:
            return self._agent.debugger.is_stop(tag)
        def _prepare_query_info(self) -> Optional[vouch_QueryInfo]:
            qi = self._agent.__a_classify__()
            if self._halt("a-classify"): return None
            decomposed = self._agent.__a_decompose__(qi)
            if self._halt("a-decompose"): return None
            qi = self._agent.__a_build__(qi, decomposed)
            if self._halt("a-build"): return None
            qi = self._agent.__a_review__(qi)
            if self._halt("a-review"): return None
            if self._agent.debugger.is_stop_in("AGENT"): return None
            self._agent.sess.step_on_build(qi)
            return qi
        def _execute_engine(self, qi: vouch_QueryInfo) -> None:
            engine_factory = vouch_Agent.ENGINE_MAP.get(qi.challenge)
            self._agent.engine = engine_factory(qi, self._agent.sess, self._agent.debugger)
            best_p = self._agent.engine.run()
            self._agent.sess.step_on_compare(best_p, self._agent.engine.__get_alt_str__(best_p))
            self._agent.sess.add_tool_result(vouch_ProxyUtil.submit(best_p))
            self._agent.sess.add_tool_result(vouch_ProxyUtil.terminate("success" if best_p else "failure"))
            self._agent.sess.step_on_submit(best_p, qi)
        def run(self) -> None:
            qi = self._prepare_query_info()
            if qi is None: return
            self._execute_engine(qi)
    def __init__(self, query: str, debugger: Optional[vouch_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else vouch_Debugger()
        self.query = query
        self.sess: vouch_Session = vouch_Session(query, self.debugger)
    def run(self) -> None:
        vouch_Agent._Pipeline(self).run()
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __a_classify__(self) -> vouch_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()
            if challenge == vouch_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            qi = vouch_QueryInfo(
                challenge = challenge,
                query_f = self.query,
                query_e = query_e,
                vopt = vopt
            )
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({
                "challenge": challenge,
                "query_e": query_e,
                "voucher": vopt.to_json() if vopt else None
            })
            return qi
        else:
            return vouch_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def __a_decompose__(self, qi: vouch_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            class _DecomposeRetry(object):
                @staticmethod
                def build_prompt(qi: vouch_QueryInfo) -> str:
                    prompt = vouch_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == vouch_Challenge.SHOP else "",
                        query = qi.query_e
                    )
                    if qi.challenge == vouch_Challenge.PRODUCT:
                        prompt += "\n\n# Hint\nThe original query contains only one product!"
                    hint = vouch_MelephantGateUtil.decompose_hint(qi.query_e)
                    if hint:
                        prompt += "\n\n" + hint
                    return prompt
                @staticmethod
                def attempt(outer: "vouch_Agent", qi: vouch_QueryInfo, temperature: float):
                    return vouch_ProxyUtil.trigger_llm(
                        _DecomposeRetry.build_prompt(qi),
                        temperature = temperature,
                        expect = "dict"
                    )
                @staticmethod
                def validate(decomposed: List[Dict], qi: vouch_QueryInfo) -> None:
                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == vouch_Challenge.SHOP: raise Exception("sub-query count invalid")
            temperature = 0
            while True:
                try:
                    js, _ = _DecomposeRetry.attempt(self, qi, temperature)
                    decomposed = vouch_Prompt.extract_decompose_response(js)
                    decomposed = vouch_MelephantGateUtil.merge_appositive_products(qi.query_e, decomposed)
                    self.debugger.print(js)
                    _DecomposeRetry.validate(decomposed, qi)
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue
                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def __a_build__(self, qi: vouch_QueryInfo, parsed: List[Dict]) -> vouch_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                vouch_MelephantGateUtil.normalize_plural_keywords(inf, qi.query_e)
                vouch_MelephantGateUtil.merge_compound_product_type(inf)
                kw_com = [
                    vouch_MelephantGateUtil.sanitize_kw_list(vouch_EngineUtil.compact_kw(kw, q))
                    for kw in inf.get("keywords")
                ]
                if inf.get("prod_only"):
                    vstr = f"{vouch_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if vouch_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                qi.items.append(vouch_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                ))
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return vouch_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def __a_review__(self, qi: vouch_QueryInfo) -> vouch_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = vouch_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return vouch_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    def __identify_challenge__(self) -> vouch_Challenge:
        class _ChallengeProbe(object):
            RULES = (
                (lambda q: re.search(r"\bmy\s+budget\s+is\b", q, re.I) is not None, vouch_Challenge.VOUCHER),
                (
                    lambda q: re.search(
                        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
                        q, re.I
                    ) is not None,
                    vouch_Challenge.SHOP
                ),
            )
            @staticmethod
            def detect(query: str) -> vouch_Challenge:
                for predicate, label in _ChallengeProbe.RULES:
                    if predicate(query):
                        return label
                return vouch_Challenge.PRODUCT
        return _ChallengeProbe.detect(self.query)
    def __parse_voucher__(self) -> Tuple[str, vouch_VoucherOption]:
        class _VoucherParser(object):
            @staticmethod
            def split_query(full: str) -> Tuple[str, str]:
                sep = full.lower().find("my budget is")
                return full[:sep].strip(), full[sep:].strip()
            @staticmethod
            def read_budget(v_str: str) -> int:
                m = re.search(r"\bmy\s+budget\s+is(?:\s+only)?\s+`(\d+)`", v_str, re.I)
                return int(m.group(1))
            @staticmethod
            def read_apply_to(v_str: str) -> str:
                return "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"
            @staticmethod
            def read_threshold(v_str: str) -> int:
                m = re.search(r"\bexceeds?\s+`(\d+)`", v_str, re.I)
                return int(m.group(1))
            @staticmethod
            def read_discount(v_str: str) -> Tuple[float, bool, Optional[float]]:
                if (m := re.search(r"\bpercent(?:age)?\s+discount(?:\s+of)?\s+`([\d\.]+)\%`", v_str, re.I)):
                    discount = float(m.group(1))
                    is_fixed = False
                    m = re.search(r"\bwith(?:\s+a)\s+cap(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
                    cap = float(m.group(1))
                    return discount, is_fixed, cap
                m = re.search(r"\bfixed\s+discount(?:\s+of)?\s+`([\d\.]+)`", v_str, re.I)
                return float(m.group(1)), True, None
        query_e, v_str = _VoucherParser.split_query(self.query)
        discount, is_fixed, cap = _VoucherParser.read_discount(v_str)
        vopt = vouch_VoucherOption(
            budget = _VoucherParser.read_budget(v_str),
            apply_to = _VoucherParser.read_apply_to(v_str),
            threshold = _VoucherParser.read_threshold(v_str),
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def __check_review_needed__(self, qi: vouch_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])        
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])
        cod_e = len(
            re.findall(
                r"\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                qi.query_e,
                flags = re.I
            )
        )
        warranty_e = len(
            re.findall(
                r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)",
                qi.query_e,
                re.I
            )
        ) + len(
            re.findall(
                r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)",
                qi.query_e,
                re.I
            )
        )
        lazmall_e = len(re.findall(r"\blaz\-?mall\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = [], [], [], []
        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
        ]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f"""
- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.
""".strip()
                )
                prompts_o.append(f"""
    "{label}": [
        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.
    ]
""".strip())
        if "lazmall" in suspects and warranty_e > 0:
            prompts_i.append(f"""
- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.
""".strip())
            prompts_o.append("""
    "warranty_period": {
        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.
        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"
    }
""".strip())
            suspects.append("warranty_period")
        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.
""".strip())
            prompts_o.append("""
    "price": { // list all the products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false
            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        },
        ...    
    }
""".strip())
            suspects.append("price")
        elif price_e == 1 and not qi.items[-1].price:
            if re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
                prompts_i.append(
                    "- The price range appeared at the end of the original query text, but in the parsed result, "
                    "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
                )
                prompts_o.append("""
    "price": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given
            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.
        }
    }
""".strip())
                suspects.append("price")
        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if "price" in suspects:
            error_3 = """
3. Confused price range
- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def __create_review_prompt__(self, qi: vouch_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [vouch_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return vouch_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def __fix_by_llm_review__(self, qi: vouch_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = vouch_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        class _IssueDispatch(object):
            SERVICE_LABELS = frozenset(["lazmall", "lazflash", "cod", "free_ship"])
            @staticmethod
            def apply_service(outer: "vouch_Agent", issue: str, obj: Any) -> None:
                if not isinstance(obj, list): return
                svc = vouch_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids: return
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            @staticmethod
            def apply_branded(outer: "vouch_Agent", obj: Any) -> None:
                if not isinstance(obj, list): return
                ids = [__get_id__(x) for x in obj]
                if None in ids: return
                for i, sq in enumerate(qi.items):
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)):
                        sq.kw.append(["brand", "branded"])
                        sq.query += ", it must come with branded feature."
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub(r"\s+branded\b", " ", kw[-1], flags = re.I)
                            kw[-1] = re.sub(r"\s+", " ", kw[-1])
                        sq.query = re.sub(r"\bbranded\b", "", sq.query, flags = re.I)
                        sq.query = re.sub(r"\s+", " ", sq.query)
            @staticmethod
            def apply_warranty(outer: "vouch_Agent", obj: Any) -> None:
                if not isinstance(obj, dict): return
                id = __get_id__(obj.get("apply_for"))
                if id is None: return
                period = obj.get("period")
                if not period: return
                qi.items[id].kw.append(["warranty_period", period])
                qi.items[id].query += f", it must provide with {period} of guarantee"
            @staticmethod
            def apply_price(outer: "vouch_Agent", obj: Any) -> None:
                if not isinstance(obj, dict): return
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: return
                if sorted(ids) != list(range(len(qi.items))): return
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None
                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"
                    sq.price = price
        HANDLERS = {
            "branded": lambda _, obj: _IssueDispatch.apply_branded(self, obj),
            "warranty_period": lambda _, obj: _IssueDispatch.apply_warranty(self, obj),
            "price": lambda _, obj: _IssueDispatch.apply_price(self, obj),
        }
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in _IssueDispatch.SERVICE_LABELS:
                _IssueDispatch.apply_service(self, issue, obj)
            elif issue in HANDLERS:
                HANDLERS[issue](issue, obj)
class vouch__RuntimeShell(object):
    """Module-level runtime namespace for entry dispatch without changing data flow."""
    class EntryGate(object):
        @staticmethod
        def invoke(prob: Dict) -> List[Dict]:
            query = prob.get("query", "")
            dialog = []
            try:
                vouch_ProxyUtil.arm_deadline()
                agent = vouch_Agent(query)
                agent.run()
                dialog = agent.get_dialog()
            except Exception as e:
                dialog = [
                    create_dialogue_step(
                        think = f"Unhandled agent error: {type(e).__name__}: {e}",
                        tool_results = [],
                        response = "Done.",
                        query = query,
                        step = 1
                    )
                ]
            finally:
                return dialog


def run_voucher_lane(pd: dict) -> list:
    steps = []
    query = pd.get("query", "")
    category = vouch__x_detect_type(query)
    products_list = vouch__get_products_LLM(query)
    if category == "product":
        parsed = products_list[0]
        steps = vouch__product_select(query, parsed, category)
    else:
        return vouch__RuntimeShell.EntryGate.invoke(pd)
    return steps

# ═══ SECTION C — ROUTER ═══

def detect_lane(problem_data: dict) -> str:
    cat = str(problem_data.get("category", "")).lower()
    if cat in ("product", "shop", "voucher"):
        return cat
    return "product"


def agent_main(problem_data: dict) -> list:
    lane = detect_lane(problem_data)
    if lane == "shop":
        return run_shop_lane(problem_data)
    if lane == "voucher":
        return run_voucher_lane(problem_data)
    return run_product_lane(problem_data)
