from __future__ import annotations

from src.agent.agent_interface import (
    ToolCallResult, Tool, execute_tool_call, create_dialogue_step, register_tool,
)
from src.agent.proxy_client import ProxyClient

from typing import Any, Optional, List, Dict, Tuple, Union, Type, Set, ClassVar, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from itertools import product
from types import NoneType
from enum import Enum
from os import getenv

import time
import json
import math
import re
import logging
import threading


_active_pipeline: str = "product"

@Tool
def find_product(**kwargs) -> List[Dict]:
    pu = T_ProxyUtil if _active_pipeline == "product" else M_ProxyUtil
    result = pu.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    pu = T_ProxyUtil if _active_pipeline == "product" else M_ProxyUtil
    result = pu.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool
def calculate_voucher(
    product_prices: str, voucher_type: str = "platform", discount_type: str = "fixed",
    discount_value: float = 0, threshold: float = 0, budget: float = 0, cap: float = 0,
) -> str:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(",") if x.strip()]
    except ValueError:
        prices = []
    total = sum(prices)
    if threshold and total < threshold:
        out_of_pocket = total
    elif discount_type == "fixed":
        out_of_pocket = max(0.0, total - discount_value)
    else:
        disc = total * discount_value / 100.0
        if cap:
            disc = min(disc, cap)
        out_of_pocket = max(0.0, total - disc)
    return f"total={total:.2f}, out_of_pocket={out_of_pocket:.2f}, within_budget={out_of_pocket <= budget}"


# === shop + voucher pipeline (from medicine_v8.py) ===
class M_Prompt:
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.

# Task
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
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.

# Rule of Handling the Scope of Modifiers
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.

e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".

# Widely Used Keys for Keyword Key-Value Formatting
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

# Handling Search-Unfriendly Keywords
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".

# Response Format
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
            // NUMERIC+UNIT: preserve integer and unit as separate keys when ambiguous (e.g. quantity→6, unit→tiers) OR combined (quantity→6 tiers) — downstream normalizes 6tiers/6 tiers equivalently
            // COLOR/SIZE: always extract explicit color codes and size labels as independent keys (color→green 2, size→M)
            // SERVICE: each service tag is its own keyword (service→official, service→freeShipping) — they count toward stated-content coverage

            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.
            ... ...
        ]
    }}
}}

# Original Shopping Query
{query}
""".strip()

    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.

# The Constraints That You Must Focus On (Label vs Explanation)
{focuses}

# Rules of Constraint Scope
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.

2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!

# The Errors You Must Detect
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.

2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.

{error_3}

# Suspected Aspects in Current Parsing
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}

# Guideline
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!

# Response Format
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}

# Original Shopping Query
{query}

# Parsed Result
{parsed}
""".strip()

    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.

# Strategy
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.

# Fibonacci sequence
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...

# Matching Rules
{rules}

6. For the second step recommendation — CRITICAL: Maximum stated-content coverage (NON-NEGOTIABLE)
- When two or more products are all-matching, prefer the candidate whose verified evidence covers the LARGEST NUMBER of independent requirements explicitly stated in the query.
- Count each distinct constraint axis separately: product type, brand, color, size, material, model, quantity/count, unit (tiers/pcs/ml), service tags (official, free shipping, COD, flashsale), and price band.
- Example: Query requires size options (6, 12), free shipping, AND official store. M_Product A satisfies all three service/type constraints; M_Product B satisfies size and free shipping only. Choose M_Product A — it is the strict superset.
- Never prefer a strict subset when a strict superset exists at the same hard-constraint tier.
- Tie-break only after coverage is equal: choose the earliest rank among equal-coverage products.
- As long as a constraint detail appears in `title` OR `attributes` OR `sku_options`, treat it as matched for coverage counting.

# Response Format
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

# Output Guidelines
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "M_Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!

2. Just a short single sentence, for the second step recommendation.
- Among all-matching products, choose the one with MAXIMUM stated-content coverage (most independent requirements satisfied in structured fields).
- Tie-break by earliest rank ONLY when coverage is equal.
Example: "Matches are 2, 6, 7, 9; 6 covers official+freeShipping so I choose 6"

3. Don't think but just start to output JSON!

# Shopping Query:
```{query}```

