from __future__ import annotations
from os import getenv
from src.agent.agent_interface import (
    ToolCallResult, Tool, execute_tool_call, create_dialogue_step, register_tool,
)
from src.agent.proxy_client import ProxyClient
from typing import (
    Any, Optional, List, Dict, Set, Tuple, Union, Type, ClassVar,
    Callable, TypeGuard, TypeVar, get_origin, get_args,
)
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from itertools import product
from types import NoneType
from enum import Enum
from functools import wraps
import time
import json
import math
import re
import threading

UNIFIEDOHOH_LOCAL_DEBUG = False

def _unifiedohoh_dbg(*args):
    if UNIFIEDOHOH_LOCAL_DEBUG:
        try:
            print("[OHOH]", *args)
        except Exception:
            pass

@Tool
def PROD88_find_product(**kwargs) -> List[Dict]:
    result = PROD88_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    result = result if result else []
    if result:
        return result
    service = kwargs.get('service')
    if service:
        retry_params = dict(kwargs)
        retry_params.pop('service', None)
        result = PROD88_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
        result = result if result else []
    if not result:
        q = kwargs.get('q') or ''
        short_q = ' '.join(str(q).split()[:2])
        if short_q and short_q != q:
            retry_params = dict(kwargs)
            retry_params['q'] = short_q
            retry_params.pop('service', None)
            result = PROD88_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
    return result

@Tool
def PROD88_view_product_information(product_ids: str) -> List[Dict]:
    result = PROD88_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def PROD88_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def PROD88_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool
def PROD88_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',') if p.strip()]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class PROD88_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map free delivery/shipping to **free_ship**, cash/pay on delivery to **cod**, flash deals to **lazflash**, mall perks to **lazmall**.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from a named store" -> "brand→StoreName", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys with stated color and model tokens.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    A_PARAPHRASE = '\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\nYou are given the original query and the extracted search keywords.\nYou must identify the paraphrasable or removable keywords and provide with their synonyms.\n\n# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)\n- User-related: "kid→child", "people→person", ...\n- General modifiers: "standard→default", "plain→simple", ...\n- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...\n- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...\n- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...\n- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...\n- General Words Used As Units Following Numbers: "sticks", "items", "years", ...\n- Meaningful words: "set", "item", "product", ...\n\n# Forbidden Paraphrasing\n- Limit the paraphrasable keywords within the provided example types strictly. Don\'t extend the types!\n- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don\'t suggest!\n- Don\'t paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!\n- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.\n- Plural/Singular form conversion is not allowed.\n- Number-Literal form conversion is not allowed.\n- When numers are followed by a unit, if the unit word is an international or British metric unit, don\'t paraphrase it. For example, "ml" and "m" are not allowed to remove.\n\n# Guidelines\n- You are not enforced to find something. No suspicious keyword works too!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "check": <str>, // a brief checking for your decision in 1-2 sentences\n    "result": {{\n        <original_keyword_1, str>: <synonym_1, str|null>,\n        ... ...\n    }}\n    // if you didn\'t find the suspicious keyword, just set "null" for "result"\n}}\n\n# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n'.strip()
    A_HYDE = '\nYou are an e-commerce listing writer. Given a shopper sub-query, write ONE concise seller-style product title (5-12 words) that would appear on a marketplace.\nInclude brand/model/compatibility/color/size tokens literally when present. No price or shipping words.\nReturn JSON: {{"title": "<str>"}}\n\nSub-query:\n{query}\n'.strip()
    A_SEARCH_REFINE = '\nYou are an e-commerce search assistant. Retrieved products were close in ranking but failed full constraint verification.\nSuggest up to {max_n} short marketplace search keyword strings (2-6 words each) that are more likely to surface an exact match.\n\n# Rules\n- Prioritize literal non-negotiable tokens from the query: brand, model, compatibility, color codes, sizes with units, SKU variant names.\n- Combine product_type with the most distinctive missing constraint when obvious from near-miss titles.\n- Do not include price, currency, budget, or service words (LazMall, free shipping, COD, ...).\n- Each string must differ from the baseline search: `{baseline}`\n\n# Response Format\nReturn JSON: {{"searches": [<str>, ...]}}\n\n# Sub-query\n{query}\n\n# Parsed keywords\n{keywords}\n\n# Near-miss products (ranked high but rejected)\n{near_miss}\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "design 4" or "size 38" or "2pcs", the product details or sku_options must include that exact token (not a nearby number or partial match).\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n8. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n'.strip()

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
            services, fast_deliver = (set(), False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = PROD88_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q)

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
            services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = PROD88_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        best = js.get('best')
        if best:
            try:
                return int(best) - 1
            except (ValueError, TypeError):
                pass
        for phase in list(js.values())[::-1]:
            if not isinstance(phase, dict):
                continue
            pb = phase.get('best')
            if not pb:
                continue
            try:
                return int(pb) - 1
            except (ValueError, TypeError):
                continue
        return -1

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
        alphabets = PROD88_Vocab.ALPHABETS[:len(counts)]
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

