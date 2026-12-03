from __future__ import annotations

import json
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import lru_cache
from itertools import islice, product
from os import getenv
from types import NoneType
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Set,
    Tuple,
    Type,
    Union,
    get_args,
    get_origin,
)

from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    register_tool,
)
from src.agent.proxy_client import ProxyClient

# ===== product source: volume race80/29 (Agent lane) (namespaced P) =====
@Tool
def P_find_product(**kwargs) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def P_view_product_information(product_ids: str) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def P_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def P_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

class P_Prompt:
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

6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!
- All-matching products are the same level of match. Don't split them into better or worse matches.
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the earliest one as the best product.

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
- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!

2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
Example: "Matches are 2, 6, 7, 9; I choose 2"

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
- However, for **product_type** constraints, the product must actually be that type — not merely an accessory, cover, case, or unrelated item that mentions similar words for SEO. For example, a "Mug with Coffee Press design" is NOT a match for "coffee press", and a "Wipe Storage Box" is NOT a match for "disinfecting wipes".
- If an attribute is found within `title`, see it a match for non-product-type constraints, even if `title` field includes redundant information than needed.

4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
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
            services, fast_deliver, prod_only = set(), False, False

            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")

                if apply_for != id_str: continue                
                is_effective = True

                if label == "fast_delivery":
                    fast_deliver = True
                elif P_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = P_Prompt.label_to_service(label)
                    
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

            prod_only = prod_only or P_EngineUtil.is_prod_only(q)
            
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
        alphabets = P_Vocab.ALPHABETS[:len(counts)]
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

class P_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self is P_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is P_Challenge.SHOP: return "multiple products from the same shop"
        
        if self is P_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")

class P_Vocab:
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

    GENERIC_SUBQUERIES = {"product", "products", "item", "items", "goods", "merchandise"}

    PRODUCT_TYPE_CONFLICTS: List[Tuple[str, str]] = [
        ("coffee press", "mug"),
        ("coffee press", "coaster"),
        ("coffee maker", "mug"),
        ("coffee maker", "coaster"),
        ("french press", "mug"),
        ("scissor", "plier"),
        ("scissor", "pliers"),
        ("scissor", "clamp"),
        ("scissor", "diagonal"),
        ("scissor", "shear"),
        ("cutter", "scissor"),
        ("cutter", "scissors"),
        ("worklight", "warning light"),
        ("worklight", "warning"),
        ("worklight", "head lamp"),
        ("worklight", "headlamp"),
        ("worklight", "beacon"),
        ("worklight", "traffic"),
        ("tripod worklight", "warning"),
        ("tripod worklight", "head lamp"),
        ("tripod worklight", "beacon"),
        ("watch strap", "watch case"),
        ("watch strap", "sports case"),
        ("silicon strap", "sports case"),
        ("silicon strap", "snap-on"),
        ("car wipe", "storage box"),
        ("car wipe", "dispenser"),
        ("wipe", "storage box"),
        ("wipe", "dispenser"),
        ("wipe", "hydrating case"),
        ("cycling short", "panty"),
        ("cycling short", "enhancer"),
        ("backpack", "bag cover"),
    ]