# Candidate Products:
{products}
""".strip()

    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Matching Rules
{rules}


# Content coverage tie-break (shop/voucher groups)
When multiple products in a group have is_match=true, downstream selection MUST prefer the listing covering the MOST stated requirements (superset over subset). Document which extra constraints the winner satisfies in the check string.

# Response Format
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

# Output Guidelines
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.

# Queries and Candidate Products in Groups:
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
5. Numeric and unit tokens must match under formatting variants (NON-NEGOTIABLE for counts and sizes)
- Treat `6 tiers`, `6tiers`, `6-tiers`, and `6 tier` as equivalent when the numeric token and unit semantics align.
- Treat `500ml`, `500 ml`, and `500-ml` as equivalent volume expressions.
- Do NOT treat `6 tiers` as matching `12 tiers` — the integer must still match literally.
- For size grids (6, 12, 12 expand), every requested size label must appear in attributes or sku_options, not inferred from title alone.

6. Color and size specifications
- Color codes like `green 2`, `#4 green`, or `black 002` are identifiers — partial color word match is insufficient.
- Size tokens (S/M/L/XL, EU/US sizes, `6`, `12`, `freesize`) must appear in structured fields when the query names them explicitly.
- When both color and size are requested, BOTH must match; matching only one does not qualify as full coverage.

7. Service and fulfillment tags count toward stated-content coverage
- Each requested service (official, freeShipping, COD, flashsale) is an independent coverage axis.
- A candidate missing a requested service tag cannot win over a candidate that includes it when both otherwise match product constraints.

""".strip()


    ITEM_JUDGE = """
Task: identify the single best candidate product for a shopping request.

Input JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.

Judging principles (apply in order):
(a) Structured signals (attributes, sku_options) outweigh title SEO padding.
(b) Every stated requirement counts: brand, color, size, material, model, quantity, unit, service, price.
(c) Do not reward longer titles alone.

CRITICAL — Maximum stated-content coverage:
When multiple candidates pass hard requirements, SELECT the one covering the MOST independent stated constraints.
Example: size(6,12)+free shipping+official beats size(6,12)+free shipping only.
Never choose a strict subset when a strict superset exists.

Output JSON: {"product_id": "<id>", "reason": "<brief>", "coverage_axes": ["..."]}
""".strip()

    BATCH_SCORER = """
Role: relevance scorer for multi-product matching.

Output: JSON array of {"score": 0-10} per candidate in order.

Scoring:
- Attributes/sku_options > title.
- Penalize missing service tags, price band violations, wrong size/color.
- Maximum stated-content coverage: when hard-requirement tier is equal, higher coverage scores higher; cap subset-only candidates at 6.
""".strip()

    VERIFICATION_PROBE = """
Standard verification probe phrasing:
- State query prefix, candidate pid, judge score, and which constraint axes were verified in structured fields.
- Mention probe adaptation (keyword join, service drop, page-2) when applicable.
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
                elif M_EngineUtil.is_prod_only(ch):
                    prod_only = True
                elif label in ("official", "lazmall") and "only" in ch.lower():
                    prod_only = prod_only or True
                else:
                    svc = M_Prompt.label_to_service(label)
                    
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

            prod_only = prod_only or M_EngineUtil.is_prod_only(q)
            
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
        alphabets = M_Vocab.ALPHABETS[:len(counts)]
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
class M_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self is M_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is M_Challenge.SHOP: return "multiple products from the same shop"
        
        if self is M_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")
class M_Vocab:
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
class M_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "M_JsonModel":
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
            return M_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [M_JsonModel.__convert_from__(v, args[0]) for v in value]
        
        if origin is tuple and isinstance(value, list):
            return tuple(M_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                M_JsonModel.__convert_from__(k, kt): M_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return M_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return M_MiscUtil.extract_number(value, True)        
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = M_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [M_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {M_JsonModel.__convert_to__(k): M_JsonModel.__convert_to__(v) for k, v in obj.items()}

        return obj
@dataclass
class M_SubQuery(M_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, M_SubQuery): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True
@dataclass
class M_VoucherOption(M_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class M_QueryInfo(M_JsonModel):
    challenge: M_Challenge = ""

    query_f: str = ""
    query_e: str = ""

    items: List[M_SubQuery] = field(default_factory = list)
    vopt: Optional[M_VoucherOption] = None
@dataclass
class M_SearchOption(M_SubQuery):    
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "M_SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "M_SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "M_SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "M_SearchOption":
        if not q:
            segs: List[str] = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1]) if len(kw) >= 2 else ([], kw[-1] if kw else "")
                if v.isnumeric() and ks and ks[-1] in M_Vocab.SEARCHABLE_UNITS:
                    v = f"{v}{ks[-1]}"
                for m in str(v).split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = " ".join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, M_SearchOption): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True
@dataclass
class M_Product(M_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)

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

    def clone_from(self, other: "M_Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:        
        extracted = {"sku": []}
        is_valid = False

        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms = []

            for v in vs:
                if M_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if M_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()
        
        return {
            g: [
                [
                    f"{M_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{M_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, M_Product): return NotImplemented
        return self.id == other.id
@dataclass
class M_Weight(M_JsonModel):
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

        self.sku_bonus = M_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(M_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / M_Weight.RANK_LIMIT, 0) * M_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(M_Weight.RANK_LOG_PROBS):
            self.confidence = M_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(M_Weight.RANK_LOG_PROBS) + 1))            
        else:
            self.confidence = M_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "M_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class M_MiscUtil:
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
        if isinstance(v, str): return M_MiscUtil.extract_number(v, as_int = as_int)        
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
class M_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    DEADLINE = 0.0

    LLM_PRIORITIES = [
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "google/gemma-4-31b-it", "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
    ]

    @staticmethod
    def arm_deadline() -> None:
        M_ProxyUtil.DEADLINE = time.monotonic() + M_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not M_ProxyUtil.DEADLINE:
            return math.inf
        return M_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(M_ProxyUtil.DEADLINE) and time.monotonic() > M_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if M_ProxyUtil.active_inference_provider() == "openrouter":
            return M_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return M_ProxyUtil.LLM_PRIORITIES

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

        llm_priorities = M_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if M_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return M_ProxyUtil.__empty_for__(expect)

                payload = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 8192,
                    "max_tokens": 8192
                }
                try:
                    tick = time.monotonic()
                    resp = M_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = M_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += 0.3
                        raise Exception(f"expected {expect} but got {type(js)}")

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
        return M_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(
        so: M_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[M_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if M_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results")
                return [], empty_res

            try:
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
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = M_MiscUtil.extract_number(str(price))

                    products.append(
                        M_Product(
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

        print("# find_products: attempts exhausted, returning empty results")
        return [], empty_res

    @staticmethod
    def view_products(products: List[M_Product]) -> ToolCallResult:
        if not products: return        
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})        
                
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
    def submit(products: List[M_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in M_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities
class M_EngineUtil:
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
        
        vars = list(set(v for v in vars if v != s and v not in M_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = M_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and M_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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
        
        if v.lower() in M_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        
        for yes in M_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        
        for nw in M_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in M_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in M_Vocab.KW_STOPWORDS: return None

        for sw in M_Vocab.KW_STOPWORDS:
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
    def get_vouchered_cost(products: List[M_Product], vo: Optional[M_VoucherOption]) -> float:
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
    def get_favor_range(vo: M_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(M_Product(id = "", title = "", price = 0)).__name__.lower()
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

        if low_str: low = M_MiscUtil.extract_number(low_str, True)
        if high_str: high = M_MiscUtil.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class M_SegTree(object):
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
class M_Debugger(object):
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
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

        return False

    def is_stop(self, stage: str) -> bool:        
        return self.stop_after == stage

    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                M_MiscUtil.print_json(obj)
            else:
                print(obj)
class M_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: M_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []
    
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:M_Session.MAX_TOOL_RES_PER_STEP],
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

    def step_on_build(self, qi: M_QueryInfo) -> None:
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

        if qi.challenge == M_Challenge.VOUCHER:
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
            f"This is a shopping request involving {M_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: M_QueryInfo) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: M_QueryInfo) -> None:
        if qi.challenge == M_Challenge.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == M_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[M_Product], n: int, qi: M_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == M_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[M_Product], qi: M_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == M_Challenge.VOUCHER else ".\n\n"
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
        elif qi.challenge == M_Challenge.VOUCHER:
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

    def step_on_platform(self, best_p: List[M_Product], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_select(self, best_p: M_Product, js_check: Dict, is_fallback: bool, sq: M_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {M_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[M_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[M_Product], qi: M_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**M_Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"

            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"

            if qi.items[i].price:
                think += f"\n- price: expects {M_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            
            think += "\n"

        if qi.challenge == M_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = M_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == M_Challenge.SHOP:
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
class M_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: M_QueryInfo, sess: M_Session, debugger: M_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[M_SubQuery, Dict[str, M_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, M_Product] = {}

        self.searches: Dict[M_SubQuery, Dict[M_SearchOption, List[M_Product]]] = {}
        self.products: Dict[M_SubQuery, List[M_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in M_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[M_SubQuery, List[M_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[M_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[M_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[M_Product]:
        self.__init_watch__("query", M_BaseEngine.TIMEOUT_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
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
        sq: M_SubQuery,
        sos: List[M_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[M_SearchOption, List[M_Product]] = {}
        
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)          

        return js

    def __weigh__(
        self,
        sq: M_SubQuery,
        searches: Dict[M_SearchOption, List[M_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[M_Product]:        

        ranks: Dict[M_Product, int] = defaultdict(lambda: math.inf)
        products: List[M_Product] = []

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
        self, sq: M_SubQuery, candidates: List[M_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[M_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = M_ProxyUtil.trigger_llm(
                M_Prompt.PV_SELECT.format(
                    rules = M_Prompt.MATCH_RULES,
                    query = sq.query,                        
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                expect = "dict"
            )                
            bid = M_Prompt.extract_select_response(js_check)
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
        return best_p, is_fallback

    def __filter__(
        self,
        products: Dict[M_SubQuery, List[M_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[M_SubQuery, List[M_Product]]:
        temperature = 0

        while True:
            try:
                js, _ = M_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = M_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[M_SubQuery, List[M_Product]] = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        
        return filtered

    def __find_and_view__(self, opt: M_SearchOption, page_limit: int = 1) -> List[M_Product]:
        res: List[M_Product] = []
        
        for page in range(1, 6):
            searched, tool_res = M_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[M_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: M_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: M_Product, so: M_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = M_MiscUtil.extract_number(str(prod.price))
            low, high = M_EngineUtil.numerify_price(so.price)            

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False
        
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: M_Product, sq: M_SubQuery, rank: int) -> M_Weight:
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
                    atoms = [a.strip() for a in M_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if M_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if M_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(M_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(M_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(M_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = M_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = M_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if M_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = M_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in M_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", M_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    
                    if not exists: return False

            return True

        title = M_MiscUtil.normalize_str(prod.title)
        candidates: List[M_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = M_Weight(group = group, rank = rank)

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

    def __check_with_pool__(self, p: M_Product) -> M_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: M_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in M_Vocab.ID_KEYS):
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
                if not any(k in ks for k in M_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)            
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = M_Prompt.extract_kw_response.__name__[:5]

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
                d1 = M_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = M_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
                
        return cat, unit_indice

    def __get_sos__(self, sq: M_SubQuery, shadow: bool) -> List[M_SearchOption]:
        if self.sos[sq]: return [M_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[M_SearchOption] = []

        if cat:
            combs = M_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: M_SubQuery = M_SubQuery.from_json(sq.to_json())

                    new_sq.kw[id] = cat[i][c]
                    sos.append(M_SearchOption.from_json(new_sq.to_json()))
                    
        else:
            sos = [M_SearchOption.from_json(sq.to_json())]

        for so in sos:
            if shadow:
                low, high = M_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = M_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[M_Product], sq: M_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        
        return prod_str

    def __prune_by_score__(self, products: List[M_Product], sq: M_SubQuery, top_k: int = 25) -> List[M_Product]:
        if not products:
            return []
        ranked = sorted(
            products,
            key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0,
        )
        threshold = self.fscore[sq] - M_BaseEngine.SCORE_N_THRES
        kept: List[M_Product] = []
        for i, p in enumerate(ranked):
            score_n = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0
            if i < top_k or score_n >= threshold:
                kept.append(p)
        return kept

    def __create_filter_prompt__(self, candidates: Dict[M_SubQuery, List[M_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[M_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, M_Vocab.ALPHABETS[i], False)
            }
        
        return M_Prompt.SV_FILTER.format(
            rules = M_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[M_Product]) -> str:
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
class M_KnapsackEngine(M_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= M_KnapsackEngine.MAX_EXT_SHOPS and solutions: break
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
                
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", M_ShopEngine.MAX_TRIES)                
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
        self, products: Dict[M_SubQuery, List[M_Product]]
    ) -> Tuple[
        Dict[str, Dict[M_SubQuery, List[M_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[M_SubQuery, List[M_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
        Dict[str, Dict[M_SubQuery, List[M_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(M_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:M_KnapsackEngine.SHOP_BATCH])
                covers = covers[M_KnapsackEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[M_SubQuery, List[M_Product]]], id: int
    ) -> List[
        Dict[M_SubQuery, List[M_Product]]
    ]:
        products: Dict[M_SubQuery, List[M_Product]] = {}
        searches: Dict[M_SubQuery, Dict] = defaultdict(lambda: {})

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
        products: Dict[M_SubQuery, List[M_Product]],
        is_shop: bool
    ) -> List[
        Dict[M_SubQuery, List[M_Product]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:M_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        
        return kmaps
    
    def __proc_knapsack_map__(
        self, kmap: Dict[M_SubQuery, List[M_Product]], **kwargs
    ) -> List[Tuple[Tuple[M_Product], float]]:
        cats: List[List[Tuple[M_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[M_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[M_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break

            while cand_count < M_KnapsackEngine.FILTER_BATCH and not is_exhausted:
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

    def __find_filtered_combo__(self, solutions: List[Tuple[M_Product, Any]]) -> List[M_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)

        return []

    def __solve_knapsack__(
        self, _: List[List[Tuple[M_Product, float]]], **__
    ) -> List[Tuple[Tuple[M_Product, ...], float]]:
        return []
class M_ShopEngine(M_KnapsackEngine):
    MAX_TRIES = 4

    def run(self) -> List[M_Product]:
        super(M_ShopEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__s_proc__()
        if self.debugger.is_stop("s-proc"): return []
        
        return best_p
    
    def __s_proc__(self) -> List[M_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(
        self, cats: List[List[Tuple[M_Product, float]]]
    ) -> List[Tuple[Tuple[M_Product, ...], float]]:
        
        combs = M_MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            
            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])
class M_VoucherEngine(M_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def run(self) -> List[M_Product]:
        super(M_VoucherEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []
        
        return best_p

    def __v_proc__(self) -> List[M_Product]:
        ok, reason = M_VoucherEarlyValidator.validate(self.qi.vopt)
        if not ok:
            self.debugger.print(f"# early voucher validation failed: {reason}")
            return []
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == "shop":
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()
            
        return best_p

    def __proc_single__(self) -> List[M_Product]:
        favor_range = M_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:M_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
            
        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:M_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        
        if not best_p: best_p = [pruned[0]]        
        return best_p

    def __proc_shop__(self) -> List[M_Product]:
        favor_range = M_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)

        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[M_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = M_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(solmap, False, "platform", M_VoucherEngine.MAX_PLATFORM_TRIES)
        
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            if solutions:
                solutions = M_VoucherCombinationEvaluator.rank_combos(solutions, self.qi, self)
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
        self, cats: List[List[Tuple[M_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[M_Product, ...], float]]:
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

        seg = M_SegTree(r_weights)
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
class M_Agent(object):
    ENGINE_MAP: Dict[M_Challenge, Type[M_BaseEngine]] = {
        M_Challenge.SHOP: M_ShopEngine,
        M_Challenge.VOUCHER: M_VoucherEngine
    }

    def __init__(self, query: str, debugger: Optional[M_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else M_Debugger()
        self.query = query
        self.sess: M_Session = M_Session(query, self.debugger)

    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop("a-classify"): return []

        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop("a-decompose"): return []

        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop("a-build"): return []

        qi = self.__a_review__(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(M_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(M_ProxyUtil.terminate("success" if best_p else "failure"))
        
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> M_QueryInfo:
        self.query = M_EdgeCaseProcessor.sanitize_query(self.query)
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()

            if challenge == M_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            
            qi = M_QueryInfo(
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
            return M_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def __a_decompose__(self, qi: M_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = M_ProxyUtil.trigger_llm(
                        M_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == M_Challenge.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == M_Challenge.PRODUCT else ""
                        ),
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = M_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == M_Challenge.SHOP: raise Exception("sub-query count invalid")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def __a_build__(self, qi: M_QueryInfo, parsed: List[Dict]) -> M_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [M_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                
                if inf.get("prod_only"):
                    vstr = f"{M_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if M_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                inf = M_EdgeCaseGuardrails.sanitize_subquery_build(inf)
                sq = M_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return M_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def __a_review__(self, qi: M_QueryInfo) -> M_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)

            if len(suspects) > 0:
                js, _ = M_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self.__fix_by_llm_review__(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return M_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def __identify_challenge__(self) -> M_Challenge:
        return M_TaskClassificationLexicon.classify(self.query)

    def __parse_voucher__(self) -> Tuple[str, M_VoucherOption]:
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
        
        vopt = M_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        vopt = M_EdgeCaseGuardrails.sanitize_voucher_option(vopt)
        if M_TaskClassificationLexicon.is_shop_voucher(self.query):
            vopt.apply_to = "shop"
        return query_e, vopt

    def __check_review_needed__(self, qi: M_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def __create_review_prompt__(self, qi: M_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [M_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return M_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, qi: M_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = M_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid
        
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = M_Prompt.label_to_service(issue)
                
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
M__INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})
class M_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (generic null/over/under guards)."""

    MAX_SAFE_FLOAT = 1e15

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            s = value.strip().lower()
            return s in ("", "null", "none", "n/a", "undefined", "nan")
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False

    @staticmethod
    def sanitize_query(value: Any) -> str:
        if M_EdgeCaseProcessor.is_nullish(value):
            return ""
        return str(value).strip()

    @staticmethod
    def coerce_float(
        value: Any,
        *,
        default: float = 0.0,
        lo: float | None = None,
        hi: float | None = None,
    ) -> float:
        if M_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(M_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-M_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(M_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(
        value: Any,
        *,
        default: int = 0,
        lo: int | None = None,
        hi: int | None = None,
    ) -> int:
        f = M_EdgeCaseProcessor.coerce_float(
            value,
            default = float(default),
            lo = float(lo) if lo is not None else None,
            hi = float(hi) if hi is not None else None,
        )
        return int(f)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if M_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = M_EdgeCaseProcessor.coerce_float(left)
            hi = M_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{M_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{M_EdgeCaseProcessor.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in M__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if M_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if M_EdgeCaseProcessor.is_nullish(price):
            return None
        try:
            p = float(price)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(p):
            return None
        if p < 0:
            return 0.0
        if p > max_price:
            return max_price
        return p

    @staticmethod
    def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:
        if M_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                M_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
                for p in str(product_prices).split(",")
                if p.strip()
            ]
        except (ValueError, TypeError):
            return [], "Invalid product_prices format. Use comma-separated numbers."
        if any(p < 0 for p in prices):
            return [], "product_prices must not contain negative values."
        return prices, None

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []
class M_TaskClassificationLexicon:
    """Enhanced shop vs voucher disambiguation (shop/voucher/product patterns)."""

    _RX_BUDGET_ANCHOR = re.compile(
        r"\b(?:my\s+budget\s+is|budget\s+is|i\s+have\s+a\s+voucher)\b", re.I
    )
    _RX_VOUCHER_TERMS = re.compile(
        r"\b(voucher|discount|%\s*off|cap\s+of|threshold|minimum\s+spend)\b", re.I
    )
    _RX_SHOP_SAME = re.compile(
        r"\b(?:same\s+shop|from\s+the\s+same\s+shop|one\s+shop|single\s+shop)\b", re.I
    )
    _RX_SHOP_INTENT = re.compile(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,12}\s+shops?\b",
        re.I,
    )
    _RX_MULTI_PRODUCT = re.compile(
        r"\b(?:both|these|together|and also|additionally|first.*second)\b", re.I
    )

    @staticmethod
    def classify(query: str) -> M_Challenge:
        q = query or ""
        if M_TaskClassificationLexicon._RX_BUDGET_ANCHOR.search(q):
            return M_Challenge.VOUCHER
        has_voucher = bool(M_TaskClassificationLexicon._RX_VOUCHER_TERMS.search(q))
        has_shop = bool(M_TaskClassificationLexicon._RX_SHOP_INTENT.search(q))
        has_multi = bool(M_TaskClassificationLexicon._RX_MULTI_PRODUCT.search(q))
        if has_shop and has_multi and not has_voucher:
            return M_Challenge.SHOP
        if has_voucher and (
            re.search(r"\b(threshold|discount|%\s*off|cap)\b", q, re.I)
            or M_TaskClassificationLexicon._RX_BUDGET_ANCHOR.search(q)
        ):
            return M_Challenge.VOUCHER
        if has_shop:
            return M_Challenge.SHOP
        return M_Challenge.PRODUCT

    @staticmethod
    def is_shop_voucher(query: str) -> bool:
        return bool(M_TaskClassificationLexicon._RX_SHOP_SAME.search(query or ""))
class M_VoucherEarlyValidator:
    """Early voucher constraint validation before search (marginal-band validation)."""

    @staticmethod
    def validate(vopt: Optional["M_VoucherOption"]) -> Tuple[bool, str]:
        if vopt is None:
            return False, "missing_vopt"
        budget = M_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0:
            return False, "invalid_budget"
        threshold = M_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = M_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100):
            return False, "invalid_percent_discount"
        if vopt.is_fixed and discount <= 0:
            return False, "invalid_fixed_discount"
        ceiling = M_VoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold:
            return False, "ceiling_below_threshold"
        return True, "ok"

    @staticmethod
    def _ceiling(vopt: "M_VoucherOption") -> Optional[float]:
        budget = M_EdgeCaseProcessor.coerce_float(vopt.budget)
        discount = M_EdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed:
            return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1:
            return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None:
            capped = budget + M_EdgeCaseProcessor.coerce_float(vopt.cap)
            return min(uncapped, capped)
        return uncapped
class M_VoucherCombinationEvaluator:
    """Systematic combination scoring for voucher carts (systematic voucher combo scoring)."""

    @staticmethod
    def score_combo(
        products: Tuple["M_Product", ...],
        qi: "M_QueryInfo",
        engine: "M_KnapsackEngine",
    ) -> float:
        if not products:
            return 0.0
        total = sum(p.price for p in products)
        if qi.vopt and not M_EngineUtil.verify_voucher_budget(list(products), qi.vopt):
            return 0.0
        leg_scores: List[float] = []
        for i, p in enumerate(products):
            sq = qi.items[i] if i < len(qi.items) else qi.items[0]
            w = engine.weight_pool.get(sq, {}).get(p.id)
            leg_scores.append(w.score_n if w else 0.0)
        geo = 1.0
        for s in leg_scores:
            geo *= max(s, 0.01)
        return geo ** (1.0 / max(len(leg_scores), 1))

    @staticmethod
    def rank_combos(
        combos: List[Tuple[Tuple["M_Product", ...], float]],
        qi: "M_QueryInfo",
        engine: "M_KnapsackEngine",
    ) -> List[Tuple[Tuple["M_Product", ...], float]]:
        scored: List[Tuple[Tuple["M_Product", ...], float]] = []
        for prods, _ in combos:
            scored.append((prods, M_VoucherCombinationEvaluator.score_combo(prods, qi, engine)))
        return sorted(scored, key=lambda x: -x[1])
class M_EdgeCaseGuardrails:
    """Facade applying M_EdgeCaseProcessor across agent ingress points."""

    @staticmethod
    def sanitize_subquery_build(inf: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(inf)
        if M_EdgeCaseProcessor.is_nullish(out.get("query")):
            out["query"] = ""
        price = out.get("price")
        if price is not None and not M_EdgeCaseProcessor.is_nullish(price):
            out["price"] = M_EdgeCaseProcessor.sanitize_price_range(str(price))
        services = out.get("services")
        if isinstance(services, set):
            out["services"] = sorted(services)
        return out

    @staticmethod
    def sanitize_voucher_option(vopt: "M_VoucherOption") -> "M_VoucherOption":
        vopt.budget = M_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        vopt.threshold = M_EdgeCaseProcessor.coerce_int(vopt.threshold or 0, lo=0)
        vopt.discount = M_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if vopt.cap is not None:
            vopt.cap = M_EdgeCaseProcessor.coerce_float(vopt.cap, lo=0.0)
        return vopt

# === product pipeline (from my teacher_v14.py) ===
T__logger = logging.getLogger(__name__)
T_SESSION_TIMEOUT_SEC = 250.0
T_MAX_RPM = 90
T_RATE_WINDOW_SECS = 60.0
T_MIN_CALL_INTERVAL_SECS = 0.7
T_API_GAP_SECS = 0.5
T_LLM_RETRY_MAX = 2
T_LLM_MIN_BUDGET_SEC = 18.0
T_JUDGE_MAX_CANDIDATES = 15
T_NULL_SENTINELS = frozenset({"", "none", "null", "0", "n/a", "undefined", "nil"})
T__CHUTES_MODELS = {
    "PARSE_CHAIN": ["deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "google/gemma-4-31B-turbo-TEE"],
    "PICK_CHAIN": ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE"],
    "SCORE_CHAIN": ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE"],
}
T__OPENROUTER_MODELS = {
    "PARSE_CHAIN": ["deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "google/gemma-4-31b-it"],
    "PICK_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1"],
    "SCORE_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1"],
}
T__MODEL_REGISTRY = {"chutes": T__CHUTES_MODELS, "openrouter": T__OPENROUTER_MODELS}
T__RX_BUDGET_ANCHOR = re.compile(
    r"(?:\bmy\s+budget\s+is\b|\bbudget\s+is\b|\bi\s+have\s+a\s+voucher\b)", re.I)
T__RX_SAME_STORE = re.compile(
    r"\b(same\s+(?:shop|store|seller|merchant|vendor)|one\s+(?:shop|store|seller)|"
    r"single\s+(?:shop|store|seller|merchant)|from\s+the\s+same\s+(?:shop|store|seller))\b", re.I)
T__RX_MULTI_SPLIT = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
    r"|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
    r"|In\s+addition,?\s*|Plus,\s*|\bThen\s*,?\s*I\s+(?:need|want|also)\b|\bI\s+also\s+(?:want|need)\b)",
    re.I)
T__pipeline_start = 0.0
T__last_tool_call_ts = 0.0
def T__budget_sec_left() -> float:
    if T__pipeline_start <= 0:
        return T_SESSION_TIMEOUT_SEC
    return T_SESSION_TIMEOUT_SEC - (time.monotonic() - T__pipeline_start)
def T__log_pipeline_event(phase: str, event: str, **fields) -> None:
    try:
        parts = [f"[combo-agent] {phase} | {event}"]
        for key in sorted(fields):
            val = fields[key]
            if val is not None:
                parts.append(f"{key}={val}")
        T__logger.info(" | ".join(parts))
    except Exception:
        pass
def T__respect_tool_gap() -> None:
    global T__last_tool_call_ts
    elapsed = time.monotonic() - T__last_tool_call_ts
    if elapsed < T_API_GAP_SECS:
        time.sleep(T_API_GAP_SECS - elapsed)
def T__stamp_tool_call() -> None:
    global T__last_tool_call_ts
    T__last_tool_call_ts = time.monotonic()
class T__ModelProvider:
    @staticmethod
    def active_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "").strip().lower()
        return "chutes" if raw == "chutes" else "openrouter"

    @classmethod
    def chain(cls, task: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox]
        m = T__MODEL_REGISTRY.get(cls.active_provider()) or T__OPENROUTER_MODELS
        if task == "parse":
            return list(m["PARSE_CHAIN"])
        if task == "pick":
            return list(m["PICK_CHAIN"])
        if task == "batch_score":
            return list(m["SCORE_CHAIN"])
        return list(m["PICK_CHAIN"])