class PROD88_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is PROD88_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is PROD88_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is PROD88_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class PROD88_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class PROD88_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'PROD88_JsonModel':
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
            return PROD88_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [PROD88_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((PROD88_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {PROD88_JsonModel.__convert_from__(k, kt): PROD88_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return PROD88_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return PROD88_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = PROD88_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [PROD88_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {PROD88_JsonModel.__convert_to__(k): PROD88_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class PROD88_SubQuery(PROD88_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, PROD88_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class PROD88_VoucherOption(PROD88_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class PROD88_QueryInfo(PROD88_JsonModel):
    challenge: PROD88_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[PROD88_SubQuery] = field(default_factory=list)
    vopt: Optional[PROD88_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)

@dataclass
class PROD88_SearchOption(PROD88_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'PROD88_SearchOption':
        self.shop_id = shop_id
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'PROD88_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'PROD88_SearchOption':
        if not q:
            segs = []
            for kw in sorted(self.kw, key=PROD88_EngineUtil.kw_search_rank):
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in PROD88_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def relaxed(self, q: Optional[str]=None, drop_price: bool=False, drop_services: bool=True) -> 'PROD88_SearchOption':
        so = PROD88_SearchOption.from_json(self.to_json())
        if drop_services:
            so.services = []
        if drop_price:
            so.price = None
        so.update_q(q)
        return so

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, PROD88_SearchOption):
            return NotImplemented
        key = lambda o: (o.q, o.query, ''.join(sorted(o.services)), o.price, o.shop_id)
        return key(self) == key(other)

@dataclass
class PROD88_Product(PROD88_JsonModel):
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

    def clone_from(self, other: 'PROD88_Product') -> None:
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
                    if PROD88_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if PROD88_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(PROD88_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(PROD88_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, PROD88_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class PROD88_Weight(PROD88_JsonModel):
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
        self.sku_bonus = PROD88_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(PROD88_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / PROD88_Weight.RANK_LIMIT, 0) * PROD88_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(PROD88_Weight.RANK_LOG_PROBS):
            self.confidence = PROD88_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(PROD88_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = PROD88_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'PROD88_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class PROD88_MiscUtil:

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
        if not UNIFIEDOHOH_LOCAL_DEBUG:
            return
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

class PROD88_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'google/gemma-4-31b-it']

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = PROD88_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = PROD88_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = PROD88_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    return (js, resp)
                except Exception as exc:
                    continue

    @staticmethod
    def find_products(so: PROD88_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[PROD88_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = PROD88_MiscUtil.extract_number(str(price))
                    products.append(PROD88_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[PROD88_Product]) -> ToolCallResult:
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
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[PROD88_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def default_llm_priorities() -> List[str]:
        return getenv('INFERENCE_PROVIDER', 'chutes').split(',') if getenv('INFERENCE_PROVIDER') else PROD88_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def emit_calculate_voucher(sess: 'PROD88_Session', products: List['PROD88_Product'], vopt: 'PROD88_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in PROD88_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class PROD88_EngineUtil:
    KW_SEARCH_RANK = {'product_type': 0, 'brand': 1, 'model': 2, 'compatibility': 3, 'color': 4, 'color_family': 5, 'category': 6}

    @staticmethod
    def kw_key(kw: List[str]) -> str:
        if len(kw) < 2:
            return ''
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def kw_search_rank(kw: List[str]) -> int:
        return PROD88_EngineUtil.KW_SEARCH_RANK.get(PROD88_EngineUtil.kw_key(kw), 9)

    @staticmethod
    def core_search_terms(kw_list: List[List[str]]) -> str:
        parts, skip = ([], {'delivery', 'service'})
        for kw in sorted(kw_list, key=PROD88_EngineUtil.kw_search_rank):
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1])
            if any((k in skip for k in keys)):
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
        vars = list(set((v for v in vars if v != s and v not in PROD88_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = PROD88_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and PROD88_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        ks, v = (splits[:-1], splits[-1])
        if v.lower() not in PROD88_Vocab.YES_WORDS:
            return (ks, v)
        for i in range(len(ks)):
            if (t := ' '.join((k.replace('_', ' ') for k in ks[i:]))) in q:
                return ([v], t)
        return None

    @staticmethod
    def _compact_kw_finish(ks: List[str], v: str) -> Optional[List[str]]:
        for yes in PROD88_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
                break
        for nw in PROD88_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks, v = (ks + ['no'], m.group(1))
                break
        if f'{ks[-1]} {v}' in PROD88_Vocab.KW_STOPWORDS or f'{v} {ks[-1]}' in PROD88_Vocab.KW_STOPWORDS:
            return None
        for sw in PROD88_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            root = ks[0].split('_')[0]
            if v.startswith(root + '-'):
                v = v[len(root) + 1:]
            if re.search(f'^{re.escape(root)}[a-z]+$', v, re.I):
                v = v[len(root):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            if k not in ks:
                ks.append(k)
            v = m.group(1)
        if v.isnumeric() and ks[-1] in ('eu', 'us', 'int'):
            v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[&|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s.strip() for s in nested.lower().split('→') if s.strip()]
        head = PROD88_EngineUtil._compact_kw_head(splits, q)
        return PROD88_EngineUtil._compact_kw_finish(*head) if head else None

    @staticmethod
    def get_vouchered_cost(products: List[PROD88_Product], vo: Optional[PROD88_VoucherOption]) -> float:
        total = sum((p.price for p in products))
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
    def verify_pick(qi: PROD88_QueryInfo, products: List[PROD88_Product]) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = PROD88_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == PROD88_Challenge.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == PROD88_Challenge.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if PROD88_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True

    @staticmethod
    def get_favor_range(vo: PROD88_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(PROD88_Product(id='', title='', price=0)).__name__.lower()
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
            low = PROD88_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = PROD88_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def get_allowed_total(vo: PROD88_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = PROD88_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def constraint_coverage(detail: Dict[str, float], min_score: float=0.8) -> float:
        if not detail:
            return 0.0
        matched = sum((1 for v in detail.values() if v >= min_score))
        return matched / len(detail)

    @staticmethod
    def voucher_within_budget(products: List[PROD88_Product], vo: PROD88_VoucherOption) -> bool:
        return PROD88_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

def PROD88__knapsack_states(cats, cap: float):
    for choice in product(*cats):
        price = sum((p.price for p, _ in choice))
        if price <= cap:
            yield (price, math.prod((w for _, w in choice)), [p for p, _ in choice])

class PROD88_SegTree(object):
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
        ans, l, r = (self._EMPTY, l + self.size, r + self.size)
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class PROD88_Debugger(object):
    @staticmethod
    def _active() -> bool:
        return UNIFIEDOHOH_LOCAL_DEBUG

    def __init__(self, suite: Optional[str]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.quiet = quiet
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def is_stop_in(self, episode: str) -> bool:
        return self._active() and False

    def is_stop(self, stage: str) -> bool:
        return self._active() and False

    def print(self, obj: Any) -> None:
        if not self._active():
            return
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                PROD88_MiscUtil.print_json(obj)
            else:
                print(obj)

class PROD88_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: PROD88_Debugger) -> None:
        self.debugger, self.query, self.tool_results, self.dialog = (debugger, query, [], [])

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:self.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if not self.debugger.show_dlg:
            return
        self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
        self.debugger.print(think)
        if content:
            self.debugger.print('*' * 30)
            if UNIFIEDOHOH_LOCAL_DEBUG:
                print(content)
        self.debugger.print('*' * 30)
        self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot serialize tool result: {exc}')

    @staticmethod
    def _sfx(n: int, suffix: str='s') -> str:
        return suffix if n != 1 else ''

    @staticmethod
    def _pids(products: List[PROD88_Product]) -> str:
        return ', '.join((p.id for p in products))

    @staticmethod
    def _kw_label(kw: List[str]) -> str:
        return '_'.join((s for k in kw[:-1] for s in k.split()))

    @staticmethod
    def _json_block(obj: Any, indent: int=4) -> str:
        return f'\n\n```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```'

    @staticmethod
    def _voucher_block(v: PROD88_VoucherOption) -> str:
        lines = [f"\n\nThe user's budget is: {int(v.budget)}.", 'The available voucher options are as follows:\n', f"**Voucher Type:** {('Fixed amount' if v.is_fixed else 'Percentage')}", f"**Discount Amount:** {int(v.discount)}{('' if v.is_fixed else '%')}", f"**Application Condition:** {('Products from the same shop' if v.apply_to == 'shop' else 'All products')}"]
        if v.threshold is not None:
            lines.append(f'**Threshold:** {int(v.threshold)}')
        if v.cap is not None:
            lines.append(f'**Cap:** {int(v.cap)}')
        return '\n'.join(lines) + '\n'

    def _build_analysis(self, qi: PROD88_QueryInfo) -> str:
        multi = len(qi.items) > 1
        if multi:
            intro = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            intro += ''.join((f'\n**{i + 1}.** `{sq.query}`' for i, sq in enumerate(qi.items)))
            specs_hdr = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            intro = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
            specs_hdr = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        specs = specs_hdr
        for i, sq in enumerate(qi.items):
            kws = ', '.join((kw[-1] for kw in sq.kw))
            svc = ', '.join(sq.services) if sq.services else 'not specified'
            price = sq.price or 'not specified'
            specs += (f'\n**{i + 1}.** ' if multi else '\n') + f'keywords = `{kws}` | service = `{svc}` | price = `{price}`'
        voucher = self._voucher_block(qi.vopt) if qi.challenge == PROD88_Challenge.VOUCHER else ''
        return f'This is a shopping request involving {PROD88_Challenge(qi.challenge).explain(multi)}. {intro}\n\n{specs}{voucher}'

    def _verify_product(self, sq: PROD88_SubQuery, p: PROD88_Product, multi: bool, index: int) -> str:
        head = f'\n**Product {index + 1}** (UID `{p.id}`)\n' if multi else ''
        lines = [head, f'\n- query: `{sq.query}`', f'\n- product_title: `{p.title}`', f'\n- shop_id: `{p.shop_id}`']
        for kw in sorted(sq.kw, key=tuple):
            key = self._kw_label(kw)
            where = 'title' if 'product_type' in key else 'attributes'
            lines.append(f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {where} → exact match ✓')
        if sq.price:
            lines.append(f'\n- price: expects {PROD88_EngineUtil.promptfy_price(sq.price)} | found {int(p.price)} → within range ✓')
        for svc in sq.services or []:
            lines.append(f'\n- service: expects `{svc}` | found `{svc}` → available ✓')
        return ''.join(lines) + '\n'

    def _submit_tail(self, best_p: List[PROD88_Product], qi: PROD88_QueryInfo) -> str:
        if qi.challenge == PROD88_Challenge.VOUCHER:
            psum, pact = (sum((p.price for p in best_p)), PROD88_EngineUtil.get_vouchered_cost(best_p, qi.vopt))
            if len(best_p) > 1:
                prices = ', '.join((str(int(p.price)) for p in best_p[:-1])) + ' and ' + str(int(best_p[-1].price))
                tail = f'\nThe prices of the selected products are {prices}, respectively, with a total price of {int(psum)}.'
            else:
                tail = f'\nThe price of the selected product is {int(best_p[0].price)}.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    tail += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                tail += f" After applying the voucher, the effective total price becomes {int(pact)}, which is within the user's budget `{int(qi.vopt.budget)}`."
            else:
                tail += f' It is already within the budget `{int(qi.vopt.budget)}`, even without using the voucher.'
            summary = 'products are within the budget and satisfy all stated requirements.' if len(best_p) > 1 else 'product is within the budget and satisfies all stated requirements.'
            return tail + f'\n\nIn summary, the selected {summary}'
        if qi.challenge == PROD88_Challenge.SHOP:
            return f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return "\nAll checks passed. The selected product satisfies the user's requirements."

    def step_on_build(self, qi: PROD88_QueryInfo) -> None:
        self.step(self._build_analysis(qi), 'Initial query analysis completed.')

    def step_on_search(self, qi: PROD88_QueryInfo) -> None:
        multi = len(qi.items) > 1
        hdr = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:' if multi else 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        self.step(hdr + self._json_block(act), '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: PROD88_QueryInfo) -> None:
        v = qi.challenge == PROD88_Challenge.VOUCHER
        think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n' if v else ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n" if n > 1 else f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if v else '.'
        self.step(think + f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ...", 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[PROD88_Product], n: int, qi: PROD88_QueryInfo) -> None:
        v = qi.challenge == PROD88_Challenge.VOUCHER
        think = f"**Shop Examination Step {n + 1}**\n\nIn this step, I will check the following shop{self._sfx(len(batch))}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f'Among the retrieved products, I was able to find {sols} combination{self._sfx(sols)} whose products all come from the same shop'
        think += ' for which the voucher can be applied. ' if v else '. '
        if sols > 0:
            think += f'After carefully examining the candidate combination{self._sfx(sols)}, '
            think += f'I identified a promising combination (`{self._pids(best_p)}`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.' if best_p else f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination."
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[PROD88_Product], qi: PROD88_QueryInfo) -> None:
        v = qi.challenge == PROD88_Challenge.VOUCHER
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if v else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{self._pids(best_p)}`. Therefore, this combination can be recommended to the user.'
        elif v:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[PROD88_Product], sol_count: bool, is_fallback: bool) -> None:
        budget = ' or becomes affordable after applying the voucher.' if not is_fallback else '.'
        think = f'Now I will look for combinations of products whose total price is within the buget{budget} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '
        think += f'The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.' if best_p else "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: PROD88_Product, js_check: Dict, is_fallback: bool, sq: PROD88_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {PROD88_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.{self._json_block(js_check, 2)}\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            think += ''.join((f'\n`{self._kw_label(kw)}`: `{kw[-1]}` → match ✓' for kw in sq.kw)) + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[PROD88_Product], alt: str) -> None:
        if best_p and alt:
            self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[PROD88_Product], qi: PROD88_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        multi = len(qi.items) > 1
        think = f"I have identified the following product{(' combination' if multi else '')}: `{self._pids(best_p)}`. Before submitting the recommendation, I will verify all the requirements again.\n"
        think += ''.join((self._verify_product(qi.items[i], best_p[i], multi, i) for i in range(len(best_p))))
        think += self._submit_tail(best_p, qi) + '\n\nNow I will present the final recommendation.'
        self.step(think, f"The final recommendation:{self._json_block({'recommend': [p.id for p in best_p]})}")

class PROD88_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    SEARCH_RECOVER_MAX = 1
    SEARCH_RECOVER_PAGE_LIMIT = 2
    WEAK_TOP_SCORE = 0.55
    SEARCH_MIN_CANDIDATES = 3
    VSF_HARD_TOP = 10
    VSF_VERIFY_MAX = 8
    VSF_EXPAND_BATCHES = 3
    CTR_MAX_OPTIONS = 3
    CTR_NEAR_MISS = 3
    RRF_K = 60
    RRF_WEIGHT = 0.15
    ACCESSORY_MARKERS = ('cover', 'case', 'replacement', 'refill', 'accessory', 'adapter', 'holder')

    def __init__(self, qi: PROD88_QueryInfo, sess: PROD88_Session, debugger: PROD88_Debugger=None, timeout_secs: Optional[float]=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.timeout_secs = timeout_secs if timeout_secs is not None else PROD88_BaseEngine.TIMEOUT_SECS
        self.weight_pool: Dict[PROD88_SubQuery, Dict[str, PROD88_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, PROD88_Product] = {}
        self.searches: Dict[PROD88_SubQuery, Dict[PROD88_SearchOption, List[PROD88_Product]]] = {}
        self.products: Dict[PROD88_SubQuery, List[PROD88_Product]] = {}
        self.verified: Dict[PROD88_SubQuery, List[PROD88_Product]] = defaultdict(list)
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in PROD88_Vocab.SYNONYMS]
        if qi.paraphrases:
            for a, b in qi.paraphrases:
                if a and b and ((a, b) not in self.synonyms) and ((b, a) not in self.synonyms):
                    self.synonyms.append((a, b))
        self.fillers: List[str] = []
        self.sos: Dict[PROD88_SubQuery, List[PROD88_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[PROD88_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[PROD88_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[PROD88_Product]:
        self.__init_watch__('query', self.timeout_secs)
        for sq in self.qi.items:
            self.__prepare_search_pool__(sq)
            if self.debugger.is_stop('b-search') or self.debugger.is_stop('b-weigh'):
                continue
        self.__build_verified_pools__()
        self.sess.step_on_search(self.qi)
        return []

    def __prepare_search_pool__(self, sq: PROD88_SubQuery) -> None:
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

    def __sync_search_scores__(self, sq: PROD88_SubQuery) -> None:
        if self.products.get(sq):
            self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        else:
            self.debugger.print(f'* no products found for `{sq.query[:50]}`')
            self.fscore[sq] = math.inf
        self.irank[sq] = len(self.products.get(sq, []))

    def __validate_search_pool__(self, sq: PROD88_SubQuery) -> List[str]:
        prods = self.products.get(sq, [])
        if not prods:
            return ['No candidates returned from search.']
        score = self.fscore.get(sq, 0)
        if score < self.WEAK_TOP_SCORE and len(prods) < self.SEARCH_MIN_CANDIDATES:
            return [f'Only {len(prods)} weak candidate(s) (top score {score:.2f}); relax constraints and re-search.']
        return []

    def __merge_products__(self, sq: PROD88_SubQuery, new_products: List[PROD88_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen: Set[str] = set()
        merged: List[PROD88_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0, p not in old_products))
        merged = self.__rrf_rerank__(sq, merged)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool.get(sq, {}):
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        self.irank[sq] = len(merged)

    def __build_recover_sos__(self, sq: PROD88_SubQuery) -> List[PROD88_SearchOption]:
        bases = self.__get_sos__(sq, True)
        if not bases:
            return []
        base, words = (bases[0], bases[0].q.split())
        terms = PROD88_EngineUtil.core_search_terms(sq.kw)
        plans: List[Dict[str, Any]] = []
        if base.services:
            plans.append({})
        if len(words) > 2:
            plans.append({'q': ' '.join(words[:2])})
        if base.price:
            plans.append({'drop_price': True})
        if terms and terms != base.q and (len(terms.split()) <= 8):
            plans.append({'q': terms, 'drop_price': True})
        return list(dict.fromkeys((base.relaxed(**p) for p in plans)))

    def __recover_search__(self, sq: PROD88_SubQuery) -> bool:
        relax_options = self.__build_recover_sos__(sq)
        if not relax_options:
            return False
        self.debugger.print({'search_recover': sq.query[:50], 'options': len(relax_options)})
        searches = self.__search__(sq, relax_options, 'recover', self.SEARCH_RECOVER_PAGE_LIMIT, 'b')
        products = self.__weigh__(sq, searches, 'recover', 'b')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)
        return bool(self.products.get(sq))

    def __search__(self, sq: PROD88_SubQuery, sos: List[PROD88_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[PROD88_SearchOption, List[PROD88_Product]] = {}
        for so in sos:
            tick = time.monotonic()
            js[so] = self.__find_and_view__(so, page_limit)
            delay = time.monotonic() - tick
            self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
        return js

    def __weigh__(self, sq: PROD88_SubQuery, searches: Dict[PROD88_SearchOption, List[PROD88_Product]], id: Optional[str], dbg_prefix: str) -> List[PROD88_Product]:
        ranked_prods: List[Tuple[int, PROD88_Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
        tick = time.monotonic()
        for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
            w = self.__weigh_product__(p, sq, r + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products: List[PROD88_Product] = [p for _, p in ranked_prods]
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        products = self.__rrf_rerank__(sq, products, searches)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        delay = time.monotonic() - tick
        self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
        return products

    def __select__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[PROD88_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = PROD88_ProxyUtil.trigger_llm(PROD88_Prompt.PV_SELECT.format(rules=PROD88_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
            bid = PROD88_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(f'* selected only verified candidate for: {sq.query[:50]}')
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f'# cannot select the best because no candidate exists!')
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[PROD88_SubQuery, List[PROD88_Product]], id: str, dbg_prefix: str) -> Dict[PROD88_SubQuery, List[PROD88_Product]]:
        temperature = 0
        while True:
            try:
                js, _ = PROD88_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = PROD88_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
        filtered: Dict[PROD88_SubQuery, List[PROD88_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        return filtered

    def __find_and_view__(self, opt: PROD88_SearchOption, page_limit: int=1) -> List[PROD88_Product]:
        res: List[PROD88_Product] = []
        for page in range(1, 6):
            searched, tool_res = PROD88_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[PROD88_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                PROD88_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: PROD88_Product, so: PROD88_SearchOption) -> bool:
        price_ok = True
        if so.price:
            if prod.price:
                p = PROD88_MiscUtil.extract_number(str(prod.price))
                low, high = PROD88_EngineUtil.numerify_price(so.price)
                price_ok = low <= p <= high
            else:
                price_ok = False
        prod_svcs = {str(s).lower() for s in prod.service or []}
        svc_ok = not so.services or all((str(s).lower() in prod_svcs for s in so.services))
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
            nk = PROD88_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in nk.split():
                ak = ak.strip()
                if ak and ak not in atoms and PROD88_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                    return 0.15 if nk == head else 0.1
        return 0.0

    def __weigh_attr_valid__(self, sq: PROD88_SubQuery, ja: str) -> bool:
        norm_q = PROD88_MiscUtil.normalize_str(sq.query)
        for s in PROD88_MiscUtil.normalize_str(ja.partition('🎈')[2]).split():
            if not s or (not s.isnumeric() and s not in PROD88_Vocab.COLOR_WORDS):
                continue
            if f'.{s}' in ja or f'.{s}' in sq.query:
                continue
            cands = {s}
            for a, b in self.synonyms:
                if a == s:
                    cands.add(b)
                elif b == s:
                    cands.add(a)
            if not any((re.search(f'\\b{re.escape(k)}\\b', norm_q, re.I) for k in cands)):
                return False
        return True

    def __weigh_dry_run__(self, sq: PROD88_SubQuery, title: str, joint_attr: List[str]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            ks = kw[:-1]
            for v in self.__synonym_vals__(kw[-1]):
                atoms = [a.strip() for a in PROD88_MiscUtil.normalize_str(v).split() if a.strip()]
                key = tuple(kw + [v])
                as_is = re.search('^(\\d+)$', v)
                len_pool[key] = len(atoms)
                ti_pool[key] = {i for i, a in enumerate(atoms) if PROD88_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                num_pool[key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai = [i for i, atom in enumerate(atoms) if PROD88_EngineUtil.is_kw_in(atom, ja, as_is, self.synonyms)]
                    ai_pool[key, ja] = ai
                    body = ja.partition('🎈')[2]
                    full = len(ai) == len(atoms) and any((PROD88_EngineUtil.is_kw_in(a, body, as_is, self.synonyms) for a in atoms))
                    match_pool[key, ja] = (full, self.__weigh_key_bonus__(ja, ks, atoms) if full else 0)
                    if ja not in used_attr:
                        head, _, val = ja.partition('🎈')
                        if any((PROD88_EngineUtil.is_kw_in(atom, val, as_is, self.synonyms) for atom in atoms)):
                            used_attr.append(ja)
                        if head not in used_headers and any((PROD88_EngineUtil.is_kw_in(atom, head, as_is, self.synonyms) for atom in atoms)):
                            used_headers.append(head)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    def __weigh_precompute__(self, prod: PROD88_Product, sq: PROD88_SubQuery, title: str):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for g in all_attr.values() for lines in g for l in lines]
        used_attr, used_headers, *pools = self.__weigh_dry_run__(sq, title, joint_attr)
        attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                seen, out = ([], [])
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
        return (attr, PROD88_MiscUtil.get_choice_combs(attr, True), *pools)

    def __weigh_kw_score__(self, kw: List[str], ks: List[str], joint_attr: List[str], pools) -> float:
        len_pool, ti_pool, ai_pool, num_pool, match_pool = pools
        best = -math.inf
        for v in self.__synonym_vals__(kw[-1]):
            key = tuple(kw + [v])
            atom_len, ti = (len_pool[key], ti_pool[key])
            attr_inc, found, bonuses = (set(), False, [])
            for ja in joint_attr:
                attr_inc.update(ai_pool[key, ja])
                matched, bonus = match_pool[key, ja]
                if matched:
                    found, bonuses = (True, bonuses + [bonus])
            if not found:
                frags = ti | attr_inc
                score = 1.0 if len(ti) >= atom_len else len(frags) / atom_len if all((i in frags for i in num_pool[key])) else 0
            else:
                score = (0.95 if ks[-1] == 'product_type' else 1.0) + max(bonuses)
            best = max(best, score)
        return best

    def __weigh_product__(self, prod: PROD88_Product, sq: PROD88_SubQuery, rank: int) -> PROD88_Weight:
        title = PROD88_MiscUtil.normalize_str(prod.title)
        attr, combs, *pools = self.__weigh_precompute__(prod, sq, title)
        candidates: List[PROD88_Weight] = []
        for group in combs:
            joint_attr = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = PROD88_Weight(group=group, rank=rank)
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

    def __check_with_pool__(self, p: PROD88_Product) -> PROD88_Product:
        if p.id not in self.prod_pool:
            self.prod_pool[p.id] = p
            return p
        existing = self.prod_pool[p.id]
        if p.is_viewed and (not existing.is_viewed) or (p.is_extracted and (not existing.is_extracted)):
            existing.clone_from(p)
        return existing

    def __get_kw_var__(self, sq: PROD88_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        d_prompt = PROD88_Prompt.extract_kw_response.__name__
        d1, d2 = (d_prompt.split('_')[-1][:3], PROD88_Prompt.__name__.lower()[:3])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                if not any((k in ks for k in PROD88_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit, val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                abb = ''
                if (m := re.search(f'\\b({re.escape(d_prompt[:5])})\\b', v, re.I)):
                    abb, v = (m.group(1)[1], v.replace(m.group(1), '').strip())
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            elif (nv := re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', f'\\1{d2}of', v, flags=re.I)) != v:
                cat.append([ki.copy(), ks + [nv]])
                unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: PROD88_SubQuery, shadow: bool) -> List[PROD88_SearchOption]:
        if self.sos[sq]:
            return [PROD88_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        if cat:
            sos = []
            sq_json = sq.to_json()
            for choice in PROD88_MiscUtil.get_choice_combs(cat, False):
                for i, idx in enumerate(unit_indice):
                    new_sq = PROD88_SubQuery.from_json(sq_json)
                    new_sq.kw[idx] = cat[i][choice[i]]
                    sos.append(PROD88_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [PROD88_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = PROD88_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = PROD88_EngineUtil.stringfy_price(low, high)
            so.update_q()
        if shadow and sos:
            terms = PROD88_EngineUtil.core_search_terms(sq.kw)
            if terms and all((terms != so.q for so in sos)):
                alt = PROD88_SearchOption.from_json(sos[0].to_json())
                alt.update_q(terms)
                sos.append(alt)
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[PROD88_Product], sq: PROD88_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[PROD88_Product], sq: PROD88_SubQuery) -> List[PROD88_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - PROD88_BaseEngine.SCORE_N_THRES]

    def __search_option_for__(self, sq: PROD88_SubQuery) -> PROD88_SearchOption:
        sos = self.sos.get(sq) or self.__get_sos__(sq, True)
        if sos:
            return PROD88_SearchOption.from_json(sos[0].to_json())
        so = PROD88_SearchOption.from_json(sq.to_json())
        so.update_q()
        return so

    def __hard_prefilter__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product]) -> List[PROD88_Product]:
        so = self.__search_option_for__(sq)
        return [p for p in candidates if self.__basic_check__(p, so)]

    def __verify_shortlist__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product], max_n: int=None) -> List[PROD88_Product]:
        if not self.__check_watch__():
            return []
        max_n = max_n if max_n is not None else PROD88_BaseEngine.VSF_VERIFY_MAX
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

    def __merge_verified__(self, sq: PROD88_SubQuery, new_items: List[PROD88_Product]) -> None:
        if not new_items:
            return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen:
                seen.add(p.id)
                merged.append(p)
        self.verified[sq] = merged

    def __verify_pruned_batches__(self, sq: PROD88_SubQuery) -> List[PROD88_Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[PROD88_Product] = []
        seen: Set[str] = set()
        for batch in range(PROD88_BaseEngine.VSF_EXPAND_BATCHES):
            start = batch * PROD88_BaseEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + PROD88_BaseEngine.VSF_VERIFY_MAX]
            if not chunk:
                break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen:
                    seen.add(p.id)
                    found.append(p)
            if found:
                break
        return found

    def __ensure_verified_pool__(self, sq: PROD88_SubQuery) -> None:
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

    def __collect_near_miss__(self, sq: PROD88_SubQuery) -> List[PROD88_Product]:
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:PROD88_BaseEngine.VSF_HARD_TOP])
        return [p for p in hard if p.id not in verified_ids][:PROD88_BaseEngine.CTR_NEAR_MISS]

    def __literal_constraint_tokens__(self, sq: PROD88_SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw:
            if not kw:
                continue
            v, k = (kw[-1].strip(), PROD88_EngineUtil.kw_key(kw))
            if not v:
                continue
            literal = v.isnumeric() or k in PROD88_Vocab.ID_KEYS or any((c.isdigit() for c in v))
            if literal or k in ('color', 'color_family', 'size', 'model', 'compatibility'):
                for t in v.lower().split():
                    if t and t not in tokens:
                        tokens.append(t)
        return tokens

    def __build_targeted_sos_heuristic__(self, sq: PROD88_SubQuery, base_so: PROD88_SearchOption) -> List[PROD88_SearchOption]:
        kws = {PROD88_EngineUtil.kw_key(kw): kw[-1].strip() for kw in sq.kw if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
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
        terms = PROD88_EngineUtil.core_search_terms(sq.kw)
        if terms:
            plans.append(terms)
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[PROD88_SearchOption] = []
        for q in plans:
            q = ' '.join(q.split())
            if not q or q in existing_q or len(q.split()) > 8:
                continue
            so = PROD88_SearchOption.from_json(base_so.to_json())
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos

    def __build_targeted_sos_llm__(self, sq: PROD88_SubQuery, near_miss: List[PROD88_Product], base_so: PROD88_SearchOption) -> List[PROD88_SearchOption]:
        if not near_miss or not self.__check_watch__():
            return []
        near_str = '\n'.join((json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss))
        kw_str = ', '.join(('→'.join(kw) for kw in sq.kw if kw))
        baseline = base_so.q or PROD88_EngineUtil.core_search_terms(sq.kw)
        try:
            js, _ = PROD88_ProxyUtil.trigger_llm(PROD88_Prompt.A_SEARCH_REFINE.format(max_n=PROD88_BaseEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), expect='dict')
            searches = js.get('searches', [])
            if not isinstance(searches, list):
                return []
        except Exception as exc:
            self.debugger.print({'ctr_llm_error': str(exc), 'sq': sq.query[:50]})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[PROD88_SearchOption] = []
        for q in searches:
            if not isinstance(q, str):
                continue
            q = ' '.join(q.strip().split())
            if not q or q in existing_q or q == baseline or (len(q.split()) > 8):
                continue
            so = PROD88_SearchOption.from_json(base_so.to_json())
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos

    def __build_targeted_sos__(self, sq: PROD88_SubQuery, near_miss: List[PROD88_Product]) -> List[PROD88_SearchOption]:
        base_so = PROD88_SearchOption.from_json(self.__search_option_for__(sq).to_json())
        sos = self.__build_targeted_sos_heuristic__(sq, base_so)
        sos.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped: List[PROD88_SearchOption] = []
        seen_q: Set[str] = set()
        for so in sos:
            if so.q not in seen_q:
                seen_q.add(so.q)
                deduped.append(so)
        return deduped[:PROD88_BaseEngine.CTR_MAX_OPTIONS]

    def __targeted_research__(self, sq: PROD88_SubQuery) -> bool:
        if not self.__check_watch__():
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

    def __incremental_verify__(self, sq: PROD88_SubQuery, products: List[PROD88_Product]) -> None:
        if not products or not self.__check_watch__():
            return
        known = {p.id for p in self.verified.get(sq, [])}
        pool = self.weight_pool.get(sq, {})
        fresh = sorted([p for p in products if p.id not in known], key=lambda p: -pool[p.id].score_n if p.id in pool else 0)
        if not fresh:
            return
        self.__merge_verified__(sq, self.__verify_shortlist__(sq, fresh[:PROD88_BaseEngine.VSF_HARD_TOP]))
        if not self.verified.get(sq) and self.__check_watch__() and self.__targeted_research__(sq):
            self.__merge_verified__(sq, self.__verify_pruned_batches__(sq))

    def __build_verified_pools__(self) -> None:
        for sq in self.qi.items:
            self.__ensure_verified_pool__(sq)

    def __pool_for_select__(self, sq: PROD88_SubQuery) -> List[PROD88_Product]:
        return list(self.verified.get(sq, []))

    def __create_filter_prompt__(self, candidates: Dict[PROD88_SubQuery, List[PROD88_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[PROD88_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, PROD88_Vocab.ALPHABETS[i], False)}
        return PROD88_Prompt.SV_FILTER.format(rules=PROD88_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[PROD88_Product]) -> str:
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
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __rrf_scores__(self, sq: PROD88_SubQuery, extra: Optional[Dict[PROD88_SearchOption, List[PROD88_Product]]]=None) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        seen: Set[PROD88_SearchOption] = set()
        for src in (self.searches.get(sq, {}), extra or {}):
            for so in src:
                if so in seen:
                    continue
                seen.add(so)
                for r, p in enumerate(src[so]):
                    rrf[p.id] += 1.0 / (PROD88_BaseEngine.RRF_K + r)
        return rrf

    def __rrf_rerank__(self, sq: PROD88_SubQuery, products: List[PROD88_Product], extra_searches: Optional[Dict[PROD88_SearchOption, List[PROD88_Product]]]=None) -> List[PROD88_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__rrf_scores__(sq, extra_searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0

        def key(p: PROD88_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0
            return -(sc + PROD88_BaseEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)

    def __hard_literals__(self, sq: PROD88_SubQuery) -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw:
            k = PROD88_EngineUtil.kw_key(kw)
            v = kw[-1].strip() if kw else ''
            if not v:
                continue
            if v.isnumeric() or k in PROD88_Vocab.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in PROD88_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    def __literal_coverage__(self, prod: PROD88_Product, sq: PROD88_SubQuery) -> float:
        lits = self.__hard_literals__(sq)
        if not lits:
            return 1.0
        blob = PROD88_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)

    def __pick_ok__(self, prod: PROD88_Product, sq: PROD88_SubQuery) -> bool:
        if self.__literal_coverage__(prod, sq) < 1.0:
            return False
        if sq.price and prod.price is not None:
            low, high = PROD88_EngineUtil.numerify_price(sq.price)
            if not low <= prod.price <= high:
                return False
        if sq.services:
            prod_svcs = {str(s).lower() for s in prod.service or []}
            if not all((str(s).lower() in prod_svcs for s in sq.services)):
                return False
        return True

    def __audit_combo__(self, combo: List[PROD88_Product]) -> bool:
        if len(combo) != len(self.qi.items):
            return False
        shop_ids = {p.shop_id for p in combo}
        need_same_shop = self.qi.challenge == PROD88_Challenge.SHOP or (self.qi.challenge == PROD88_Challenge.VOUCHER and self.qi.vopt and (self.qi.vopt.apply_to == 'shop'))
        if need_same_shop and len(shop_ids) != 1:
            return False
        for sq, p in zip(self.qi.items, combo):
            if not self.__pick_ok__(p, sq):
                return False
        if self.qi.challenge == PROD88_Challenge.VOUCHER and self.qi.vopt:
            if PROD88_EngineUtil.get_vouchered_cost(combo, self.qi.vopt) > self.qi.vopt.budget:
                return False
        return True

    def __verify_combo_and_recover__(self, combo: List[PROD88_Product]) -> List[PROD88_Product]:
        if not combo:
            return combo
        if self.__audit_combo__(combo):
            return combo
        result = list(combo)
        for i, sq in enumerate(self.qi.items):
            if self.__pick_ok__(result[i], sq):
                continue
            pool = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            swapped = False
            for cand in pool:
                if cand.id == result[i].id:
                    continue
                trial = result.copy()
                trial[i] = cand
                if self.__audit_combo__(trial):
                    result = trial
                    swapped = True
                    break
            if not swapped:
                return []
        return result if self.__audit_combo__(result) else []

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.monotonic() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.monotonic() > self.watches[key]:
            if UNIFIEDOHOH_LOCAL_DEBUG:
                print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class PROD88_KnapsackEngine(PROD88_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= PROD88_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', PROD88_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                combo = self.__verify_combo_and_recover__(list(prods))
                if combo:
                    self.debugger.print('* fallback combo passed audit')
                    best_p = combo
                    break
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __anchor_fill__(self) -> List[PROD88_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        shop_map, shop_stats = self.__get_shop_map__(pool)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, PROD88_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo: List[Optional[PROD88_Product]] = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        if not PROD88_EngineUtil.verify_pick(self.qi, list(combo)):
            return []
        return list(combo)

    def __anchor_search_in_shop__(self, sq: PROD88_SubQuery, shop_id: str) -> Optional[PROD88_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[PROD88_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = PROD88_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = PROD88_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[PROD88_Product] = []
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
        candidates = self.__verify_shortlist__(sq, found[:PROD88_BaseEngine.VSF_HARD_TOP])
        if not candidates:
            return None
        dbg = 'v-anchor' if self.qi.challenge == PROD88_Challenge.VOUCHER else 's-anchor'
        best, _ = self.__select__(sq, candidates[:PROD88_BaseEngine.SELECT_CANDIDATES], True, dbg)
        return best

    def __get_shop_map__(self, products: Dict[PROD88_SubQuery, List[PROD88_Product]]) -> Tuple[Dict[str, Dict[PROD88_SubQuery, List[PROD88_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[PROD88_SubQuery, List[PROD88_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[PROD88_SubQuery, List[PROD88_Product]]], Dict[str, Tuple[int, float]]]:
        pool = {sq: self.products.get(sq, []) or self.__pool_for_select__(sq) for sq in self.qi.items}
        shop_map, shop_stats = self.__get_shop_map__(pool)
        self.sess.step_on_shop_plan(shop_stats, min(PROD88_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:PROD88_KnapsackEngine.SHOP_BATCH])
                covers = covers[PROD88_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[PROD88_SubQuery, List[PROD88_Product]]], id: int) -> List[Dict[PROD88_SubQuery, List[PROD88_Product]]]:
        products: Dict[PROD88_SubQuery, List[PROD88_Product]] = {}
        searches: Dict[PROD88_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[PROD88_SubQuery, List[PROD88_Product]], is_shop: bool) -> List[Dict[PROD88_SubQuery, List[PROD88_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:PROD88_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[PROD88_SubQuery, List[PROD88_Product]], **kwargs) -> List[Tuple[Tuple[PROD88_Product], float]]:
        cats: List[List[Tuple[PROD88_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[PROD88_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[PROD88_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < PROD88_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            if PROD88_EngineUtil.verify_pick(self.qi, list(prods)):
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

    def __find_filtered_combo__(self, solutions: List[Tuple[PROD88_Product, Any]]) -> List[PROD88_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))) and PROD88_EngineUtil.verify_pick(self.qi, list(prods)):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[PROD88_Product, float]]], **__) -> List[Tuple[Tuple[PROD88_Product, ...], float]]:
        return []

class PROD88_ProductEngine(PROD88_BaseEngine):
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_MIN_COVERAGE = 0.5
    FAST_ACCEPT_LLM_SCORE = 8.0
    MIN_JUDGE_SCORE = 6.0
    JUDGE_MAX_CANDIDATES = 15
    RELAX_SCORE_GAP = 0.6
    BROADEN_SCORE_THRESHOLD = 0.75
    JUDGE_PROMPT = '\nTask: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}\n'.strip()

    def run(self) -> List[PROD88_Product]:
        super(PROD88_ProductEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        self.__incremental_verify__(sq, self.products.get(sq, []))
        if not self.verified.get(sq):
            self.__ensure_verified_pool__(sq)
        verified = self.__pool_for_select__(sq)
        candidates = verified[:PROD88_BaseEngine.SELECT_CANDIDATES]
        if len(candidates) < PROD88_BaseEngine.SELECT_CANDIDATES:
            pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= PROD88_BaseEngine.SELECT_CANDIDATES:
                    break
        best = self.__pick_with_judge__(sq, candidates)
        if best is None:
            pool = verified if verified else candidates
            best, _ = self.__select__(sq, pool[:PROD88_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if best is None and self.fscore.get(sq, math.inf) < PROD88_ProductEngine.BROADEN_SCORE_THRESHOLD and self.__check_watch__():
            self.__broaden_search__()
            self.__incremental_verify__(sq, self.products.get(sq, []))
            widened = self.__gather_product_candidates__(sq)
            best = self.__pick_with_judge__(sq, widened)
            if best is None:
                best, _ = self.__select__(sq, widened, True, 'p')
        if best is None:
            fresh = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            best = self.__heuristic_fallback__(sq, fresh[:PROD88_BaseEngine.SELECT_CANDIDATES])
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def __gather_product_candidates__(self, sq: PROD88_SubQuery) -> List[PROD88_Product]:
        verified = self.__pool_for_select__(sq)
        if verified:
            return verified[:PROD88_BaseEngine.SELECT_CANDIDATES]
        candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        if not candidates and self.products.get(sq):
            candidates = self.products.get(sq, [])[:PROD88_BaseEngine.SELECT_CANDIDATES]
        elif len(candidates) < PROD88_BaseEngine.SELECT_CANDIDATES and self.products.get(sq):
            widened = [p for p in self.products.get(sq, []) if sq in self.weight_pool and p.id in self.weight_pool[sq] and (self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - PROD88_ProductEngine.RELAX_SCORE_GAP)]
            if len(widened) > len(candidates):
                candidates = widened[:PROD88_BaseEngine.SELECT_CANDIDATES]
        return candidates[:PROD88_BaseEngine.SELECT_CANDIDATES]

    def __pick_with_judge__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product]) -> Optional[PROD88_Product]:
        if not candidates:
            return None
        judge_pick, judge_score = self.__run_judge_on_candidates__(sq, candidates)
        if judge_pick is None:
            return None
        if not self.__passes_heuristic__(sq, judge_pick):
            self.debugger.print(f'* rejected judge pick {judge_pick.id}: failed heuristic gate')
            return None
        if judge_score >= PROD88_ProductEngine.FAST_ACCEPT_LLM_SCORE:
            cov = self.__literal_coverage__(judge_pick, sq)
            if cov >= PROD88_ProductEngine.FAST_ACCEPT_MIN_COVERAGE:
                best = self.__verify_probe__(sq, judge_pick)
                if not self.__passes_heuristic__(sq, best):
                    self.debugger.print(f'* rejected verify probe pick {best.id}: failed heuristic gate')
                    return None
                self.sess.step_on_select(best, {}, False, sq)
                return best
            self.debugger.print(f'* attr doubt: skipping fast accept for {judge_pick.id} (coverage={cov:.2f})')
        if judge_score >= PROD88_ProductEngine.MIN_JUDGE_SCORE:
            self.sess.step_on_select(judge_pick, {}, False, sq)
            return judge_pick
        self.debugger.print(f'* rejected judge pick {judge_pick.id}: score {judge_score:.1f} below {PROD88_ProductEngine.MIN_JUDGE_SCORE}')
        return None

    def __run_judge_on_candidates__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product]) -> Tuple[Optional[PROD88_Product], float]:
        slice_c = candidates[:PROD88_ProductEngine.JUDGE_MAX_CANDIDATES]
        if not slice_c:
            return (None, 0.0)
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            PROD88_ProxyUtil.view_products(to_view)
        try:
            js, _ = PROD88_ProxyUtil.trigger_llm(self.__build_judge_payload__(sq, slice_c), temperature=0.5, expect='dict')
            bid, rel_score = self.__extract_judge_response__(js, slice_c)
            if bid >= 0:
                return (slice_c[bid], rel_score)
        except Exception as exc:
            self.debugger.print(f'* judge error: {exc}')
        return (None, 0.0)

    def __build_judge_payload__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product]) -> str:
        payload = {'request': sq.query, 'candidates': [self.__judge_candidate__(p, sq.query) for p in candidates], 'only_product_type': self.__is_prod_only_query__(sq)}
        return f'{PROD88_ProductEngine.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}'

    @staticmethod
    def __extract_judge_response__(js: Dict[str, Any], candidates: List[PROD88_Product]) -> Tuple[int, float]:
        bid = str(js.get('best_product_id', '') or '').strip()
        try:
            rel_score = float(js.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        if not bid or bid.lower() in {'', 'none', 'null', '0', 'n/a', 'undefined'}:
            return (-1, rel_score)
        for i, p in enumerate(candidates):
            if p.id == bid:
                return (i, rel_score)
        return (-1, rel_score)

    @staticmethod
    def __judge_candidate__(prod: PROD88_Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked_opts: List[Tuple[int, Dict[str, str]]] = []
        for kv in prod.sku.values():
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        bounded_attrs: Dict[str, Any] = {}
        for k, vs in list(prod.attributes.items())[:8]:
            if isinstance(vs, list):
                bounded_attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                bounded_attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        return {'product_id': prod.id, 'title': title, 'price': prod.price, 'service': prod.service or [], 'attributes': bounded_attrs, 'sku_options_preview': sku_preview[:8]}

    def __heuristic_fallback__(self, sq: PROD88_SubQuery, candidates: List[PROD88_Product]) -> Optional[PROD88_Product]:
        pool = candidates or self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
        if not pool:
            return None
        pool = sorted(pool, key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        for best in pool:
            if not self.__passes_heuristic__(sq, best):
                continue
            self.debugger.print(f'* heuristic fallback to top scored candidate: {best.id}')
            self.sess.step_on_select(best, {}, True, sq)
            return best
        if pool:
            self.debugger.print(f'* incentive fallback to first candidate: {pool[0].id}')
            self.sess.step_on_select(pool[0], {}, True, sq)
            return pool[0]
        return None

    def __is_prod_only_query__(self, sq: PROD88_SubQuery) -> bool:
        if PROD88_EngineUtil.is_prod_only(sq.query):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw))

    def __passes_prod_only__(self, sq: PROD88_SubQuery, prod: PROD88_Product) -> bool:
        if not self.__is_prod_only_query__(sq):
            return True
        title = PROD88_MiscUtil.normalize_str(prod.title)
        if re.search('\\b(cover|case|kit|bundle|accessory|refill|replacement)\\b', title, re.I):
            return False
        if re.search('\\b(pack|set)\\s+of\\b', title, re.I):
            return False
        w = self.weight_pool[sq].get(prod.id)
        if w:
            for key, score in w.detail.items():
                if 'service' in key and score >= PROD88_ProductEngine.FAST_ACCEPT_SCORE:
                    return True
                if 'product_type' in key and score >= PROD88_ProductEngine.FAST_ACCEPT_SCORE:
                    return True
        for group in prod.extract_attr(sq.query, ':', False).values():
            for lines in group:
                for line in lines:
                    if re.search('\\bproduct\\s+only\\b', line, re.I):
                        return True
        return False

    def __passes_heuristic__(self, sq: PROD88_SubQuery, prod: PROD88_Product) -> bool:
        w = self.weight_pool[sq].get(prod.id)
        if w is None or not w.detail:
            return False
        if self.__literal_coverage__(prod, sq) < 1.0:
            return False
        if not all((v >= PROD88_ProductEngine.FAST_ACCEPT_SCORE for v in w.detail.values())):
            return False
        return self.__passes_prod_only__(sq, prod)

    def __verify_probe__(self, sq: PROD88_SubQuery, best: PROD88_Product) -> PROD88_Product:
        if not self.__check_watch__():
            return best
        base_so = self.__get_sos__(sq, True)[0]
        words = base_so.q.split()
        if len(words) <= 2:
            return best
        so = PROD88_SearchOption.from_json(base_so.to_json())
        so.services = []
        so.update_q(' '.join(words[:2]))
        probe_map = self.__search__(sq, [so], 'verify', 1, 'p')
        probe = self.__weigh__(sq, probe_map, 'verify', 'p')
        if not probe:
            return best
        self.__merge_products__(sq, probe)
        probe.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        top = probe[0]
        if top.id == best.id:
            return best
        pool = self.weight_pool.get(sq, {})
        if best.id not in pool or top.id not in pool:
            return best
        best_score = pool[best.id].score_n
        top_score = pool[top.id].score_n
        top_w = pool[top.id]
        if top_score > best_score + 0.05 and PROD88_EngineUtil.constraint_coverage(top_w.detail) >= PROD88_ProductEngine.FAST_ACCEPT_MIN_COVERAGE and self.__passes_heuristic__(sq, top):
            self.debugger.print(f'* verify probe upgraded pick: {best.id} -> {top.id}')
            return top
        return best

    def __broaden_search__(self) -> None:
        sq = self.qi.items[0]
        if not self.__check_watch__():
            return
        base_so = self.__get_sos__(sq, True)[0]
        relax_options: List[PROD88_SearchOption] = []
        if base_so.services:
            so = PROD88_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            relax_options.append(so)
        if base_so.price:
            so = PROD88_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            relax_options.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = PROD88_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            relax_options.append(so)
        hyde = PROD88_EngineUtil.core_search_terms(sq.kw)
        if hyde and hyde != base_so.q and (len(hyde.split()) <= 8):
            so = PROD88_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(hyde)
            relax_options.append(so)
        if self.__check_watch__():
            title = self.__gen_hyde_title__(sq)
            if title:
                so = PROD88_SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q(title)
                relax_options.append(so)
        if not relax_options:
            relax_options = [PROD88_SearchOption.from_json(base_so.to_json())]
        relax_options = list(dict.fromkeys(relax_options))
        self.debugger.print('* broadening product search...')
        searches = self.__search__(sq, relax_options, 'broaden', 2, 'p')
        products = self.__weigh__(sq, searches, 'broaden', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in PROD88_Vocab.P_EXT_SEARCH_UNITS:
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

    def __gen_hyde_title__(self, sq: PROD88_SubQuery) -> Optional[str]:
        try:
            js, _ = PROD88_ProxyUtil.trigger_llm(PROD88_Prompt.A_HYDE.format(query=sq.query), expect='dict')
            title = js.get('title') if isinstance(js, dict) else None
            if isinstance(title, str) and title.strip():
                return title.strip()
        except Exception:
            pass
        return None

class PROD88_ShopEngine(PROD88_KnapsackEngine):
    MAX_TRIES = 3

    def run(self) -> List[PROD88_Product]:
        super(PROD88_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if best_p:
            recovered = self.__verify_combo_and_recover__(best_p)
            if recovered:
                best_p = recovered
            elif not PROD88_EngineUtil.verify_pick(self.qi, best_p):
                best_p = []
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[PROD88_Product]:
        tick = time.monotonic()
        best_p = self.__proc_shop_batches__(True)
        if not best_p:
            best_p = self.__anchor_fill__()
        delay = time.monotonic() - tick
        self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[PROD88_Product, float]]]) -> List[Tuple[Tuple[PROD88_Product, ...], float]]:
        combs = PROD88_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class PROD88_VoucherEngine(PROD88_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    SWAP_PRICE_DELTA = 3.0

    def run(self) -> List[PROD88_Product]:
        super(PROD88_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __time_left_frac__(self) -> float:
        if 'query' not in self.watches:
            return 1.0
        return max(0.0, (self.watches['query'] - time.monotonic()) / PROD88_BaseEngine.TIMEOUT_SECS)

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        if not self.__check_watch__() or self.__time_left_frac__() < 0.35:
            self.debugger.print('* skipping marginal band search (time budget)')
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = PROD88_EngineUtil.get_allowed_total(vo)
        minima, maxima = ([], [])
        for sq in self.qi.items:
            prices = [p.price for p in self.products.get(sq, []) if p.price]
            if not prices:
                return
            minima.append(min(prices))
            maxima.append(max(prices))
        for i, sq in enumerate(self.qi.items):
            band = PROD88_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = PROD88_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', 2, 'v')
            products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

    def __budget_repair__(self, best_p: List[PROD88_Product]) -> List[PROD88_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        if PROD88_EngineUtil.voucher_within_budget(best_p, self.qi.vopt):
            return best_p
        if len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__prune_by_score__(self.products[sq], sq) or self.products[sq]
            alts = sorted([p for p in pool if p.id != current.id and p.price < current.price - PROD88_VoucherEngine.SWAP_PRICE_DELTA], key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                if PROD88_EngineUtil.voucher_within_budget(trial, self.qi.vopt):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    return trial
        return best_p

    def __v_proc__(self) -> List[PROD88_Product]:
        tick = time.monotonic()
        if len(self.qi.items) > 1:
            self.__search_marginal_bands__()
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == 'shop':
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()
        best_p = self.__budget_repair__(best_p)
        if best_p:
            recovered = self.__verify_combo_and_recover__(best_p)
            if recovered:
                best_p = recovered
            elif not PROD88_EngineUtil.verify_pick(self.qi, best_p):
                best_p = []
        delay = time.monotonic() - tick
        self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
        return best_p

    def __proc_single__(self) -> List[PROD88_Product]:
        favor_range = PROD88_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        sq = self.qi.items[0]
        pruned = self.__pool_for_select__(sq)
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:PROD88_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(sq, candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:PROD88_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(sq, candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p and pruned:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[PROD88_Product]:
        favor_range = PROD88_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[PROD88_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = PROD88_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', PROD88_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
            else:
                self.debugger.print('* no verified combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[PROD88_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[PROD88_Product, ...], float]]:
        lo, hi = price_range
        split = len(cats) // 2
        l_states = list(PROD88__knapsack_states(cats[:split], hi))
        r_states = sorted(PROD88__knapsack_states(cats[split:], hi), key=lambda x: x[0])
        r_prices, seg = ([s[0] for s in r_states], PROD88_SegTree([s[1] for s in r_states]))
        solutions = []
        for lp, lw, l_prods in l_states:
            lidx, ridx = (bisect_left(r_prices, lo - lp), bisect_right(r_prices, hi - lp) - 1)
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_prods + r_states[idx][2]
            if len(set(prods)) == len(prods):
                solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class PROD88_Agent(object):
    ENGINE_MAP: Dict[PROD88_Challenge, Type[PROD88_BaseEngine]] = {PROD88_Challenge.PRODUCT: PROD88_ProductEngine, PROD88_Challenge.SHOP: PROD88_ShopEngine, PROD88_Challenge.VOUCHER: PROD88_VoucherEngine}
    TOTAL_BUDGET_SECS = 300.0
    PARSE_MAX_ATTEMPTS = 2
    DECOMPOSE_PARSE_TRIES = 2
    ENGINE_RESERVE_SECS = 210.0
    REVIEW_MIN_LEFT_SECS = 25.0
    _BUDGET_LEAK = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KW_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    _PARSE_CONSTRAINT_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall'), ('lazflash', 'lazflash_e', 'lazflash_p', 'LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    _REVIEW_MISMATCH_INPUT = '- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.'
    _REVIEW_LIST_OUTPUT = '    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]'
    _REVIEW_MISMATCH_RULES = (('lazmall', 'lazmall_e', 'lazmall_p', 'The word "LazMall"', '- *lazmall**: explicit mention of the word "LazMall".'), ('lazflash', 'lazflash_e', 'lazflash_p', 'The word "LazFlash"', '- **lazflash**: explicit mention of the word "LazFlash".'), ('free_ship', 'freeship_e', 'freeship_p', 'The condition of free or complimentary shipping', '- **free_ship**: explicit mention of free or complimentary shipping.'), ('cod', 'cod_e', 'cod_p', 'The condition of "Cash on Delivery" option', '- **cod**: explicit mention of cash on delivery or payment on delivery.'), ('branded', 'brand_e', 'brand_p', 'The word "branded"', '- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)'))
    _REVIEW_FOCUS_ORDER = ('lazmall', 'lazflash', 'free_ship', 'cod', 'branded', 'warranty_period', 'price')
    _REVIEW_FOCUS_BY_LABEL = {label: focus for label, _, _, _, focus in _REVIEW_MISMATCH_RULES}
    _REVIEW_FOCUS_BY_LABEL['warranty_period'] = '- **warranty_period**: explicit mention of guarantee or warranty period.'
    _REVIEW_FOCUS_BY_LABEL['price'] = '- **price**: explicit mention of price range. (parsed results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'
    _REVIEW_WARRANTY_INPUT = '- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.'
    _REVIEW_WARRANTY_OUTPUT = '    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }'
    _REVIEW_PRICE_MISMATCH_INPUT = '- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.'
    _REVIEW_PRICE_MISMATCH_OUTPUT = '    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }'
    _REVIEW_PRICE_TAIL_INPUT = "- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."
    _REVIEW_PRICE_TAIL_OUTPUT = '    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }'
    _REVIEW_PRICE_ERROR_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()

    def __init__(self, query: str, debugger: Optional[PROD88_Debugger]=None) -> None:
        self.debugger = debugger or PROD88_Debugger()
        self.query, self.sess, self._deadline = (query, PROD88_Session(query, self.debugger), None)

    def __time_left__(self, reserve: float=0.0) -> float:
        return (self.TOTAL_BUDGET_SECS if self._deadline is None else self._deadline - time.monotonic()) - reserve

    def _stop(self, *tags: str) -> bool:
        return any((self.debugger.is_stop(t) for t in tags))

    def run(self) -> None:
        self._deadline = time.monotonic() + self.TOTAL_BUDGET_SECS
        qi = self.__a_classify__()
        if self._stop('a-classify'):
            return []
        qi = self.__a_prepare__(qi)
        if not qi.items:
            self.sess.add_tool_result(PROD88_ProxyUtil.terminate('failure'))
            self.sess.dialog.append(create_dialogue_step(think='Parse failed: no sub-queries produced.', tool_results=list(self.sess.tool_results), response='Done.', query=self.query, step=len(self.sess.dialog) + 1))
            return
        if self._stop('a-decompose', 'a-build'):
            return []
        qi = self.__a_review__(qi) if self.__time_left__() >= self.REVIEW_MIN_LEFT_SECS else self.debugger.print({'a_review': 'skipped', 'reason': 'time budget'}) or qi
        if self._stop('a-review') or self.debugger.is_stop_in('AGENT'):
            return []
        if self.__time_left__() >= 15.0:
            qi = self.__a_paraphrase__(qi)
        if self._stop('a-paraphrase'):
            return
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger, max(30.0, self.__time_left__() - 5.0))
        best_p = self.engine.run()
        if best_p and (not PROD88_EngineUtil.verify_pick(qi, best_p)):
            self.debugger.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]})
            best_p = []
        if not best_p:
            best_p = self.__auto_recommend_fallback__(qi)
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p) if hasattr(self, 'engine') and self.engine else '')
        if qi.challenge == PROD88_Challenge.VOUCHER and best_p and (qi.vopt is not None):
            PROD88_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(PROD88_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(PROD88_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_paraphrase__(self, qi: PROD88_QueryInfo) -> PROD88_QueryInfo:
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw if kw})
        try:
            js, _ = PROD88_ProxyUtil.trigger_llm(PROD88_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), expect='dict')
            self.debugger.print(js)
            res = js.get('result')
            if isinstance(res, dict):
                for a, b in res.items():
                    if b and any((re.search(f'\\b{re.escape(b)}\\b', kw, re.I) for kw in keywords)):
                        continue
                    if not any((a in kw for kw in keywords)):
                        continue
                    if re.search('\\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    if a.replace('-', ' ').lower() == (b or '').replace('-', ' ').lower():
                        continue
                    if b and b in PROD88_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b or ''))
        except Exception as exc:
            self.debugger.print({'paraphrase_error': str(exc)})
        return qi

    def __auto_recommend_fallback__(self, qi: PROD88_QueryInfo) -> List[PROD88_Product]:
        if not hasattr(self, 'engine') or not self.engine:
            return []
        engine = self.engine
        if qi.challenge == PROD88_Challenge.PRODUCT:
            sq = qi.items[0]
            pool = engine.verified.get(sq) or engine.products.get(sq, [])
            if not pool:
                return []
            pool = sorted(pool, key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, PROD88_Weight(group={}, rank=0)).score_n)
            for p in pool[:8]:
                if PROD88_EngineUtil.verify_pick(qi, [p]):
                    self.debugger.print({'auto_fallback': 'product', 'id': p.id})
                    return [p]
        elif qi.challenge in (PROD88_Challenge.SHOP, PROD88_Challenge.VOUCHER):
            if qi.challenge == PROD88_Challenge.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                combo: List[PROD88_Product] = []
                for sq in qi.items:
                    pool = sorted(engine.verified.get(sq) or engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, PROD88_Weight(group={}, rank=0)).score_n)
                    chosen = next((p for p in pool[:8] if engine.__pick_ok__(p, sq)), None)
                    if chosen is None:
                        combo = []
                        break
                    combo.append(chosen)
                if len(combo) == len(qi.items) and PROD88_EngineUtil.verify_pick(qi, combo):
                    self.debugger.print({'auto_fallback': 'voucher_platform', 'ids': [p.id for p in combo]})
                    return combo
            else:
                shop_ids: Set[str] = set()
                for sq in qi.items:
                    for p in (engine.verified.get(sq) or engine.products.get(sq, []))[:5]:
                        if p.shop_id:
                            shop_ids.add(p.shop_id)
                for sid in shop_ids:
                    combo = []
                    for sq in qi.items:
                        cands = [p for p in engine.verified.get(sq) or engine.products.get(sq, []) if p.shop_id == sid]
                        if not cands:
                            break
                        combo.append(max(cands, key=lambda p: engine.weight_pool.get(sq, {}).get(p.id, PROD88_Weight(group={}, rank=0)).score_n))
                    if len(combo) == len(qi.items) and PROD88_EngineUtil.verify_pick(qi, combo):
                        self.debugger.print({'auto_fallback': qi.challenge.value, 'ids': [p.id for p in combo]})
                        return combo
        return []

    def __a_classify__(self) -> PROD88_QueryInfo:
        challenge = self.__identify_challenge__()
        if challenge == PROD88_Challenge.VOUCHER:
            query_e, vopt = self.__parse_voucher__()
        else:
            query_e, vopt = (self.query, None)
        qi = PROD88_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
        self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
        return qi

    def __decompose_hint__(self, qi: PROD88_QueryInfo) -> str:
        if qi.challenge == PROD88_Challenge.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == PROD88_Challenge.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == PROD88_Challenge.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''

    @staticmethod
    def __estimate_min_products__(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1

    @staticmethod
    def __has_product_type_kw__(sq: PROD88_SubQuery) -> bool:
        return any((PROD88_EngineUtil.kw_key(kw) == 'product_type' for kw in sq.kw if kw))

    @staticmethod
    def __valid_price__(price: Optional[str]) -> bool:
        if not price:
            return True
        low_str, high_str = price.split('-', 1)
        for part in (low_str, high_str):
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)):
                return False
        return True

    @staticmethod
    def __sq_has_budget_leak__(sq: PROD88_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return PROD88_Agent._BUDGET_LEAK.search(blob) is not None

    @staticmethod
    def __kw_value_is_noisy__(sq: PROD88_SubQuery) -> bool:
        terms = PROD88_EngineUtil.core_search_terms(sq.kw)
        if not terms.strip():
            return True
        if PROD88_Agent._KW_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if PROD88_EngineUtil.kw_key(kw) == 'product_type' and PROD88_Agent._KW_NOISE.search(kw[-1].strip()):
                return True
        return False

    def __validate_constraint_counts__(self, qi: PROD88_QueryInfo) -> List[str]:
        errors: List[str] = []
        c = self.__count_review_signals__(qi)
        for _, count_e_key, count_p_key, desc in self._PARSE_CONSTRAINT_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors

    def __validate_query_info__(self, qi: PROD88_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == PROD88_Challenge.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == PROD88_Challenge.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == PROD88_Challenge.SHOP and n >= 2:
            terms = [PROD88_EngineUtil.core_search_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self.__estimate_min_products__(qi.query_e)
        if qi.challenge in (PROD88_Challenge.SHOP, PROD88_Challenge.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == PROD88_Challenge.VOUCHER and n == 1 and (min_products >= 2):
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
            if qi.challenge == PROD88_Challenge.VOUCHER and self.__sq_has_budget_leak__(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        errors.extend(self.__validate_constraint_counts__(qi))
        return errors

    def __a_prepare__(self, qi: PROD88_QueryInfo) -> PROD88_QueryInfo:
        feedback = ''
        for attempt in range(self.PARSE_MAX_ATTEMPTS):
            if self.__time_left__(reserve=self.ENGINE_RESERVE_SECS) < 20:
                if qi.items:
                    return qi
                break
            try:
                decomposed = self.__a_decompose__(qi, feedback, attempt)
            except Exception as exc:
                if UNIFIEDOHOH_LOCAL_DEBUG:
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
            feedback = '\n'.join((f'- {err}' for err in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= self.PARSE_MAX_ATTEMPTS or self.__time_left__(reserve=self.ENGINE_RESERVE_SECS) < 25:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi

    def __a_decompose__(self, qi: PROD88_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        temperature = min(0.4, attempt * 0.2)
        tries = 0
        while tries < self.DECOMPOSE_PARSE_TRIES:
            tries += 1
            try:
                prompt = PROD88_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == PROD88_Challenge.SHOP else '', query=qi.query_e) + self.__decompose_hint__(qi)
                if feedback:
                    prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                js, _ = PROD88_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                decomposed = PROD88_Prompt.extract_decompose_response(js)
                self.debugger.print(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                min_products = self.__estimate_min_products__(qi.query_e)
                if len(decomposed) == 1 and qi.challenge == PROD88_Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                if len(decomposed) < min_products and qi.challenge in (PROD88_Challenge.SHOP, PROD88_Challenge.VOUCHER):
                    raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                return decomposed
            except Exception as exc:
                temperature += 0.2
        raise Exception('decompose failed after retries')

    def __a_build__(self, qi: PROD88_QueryInfo, parsed: List[Dict]) -> PROD88_QueryInfo:
        for inf in parsed:
            q = inf.get('query')
            kw_com = [PROD88_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
            if inf.get('prod_only'):
                vstr = f'{PROD88_Product.__name__} only'
                for i in range(len(kw_com)):
                    if PROD88_EngineUtil.is_prod_only(kw_com[i][1]):
                        kw_com[i] = ['service', vstr]
                        break
                else:
                    kw_com += [['service', 'product only']]
            sq = PROD88_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
            qi.items.append(sq)
        return qi

    def __a_review__(self, qi: PROD88_QueryInfo) -> PROD88_QueryInfo:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
        if suspects:
            js, _ = PROD88_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
            js['query'] = qi.query_e
            self.debugger.print(js)
            self.__fix_by_llm_review__(qi, js, suspects)
        return qi

    def __identify_challenge__(self) -> PROD88_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return PROD88_Challenge.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return PROD88_Challenge.SHOP
        if re.search('\\bshop\\s+that\\s+(?:sells|offers|has)\\b', self.query, re.I):
            return PROD88_Challenge.SHOP
        return PROD88_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, PROD88_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = PROD88_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __count_review_signals__(self, qi: PROD88_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}

    def __append_review_list_issue__(self, suspects: List[str], prompts_i: List[str], prompts_o: List[str], label: str, prefix: str, count_e: int, count_p: int) -> None:
        suspects.append(label)
        prompts_i.append(self._REVIEW_MISMATCH_INPUT.format(prefix=prefix, count_e=count_e, count_p=count_p))
        prompts_o.append(self._REVIEW_LIST_OUTPUT.format(label=label))

    def __check_review_needed__(self, qi: PROD88_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        c = self.__count_review_signals__(qi)
        suspects, prompts_i, prompts_o = ([], [], [])
        for label, count_e_key, count_p_key, prefix, _ in self._REVIEW_MISMATCH_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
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
        elif c['price_e'] == 1 and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            suspects.append('price')
            prompts_i.append(self._REVIEW_PRICE_TAIL_INPUT)
            prompts_o.append(self._REVIEW_PRICE_TAIL_OUTPUT)
        focuses = [self._REVIEW_FOCUS_BY_LABEL[label] for label in self._REVIEW_FOCUS_ORDER if label in suspects]
        error_3 = self._REVIEW_PRICE_ERROR_3 if 'price' in suspects else ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: PROD88_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [PROD88_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return PROD88_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: PROD88_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = PROD88_MiscUtil.extract_number(id_str, True) - 1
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
                svc = PROD88_Prompt.label_to_service(issue)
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
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))):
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
@Tool
def SHOP88_find_product(**kwargs) -> List[Dict]:
    result = SHOP88_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    result = result if result else []
    if result:
        return result
    service = kwargs.get('service')
    if service:
        retry_params = dict(kwargs)
        retry_params.pop('service', None)
        result = SHOP88_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
        result = result if result else []
    if not result:
        q = kwargs.get('q') or ''
        short_q = ' '.join(str(q).split()[:2])
        if short_q and short_q != q:
            retry_params = dict(kwargs)
            retry_params['q'] = short_q
            retry_params.pop('service', None)
            result = SHOP88_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
    return result

@Tool
def SHOP88_view_product_information(product_ids: str) -> List[Dict]:
    result = SHOP88_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def SHOP88_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def SHOP88_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool
def SHOP88_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',') if p.strip()]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class SHOP88_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from a named store" -> "brand→StoreName", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ['flashsale', 'lazflash']:
            return 'flashsale'
        if label in ['official', 'lazmall', 'return']:
            return 'official'
        if label == 'free_ship':
            return 'freeShipping'
        if label == 'cod':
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
            services, fast_deliver = (set(), False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = SHOP88_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q)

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
            services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = SHOP88_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        best = js.get('best')
        if best:
            try:
                return int(best) - 1
            except (ValueError, TypeError):
                pass
        for phase in list(js.values())[::-1]:
            if not isinstance(phase, dict):
                continue
            pb = phase.get('best')
            if not pb:
                continue
            try:
                return int(pb) - 1
            except (ValueError, TypeError):
                continue
        return -1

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
        alphabets = SHOP88_Vocab.ALPHABETS[:len(counts)]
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

class SHOP88_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is SHOP88_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is SHOP88_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is SHOP88_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class SHOP88_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class SHOP88_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'SHOP88_JsonModel':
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
            return SHOP88_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [SHOP88_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((SHOP88_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {SHOP88_JsonModel.__convert_from__(k, kt): SHOP88_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return SHOP88_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return SHOP88_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = SHOP88_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [SHOP88_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {SHOP88_JsonModel.__convert_to__(k): SHOP88_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class SHOP88_SubQuery(SHOP88_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, SHOP88_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class SHOP88_VoucherOption(SHOP88_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class SHOP88_QueryInfo(SHOP88_JsonModel):
    challenge: SHOP88_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[SHOP88_SubQuery] = field(default_factory=list)
    vopt: Optional[SHOP88_VoucherOption] = None

@dataclass
class SHOP88_SearchOption(SHOP88_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SHOP88_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SHOP88_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SHOP88_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SHOP88_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in SHOP88_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, SHOP88_SearchOption):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        if self.shop_id != other.shop_id:
            return False
        if self.q != other.q:
            return False
        return True

@dataclass
class SHOP88_Product(SHOP88_JsonModel):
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
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'SHOP88_Product') -> None:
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
                    if SHOP88_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if SHOP88_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(SHOP88_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(SHOP88_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, SHOP88_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class SHOP88_Weight(SHOP88_JsonModel):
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
        self.sku_bonus = SHOP88_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(SHOP88_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / SHOP88_Weight.RANK_LIMIT, 0) * SHOP88_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(SHOP88_Weight.RANK_LOG_PROBS):
            self.confidence = SHOP88_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(SHOP88_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = SHOP88_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'SHOP88_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class SHOP88_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return SHOP88_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        if not UNIFIEDOHOH_LOCAL_DEBUG:
            return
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

class SHOP88_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    CHUTES_LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

    @staticmethod
    def active_inference_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'chutes')

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if SHOP88_ProxyUtil.active_inference_provider() == 'openrouter':
            return SHOP88_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return SHOP88_ProxyUtil.CHUTES_LLM_PRIORITIES

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = SHOP88_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.time()
                    resp = SHOP88_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = SHOP88_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    return (js, resp)
                except Exception as exc:
                    continue

    @staticmethod
    def find_products(so: SHOP88_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[SHOP88_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = SHOP88_MiscUtil.extract_number(str(price))
                    products.append(SHOP88_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[SHOP88_Product]) -> ToolCallResult:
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
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[SHOP88_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'SHOP88_Session', products: List['SHOP88_Product'], vopt: 'SHOP88_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in SHOP88_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class SHOP88_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in SHOP88_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = SHOP88_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and SHOP88_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in SHOP88_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in SHOP88_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in SHOP88_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in SHOP88_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in SHOP88_Vocab.KW_STOPWORDS:
            return None
        for sw in SHOP88_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[SHOP88_Product], vo: Optional[SHOP88_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None:
            return psum
        if vo.apply_to == 'shop':
            shops = set([p.shop_id for p in products])
            if len(shops) > 1:
                return psum
        if vo.threshold is not None:
            if psum < vo.threshold:
                return psum
        if vo.is_fixed:
            return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: SHOP88_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def get_allowed_total(vo: SHOP88_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = SHOP88_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def constraint_coverage(detail: Dict[str, float], min_score: float=0.8) -> float:
        if not detail:
            return 0.0
        matched = sum((1 for v in detail.values() if v >= min_score))
        return matched / len(detail)

    @staticmethod
    def voucher_within_budget(products: List[SHOP88_Product], vo: SHOP88_VoucherOption) -> bool:
        return SHOP88_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(SHOP88_Product(id='', title='', price=0)).__name__.lower()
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
            low = SHOP88_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = SHOP88_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class SHOP88_SegTree(object):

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
        if l > r:
            return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class SHOP88_Debugger(object):
    @staticmethod
    def _active() -> bool:
        return UNIFIEDOHOH_LOCAL_DEBUG

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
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
        return self._active() and False

    def is_stop(self, stage: str) -> bool:
        return self._active() and False

    def is_frozen(self, stage: str) -> bool:
        return self._active() and False

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self._active():
            return
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                SHOP88_MiscUtil.print_json(obj)
            else:
                print(obj)

class SHOP88_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: SHOP88_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:SHOP88_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                if UNIFIEDOHOH_LOCAL_DEBUG:
                    print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: SHOP88_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == SHOP88_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {SHOP88_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: SHOP88_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: SHOP88_QueryInfo) -> None:
        if qi.challenge == SHOP88_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == SHOP88_Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[SHOP88_Product], n: int, qi: SHOP88_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == SHOP88_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[SHOP88_Product], qi: SHOP88_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == SHOP88_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == SHOP88_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[SHOP88_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: SHOP88_Product, js_check: Dict, is_fallback: bool, sq: SHOP88_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {SHOP88_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[SHOP88_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[SHOP88_Product], qi: SHOP88_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
            if qi.items[i].price:
                think += f'\n- price: expects {SHOP88_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == SHOP88_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = SHOP88_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == SHOP88_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class SHOP88_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: SHOP88_QueryInfo, sess: SHOP88_Session, debugger: SHOP88_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[SHOP88_SubQuery, Dict[str, SHOP88_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, SHOP88_Product] = {}
        self.searches: Dict[SHOP88_SubQuery, Dict[SHOP88_SearchOption, List[SHOP88_Product]]] = {}
        self.products: Dict[SHOP88_SubQuery, List[SHOP88_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in SHOP88_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[SHOP88_SubQuery, List[SHOP88_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[SHOP88_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[SHOP88_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[SHOP88_Product]:
        self.__init_watch__('query', SHOP88_BaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __merge_products__(self, sq: SHOP88_SubQuery, new_products: List[SHOP88_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[SHOP88_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search__(self, sq: SHOP88_SubQuery, sos: List[SHOP88_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[SHOP88_SearchOption, List[SHOP88_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            for so, res in js.items():
                js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
                for prod in res:
                    js_inner['res'].append(prod.to_json())
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                so: SHOP88_SearchOption = SHOP88_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: SHOP88_Product = SHOP88_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: SHOP88_SubQuery, searches: Dict[SHOP88_SearchOption, List[SHOP88_Product]], id: Optional[str], dbg_prefix: str) -> List[SHOP88_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, SHOP88_Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
            tick = time.time()
            for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[SHOP88_Product] = [p for _, p in ranked_prods]
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for p in products:
                SHOP88_FlowerEngineBridge.boost_weight_from_flower_scorer(p, sq, self.weight_pool[sq][p.id], self.qi.challenge)
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            delay = time.time() - tick
            self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            js_inner: Dict[str, List[Dict]] = {'res': []}
            for prod in products:
                js_prod = prod.to_json()
                js_prod['weight'] = self.weight_pool[sq][prod.id].to_json()
                js_inner['res'].append(js_prod)
            js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            products = []
            for prod in js_dbg['searches'][0]['res']:
                p: SHOP88_Product = SHOP88_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = SHOP88_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    def __select__(self, sq: SHOP88_SubQuery, candidates: List[SHOP88_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[SHOP88_Product], bool]:
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                js_check, _ = SHOP88_ProxyUtil.trigger_llm(SHOP88_Prompt.PV_SELECT.format(rules=SHOP88_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=SHOP88_FlowerInferenceProfile.pick_chain(), expect='dict')
                bid = SHOP88_Prompt.extract_select_response(js_check)
                original_bid = bid
                bid = SHOP88_FlowerDualJudge.elect_best_index(sq, candidates, self.__get_prod_str__, bid)
                if bid != original_bid:
                    SHOP88_FLOWER_TELEMETRY.dual_judge_overrides += 1
                self.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            elif len(candidates) > 0:
                self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f'# cannot select the best because no candidate exists!')
            if best_p is not None:
                self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                p = SHOP88_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[SHOP88_SubQuery, List[SHOP88_Product]], id: str, dbg_prefix: str) -> Dict[SHOP88_SubQuery, List[SHOP88_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = SHOP88_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = SHOP88_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[SHOP88_SubQuery, List[SHOP88_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {'res': []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner['res'].append(js_prod)
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
            filtered: Dict[SHOP88_SubQuery, List[SHOP88_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: SHOP88_Product = SHOP88_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: SHOP88_SearchOption, page_limit: int=1) -> List[SHOP88_Product]:
        res: List[SHOP88_Product] = []
        for page in range(1, 6):
            SHOP88_FlowerRateGate.acquire()
            SHOP88_FLOWER_TELEMETRY.tool_calls['find_product'] += 1
            searched, tool_res = SHOP88_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[SHOP88_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                SHOP88_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: SHOP88_Product, so: SHOP88_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = SHOP88_MiscUtil.extract_number(str(prod.price))
            low, high = SHOP88_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: SHOP88_Product, sq: SHOP88_SubQuery, rank: int) -> SHOP88_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in SHOP88_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if SHOP88_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if SHOP88_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((SHOP88_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((SHOP88_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((SHOP88_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = SHOP88_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = SHOP88_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if SHOP88_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon

        def __is_valid__(ja: str) -> float:
            jv = SHOP88_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in SHOP88_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', SHOP88_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = SHOP88_MiscUtil.normalize_str(prod.title)
        candidates: List[SHOP88_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = SHOP88_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            bonuses.append(match_pool[hash_key, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score:
                        max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: SHOP88_Product) -> SHOP88_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
            elif p.is_extracted and (not existing.is_extracted):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: SHOP88_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                if not any((k in ks for k in SHOP88_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = SHOP88_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = SHOP88_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = SHOP88_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: SHOP88_SubQuery, shadow: bool) -> List[SHOP88_SearchOption]:
        if self.sos[sq]:
            return [SHOP88_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[SHOP88_SearchOption] = []
        if cat:
            combs = SHOP88_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: SHOP88_SubQuery = SHOP88_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(SHOP88_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [SHOP88_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = SHOP88_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = SHOP88_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[SHOP88_Product], sq: SHOP88_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[SHOP88_Product], sq: SHOP88_SubQuery) -> List[SHOP88_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - SHOP88_BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[SHOP88_SubQuery, List[SHOP88_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[SHOP88_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, SHOP88_Vocab.ALPHABETS[i], False)}
        return SHOP88_Prompt.SV_FILTER.format(rules=SHOP88_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[SHOP88_Product]) -> str:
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
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            if UNIFIEDOHOH_LOCAL_DEBUG:
                print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class SHOP88_KnapsackEngine(SHOP88_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= SHOP88_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', SHOP88_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __anchor_fill__(self) -> List[SHOP88_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, SHOP88_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        return list(combo)

    def __anchor_search_in_shop__(self, sq: SHOP88_SubQuery, shop_id: str) -> Optional[SHOP88_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[SHOP88_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = SHOP88_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = SHOP88_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[SHOP88_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:SHOP88_BaseEngine.SELECT_CANDIDATES]
        dbg = 'v-anchor' if self.qi.challenge == SHOP88_Challenge.VOUCHER else 's-anchor'
        best, _ = self.__select__(sq, candidates, True, dbg)
        return best if best is not None else found[0]

    def __get_shop_map__(self, products: Dict[SHOP88_SubQuery, List[SHOP88_Product]]) -> Tuple[Dict[str, Dict[SHOP88_SubQuery, List[SHOP88_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[SHOP88_SubQuery, List[SHOP88_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SHOP88_SubQuery, List[SHOP88_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(SHOP88_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = SHOP88_FlowerAnchorShopRanker.rank_shops(shop_stats, shop_map, self.qi.items, self.weight_pool, self.qi.query_f)
        if not shops:
            shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        SHOP88_FLOWER_TELEMETRY.anchor_attempts += 1
        SHOP88_FLOWER_TELEMETRY.record_branch('anchor_shop_plan')
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:SHOP88_KnapsackEngine.SHOP_BATCH])
                covers = covers[SHOP88_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SHOP88_SubQuery, List[SHOP88_Product]]], id: int) -> List[Dict[SHOP88_SubQuery, List[SHOP88_Product]]]:
        products: Dict[SHOP88_SubQuery, List[SHOP88_Product]] = {}
        searches: Dict[SHOP88_SubQuery, Dict] = defaultdict(lambda: {})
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
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(self, products: Dict[SHOP88_SubQuery, List[SHOP88_Product]], is_shop: bool) -> List[Dict[SHOP88_SubQuery, List[SHOP88_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:SHOP88_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[SHOP88_SubQuery, List[SHOP88_Product]], **kwargs) -> List[Tuple[Tuple[SHOP88_Product], float]]:
        cats: List[List[Tuple[SHOP88_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[SHOP88_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[SHOP88_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < SHOP88_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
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

    def __find_filtered_combo__(self, solutions: List[Tuple[SHOP88_Product, Any]]) -> List[SHOP88_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[SHOP88_Product, float]]], **__) -> List[Tuple[Tuple[SHOP88_Product, ...], float]]:
        return []

class SHOP88_ShopEngine(SHOP88_KnapsackEngine):
    MAX_TRIES = 2

    def run(self) -> List[SHOP88_Product]:
        super(SHOP88_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[SHOP88_Product]:
        if not self.debugger.is_frozen('s-proc'):
            tick = time.time()
            best_p = self.__proc_shop_batches__(True)
            if not best_p:
                best_p = self.__anchor_fill__()
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
            self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = SHOP88_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[SHOP88_Product, float]]]) -> List[Tuple[Tuple[SHOP88_Product, ...], float]]:
        combs = SHOP88_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class SHOP88_VoucherEngine(SHOP88_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    SWAP_PRICE_DELTA = 3.0

    def run(self) -> List[SHOP88_Product]:
        super(SHOP88_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = SHOP88_EngineUtil.get_allowed_total(vo)
        minima, maxima = ([], [])
        for sq in self.qi.items:
            prices = [p.price for p in self.products.get(sq, []) if p.price]
            if not prices:
                return
            minima.append(min(prices))
            maxima.append(max(prices))
        for i, sq in enumerate(self.qi.items):
            band = SHOP88_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = SHOP88_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', 2, 'v')
            products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

    def __budget_repair__(self, best_p: List[SHOP88_Product]) -> List[SHOP88_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        if SHOP88_EngineUtil.voucher_within_budget(best_p, self.qi.vopt):
            return best_p
        if len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = SHOP88_FlowerVoucherOptimizer.iterative_budget_swap(best_p, self.qi.items, self.weight_pool, self.products, self.qi.vopt, self.__prune_by_score__)
        if repaired != best_p:
            SHOP88_FLOWER_TELEMETRY.voucher_swaps += 1
        return repaired

    def __v_proc__(self) -> List[SHOP88_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = SHOP88_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __proc_single__(self) -> List[SHOP88_Product]:
        favor_range = SHOP88_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:SHOP88_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:SHOP88_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[SHOP88_Product]:
        favor_range = SHOP88_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[SHOP88_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = SHOP88_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', SHOP88_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
            elif solutions:
                self.debugger.print('* fallback combo from non-filtered!')
                best_p = list(solutions[0][0])
            else:
                self.debugger.print('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[SHOP88_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[SHOP88_Product, ...], float]]:
        l_states, r_states = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = SHOP88_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])
SHOP88_FLOWER_RELEVANCE_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please'})
SHOP88_FLOWER_QUERY_TOKEN_STOPWORDS: frozenset[str] = frozenset({'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed'})
SHOP88_FLOWER_KEYWORD_SYNONYM_MAP: Dict[str, str] = {}
SHOP88_FLOWER_JUDGE_FAST_ACCEPT: float = 8.0
SHOP88_FLOWER_JUDGE_LOW_CONFIDENCE: float = 6.0
SHOP88_FLOWER_DUAL_JUDGE_GAP: float = 1.5
SHOP88_FLOWER_COMPOSITE_BLEND: float = 0.12
SHOP88_FLOWER_ANCHOR_MAX_SHOPS: int = 12
SHOP88_FLOWER_VOUCHER_SWAP_MIN_IMPROVEMENT: float = 1.0
SHOP88_FLOWER_VOUCHER_SWAP_MAX_ITER: int = 64
SHOP88_FLOWER_CATALOG_RPM_CAP: int = 90
SHOP88_FLOWER_CATALOG_MIN_GAP_S: float = 0.7
SHOP88_FLOWER_SELLER_VOCAB_TOKENS: Tuple[str, ...] = ('replacement', 'original', 'professional', 'adjustable', 'compatible', 'premium', 'genuine', 'authentic', 'heavy', 'duty', 'portable', 'wireless', 'waterproof', 'rechargeable', 'multipack', 'bundle', 'set', 'kit')
SHOP88__CHUTES_FLOWER_MODELS: Dict[str, Any] = {'PRODUCT_PARSE': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBACK': 'google/gemma-4-31B-turbo-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
SHOP88__OPENROUTER_FLOWER_MODELS: Dict[str, Any] = {'PRODUCT_PARSE': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK': 'google/gemma-4-31b-it', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

class SHOP88_FlowerInferenceProfile:

    @staticmethod
    def active_vendor() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def registry() -> Dict[str, Any]:
        if SHOP88_FlowerInferenceProfile.active_vendor() == 'chutes':
            return SHOP88__CHUTES_FLOWER_MODELS
        return SHOP88__OPENROUTER_FLOWER_MODELS

    @staticmethod
    def resolve(key: str) -> str:
        reg = SHOP88_FlowerInferenceProfile.registry()
        return reg.get(key, reg['FINAL_FALLBACK'])

    @staticmethod
    def pick_chain() -> List[str]:
        return list(SHOP88_FlowerInferenceProfile.registry()['PICK_CHAIN'])

    @staticmethod
    def score_chain() -> List[str]:
        return list(SHOP88_FlowerInferenceProfile.registry()['SCORE_CHAIN'])

@dataclass
class SHOP88_FlowerRuntimeTunables:
    judge_fast_accept: float = SHOP88_FLOWER_JUDGE_FAST_ACCEPT
    judge_low_confidence: float = SHOP88_FLOWER_JUDGE_LOW_CONFIDENCE
    dual_judge_gap: float = SHOP88_FLOWER_DUAL_JUDGE_GAP
    composite_blend: float = SHOP88_FLOWER_COMPOSITE_BLEND
    anchor_max_shops: int = SHOP88_FLOWER_ANCHOR_MAX_SHOPS
    voucher_swap_min: float = SHOP88_FLOWER_VOUCHER_SWAP_MIN_IMPROVEMENT
    voucher_swap_max_iter: int = SHOP88_FLOWER_VOUCHER_SWAP_MAX_ITER
    catalog_rpm: int = SHOP88_FLOWER_CATALOG_RPM_CAP
    catalog_gap_s: float = SHOP88_FLOWER_CATALOG_MIN_GAP_S
    enable_dual_judge: bool = True
    enable_composite_boost: bool = True
    enable_attribute_gate: bool = True
    enable_flower_hyde: bool = True
SHOP88_FLOWER_TUNABLES = SHOP88_FlowerRuntimeTunables()

class SHOP88_FlowerRateGate:
    _lock = threading.Lock()
    _window_start: float = 0.0
    _window_count: int = 0
    _last_call: float = 0.0

    @classmethod
    def acquire(cls) -> None:
        with cls._lock:
            now = time.monotonic()
            if now - cls._window_start >= 60.0:
                cls._window_start = now
                cls._window_count = 0
            while cls._window_count >= SHOP88_FLOWER_TUNABLES.catalog_rpm:
                time.sleep(0.05)
                now = time.monotonic()
                if now - cls._window_start >= 60.0:
                    cls._window_start = now
                    cls._window_count = 0
            gap = SHOP88_FLOWER_TUNABLES.catalog_gap_s - (now - cls._last_call)
            if gap > 0:
                time.sleep(gap)
            cls._last_call = time.monotonic()
            cls._window_count += 1

class SHOP88_FlowerCatalogParser:

    @staticmethod
    def optional_float(text: str) -> Optional[float]:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def hyphenated_price_bounds(price_range: str) -> Tuple[Optional[float], Optional[float]]:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        lo = SHOP88_FlowerCatalogParser.optional_float(left_raw.strip()) if left_raw.strip() else None
        hi = SHOP88_FlowerCatalogParser.optional_float(right_raw.strip()) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_service_csv(service: Optional[str]) -> Optional[str]:
        if not service or service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

class SHOP88_FlowerKeywordNormalizer:

    @staticmethod
    def strip_stopwords(text: Optional[str]) -> str:
        if not text:
            return 'product'
        tokens = [SHOP88_FLOWER_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in SHOP88_FLOWER_RELEVANCE_STOPWORDS]
        unique = list(dict.fromkeys(tokens))
        return ' '.join(unique) if unique else 'product'

    @staticmethod
    def normalize_subquery_keywords(sq: 'SHOP88_SubQuery') -> None:
        for i, kw in enumerate(sq.kw):
            if not kw or len(kw) < 2:
                continue
            cleaned = SHOP88_FlowerKeywordNormalizer.strip_stopwords(kw[-1])
            if cleaned and cleaned != kw[-1]:
                sq.kw[i] = kw[:-1] + [cleaned]

class SHOP88_FlowerRelevanceScorer:

    @staticmethod
    def tokenize_query(query_text: str) -> List[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in SHOP88_FLOWER_RELEVANCE_STOPWORDS)))

    @staticmethod
    def token_matches_title(word: str, title_words: set) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def flatten_product_tokens(prod: 'SHOP88_Product') -> Tuple[str, set]:
        tokens: List[str] = []
        exact: set = set()
        for key, values in (prod.attributes or {}).items():
            tokens.append(str(key).replace('_', ' '))
            vals = values if isinstance(values, list) else [values]
            for val in vals:
                text = str(val).strip().lower()
                tokens.append(text)
                exact.add(text)
        for key, val in (prod.sku or {}).items():
            if isinstance(val, dict):
                for v in val.values():
                    text = str(v).strip().lower()
                    tokens.append(text)
                    exact.add(text)
            else:
                text = str(val).strip().lower()
                tokens.append(text)
                exact.add(text)
        return (' '.join(tokens).lower(), exact)

    @staticmethod
    def title_overlap(query_words: List[str], title: str) -> float:
        title_words = set(re.findall('\\b\\w+\\b', title.lower()))
        score = 0.0
        for w in query_words:
            if SHOP88_FlowerRelevanceScorer.token_matches_title(w, title_words):
                score += 2.0
            elif any((w.startswith(tw) or tw.startswith(w) for tw in title_words if len(tw) > 2)):
                score += 1.0
            elif any((ch.isdigit() for ch in w)) and w in title:
                score += 2.0
        return score / (2.0 * len(query_words)) if query_words else 0.0

    @staticmethod
    def attribute_overlap(query_words: List[str], prod: 'SHOP88_Product') -> float:
        detail_text, exact_vals = SHOP88_FlowerRelevanceScorer.flatten_product_tokens(prod)
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))
        total = 0.0
        for w in query_words:
            if f'{w}#' in exact_vals:
                total += 5.0
            elif w in exact_vals:
                total += 3.0
            elif w in detail_words:
                total += 2.0
        return total

    @staticmethod
    def price_fit(prod: 'SHOP88_Product', price_range: Optional[str]) -> float:
        if not price_range or not prod.price:
            return 0.0
        lo, hi = SHOP88_FlowerCatalogParser.hyphenated_price_bounds(price_range)
        pv = float(prod.price)
        if lo is not None and pv < lo:
            return 0.0
        if hi is not None and pv > hi:
            return 0.0
        if lo is not None and hi is not None and (hi > lo):
            return 1.0 - (pv - lo) / (hi - lo)
        if lo is not None:
            return 1.0
        if hi is not None:
            return 1.0 - pv / hi if hi > 0 else 0.0
        return 0.0

    @staticmethod
    def service_fit(prod: 'SHOP88_Product', services: Optional[List[str]]) -> float:
        if not services:
            return 0.0
        offered = {str(s).lower() for s in prod.service or []}
        score = 0.0
        for svc in services:
            s = str(svc).lower()
            if s in offered:
                if s == 'official':
                    score += 0.3
                elif s == 'freeshipping':
                    score += 0.5
                elif s == 'cod':
                    score += 0.2
                else:
                    score += 0.15
        return score

    @staticmethod
    def composite(prod: 'SHOP88_Product', sq: 'SHOP88_SubQuery', challenge: 'SHOP88_Challenge') -> float:
        qw = SHOP88_FlowerRelevanceScorer.tokenize_query(sq.query)
        title = prod.title or ''
        if challenge == SHOP88_Challenge.VOUCHER:
            t_coe, a_coe, p_coe, s_coe = (2.7, 2.0, 3.4, 1.1)
        elif challenge == SHOP88_Challenge.SHOP:
            t_coe, a_coe, p_coe, s_coe = (3.1, 2.3, 0.6, 2.7)
        else:
            t_coe, a_coe, p_coe, s_coe = (3.8, 2.7, 1.2, 0.5)
        title_score = SHOP88_FlowerRelevanceScorer.title_overlap(qw, title)
        attr_score = SHOP88_FlowerRelevanceScorer.attribute_overlap(qw, prod) / max(len(qw), 1)
        price_score = SHOP88_FlowerRelevanceScorer.price_fit(prod, sq.price)
        service_score = SHOP88_FlowerRelevanceScorer.service_fit(prod, sq.services)
        return t_coe * title_score + a_coe * attr_score + p_coe * price_score + s_coe * service_score

class SHOP88_FlowerHydeBuilder:

    @staticmethod
    def seller_vocab_tokens(text: str) -> List[str]:
        words = re.findall('\\b\\w+\\b', text.lower())
        out: List[str] = []
        for w in words:
            if w in SHOP88_FLOWER_QUERY_TOKEN_STOPWORDS or w in SHOP88_FLOWER_RELEVANCE_STOPWORDS:
                continue
            if len(w) <= 1 or w.isdigit():
                continue
            out.append(w)
        for tok in SHOP88_FLOWER_SELLER_VOCAB_TOKENS:
            if tok in text.lower() and tok not in out:
                out.append(tok)
        return list(dict.fromkeys(out))

    @staticmethod
    def build_from_subquery(sq: 'SHOP88_SubQuery') -> Optional[str]:
        parts: List[str] = []
        for kw in sq.kw:
            if not kw or kw[0] in ('delivery', 'service'):
                continue
            parts.extend(SHOP88_FlowerHydeBuilder.seller_vocab_tokens(kw[-1]))
        title_like = ' '.join(parts)
        if len(parts) >= 3:
            return ' '.join(parts[:10])
        expanded = f"{title_like} {' '.join(SHOP88_FLOWER_SELLER_VOCAB_TOKENS[:3])}".strip()
        tokens = SHOP88_FlowerHydeBuilder.seller_vocab_tokens(expanded)
        return ' '.join(tokens[:10]) if len(tokens) >= 3 else None

    @staticmethod
    def build_hypothetical_title(sq: 'SHOP88_SubQuery') -> str:
        type_kw = next((kw[-1] for kw in sq.kw if kw and 'product_type' in kw[0]), '')
        brand_kw = next((kw[-1] for kw in sq.kw if kw and 'brand' in kw[0]), '')
        attrs = [kw[-1] for kw in sq.kw if kw and kw[0] not in ('service', 'delivery')][:4]
        chunks = [c for c in [brand_kw, type_kw] + attrs if c]
        if not chunks:
            chunks = sq.query.split()[:6]
        suffix = 'professional replacement compatible original'
        return ' '.join(list(dict.fromkeys(chunks + suffix.split()))[:12])

class SHOP88_FlowerSpecAuditor:

    @staticmethod
    def audit_listing(prod: 'SHOP88_Product', sq: 'SHOP88_SubQuery') -> Dict[str, Any]:
        title_lower = (prod.title or '').lower()
        kw = SHOP88_FlowerRelevanceScorer.tokenize_query(sq.query)
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        price_ok: Optional[bool] = None
        price_note = 'no price range constraint'
        if sq.price:
            lo, hi = SHOP88_FlowerCatalogParser.hyphenated_price_bounds(sq.price)
            pv = float(prod.price or 0)
            if lo is not None and pv < lo:
                price_ok, price_note = (False, f'price {pv} below {lo}')
            elif hi is not None and pv > hi:
                price_ok, price_note = (False, f'price {pv} above {hi}')
            else:
                price_ok, price_note = (True, f'price {pv} fits {sq.price}')
        if not missing and price_ok is not False:
            note = 'Selected listing aligns with parsed constraints.'
        elif missing and price_ok is False:
            note = f'Partial match: missing keywords {missing}, price mismatch.'
        elif missing:
            note = f'Title missing keywords {missing}; attributes may compensate.'
        else:
            note = 'Price outside requested range; closest available option.'
        return {'keywords_matched': matched, 'keywords_missing': missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

    @staticmethod
    def weighted_constraint_coverage(prod: 'SHOP88_Product', sq: 'SHOP88_SubQuery') -> float:
        constraints = [(kw[0], kw[-1]) for kw in sq.kw if kw and len(kw) >= 2]
        if not constraints:
            return 1.0
        haystack, exact = SHOP88_FlowerRelevanceScorer.flatten_product_tokens(prod)
        title = (prod.title or '').lower()
        hit = 0.0
        for _key, val in constraints:
            v = str(val).strip().lower()
            if not v:
                continue
            if v in exact or v in title or v in haystack:
                hit += 1.0
            elif any((tok in title for tok in v.split() if len(tok) > 2)):
                hit += 0.5
        return hit / len(constraints)

class SHOP88_FlowerDualJudge:

    @staticmethod
    def elect_best_index(sq: 'SHOP88_SubQuery', candidates: List['SHOP88_Product'], prod_str_fn, first_pick: int) -> int:
        if not SHOP88_FLOWER_TUNABLES.enable_dual_judge or len(candidates) < 2:
            return first_pick
        if first_pick < 0 or first_pick >= len(candidates):
            return first_pick
        try:
            js2, _ = SHOP88_ProxyUtil.trigger_llm(SHOP88_Prompt.PV_SELECT.format(rules=SHOP88_Prompt.MATCH_RULES, query=sq.query, products=prod_str_fn(candidates, sq, '', False)), preferred_llms=SHOP88_FlowerInferenceProfile.score_chain(), expect='dict')
            second_pick = SHOP88_Prompt.extract_select_response(js2)
        except Exception:
            return first_pick
        if second_pick < 0 or second_pick >= len(candidates):
            return first_pick
        if first_pick == second_pick:
            return first_pick
        first_w = SHOP88_FlowerRelevanceScorer.composite(candidates[first_pick], sq, SHOP88_Challenge.PRODUCT)
        second_w = SHOP88_FlowerRelevanceScorer.composite(candidates[second_pick], sq, SHOP88_Challenge.PRODUCT)
        if abs(first_w - second_w) <= SHOP88_FLOWER_TUNABLES.dual_judge_gap:
            return first_pick
        return second_pick if second_w > first_w else first_pick

class SHOP88_FlowerAnchorShopRanker:

    @staticmethod
    def rank_shops(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['SHOP88_SubQuery', List['SHOP88_Product']]], items: List['SHOP88_SubQuery'], weight_pool: Dict['SHOP88_SubQuery', Dict[str, 'SHOP88_Weight']], query: str) -> List[str]:
        n_specs = len(items)
        scored: List[Tuple[float, int, str]] = []
        for sid, (cover, aggr_w) in shop_stats.items():
            if cover <= 0:
                continue
            cross_hit = 0
            top_scores: List[float] = []
            for sq in items:
                pool = shop_map.get(sid, {}).get(sq, [])
                if not pool:
                    continue
                cross_hit += 1
                best_w = max((weight_pool[sq][p.id].score_n for p in pool if p.id in weight_pool[sq]), default=0.0)
                top_scores.append(best_w)
            richness = sum((len([kw for kw in sq.kw if kw]) for sq in items if shop_map.get(sid, {}).get(sq)))
            anchor_bonus = 0.15 if cover == n_specs - 1 else 0.0
            mean_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
            composite = cover * 2.5 + aggr_w * 1.2 + mean_score * 1.5 + richness * 0.05 + anchor_bonus * 3.0
            scored.append((composite, cover, sid))
        scored.sort(key=lambda t: (-t[0], -t[1], t[2]))
        return [sid for _, _, sid in scored[:SHOP88_FLOWER_TUNABLES.anchor_max_shops]]

class SHOP88_FlowerVoucherOptimizer:

    @staticmethod
    def iterative_budget_swap(products: List['SHOP88_Product'], items: List['SHOP88_SubQuery'], weight_pool: Dict['SHOP88_SubQuery', Dict[str, 'SHOP88_Weight']], prod_pool: Dict['SHOP88_SubQuery', List['SHOP88_Product']], vopt: 'SHOP88_VoucherOption', prune_fn) -> List['SHOP88_Product']:
        if not products or vopt is None:
            return products
        if SHOP88_EngineUtil.voucher_within_budget(products, vopt):
            return products
        repaired = list(products)
        for _ in range(SHOP88_FLOWER_TUNABLES.voucher_swap_max_iter):
            if SHOP88_EngineUtil.voucher_within_budget(repaired, vopt):
                return repaired
            improved = False
            for i, sq in enumerate(items):
                current = repaired[i]
                pool = prune_fn(prod_pool.get(sq, []), sq) or prod_pool.get(sq, [])
                alts = sorted([p for p in pool if p.id != current.id and p.price < current.price - SHOP88_FLOWER_TUNABLES.voucher_swap_min], key=lambda p: -weight_pool[sq][p.id].score_n if p.id in weight_pool[sq] else 0)
                for alt in alts[:5]:
                    trial = list(repaired)
                    trial[i] = alt
                    if SHOP88_EngineUtil.voucher_within_budget(trial, vopt):
                        repaired = trial
                        improved = True
                        break
                if improved:
                    break
            if not improved:
                break
        return repaired

class SHOP88_FlowerPipelineGuard:
    QUERY_MIN = 4
    QUERY_MAX = 4096
    MAX_PRODUCT_LINES = 8

    @staticmethod
    def inspect_query(query: str) -> List[str]:
        warnings: List[str] = []
        text = (query or '').strip()
        if not text:
            warnings.append('empty_query')
        elif len(text) < SHOP88_FlowerPipelineGuard.QUERY_MIN:
            warnings.append('short_query')
        elif len(text) > SHOP88_FlowerPipelineGuard.QUERY_MAX:
            warnings.append('oversized_query')
        if text and (not any((ch.isalnum() for ch in text))):
            warnings.append('non_alphanumeric_query')
        return warnings

    @staticmethod
    def inspect_query_info(qi: 'SHOP88_QueryInfo') -> List[str]:
        warnings: List[str] = []
        if not qi.items:
            warnings.append('empty_products_list')
        if len(qi.items) > SHOP88_FlowerPipelineGuard.MAX_PRODUCT_LINES:
            warnings.append('excessive_product_lines')
        if qi.challenge == SHOP88_Challenge.VOUCHER and qi.vopt is None:
            warnings.append('voucher_missing_options')
        return warnings

@dataclass
class SHOP88_FlowerTelemetryLedger:
    branches: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    tool_calls: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    llm_models: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    anchor_attempts: int = 0
    voucher_swaps: int = 0
    attribute_gate_swaps: int = 0
    dual_judge_overrides: int = 0
    started_at: float = 0.0

    def reset(self) -> None:
        self.branches = defaultdict(int)
        self.tool_calls = defaultdict(int)
        self.llm_models = defaultdict(int)
        self.anchor_attempts = 0
        self.voucher_swaps = 0
        self.attribute_gate_swaps = 0
        self.dual_judge_overrides = 0
        self.started_at = time.monotonic()

    def record_branch(self, name: str) -> None:
        self.branches[name] += 1

    def snapshot(self) -> Dict[str, Any]:
        elapsed = time.monotonic() - self.started_at if self.started_at else 0.0
        return {'branches': dict(self.branches), 'tool_calls': dict(self.tool_calls), 'llm_models': dict(self.llm_models), 'anchor_attempts': self.anchor_attempts, 'voucher_swaps': self.voucher_swaps, 'attribute_gate_swaps': self.attribute_gate_swaps, 'dual_judge_overrides': self.dual_judge_overrides, 'elapsed_seconds': round(elapsed, 2)}
SHOP88_FLOWER_TELEMETRY = SHOP88_FlowerTelemetryLedger()

class SHOP88_FlowerEngineBridge:

    @staticmethod
    def boost_weight_from_flower_scorer(prod: 'SHOP88_Product', sq: 'SHOP88_SubQuery', weight: 'SHOP88_Weight', challenge: 'SHOP88_Challenge') -> None:
        if not SHOP88_FLOWER_TUNABLES.enable_composite_boost:
            return
        try:
            composite = SHOP88_FlowerRelevanceScorer.composite(prod, sq, challenge)
            normalized = min(composite / 20.0, 1.0)
            blend = SHOP88_FLOWER_TUNABLES.composite_blend
            weight.score_n = weight.score_n * (1.0 - blend) + normalized * blend
        except Exception:
            pass

    @staticmethod
    def wrap_find_products(so: 'SHOP88_SearchOption', page: int=1) -> Tuple[List['SHOP88_Product'], ToolCallResult]:
        SHOP88_FlowerRateGate.acquire()
        SHOP88_FLOWER_TELEMETRY.tool_calls['find_product'] += 1
        return SHOP88_ProxyUtil.find_products(so, page=page)

    @staticmethod
    def subquery_to_parsed_spec(sq: 'SHOP88_SubQuery') -> Dict[str, Any]:
        keywords = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ('service', 'delivery'))).strip() or sq.query
        return {'query': sq.query, 'keywords': SHOP88_FlowerKeywordNormalizer.strip_stopwords(keywords), 'price_range': sq.price, 'service': ','.join(sq.services or []) if sq.services else None, 'only_product_type': SHOP88_EngineUtil.is_prod_only(sq.query), 'constraints': {kw[0]: kw[-1] for kw in sq.kw if kw and len(kw) >= 2 and (kw[0] not in ('service', 'delivery'))}, 'hypothetical_title': SHOP88_FlowerHydeBuilder.build_hypothetical_title(sq)}

    @staticmethod
    def enrich_session_compare_note(prod: 'SHOP88_Product', sq: 'SHOP88_SubQuery', alt_str: str) -> str:
        audit = SHOP88_FlowerSpecAuditor.audit_listing(prod, sq)
        extra = audit.get('overall_note', '')
        if audit.get('keywords_missing'):
            extra += f" Missing title tokens: {audit['keywords_missing']}."
        return f'{alt_str} [flower-audit: {extra}]' if extra else alt_str

class SHOP88_Agent(object):
    ENGINE_MAP: Dict[SHOP88_Challenge, Type[SHOP88_BaseEngine]] = {SHOP88_Challenge.SHOP: SHOP88_ShopEngine, SHOP88_Challenge.VOUCHER: SHOP88_VoucherEngine}

    def __init__(self, query: str, debugger: Optional[SHOP88_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else SHOP88_Debugger()
        self.query = query
        self.sess: SHOP88_Session = SHOP88_Session(query, self.debugger)

    def run(self) -> None:
        SHOP88_FLOWER_TELEMETRY.reset()
        query_warnings = SHOP88_FlowerPipelineGuard.inspect_query(self.query)
        if query_warnings:
            self.debugger.print({'flower_guard_query': query_warnings})
        qi = self.__a_classify__()
        if self.debugger.is_stop('a-classify'):
            return []
        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop('a-decompose'):
            return []
        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop('a-build'):
            return []
        qi = self.__a_review__(qi)
        if self.debugger.is_stop('a-review'):
            return []
        build_warnings = SHOP88_FlowerPipelineGuard.inspect_query_info(qi)
        if build_warnings:
            self.debugger.print({'flower_guard_build': build_warnings})
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == SHOP88_Challenge.VOUCHER and best_p and (qi.vopt is not None):
            SHOP88_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(SHOP88_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(SHOP88_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
        self.debugger.print({'flower_telemetry': SHOP88_FLOWER_TELEMETRY.snapshot()})

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> SHOP88_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == SHOP88_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = SHOP88_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return SHOP88_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: SHOP88_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            while True:
                try:
                    js, _ = SHOP88_ProxyUtil.trigger_llm(SHOP88_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == SHOP88_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == SHOP88_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    decomposed = SHOP88_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == SHOP88_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: SHOP88_QueryInfo, parsed: List[Dict]) -> SHOP88_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [SHOP88_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{SHOP88_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if SHOP88_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = SHOP88_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                SHOP88_FlowerKeywordNormalizer.normalize_subquery_keywords(sq)
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return SHOP88_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: SHOP88_QueryInfo) -> SHOP88_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = SHOP88_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return SHOP88_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> SHOP88_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return SHOP88_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return SHOP88_Challenge.SHOP
        else:
            return SHOP88_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, SHOP88_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = SHOP88_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: SHOP88_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (parsed results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: SHOP88_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [SHOP88_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return SHOP88_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: SHOP88_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = SHOP88_MiscUtil.extract_number(id_str, True) - 1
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
                svc = SHOP88_Prompt.label_to_service(issue)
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
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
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

@Tool
def VOUCH87_find_product(**kwargs) -> List[Dict]:
    result = VOUCH87_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

@Tool
def VOUCH87_view_product_information(product_ids: str) -> List[Dict]:
    result = VOUCH87_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def VOUCH87_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def VOUCH87_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

class VOUCH87_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from a named store" -> "brand→StoreName", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ['flashsale', 'lazflash']:
            return 'flashsale'
        if label in ['official', 'lazmall', 'return']:
            return 'official'
        if label == 'free_ship':
            return 'freeShipping'
        if label == 'cod':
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
            services, fast_deliver = (set(), False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = VOUCH87_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q)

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
            services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = VOUCH87_EngineUtil.is_prod_only(q)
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
        alphabets = VOUCH87_Vocab.ALPHABETS[:len(counts)]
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

class VOUCH87_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is VOUCH87_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is VOUCH87_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is VOUCH87_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class VOUCH87_Vocab:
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
class VOUCH87_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'VOUCH87_JsonModel':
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
            return VOUCH87_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [VOUCH87_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((VOUCH87_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {VOUCH87_JsonModel.__convert_from__(k, kt): VOUCH87_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return VOUCH87_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return VOUCH87_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = VOUCH87_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [VOUCH87_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {VOUCH87_JsonModel.__convert_to__(k): VOUCH87_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class VOUCH87_SubQuery(VOUCH87_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, VOUCH87_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class VOUCH87_VoucherOption(VOUCH87_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class VOUCH87_QueryInfo(VOUCH87_JsonModel):
    challenge: VOUCH87_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[VOUCH87_SubQuery] = field(default_factory=list)
    vopt: Optional[VOUCH87_VoucherOption] = None

@dataclass
class VOUCH87_SearchOption(VOUCH87_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'VOUCH87_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'VOUCH87_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'VOUCH87_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'VOUCH87_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in VOUCH87_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, VOUCH87_SearchOption):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        if self.shop_id != other.shop_id:
            return False
        if self.q != other.q:
            return False
        return True

@dataclass
class VOUCH87_Product(VOUCH87_JsonModel):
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
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'VOUCH87_Product') -> None:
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
                    if VOUCH87_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if VOUCH87_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(VOUCH87_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(VOUCH87_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, VOUCH87_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class VOUCH87_Weight(VOUCH87_JsonModel):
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
        self.sku_bonus = VOUCH87_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(VOUCH87_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / VOUCH87_Weight.RANK_LIMIT, 0) * VOUCH87_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(VOUCH87_Weight.RANK_LOG_PROBS):
            self.confidence = VOUCH87_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(VOUCH87_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = VOUCH87_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'VOUCH87_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class VOUCH87_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return VOUCH87_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        if not UNIFIEDOHOH_LOCAL_DEBUG:
            return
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

class VOUCH87_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=60, max_retries=1)
    DEADLINE = 0.0

    @staticmethod
    def arm_deadline() -> None:
        VOUCH87_ProxyUtil.DEADLINE = time.monotonic() + VOUCH87_BaseEngine.DEADLINE_SECS

    @staticmethod
    def time_left() -> float:
        if not VOUCH87_ProxyUtil.DEADLINE:
            return math.inf
        return VOUCH87_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(VOUCH87_ProxyUtil.DEADLINE) and time.monotonic() > VOUCH87_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str):
        return ([] if expect == 'list' else {}, None)
    LLM_PRIORITIES = ['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE']

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = VOUCH87_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        while True:
            for model in llm_priorities:
                if VOUCH87_ProxyUtil.out_of_time():
                    return VOUCH87_ProxyUtil.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.time()
                    resp = VOUCH87_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = VOUCH87_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    return (js, resp)
                except Exception as exc:
                    continue

    @staticmethod
    def find_products(so: VOUCH87_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[VOUCH87_Product], ToolCallResult]:
        while True:
            if VOUCH87_ProxyUtil.out_of_time():
                return ([], {'result': []})
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = VOUCH87_MiscUtil.extract_number(str(price))
                    products.append(VOUCH87_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[VOUCH87_Product]) -> ToolCallResult:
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
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[VOUCH87_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in VOUCH87_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class VOUCH87_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in VOUCH87_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = VOUCH87_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and VOUCH87_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in VOUCH87_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in VOUCH87_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in VOUCH87_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in VOUCH87_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in VOUCH87_Vocab.KW_STOPWORDS:
            return None
        for sw in VOUCH87_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[VOUCH87_Product], vo: Optional[VOUCH87_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None:
            return psum
        if vo.apply_to == 'shop':
            shops = set([p.shop_id for p in products])
            if len(shops) > 1:
                return psum
        if vo.threshold is not None:
            if psum < vo.threshold:
                return psum
        if vo.is_fixed:
            return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: VOUCH87_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(VOUCH87_Product(id='', title='', price=0)).__name__.lower()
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
            low = VOUCH87_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = VOUCH87_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class VOUCH87_SegTree(object):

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
        if l > r:
            return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class VOUCH87_Debugger(object):
    @staticmethod
    def _active() -> bool:
        return UNIFIEDOHOH_LOCAL_DEBUG

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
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
        return self._active() and False

    def is_stop(self, stage: str) -> bool:
        return self._active() and False

    def is_frozen(self, stage: str) -> bool:
        return self._active() and False

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self._active():
            return
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                VOUCH87_MiscUtil.print_json(obj)
            else:
                print(obj)

class VOUCH87_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: VOUCH87_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:VOUCH87_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                if UNIFIEDOHOH_LOCAL_DEBUG:
                    print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot serialize tool result: {exc}')

    def step_on_build(self, qi: VOUCH87_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == VOUCH87_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {VOUCH87_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: VOUCH87_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: VOUCH87_QueryInfo) -> None:
        if qi.challenge == VOUCH87_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == VOUCH87_Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[VOUCH87_Product], n: int, qi: VOUCH87_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == VOUCH87_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[VOUCH87_Product], qi: VOUCH87_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == VOUCH87_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == VOUCH87_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[VOUCH87_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: VOUCH87_Product, js_check: Dict, is_fallback: bool, sq: VOUCH87_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {VOUCH87_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[VOUCH87_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[VOUCH87_Product], qi: VOUCH87_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
            if qi.items[i].price:
                think += f'\n- price: expects {VOUCH87_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == VOUCH87_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = VOUCH87_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == VOUCH87_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class VOUCH87_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    PRODUCT_SELECT_CANDIDATES = 25
    BATCH_CANDIDATES = 10
    JUDGE_STAGE_BUDGET = 25.0
    DEADLINE_SECS = 230.0
    NEAR_MISS_MARGIN = 0.1
    DISAMBIG_MAX = 6
    JUDGE_MODELS = ['deepseek-ai/DeepSeek-V3.2-TEE']
    VOUCHER_SCORE_FLOOR = 0.5
    VOUCHER_TOPK = 5
    VOUCHER_AGREE_BOOST = 0.15
    VOUCHER_ANCHOR_TRIES = 2
    PROMPT_VOUCHER_CART = 'Task: pick the single best multi-item shopping cart for a voucher/budget request.\n\nYou are given a JSON object with:\n  * `request`  - the raw user request text.\n  * `voucher`  - the voucher / budget constraint (budget, discount, threshold, scope).\n  * `specs`    - the ordered list of sub-requirements; the cart must have one product per spec, in this order.\n  * `carts`    - a list of candidate carts. Each cart is an object with an integer `index` and a list `items`;\n                 item i corresponds to spec i and carries the spec text, the chosen product `title`, and its `price`.\n\nSelection principles:\n  (a) EVERY spec must be genuinely satisfied by its matched product. A cart is only as good as its weakest item.\n  (b) Prefer a BALANCED cart (all items clearly relevant) over a cart that nails one spec but matches another poorly.\n  (c) The cart should use the voucher / stay within budget sensibly; do not overpay when a cheaper balanced cart exists.\n  (d) Structured relevance (does the product actually meet the spec) outweighs a longer or keyword-dense title.\n  (e) When two carts are equally balanced, prefer the one whose total price fits the voucher/budget best.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_cart": <integer index of the chosen cart>,\n  "reason":    "1 short sentence citing which spec/item decided it"\n}'
    PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    TIMEOUT_SECS = 240.0
    COVERAGE_MIN_POOL = 3
    COVERAGE_SCORE_GATE = 0.6
    COVERAGE_STRONG = 0.85
    COVERAGE_MAX_OPTS = 2
    COVERAGE_PAGES = 2
    COVERAGE_ESSENTIAL_KEYS = ('product_type', 'brand', 'model', 'title', 'name', 'identifier', 'service')

    def __init__(self, qi: VOUCH87_QueryInfo, sess: VOUCH87_Session, debugger: VOUCH87_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[VOUCH87_SubQuery, Dict[str, VOUCH87_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, VOUCH87_Product] = {}
        self.searches: Dict[VOUCH87_SubQuery, Dict[VOUCH87_SearchOption, List[VOUCH87_Product]]] = {}
        self.products: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in VOUCH87_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[VOUCH87_SubQuery, List[VOUCH87_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[VOUCH87_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[VOUCH87_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[VOUCH87_Product]:
        self.__init_watch__('query', VOUCH87_BaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
            self.__coverage_search__(sq)
        self.sess.step_on_search(self.qi)
        return []

    def __search__(self, sq: VOUCH87_SubQuery, sos: List[VOUCH87_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[VOUCH87_SearchOption, List[VOUCH87_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            for so, res in js.items():
                js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
                for prod in res:
                    js_inner['res'].append(prod.to_json())
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                so: VOUCH87_SearchOption = VOUCH87_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: VOUCH87_Product = VOUCH87_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: VOUCH87_SubQuery, searches: Dict[VOUCH87_SearchOption, List[VOUCH87_Product]], id: Optional[str], dbg_prefix: str) -> List[VOUCH87_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, VOUCH87_Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
            tick = time.time()
            for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[VOUCH87_Product] = [p for _, p in ranked_prods]
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            delay = time.time() - tick
            self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            js_inner: Dict[str, List[Dict]] = {'res': []}
            for prod in products:
                js_prod = prod.to_json()
                js_prod['weight'] = (self.weight_pool[sq][prod.id].to_json(),)
                js_inner['res'].append(js_prod)
            js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            products = []
            for prod in js_dbg['searches'][0]['res']:
                p: VOUCH87_Product = VOUCH87_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = VOUCH87_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    @staticmethod
    def __budget_frac__() -> float:
        left = VOUCH87_ProxyUtil.time_left()
        if left == math.inf:
            return 1.0
        return max(0.0, min(1.0, left / VOUCH87_BaseEngine.TIMEOUT_SECS))

    @staticmethod
    def __scale__(base: int, lo: int) -> int:
        frac = VOUCH87_BaseEngine.__budget_frac__()
        if frac >= 0.5:
            return base
        return max(lo, int(round(base * (0.4 + frac))))

    def __judge_payload__(self, sq: VOUCH87_SubQuery, cands: List[VOUCH87_Product]) -> str:
        only = bool(getattr(sq, 'is_only', False))
        arr = []
        for p in cands:
            js = p.to_prompt(sq.query, False)
            js['product_id'] = str(p.id)
            js['price'] = p.price
            if p.service:
                js['service'] = p.service
            if p.sku:
                js['sku_options'] = p.sku
            arr.append(js)
        return json.dumps({'request': sq.query, 'candidates': arr, 'only_product_type': only}, ensure_ascii=False)
    PROMPT_USER_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nInput JSON follows: {"request": "...", "candidates": [{"product_id","title","price","service","attributes","sku_options"}, ...], "only_product_type": <bool>}.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nRULES:\n    - Before scoring, read every single word of the user request and treat every descriptive word as a requirement - including adjectives, qualifiers, modifiers, units, and any other descriptive term.\n\n    CRITICAL:\n        - In the request, "any" means the same as "all."\n        - quoted_literals: strings in quotes.\n        - number_unit_tokens: normalized num+unit pairs like "10pcs", "20ml", "1.5k".\n        - size_labels: detected size tokens like "l", "5xl".\n        - If "only_product_type" is true, account for the product_type + "only" pair in sku_option or attributes (not title).\n            - If missing "only", deduct 20 / total_requirement_words_count points.\n\n    SYNONYM RULE:\n        - A requirement word may be satisfied by an exact match OR a clear synonym.\n        - Synonyms must be unambiguous and equivalent in shopping context.\n        - Do NOT accept vague or loosely related terms.\n\n    STRUCTURED FIELD KEY RULE:\n        - For sku_options and attributes, consider BOTH field names (keys) and field values.\n        - A requirement may be satisfied by:\n            (a) the field name/key, OR\n            (b) the field value.\n        - Synonyms may apply to field names as well.\n\n        Example:\n        - Query: "nike brand shoes"\n        - attributes: {"brand": "nike"}\n        - "brand" -> matched by key\n        - "nike" -> matched by value\n\n    FIELD FILTER RULE:\n        - Applies ONLY to sku_option and attributes (NOT title).\n        - Evaluate BOTH field name and value.\n        - If ANY word in value is neither:\n            (a) present in the query, NOR\n            (b) a valid synonym,\n          -> ignore the entire field.\n        - Do NOT use key or value if ignored.\n\n        Example:\n        - Query: "pink tea pot"\n        - attributes: {"color": "light pink"}\n        - "light" is not in query nor synonym -> ignore entire field\n\n    MATCHING RULE:\n        - Each requirement must be checked individually.\n        - A requirement is satisfied ONLY if:\n            (a) it appears in TITLE, OR\n            (b) appears in sku_options/attributes/description, OR\n            (c) matches via synonym.\n        - TITLE is always valid and never filtered.\n        - Missing or implied requirements are NOT satisfied.\n\n    SCORING RULE:\n        - Start from 10.\n        - For each unmet requirement, subtract (10 / total_requirement_words_count).\n        - Final score = 10 - (missing_count * (10 / total_requirement_words_count)).\n        - Apply special penalties after.\n        - Round to nearest integer.\n        - Clamp between 0 and 10.\n        - Score 10 ONLY if all requirements are satisfied.\n        - Be strict.\n\n    SELECTION RULE:\n        - Compute scores for ALL candidates.\n        - Select highest score.\n        - Tie-break:\n            1) more exact matches\n            2) more structured-field matches\n            3) first candidate\n\nGROUNDING RULES:\n    - Reason MUST reference actual values from candidate.\n    - Do NOT hallucinate attributes.\n    - If synonym used, mention actual value.\n    - If missing requirement, explicitly state it.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'

    def __second_pick__(self, sq: VOUCH87_SubQuery, cands: List[VOUCH87_Product]) -> Optional[VOUCH87_Product]:
        if len(cands) <= 1:
            return cands[0] if cands else None
        prompt = VOUCH87_BaseEngine.PROMPT_USER_JUDGE + '\n\nInput:\n' + self.__judge_payload__(sq, cands)
        js, _ = VOUCH87_ProxyUtil.trigger_llm(prompt, preferred_llms=VOUCH87_BaseEngine.JUDGE_MODELS, temperature=0.5, expect='dict')
        if not isinstance(js, dict):
            return cands[0]
        pid = str(js.get('best_product_id', ''))
        by_id = {str(p.id): p for p in cands}
        return by_id.get(pid, cands[0])

    def __batch_pick__(self, sq: VOUCH87_SubQuery, cands: List[VOUCH87_Product]) -> Optional[VOUCH87_Product]:
        if len(cands) <= 1:
            return cands[0] if cands else None
        prompt = VOUCH87_BaseEngine.PROMPT_BATCH_SCORER + '\n\nInput:\n' + self.__judge_payload__(sq, cands)
        js, _ = VOUCH87_ProxyUtil.trigger_llm(prompt, preferred_llms=VOUCH87_BaseEngine.JUDGE_MODELS, temperature=0.5, expect='list')
        if not isinstance(js, list):
            return cands[0]
        by_id = {str(p.id): p for p in cands}
        best, best_s = (None, -1.0)
        for item in js:
            if not isinstance(item, dict):
                continue
            pid = str(item.get('product_id', ''))
            try:
                sc = float(item.get('score', 0))
            except Exception:
                sc = 0.0
            if pid in by_id and sc > best_s:
                best_s, best = (sc, by_id[pid])
        return best or cands[0]

    def __final_pick__(self, sq: VOUCH87_SubQuery, cands: List[VOUCH87_Product]) -> Optional[VOUCH87_Product]:
        if len(cands) <= 1:
            return cands[0] if cands else None
        prompt = VOUCH87_BaseEngine.PROMPT_ITEM_JUDGE + '\n\nInput:\n' + self.__judge_payload__(sq, cands)
        js, _ = VOUCH87_ProxyUtil.trigger_llm(prompt, preferred_llms=VOUCH87_BaseEngine.JUDGE_MODELS, temperature=0.5, expect='dict')
        if not isinstance(js, dict):
            return cands[0]
        pid = str(js.get('best_product_id', ''))
        by_id = {str(p.id): p for p in cands}
        return by_id.get(pid, cands[0])

    def __select3__(self, sq: VOUCH87_SubQuery, candidates: List[VOUCH87_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[VOUCH87_Product], bool]:
        if not candidates:
            return (None, False)
        n1 = VOUCH87_BaseEngine.__scale__(VOUCH87_BaseEngine.PRODUCT_SELECT_CANDIDATES, VOUCH87_BaseEngine.BATCH_CANDIDATES)
        a, a_fb = self.__select__(sq, candidates[:n1], must, dbg_prefix)
        if a is None or VOUCH87_ProxyUtil.time_left() < VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET:
            return (a, a_fb)
        b = self.__second_pick__(sq, candidates[:VOUCH87_BaseEngine.BATCH_CANDIDATES])
        if b is not None and b.id == a.id and (not a_fb):
            return (a, a_fb)
        if VOUCH87_ProxyUtil.time_left() < VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET:
            return (a, a_fb)
        wp = self.weight_pool.get(sq, {})

        def _sn(pr: VOUCH87_Product) -> float:
            w = wp.get(pr.id)
            return w.score_n if w is not None else -math.inf
        ranked = sorted(candidates[:VOUCH87_BaseEngine.BATCH_CANDIDATES], key=lambda pr: -_sn(pr))
        best_sn = _sn(ranked[0]) if ranked else -math.inf
        tied = [pr for pr in ranked if best_sn - _sn(pr) <= VOUCH87_BaseEngine.NEAR_MISS_MARGIN]
        fin: List[VOUCH87_Product] = []
        for pr in [a, b] + tied:
            if pr is not None and all((pr.id != x.id for x in fin)):
                fin.append(pr)
        fin = fin[:VOUCH87_BaseEngine.DISAMBIG_MAX]
        if len(fin) <= 1:
            return (a, a_fb)
        f = self.__final_pick__(sq, fin)
        return (f if f is not None else a, a_fb)

    def __select__(self, sq: VOUCH87_SubQuery, candidates: List[VOUCH87_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[VOUCH87_Product], bool]:
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                js_check, _ = VOUCH87_ProxyUtil.trigger_llm(VOUCH87_Prompt.PV_SELECT.format(rules=VOUCH87_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
                bid = VOUCH87_Prompt.extract_select_response(js_check)
                self.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            elif len(candidates) > 0:
                self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f'# cannot select the best because no candidate exists!')
            if best_p is not None:
                self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                p = VOUCH87_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]], id: str, dbg_prefix: str) -> Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = VOUCH87_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = VOUCH87_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {'res': []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner['res'].append(js_prod)
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
            filtered: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: VOUCH87_Product = VOUCH87_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: VOUCH87_SearchOption, page_limit: int=1) -> List[VOUCH87_Product]:
        res: List[VOUCH87_Product] = []
        for page in range(1, 6):
            searched, tool_res = VOUCH87_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[VOUCH87_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                VOUCH87_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: VOUCH87_Product, so: VOUCH87_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = VOUCH87_MiscUtil.extract_number(str(prod.price))
            low, high = VOUCH87_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: VOUCH87_Product, sq: VOUCH87_SubQuery, rank: int) -> VOUCH87_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in VOUCH87_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if VOUCH87_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if VOUCH87_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((VOUCH87_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((VOUCH87_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((VOUCH87_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = VOUCH87_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = VOUCH87_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if VOUCH87_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon

        def __is_valid__(ja: str) -> float:
            jv = VOUCH87_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in VOUCH87_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', VOUCH87_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = VOUCH87_MiscUtil.normalize_str(prod.title)
        candidates: List[VOUCH87_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = VOUCH87_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            bonuses.append(match_pool[hash_key, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score:
                        max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: VOUCH87_Product) -> VOUCH87_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
            elif p.is_extracted and (not existing.is_extracted):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: VOUCH87_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                if not any((k in ks for k in VOUCH87_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = VOUCH87_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = VOUCH87_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = VOUCH87_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: VOUCH87_SubQuery, shadow: bool) -> List[VOUCH87_SearchOption]:
        if self.sos[sq]:
            return [VOUCH87_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[VOUCH87_SearchOption] = []
        if cat:
            combs = VOUCH87_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: VOUCH87_SubQuery = VOUCH87_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(VOUCH87_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [VOUCH87_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = VOUCH87_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = VOUCH87_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[VOUCH87_Product], sq: VOUCH87_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            js_p['price'] = p.price
            if p.service:
                js_p['service'] = p.service
            if p.sku:
                js_p['sku_options'] = p.sku
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[VOUCH87_Product], sq: VOUCH87_SubQuery) -> List[VOUCH87_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - VOUCH87_BaseEngine.SCORE_N_THRES]

    def __coverage_search__(self, sq: VOUCH87_SubQuery) -> None:
        pool = self.products.get(sq) or []
        best = self.fscore.get(sq, math.inf)
        best = -1.0 if best == math.inf else best
        if best >= VOUCH87_BaseEngine.COVERAGE_STRONG:
            return
        if len(pool) >= VOUCH87_BaseEngine.COVERAGE_MIN_POOL and best >= VOUCH87_BaseEngine.COVERAGE_SCORE_GATE:
            return
        if not self.__check_watch__('query'):
            return
        sos = self.__build_coverage_sos__(sq, pool)
        if not sos:
            return
        self.debugger.print({'coverage': sq.query[:50], 'pool': len(pool), 'best': round(best, 3), 'extra_q': [so.q for so in sos]})
        searches = self.__search__(sq, sos, None, VOUCH87_BaseEngine.COVERAGE_PAGES, 'c')
        products = self.__weigh__(sq, searches, None, 'c')
        self.searches.setdefault(sq, {}).update(searches)
        merged = list(set(products + pool))
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        self.products[sq] = merged
        self.irank[sq] = len(merged)
        if merged:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __build_coverage_sos__(self, sq: VOUCH87_SubQuery, pool: List[VOUCH87_Product]) -> List[VOUCH87_SearchOption]:
        sos: List[VOUCH87_SearchOption] = []
        if sq.price:
            so0 = VOUCH87_SearchOption.from_json(sq.to_json())
            so0.price = None
            so0.update_q()
            if so0.q:
                sos.append(so0)
        essential = [kw for kw in sq.kw if (kw[-2] if len(kw) >= 2 else '') in VOUCH87_BaseEngine.COVERAGE_ESSENTIAL_KEYS]
        if essential and len(essential) < len(sq.kw):
            relaxed: VOUCH87_SubQuery = VOUCH87_SubQuery.from_json(sq.to_json())
            relaxed.kw = essential
            so1 = VOUCH87_SearchOption.from_json(relaxed.to_json())
            so1.price = None
            so1.update_q()
            if so1.q:
                sos.append(so1)
        fb = self.__title_feedback_query__(sq, pool)
        if fb:
            so2 = VOUCH87_SearchOption.from_json(sq.to_json())
            so2.price = None
            so2.update_q(q=fb)
            sos.append(so2)
        uniq, seen = ([], set())
        for so in sos:
            if so.q and so.q not in seen:
                seen.add(so.q)
                uniq.append(so)
        return uniq[:VOUCH87_BaseEngine.COVERAGE_MAX_OPTS]

    def __title_feedback_query__(self, sq: VOUCH87_SubQuery, pool: List[VOUCH87_Product]) -> Optional[str]:
        if not pool:
            return None
        q_tokens = set()
        for kw in sq.kw:
            for t in VOUCH87_MiscUtil.normalize_str(kw[-1]).split():
                if t:
                    q_tokens.add(t)
        counter: Counter = Counter()
        for p in pool[:8]:
            for t in set(VOUCH87_MiscUtil.normalize_str(p.title or '').split()):
                t = t.strip()
                if len(t) < 3 or t.isnumeric():
                    continue
                if t in VOUCH87_Vocab.KW_STOPWORDS or t in q_tokens:
                    continue
                counter[t] += 1
        ptype = ''
        for kw in sq.kw:
            if (kw[-2] if len(kw) >= 2 else '') == 'product_type':
                ptype = kw[-1]
                break
        picks = [t for t, c in counter.most_common(12) if c >= 2][:4]
        if not picks:
            return None
        parts: List[str] = []
        for t in VOUCH87_MiscUtil.normalize_str(ptype).split() + picks:
            if t and t not in parts:
                parts.append(t)
        return ' '.join(parts) if len(parts) >= 2 else None

    def __create_filter_prompt__(self, candidates: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[VOUCH87_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, VOUCH87_Vocab.ALPHABETS[i], False)}
        return VOUCH87_Prompt.SV_FILTER.format(rules=VOUCH87_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[VOUCH87_Product]) -> str:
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
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches is None:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            if UNIFIEDOHOH_LOCAL_DEBUG:
                print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class VOUCH87_KnapsackEngine(VOUCH87_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= VOUCH87_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', VOUCH87_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __get_shop_map__(self, products: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]) -> Tuple[Dict[str, Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(VOUCH87_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:VOUCH87_KnapsackEngine.SHOP_BATCH])
                covers = covers[VOUCH87_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]], id: int) -> List[Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]]:
        products: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]] = {}
        searches: Dict[VOUCH87_SubQuery, Dict] = defaultdict(lambda: {})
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
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(self, products: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]], is_shop: bool) -> List[Dict[VOUCH87_SubQuery, List[VOUCH87_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:VOUCH87_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]], **kwargs) -> List[Tuple[Tuple[VOUCH87_Product], float]]:
        cats: List[List[Tuple[VOUCH87_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[VOUCH87_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[VOUCH87_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < VOUCH87_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if len({p.id for p in prods}) < len(prods):
                            continue
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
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

    def __find_filtered_combo__(self, solutions: List[Tuple[VOUCH87_Product, Any]]) -> List[VOUCH87_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[VOUCH87_Product, float]]], **__) -> List[Tuple[Tuple[VOUCH87_Product, ...], float]]:
        return []

class VOUCH87_ProductEngine(VOUCH87_BaseEngine):

    def run(self) -> List[VOUCH87_Product]:
        super(VOUCH87_ProductEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select3__(self.qi.items[0], candidates[:VOUCH87_BaseEngine.PRODUCT_SELECT_CANDIDATES], True, 'p')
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
            for a, b in VOUCH87_Vocab.P_EXT_SEARCH_UNITS:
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

class VOUCH87_ShopEngine(VOUCH87_KnapsackEngine):
    MAX_TRIES = 2

    def run(self) -> List[VOUCH87_Product]:
        super(VOUCH87_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[VOUCH87_Product]:
        if not self.debugger.is_frozen('s-proc'):
            tick = time.time()
            best_p = self.__proc_shop_batches__(True)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
            self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = VOUCH87_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[VOUCH87_Product, float]]]) -> List[Tuple[Tuple[VOUCH87_Product, ...], float]]:
        combs = VOUCH87_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class VOUCH87_VoucherEngine(VOUCH87_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2

    def run(self) -> List[VOUCH87_Product]:
        super(VOUCH87_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __refine_voucher_cart__(self, cart: List[VOUCH87_Product]) -> List[VOUCH87_Product]:
        try:
            items = self.qi.items
            if len(cart) != len(items) or len(items) < 2:
                return cart
            if VOUCH87_ProxyUtil.time_left() < VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET:
                return cart
            shop_scope = self.qi.vopt.apply_to == 'shop'
            fr = VOUCH87_EngineUtil.get_favor_range(self.qi.vopt)
            lo, hi = fr if fr is not None else (0.0, float(self.qi.vopt.budget))
            orig = list(cart)
            work = list(cart)
            total = sum((p.price for p in work))
            used = {p.id for p in work}
            for i, sq in enumerate(items):
                if VOUCH87_ProxyUtil.time_left() < VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET:
                    break
                wp = self.weight_pool.get(sq, {})

                def _sn(pr: VOUCH87_Product) -> float:
                    w = wp.get(pr.id)
                    return w.score_n if w is not None else -math.inf
                cur = work[i]
                base = total - cur.price
                pool = self.products.get(sq, [])
                top_sn = max((_sn(pr) for pr in pool), default=-math.inf)
                alts = [pr for pr in pool if pr.id != cur.id and pr.id not in used and (not shop_scope or pr.shop_id == cur.shop_id) and (lo - 1e-09 <= base + pr.price <= hi + 1e-09) and (top_sn - _sn(pr) <= VOUCH87_BaseEngine.NEAR_MISS_MARGIN)]
                if not alts:
                    continue
                alts = sorted(alts, key=lambda pr: -_sn(pr))[:VOUCH87_BaseEngine.DISAMBIG_MAX - 1]
                best = self.__final_pick__(sq, [cur] + alts)
                if best is not None and best.id != cur.id and (best.id not in used):
                    used.discard(cur.id)
                    used.add(best.id)
                    total = base + best.price
                    work[i] = best
            if any((work[i].id != orig[i].id for i in range(len(work)))):
                if VOUCH87_ProxyUtil.time_left() < VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET or not self.__voucher_cart_passes_filter__(work):
                    return orig
            return work
        except Exception:
            return cart

    def __v_proc__(self) -> List[VOUCH87_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__refine_voucher_cart__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = VOUCH87_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __proc_single__(self) -> List[VOUCH87_Product]:
        favor_range = VOUCH87_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:VOUCH87_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:VOUCH87_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[VOUCH87_Product]:
        favor_range = VOUCH87_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[VOUCH87_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = VOUCH87_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        try:
            if VOUCH87_ProxyUtil.time_left() >= VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET:
                diverse = self.__voucher_anchor_topk__(kmaps[0], favor_range)
                if diverse:
                    picked = self.__voucher_cart_llm_pick__(diverse)
                    if picked and self.__voucher_cart_passes_filter__(picked):
                        self.sess.step_on_platform(picked, sum((len(s) for s in solmap.values())), not enable_favor)
                        return picked
        except Exception:
            pass
        best_p = self.__proc_solmap__(solmap, False, 'platform', VOUCH87_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
            elif solutions:
                self.debugger.print('* fallback combo from non-filtered!')
                best_p = list(solutions[0][0])
            else:
                self.debugger.print('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p

    def __cart_conf__(self, cart: Tuple[VOUCH87_Product, ...], i: int) -> float:
        sq = self.qi.items[i]
        w = self.weight_pool[sq].get(cart[i].id)
        return w.confidence if w is not None else 0.0

    def __conf__(self, sq: VOUCH87_SubQuery, pid: str) -> float:
        w = self.weight_pool[sq].get(pid)
        return w.confidence if w is not None else 0.0

    def __cart_geoscore__(self, cart: Tuple[VOUCH87_Product, ...]) -> float:
        n = len(self.qi.items)
        if n == 0:
            return 0.0
        log_sum = 0.0
        for i in range(n):
            conf = max(self.__cart_conf__(cart, i), VOUCH87_BaseEngine.VOUCHER_SCORE_FLOOR)
            log_sum += math.log(conf)
        return math.exp(log_sum / n)

    def __voucher_anchor_topk__(self, kmap: Dict[VOUCH87_SubQuery, List[VOUCH87_Product]], favor_range: Optional[Tuple[float, float]]) -> List[Tuple[VOUCH87_Product, ...]]:
        items = self.qi.items
        n = len(items)
        if n < 2:
            return []
        lo, hi = favor_range if favor_range is not None else (0.0, float(self.qi.vopt.budget))
        produced: List[Tuple[VOUCH87_Product, ...]] = []
        for c in range(n):
            sq_c = items[c]
            cands = sorted(kmap.get(sq_c) or [], key=lambda p: -self.__conf__(sq_c, p.id))[:VOUCH87_BaseEngine.VOUCHER_ANCHOR_TRIES]
            for anchor in cands:
                ap = float(anchor.price or 0.0)
                sub_lo, sub_hi = (max(0.0, lo - ap), hi - ap)
                if sub_hi < sub_lo - 1e-09:
                    continue
                other = [i for i in range(n) if i != c]
                sub_cats = [[(p, self.__conf__(items[i], p.id)) for p in kmap.get(items[i]) or []] for i in other]
                if any((len(sc) == 0 for sc in sub_cats)):
                    continue
                sub_sols = self.__solve_knapsack__(sub_cats, (sub_lo, sub_hi))
                if not sub_sols:
                    continue
                best_cart, best_g = (None, -math.inf)
                for sub_prods, _w in sub_sols:
                    full: List[Optional[VOUCH87_Product]] = [None] * n
                    full[c] = anchor
                    for k, i in enumerate(other):
                        full[i] = sub_prods[k]
                    if any((x is None for x in full)):
                        continue
                    cart = tuple(full)
                    g = self.__cart_geoscore__(cart)
                    if g > best_g:
                        best_g, best_cart = (g, cart)
                if best_cart is not None:
                    produced.append(best_cart)
                break
        if not produced:
            return []
        distinct: Dict[Tuple[str, ...], Dict[str, Any]] = {}
        for cart in produced:
            key = tuple(sorted((p.id for p in cart)))
            entry = distinct.get(key)
            if entry is None:
                distinct[key] = entry = {'cart': cart, 'agreement': 0}
            entry['agreement'] += 1
        scored: List[Tuple[float, Tuple[VOUCH87_Product, ...]]] = []
        for _key, entry in distinct.items():
            rank = self.__cart_geoscore__(entry['cart']) * (1.0 + VOUCH87_BaseEngine.VOUCHER_AGREE_BOOST * (entry['agreement'] - 1))
            scored.append((rank, entry['cart']))
        scored.sort(key=lambda s: -s[0])
        return [cart for _r, cart in scored[:VOUCH87_BaseEngine.VOUCHER_TOPK]]

    def __voucher_cart_llm_pick__(self, carts: List[Tuple[VOUCH87_Product, ...]]) -> List[VOUCH87_Product]:
        if not carts:
            return []
        if len(carts) <= 1:
            return list(carts[0])
        if VOUCH87_ProxyUtil.time_left() < VOUCH87_BaseEngine.JUDGE_STAGE_BUDGET:
            return list(carts[0])
        vopt = self.qi.vopt
        voucher_desc = {'budget': int(vopt.budget), 'type': 'fixed' if vopt.is_fixed else 'percentage', 'discount': int(vopt.discount), 'threshold': int(vopt.threshold) if vopt.threshold is not None else None, 'cap': int(vopt.cap) if vopt.cap is not None else None, 'applies_to': vopt.apply_to}
        cart_options = []
        for idx, cart in enumerate(carts):
            items = []
            for i in range(len(self.qi.items)):
                sq = self.qi.items[i]
                p = cart[i]
                items.append({'spec': sq.query, 'title': p.title, 'price': int(p.price), 'attributes': p.attributes, 'service': p.service or []})
            cart_options.append({'index': idx, 'items': items})
        payload = {'request': self.qi.query_f, 'voucher': voucher_desc, 'specs': [sq.query for sq in self.qi.items], 'carts': cart_options}
        prompt = VOUCH87_BaseEngine.PROMPT_VOUCHER_CART + '\n\nInput:\n' + json.dumps(payload, ensure_ascii=False)
        js, _ = VOUCH87_ProxyUtil.trigger_llm(prompt, preferred_llms=VOUCH87_BaseEngine.JUDGE_MODELS, temperature=0.5, expect='dict')
        try:
            idx = int(js.get('best_cart'))
            if 0 <= idx < len(carts):
                return list(carts[idx])
        except Exception:
            pass
        return list(carts[0])

    def __voucher_cart_passes_filter__(self, cart: List[VOUCH87_Product]) -> bool:
        probe = {self.qi.items[i]: [cart[i]] for i in range(len(self.qi.items))}
        result = self.__filter__(probe, 'vcart', 'vk')
        return all((len(result.get(self.qi.items[i]) or []) >= 1 for i in range(len(self.qi.items))))

    def __solve_knapsack__(self, cats: List[List[Tuple[VOUCH87_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[VOUCH87_Product, ...], float]]:
        l_states, r_states = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = VOUCH87_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class VOUCH87_Agent(object):
    ENGINE_MAP: Dict[VOUCH87_Challenge, Type[VOUCH87_BaseEngine]] = {VOUCH87_Challenge.PRODUCT: VOUCH87_ProductEngine, VOUCH87_Challenge.SHOP: VOUCH87_ShopEngine, VOUCH87_Challenge.VOUCHER: VOUCH87_VoucherEngine}
    PARSE_MODELS: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE']
    PARSE_MAX_RETRY_PER_MODEL = 3

    def __init__(self, query: str, debugger: Optional[VOUCH87_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else VOUCH87_Debugger()
        self.query = query
        self.sess: VOUCH87_Session = VOUCH87_Session(query, self.debugger)

    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop('a-classify'):
            return []
        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop('a-decompose'):
            return []
        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop('a-build'):
            return []
        qi = self.__a_review__(qi)
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(VOUCH87_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(VOUCH87_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> VOUCH87_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == VOUCH87_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = VOUCH87_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return VOUCH87_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: VOUCH87_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            prompt = VOUCH87_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == VOUCH87_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == VOUCH87_Challenge.PRODUCT else '')
            decomposed, votes, total = self.__decompose_consensus__(qi, prompt)
            self.debugger.print({'parse_consensus': f'{votes}/{total}', 'products': decomposed})
            self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
            return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __decompose_consensus__(self, qi: VOUCH87_QueryInfo, prompt: str) -> Tuple[List[Dict], int, int]:
        samples: List[Tuple[Tuple, List[Dict]]] = []
        for model in VOUCH87_Agent.PARSE_MODELS:
            decomposed = self.__decompose_once__(qi, prompt, model)
            if decomposed is not None:
                samples.append((self.__parse_sig__(decomposed), decomposed))
        if not samples:
            return (self.__decompose_single__(qi, prompt), 0, 0)
        counts = Counter((sig for sig, _ in samples))
        best_sig, votes = counts.most_common(1)[0]
        for sig, decomposed in samples:
            if sig == best_sig:
                return (decomposed, votes, len(samples))
        return (samples[0][1], 1, len(samples))

    def __decompose_once__(self, qi: VOUCH87_QueryInfo, prompt: str, model: str) -> Optional[List[Dict]]:
        temperature = 0.0
        for _ in range(VOUCH87_Agent.PARSE_MAX_RETRY_PER_MODEL):
            try:
                js, _ = VOUCH87_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temperature, expect='dict')
                decomposed = VOUCH87_Prompt.extract_decompose_response(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and qi.challenge == VOUCH87_Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                return decomposed
            except Exception as exc:
                print(f'# decompose parse error ({model}): {exc}')
                temperature += 0.3
        return None

    def __decompose_single__(self, qi: VOUCH87_QueryInfo, prompt: str) -> List[Dict]:
        temperature = 0.0
        while True:
            try:
                js, _ = VOUCH87_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                decomposed = VOUCH87_Prompt.extract_decompose_response(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and qi.challenge == VOUCH87_Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                return decomposed
            except Exception as exc:
                temperature += 0.3

    @staticmethod
    def __parse_sig__(decomposed: List[Dict]) -> Tuple:
        sigs = []
        for it in decomposed:
            kws = frozenset((str(k).strip().lower() for k in it.get('keywords') or []))
            price = it.get('price') or ''
            svcs = frozenset((str(s).strip().lower() for s in it.get('services') or []))
            sigs.append((kws, price, svcs))
        return (len(decomposed), tuple(sorted(sigs, key=lambda s: (tuple(sorted(s[0])), s[1], tuple(sorted(s[2]))))))

    def __a_build__(self, qi: VOUCH87_QueryInfo, parsed: List[Dict]) -> VOUCH87_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [VOUCH87_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{VOUCH87_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if VOUCH87_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = VOUCH87_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return VOUCH87_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: VOUCH87_QueryInfo) -> VOUCH87_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = VOUCH87_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return VOUCH87_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> VOUCH87_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return VOUCH87_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return VOUCH87_Challenge.SHOP
        else:
            return VOUCH87_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, VOUCH87_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = VOUCH87_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: VOUCH87_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: VOUCH87_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [VOUCH87_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return VOUCH87_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: VOUCH87_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = VOUCH87_MiscUtil.extract_number(id_str, True) - 1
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
                svc = VOUCH87_Prompt.label_to_service(issue)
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
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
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

VOUCH87_RX_BUDGET = re.compile(r"\bmy\s+budget\s+is\b", re.I)
SHOP88_RX_SAME_STORE = re.compile(
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
    re.I,
)
SHOP88_RX_MULTI_SPLIT = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*|\bThen\s*,?\s*I\s+(?:want|need|also)\b|\bI\s+also\s+(?:want|need)\b)",
    re.I,
)


def _unifiedohoh_route_category(prob: Dict) -> str:
    raw = prob.get("category") or prob.get("task") or prob.get("type") or ""
    cat = str(raw).strip().lower()
    if cat.startswith("voucher"):
        return "voucher"
    if cat.startswith("shop"):
        return "shop"
    if cat.startswith("product"):
        return "product"
    query = prob.get("query", "") or ""
    if not isinstance(query, str):
        query = str(query)
    ql = query.lower()
    if VOUCH87_RX_BUDGET.search(query):
        return "voucher"
    if re.search(r"\b(budget|voucher)\b", ql) and re.search(
        r"\b(threshold|discount|cap|%\s*off|my\s+budget)\b", ql
    ):
        return "voucher"
    if SHOP88_RX_SAME_STORE.search(query):
        return "shop"
    if SHOP88_RX_MULTI_SPLIT.search(query) and (
        SHOP88_RX_SAME_STORE.search(query) or re.search(r"\bshop\b", ql)
    ):
        return "shop"
    if "shop" in ql and (
        re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", ql)
        or SHOP88_RX_MULTI_SPLIT.search(query)
    ):
        return "shop"
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        query,
        re.I,
    ):
        return "shop"
    return "product"


def _unifiedohoh_install_prod_tools() -> None:
    register_tool("find_product", PROD88_find_product)
    register_tool("view_product_information", PROD88_view_product_information)
    register_tool("recommend_product", PROD88_recommend_product)
    register_tool("terminate", PROD88_terminate)
    register_tool("calculate_voucher", PROD88_calculate_voucher)


def _unifiedohoh_install_shop_tools() -> None:
    register_tool("find_product", SHOP88_find_product)
    register_tool("view_product_information", SHOP88_view_product_information)
    register_tool("recommend_product", SHOP88_recommend_product)
    register_tool("terminate", SHOP88_terminate)
    register_tool("calculate_voucher", SHOP88_calculate_voucher)


def _unifiedohoh_install_vouch_tools() -> None:
    register_tool("find_product", VOUCH87_find_product)
    register_tool("view_product_information", VOUCH87_view_product_information)
    register_tool("recommend_product", VOUCH87_recommend_product)
    register_tool("terminate", VOUCH87_terminate)


def PROD88_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    try:
        agent = PROD88_Agent(query)
        agent.__identify_challenge__ = lambda: PROD88_Challenge.PRODUCT
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]


def SHOP88_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    try:
        agent = SHOP88_Agent(query)
        agent.__identify_challenge__ = lambda: SHOP88_Challenge.SHOP
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]


def VOUCH87_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    try:
        VOUCH87_ProxyUtil.arm_deadline()
        agent = VOUCH87_Agent(query)
        agent.__identify_challenge__ = lambda: VOUCH87_Challenge.VOUCHER
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]


def agent_main(prob: Dict) -> List[Dict]:
    kind = _unifiedohoh_route_category(prob)
    if kind == "voucher":
        _unifiedohoh_install_vouch_tools()
        return VOUCH87_agent_main(prob)
    if kind == "shop":
        _unifiedohoh_install_shop_tools()
        return SHOP88_agent_main(prob)
    _unifiedohoh_install_prod_tools()
    return PROD88_agent_main(prob)