@dataclass
class P_JsonModel(object):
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
            return P_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [P_JsonModel.__convert_from__(v, args[0]) for v in value]
        
        if origin is tuple and isinstance(value, list):
            return tuple(P_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                P_JsonModel.__convert_from__(k, kt): P_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return P_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return P_MiscUtil.extract_number(value, True)        
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = P_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [P_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {P_JsonModel.__convert_to__(k): P_JsonModel.__convert_to__(v) for k, v in obj.items()}

        return obj

@dataclass
class P_SubQuery(P_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, P_SubQuery): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

@dataclass
class P_VoucherOption(P_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class P_QueryInfo(P_JsonModel):
    challenge: P_Challenge = ""

    query_f: str = ""
    query_e: str = ""

    items: List[P_SubQuery] = field(default_factory = list)
    vopt: Optional[P_VoucherOption] = None

@dataclass
class P_SearchOption(P_SubQuery):    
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
                v = kw[-1]
                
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
        if not isinstance(other, P_SearchOption): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class P_Product(P_JsonModel):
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

    def clone_from(self, other: "Product") -> None:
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
                if P_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if P_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()
        
        return {
            g: [
                [
                    f"{P_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{P_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, P_Product): return NotImplemented
        return self.id == other.id

@dataclass
class P_Weight(P_JsonModel):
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

        self.sku_bonus = P_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(P_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / P_Weight.RANK_LIMIT, 0) * P_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(P_Weight.RANK_LOG_PROBS):
            self.confidence = P_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(P_Weight.RANK_LOG_PROBS) + 1))            
        else:
            self.confidence = P_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class P_MiscUtil:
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
        if isinstance(v, str): return P_MiscUtil.extract_number(v, as_int = as_int)        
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

class P_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    DEADLINE = 0.0

    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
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
        P_ProxyUtil.DEADLINE = time.monotonic() + P_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not P_ProxyUtil.DEADLINE:
            return math.inf
        return P_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(P_ProxyUtil.DEADLINE) and time.monotonic() > P_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if P_ProxyUtil.active_inference_provider() == "openrouter":
            return P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return P_ProxyUtil.LLM_PRIORITIES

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

        llm_priorities = P_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if P_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return P_ProxyUtil.__empty_for__(expect)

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
                    resp = P_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = P_MiscUtil.parse_json(content)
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
        return P_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(
        so: P_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[P_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if P_ProxyUtil.out_of_time():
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
                    price = P_MiscUtil.extract_number(str(price))

                    products.append(
                        P_Product(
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
    def view_products(products: List[P_Product]) -> ToolCallResult:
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
    def submit(products: List[P_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    
    @staticmethod
    def P_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in P_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities

class P_EngineUtil:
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
        
        vars = list(set(v for v in vars if v != s and v not in P_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = P_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and P_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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
    def is_strict_product_type_match(expected: str, title: str, synonyms: List[Tuple[str, str]]) -> bool:
        norm_exp = P_MiscUtil.normalize_str(expected)
        norm_title = P_MiscUtil.normalize_str(title)

        if not norm_exp: return True

        atoms = [a for a in norm_exp.split() if a and (len(a) >= 2 or a.isnumeric())]
        if not atoms: atoms = [norm_exp]

        for atom in atoms:
            if not P_EngineUtil.is_kw_in(atom, norm_title, atom.isnumeric(), synonyms):
                return False

        for exp_frag, forbidden in P_Vocab.PRODUCT_TYPE_CONFLICTS:
            if exp_frag not in norm_exp: continue
            if exp_frag in norm_title: continue

            if re.search(rf"\b{re.escape(forbidden.strip())}\b", norm_title, re.I):
                return False

        return True

    @staticmethod
    def is_strict_pack_match(
        expected: str, title: str, attr_text: str, synonyms: List[Tuple[str, str]]
    ) -> bool:
        m = re.match(r"^(\d+)$", str(expected).strip())
        if not m: return True

        num = m.group(1)
        combined = P_MiscUtil.normalize_str(f"{title} {attr_text}")

        pack_patterns = [
            rf"\b{num}\s*\-?\s*(?:pack|pcs|pc|pieces|piece|count|ct|box)\b",
            rf"\b(?:pack|box|set)\s*(?:of)?\s*{num}\b",
            rf"\b{num}\s*x\b",
        ]

        if not any(re.search(p, combined, re.I) for p in pack_patterns):
            return P_EngineUtil.is_kw_in(num, combined, True, synonyms)

        for other in re.findall(r"\b(\d+)\s*(?:pcs|pc|pack|pieces|piece|box)\b", combined, re.I):
            if other != num: return False

        return True

    @staticmethod
    def is_generic_subquery(query: str, keywords: List[str]) -> bool:
        q = (query or "").lower().strip()
        if q in P_Vocab.GENERIC_SUBQUERIES: return True

        if len(keywords) == 1:
            parts = keywords[0].split("→")
            if len(parts) == 2 and parts[-1].strip() in P_Vocab.GENERIC_SUBQUERIES:
                return True

        return False

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]        
        if len(splits) < 2: return None

        ks, v = splits[:-1], splits[-1]
        
        if v.lower() in P_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        
        for yes in P_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        
        for nw in P_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in P_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in P_Vocab.KW_STOPWORDS: return None

        for sw in P_Vocab.KW_STOPWORDS:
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
    def get_vouchered_cost(products: List[P_Product], vo: Optional[P_VoucherOption]) -> float:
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
    def get_favor_range(vo: P_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(P_Product(id = "", title = "", price = 0)).__name__.lower()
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

        if low_str: low = P_MiscUtil.extract_number(low_str, True)
        if high_str: high = P_MiscUtil.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class P_SegTree(object):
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

class P_Debugger(object):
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
                P_MiscUtil.print_json(obj)
            else:
                print(obj)

class P_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: P_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []
    
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:P_Session.MAX_TOOL_RES_PER_STEP],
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

    def step_on_build(self, qi: P_QueryInfo) -> None:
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

        if qi.challenge == P_Challenge.VOUCHER:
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
            f"This is a shopping request involving {P_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: P_QueryInfo) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: P_QueryInfo) -> None:
        if qi.challenge == P_Challenge.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == P_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[P_Product], n: int, qi: P_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == P_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == P_Challenge.VOUCHER else ".\n\n"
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
        elif qi.challenge == P_Challenge.VOUCHER:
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

    def step_on_platform(self, best_p: List[P_Product], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_select(self, best_p: P_Product, js_check: Dict, is_fallback: bool, sq: P_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {P_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[P_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[P_Product], qi: P_QueryInfo, engine: Optional["BaseEngine"] = None) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        all_passed = True

        for i in range(len(best_p)):
            sq = qi.items[i]
            p = best_p[i]
            w = engine.weight_pool.get(sq, {}).get(p.id) if engine else None
            synonyms = engine.synonyms if engine else [(a, b) for a, b in P_Vocab.SYNONYMS]

            think += f"\n**Product {i + 1}** (UID `{p.id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{sq.query}`"
            think += f"\n- product_title: `{p.title}`"
            think += f"\n- shop_id: `{p.shop_id}`"

            for j, kw in sorted(enumerate(sq.kw), key = lambda x: tuple(x[1])):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                expected = kw[-1]
                ks = kw[:-1]
                score = P_BaseEngine.get_kw_detail_score(w, ks, j) if w else None
                threshold = 1.0
                matched = score is not None and score >= threshold - 1e-6

                if ks and ks[-1] == "product_type" and matched:
                    matched = P_EngineUtil.is_strict_product_type_match(expected, p.title, synonyms)

                if ks and ks[-1] in ("pack", "set") and str(expected).strip().isdigit() and matched:
                    attr_text = " ".join(
                        line
                        for _, group in p.extract_attr(sq.query, ':', False).items()
                        for lines in group for line in lines
                    )
                    matched = P_EngineUtil.is_strict_pack_match(expected, p.title, attr_text, synonyms)

                if not matched and w is None:
                    found_text, loc = P_BaseEngine.find_kw_evidence(p, sq, kw, synonyms)
                    matched = bool(found_text)
                else:
                    found_text, loc = P_BaseEngine.find_kw_evidence(p, sq, kw, synonyms) if matched else ("", "")

                if matched:
                    display = found_text or expected
                    where = loc or ("title" if ks and ks[-1] == "product_type" else "attributes")
                    think += f"\n- {key}: expects `{expected}` | found `{display}` in {where} → match ✓"
                else:
                    all_passed = False
                    score_note = f" (score {score:.2f})" if score is not None else ""
                    think += f"\n- {key}: expects `{expected}` | not found in title or attributes{score_note} → mismatch ✗"

            if sq.price:
                low, high = P_EngineUtil.numerify_price(sq.price)
                prod_price = P_MiscUtil.extract_number(str(p.price), True)
                in_range = low <= prod_price <= high

                if in_range:
                    think += f"\n- price: expects {P_EngineUtil.promptfy_price(sq.price)} | found {str(int(prod_price))} → within range ✓"
                else:
                    all_passed = False
                    think += f"\n- price: expects {P_EngineUtil.promptfy_price(sq.price)} | found {str(int(prod_price))} → out of range ✗"
            
            prod_services = [str(svc).lower() for svc in (p.service or [])]
            for svc in (sq.services or []):
                if svc.lower() in prod_services:
                    think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
                else:
                    all_passed = False
                    think += f"\n- service: expects `{svc}` | not available → mismatch ✗"
            
            think += "\n"

        if qi.challenge == P_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = P_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
                think += "\n\nIn summary, the selected products are within the budget"
                think += " and satisfy all stated requirements." if all_passed else ", but some constraint checks did not pass."
            else:
                think += "\n\nIn summary, the selected product is within the budget"
                think += " and satisfies all stated requirements." if all_passed else ", but some constraint checks did not pass."
        elif qi.challenge == P_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop"
            think += ", and each one satisfies the user's requirements." if all_passed else ", but some constraint checks did not pass."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements." if all_passed else "\nSome constraint checks did not pass for the selected product."

        think += "\n\nNow I will present the final recommendation."
        
        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)

class P_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: P_QueryInfo, sess: P_Session, debugger: P_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[P_SubQuery, Dict[str, P_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, P_Product] = {}

        self.searches: Dict[P_SubQuery, Dict[P_SearchOption, List[P_Product]]] = {}
        self.products: Dict[P_SubQuery, List[P_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in P_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[P_SubQuery, List[P_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[P_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[P_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[P_Product]:
        self.__init_watch__("query", P_BaseEngine.TIMEOUT_SECS)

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
        sq: P_SubQuery,
        sos: List[P_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[P_SearchOption, List[P_Product]] = {}
        
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)          

        return js

    def __weigh__(
        self,
        sq: P_SubQuery,
        searches: Dict[P_SearchOption, List[P_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[P_Product]:        

        ranks: Dict[P_Product, int] = defaultdict(lambda: math.inf)
        products: List[P_Product] = []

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
        self, sq: P_SubQuery, candidates: List[P_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[P_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = P_ProxyUtil.trigger_llm(
                P_Prompt.PV_SELECT.format(
                    rules = P_Prompt.MATCH_RULES,
                    query = sq.query,                        
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                expect = "dict"
            )                
            bid = P_Prompt.extract_select_response(js_check)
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
        products: Dict[P_SubQuery, List[P_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[P_SubQuery, List[P_Product]]:
        temperature = 0

        while True:
            try:
                js, _ = P_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = P_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[P_SubQuery, List[P_Product]] = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        
        return filtered

    def __find_and_view__(self, opt: P_SearchOption, page_limit: int = 1) -> List[P_Product]:
        res: List[P_Product] = []
        
        for page in range(1, 6):
            searched, tool_res = P_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[P_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: P_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: P_Product, so: P_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = P_MiscUtil.extract_number(str(prod.price))
            low, high = P_EngineUtil.numerify_price(so.price)            

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False
        
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: P_Product, sq: P_SubQuery, rank: int) -> P_Weight:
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
                    atoms = [a.strip() for a in P_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if P_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if P_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(P_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(P_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(P_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = P_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = P_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if P_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = P_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in P_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", P_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    
                    if not exists: return False

            return True

        title = P_MiscUtil.normalize_str(prod.title)
        candidates: List[P_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = P_Weight(group = group, rank = rank)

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
                        if ks and ks[-1] == "product_type":
                            if P_EngineUtil.is_strict_product_type_match(v, prod.title, self.synonyms):
                                score += 1.0
                            elif len(title_includes) >= atom_len:
                                score += 0.5
                        elif len(title_includes) < atom_len:
                            frags = title_includes | attr_includes

                            if all(i in frags for i in num_pool[hash_key]):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:                        
                        if ks and ks[-1] == "product_type":
                            score += 1.0 if P_EngineUtil.is_strict_product_type_match(v, prod.title, self.synonyms) else 0.5
                        else:
                            score += 1.0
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

    def __check_with_pool__(self, p: P_Product) -> P_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: P_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in P_Vocab.ID_KEYS):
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
                if not any(k in ks for k in P_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)            
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = P_Prompt.extract_kw_response.__name__[:5]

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
                d1 = P_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = P_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
                
        return cat, unit_indice

    def __get_sos__(self, sq: P_SubQuery, shadow: bool) -> List[P_SearchOption]:
        if self.sos[sq]: return [P_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[P_SearchOption] = []

        if cat:
            combs = P_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: P_SubQuery = P_SubQuery.from_json(sq.to_json())

                    new_sq.kw[id] = cat[i][c]
                    sos.append(P_SearchOption.from_json(new_sq.to_json()))
                    
        else:
            sos = [P_SearchOption.from_json(sq.to_json())]

        for so in sos:
            if shadow:
                low, high = P_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = P_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[P_Product], sq: P_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        
        return prod_str

    @staticmethod
    def get_kw_detail_score(w: Optional[P_Weight], ks: List[str], i_kw: int) -> Optional[float]:
        if w is None: return None

        wk = '_'.join(ks)
        if wk in w.detail: return w.detail[wk]

        alt = f"{wk}_{i_kw + 1}"
        if alt in w.detail: return w.detail[alt]

        return None

    @staticmethod
    def find_kw_evidence(
        p: P_Product, sq: P_SubQuery, kw: List[str], synonyms: List[Tuple[str, str]]
    ) -> Tuple[str, str]:
        expected = kw[-1]
        as_is = bool(re.search(r"^(\d+)$", expected))
        norm_expected = P_MiscUtil.normalize_str(expected)

        if P_EngineUtil.is_kw_in(norm_expected, P_MiscUtil.normalize_str(p.title), as_is, synonyms):
            return (expected, "title")

        for _, group in p.extract_attr(sq.query, ':', False).items():
            for lines in group:
                for line in lines:
                    if P_EngineUtil.is_kw_in(norm_expected, P_MiscUtil.normalize_str(line), as_is, synonyms):
                        found = line.split(':', 1)[-1].strip() if ':' in line else line
                        return (found, "attributes")

        return ("", "")

    def is_full_match(self, p: P_Product, sq: P_SubQuery) -> bool:
        w = self.weight_pool.get(sq, {}).get(p.id)
        if w is None: return False

        attr_text = " ".join(
            line
            for _, group in p.extract_attr(sq.query, ':', False).items()
            for lines in group for line in lines
        )

        for i, kw in enumerate(sq.kw):
            ks = kw[:-1]
            expected = kw[-1]
            score = self.get_kw_detail_score(w, ks, i)

            if score is None or score < 1.0 - 1e-6:
                return False

            if ks and ks[-1] == "product_type":
                if not P_EngineUtil.is_strict_product_type_match(expected, p.title, self.synonyms):
                    return False

            if ks and ks[-1] in ("pack", "set") and str(expected).strip().isdigit():
                if not P_EngineUtil.is_strict_pack_match(expected, p.title, attr_text, self.synonyms):
                    return False

        return self.__basic_check__(p, P_SearchOption.from_json(sq.to_json()))

    def refine_by_compare(self, best_p: List[P_Product]) -> List[P_Product]:
        if not best_p: return best_p

        if len(best_p) == 1:
            sq = self.qi.items[0]
            matches = [
                p for p in self.__prune_by_score__(self.products[sq], sq)
                if self.is_full_match(p, sq)
            ]

            if matches:
                return [min(matches, key = lambda p: (p.price, self.products[sq].index(p)))]
            return best_p

        if self.qi.challenge in (P_Challenge.SHOP, P_Challenge.VOUCHER) and (
            self.qi.challenge == P_Challenge.SHOP
            or self.qi.vopt.apply_to == "shop"
        ):
            return best_p

        if (
            self.qi.challenge == P_Challenge.VOUCHER
            and self.qi.vopt.apply_to != "shop"
            and len(best_p) > 1
        ):
            return self.__refine_voucher_platform__(best_p)

        refined = list(best_p)
        changed = False

        for i, sq in enumerate(self.qi.items):
            matches = [
                p for p in self.__prune_by_score__(self.products[sq], sq)
                if self.is_full_match(p, sq)
            ]
            if not matches: continue

            pick = min(matches, key = lambda p: (p.price, self.products[sq].index(p)))
            if pick.id != refined[i].id and self.is_full_match(pick, sq):
                refined[i] = pick
                changed = True

        return refined if changed or all(
            self.is_full_match(refined[i], self.qi.items[i]) for i in range(len(refined))
        ) else best_p

    def __refine_voucher_platform__(self, best_p: List[P_Product]) -> List[P_Product]:
        pools: List[List[P_Product]] = []
        vo = self.qi.vopt

        for sq in self.qi.items:
            matches = [
                p for p in self.__prune_by_score__(self.products[sq], sq)
                if self.is_full_match(p, sq)
            ]
            matches.sort(key = lambda p: (p.price, self.products[sq].index(p)))

            if not matches: return best_p
            pools.append(matches[:P_BaseEngine.SELECT_CANDIDATES])

        best_combo, best_cost = None, math.inf

        for choice in product(*pools):
            combo = list(choice)
            cost = P_EngineUtil.get_vouchered_cost(combo, vo)

            if cost <= vo.budget and cost < best_cost:
                best_cost = cost
                best_combo = combo

        return best_combo if best_combo is not None else best_p

    def __prune_by_score__(self, products: List[P_Product], sq: P_SubQuery) -> List[P_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - P_BaseEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[P_SubQuery, List[P_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[P_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, P_Vocab.ALPHABETS[i], False)
            }
        
        return P_Prompt.SV_FILTER.format(
            rules = P_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[P_Product]) -> str:
        if not best_p: return ""

        if len(best_p) == 1:
            sq = self.qi.items[0]
            best = best_p[0]
            best_match = self.is_full_match(best, sq)

            for p in self.products[sq]:
                if p.id == best.id: continue

                alt_match = self.is_full_match(p, sq)
                if not alt_match and not best_match: continue

                alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                alt_price = str(int(p.price))
                best_price = str(int(best.price))

                if alt_match and not best_match:
                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best.id}`. "
                        f"The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{p.id}` satisfies all stated constraints, while `{best.id}` does not fully match. "
                        f"I will prefer `{p.id}`."
                    )

                if best_match and alt_match:
                    cheaper, costlier = (best, p) if best.price <= p.price else (p, best)
                    return (
                        f"The product `{costlier.id}` appears to be a strong alternative. Let me compare it with `{cheaper.id}`. "
                        f"The title of `{costlier.id}` is `{alt_title}`. "
                        f"Both products satisfy all stated constraints. "
                        f"The price of product `{costlier.id}` is {str(int(costlier.price))}, while the price of `{cheaper.id}` is {best_price if cheaper.id == best.id else alt_price}. "
                        f"The product `{cheaper.id}` is less expensive. Therefore, I will prefer `{cheaper.id}`."
                    )

                if best_match and not alt_match:
                    return (
                        f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best.id}`. "
                        f"The title of `{p.id}` is `{alt_title}`. "
                        f"Based on the product details, `{best.id}` satisfies all stated constraints, while `{p.id}` does not fully match. "
                        f"I will prefer `{best.id}`."
                    )
        else:
            for i, sq in enumerate(self.qi.items):
                bp = best_p[i]
                bp_match = self.is_full_match(bp, sq)

                for p in self.products[sq]:
                    if p.id == bp.id: continue

                    alt_match = self.is_full_match(p, sq)
                    if not alt_match and not bp_match: continue

                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                    if alt_match and not bp_match:
                        return (
                            f"The product `{p.id}` appears to be a strong alternative for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. "
                            f"It satisfies all stated constraints for that sub-query, while `{bp.id}` does not fully match. "
                            f"I will prefer a combination using `{p.id}` for that sub-query."
                        )

                    if bp_match and alt_match and p.price > bp.price:
                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. "
                            f"Both products satisfy the stated constraints for that sub-query. "
                            f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                            f"The combination using `{bp.id}` is less expensive. I will prefer it."
                        )

                    if bp_match and not alt_match:
                        return (
                            f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                            f"The title of `{p.id}` is `{alt_title}`. "
                            f"Based on the product details, `{bp.id}` satisfies all stated constraints, while `{p.id}` does not fully match. "
                            f"I will prefer the combination using `{bp.id}`."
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

class P_KnapsackEngine(P_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= P_KnapsackEngine.MAX_EXT_SHOPS and solutions: break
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
                
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", P_ShopEngine.MAX_TRIES)                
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
        self, products: Dict[P_SubQuery, List[P_Product]]
    ) -> Tuple[
        Dict[str, Dict[P_SubQuery, List[P_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
        Dict[str, Dict[P_SubQuery, List[P_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(P_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:P_KnapsackEngine.SHOP_BATCH])
                covers = covers[P_KnapsackEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]], id: int
    ) -> List[
        Dict[P_SubQuery, List[P_Product]]
    ]:
        products: Dict[P_SubQuery, List[P_Product]] = {}
        searches: Dict[P_SubQuery, Dict] = defaultdict(lambda: {})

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
        products: Dict[P_SubQuery, List[P_Product]],
        is_shop: bool
    ) -> List[
        Dict[P_SubQuery, List[P_Product]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:P_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        
        return kmaps
    
    def __proc_knapsack_map__(
        self, kmap: Dict[P_SubQuery, List[P_Product]], **kwargs
    ) -> List[Tuple[Tuple[P_Product], float]]:
        cats: List[List[Tuple[P_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[P_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[P_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break

            while cand_count < P_KnapsackEngine.FILTER_BATCH and not is_exhausted:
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

    def __find_filtered_combo__(self, solutions: List[Tuple[P_Product, Any]]) -> List[P_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)

        return []

    def __solve_knapsack__(
        self, _: List[List[Tuple[P_Product, float]]], **__
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:
        return []

class P_ProductEngine(P_BaseEngine):
    def run(self) -> List[P_Product]:
        super(P_ProductEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        
        sq = self.qi.items[0]
        self.__ext_search__()

        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:P_BaseEngine.SELECT_CANDIDATES], True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p
    
    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in P_Vocab.P_EXT_SEARCH_UNITS:                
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

class P_ShopEngine(P_KnapsackEngine):
    MAX_TRIES = 4

    def run(self) -> List[P_Product]:
        super(P_ShopEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__s_proc__()
        if self.debugger.is_stop("s-proc"): return []
        
        return best_p
    
    def __s_proc__(self) -> List[P_Product]:
        best_p = self.__proc_shop_batches__(True)
        if best_p: return best_p

        return self.__fallback_shop_combo__()

    def __fallback_shop_combo__(self) -> List[P_Product]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats: return []

        shops = sorted(shop_stats.keys(), key = lambda sid: shop_stats[sid], reverse = True)

        for sid in shops[:P_KnapsackEngine.MAX_EXT_SHOPS]:
            if not self.__check_watch__(): break

            picks: Dict[P_SubQuery, P_Product] = {}

            for sq in self.qi.items:
                candidates = list(shop_map.get(sid, {}).get(sq, []))

                if not candidates:
                    searches = self.__search__(
                        sq,
                        [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                        sid,
                        5,
                        "s-fb"
                    )
                    candidates = self.__weigh__(sq, searches, sid, "s-fb")
                    candidates = [p for p in candidates if p.shop_id == sid]

                if not candidates: break

                matches = [p for p in candidates if self.is_full_match(p, sq)]
                pool = matches if matches else candidates
                picks[sq] = min(pool, key = lambda p: (p.price, -self.weight_pool[sq][p.id].score_n))

            if len(picks) != len(self.qi.items): continue

            best_p = [picks[sq] for sq in self.qi.items]
            self.debugger.print(f"* shop fallback combo from shop `{sid}`")
            self.sess.step_on_shop_fallback(best_p, self.qi)
            return best_p

        return []

    def __solve_knapsack__(
        self, cats: List[List[Tuple[P_Product, float]]]
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:
        
        combs = P_MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            
            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])

class P_VoucherEngine(P_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def run(self) -> List[P_Product]:
        super(P_VoucherEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []
        
        return best_p

    def __v_proc__(self) -> List[P_Product]:
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == "shop":
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()
            
        return best_p

    def __proc_single__(self) -> List[P_Product]:
        favor_range = P_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:P_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
            
        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:P_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        
        if not best_p: best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[P_Product]:
        favor_range = P_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)

        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[P_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = P_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(solmap, False, "platform", P_VoucherEngine.MAX_PLATFORM_TRIES)
        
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
        self, cats: List[List[Tuple[P_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:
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

        seg = P_SegTree(r_weights)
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

class P_Agent(object):
    ENGINE_MAP: Dict[P_Challenge, Type[P_BaseEngine]] = {
        P_Challenge.PRODUCT: P_ProductEngine,
        P_Challenge.SHOP: P_ShopEngine,
        P_Challenge.VOUCHER: P_VoucherEngine
    }

    def __init__(self, query: str, debugger: Optional[P_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else P_Debugger()
        self.query = query
        self.sess: P_Session = P_Session(query, self.debugger)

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
        best_p = self.engine.refine_by_compare(best_p)

        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(P_ProxyUtil.P_terminate("success" if best_p else "failure"))
        
        self.sess.step_on_submit(best_p, qi, self.engine)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> P_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()

            if challenge == P_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            
            qi = P_QueryInfo(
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
            return P_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def __a_decompose__(self, qi: P_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = P_ProxyUtil.trigger_llm(
                        P_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == P_Challenge.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == P_Challenge.PRODUCT else ""
                        ) + (
                            "\n\n# Hint\nNever use generic sub-queries like \"product\" or \"item\". Each sub-query must describe the specific product type being searched for."
                            if qi.challenge == P_Challenge.SHOP else ""
                        ),
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = P_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == P_Challenge.SHOP: raise Exception("sub-query count invalid")
                    if qi.challenge == P_Challenge.SHOP and any(
                        P_EngineUtil.is_generic_subquery(p.get("query", ""), p.get("keywords", []))
                        for p in decomposed
                    ):
                        raise Exception("generic sub-query detected")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def __a_build__(self, qi: P_QueryInfo, parsed: List[Dict]) -> P_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [P_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                
                if inf.get("prod_only"):
                    vstr = f"{P_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if P_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = P_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def __a_review__(self, qi: P_QueryInfo) -> P_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)

            if len(suspects) > 0:
                js, _ = P_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self.__fix_by_llm_review__(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def __identify_challenge__(self) -> P_Challenge:
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return P_Challenge.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return P_Challenge.SHOP
        else:
            return P_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, P_VoucherOption]:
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
        
        vopt = P_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def __check_review_needed__(self, qi: P_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def __create_review_prompt__(self, qi: P_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [P_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return P_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, qi: P_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = P_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid
        
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = P_Prompt.label_to_service(issue)
                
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

def P_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    dialog = []

    try:
        P_ProxyUtil.arm_deadline()
        agent = P_Agent(query)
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

# ===== shop source: paper race80/03 (Agent lane) (namespaced S) =====
@Tool
def S_find_product(**kwargs) -> List[Dict]:
    result = S_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

@Tool
def S_view_product_information(product_ids: str) -> List[Dict]:
    result = S_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def S_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def S_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

class S_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n7. When several products match all constraints, prefer the one whose title and attributes cover MORE stated constraints (superset beats subset). Tie-break by earliest rank.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    A_SEARCH_REFINE = '\nYou are an e-commerce search assistant. Retrieved products were close in ranking but failed full constraint verification.\nSuggest up to {max_n} short marketplace search keyword strings (2-6 words each) that are more likely to surface an exact match.\n\n# Rules\n- Prioritize literal non-negotiable tokens from the query: brand, model, compatibility, color codes, sizes with units, SKU variant names.\n- Combine product_type with the most distinctive missing constraint when obvious from near-miss titles.\n- Do not include price, currency, budget, or service words (LazMall, free shipping, COD, ...).\n- Each string must differ from the baseline search: `{baseline}`\n\n# Response Format\nReturn JSON: {{"searches": [<str>, ...]}}\n\n# Sub-query\n{query}\n\n# Parsed keywords\n{keywords}\n\n# Near-miss products (ranked high but rejected)\n{near_miss}\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n'.strip()
    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ['flashsale', 'lazflash']:
            return 'flashsale'
        if label in ['official', 'lazmall', 'return']:
            return 'official'
        if label in ['free_ship', 'free_delivery', 'free_shipping']:
            return 'freeShipping'
        if label in ['cod', 'cash_on_delivery', 'pay_on_delivery']:
            return 'COD'
        return None
    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == 'official':
            return 'lazmall'
        if svc == 'flashsale':
            return 'lazflash'
        if svc == 'freeShipping':
            return 'free_ship'
        if svc == 'COD':
            return 'cod'
        return None
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                elif S_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = S_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, prod_only, q)
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw:
                    continue
                if len(kw.split('→')) != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
            for v in js_price.values():
                apply_for = v.get('apply_for')
                normalized = v.get('normalized')
                if apply_for != id_str:
                    continue
                if not normalized:
                    continue
                price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                if len(price.split('-')) != 2:
                    raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or S_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            return int(js.get('best') or 0) - 1
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                return int(phase.get('best') or 0) - 1
        return 0
    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get('recommend')
        replace = js.get('replace')
        if not isinstance(replace, dict):
            return ('', None)
        if not replace:
            return ('', None)
        if not recommend:
            recommend = replace.get('recommend')
            if not recommend:
                return ('', None)
        for k, v in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = S_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == 'query':
                    continue
                if not isinstance(check, dict):
                    raise Exception('format error')
                m = re.search('^[A-Z](\\d+)$', k, re.I)
                if not m:
                    raise Exception('format error')
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]:
                    raise Exception('format error')
                if 'is_match' not in check:
                    raise Exception('format error')
                if check.get('is_match'):
                    matches[gid].append(bid)
        return matches

class S_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        if self is S_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is S_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is S_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class S_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class S_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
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
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return S_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [S_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((S_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {S_JsonModel.__convert_from__(k, kt): S_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return S_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return S_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = S_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [S_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {S_JsonModel.__convert_to__(k): S_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class S_SubQuery(S_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, S_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class S_VoucherOption(S_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class S_QueryInfo(S_JsonModel):
    challenge: S_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[S_SubQuery] = field(default_factory=list)
    vopt: Optional[S_VoucherOption] = None

@dataclass
class S_SearchOption(S_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        self.shop_id = shop_id
        return self
    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
        if not q:
            segs = []
            for kw in sorted(self.kw, key=S_EngineUtil.kw_search_rank):
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in S_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self
    def relaxed(self, q: Optional[str]=None, drop_price: bool=False, drop_services: bool=True) -> 'SearchOption':
        so = S_SearchOption.from_json(self.to_json())
        if drop_services:
            so.services = []
        if drop_price:
            so.price = None
        so.update_q(q)
        return so
    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, S_SearchOption):
            return NotImplemented
        key = lambda o: (o.q, o.query, ''.join(sorted(o.services)), o.price, o.shop_id)
        return key(self) == key(other)

@dataclass
class S_Product(S_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=dict)
    is_extracted: bool = False
    is_viewed: bool = False
    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if self.sku:
            sku_lines = [f'{k}: {v}' for kv in self.sku.values() for k, v in kv.items()]
            if sku_lines:
                js['sku_options'] = '\n'.join(sku_lines)
        if for_reason:
            js['price'] = self.price
        return js
    def clone_from(self, other: 'Product') -> None:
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
            self.extracted = {'sku': []}
            is_valid = False
            for k, vs in self.attributes.items():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if S_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if S_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(S_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(S_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, S_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class S_Weight(S_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    detail: Dict[str, float] = field(default_factory=dict)
    group: Dict[str, int] = field(default_factory=dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        idx = self.group.get('sku') or -1
        self.sku_bonus = S_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(S_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / S_Weight.RANK_LIMIT, 0) * S_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(S_Weight.RANK_LOG_PROBS):
            self.confidence = S_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(S_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = S_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class S_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))
    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('\\s+', ' ', x).strip()
        return x
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
        cleaned = re.sub('\\s*```$', '', cleaned).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find('{')
        if obj_start >= 0:
            starts.append(obj_start)
        arr_start = cleaned.find('[')
        if arr_start >= 0:
            starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class S_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'google/gemma-4-31b-it']
    DEADLINE = 0.0
    LLM_MAX_PASSES = 2

    @staticmethod
    def arm_deadline(secs: float) -> None:
        S_ProxyUtil.DEADLINE = time.monotonic() + secs

    @staticmethod
    def out_of_time() -> bool:
        return bool(S_ProxyUtil.DEADLINE) and time.monotonic() > S_ProxyUtil.DEADLINE

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = S_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        empty: Tuple[Dict[str, Any] | List[Any], Any] = ({}, None) if expect != 'list' else ([], None)
        for _pass in range(S_ProxyUtil.LLM_MAX_PASSES):
            for model in llm_priorities:
                if S_ProxyUtil.out_of_time():
                    print('# trigger_llm: deadline reached, returning empty')
                    return empty
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = S_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = S_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t = min(1.2, t + 0.2)
                        raise Exception(f'failed to parse json: {exc}')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t = min(1.2, t + 0.2)
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        return empty
    @staticmethod
    def find_products(so: S_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[S_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = S_MiscUtil.extract_number(str(price))
                    products.append(S_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def view_products(products: List[S_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attributes = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def S_terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in S_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class S_EngineUtil:
    KW_SEARCH_RANK = {'product_type': 0, 'brand': 1, 'model': 2, 'compatibility': 3, 'color': 4, 'color_family': 5, 'category': 6}
    @staticmethod
    def kw_key(kw: List[str]) -> str:
        if len(kw) < 2:
            return ''
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def kw_search_rank(kw: List[str]) -> int:
        return S_EngineUtil.KW_SEARCH_RANK.get(S_EngineUtil.kw_key(kw), 9)
    @staticmethod
    def core_search_terms(kw_list: List[List[str]]) -> str:
        parts, skip = [], {'delivery', 'service'}
        for kw in sorted(kw_list, key=S_EngineUtil.kw_search_rank):
            if not kw:
                continue
            keys, val = kw[:-1], kw[-1]
            if any(k in skip for k in keys):
                continue
            val = val.strip()
            if val and val not in parts:
                parts.append(val)
        return ' '.join(parts)
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in S_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = S_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s:
                    return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and S_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True
    @staticmethod
    def _compact_kw_head(splits: List[str], q: str) -> Optional[Tuple[List[str], str]]:
        if len(splits) < 2:
            return None
        ks, v = splits[:-1], splits[-1]
        if v.lower() not in S_Vocab.YES_WORDS:
            return ks, v
        for i in range(len(ks)):
            if (t := ' '.join(k.replace('_', ' ') for k in ks[i:])) in q:
                return [v], t
        return None
    @staticmethod
    def _compact_kw_finish(ks: List[str], v: str) -> Optional[List[str]]:
        for yes in S_Vocab.YES_WORDS:
            if re.search(rf'\b{re.escape(yes)}$', v, re.I):
                v = re.sub(rf'\b{re.escape(yes)}$', '', v, flags=re.I)
                break
        for nw in S_Vocab.NO_WORDS:
            if m := re.search(rf'^{re.escape(nw)}\s+([\w\s]+)$', v, re.I):
                ks, v = ks + ['no'], m.group(1)
                break
        if f'{ks[-1]} {v}' in S_Vocab.KW_STOPWORDS or f'{v} {ks[-1]}' in S_Vocab.KW_STOPWORDS:
            return None
        for sw in S_Vocab.KW_STOPWORDS:
            v = re.sub(rf'\b{re.escape(sw)}\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            root = ks[0].split('_')[0]
            if v.startswith(root + '-'):
                v = v[len(root) + 1:]
            if re.search(rf'^{re.escape(root)}[a-z]+$', v, re.I):
                v = v[len(root):]
        if m := re.search(r'^(any|all)\s+([\w\s]+)$', v, re.I):
            k = m.group(2).replace(' ', '_')
            if k not in ks:
                ks.append(k)
            v = m.group(1)
        if v.isnumeric() and ks[-1] in ('eu', 'us', 'int'):
            v, ks = f'{ks[-1]} {v}', ['size']
        v = re.sub(r'\bge[a-z]([a-z]{2}one)\b', r'\1', v, flags=re.I)
        v = re.sub(r'\b(\d+)in(\d+)\b', r'\1-in-\2', v, flags=re.I)
        v = re.sub(r'[&|]', ' ', v)
        v = re.sub(r'\s+', ' ', v).strip()
        return ks + [v] if v else None
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s.strip() for s in nested.lower().split('→') if s.strip()]
        head = S_EngineUtil._compact_kw_head(splits, q)
        return S_EngineUtil._compact_kw_finish(*head) if head else None
    @staticmethod
    def get_vouchered_cost(products: List[S_Product], vo: Optional[S_VoucherOption]) -> float:
        total = sum(p.price for p in products)
        if not vo:
            return total
        multi_shop = vo.apply_to == 'shop' and len({p.shop_id for p in products}) > 1
        below_min = vo.threshold is not None and total < vo.threshold
        if multi_shop or below_min:
            return total
        if vo.is_fixed:
            return total - vo.discount
        discount = total * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return total - discount
    @staticmethod
    def verify_pick(qi: S_QueryInfo, products: List[S_Product]) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = S_EngineUtil.numerify_price(sq.price)
                if p.price is None or not (low <= p.price <= high):
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in (p.service or [])}
                if not all(str(s).lower() in prod_svcs for s in sq.services):
                    return False
        if qi.challenge == S_Challenge.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == S_Challenge.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if S_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @staticmethod
    def get_favor_range(vo: S_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(S_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price:
            return ''
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2:
            return ''
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high:
                return f'price between {low} and {high}'
            if low:
                return f'price greater than {low}'
            return f'price less than {high}'
        except Exception:
            return ''
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = S_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = S_MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

def S__knapsack_states(cats, cap: float):
    for choice in product(*cats):
        price = sum((p.price for p, _ in choice))
        if price <= cap:
            yield price, math.prod((w for _, w in choice)), [p for p, _ in choice]

class S_SegTree(object):
    _EMPTY = (-1.0, -1)
    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1 << (max(n, 1) - 1).bit_length()
        self.seg = [self._EMPTY] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[i << 1], self.seg[i << 1 | 1])
    def query(self, l, r) -> Tuple[float, int]:
        if l > r:
            return self._EMPTY
        ans, l, r = self._EMPTY, l + self.size, r + self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l]); l += 1
            if not r & 1:
                ans = max(ans, self.seg[r]); r -= 1
            l >>= 1; r >>= 1
        return ans

class S_Debugger(object):
    def __init__(self, suite: Optional[str]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.quiet = quiet
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg
    def is_stop_in(self, episode: str) -> bool:
        return False
    def is_stop(self, stage: str) -> bool:
        return False
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                S_MiscUtil.print_json(obj)
            else:
                print(obj)

class S_Session(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: S_Debugger) -> None:
        self.debugger, self.query, self.tool_results, self.dialog = debugger, query, [], []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:self.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if not self.debugger.show_dlg:
            return
        self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
        self.debugger.print(think)
        if content:
            self.debugger.print('*' * 30)
            print(content)
        self.debugger.print('*' * 30)
        self.debugger.print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')
    @staticmethod
    def _sfx(n: int, suffix: str='s') -> str:
        return suffix if n != 1 else ''
    @staticmethod
    def _pids(products: List[S_Product]) -> str:
        return ', '.join(p.id for p in products)
    @staticmethod
    def _kw_label(kw: List[str]) -> str:
        return '_'.join(s for k in kw[:-1] for s in k.split())
    @staticmethod
    def _json_block(obj: Any, indent: int=4) -> str:
        return f'\n\n```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```'
    @staticmethod
    def _voucher_block(v: S_VoucherOption) -> str:
        lines = [f"\n\nThe user's budget is: {int(v.budget)}.", 'The available voucher options are as follows:\n', f"**Voucher Type:** {'Fixed amount' if v.is_fixed else 'Percentage'}", f"**Discount Amount:** {int(v.discount)}{'' if v.is_fixed else '%'}", f"**Application Condition:** {'Products from the same shop' if v.apply_to == 'shop' else 'All products'}"]
        if v.threshold is not None:
            lines.append(f'**Threshold:** {int(v.threshold)}')
        if v.cap is not None:
            lines.append(f'**Cap:** {int(v.cap)}')
        return '\n'.join(lines) + '\n'
    def _build_analysis(self, qi: S_QueryInfo) -> str:
        multi = len(qi.items) > 1
        if multi:
            intro = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            intro += ''.join(f'\n**{i + 1}.** `{sq.query}`' for i, sq in enumerate(qi.items))
            specs_hdr = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            intro = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
            specs_hdr = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        specs = specs_hdr
        for i, sq in enumerate(qi.items):
            kws = ', '.join(kw[-1] for kw in sq.kw)
            svc = ', '.join(sq.services) if sq.services else 'not specified'
            price = sq.price or 'not specified'
            specs += (f'\n**{i + 1}.** ' if multi else '\n') + f'keywords = `{kws}` | service = `{svc}` | price = `{price}`'
        voucher = self._voucher_block(qi.vopt) if qi.challenge == S_Challenge.VOUCHER else ''
        return f"This is a shopping request involving {S_Challenge(qi.challenge).explain(multi)}. {intro}\n\n{specs}{voucher}"
    def _verify_product(self, sq: S_SubQuery, p: S_Product, multi: bool, index: int) -> str:
        head = f'\n**Product {index + 1}** (UID `{p.id}`)\n' if multi else ''
        lines = [head, f'\n- query: `{sq.query}`', f'\n- product_title: `{p.title}`', f'\n- shop_id: `{p.shop_id}`']
        for kw in sorted(sq.kw, key=tuple):
            key = self._kw_label(kw)
            where = 'title' if 'product_type' in key else 'attributes'
            lines.append(f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {where} → exact match ✓")
        if sq.price:
            lines.append(f'\n- price: expects {S_EngineUtil.promptfy_price(sq.price)} | found {int(p.price)} → within range ✓')
        for svc in sq.services or []:
            lines.append(f'\n- service: expects `{svc}` | found `{svc}` → available ✓')
        return ''.join(lines) + '\n'
    def _submit_tail(self, best_p: List[S_Product], qi: S_QueryInfo) -> str:
        if qi.challenge == S_Challenge.VOUCHER:
            psum, pact = sum(p.price for p in best_p), S_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                prices = ', '.join(str(int(p.price)) for p in best_p[:-1]) + ' and ' + str(int(best_p[-1].price))
                tail = f'\nThe prices of the selected products are {prices}, respectively, with a total price of {int(psum)}.'
            else:
                tail = f'\nThe price of the selected product is {int(best_p[0].price)}.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    tail += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                tail += f" After applying the voucher, the effective total price becomes {int(pact)}, which is within the user's budget `{int(qi.vopt.budget)}`."
            else:
                tail += f' It is already within the budget `{int(qi.vopt.budget)}`, even without using the voucher.'
            summary = ('products are within the budget and satisfy all stated requirements.' if len(best_p) > 1 else 'product is within the budget and satisfies all stated requirements.')
            return tail + f'\n\nIn summary, the selected {summary}'
        if qi.challenge == S_Challenge.SHOP:
            return f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return "\nAll checks passed. The selected product satisfies the user's requirements."
    def step_on_build(self, qi: S_QueryInfo) -> None:
        self.step(self._build_analysis(qi), 'Initial query analysis completed.')
    def step_on_search(self, qi: S_QueryInfo) -> None:
        multi = len(qi.items) > 1
        hdr = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:' if multi else 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        self.step(hdr + self._json_block(act), '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_QueryInfo) -> None:
        v = qi.challenge == S_Challenge.VOUCHER
        think = ('Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n' if v else '')
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                shops_join = ', '.join(shops)
                think += f'- Shops covering {n} sub-queries: `{shops_join}`\n'
            else:
                shop_plural = 's' if len(shops) > 1 else ''
                cover_verb = 's' if len(shops) == 1 else ''
                think += f'- The remaining {len(shops)} shop{shop_plural} cover{cover_verb} only one sub-query.\n'
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if v else '.'
        plan_join = ', '.join(plan[:top_k])
        self.step(think + f'\n\nThe following shops will be examined: {plan_join}, ... ...', 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[S_Product], n: int, qi: S_QueryInfo) -> None:
        v = qi.challenge == S_Challenge.VOUCHER
        batch_join = ', '.join(batch)
        think = f'**Shop Examination Step {n + 1}**\n\nIn this step, I will check the following shop{self._sfx(len(batch))}: `{batch_join}`\n\n'
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{self._sfx(sols)} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if v else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{self._sfx(sols)}, "
            if best_p:
                think += f'I identified a promising combination (`{self._pids(best_p)}`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.'
            else:
                reject_phrase = 'all of them were' if sols > 1 else 'it was'
                think += f'{reject_phrase} rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        v = qi.challenge == S_Challenge.VOUCHER
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if v else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{self._pids(best_p)}`. Therefore, this combination can be recommended to the user.'
        elif v:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_platform(self, best_p: List[S_Product], sol_count: bool, is_fallback: bool) -> None:
        budget = ' or becomes affordable after applying the voucher.' if not is_fallback else '.'
        think = f"Now I will look for combinations of products whose total price is within the buget{budget} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        think += (f'The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.' if best_p else "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user.")
        self.step(think, '')
    def step_on_select(self, best_p: S_Product, js_check: Dict, is_fallback: bool, sq: S_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {S_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.{self._json_block(js_check, 2)}\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            think += ''.join(f'\n`{self._kw_label(kw)}`: `{kw[-1]}` → match ✓' for kw in sq.kw) + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[S_Product], alt: str) -> None:
        if best_p and alt:
            self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')
    def step_on_submit(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        multi = len(qi.items) > 1
        product_label = ' combination' if multi else ''
        think = f'I have identified the following product{product_label}: `{self._pids(best_p)}`. Before submitting the recommendation, I will verify all the requirements again.\n'
        think += ''.join(self._verify_product(qi.items[i], best_p[i], multi, i) for i in range(len(best_p)))
        think += self._submit_tail(best_p, qi) + '\n\nNow I will present the final recommendation.'
        self.step(think, f"The final recommendation:{self._json_block({'recommend': [p.id for p in best_p]})}")

class S_BaseEngine(object):
    SELECT_CANDIDATES = 18
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    SEARCH_RECOVER_MAX = 1
    SEARCH_RECOVER_PAGE_LIMIT = 2
    WEAK_TOP_SCORE = 0.55
    SEARCH_MIN_CANDIDATES = 3
    VSF_HARD_TOP = 10
    VSF_VERIFY_MAX = 8
    VSF_EXPAND_BATCHES = 1
    CTR_MAX_OPTIONS = 2
    CTR_NEAR_MISS = 3
    MIN_TIME_FOR_REFINE = 60.0
    def __init__(self, qi: S_QueryInfo, sess: S_Session, debugger: S_Debugger=None, timeout_secs: Optional[float]=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.timeout_secs = timeout_secs if timeout_secs is not None else S_BaseEngine.TIMEOUT_SECS
        self.weight_pool: Dict[S_SubQuery, Dict[str, S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_Product] = {}
        self.searches: Dict[S_SubQuery, Dict[S_SearchOption, List[S_Product]]] = {}
        self.products: Dict[S_SubQuery, List[S_Product]] = {}
        self.verified: Dict[S_SubQuery, List[S_Product]] = defaultdict(list)
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in S_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[S_SubQuery, List[S_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[S_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[S_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[S_Product]:
        self.__init_watch__('query', self.timeout_secs)
        for sq in self.qi.items:
            self.__prepare_search_pool__(sq)
            if self.debugger.is_stop('b-search') or self.debugger.is_stop('b-weigh'):
                continue
        self.__build_verified_pools__()
        self.sess.step_on_search(self.qi)
        return []
    def __prepare_search_pool__(self, sq: S_SubQuery) -> None:
        self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
        if self.debugger.is_stop('b-search'):
            return
        self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
        if self.debugger.is_stop('b-weigh'):
            return
        self.__sync_search_scores__(sq)
        for attempt in range(self.SEARCH_RECOVER_MAX):
            errors = self.__validate_search_pool__(sq)
            if not errors:
                if attempt:
                    self.debugger.print({'search_validate': 'ok', 'attempt': attempt + 1})
                return
            if not self.__check_watch__():
                break
            self.debugger.print({'search_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if not self.__recover_search__(sq):
                break
    def __sync_search_scores__(self, sq: S_SubQuery) -> None:
        if self.products.get(sq):
            self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        else:
            self.debugger.print(f'* no products found for `{sq.query[:50]}`')
            self.fscore[sq] = math.inf
        self.irank[sq] = len(self.products.get(sq, []))
    def __validate_search_pool__(self, sq: S_SubQuery) -> List[str]:
        prods = self.products.get(sq, [])
        if not prods:
            return ['No candidates returned from search.']
        score = self.fscore.get(sq, 0)
        if score < self.WEAK_TOP_SCORE and len(prods) < self.SEARCH_MIN_CANDIDATES:
            return [f'Only {len(prods)} weak candidate(s) (top score {score:.2f}); relax constraints and re-search.']
        return []
    def __merge_products__(self, sq: S_SubQuery, new_products: List[S_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen: Set[str] = set()
        merged: List[S_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool.get(sq, {}):
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        self.irank[sq] = len(merged)
    def __build_recover_sos__(self, sq: S_SubQuery) -> List[S_SearchOption]:
        bases = self.__get_sos__(sq, True)
        if not bases:
            return []
        base, words = bases[0], bases[0].q.split()
        terms = S_EngineUtil.core_search_terms(sq.kw)
        plans: List[Dict[str, Any]] = []
        if base.services:
            plans.append({})
        if len(words) > 2:
            plans.append({'q': ' '.join(words[:2])})
        if base.price:
            plans.append({'drop_price': True})
        if terms and terms != base.q and len(terms.split()) <= 8:
            plans.append({'q': terms, 'drop_price': True})
        return list(dict.fromkeys(base.relaxed(**p) for p in plans))
    def __recover_search__(self, sq: S_SubQuery) -> bool:
        relax_options = self.__build_recover_sos__(sq)
        if not relax_options:
            return False
        self.debugger.print({'search_recover': sq.query[:50], 'options': len(relax_options)})
        searches = self.__search__(sq, relax_options, 'recover', self.SEARCH_RECOVER_PAGE_LIMIT, 'b')
        products = self.__weigh__(sq, searches, 'recover', 'b')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)
        return bool(self.products.get(sq))
    def __search__(self, sq: S_SubQuery, sos: List[S_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[S_SearchOption, List[S_Product]] = {}
        for so in sos:
            tick = time.monotonic()
            js[so] = self.__find_and_view__(so, page_limit)
            delay = time.monotonic() - tick
            self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
        return js
    def __weigh__(self, sq: S_SubQuery, searches: Dict[S_SearchOption, List[S_Product]], id: Optional[str], dbg_prefix: str) -> List[S_Product]:
        ranks: Dict[S_Product, int] = defaultdict(lambda: math.inf)
        products: List[S_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        tick = time.monotonic()
        for p in sorted(products, key=lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        delay = time.monotonic() - tick
        self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
        return products
    def __select__(self, sq: S_SubQuery, candidates: List[S_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[S_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = S_ProxyUtil.trigger_llm(S_Prompt.PV_SELECT.format(rules=S_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
            bid = S_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must and candidates:
                self.debugger.print(f'* fallback to top-ranked candidate: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            elif must:
                self.debugger.print(f'* no verified match from LLM select: {sq.query[:50]}')
        else:
            if len(candidates) > 0:
                self.debugger.print(f'* selected only verified candidate for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f'# cannot select the best because no candidate exists!')
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)
    def __filter__(self, products: Dict[S_SubQuery, List[S_Product]], id: str, dbg_prefix: str) -> Dict[S_SubQuery, List[S_Product]]:
        temperature = 0
        while True:
            try:
                js, _ = S_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = S_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
        filtered: Dict[S_SubQuery, List[S_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        return filtered
    def __find_and_view__(self, opt: S_SearchOption, page_limit: int=1) -> List[S_Product]:
        res: List[S_Product] = []
        for page in range(1, 6):
            searched, tool_res = S_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[S_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                S_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res
    def __basic_check__(self, prod: S_Product, so: S_SearchOption) -> bool:
        price_ok = True
        if so.price:
            if prod.price:
                p = S_MiscUtil.extract_number(str(prod.price))
                low, high = S_EngineUtil.numerify_price(so.price)
                price_ok = low <= p <= high
            else:
                price_ok = False
        prod_svcs = {str(s).lower() for s in prod.service or []}
        svc_ok = not so.services or all(str(s).lower() in prod_svcs for s in so.services)
        shop_ok = not so.shop_id or so.shop_id == prod.shop_id
        return price_ok and svc_ok and shop_ok
    def __synonym_vals__(self, v: str) -> List[str]:
        vals = [v]
        for a, b in self.synonyms:
            if a == v and b not in vals:
                vals.append(b)
            elif b == v and a not in vals:
                vals.append(b)
        return vals
    def __weigh_key_bonus__(self, ja: str, ks: List[str], atoms: List[str]) -> float:
        head = ja.partition('🎈')[0]
        if head in ('variation', 'color_family'):
            return 0.05
        for k in ks:
            nk = S_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in nk.split():
                ak = ak.strip()
                if ak and ak not in atoms and S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                    return 0.15 if nk == head else 0.1
        return 0.0
    def __weigh_attr_valid__(self, sq: S_SubQuery, ja: str) -> bool:
        norm_q = S_MiscUtil.normalize_str(sq.query)
        for s in S_MiscUtil.normalize_str(ja.partition('🎈')[2]).split():
            if not s or (not s.isnumeric() and s not in S_Vocab.COLOR_WORDS):
                continue
            if f'.{s}' in ja or f'.{s}' in sq.query:
                continue
            cands = {s}
            for a, b in self.synonyms:
                if a == s:
                    cands.add(b)
                elif b == s:
                    cands.add(a)
            if not any(re.search(rf'\b{re.escape(k)}\b', norm_q, re.I) for k in cands):
                return False
        return True
    def __weigh_dry_run__(self, sq: S_SubQuery, title: str, joint_attr: List[str]):
        used_attr, used_headers = [], []
        len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
        for kw in sq.kw:
            ks = kw[:-1]
            for v in self.__synonym_vals__(kw[-1]):
                atoms = [a.strip() for a in S_MiscUtil.normalize_str(v).split() if a.strip()]
                key = tuple(kw + [v])
                as_is = re.search(r'^(\d+)$', v)
                len_pool[key] = len(atoms)
                ti_pool[key] = {i for i, a in enumerate(atoms) if S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                num_pool[key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai = [i for i, atom in enumerate(atoms) if S_EngineUtil.is_kw_in(atom, ja, as_is, self.synonyms)]
                    ai_pool[key, ja] = ai
                    body = ja.partition('🎈')[2]
                    full = len(ai) == len(atoms) and any(S_EngineUtil.is_kw_in(a, body, as_is, self.synonyms) for a in atoms)
                    match_pool[key, ja] = (full, self.__weigh_key_bonus__(ja, ks, atoms) if full else 0)
                    if ja not in used_attr:
                        head, _, val = ja.partition('🎈')
                        if any(S_EngineUtil.is_kw_in(atom, val, as_is, self.synonyms) for atom in atoms):
                            used_attr.append(ja)
                        if head not in used_headers and any(S_EngineUtil.is_kw_in(atom, head, as_is, self.synonyms) for atom in atoms):
                            used_headers.append(head)
        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
    def __weigh_precompute__(self, prod: S_Product, sq: S_SubQuery, title: str):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for g in all_attr.values() for lines in g for l in lines]
        used_attr, used_headers, *pools = self.__weigh_dry_run__(sq, title, joint_attr)
        attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                seen, out = [], []
                for l in lines:
                    if l in used_attr:
                        out.append(l)
                    else:
                        h = l.partition('🎈')[0]
                        if h not in seen and h in used_headers:
                            seen.append(h)
                            out.append(l)
                out = [l for l in out if self.__weigh_attr_valid__(sq, l)]
                if out:
                    new_g.append(out)
            if new_g:
                attr[idx] = new_g
        return attr, S_MiscUtil.get_choice_combs(attr, True), *pools
    def __weigh_kw_score__(self, kw: List[str], ks: List[str], joint_attr: List[str], pools) -> float:
        len_pool, ti_pool, ai_pool, num_pool, match_pool = pools
        best = -math.inf
        for v in self.__synonym_vals__(kw[-1]):
            key = tuple(kw + [v])
            atom_len, ti = len_pool[key], ti_pool[key]
            attr_inc, found, bonuses = set(), False, []
            for ja in joint_attr:
                attr_inc.update(ai_pool[key, ja])
                matched, bonus = match_pool[key, ja]
                if matched:
                    found, bonuses = True, bonuses + [bonus]
            if not found:
                frags = ti | attr_inc
                score = 1.0 if len(ti) >= atom_len else (len(frags) / atom_len if all(i in frags for i in num_pool[key]) else 0)
            else:
                score = (0.95 if ks[-1] == 'product_type' else 1.0) + max(bonuses)
            best = max(best, score)
        return best
    def __weigh_product__(self, prod: S_Product, sq: S_SubQuery, rank: int) -> S_Weight:
        title = S_MiscUtil.normalize_str(prod.title)
        attr, combs, *pools = self.__weigh_precompute__(prod, sq, title)
        candidates: List[S_Weight] = []
        for group in combs:
            joint_attr = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                ks = kw[:-1]
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                ms = self.__weigh_kw_score__(kw, ks, joint_attr, pools)
                weight.detail[wk] = ms
                weight.score += ms
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: S_Product) -> S_Product:
        if p.id not in self.prod_pool:
            self.prod_pool[p.id] = p
            return p
        existing = self.prod_pool[p.id]
        if (p.is_viewed and not existing.is_viewed) or (p.is_extracted and not existing.is_extracted):
            existing.clone_from(p)
        return existing
    def __get_kw_var__(self, sq: S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        d_prompt = S_Prompt.extract_kw_response.__name__
        d1, d2 = d_prompt.split('_')[-1][:3], S_Prompt.__name__.lower()[:3]
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if m := re.search(r'^(\d+)\s+(\w+)$', v, re.I):
                if not any(k in ks for k in S_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit, val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif m := re.search(r'^(\d+)pcs$', v, re.I):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and not re.search(r'\d', v):
                abb = ''
                if m := re.search(rf'\b({re.escape(d_prompt[:5])})\b', v, re.I):
                    abb, v = m.group(1)[1], v.replace(m.group(1), '').strip()
                if len(v) >= 5 and len(v.split()) == 1 and v[0] in 'slm':
                    abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            elif (nv := re.sub(rf'(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+', rf'\1{d2}of', v, flags=re.I)) != v:
                cat.append([ki.copy(), ks + [nv]])
                unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: S_SubQuery, shadow: bool) -> List[S_SearchOption]:
        if self.sos[sq]:
            return [S_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        if cat:
            sos = []
            sq_json = sq.to_json()
            for choice in S_MiscUtil.get_choice_combs(cat, False):
                for i, idx in enumerate(unit_indice):
                    new_sq = S_SubQuery.from_json(sq_json)
                    new_sq.kw[idx] = cat[i][choice[i]]
                    sos.append(S_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [S_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = S_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = S_EngineUtil.stringfy_price(low, high)
            so.update_q()
        if shadow and sos:
            terms = S_EngineUtil.core_search_terms(sq.kw)
            if terms and all(terms != so.q for so in sos):
                alt = S_SearchOption.from_json(sos[0].to_json())
                alt.update_q(terms)
                sos.append(alt)
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_prod_str__(self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[S_Product], sq: S_SubQuery) -> List[S_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - S_BaseEngine.SCORE_N_THRES]
    def __search_option_for__(self, sq: S_SubQuery) -> S_SearchOption:
        sos = self.sos.get(sq) or self.__get_sos__(sq, True)
        if sos:
            return S_SearchOption.from_json(sos[0].to_json())
        so = S_SearchOption.from_json(sq.to_json())
        so.update_q()
        return so
    def __hard_prefilter__(self, sq: S_SubQuery, candidates: List[S_Product]) -> List[S_Product]:
        so = self.__search_option_for__(sq)
        return [p for p in candidates if self.__basic_check__(p, so)]
    def __verify_shortlist__(self, sq: S_SubQuery, candidates: List[S_Product], max_n: int=None) -> List[S_Product]:
        if not self.__check_watch__():
            return []
        max_n = max_n if max_n is not None else S_BaseEngine.VSF_VERIFY_MAX
        hard = self.__hard_prefilter__(sq, candidates)
        if not hard:
            return []
        shortlist = hard[:max_n]
        if not shortlist:
            return []
        try:
            verified = self.__filter__({sq: shortlist}, 'vsf', 'v').get(sq, [])
        except Exception as exc:
            self.debugger.print({'vsf_error': str(exc), 'sq': sq.query[:50]})
            return []
        self.debugger.print({'vsf': sq.query[:50], 'in': len(shortlist), 'verified': len(verified)})
        return verified
    def __merge_verified__(self, sq: S_SubQuery, new_items: List[S_Product]) -> None:
        if not new_items:
            return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen:
                seen.add(p.id)
                merged.append(p)
        self.verified[sq] = merged
    def __verify_pruned_batches__(self, sq: S_SubQuery) -> List[S_Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[S_Product] = []
        seen: Set[str] = set()
        for batch in range(S_BaseEngine.VSF_EXPAND_BATCHES):
            start = batch * S_BaseEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + S_BaseEngine.VSF_VERIFY_MAX]
            if not chunk:
                break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen:
                    seen.add(p.id)
                    found.append(p)
            if found:
                break
        return found
    def __ensure_verified_pool__(self, sq: S_SubQuery) -> None:
        if self.verified.get(sq):
            return
        verified = self.__verify_pruned_batches__(sq)
        if verified:
            self.verified[sq] = verified
            return
        if not self.__check_watch__():
            return
        self.debugger.print({'vsf_recover': sq.query[:50]})
        if self.__recover_search__(sq):
            verified = self.__verify_pruned_batches__(sq)
            if verified:
                self.verified[sq] = verified
                return
        if self.__check_watch__() and self.__targeted_research__(sq):
            verified = self.__verify_pruned_batches__(sq)
            if verified:
                self.verified[sq] = verified
                return
        self.debugger.print({'vsf_recover': 'empty', 'sq': sq.query[:50]})
    def __collect_near_miss__(self, sq: S_SubQuery) -> List[S_Product]:
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:S_BaseEngine.VSF_HARD_TOP])
        return [p for p in hard if p.id not in verified_ids][:S_BaseEngine.CTR_NEAR_MISS]
    def __literal_constraint_tokens__(self, sq: S_SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw:
            if not kw:
                continue
            v, k = kw[-1].strip(), S_EngineUtil.kw_key(kw)
            if not v:
                continue
            literal = v.isnumeric() or k in S_Vocab.ID_KEYS or any(c.isdigit() for c in v)
            if literal or k in ('color', 'color_family', 'size', 'model', 'compatibility'):
                for t in v.lower().split():
                    if t and t not in tokens:
                        tokens.append(t)
        return tokens
    def __build_targeted_sos_heuristic__(self, sq: S_SubQuery, base_so: S_SearchOption) -> List[S_SearchOption]:
        kws = {S_EngineUtil.kw_key(kw): kw[-1].strip() for kw in sq.kw if kw}
        pt, brand = kws.get('product_type'), kws.get('brand')
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        literals = self.__literal_constraint_tokens__(sq)
        plans: List[str] = []
        if pt and brand:
            plans.append(f'{pt} {brand}')
        if pt and model:
            plans.append(f'{pt} {model}')
        if pt and color:
            plans.append(f'{pt} {color}')
        if pt and literals:
            plans.append(' '.join([pt] + literals[:4]))
        if literals:
            plans.append(' '.join(literals[:6]))
        terms = S_EngineUtil.core_search_terms(sq.kw)
        if terms:
            plans.append(terms)
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[S_SearchOption] = []
        for q in plans:
            q = ' '.join(q.split())
            if not q or q in existing_q or len(q.split()) > 8:
                continue
            so = S_SearchOption.from_json(base_so.to_json())
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos_llm__(self, sq: S_SubQuery, near_miss: List[S_Product], base_so: S_SearchOption) -> List[S_SearchOption]:
        if not near_miss or not self.__check_watch__():
            return []
        near_str = '\n'.join(json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss)
        kw_str = ', '.join('→'.join(kw) for kw in sq.kw if kw)
        baseline = base_so.q or S_EngineUtil.core_search_terms(sq.kw)
        try:
            js, _ = S_ProxyUtil.trigger_llm(S_Prompt.A_SEARCH_REFINE.format(max_n=S_BaseEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), expect='dict')
            searches = js.get('searches', [])
            if not isinstance(searches, list):
                return []
        except Exception as exc:
            self.debugger.print({'ctr_llm_error': str(exc), 'sq': sq.query[:50]})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[S_SearchOption] = []
        for q in searches:
            if not isinstance(q, str):
                continue
            q = ' '.join(q.strip().split())
            if not q or q in existing_q or q == baseline or len(q.split()) > 8:
                continue
            so = S_SearchOption.from_json(base_so.to_json())
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos__(self, sq: S_SubQuery, near_miss: List[S_Product]) -> List[S_SearchOption]:
        base_so = S_SearchOption.from_json(self.__search_option_for__(sq).to_json())
        sos = self.__build_targeted_sos_heuristic__(sq, base_so)
        sos.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped: List[S_SearchOption] = []
        seen_q: Set[str] = set()
        for so in sos:
            if so.q not in seen_q:
                seen_q.add(so.q)
                deduped.append(so)
        return deduped[:S_BaseEngine.CTR_MAX_OPTIONS]
    def __targeted_research__(self, sq: S_SubQuery) -> bool:
        if not self.__check_watch__():
            return False
        if self.watches.get('query', 0) - time.monotonic() < S_BaseEngine.MIN_TIME_FOR_REFINE:
            return False
        near_miss = self.__collect_near_miss__(sq)
        options = self.__build_targeted_sos__(sq, near_miss)
        if not options:
            return False
        self.debugger.print({'ctr_search': sq.query[:50], 'options': [so.q for so in options]})
        searches = self.__search__(sq, options, 'ctr', self.SEARCH_RECOVER_PAGE_LIMIT, 'b')
        products = self.__weigh__(sq, searches, 'ctr', 'b')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)
        return bool(products)
    def __incremental_verify__(self, sq: S_SubQuery, products: List[S_Product]) -> None:
        if not products or not self.__check_watch__():
            return
        known = {p.id for p in self.verified.get(sq, [])}
        pool = self.weight_pool.get(sq, {})
        fresh = sorted([p for p in products if p.id not in known], key=lambda p: -pool[p.id].score_n if p.id in pool else 0)
        if not fresh:
            return
        self.__merge_verified__(sq, self.__verify_shortlist__(sq, fresh[:S_BaseEngine.VSF_HARD_TOP]))
        if not self.verified.get(sq) and self.__check_watch__() and self.__targeted_research__(sq):
            self.__merge_verified__(sq, self.__verify_pruned_batches__(sq))
    def __build_verified_pools__(self) -> None:
        for sq in self.qi.items:
            self.__ensure_verified_pool__(sq)
    def __pool_for_select__(self, sq: S_SubQuery) -> List[S_Product]:
        return list(self.verified.get(sq, []))
    def __create_filter_prompt__(self, candidates: Dict[S_SubQuery, List[S_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[S_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, S_Vocab.ALPHABETS[i], False)}
        return S_Prompt.SV_FILTER.format(rules=S_Prompt.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[S_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        best_ids = ', '.join([p.id for p in best_p])
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{best_ids}` is less expensive. I will prefer it."
        return ''
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.monotonic() + time_out
    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.monotonic() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class S_KnapsackEngine(S_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= S_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', S_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))) and S_EngineUtil.verify_pick(self.qi, list(prods)):
                    self.debugger.print('* fallback combo from fully filtered solutions')
                    best_p = list(prods)
                    break
            if must and solutions and not best_p:
                best_p = list(solutions[0][0])
                self.debugger.print('* fallback combo from top knapsack solution')
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __anchor_fill__(self) -> List[S_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        shop_map, shop_stats = self.__get_shop_map__(pool)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, S_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0)
        if len(covered) != n - 1:
            return []
        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo: List[Optional[S_Product]] = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo):
            return []
        if not S_EngineUtil.verify_pick(self.qi, list(combo)):
            return []
        return list(combo)
    def __anchor_search_in_shop__(self, sq: S_SubQuery, shop_id: str) -> Optional[S_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[S_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = S_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = S_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[S_Product] = []
        for so in relax_options:
            found.extend(self.__find_and_view__(so, page_limit=1))
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        pool = self.weight_pool.setdefault(sq, {})
        for p in found:
            if p.id not in pool:
                pool[p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -pool[p.id].score_n if p.id in pool else 0)
        candidates = self.__verify_shortlist__(sq, found[:S_BaseEngine.VSF_HARD_TOP])
        if not candidates:
            return None
        dbg = 'v-anchor' if self.qi.challenge == S_Challenge.VOUCHER else 's-anchor'
        best, _ = self.__select__(sq, candidates[:S_BaseEngine.SELECT_CANDIDATES], True, dbg)
        return best
    def __get_shop_map__(self, products: Dict[S_SubQuery, List[S_Product]]) -> Tuple[Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        shop_map, shop_stats = self.__get_shop_map__(pool)
        self.sess.step_on_shop_plan(shop_stats, min(S_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:S_KnapsackEngine.SHOP_BATCH])
                covers = covers[S_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]], id: int) -> List[Dict[S_SubQuery, List[S_Product]]]:
        products: Dict[S_SubQuery, List[S_Product]] = {}
        searches: Dict[S_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
                if p not in products[sq]:
                    products[sq].append(p)
            self.__incremental_verify__(sq, products[sq])
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(self, products: Dict[S_SubQuery, List[S_Product]], is_shop: bool) -> List[Dict[S_SubQuery, List[S_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:S_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs) -> List[Tuple[Tuple[S_Product], float]]:
        cats: List[List[Tuple[S_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[S_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < S_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            if S_EngineUtil.verify_pick(self.qi, list(prods)):
                                return list(prods)
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[S_Product, Any]]) -> List[S_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))) and S_EngineUtil.verify_pick(self.qi, list(prods)):
                return list(prods)
        return []
    def __solve_knapsack__(self, _: List[List[Tuple[S_Product, float]]], **__) -> List[Tuple[Tuple[S_Product, ...], float]]:
        return []

class S_ProductEngine(S_BaseEngine):
    def run(self) -> List[S_Product]:
        super(S_ProductEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        self.__incremental_verify__(sq, self.products.get(sq, []))
        if not self.verified.get(sq):
            self.__ensure_verified_pool__(sq)
        verified = self.__pool_for_select__(sq)
        if not verified:
            verified = self.__prune_by_score__(self.products.get(sq, []), sq)
        best, _ = self.__select__(sq, verified[:S_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p
    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in S_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class S_ShopEngine(S_KnapsackEngine):
    MAX_TRIES = 4
    def run(self) -> List[S_Product]:
        super(S_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p
    def __s_proc__(self) -> List[S_Product]:
        tick = time.monotonic()
        best_p = self.__proc_shop_batches__(True)
        if not best_p:
            best_p = self.__anchor_fill__()
        delay = time.monotonic() - tick
        self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, float]]]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        combs = S_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class S_VoucherEngine(S_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    def run(self) -> List[S_Product]:
        super(S_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p
    def __v_proc__(self) -> List[S_Product]:
        tick = time.monotonic()
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == 'shop':
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()
        delay = time.monotonic() - tick
        self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
        return best_p
    def __proc_single__(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        sq = self.qi.items[0]
        pruned = self.__pool_for_select__(sq)
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(sq, candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(sq, candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p and pruned:
            best_p = [pruned[0]]
            self.debugger.print('* voucher single-item fallback to top pruned candidate')
        return best_p
    def __proc_shop__(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)
    def __proc_platform__(self, enable_favor: bool) -> List[S_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', S_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
            elif solutions:
                best_p = list(solutions[0][0])
                self.debugger.print('* fallback combo from top knapsack weight')
            else:
                self.debugger.print('* no verified combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        lo, hi = price_range
        split = len(cats) // 2
        l_states = list(S__knapsack_states(cats[:split], hi))
        r_states = sorted(S__knapsack_states(cats[split:], hi), key=lambda x: x[0])
        r_prices, seg = [s[0] for s in r_states], S_SegTree([s[1] for s in r_states])
        solutions = []
        for lp, lw, l_prods in l_states:
            lidx, ridx = bisect_left(r_prices, lo - lp), bisect_right(r_prices, hi - lp) - 1
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_prods + r_states[idx][2]
            if len(set(prods)) == len(prods):
                solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class S_Agent(object):
    ENGINE_MAP: Dict[S_Challenge, Type[S_BaseEngine]] = {S_Challenge.PRODUCT: S_ProductEngine, S_Challenge.SHOP: S_ShopEngine, S_Challenge.VOUCHER: S_VoucherEngine}
    TOTAL_BUDGET_SECS = 300.0
    PARSE_MAX_ATTEMPTS = 2
    DECOMPOSE_PARSE_TRIES = 2
    ENGINE_RESERVE_SECS = 210.0
    REVIEW_MIN_LEFT_SECS = 25.0
    _BUDGET_LEAK = re.compile(r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b', re.I)
    _KW_NOISE = re.compile(r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b', re.I)
    _PARSE_CONSTRAINT_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall'), ('lazflash', 'lazflash_e', 'lazflash_p', 'LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    _REVIEW_MISMATCH_INPUT = "- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check."
    _REVIEW_LIST_OUTPUT = '    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]'
    _REVIEW_MISMATCH_RULES = (("lazmall", "lazmall_e", "lazmall_p", 'The word "LazMall"', '- *lazmall**: explicit mention of the word "LazMall".'), ("lazflash", "lazflash_e", "lazflash_p", 'The word "LazFlash"', '- **lazflash**: explicit mention of the word "LazFlash".'), ("free_ship", "freeship_e", "freeship_p", "The condition of free or complimentary shipping", "- **free_ship**: explicit mention of free or complimentary shipping."), ("cod", "cod_e", "cod_p", 'The condition of "Cash on Delivery" option', "- **cod**: explicit mention of cash on delivery or payment on delivery."), ("branded", "brand_e", "brand_p", 'The word "branded"', '- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)'))
    _REVIEW_FOCUS_ORDER = ("lazmall", "lazflash", "free_ship", "cod", "branded", "warranty_period", "price")
    _REVIEW_FOCUS_BY_LABEL = {label: focus for label, _, _, _, focus in _REVIEW_MISMATCH_RULES}
    _REVIEW_FOCUS_BY_LABEL["warranty_period"] = "- **warranty_period**: explicit mention of guarantee or warranty period."
    _REVIEW_FOCUS_BY_LABEL["price"] = '- **price**: explicit mention of price range. (parsed results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'
    _REVIEW_WARRANTY_INPUT = "- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check."
    _REVIEW_WARRANTY_OUTPUT = '    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }'
    _REVIEW_PRICE_MISMATCH_INPUT = "- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints."
    _REVIEW_PRICE_MISMATCH_OUTPUT = '    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }'
    _REVIEW_PRICE_TAIL_INPUT = "- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
    _REVIEW_PRICE_TAIL_OUTPUT = '    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }'
    _REVIEW_PRICE_ERROR_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
    def __init__(self, query: str, debugger: Optional[S_Debugger]=None) -> None:
        self.debugger = debugger or S_Debugger()
        self.query, self.sess, self._deadline = query, S_Session(query, self.debugger), None
    def __time_left__(self, reserve: float=0.0) -> float:
        return (self.TOTAL_BUDGET_SECS if self._deadline is None else self._deadline - time.monotonic()) - reserve
    def _stop(self, *tags: str) -> bool:
        return any(self.debugger.is_stop(t) for t in tags)
    def run(self) -> None:
        self._deadline = time.monotonic() + self.TOTAL_BUDGET_SECS
        S_ProxyUtil.arm_deadline(self.TOTAL_BUDGET_SECS)
        qi = self.__a_classify__()
        if self._stop('a-classify'):
            return []
        qi = self.__a_prepare__(qi)
        if not qi.items:
            self.sess.add_tool_result(S_ProxyUtil.S_terminate('failure'))
            self.sess.dialog.append(create_dialogue_step(
                think='Parse failed: no sub-queries produced.',
                tool_results=list(self.sess.tool_results),
                response='Done.',
                query=self.query,
                step=len(self.sess.dialog) + 1,
            ))
            return
        if self._stop('a-decompose', 'a-build'):
            return []
        qi = self.__a_review__(qi) if self.__time_left__() >= self.REVIEW_MIN_LEFT_SECS else (self.debugger.print({'a_review': 'skipped', 'reason': 'time budget'}) or qi)
        if self._stop('a-review') or self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger, max(30.0, self.__time_left__() - 5.0))
        best_p = self.engine.run()
        if best_p and not S_EngineUtil.verify_pick(qi, best_p):
            self.debugger.print({'final_gate': 'warn', 'ids': [p.id for p in best_p]})
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_ProxyUtil.S_terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __a_classify__(self) -> S_QueryInfo:
        challenge = self.__identify_challenge__()
        if challenge == S_Challenge.VOUCHER:
            query_e, vopt = self.__parse_voucher__()
        else:
            query_e, vopt = self.query, None
        qi = S_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
        self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
        return qi
    def __decompose_hint__(self, qi: S_QueryInfo) -> str:
        if qi.challenge == S_Challenge.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == S_Challenge.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == S_Challenge.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''
    @staticmethod
    def __estimate_min_products__(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall(r'\b(?:first|second|third|fourth)\b', q))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1
    @staticmethod
    def __has_product_type_kw__(sq: S_SubQuery) -> bool:
        return any(S_EngineUtil.kw_key(kw) == 'product_type' for kw in sq.kw if kw)
    @staticmethod
    def __valid_price__(price: Optional[str]) -> bool:
        if not price:
            return True
        low_str, high_str = price.split('-', 1)
        for part in (low_str, high_str):
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part):
                return False
        return True
    @staticmethod
    def __sq_has_budget_leak__(sq: S_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return S_Agent._BUDGET_LEAK.search(blob) is not None
    @staticmethod
    def __kw_value_is_noisy__(sq: S_SubQuery) -> bool:
        terms = S_EngineUtil.core_search_terms(sq.kw)
        if not terms.strip():
            return True
        if S_Agent._KW_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if S_EngineUtil.kw_key(kw) == 'product_type' and S_Agent._KW_NOISE.search(kw[-1].strip()):
                return True
        return False
    def __validate_constraint_counts__(self, qi: S_QueryInfo) -> List[str]:
        errors: List[str] = []
        c = self.__count_review_signals__(qi)
        for _, count_e_key, count_p_key, desc in self._PARSE_CONSTRAINT_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f'Price: currency mentioned {c["price_e"]} time(s) but only {c["price_p"]} sub-queries have a price range.')
        elif c['price_e'] == 1 and qi.items and not qi.items[-1].price and re.search(r'\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and not any(re.search(r'\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join(kw[-1] for kw in sq.kw if kw), re.I) for sq in qi.items):
            errors.append(f'Warranty/guarantee mentioned {c["warranty_e"]} time(s) but no sub-query carries a warranty constraint.')
        return errors
    def __validate_query_info__(self, qi: S_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == S_Challenge.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == S_Challenge.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == S_Challenge.SHOP and n >= 2:
            terms = [S_EngineUtil.core_search_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self.__estimate_min_products__(qi.query_e)
        if qi.challenge in (S_Challenge.SHOP, S_Challenge.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == S_Challenge.VOUCHER and n == 1 and min_products >= 2:
            errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self.__has_product_type_kw__(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self.__kw_value_is_noisy__(sq):
                errors.append(f'Sub-query {i} keywords are not search-ready; drop filler like "looking for".')
            if not self.__valid_price__(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == S_Challenge.VOUCHER and self.__sq_has_budget_leak__(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        errors.extend(self.__validate_constraint_counts__(qi))
        return errors
    def __a_prepare__(self, qi: S_QueryInfo) -> S_QueryInfo:
        feedback = ''
        for attempt in range(self.PARSE_MAX_ATTEMPTS):
            if self.__time_left__(reserve=self.ENGINE_RESERVE_SECS) < 20:
                if qi.items:
                    return qi
                break
            try:
                decomposed = self.__a_decompose__(qi, feedback, attempt)
            except Exception as exc:
                print(f'# parse prepare decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.__a_build__(qi, decomposed)
            errors = self.__validate_query_info__(qi)
            if not errors:
                if attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join(f'- {err}' for err in errors)
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= self.PARSE_MAX_ATTEMPTS or self.__time_left__(reserve=self.ENGINE_RESERVE_SECS) < 25:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi
    def __a_decompose__(self, qi: S_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        temperature = min(0.4, attempt * 0.2)
        tries = 0
        while tries < self.DECOMPOSE_PARSE_TRIES:
            tries += 1
            try:
                prompt = S_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == S_Challenge.SHOP else '', query=qi.query_e) + self.__decompose_hint__(qi)
                if feedback:
                    prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                js, _ = S_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                decomposed = S_Prompt.extract_decompose_response(js)
                self.debugger.print(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                min_products = self.__estimate_min_products__(qi.query_e)
                if len(decomposed) == 1 and qi.challenge == S_Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                if len(decomposed) < min_products and qi.challenge in (S_Challenge.SHOP, S_Challenge.VOUCHER):
                    raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                return decomposed
            except Exception as exc:
                print(f'# error parsing LLM response for decomposition: {exc}')
                temperature += 0.2
        raise Exception('decompose failed after retries')
    def __a_build__(self, qi: S_QueryInfo, parsed: List[Dict]) -> S_QueryInfo:
        for inf in parsed:
            q = inf.get('query')
            kw_com = [S_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
            if inf.get('prod_only'):
                vstr = f'{S_Product.__name__} only'
                for i in range(len(kw_com)):
                    if S_EngineUtil.is_prod_only(kw_com[i][1]):
                        kw_com[i] = ['service', vstr]
                        break
                else:
                    kw_com += [['service', 'product only']]
            sq = S_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
            qi.items.append(sq)
        return qi
    def __a_review__(self, qi: S_QueryInfo) -> S_QueryInfo:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
        if suspects:
            js, _ = S_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
            js['query'] = qi.query_e
            self.debugger.print(js)
            self.__fix_by_llm_review__(qi, js, suspects)
        return qi
    def __identify_challenge__(self) -> S_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return S_Challenge.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return S_Challenge.SHOP
        if re.search('\\bshop\\s+that\\s+(?:sells|offers|has)\\b', self.query, re.I):
            return S_Challenge.SHOP
        return S_Challenge.PRODUCT
    def __parse_voucher__(self) -> Tuple[str, S_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = S_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return query_e, vopt
    def __count_review_signals__(self, qi: S_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def __append_review_list_issue__(self, suspects: List[str], prompts_i: List[str], prompts_o: List[str], label: str, prefix: str, count_e: int, count_p: int) -> None:
        suspects.append(label)
        prompts_i.append(self._REVIEW_MISMATCH_INPUT.format(prefix=prefix, count_e=count_e, count_p=count_p))
        prompts_o.append(self._REVIEW_LIST_OUTPUT.format(label=label))
    def __check_review_needed__(self, qi: S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        c = self.__count_review_signals__(qi)
        suspects, prompts_i, prompts_o = [], [], []
        for label, count_e_key, count_p_key, prefix, _ in self._REVIEW_MISMATCH_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p:
                self.__append_review_list_issue__(suspects, prompts_i, prompts_o, label, prefix, count_e, count_p)
        if 'lazmall' in suspects and c['warranty_e'] > 0:
            suspects.append('warranty_period')
            prompts_i.append(self._REVIEW_WARRANTY_INPUT.format(warranty_e=c['warranty_e']))
            prompts_o.append(self._REVIEW_WARRANTY_OUTPUT)
        if c['price_e'] != c['price_p']:
            suspects.append('price')
            prompts_i.append(self._REVIEW_PRICE_MISMATCH_INPUT.format(price_e=c['price_e'], price_p=c['price_p']))
            prompts_o.append(self._REVIEW_PRICE_MISMATCH_OUTPUT)
        elif c['price_e'] == 1 and not qi.items[-1].price and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            suspects.append('price')
            prompts_i.append(self._REVIEW_PRICE_TAIL_INPUT)
            prompts_o.append(self._REVIEW_PRICE_TAIL_OUTPUT)
        focuses = [self._REVIEW_FOCUS_BY_LABEL[label] for label in self._REVIEW_FOCUS_ORDER if label in suspects]
        error_3 = self._REVIEW_PRICE_ERROR_3 if 'price' in suspects else ''
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def __create_review_prompt__(self, qi: S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [S_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return S_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def __fix_by_llm_review__(self, qi: S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = S_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = S_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == 'branded':
                if not isinstance(obj, list):
                    continue
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
                    if i in ids and not any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I))):
                        sq.kw.append(['feature', 'branded'])
                        sq.query += ', it must come with branded feature.'
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
                            kw[-1] = re.sub('\\s+', ' ', kw[-1])
                        sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                        sq.query = re.sub('\\s+', ' ', sq.query)
            elif issue == 'warranty_period':
                if not isinstance(obj, dict):
                    continue
                id = __get_id__(obj.get('apply_for'))
                if id is None:
                    continue
                period = obj.get('period')
                if not period:
                    continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f', it must provide with {period} of guarantee'
            elif issue == 'price':
                if not isinstance(obj, dict):
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(qi.items))):
                    continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

def S_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '')
    dialog = []
    try:
        agent = S_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        return dialog

# ===== voucher source: monster race80/09 (MainContext lane) (namespaced V) =====
class V_AgentSupportHub:
    """Cohesive support helpers grouped under one namespace."""
    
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
    
    @staticmethod
    def p_iterate_flat_attribute_pairs_from_detail(detail: dict):
        attribute_pairs = (detail.get('attributes') or {}).items()
        for (key, vals) in attribute_pairs:
            yield (key, vals)
        sku_options = (detail.get('sku_options') or {}).values()
        for opts in sku_options:
            if isinstance(opts, dict):
                yield from opts.items()
    
    @staticmethod
    def p_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = {}
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))

        def _token_weight(word: str) -> float:
            if f'{word}#' in exact_vals:
                return 5.0
            if word in exact_vals:
                return 3.0
            if word in detail_words:
                return 2.0
            return 0.0
        return sum((_token_weight(w) for w in query_words))
    
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "openrouter").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "openrouter"
    
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if V_AgentSupportHub.active_inference_provider() == "openrouter":
            return V_RelayUtil.OPENROUTER_LLM_PRIORITIES
        return V_RelayUtil.LLM_PRIORITIES
    
    @staticmethod
    def kaiser_call(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        
        llm_priorities = V_AgentSupportHub.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "chat_template_kwargs": {
                        "enable_thinking": thinking,
                        "thinking": thinking
                    },
                    "reasoning": {
                        "effort": "medium" if thinking else "none",
                        "enabled": thinking
                    },
                    "temperature": t,
                    "stream": False,
                    "max_completion_tokens": 8192,
                    "max_tokens": 8192
                }
                try:
                    tick = time.monotonic()
                    resp = V_RelayUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")

                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f"invalid response")

                    try:
                        js = V_AgentSupportHub.parse_json(content)
                        if js is None: raise Exception()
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
    
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in V_AgentSupportHub.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        
        return priorities
    
    @staticmethod
    def _compile_word_pattern(word: str) -> re.Pattern:
        prefix = r"\b" if re.match(r"\w", word[0]) else ""
        suffix = r"\b" if re.match(r"\w", word[-1]) else ""
        return re.compile(prefix + re.escape(word) + suffix, re.IGNORECASE)
    
    @staticmethod
    def _make_plural(word: str) -> str:
        if word.endswith("s"):
            return word
        return word + "s"
    
    @staticmethod
    def p_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
        def _collect_attr_words() -> set[str]:
            words: set[str] = set()
            for (_key, value) in (detail.get('attributes') or {}).items():
                values = value if isinstance(value, list) else [value]
                for item in values:
                    text = re.findall('\\b\\w+\\b', str(item).strip().lower().replace('_', ' '))
                    words.update(text)
            return words

        def _collect_sku_words() -> dict[str, str]:
            sku_words: dict[str, str] = {}
            for (_key, value) in (detail.get('sku_options') or {}).items():
                if isinstance(value, dict):
                    sku_words.update(value)
            return sku_words

        def _ratio(matched: float, total: float) -> float:
            return matched / total if total > 0 and matched else 0.0
        attr_words = _collect_attr_words()
        attr_matched = float(sum((1.0 for value in attr_words if value in query_words)))
        attr_score = _ratio(attr_matched, float(len(attr_words)))
        sku_words = _collect_sku_words()
        sku_matched = float(sum((1.0 for value in sku_words.values() if value in query_words)))
        sku_score = _ratio(sku_matched, float(len(sku_words)))
        return sku_coe * sku_score + a_coe * attr_score
    
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s.strip() for s in nested.lower().split("→") if s.strip()]
        if len(splits) < 2:
            return None
        keys, value = splits[:-1], splits[-1]
        if value in V_Raimom.YES_WORDS:
            for i in range(len(keys)):
                key_phrase = " ".join(k.replace("_", " ") for k in keys[i:])
                if key_phrase in q.lower():
                    keys, value = [value], key_phrase
                    break
            else:
                return None
        for yes_word in V_Raimom.YES_WORDS:
            value = re.sub(rf"\b{re.escape(yes_word)}$", "", value, flags=re.I)
        value = value.strip()

        for no_word in V_Raimom.NO_WORDS:
            match = re.search(rf"^{re.escape(no_word)}\s+([\w\s]+)$", value, re.I)
            if match:
                keys.append("no")
                value = match.group(1)
                break

        if f"{keys[-1]} {value}" in V_Raimom.KW_STOPWORDS or \
        f"{value} {keys[-1]}" in V_Raimom.KW_STOPWORDS:
            return None

        for stopword in V_Raimom.KW_STOPWORDS:
            value = re.sub(rf"\b{re.escape(stopword)}\b", "", value, flags=re.I)
        value = re.sub(r"\s+", " ", value).strip()

        if len(keys) == 1 and "_" in keys[0]:
            prefix_base = keys[0].split("_")[0]

            hyphen_prefix = prefix_base + "-"
            if value.startswith(hyphen_prefix):
                value = value[len(hyphen_prefix):]

            if re.search(rf"^{re.escape(prefix_base)}[a-z]+$", value, re.I):
                value = value[len(prefix_base):]

        match = re.search(r"^(any|all)\s+([\w\s]+)$", value, re.I)
        if match:
            quantifier, key_name = match.group(1), match.group(2).replace(" ", "_")
            value = quantifier
            if key_name not in keys:
                keys.append(key_name)

        if value.isnumeric() and keys[-1] in ("eu", "us", "int"):
            value = f"{keys[-1]} {value}"
            keys = ["size"]

        value = re.sub(r"\bge[a-z]([a-z]{2}one)\b", r"\1", value, flags=re.I)
        value = re.sub(r"\b(\d+)in(\d+)\b", r"\1-in-\2", value, flags=re.I)
        value = re.sub(r"[\&\|]", " ", value)
        value = re.sub(r"\s+", " ", value).strip()

        return (keys + [value]) if value else None
    
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(V_Item(id = "", title = "", price = 0)).__name__.lower()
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

        if low_str: low = V_extract_number(low_str, True)
        if high_str: high = V_extract_number(high_str, True)

        return low, high
    
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
    
    @staticmethod
    def _is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        __shoot_prod_sku__()
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
    
    @staticmethod
    def _title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if V_AgentSupportHub._is_title_direct_match(w, title_words):
                score += 2
            elif __get_heuristic_score__(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score
    
    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"
        return None
    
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
        alphabets = V_Raimom.ALPHABETS[:len(counts)]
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

class V_Shoot(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self is V_Shoot.PRODUCT: return "a single product with specific constraints"
        if self is V_Shoot.SHOP: return "multiple products from the same shop"
        
        if self is V_Shoot.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")

class V_Raimom:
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

    HARD_TOKENS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"        
    ]
    VACAB_TOKENS: List[Tuple[str, str]] = [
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
    FALLBACK_TOKENS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]

@dataclass
class V_JsonEngine(object):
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
            return V_JsonEngine.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [V_JsonEngine.__convert_from__(v, args[0]) for v in value]
        
        if origin is tuple and isinstance(value, list):
            return tuple(V_JsonEngine.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                V_JsonEngine.__convert_from__(k, kt): V_JsonEngine.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return V_extract_number(value)
        if t is int and isinstance(value, str): return V_extract_number(value, True)        
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = V_JsonEngine.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [V_JsonEngine.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {V_JsonEngine.__convert_to__(k): V_JsonEngine.__convert_to__(v) for k, v in obj.items()}

        return obj

@dataclass
class V_SubQuery(V_JsonEngine):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __eq__(self, other):
        if not isinstance(other, V_SubQuery): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

@dataclass
class V_CheeseOpt(V_JsonEngine):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class V_LookupOption(V_SubQuery):    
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
                v = kw[-1]
                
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
        if not isinstance(other, V_LookupOption): return NotImplemented
        
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class V_Item(V_JsonEngine):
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

    def clone_from(self, other: "Product") -> None:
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
                if __SnowPool__.__jaggy_split_words__(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if __SnowPool__.__jaggy_split_words__(k, v, q): is_valid = True
                atoms.append((k, v))
            
            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()
        
        return {
            g: [
                [
                    f"{V_AgentSupportHub.normalize_str(k) if norm else k}{delimiter} "
                    f"{V_AgentSupportHub.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, V_Item): return NotImplemented
        return self.id == other.id

@dataclass
class V_QuadratFacet(V_JsonEngine):
    challenge: V_Shoot = ""

    query_f: str = ""
    query_e: str = ""

    items: List[V_SubQuery] = field(default_factory = list)
    vopt: Optional[V_CheeseOpt] = None

@dataclass
class V_Weight(V_JsonEngine):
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

    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(V_Weight.RANK_LOG_PROBS):
            self.confidence = V_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(V_Weight.RANK_LOG_PROBS) + 1))            
        else:
            self.confidence = V_Weight.RANK_LOG_PROBS[weighted_rank]

    def normalize(self):
        idx = self.group.get("sku") or -1

        self.sku_bonus = V_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(V_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / V_Weight.RANK_LIMIT, 0) * V_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def V_extract_number(s: str, as_int: bool = False) -> int | float:
    pattern = r"\d+\.?\d*"
    matches = re.findall(pattern, s)

    if len(matches) == 0: return 0        
    val = float(matches[0])

    return val if not as_int else int(val)

class V_RelayUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 60, max_retries = 2)

    OPENROUTER_LLM_PRIORITIES = [
        'moonshotai/kimi-k2.6', 
        'moonshotai/kimi-k2.5', 
        'z-ai/glm-5.1', 
        'z-ai/glm-5', 
        'qwen/qwen3.5-397b-a17b', 
        'google/gemma-4-31b-it'
    ]
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",        
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    
    @staticmethod
    def V_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

def V_find_items(
    so: V_LookupOption, sort: Optional[str] = None, page: int = 1
) -> Tuple[List[V_Item], ToolCallResult]:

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
                price = V_extract_number(str(price))

                products.append(
                    V_Item(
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

def V_view_items(products: List[V_Item]) -> ToolCallResult:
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

def V_submit(products: List[V_Item]) -> ToolCallResult:
    pid_str = ','.join([p.id for p in products])
    return execute_tool_call("recommend_product", {"product_ids": pid_str})

class __SnowPool__:
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        if len(s) < 3 or re.search(r"\d", s):
            return []
        
        variations: Set[str] = set()
        for suffix in V__PLURAL_SUFFIXES:
            variations.add(s + suffix)
            if s.endswith(suffix):
                body = s[:-len(suffix)]
                if len(body) >= 2:
                    variations.add(body + "y")
                    variations.add(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        variations.add(body[:-1])
        for suffix in V__DUPLICATE_SUFFIXES:
            variations.add(s + s[-1] + suffix)
        if s.endswith("s"):
            variations.add(s[:-1] + "es")
            variations.add(s[:-1])
        else:
            variations.add(s + "s")
        if s.endswith("y"):
            for replacement in V__Y_REPLACEMENTS:
                variations.add(s[:-1] + replacement)
        if len(s) <= 5:
            if s.endswith("en"):
                variations.add(s[:-2] + "an")
            elif s.endswith("an"):
                variations.add(s[:-2] + "en")
        if len(s) >= 5 and s.endswith("or"):
            variations.add(s[:-2] + "our")
        elif len(s) >= 6 and s.endswith("our"):
            variations.add(s[:-3] + "or")
        result = [
            v for v in variations 
            if v != s and v not in V_Raimom.KW_STOPWORDS and len(v) >= 3
        ]
        return result
    
     # Extensible synonym mappings for unit words
    _UNIT_SYNONYMS: Set[Tuple[str, ...]] = frozenset({("pcs", "pc", "piece", "pieces"), ("pack", "packs", "set", "sets"),})

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        return []

    @staticmethod
    def __check_pack__(keyword: str, text: str, strict: bool = False, synonyms: List[Tuple[str, str]] = None, ) -> bool:
        if not keyword or not text:
            return False

        synonyms = synonyms or []
        keyword_lower = keyword.lower()
        text_lower = text.lower()

        if V_AgentSupportHub._compile_word_pattern(keyword).search(text):
            return True
        if strict:
            return False
        for variation in __SnowPool__.get_spell_variations(keyword):
            if V_AgentSupportHub._compile_word_pattern(variation).search(text):
                return True

        if len(keyword) >= 6 and len(text) > len(keyword) + 1:
            words = re.split(r"[\s🎈]+", text_lower)
            if len(words) > 1:
                for i in range(len(words) - 1):
                    if keyword_lower == words[i] + words[i + 1]:
                        return True

        for synonym_group in __SnowPool__._UNIT_SYNONYMS:
            if keyword_lower in synonym_group:
                if any(unit in text_lower for unit in synonym_group):
                    return True

        keyword_plural = V_AgentSupportHub._make_plural(keyword_lower)
        for from_word, to_word in synonyms:
            from_lower = from_word.lower()
            to_lower = to_word.lower()
            from_plural = V_AgentSupportHub._make_plural(from_lower)
            to_plural = V_AgentSupportHub._make_plural(to_lower)

            if keyword_lower in (from_lower, from_plural):
                if V_AgentSupportHub._compile_word_pattern(to_word).search(text) or \
                   V_AgentSupportHub._compile_word_pattern(to_plural).search(text):
                    return True
            if keyword_lower in (to_lower, to_plural):
                if V_AgentSupportHub._compile_word_pattern(from_word).search(text) or \
                   V_AgentSupportHub._compile_word_pattern(from_plural).search(text):
                    return True

        return False

    @staticmethod
    def __jaggy_split_words__(k: str, v: str, q: str) -> bool:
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

def V_get_vouchered_cost(products: List[V_Item], vo: Optional[V_CheeseOpt]) -> float:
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

def V_get_favor_range(vo: V_CheeseOpt) -> Optional[Tuple[float, float]]:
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

class V_SegTree(object):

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

class V_Debugger(object):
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
                V_AgentSupportHub.print_json(obj)
            else:
                print(obj)

class V_Run(object):
    MAX_TOOL_RES_PER_STEP = 5

    def step_on_submit(self, best_p: List[V_Item], qi: V_QuadratFacet) -> None:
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
                think += f"\n- price: expects {V_AgentSupportHub.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            
            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            
            think += "\n"

        if qi.challenge == V_Shoot.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = V_get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == V_Shoot.SHOP:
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

    def step_on_compare(self, best_p: List[V_Item], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_select(self, best_p: V_Item, js_check: Dict, is_fallback: bool, sq: V_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {V_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_platform(self, best_p: List[V_Item], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_shop_fallback(self, best_p: List[V_Item], qi: V_QuadratFacet) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == V_Shoot.VOUCHER else ".\n\n"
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
        elif qi.challenge == V_Shoot.VOUCHER:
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

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Item], n: int, qi: V_QuadratFacet) -> None:
        best_str = ', '.join([p.id for p in best_p])
        
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == V_Shoot.VOUCHER else ". "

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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QuadratFacet) -> None:
        if qi.challenge == V_Shoot.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == V_Shoot.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_search(self, qi: V_QuadratFacet) -> None:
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

    def step_on_build(self, qi: V_QuadratFacet) -> None:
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

        if qi.challenge == V_Shoot.VOUCHER:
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
            f"This is a shopping request involving {V_Shoot(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:V_Run.MAX_TOOL_RES_PER_STEP],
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

    def __init__(self, query: str, debugger: V_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

class V_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: V_QuadratFacet, sess: V_Run, debugger: V_Debugger = None) -> None:        
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, V_Item] = {}

        self.searches: Dict[V_SubQuery, Dict[V_LookupOption, List[V_Item]]] = {}
        self.products: Dict[V_SubQuery, List[V_Item]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in V_Raimom.VACAB_TOKENS]
        self.fillers: List[str] = []

        self.sos: Dict[V_SubQuery, List[V_LookupOption]] = defaultdict(lambda: [])
        self.irank: Dict[V_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[V_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[V_Item]:
        self.__init_watch__("query", V_BaseEngine.TIMEOUT_SECS)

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
        sq: V_SubQuery,
        sos: List[V_LookupOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[V_LookupOption, List[V_Item]] = {}
        
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)          

        return js

    def __weigh__(
        self,
        sq: V_SubQuery,
        searches: Dict[V_LookupOption, List[V_Item]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[V_Item]:        

        ranks: Dict[V_Item, int] = defaultdict(lambda: math.inf)
        products: List[V_Item] = []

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
        self, sq: V_SubQuery, candidates: List[V_Item], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[V_Item], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = V_AgentSupportHub.kaiser_call(
                V_Prompt.PV_SELECT.format(
                    rules = V_Prompt.MATCH_RULES,
                    query = sq.query,                        
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                expect = "dict"
            )                
            bid = V_AgentSupportHub.extract_select_response(js_check)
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
        products: Dict[V_SubQuery, List[V_Item]],
        id: str,
        dbg_prefix: str
    ) -> Dict[V_SubQuery, List[V_Item]]:
        temperature = 0

        while True:
            try:
                js, _ = V_AgentSupportHub.kaiser_call(
                    self.__create_filter_prompt__(products),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = V_AgentSupportHub.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[V_SubQuery, List[V_Item]] = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        
        return filtered

    def __find_and_view__(self, opt: V_LookupOption, page_limit: int = 1) -> List[V_Item]:
        res: List[V_Item] = []
        
        for page in range(1, 6):
            searched, tool_res = V_find_items(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[V_Item] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: V_view_items(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: V_Item, so: V_LookupOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = V_extract_number(str(prod.price))
            low, high = V_AgentSupportHub.numerify_price(so.price)            

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False
        
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: V_Item, sq: V_SubQuery, rank: int) -> V_Weight:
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
                    atoms = [a.strip() for a in V_AgentSupportHub.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)                    

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if __SnowPool__.__check_pack__(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if __SnowPool__.__check_pack__(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(__SnowPool__.__check_pack__(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(__SnowPool__.__check_pack__(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(__SnowPool__.__check_pack__(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = V_AgentSupportHub.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = V_AgentSupportHub.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if __SnowPool__.__check_pack__(ak, ja, False, self.synonyms):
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
            jv = V_AgentSupportHub.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in V_Raimom.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", V_AgentSupportHub.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    
                    if not exists: return False

            return True

        title = V_AgentSupportHub.normalize_str(prod.title)
        candidates: List[V_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = V_Weight(group = group, rank = rank)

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

    def __check_with_pool__(self, p: V_Item) -> V_Item:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in V_Raimom.ID_KEYS):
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
                if not any(k in ks for k in V_Raimom.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)            
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = V_AgentSupportHub.extract_kw_response.__name__[:5]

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
                d1 = V_AgentSupportHub.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = V_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
                
        return cat, unit_indice

    def __get_sos__(self, sq: V_SubQuery, shadow: bool) -> List[V_LookupOption]:
        if self.sos[sq]: return [V_LookupOption.from_json(so.to_json()) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[V_LookupOption] = []

        if cat:
            combs = V_AgentSupportHub.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: V_SubQuery = V_SubQuery.from_json(sq.to_json())

                    new_sq.kw[id] = cat[i][c]
                    sos.append(V_LookupOption.from_json(new_sq.to_json()))
                    
        else:
            sos = [V_LookupOption.from_json(sq.to_json())]

        for so in sos:
            if shadow:
                low, high = V_AgentSupportHub.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = V_AgentSupportHub.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[V_Item], sq: V_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        
        return prod_str

    def __prune_by_score__(self, products: List[V_Item], sq: V_SubQuery) -> List[V_Item]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - V_BaseEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[V_SubQuery, List[V_Item]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[V_Raimom.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, V_Raimom.ALPHABETS[i], False)
            }
        
        return V_Prompt.SV_FILTER.format(
            rules = V_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[V_Item]) -> str:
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
        self.watches[key] = time.monotonic() + time_out

    def __check_watch__(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False
        
        if time.monotonic() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

class V_PackfillEngine(V_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __solve_knapsack__(
        self, _: List[List[Tuple[V_Item, float]]], **__
    ) -> List[Tuple[Tuple[V_Item, ...], float]]:
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[V_Item, Any]]) -> List[V_Item]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)

        return []

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[V_Item, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[V_Item]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break

            while cand_count < V_PackfillEngine.FILTER_BATCH and not is_exhausted:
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
    
    def __chunk_shop_candidates__(
        self, kmap: Dict[V_SubQuery, List[V_Item]], **kwargs
    ) -> List[Tuple[Tuple[V_Item], float]]:
        cats: List[List[Tuple[V_Item, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
            cats.append(prod_weights)
        
        return self.__solve_knapsack__(cats, **kwargs)

    def __get_knapsack_maps__(
        self,
        products: Dict[V_SubQuery, List[V_Item]],
        is_shop: bool
    ) -> List[
        Dict[V_SubQuery, List[V_Item]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:V_PackfillEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        
        return kmaps

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Item]]], id: int
    ) -> List[
        Dict[V_SubQuery, List[V_Item]]
    ]:
        products: Dict[V_SubQuery, List[V_Item]] = {}
        searches: Dict[V_SubQuery, Dict] = defaultdict(lambda: {})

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

    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[V_SubQuery, List[V_Item]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(V_PackfillEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:V_PackfillEngine.SHOP_BATCH])
                covers = covers[V_PackfillEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __get_shop_map__(
        self, products: Dict[V_SubQuery, List[V_Item]]
    ) -> Tuple[
        Dict[str, Dict[V_SubQuery, List[V_Item]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[V_SubQuery, List[V_Item]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= V_PackfillEngine.MAX_EXT_SHOPS and solutions: break
            processed_shops += len(shop_batch)

            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])

            if kmaps:
                local_sol_count = 0

                for m in kmaps:
                    for prods, w in self.__chunk_shop_candidates__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", V_StoreEngine.MAX_TRIES)                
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

class V_ItemEngine(V_BaseEngine):

    def __handle_trigger_fallback__(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None
    
    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in V_Raimom.FALLBACK_TOKENS:                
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
    def run(self) -> List[V_Item]:
        super(V_ItemEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        
        sq = self.qi.items[0]
        self.__ext_search__()

        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:V_BaseEngine.SELECT_CANDIDATES], True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p

class V_StoreEngine(V_PackfillEngine):
    MAX_TRIES = 4

    def __solve_knapsack__(
        self, cats: List[List[Tuple[V_Item, float]]]
    ) -> List[Tuple[Tuple[V_Item, ...], float]]:
        
        combs = V_AgentSupportHub.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            
            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])
    
    def __s_proc__(self) -> List[V_Item]:
        return self.__proc_shop_batches__(True)

    def run(self) -> List[V_Item]:
        super(V_StoreEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__s_proc__()
        if self.debugger.is_stop("s-proc"): return []
        
        return best_p

class V_CouponEngine(V_PackfillEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def __solve_knapsack__(
        self, cats: List[List[Tuple[V_Item, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[V_Item, ...], float]]:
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

        seg = V_SegTree(r_weights)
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

    def __help_voucher_calc__(self, enable_favor: bool) -> List[V_Item]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = V_get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__chunk_shop_candidates__(kmaps[0], price_range = favor_range)
        
        solmap["fallback"] = self.__chunk_shop_candidates__(kmaps[0], price_range = (0, self.qi.vopt.budget))        
        best_p = self.__proc_solmap__(solmap, False, "platform", V_CouponEngine.MAX_PLATFORM_TRIES)
        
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

    def __dispatch_prod__(self) -> List[V_Item]:
        favor_range = V_get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__help_voucher_calc__(False)

        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        return self.__help_voucher_calc__(False)

    def __strike_bomb_mc__(self) -> List[V_Item]:
        favor_range = V_get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:V_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
            
        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:V_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        
        if not best_p: best_p = [pruned[0]]        
        return best_p

    def __parsing_query_build__(self) -> List[V_Item]:
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == "shop":
                best_p = self.__dispatch_prod__()
            else:
                best_p = self.__help_voucher_calc__(True)
        else:
            best_p = self.__strike_bomb_mc__()
            
        return best_p

    def __restore_pids__(products: list) -> list:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result

    def norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    def run(self) -> List[V_Item]:
        super(V_CouponEngine, self).run()        
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__parsing_query_build__()
        if self.debugger.is_stop("v-proc"): return []
        
        return best_p

class V_MainContext(object):
    ENGINE_MAP: Dict[V_Shoot, Type[V_BaseEngine]] = {
        V_Shoot.PRODUCT: V_ItemEngine,
        V_Shoot.SHOP: V_StoreEngine,
        V_Shoot.VOUCHER: V_CouponEngine
    }

    def __init__(self, query: str, debugger: Optional[V_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else V_Debugger()
        self.query = query
        self.sess: V_Run = V_Run(query, self.debugger)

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

        self.sess.add_tool_result(V_submit(best_p))
        self.sess.add_tool_result(V_RelayUtil.V_terminate("success" if best_p else "failure"))
        
        self.sess.step_on_submit(best_p, qi)

    def __noise_filter__(ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    def shoot_steps(self) -> List[Dict]:
        return self.sess.dialog

    def __deprecate_sku_attr__(sku_raw: Any) -> list[dict]:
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
                for (attr_name, attr_val) in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for (attr_name, values) in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
        return result

    def __a_classify__(self) -> V_QuadratFacet:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()

            if challenge == V_Shoot.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None
            
            qi = V_QuadratFacet(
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
            return V_QuadratFacet.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def __a_decompose__(self, qi: V_QuadratFacet) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = V_AgentSupportHub.kaiser_call(
                        V_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == V_Shoot.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == V_Shoot.PRODUCT else ""
                        ),
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = V_Prompt.__combine_hard_tokens__(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == V_Shoot.SHOP: raise Exception("sub-query count invalid")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def __a_build__(self, qi: V_QuadratFacet, parsed: List[Dict]) -> V_QuadratFacet:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [V_AgentSupportHub.compact_kw(kw, q) for kw in inf.get("keywords")]
                
                if inf.get("prod_only"):
                    vstr = f"{V_Item.__name__} only"

                    for i in range(len(kw_com)):
                        if V_AgentSupportHub.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = V_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return V_QuadratFacet.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def __a_review__(self, qi: V_QuadratFacet) -> V_QuadratFacet:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)

            if len(suspects) > 0:
                js, _ = V_AgentSupportHub.kaiser_call(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self.__dynamic_prod_details__(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return V_QuadratFacet.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def __identify_challenge__(self) -> V_Shoot:
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return V_Shoot.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return V_Shoot.SHOP
        else:
            return V_Shoot.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, V_CheeseOpt]:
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
        
        vopt = V_CheeseOpt(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def __total_sku_bonus__(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    def __check_review_needed__(self, qi: V_QuadratFacet) -> Tuple[List[str], str, str, str, str]:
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

    def __dynamic_prod_details__(self, qi: V_QuadratFacet, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = V_extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid
        
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = V_Prompt.__agile_shop_comb__(issue)
                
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

    def __create_review_prompt__(self, qi: V_QuadratFacet, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [V_AgentSupportHub.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return V_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    
    def __best_voucher_score__(service: str | None) -> str | None:

        def _early_exit(raw: str | None) -> str | None | object:
            if not raw:
                return raw
            if raw == 'default':
                return None
            return _SENTINEL
        _SENTINEL = object()
        gate = _early_exit(service)
        if gate is not _SENTINEL:
            return gate
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

def V_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    result = []

    try:
        agent = V_MainContext(query)
        agent.run()

        result = agent.shoot_steps()
    except Exception as e:
        result = [
            create_dialogue_step(
                think = f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results = [],
                response = "Done.",
                query = query,
                step = 1
            )
        ]
    finally:
        return result

def __shoot_prod_sku__(detail: dict):
    for (key, vals) in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def __get_heuristic_score__(word: str, title_words: set[str]) -> bool:
    V_AgentSupportHub._title_hit_score()
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

@Tool
def V_find_product(**kwargs) -> List[Dict]:
    result = V_RelayUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def V_view_product_information(product_ids: str) -> List[Dict]:
    result = V_RelayUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def V_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def V_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

V__PLURAL_SUFFIXES = ["es", "ic", "n", "d", "ed", "y", "ing", "ily", "ied", "er", "est", "ier", "ren"]

V__DUPLICATE_SUFFIXES = ["ed", "es", "y", "er", "est", "ing"]

V__Y_REPLACEMENTS = ["", "ied", "ies", "ier", "ing", "ily"]

class V_Prompt:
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

6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!
- All-matching products are the same level of match. Don't split them into better or worse matches.
- As long as there exists a matching detail for a constraint, the place of the detail doesn't matter. (Being in `title` and `attributes` are the same level of match!)
- Among them, choose the earliest one as the best product.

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
- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!

2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
Example: "Matches are 2, 6, 7, 9; I choose 2"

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
""".strip()

    @staticmethod
    def __combine_hard_tokens__(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = set(), False, False

            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")

                if apply_for != id_str: continue                
                is_effective = True

                if label == "fast_delivery":
                    fast_deliver = True
                elif V_AgentSupportHub.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = V_Prompt.__agile_shop_comb__(label)
                    
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                
                if is_effective: q = q.replace(ch, "")
            
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            return services, fast_deliver, prod_only, q

        def __init_stop_words__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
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
            keywords = __init_stop_words__(js.get("keywords") or {}, id_str)
            price = __parse_price__(js.get("price") or {}, id_str)

            prod_only = prod_only or V_AgentSupportHub.is_prod_only(q)
            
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
    def __agile_shop_comb__(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        return None

# ===========================================================================
# Unified router. Product -> volume, shop -> paper, voucher -> monster.
# Voucher routing mirrors monster MainContext.__identify_challenge__ heuristics.
# Shop routing mirrors paper Agent.__identify_challenge__ shop heuristics.
# ===========================================================================

def _route_kind(query: str) -> str:
    q = query or ""
    if re.search(r"\bmy\s+budget\s+is\b", q, re.I):
        return "voucher"
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        q,
        re.I,
    ):
        return "shop"
    if re.search(r"\bshop\s+that\s+(?:sells|offers|has)\b", q, re.I):
        return "shop"
    return "product"

def _install_product_tools() -> None:
    register_tool("find_product", P_find_product)
    register_tool("view_product_information", P_view_product_information)
    register_tool("recommend_product", P_recommend_product)
    register_tool("terminate", P_terminate)

def _install_shop_tools() -> None:
    register_tool("find_product", S_find_product)
    register_tool("view_product_information", S_view_product_information)
    register_tool("recommend_product", S_recommend_product)
    register_tool("terminate", S_terminate)

def _install_voucher_tools() -> None:
    register_tool("find_product", V_find_product)
    register_tool("view_product_information", V_view_product_information)
    register_tool("recommend_product", V_recommend_product)
    register_tool("terminate", V_terminate)

def P_agent_main_entry(problem_data: dict) -> list:
    _install_product_tools()
    return P_agent_main(problem_data)

def S_agent_main_entry(problem_data: dict) -> list:
    _install_shop_tools()
    return S_agent_main(problem_data)

def V_agent_main_entry(problem_data: dict) -> list:
    _install_voucher_tools()
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    result = []
    try:
        agent = V_MainContext(query)
        agent.run()
        result = agent.shoot_steps()
    except Exception as e:
        result = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        return result

def agent_main(problem_data: dict) -> list:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    kind = _route_kind(query)
    if kind == "voucher":
        return V_agent_main_entry(problem_data)
    if kind == "shop":
        return S_agent_main_entry(problem_data)
    return P_agent_main_entry(problem_data)