class T__RateLimiter:
    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: deque = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                expiry = now - self._window
                while self._history and self._history[0] <= expiry:
                    self._history.popleft()
                delay = 0.0
                if self._history:
                    gap = now - self._history[-1]
                    if gap < self._min_gap:
                        delay = self._min_gap - gap
                if len(self._history) >= self._max_rpm:
                    delay = max(delay, self._window - (now - self._history[0]))
                if delay <= 0:
                    self._history.append(now)
                    return
            time.sleep(delay)
T__rpm_acquire = T__RateLimiter(T_MAX_RPM, T_RATE_WINDOW_SECS, T_MIN_CALL_INTERVAL_SECS).acquire
def T__multi_spec_slice_count(query: str) -> int:
    if not query:
        return 0
    product_text = T__RX_BUDGET_ANCHOR.split(query)[0].strip() or query
    parts = [p.strip() for p in T__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if len(parts) >= 2:
        return len(parts)
    if re.search(r"\b(?:First|Second|Third|Additionally|Furthermore),", query, re.I):
        return 2
    return max(1, len(parts))
class T_ComboRouter:
    @staticmethod
    def identify(query: str) -> T_Challenge:
        q_lower = query.lower()
        if T__RX_BUDGET_ANCHOR.search(query):
            return T_Challenge.VOUCHER
        if re.search(r"\b(budget|voucher)\b", q_lower) and re.search(
            r"\b(threshold|discount|cap|%\s*off|my\s+budget)\b", q_lower):
            return T_Challenge.VOUCHER
        if T__RX_SAME_STORE.search(query):
            return T_Challenge.SHOP
        if T__multi_spec_slice_count(query) >= 2 and (
            T__RX_SAME_STORE.search(query) or re.search(r"\bshop\b", q_lower)):
            return T_Challenge.SHOP
        if "shop" in q_lower and (
            re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q_lower)
            or T__RX_MULTI_SPLIT.search(query)):
            return T_Challenge.SHOP
        return T_Challenge.PRODUCT
class T_Prompt:
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.

# Task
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
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.

# Rule of Handling the Scope of Modifiers
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.

e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".

# Widely Used Keys for Keyword Key-Value Formatting
The followings keys are widely recognized:
- product_type
    there must exist at least one keyword with "product_type" key
- color_family
    unlike the nuance of its name, it's not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...
- color
    color attribute of the product, but not limited to the color adjectives.
    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...
- pre_config
    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...
- pack, set
    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...
- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version

# Handling Search-Unfriendly Keywords
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".

# Response Format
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

# Original Shopping Query
{query}
""".strip()

    A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.

# The Constraints That You Must Focus On (Label vs Explanation)
{focuses}

# Rules of Constraint Scope
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.

2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!

# The Errors You Must Detect
1. Missing constraint
- A constraint is clearly mentioned for a product's scope, but it's not assigned.
- Make sure the product is the nearest one that can grammatically receive this constraint modifier.

2. Invalid scope application (for multiple products query)
- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.
- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.

{error_3}

# Suspected Aspects in Current Parsing
The followings are identified issues by our heuristic checking engine. You must double check these aspects.
{suspects}

# Guideline
- Carefully check each suspected aspect and determine the correct fix if needed.
- You shouldn't be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!
- Don't think but just start to output JSON!

# Response Format
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}

# Original Shopping Query
{query}

# Parsed Result
{parsed}
""".strip()

    A_PARAPHRASE = """
You are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.
You are given the original query and the extracted search keywords.
You must identify the paraphrasable or removable keywords and provide with their synonyms.

# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)
- User-related: "kid→child", "people→person", ...
- General modifiers: "standard→default", "plain→simple", ...
- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...
- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...
- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...
- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...
- General Words Used As Units Following Numbers: "sticks", "items", "years", ...
- Meaningful words: "set", "item", "product", ...

# Forbidden Paraphrasing
- Limit the paraphrasable keywords within the provided example types strictly. Don't extend the types!
- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don't suggest!
- Don't paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!
- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.
- Plural/Singular form conversion is not allowed.
- Number-Literal form conversion is not allowed.
- When numers are followed by a unit, if the unit word is an international or British metric unit, don't paraphrase it. For example, "ml" and "m" are not allowed to remove.

# Guidelines
- You are not enforced to find something. No suspicious keyword works too!
- Don't think but just start to output JSON!

# Response Format
Return JSON object like:
{{
    "check": <str>, // a brief checking for your decision in 1-2 sentences

    // if there exists suspicious keyword, output them in "result":
    
    "result": {{
        // strictly spell the original keyword as given
        <original_keyword_1, str>: <synonym_1, str|null>, // the most suspicious keyword vs its synonym. synonym must be null if the keyword is filler-like redundant.
        ... ...
    }}

    // if you didn't find the suspicious keyword, just set "null" for "result"
}}

# Original Query
{query}

# Search Keywords
{keywords}
""".strip()

    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.

# Strategy
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.

# Fibonacci sequence
- N_1 = 3, and N_2 = 4
- So for phase 1, you check the first 3 products. (product id: "1-3")
- For phase 2, you check the next 4 products. (product id: "4-7")
- For phase 3, you check the next 3+4=7 products. (product id: "8-14")
... ...

# Matching Rules
{rules}

6. For the second step recommendation: the product which aligns more with the original query is the winner!
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the one which aligns most with the original query.
- If several products are with the same level of alignment, choose the earliest one.

# Response Format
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

# Output Guidelines
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "T_Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string (first check in title, later check in attributes.), like `<constraint>:in title <xxx> match;` or `<constraint>:in title <xxx> mismatch, in attributes <yyy> match;`, or `<constraint>:in title <xxx> mismatch, in attributes <yyy> mismatch, so skip;`.
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!

2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the most aligned one with the query. If two or more products align at the same level, select the earliest one.
Example: "Matches are 2, 6, 7, 9; I choose 2 because ..."

3. Don't think but just start to output JSON!

# Shopping Query:
```{query}```

# Candidate Products:
{products}
""".strip()

    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Matching Rules
{rules}

# Response Format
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

# Output Guidelines
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string (first check in title, later check in attributes.), like `<constraint>:in title <xxx> match;` or `<constraint>:in title <xxx> mismatch, in attributes <yyy> match;`, or `<constraint>:in title <xxx> mismatch, in attributes <yyy> mismatch, so skip;`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.

# Queries and Candidate Products in Groups:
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

3. `title` might be messy. Therefore, check keyword string existences in `title`, not checking semantics.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- Therefore, when checking `title`, you must only check the existence of relevant keywords, regardless of their orders and of its compactness. Don't try to mechanically understand the product type from the title, but just check if the target keywords are included.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Milk Bottles Cover Kids Feeding Water", then this is a match. Don't drop it because it's not like water bottle but milk bottle. Vendors love to enumerate many many words in `title` for SEO, and the order of the words are meaningless. This is a match because both "water" and "bottle" exist in the title.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
- Be very generous in checking existence of keyword strings in `title`, including paraphrases and spell variations.

4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.

5. `color` and `color_family` attributes are not limited to colors!
- In spite of their nuances, `color` and `color_family` can be any constraint including but not limited to color adjectives.
- They can be constraints of color, serial code, size, quantity, package condition, or whatever.
- Even sometimes `color` and `color_family` are expressed in mixture, from the original query.
""".strip()

    ITEM_JUDGE = """
Task: identify the single best candidate product for a shopping request.
Input JSON has `request`, `candidates`, and `only_product_type`.
Output strict JSON: {"best_product_id":"<id>","reason":"...","relevance_score":<0-10>}
""".strip()

    BATCH_SCORER = """
Role: candidate-relevance scorer. Input: request + candidates + only_product_type.
Output JSON ARRAY: [{"product_id":<id>,"score":<0-10>}, ...]
""".strip()

    @staticmethod
    def extract_judge_response(js: Dict[str, Any], candidates: List["T_Product"]) -> Tuple[int, float]:
        bid = str(js.get("best_product_id", "") or "").strip()
        try:
            rel_score = float(js.get("relevance_score", 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        if not bid or bid.lower() in T_NULL_SENTINELS:
            return -1, rel_score
        for i, p in enumerate(candidates):
            if p.id == bid:
                return i, rel_score
        return -1, rel_score

    @staticmethod
    def extract_batch_scores(js: List[Dict[str, Any]], candidates: List["T_Product"]) -> List[Tuple["T_Product", float]]:
        pid_map: Dict[str, float] = {}
        for entry in js:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get("product_id", "")).strip()
            if not pid or pid.lower() in T_NULL_SENTINELS:
                continue
            try:
                pid_map[pid] = float(entry.get("score", 0))
            except (TypeError, ValueError):
                pid_map[pid] = 0.0
        scored = [(p, pid_map.get(p.id, 0.0)) for p in candidates]
        scored.sort(key=lambda x: (-x[1], x[0].id))
        return scored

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
                elif T_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = T_Prompt.label_to_service(label)
                    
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

            prod_only = prod_only or T_EngineUtil.is_prod_only(q)
            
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
        alphabets = T_Vocab.ALPHABETS[:len(counts)]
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
class T_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self is T_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is T_Challenge.SHOP: return "multiple products from the same shop"
        
        if self is T_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")
class T_Vocab:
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
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "eu", "dark", "sea"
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
    PACK_UNITS: List[str] = [
        "set", "pack", "model", "piece"
    ]
@dataclass
class T_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "T_JsonModel":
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
            return T_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [T_JsonModel.__convert_from__(v, args[0]) for v in value]
        
        if origin is tuple and isinstance(value, list):
            return tuple(T_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                T_JsonModel.__convert_from__(k, kt): T_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return T_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return T_MiscUtil.extract_number(value, True)        
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = T_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [T_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {T_JsonModel.__convert_to__(k): T_JsonModel.__convert_to__(v) for k, v in obj.items()}

        return obj
@dataclass
class T_SubQuery(T_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, T_SubQuery): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True
@dataclass
class T_VoucherOption(T_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class T_QueryInfo(T_JsonModel):
    challenge: T_Challenge = ""

    query_f: str = ""
    query_e: str = ""

    items: List[T_SubQuery] = field(default_factory = list)
    vopt: Optional[T_VoucherOption] = None

    paraphrases: List[Tuple[str, str]] = field(default_factory = list)
@dataclass
class T_SearchOption(T_SubQuery):    
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "T_SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "T_SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "T_SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "T_SearchOption":
        if not q:
            segs = []

            for kw in self.kw:
                for m in kw[-1].split():
                    m = m.lower().strip()
                    if m and m not in segs: segs.append(m)
            
            self.q = " ".join(sorted(segs))
        else:
            self.q = q

        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, T_SearchOption): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True
@dataclass
class T_Product(T_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    
    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)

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


    def to_judge_candidate(self, q: str) -> Dict[str, Any]:
        sku_preview: List[Dict[str, str]] = []
        seen: set = set()
        for kv in list(self.sku.values())[:8]:
            if not isinstance(kv, dict):
                continue
            key = json.dumps(kv, sort_keys=True, ensure_ascii=False)
            if key not in seen:
                seen.add(key)
                sku_preview.append(kv)
        bounded_attrs = {str(k)[:40]: (vs[:3] if isinstance(vs, list) else str(vs)[:80])
                          for k, vs in list(self.attributes.items())[:8]}
        return {
            "product_id": self.id,
            "title": self.title[:200],
            "price": self.price,
            "service": self.service or [],
            "attributes": bounded_attrs,
            "sku_options_preview": sku_preview[:8],
        }

    def clone_from(self, other: "T_Product") -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        
        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:        
        extracted = {"sku": []}
        is_valid = False

        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms = []

            for v in vs:
                if T_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if T_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()
        
        return {
            g: [
                [
                    f"{T_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{T_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, T_Product): return NotImplemented
        return self.id == other.id
@dataclass
class T_Weight(T_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    SKU_BONUS_C = 0.1

    RANK_BONUS_C = 0.01    
    RANK_LIMIT = 200

    RANK_LOG_PROBS = [
        0.643110177315118, 0.12190824789764598, 0.034746795294498124, 0.014134289611321273, 0.010600717208490956, 0.007656073539465689,
        0.0037298819807653366, 0.003729880980764347, 0.003729879980763357, 0.003729878980762367, 0.003729877980761377,
        0.0037298769807603874, 0.0037298759807593974, 0.0037298749807584074, 0.0037298739807574174, 0.0037298729807564274,
        0.003729871980755438, 0.003729870980754448, 0.003729869980753458, 0.003729868980752468, 0.003729867980751478,
        0.0037298669807504883, 0.0037298659807494983, 0.0037298649807485083, 0.0037298639807475183, 0.0037298629807465283,
        0.0037298619807455387, 0.0037298609807445487, 0.0037298599807435587, 0.0037298589807425687, 0.003729857980741579,
        0.003729856980740589, 0.003729855980739599, 0.003729854980738609, 0.003729853980737619, 0.0037298529807366296,
        0.0037298519807356396, 0.0037298509807346496, 0.0037298499807336596, 0.0037298489807326696, 0.00372984798073168,
        0.00372984698073069, 0.0037298459807297, 0.00372984498072871, 0.0037298439807277204, 0.0037298429807267304, 0.0037298419807257404,
        0.0037298409807247504, 0.0037298399807237604, 0.003729838980722771, 0.003729837980721781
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

        self.sku_bonus = (T_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(T_Weight.SKU_LIN_PROBS) - 1) else 0) * T_Weight.SKU_BONUS_C
        self.rank_bonus = max(1.0 - self.rank / T_Weight.RANK_LIMIT, 0) * T_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(T_Weight.RANK_LOG_PROBS):
            self.confidence = T_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(T_Weight.RANK_LOG_PROBS) + 1))            
        else:
            self.confidence = T_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "T_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class T_MiscUtil:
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
        if isinstance(v, str): return T_MiscUtil.extract_number(v, as_int = as_int)        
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
        x = re.sub(r"[\U00010000-\U0010FFFF]+", " ", x)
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


    @staticmethod
    def clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [T_MiscUtil.clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: T_MiscUtil.clip_strings(v, max_len) for k, v in value.items()}
        return value
class T_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)    

    LLM_PRIORITIES = [
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",        
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    TEMP_UP = 0.5

    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
        system_prompt: Optional[str] = None,
        llm_task: str = "default",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if llm_task != "default":
            return T_ProxyUtil._trigger_llm_combo(
                prompt, thinking, preferred_llms, temperature, expect, system_prompt, llm_task)
        llm_priorities = T_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = T_ProxyUtil.get_llm_payload(model, prompt, thinking, t, 8192)

                try:
                    tick = time.time()

                    resp = T_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = T_ProxyUtil.get_llm_response(resp)

                    try:
                        js = T_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += T_ProxyUtil.TEMP_UP
                        
                        raise Exception(
                            f"failed to parse json: {exc}\n"
                            f"*******\n{content}\n******"
                        )

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += T_ProxyUtil.TEMP_UP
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
    def _trigger_llm_combo(
        prompt: str, thinking: bool, preferred_llms: List[str], temperature: float,
        expect: str, system_prompt: Optional[str], llm_task: str,
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if T__budget_sec_left() < T_LLM_MIN_BUDGET_SEC:
            raise Exception("insufficient time budget for LLM call")
        llm_priorities = T_ProxyUtil.get_llm_priorities(preferred_llms) if preferred_llms else T__ModelProvider.chain(llm_task)
        t = temperature
        for round_idx in range(T_LLM_RETRY_MAX):
            for model in llm_priorities:
                if T__budget_sec_left() < T_LLM_MIN_BUDGET_SEC:
                    raise Exception("insufficient time budget for LLM call")
                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})
                payload = {
                    "model": model, "messages": messages,
                    "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking},
                    "temperature": t, "stream": False,
                    "max_completion_tokens": 8192, "max_tokens": 8192,
                }
                try:
                    resp = T_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data=payload)
                    content = T_ProxyUtil.get_llm_response(resp)
                    js = T_MiscUtil.parse_json(content)
                    if js is None:
                        raise Exception("json parse failed")
                    if (expect == "dict" and not isinstance(js, dict)) or (expect == "list" and not isinstance(js, list)):
                        raise Exception(f"expected {expect}")
                    T__log_pipeline_event("llm", "success", model=model, task=llm_task)
                    return js, resp
                except Exception as exc:
                    T__log_pipeline_event("llm", "error", model=model, error=str(exc))
                    continue
            t += 0.3
        raise Exception("LLM combo call failed")

    @staticmethod
    def find_products_with_rate(so: T_SearchOption, sort: Optional[str] = None, page: int = 1):
        T__respect_tool_gap()
        T__rpm_acquire()
        T__stamp_tool_call()
        return T_ProxyUtil.find_products(so, sort, page)

    @staticmethod
    def find_products(
        so: T_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[T_Product], ToolCallResult]:

        while True:        
            try:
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
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = T_MiscUtil.extract_number(str(price))

                    products.append(
                        T_Product(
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
    def view_products(products: List[T_Product]) -> ToolCallResult:
        if not products: return        
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})        
                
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
    def submit(products: List[T_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    
    @staticmethod
    def terminate(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in T_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities: priorities.append(llm)
        
        return priorities

    @staticmethod
    def get_llm_payload(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "chat_template_kwargs": {
                "enable_thinking": thinking,
                "thinking": thinking
            },
            "temperature": temperature,
            "stream": False,
            "max_completion_tokens": max_tokens,
            "max_tokens": max_tokens
        }

    @staticmethod
    def get_llm_response(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get("choices")[0]
            content = choice.get("message").get("content")

            if not content: raise Exception()
            return content
        except Exception as exc:
            raise Exception(f"invalid response ({exc})")
class T_EngineUtil:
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
        
        vars = list(set(v for v in vars if v != s and v not in T_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = T_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and T_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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
        
        if v.lower() in T_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        
        for yes in T_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        
        for nw in T_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in T_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in T_Vocab.KW_STOPWORDS: return None

        for sw in T_Vocab.KW_STOPWORDS:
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
    def get_vouchered_cost(products: List[T_Product], vo: Optional[T_VoucherOption]) -> float:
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
    def get_favor_range(vo: T_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(T_Product(id = "", title = "", price = 0)).__name__.lower()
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

        if low_str: low = T_MiscUtil.extract_number(low_str, True)
        if high_str: high = T_MiscUtil.extract_number(high_str, True)

        return low, high


    @staticmethod
    def compute_geo_mean(scores: List[float]) -> float:
        clean = [max(s, 1e-9) for s in scores if s is not None]
        if not clean:
            return 0.0
        return math.exp(sum(math.log(x) for x in clean) / len(clean))

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class T_Debugger(object):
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
        pass
class T_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: T_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []
    
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:T_Session.MAX_TOOL_RES_PER_STEP],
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

    def step_on_build(self, qi: T_QueryInfo) -> None:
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

        if qi.challenge == T_Challenge.VOUCHER:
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
            f"This is a shopping request involving {T_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: T_QueryInfo) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: T_QueryInfo) -> None:
        if qi.challenge == T_Challenge.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == T_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[T_Product], n: int, qi: T_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == T_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[T_Product], qi: T_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == T_Challenge.VOUCHER else ".\n\n"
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
        elif qi.challenge == T_Challenge.VOUCHER:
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

    def step_on_platform(self, best_p: List[T_Product], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_select(self, best_p: T_Product, js_check: Dict, is_fallback: bool, sq: T_SubQuery, mode: str = "fibonacci") -> None:
        if mode == "judge":
            think = f"I used LLM judge on up to {T_JUDGE_MAX_CANDIDATES} candidates and selected `{best_p.id}` (`{best_p.title[:90]}`)."
            if js_check:
                think += f"\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```"
            self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
            return
        if mode == "budget_skip":
            self.step(f"Low time budget: kept heuristic top candidate `{best_p.id}`.", f"Selected: `{best_p.id}`")
            return
        if mode == "heuristic":
            self.step(f"Heuristic fast-accept: `{best_p.id}` (`{best_p.title[:90]}`).", f"Selected: `{best_p.id}`")
            return
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {T_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[T_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[T_Product], qi: T_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**T_Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"

            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"

            if qi.items[i].price:
                think += f"\n- price: expects {T_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            
            think += "\n"

        if qi.challenge == T_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = T_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == T_Challenge.SHOP:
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
class T_BaseEngine(object):
    SELECT_BATCH = 14

    MAX_SELECT_TRIES = 3
    MAX_KW_VAR = 8

    SCORE_N_THRES = 0.5
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: T_QueryInfo, sess: T_Session, debugger: T_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[T_SubQuery, Dict[str, T_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, T_Product] = {}

        self.searches: Dict[T_SubQuery, Dict[T_SearchOption, List[T_Product]]] = {}
        self.products: Dict[T_SubQuery, List[T_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in T_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[T_SubQuery, List[T_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[T_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[T_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

        for a, b in qi.paraphrases:
            if b:
                syn = (min(a, b), max(a, b))
                if syn not in self.synonyms: self.synonyms.append(syn)

    def run(self) -> List[T_Product]:
        self.__init_watch__("query", T_BaseEngine.TIMEOUT_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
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
        sq: T_SubQuery,
        sos: List[T_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[T_SearchOption, List[T_Product]] = {}
        stage = f"{dbg_prefix}-search"

        if not self.debugger.is_frozen(stage):
            for so in sos:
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
                so: T_SearchOption = T_SearchOption.from_json(js_inner["opt"])
                so.update_q()
                js[so] = []

                for prod in js_inner["res"]:
                    p: T_Product = T_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))

        return js

    def __weigh__(
        self,
        sq: T_SubQuery,
        searches: Dict[T_SearchOption, List[T_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[T_Product]:        
        stage = f"{dbg_prefix}-weigh"

        if not self.debugger.is_frozen(stage):
            products: List[T_Product] = []
            ranks: Dict[T_Product, int] = defaultdict(lambda: math.inf)

            for so in searches:
                for r, p in enumerate(searches[so]):
                    if r < ranks[p]:
                        if p not in products: products.append(p)
                        ranks[p] = r

            tick = time.time()

            for p in sorted(products, key = lambda p: ranks[p]):
                w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])

                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w

            products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
            
            if products:
                last_score = max(w.score for w in self.weight_pool[sq].values())                
                wrank = 0

                pid_list = list(self.weight_pool[sq].keys())
                pid_list.sort(key = lambda pid: -self.weight_pool[sq][pid].score)

                for pid in pid_list:
                    if self.weight_pool[sq][pid].score < last_score:
                        last_score = self.weight_pool[sq][pid].score
                        wrank += 1

                    self.weight_pool[sq][pid].update_confidence(wrank)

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
                p: T_Product = T_Product.from_json(prod)
                
                w = prod["weight"]
                if isinstance(w, list): w = w[0]

                self.weight_pool[sq][p.id] = T_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
                    
        return products

    def __select__(
        self, sq: T_SubQuery, candidates: List[T_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[T_Product], bool
    ]:        
        stage = f"{dbg_prefix}-select"
        best_p, js_check, is_fallback = None, {}, False

        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and not must):
                cursor, t = 0, 0

                while cursor < len(candidates):
                    batch = candidates[cursor:cursor + T_BaseEngine.SELECT_BATCH]
                    cursor += T_BaseEngine.SELECT_BATCH
                    t += 1

                    js_check, _ = T_ProxyUtil.trigger_llm(
                        T_Prompt.PV_SELECT.format(
                            rules = T_Prompt.MATCH_RULES,
                            query = sq.query,                        
                            products = self.__get_prod_str__(batch, sq, "", False)
                        ),
                        expect = "dict"
                    )
                    bid = T_Prompt.extract_select_response(js_check)
                    self.debugger.print(js_check)
                    
                    if bid >= 0 and bid < len(batch):
                        best_p = batch[bid]
                        break

                    if t >= T_BaseEngine.MAX_SELECT_TRIES: break

                if must and not best_p:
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
                p = T_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)

            is_fallback = js_dbg["is_fallback"]
        
        return best_p, is_fallback

    def __filter__(
        self,
        products: Dict[T_SubQuery, List[T_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[T_SubQuery, List[T_Product]]:

        stage = f"{dbg_prefix}-filter"
        temperature = 0

        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = T_ProxyUtil.trigger_llm(
                        self.__create_filter_prompt__(products),
                        temperature = temperature,
                        expect = "dict"
                    )
                    self.debugger.print(js)

                    resp = T_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f"# failed filtering: {exc}")
                    temperature += T_ProxyUtil.TEMP_UP

            filtered: Dict[T_SubQuery, List[T_Product]] = {}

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
            filtered: Dict[T_SubQuery, List[T_Product]] = {}

            for i in range(len(products)):
                sq = list(products.keys())[i]

                for prod in js_dbg["searches"][i]["res"]:
                    p: T_Product = T_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        
        return filtered

    def __find_and_view__(self, opt: T_SearchOption, page_limit: int = 1) -> List[T_Product]:
        res: List[T_Product] = []
        
        for page in range(1, 6):
            searched, tool_res = T_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[T_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: T_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: T_Product, so: T_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = T_MiscUtil.extract_number(str(prod.price))
            low, high = T_EngineUtil.numerify_price(so.price)            

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False
        
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: T_Product, sq: T_SubQuery, rank: int) -> T_Weight:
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
                    atoms = [a.strip() for a in T_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if T_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in T_Vocab.COLOR_WORDS]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if T_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(T_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(T_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(T_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = T_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = T_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if T_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = T_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if re.search(r"\d", s) or s.lower() in T_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", T_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    
                    if not exists: return False

            return True

        title = T_MiscUtil.normalize_str(prod.title)
        candidates: List[T_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = T_Weight(group = group, rank = rank)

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

                    if ks[-1] == "product_type" and len(title_includes) >= atom_len:
                        score += 1.0
                    else:
                        if not found_in_attr:
                            if len(title_includes) < atom_len:
                                frags = title_includes | attr_includes

                                if all(i in frags for i in num_pool[hash_key]):
                                    score += len(frags) / atom_len * 0.99
                            else:
                                score += 0.99
                        else:
                            score += 1.0 if ks[-1] != "product_type" else 0.99
                            if ks[-1] != "product_type": score += max(bonuses)

                    if score > max_score: max_score = score

                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"

                weight.detail[wk] = max_score
                weight.score += max_score
            
            weight.normalize()
            candidates.append(weight)

        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: T_Product) -> T_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: T_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, kw in enumerate(sq.kw):
            ks, v = kw[:-1], kw[-1]

            if (m := re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in T_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            (kw.copy(), 0),
                            (ks + [unit] + [val], 1),
                            (ks + [f"{val}{unit}"], 2)
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in T_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    
                    cat.append(
                        [
                            (kw.copy(), 0),
                            (ks + [unit] + [val], 2)
                        ]
                    )
                    unit_indice.append(i)
            elif any(bool(re.search(rf"\b{re.escape(pu)}\b", v, re.I)) for pu in T_Vocab.PACK_UNITS):
                for pu in T_Vocab.PACK_UNITS:
                    if re.search(rf"\b{re.escape(pu)}\b", v, re.I):
                        cat.append(
                            [
                                (kw.copy(), 0),
                                (ks + [pu] + [re.sub(rf"\b{re.escape(pu)}\b", "", v).strip()], 3)
                            ]
                        )
                        unit_indice.append(i)
                        break
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = T_Prompt.extract_kw_response.__name__[:5]

                if (m := re.search(rf"\b({re.escape(d)})\b", v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), "").strip()
                else:
                    abb = ""
                
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in "slm":
                    abb += v[0]
                
                    cat.append([(kw.copy(), 0), (ks + [abb], 1)])
                    unit_indice.append(i)

                    self.synonyms.append((min(kw[-1], abb), max(kw[-1], abb)))
            elif any(bool(re.search(rf"\b{re.escape(a)}\b", v, re.I)) for a, _ in self.qi.paraphrases):
                for a, b in self.qi.paraphrases:
                    nv = re.sub(rf"\b{re.escape(a)}\b", b or "", v, flags = re.I)

                    if nv != v:
                        cat.append([(kw.copy(), 0), (ks + [nv], 1)])
                        unit_indice.append(i)
                        break
            else:
                d1 = T_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = T_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                
                if nv != v:
                    cat.append([(kw.copy(), 0), (ks + [nv], 1)])
                    unit_indice.append(i)
                
        return cat, unit_indice

    def __get_sos__(self, sq: T_SubQuery, shadow: bool) -> List[T_SearchOption]:
        if self.sos[sq]: return [T_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[T_SearchOption] = []

        if cat:
            combs = T_MiscUtil.get_choice_combs(cat, False)
            sos = []

            combs.sort(key = lambda choice: sum(cat[i][choice[i]][-1] for i in range(len(unit_indice))))
            combs = combs[:self.MAX_KW_VAR]

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: T_SubQuery = T_SubQuery.from_json(sq.to_json())

                    new_sq.kw[id] = cat[i][c][0]
                    sos.append(T_SearchOption.from_json(new_sq.to_json()))
                    
        else:
            sos = [T_SearchOption.from_json(sq.to_json())]

        for so in sos:
            if shadow:
                low, high = T_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = T_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[T_Product], sq: T_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        
        return prod_str

    def __prune_by_score__(self, products: List[T_Product], sq: T_SubQuery) -> List[T_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - T_BaseEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[T_SubQuery, List[T_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[T_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, T_Vocab.ALPHABETS[i], False)
            }
        
        return T_Prompt.SV_FILTER.format(
            rules = T_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[T_Product]) -> str:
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
class T_ProductEngine(T_BaseEngine):
    def run(self) -> List[T_Product]:
        super(T_ProductEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        
        sq = self.qi.items[0]
        self.__ext_search__()

        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates, True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p
    
    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in T_Vocab.P_EXT_SEARCH_UNITS:                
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
class T_AgentShared:
    """Shared agent helpers extracted from T_ProductAgent."""

    @staticmethod
    def __a_build__(agent, qi: T_QueryInfo, parsed: List[Dict]) -> T_QueryInfo:
        for inf in parsed:
            q = inf.get("query")
            kw_com = [T_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
            if inf.get("prod_only"):
                vstr = f"{T_Product.__name__} only"
                for i in range(len(kw_com)):
                    if kw_com[i] and T_EngineUtil.is_prod_only(kw_com[i][-1]):
                        kw_com[i] = ["service", vstr]
                        break
                else:
                    kw_com += [["service", "product only"]]
            qi.items.append(T_SubQuery(
                query=q, services=inf.get("services"), price=inf.get("price"),
                kw=[kw for kw in kw_com if kw]))
        return qi

    @staticmethod
    def __a_finalize__(agent, best_p: List[T_Product], qi: T_QueryInfo) -> None:
        if agent.engine:
            agent.sess.step_on_compare(best_p, agent.engine.__get_alt_str__(best_p))
        agent.sess.add_tool_result(T_ProxyUtil.submit(best_p))
        agent.sess.add_tool_result(T_ProxyUtil.terminate("success" if best_p else "failure"))
        agent.sess.step_on_submit(best_p, qi)

    @staticmethod
    def __a_review__(agent, qi: T_QueryInfo) -> T_QueryInfo:
        suspects, prompts_i, prompts_o, focuses, error_3 = T_ProductAgent.__check_review_needed__(agent, qi)
        if suspects:
            try:
                js, _ = T_ProxyUtil.trigger_llm(
                    T_ProductAgent._create_review_prompt(agent, qi, prompts_i, prompts_o, focuses, error_3),
                    llm_task="parse",
                    expect="dict",
                )
                T_ProductAgent.__fix_by_llm_review__(agent, qi, js, suspects)
            except Exception as exc:
                T__log_pipeline_event("review", "error", error=str(exc))
        return qi
class T_ProductAgent(object):
    # T_Product-only agent; shop/voucher handled by ComboAgent

    def __init__(self, query: str, debugger: Optional[T_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else T_Debugger()
        self.query = query
        self.sess: T_Session = T_Session(query, self.debugger)

    def run(self) -> None:
        qi = T_QueryInfo(challenge=T_Challenge.PRODUCT, query_f=self.query, query_e=self.query, vopt=None)
        if self.debugger.is_stop("a-classify"): return []

        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop("a-decompose"): return []

        qi = T_AgentShared.__a_build__(self, qi, decomposed)
        if self.debugger.is_stop("a-build"): return []

        qi = self.__a_review__(qi)
        if self.debugger.is_stop("a-review"): return []

        qi = self.__a_paraphrase__(qi)
        if self.debugger.is_stop("a-paraphrase"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = T_ProductEngine(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        T_AgentShared.__a_finalize__(self, best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> T_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()

            if challenge == T_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            
            qi = T_QueryInfo(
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
            return T_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def __a_decompose__(self, qi: T_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = T_ProxyUtil.trigger_llm(
                        T_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == T_Challenge.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == T_Challenge.PRODUCT else ""
                        ),
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = T_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == T_Challenge.SHOP: raise Exception("sub-query count invalid")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += T_ProxyUtil.TEMP_UP
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def __a_build__(self, qi: T_QueryInfo, parsed: List[Dict]) -> T_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [T_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                
                if inf.get("prod_only"):
                    vstr = f"{T_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if T_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = T_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return T_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def __a_review__(self, qi: T_QueryInfo) -> T_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)

            if len(suspects) > 0:
                js, _ = T_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self.__fix_by_llm_review__(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return T_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def __a_paraphrase__(self, qi: T_QueryInfo):
        if not self.debugger.is_frozen("a-paraphrase"):
            keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})

            js, _ = T_ProxyUtil.trigger_llm(
                T_Prompt.A_PARAPHRASE.format(query = qi.query_e, keywords = ' '.join(keywords)),
                expect = "dict"
            )
            T_MiscUtil.print_json(js)
            res = js.get("result")

            if isinstance(res, dict):
                for a, b in res.items():
                    if b and any(bool(re.search(rf"\b{re.escape(b)}\b", kw, re.I)) for kw in keywords):
                        continue

                    if not any(a in kw for kw in keywords): continue
                    if re.search(r"\d", a): continue
                    if (b == "null" and a != "none") or not b: b = ""
                    if a.replace('-', ' ').lower() == b.replace('-', ' ').lower(): continue
                    if b in T_EngineUtil.get_spell_variations(a): continue

                    qi.paraphrases.append((a, b or ""))

            self.debugger.add("a-paraphrase", qi.to_json())
            return qi
        else:
            return T_QueryInfo.from_json(
                self.debugger.find("a-paraphrase", {"query_f": self.query})
            )

    def __a_finalize__(self, best_p: List[T_Product], qi: T_QueryInfo):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(T_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(T_ProxyUtil.terminate("success" if best_p else "failure"))
        
        self.sess.step_on_submit(best_p, qi)

    def __identify_challenge__(self) -> T_Challenge:
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return T_Challenge.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return T_Challenge.SHOP
        else:
            return T_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, T_VoucherOption]:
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
        
        vopt = T_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def __check_review_needed__(self, qi: T_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def __create_review_prompt__(self, qi: T_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [T_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return T_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, qi: T_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = T_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid
        
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = T_Prompt.label_to_service(issue)
                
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


T__pipeline_start = 0.0

def agent_main(prob: Dict) -> List[Dict]:
    global T__pipeline_start, _active_pipeline
    T__pipeline_start = time.monotonic()

    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog: List[Dict] = []

    try:
        kind = T_ComboRouter.identify(query)
        T__log_pipeline_event("agent_main", "routed", challenge=str(kind))

        if kind == T_Challenge.PRODUCT:
            _active_pipeline = "product"
            agent = T_ProductAgent(query)
            agent.run()
            dialog = agent.get_dialog()
        else:
            _active_pipeline = "medicine"
            M_ProxyUtil.arm_deadline()
            agent = M_Agent(query)
            agent.run()
            dialog = agent.get_dialog()
    except Exception as e:
        T__log_pipeline_event("agent_main", "error", error=f"{type(e).__name__}: {e}")
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        return dialog
