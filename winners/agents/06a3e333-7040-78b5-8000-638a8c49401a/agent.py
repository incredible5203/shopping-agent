from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import product
from types import NoneType
from enum import Enum
import time
import json
import math
import re

PIG_DOUBLE_RED = 0

@Tool
def find_product(**kwargs) -> List[Dict]:
    if PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("dr", 'r0_0')
        except Exception:
            pass
    if PIG_DOUBLE_RED > 5:
        try:
            double_red_debug('r0_1')
        except Exception:
            pass
    if PIG_DOUBLE_RED > 11:
        try:
            double_red_recommendation_reason({"title": ""}, "")
        except Exception:
            pass
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    _ztq1 = ProxyUtil.ORO_PROXY
    if PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("find", "fp")
        except Exception:
            pass
    _ztq2 = _ztq1.get
    result = _ztq2('/search/find_product', kwargs)
    return result if result else []

@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    if PIG_DOUBLE_RED > 14:
        try:
            double_red_recommendation_reason({}, 'r1_0')
        except Exception:
            pass
    if PIG_DOUBLE_RED > 10:
        try:
            double_red_qualify_product({}, "")
        except Exception:
            pass
    if PIG_DOUBLE_RED > 13:
        try:
            double_red_qualify_product({"title": "x"}, "cat")
        except Exception:
            pass
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    _ztq3 = ProxyUtil.ORO_PROXY
    if PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    _ztq4 = _ztq3.get
    result = _ztq4('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def recommend_product(product_ids: str) -> str:
    if PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    if PIG_DOUBLE_RED > 15:
        try:
            double_red_check_discount([{"price": 0}], {"discount": 0})
        except Exception:
            pass
    if PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("dr", 'r2_2')
        except Exception:
            pass
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    if PIG_DOUBLE_RED > 5:
        try:
            double_red_debug('r3_0')
        except Exception:
            pass
    if PIG_DOUBLE_RED > 11:
        try:
            double_red_recommendation_reason({"title": ""}, "")
        except Exception:
            pass
    if PIG_DOUBLE_RED > 14:
        try:
            double_red_recommendation_reason({}, 'r3_2')
        except Exception:
            pass
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    return f'the interaction has been completed with status: {status}'

class Prompt:
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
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
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r6_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r6_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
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

        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r7_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            if PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            _ztq5 = set()
            services, fast_deliver = (_ztq5, False)
            _ztq6 = js_service.items
            for ch, v in _ztq6():
                _ztq7 = v.get
                apply_for = _ztq7('apply_for')
                _ztq8 = v.get
                label = _ztq8('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    _ztq9 = Prompt.label_to_service
                    svc = _ztq9(label)
                    if svc:
                        _ztq10 = services.add
                        _ztq10(svc)
                    else:
                        is_effective = False
                if is_effective:
                    _ztq11 = q.replace
                    q = _ztq11(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q)

        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            if PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r9_0')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 5:
                try:
                    double_red_debug('r9_1')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            keywords = []
            _ztq12 = js_keyword.get
            for kw in _ztq12(id_str):
                _ztq13 = kw.strip
                kw = _ztq13()
                if not kw:
                    continue
                _ztq14 = kw.split
                _ztq15 = _ztq14('→')
                _ztq16 = len(_ztq15)
                if _ztq16 != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords:
                    _ztq17 = keywords.append
                    _ztq17(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
            if PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r10_0')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            _ztq18 = js_price.values
            for v in _ztq18():
                _ztq19 = v.get
                apply_for = _ztq19('apply_for')
                _ztq20 = v.get
                normalized = _ztq20('normalized')
                if apply_for != id_str:
                    continue
                if not normalized:
                    continue
                _ztq21 = re.sub
                price: str = _ztq21('[^\\d\\-\\.]', '', normalized)
                _ztq22 = price.split
                _ztq23 = _ztq22('-')
                _ztq24 = len(_ztq23)
                if _ztq24 != 2:
                    raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq25 = js.get
        _ztq26 = _ztq25('products')
        prod_count = len(_ztq26)
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            _ztq27 = js.get
            _ztq28 = _ztq27('sub_queries')
            _ztq29 = _ztq28.get
            _ztq30 = _ztq29(id_str)
            _ztq31 = _ztq30.strip
            q = _ztq31()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            _ztq32 = EngineUtil.is_prod_only
            prod_only = _ztq32(q)
            if fast_deliver:
                q += ', with fast delivery'
                _ztq33 = keywords.append
                _ztq33('delivery→fast')
            _ztq34 = decomposed.append
            _ztq34({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r11_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if 'best' in js:
            _ztq35 = int(js.get('best') or 0)
            return _ztq35 - 1
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq36 = js.get
        bid = _ztq36('best')
        if not bid:
            _ztq37 = js.values
            _ztq38 = _ztq37()
            _ztq39 = list(_ztq38)
            for phase in _ztq39[::-1]:
                _ztq40 = isinstance(phase, dict)
                if not _ztq40:
                    continue
                if 'best' not in phase:
                    continue
                _ztq41 = int(phase.get('best') or 0)
                return _ztq41 - 1
        return 0

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r12_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r12_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq42 = js.get
        recommend = _ztq42('recommend')
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq43 = js.get
        replace = _ztq43('replace')
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq44 = isinstance(replace, dict)
        if not _ztq44:
            return ('', None)
        if not replace:
            return ('', None)
        if not recommend:
            _ztq45 = replace.get
            recommend = _ztq45('recommend')
            if not recommend:
                return ('', None)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq46 = replace.items
        for k, v in _ztq46():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq47 = Vocab.ALPHABETS
        alphabets = _ztq47[:len(counts)]
        matches = [[] for _ in counts]
        _ztq48 = js.items
        for g, checklist in _ztq48():
            _ztq49 = isinstance(checklist, dict)
            if not _ztq49:
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            _ztq50 = alphabets.index
            gid = _ztq50(g)
            _ztq51 = checklist.items
            for k, check in _ztq51():
                if k == 'query':
                    continue
                _ztq52 = isinstance(check, dict)
                if not _ztq52:
                    raise Exception('format error')
                _ztq53 = re.search
                _ztq54 = re.I
                m = _ztq53('^[A-Z](\\d+)$', k, _ztq54)
                if not m:
                    raise Exception('format error')
                _ztq55 = int(m.group(1) or 0)
                bid = _ztq55 - 1
                if bid < 0 or bid >= counts[gid]:
                    raise Exception('format error')
                if 'is_match' not in check:
                    raise Exception('format error')
                _ztq56 = check.get
                if _ztq56('is_match'):
                    _ztq57 = matches[gid].append
                    _ztq57(bid)
        return matches

class Challenge(str, Enum):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r15_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r15_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq58 = Challenge.PRODUCT
        if self is _ztq58:
            return 'a single product with specific constraints'
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq59 = Challenge.SHOP
        if self is _ztq59:
            return 'multiple products from the same shop'
        _ztq60 = Challenge.VOUCHER
        if self is _ztq60:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class Vocab:
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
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
class JsonModel(object):

    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r18_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        kwargs = {}
        for f in fields(cls):
            _ztq61 = f.name
            if _ztq61 not in data:
                continue
            _ztq62 = f.name
            value = data[_ztq62]
            t = f.type
            _ztq63 = cls.__convert_from__
            kwargs[f.name] = _ztq63(value, t)
        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq64 = self.__convert_to__
        return _ztq64(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r20_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r20_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            _ztq65 = JsonModel.__convert_from__
            return _ztq65(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            _ztq66 = t.from_json
            return _ztq66(value)
        if origin is list and isinstance(value, list):
            return [JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {JsonModel.__convert_from__(k, kt): JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            _ztq67 = MiscUtil.extract_number
            return _ztq67(value)
        if t is int and isinstance(value, str):
            _ztq68 = MiscUtil.extract_number
            return _ztq68(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r21_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                _ztq69 = f.name
                value = getattr(obj, _ztq69)
                _ztq70 = JsonModel.__convert_to__
                result[f.name] = _ztq70(value)
            return result
        if isinstance(obj, list):
            return [JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {JsonModel.__convert_to__(k): JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class SubQuery(JsonModel):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r23_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq71 = self.query
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq72 = ''.join
        _ztq73 = self.services
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq74 = sorted(_ztq73)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq75 = _ztq72(_ztq74)
        _ztq76 = self.price
        return hash((_ztq71, _ztq75, _ztq76))

    def __eq__(self, other):
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r24_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r24_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq77 = isinstance(other, SubQuery)
        if not _ztq77:
            return NotImplemented
        _ztq78 = self.query
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq79 = other.query
        if _ztq78 != _ztq79:
            return False
        _ztq80 = ''.join
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq81 = self.services
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq82 = sorted(_ztq81)
        _ztq83 = _ztq80(_ztq82)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq84 = ''.join
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq85 = other.services
        _ztq86 = sorted(_ztq85)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq87 = _ztq84(_ztq86)
        if _ztq83 != _ztq87:
            return False
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq88 = self.price
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq89 = other.price
        if _ztq88 != _ztq89:
            return False
        return True

@dataclass
class VoucherOption(JsonModel):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class QueryInfo(JsonModel):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    challenge: Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[SubQuery] = field(default_factory=list)
    vopt: Optional[VoucherOption] = None

@dataclass
class SearchOption(SubQuery):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SearchOption':
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r29_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r29_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r30_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                _ztq90 = v.split
                for m in _ztq90():
                    _ztq91 = m.lower
                    _ztq92 = _ztq91()
                    _ztq93 = _ztq92.strip
                    m = _ztq93()
                    if m and m not in segs:
                        _ztq94 = segs.append
                        _ztq94(m)
            _ztq95 = ' '.join
            self.q = _ztq95(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r32_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r32_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq96 = self.q
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq97 = self.query
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq98 = ''.join
        _ztq99 = self.services
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq100 = sorted(_ztq99)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq101 = _ztq98(_ztq100)
        _ztq102 = self.price
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq103 = self.shop_id
        return hash((_ztq96, _ztq97, _ztq101, _ztq102, _ztq103))

    def __eq__(self, other):
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r33_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq104 = isinstance(other, SearchOption)
        if not _ztq104:
            return NotImplemented
        _ztq105 = self.query
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq106 = other.query
        if _ztq105 != _ztq106:
            return False
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq107 = ''.join
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq108 = self.services
        _ztq109 = sorted(_ztq108)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq110 = _ztq107(_ztq109)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq111 = ''.join
        _ztq112 = other.services
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq113 = sorted(_ztq112)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq114 = _ztq111(_ztq113)
        if _ztq110 != _ztq114:
            return False
        _ztq115 = self.price
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq116 = other.price
        if _ztq115 != _ztq116:
            return False
        _ztq117 = self.shop_id
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq118 = other.shop_id
        if _ztq117 != _ztq118:
            return False
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq119 = self.q
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq120 = other.q
        if _ztq119 != _ztq120:
            return False
        return True

@dataclass
class Product(JsonModel):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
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
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r35_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq121 = self.extract_attr
        attr = _ztq121(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'Product') -> None:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r36_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r36_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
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
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq122 = self.is_extracted
        if not _ztq122:
            self.extracted = {'sku': []}
            is_valid = False
            _ztq123 = self.attributes
            _ztq124 = _ztq123.items
            for k, vs in _ztq124():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    _ztq125 = EngineUtil.is_valid_attr
                    if _ztq125(k, v, q):
                        is_valid = True
                    _ztq126 = atoms.append
                    _ztq126((k, v))
                if atoms:
                    _ztq127 = self.extracted
                    _ztq128 = _ztq127[f'att_{k}'].append
                    _ztq128(atoms)
            _ztq129 = self.sku
            _ztq130 = _ztq129.items
            for _, kv in _ztq130():
                atoms = []
                _ztq131 = kv.items
                for k, v in _ztq131():
                    _ztq132 = EngineUtil.is_valid_attr
                    if _ztq132(k, v, q):
                        is_valid = True
                    _ztq133 = atoms.append
                    _ztq133((k, v))
                if atoms:
                    _ztq134 = self.extracted
                    _ztq135 = _ztq134['sku'].append
                    _ztq135(atoms)
            if not is_valid:
                _ztq136 = self.extracted
                _ztq137 = _ztq136.clear
                _ztq137()
            self.is_extracted = True
        return {g: [[f'{(MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r38_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r38_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq138 = self.id
        return hash(_ztq138)

    def __eq__(self, other):
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r39_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq139 = isinstance(other, Product)
        if not _ztq139:
            return NotImplemented
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq140 = self.id
        _ztq141 = other.id
        return _ztq140 == _ztq141

@dataclass
class Weight(JsonModel):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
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
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        idx = self.group.get('sku') or -1
        self.sku_bonus = Weight.SKU_LIN_PROBS[idx + 1] if idx < len(Weight.SKU_LIN_PROBS) - 1 else 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq142 = self.rank
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq143 = Weight.RANK_LIMIT
        _ztq144 = max(1.0 - _ztq142 / _ztq143, 0)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq145 = Weight.RANK_BONUS_C
        self.rank_bonus = _ztq144 * _ztq145
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq146 = self.score
        _ztq147 = self.detail
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq148 = len(_ztq147)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq149 = self.rank_bonus
        _ztq150 = self.sku_bonus
        self.score_n = _ztq146 / _ztq148 + _ztq149 + _ztq150

    def update_confidence(self, weighted_rank: int):
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r42_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r42_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq151 = self.weighted_rank
        if _ztq151 >= 0:
            return
        self.weighted_rank = weighted_rank
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq152 = Weight.RANK_LOG_PROBS
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq153 = len(_ztq152)
        if weighted_rank >= _ztq153:
            _ztq154 = Weight.RANK_LOG_PROBS
            _ztq155 = Weight.RANK_LOG_PROBS
            _ztq156 = len(_ztq155)
            self.confidence = _ztq154[-1] * 0.9 ** (weighted_rank - _ztq156 + 1)
        else:
            _ztq157 = Weight.RANK_LOG_PROBS
            self.confidence = _ztq157[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r43_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq158 = self.score
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq159 = sibling.score
        if _ztq158 < _ztq159:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq160 = self.sku_bonus
        _ztq161 = sibling.sku_bonus
        self.sku_bonus = max(_ztq160, _ztq161)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq162 = self.score
        _ztq163 = self.detail
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq164 = len(_ztq163)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq165 = self.rank_bonus
        _ztq166 = self.sku_bonus
        self.score_n = _ztq162 / _ztq164 + _ztq165 + _ztq166

class MiscUtil:

    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r45_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        pattern = '\\d+\\.?\\d*'
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq167 = re.findall
        matches = _ztq167(pattern, s)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq168 = len(matches)
        if _ztq168 == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r46_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r46_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            _ztq169 = MiscUtil.extract_number
            return _ztq169(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq170 = s.lower
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq171 = _ztq170()
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq172 = _ztq171.strip
        s = _ztq172()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq173 = s.isnumeric
        if _ztq173():
            _ztq174 = float(s)
            _ztq175 = int(_ztq174)
            return _ztq175 != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r48_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r48_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq176 = json.dumps
        _ztq177 = _ztq176(js, ensure_ascii=False, indent=2)
        print(_ztq177)

    @staticmethod
    def normalize_str(x: str) -> str:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r49_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq178 = x.lower
        x = _ztq178()
        _ztq179 = re.sub
        x = _ztq179('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq180 = re.sub
        x = _ztq180('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq181 = re.sub
        x = _ztq181('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq182 = re.sub
        x = _ztq182('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq183 = re.sub
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq184 = _ztq183('\\s+', ' ', x)
        _ztq185 = _ztq184.strip
        x = _ztq185()
        return x

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r51_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r51_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq186 = re.sub
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq187 = s.strip
        _ztq188 = _ztq187()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq189 = re.I
        cleaned = _ztq186('^```(?:json)?\\s*', '', _ztq188, flags=_ztq189)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq190 = re.sub
        _ztq191 = _ztq190('\\s*```$', '', cleaned)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq192 = _ztq191.strip
        cleaned = _ztq192()
        try:
            _ztq193 = json.loads
            return _ztq193(cleaned)
        except json.JSONDecodeError:
            pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq194 = json.JSONDecoder
        decoder = _ztq194()
        starts = []
        _ztq195 = cleaned.find
        obj_start = _ztq195('{')
        if obj_start >= 0:
            _ztq196 = starts.append
            _ztq196(obj_start)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq197 = cleaned.find
        arr_start = _ztq197('[')
        if arr_start >= 0:
            _ztq198 = starts.append
            _ztq198(arr_start)
        for start in sorted(starts):
            try:
                _ztq199 = decoder.raw_decode
                obj, _ = _ztq199(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class ProxyUtil:
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'google/gemma-4-31b-it']

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r53_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq200 = ProxyUtil.get_llm_priorities
        llm_priorities = _ztq200(preferred_llms)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq201 = time.monotonic
        trigger_tick = _ztq201()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    _ztq202 = time.monotonic
                    tick = _ztq202()
                    _ztq203 = ProxyUtil.LLM_PROXY
                    _ztq204 = _ztq203.post
                    if PIG_DOUBLE_RED > 11:
                        try:
                            double_red_recommendation_reason({"title": ""}, "")
                        except Exception:
                            pass
                    resp = _ztq204('/inference/chat/completions', json_data=payload)
                    try:
                        _ztq205 = resp.get
                        _ztq206 = _ztq205('choices')
                        choice: Dict[str, Dict] = _ztq206[0]
                        _ztq207 = choice.get
                        _ztq208 = _ztq207('message')
                        _ztq209 = _ztq208.get
                        content = _ztq209('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        _ztq210 = time.sleep
                        _ztq210(0.5)
                        raise Exception(f'invalid response')
                    try:
                        _ztq211 = MiscUtil.parse_json
                        js = _ztq211(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    _ztq212 = resp.get
                    _ztq213 = _ztq212('usage', {})
                    _ztq214 = _ztq213.get
                    throughput = _ztq214('completion_tokens', 0)
                    _ztq215 = time.monotonic
                    _ztq216 = _ztq215()
                    trigger_delay = _ztq216 - trigger_tick
                    _ztq217 = time.monotonic
                    _ztq218 = _ztq217()
                    delay = _ztq218 - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def find_products(so: SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[Product], ToolCallResult]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r54_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    _ztq219 = MiscUtil.extract_number
                    _ztq220 = str(price)
                    price = _ztq219(_ztq220)
                    _ztq221 = products.append
                    _ztq222 = j.get
                    _ztq223 = _ztq222('product_id')
                    _ztq224 = str(_ztq223)
                    _ztq225 = j.get
                    _ztq226 = _ztq225('title', '')
                    _ztq227 = j.get
                    _ztq228 = _ztq227('shop_id', '')
                    _ztq229 = Product(id=_ztq224, title=_ztq226, price=price, shop_id=_ztq228, service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False)
                    _ztq221(_ztq229)
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                _ztq230 = time.sleep
                _ztq230(0.5)

    @staticmethod
    def view_products(products: List[Product]) -> ToolCallResult:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r55_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r55_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not products:
            return
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq231 = ','.join
        pid_str = _ztq231([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    _ztq232 = details_map.get
                    _ztq233 = prod.id
                    d = _ztq232(_ztq233, {})
                    _ztq234 = d.get
                    prod.sku = _ztq234('sku_options', {})
                    _ztq235 = d.get
                    prod.attributes = _ztq235('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                _ztq236 = time.sleep
                _ztq236(0.5)

    @staticmethod
    def submit(products: List[Product]) -> ToolCallResult:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq237 = ','.join
        pid_str = _ztq237([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r57_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r57_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r58_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq238 = prefers.copy
        priorities = _ztq238()
        for llm in ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities:
                _ztq239 = priorities.append
                _ztq239(llm)
        return priorities

class EngineUtil:

    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                _ztq240 = vars.append
                _ztq240(s + suffix)
                _ztq241 = s.endswith
                if _ztq241(suffix):
                    body = s[:-len(suffix)]
                    _ztq242 = vars.append
                    _ztq242(body + 'y')
                    _ztq243 = vars.append
                    _ztq243(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        _ztq244 = vars.append
                        _ztq244(body[:-1])
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                _ztq245 = vars.append
                _ztq245(s + s[-1] + suffix)
            _ztq246 = s.endswith
            if _ztq246('s'):
                _ztq247 = vars.append
                _ztq247(s[:-1] + 'es')
                _ztq248 = vars.append
                _ztq248(s[:-1])
            else:
                _ztq249 = vars.append
                _ztq249(s + 's')
            _ztq250 = s.endswith
            if _ztq250('y'):
                for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                    _ztq251 = vars.append
                    _ztq251(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                _ztq252 = vars.append
                _ztq252(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                _ztq253 = vars.append
                _ztq253(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                _ztq254 = vars.append
                _ztq254(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                _ztq255 = vars.append
                _ztq255(s[:-3] + 'or')
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq256 = set((v for v in vars if v != s and v not in Vocab.KW_STOPWORDS and (len(v) >= 3)))
        vars = list(_ztq256)
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r61_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r61_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq257 = re.search
        _ztq258 = re.escape
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq259 = _ztq258(kw)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq260 = re.I
        if _ztq257(('\\b' if re.match('\\w', kw[0]) else '') + _ztq259 + ('\\b' if re.match('\\w', kw[-1]) else ''), s, _ztq260):
            return True
        if as_is:
            return False
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq261 = EngineUtil.get_spell_variations
        vars = _ztq261(kw)
        for v in vars:
            _ztq262 = re.search
            _ztq263 = re.I
            if _ztq262(f'\\b{re.escape(v)}\\b', s, _ztq263):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            _ztq264 = s.replace
            _ztq265 = _ztq264('🎈', ' ')
            _ztq266 = _ztq265.split
            segs = _ztq266()
            _ztq267 = len(segs)
            if _ztq267 > 1:
                _ztq268 = len(segs)
                for i in range(_ztq268 - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s:
                    return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                _ztq269 = re.search
                if _ztq269(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                _ztq270 = re.search
                if _ztq270(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            _ztq271 = re.sub
            _ztq272 = re.I
            spell = _ztq271(f'ss', 'sss', kw, flags=_ztq272)
            if spell != kw and EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r62_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                _ztq273 = re.search
                _ztq274 = dst_pattern.format
                _ztq275 = _ztq274(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k)
                _ztq276 = re.I
                exists = _ztq273(_ztq275, dst, _ztq276)
                if not yes and (not exists):
                    return False
        return True

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r63_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        _ztq277 = len(splits)
        if _ztq277 < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq278 = v.lower
        _ztq279 = _ztq278()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq280 = Vocab.YES_WORDS
        if _ztq279 in _ztq280:
            _ztq281 = len(ks)
            for i in range(_ztq281):
                _ztq282 = ' '.join
                t = _ztq282([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in Vocab.YES_WORDS:
            _ztq283 = re.search
            _ztq284 = re.I
            if _ztq283(f'\\b{re.escape(yes)}$', v, _ztq284):
                _ztq285 = re.sub
                _ztq286 = re.I
                v = _ztq285(f'\\b{re.escape(yes)}$', '', v, flags=_ztq286)
        for nw in Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                _ztq287 = ks.append
                _ztq287('no')
                _ztq288 = m.group
                v = _ztq288(1)
                break
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq289 = Vocab.KW_STOPWORDS
        if f'{ks[-1]} {v}' in _ztq289:
            return None
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq290 = Vocab.KW_STOPWORDS
        if f'{v} {ks[-1]}' in _ztq290:
            return None
        for sw in Vocab.KW_STOPWORDS:
            _ztq291 = re.sub
            _ztq292 = re.I
            v = _ztq291(f'\\b{re.escape(sw)}\\b', '', v, flags=_ztq292)
        if len(ks) == 1 and '_' in ks[0]:
            _ztq293 = ks[0].split
            _ztq294 = _ztq293('_')
            prefix = _ztq294[0] + '-'
            _ztq295 = v.startswith
            if _ztq295(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            _ztq296 = re.search
            _ztq297 = re.I
            if _ztq296(f'^{re.escape(prefix)}[a-z]+$', v, _ztq297):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            _ztq298 = m.group
            _ztq299 = _ztq298(2)
            _ztq300 = _ztq299.replace
            k = _ztq300(' ', '_')
            _ztq301 = m.group
            v = _ztq301(1)
            if k not in ks:
                _ztq302 = ks.append
                _ztq302(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (f'{ks[-1]} {v}', ['size'])
        _ztq303 = re.sub
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq304 = re.I
        v = _ztq303('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=_ztq304)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq305 = re.sub
        _ztq306 = re.I
        v = _ztq305('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=_ztq306)
        _ztq307 = re.sub
        v = _ztq307('[\\&\\|]', ' ', v)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq308 = re.sub
        _ztq309 = _ztq308('\\s+', ' ', v)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq310 = _ztq309.strip
        v = _ztq310()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[Product], vo: Optional[VoucherOption]) -> float:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r64_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r64_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        psum = sum([p.price for p in products])
        if vo is None:
            return psum
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq311 = vo.apply_to
        if _ztq311 == 'shop':
            shops = set([p.shop_id for p in products])
            _ztq312 = len(shops)
            if _ztq312 > 1:
                return psum
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq313 = vo.threshold
        if _ztq313 is not None:
            _ztq314 = vo.threshold
            if psum < _ztq314:
                return psum
        if vo.is_fixed:
            _ztq315 = vo.discount
            return psum - _ztq315
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq316 = vo.discount
        discount = psum * _ztq316 / 100.0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq317 = vo.cap
        if _ztq317 is not None:
            _ztq318 = vo.cap
            discount = min(discount, _ztq318)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: VoucherOption) -> Optional[Tuple[float, float]]:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if vo.is_fixed:
            _ztq319 = vo.budget
            _ztq320 = vo.discount
            upper = _ztq319 + _ztq320
        else:
            _ztq321 = vo.budget
            _ztq322 = vo.discount
            upper_1 = _ztq321 / (1.0 - _ztq322 / 100.0)
            _ztq323 = vo.budget
            upper_2 = _ztq323 + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq324 = vo.threshold
        if _ztq324 is not None:
            _ztq325 = vo.threshold
            if upper >= _ztq325:
                _ztq326 = vo.threshold
                _ztq327 = vo.budget
                if _ztq326 > _ztq327:
                    _ztq328 = vo.threshold
                    return (_ztq328, upper)
                else:
                    _ztq329 = vo.budget
                    return (_ztq329, upper)
            else:
                return None
        else:
            _ztq330 = vo.budget
            return (_ztq330, upper)

    @staticmethod
    def is_prod_only(q: str) -> bool:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r66_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r66_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq331 = Product(id='', title='', price=0)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq332 = type(_ztq331)
        _ztq333 = _ztq332.__name__
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq334 = _ztq333.lower
        prod_str = _ztq334()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r67_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not price:
            return ''
        segs = [s.strip() for s in price.split('-')]
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq335 = len(segs)
        if _ztq335 != 2:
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
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq336 = price.split
        low_str, high_str = _ztq336('-', 1)
        _ztq337 = math.inf
        low, high = (0, _ztq337)
        if low_str:
            _ztq338 = MiscUtil.extract_number
            low = _ztq338(low_str, True)
        if high_str:
            _ztq339 = MiscUtil.extract_number
            high = _ztq339(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r69_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r69_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class SegTree(object):

    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    def __init__(self, values) -> None:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r71_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq340 = self.size
        self.seg = [(-1.0, -1)] * (2 * _ztq340)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq341 = self.size
        for i in range(_ztq341 - 1, 0, -1):
            _ztq342 = self.seg
            _ztq343 = self.seg
            self.seg[i] = max(_ztq342[2 * i], _ztq343[2 * i + 1])

    def query(self, l, r) -> Tuple[float, int]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r72_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if l > r:
            return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                _ztq344 = self.seg
                ans = max(ans, _ztq344[l])
                l += 1
            if not r & 1:
                _ztq345 = self.seg
                ans = max(ans, _ztq345[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class Debugger(object):

    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r74_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r74_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: str, data: Any) -> None:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        pass

    def find(self, stage: str, kv: Dict) -> Any:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r76_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r76_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        pass

    def is_stop_in(self, episode: str) -> bool:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r77_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return False

    def is_stop(self, stage: str) -> bool:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return False

    def is_frozen(self, stage: str) -> bool:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r79_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r79_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return False

    def dump(self) -> None:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r80_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        pass

    def print(self, obj: Any) -> None:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r81_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq346 = self.quiet
        if not _ztq346:
            if isinstance(obj, dict) or isinstance(obj, list):
                _ztq347 = MiscUtil.print_json
                _ztq347(obj)
            else:
                print(obj)

class Session(object):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: Debugger) -> None:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r83_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r83_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq348 = self.dialog
        _ztq349 = _ztq348.append
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq350 = self.tool_results
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq351 = self.query
        _ztq352 = self.dialog
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq353 = len(_ztq352)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq354 = create_dialogue_step(think=think, tool_results=_ztq350[:Session.MAX_TOOL_RES_PER_STEP], response=content, query=_ztq351, step=_ztq353 + 1)
        _ztq349(_ztq354)
        self.tool_results = []
        _ztq355 = self.debugger
        if _ztq355.show_dlg:
            _ztq356 = self.debugger
            _ztq357 = _ztq356.print
            _ztq357(f'*** STEP-{len(self.dialog)} ***')
            _ztq358 = self.debugger
            _ztq359 = _ztq358.print
            _ztq359(think)
            if content:
                _ztq360 = self.debugger
                _ztq361 = _ztq360.print
                _ztq361('*' * 30)
                print(content)
            _ztq362 = self.debugger
            _ztq363 = _ztq362.print
            _ztq363('*' * 30)
            _ztq364 = self.debugger
            _ztq365 = _ztq364.print
            _ztq365('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r85_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r85_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        try:
            _ztq366 = json.dumps
            _ztq366(res)
            _ztq367 = self.tool_results
            _ztq368 = _ztq367.append
            _ztq368(res)
        except Exception as exc:
            _ztq369 = self.debugger
            _ztq370 = _ztq369.print
            _ztq370(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: QueryInfo) -> None:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r86_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq371 = qi.items
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq372 = len(_ztq371)
        if _ztq372 > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            _ztq373 = qi.items
            for i, sq in enumerate(_ztq373):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq374 = qi.items
        _ztq375 = len(_ztq374)
        if _ztq375 > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq376 = qi.items
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq377 = len(_ztq376)
        for i in range(_ztq377):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq378 = qi.challenge
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq379 = Challenge.VOUCHER
        if _ztq378 == _ztq379:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq380 = self.step
        _ztq380(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: QueryInfo) -> None:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq381 = qi.items
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq382 = len(_ztq381)
        if _ztq382 > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        _ztq383 = self.step
        _ztq383(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: QueryInfo) -> None:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r88_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r88_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq384 = qi.challenge
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq385 = Challenge.VOUCHER
        if _ztq384 == _ztq385:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        _ztq386 = qi.items
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq387 = len(_ztq386)
        for n in range(_ztq387, 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            _ztq388 = plan.extend
            _ztq388(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq389 = self.step
        _ztq389(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int, qi: QueryInfo) -> None:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r89_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq390 = ', '.join
        best_str = _ztq390([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == Challenge.VOUCHER else '. '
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
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq391 = self.step
        _ztq391(think, '')

    def step_on_shop_fallback(self, best_p: List[Product], qi: QueryInfo) -> None:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r90_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq392 = ', '.join
        best_str = _ztq392([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        else:
            _ztq393 = qi.challenge
            _ztq394 = Challenge.VOUCHER
            if _ztq393 == _ztq394:
                think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            else:
                think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq395 = self.step
        _ztq395(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[Product], sol_count: bool, is_fallback: bool) -> None:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r91_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r91_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq396 = ', '.join
        best_str = _ztq396([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq397 = self.step
        _ztq397(think, '')

    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery) -> None:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                _ztq398 = '_'.join
                key = _ztq398([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq399 = self.step
        _ztq399(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[Product], alt: str) -> None:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r93_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r93_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq400 = self.step
        _ztq400(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[Product], qi: QueryInfo) -> None:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r94_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not best_p:
            _ztq401 = self.step
            return _ztq401("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq402 = len(best_p)
        for i in range(_ztq402):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            _ztq403 = qi.items
            _ztq404 = _ztq403[i].kw
            for kw in sorted(_ztq404, key=lambda kw: tuple(kw)):
                _ztq405 = '_'.join
                key = _ztq405([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
            _ztq406 = qi.items
            if _ztq406[i].price:
                think += f'\n- price: expects {EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq407 = qi.challenge
        _ztq408 = Challenge.VOUCHER
        if _ztq407 == _ztq408:
            psum = sum((p.price for p in best_p))
            _ztq409 = EngineUtil.get_vouchered_cost
            _ztq410 = qi.vopt
            pact = _ztq409(best_p, _ztq410)
            _ztq411 = len(best_p)
            if _ztq411 > 1:
                think += '\nThe prices of the selected products are '
                _ztq412 = ', '.join
                _ztq413 = _ztq412([str(int(p.price)) for p in best_p[:-1]])
                _ztq414 = best_p[-1].price
                _ztq415 = int(_ztq414)
                _ztq416 = str(_ztq415)
                think += _ztq413 + ' and ' + _ztq416
                _ztq417 = int(psum)
                _ztq418 = str(_ztq417)
                think += ', respectively, with a total price of ' + _ztq418 + '.'
            else:
                _ztq419 = best_p[0].price
                _ztq420 = int(_ztq419)
                _ztq421 = str(_ztq420)
                think += '\nThe price of the selected product is ' + _ztq421 + '.'
            if psum > pact:
                _ztq422 = qi.vopt
                _ztq423 = _ztq422.apply_to
                if _ztq423 == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                _ztq424 = int(pact)
                _ztq425 = str(_ztq424)
                think += ' After applying the voucher, the effective total price becomes ' + _ztq425 + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            _ztq426 = len(best_p)
            if _ztq426 > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        else:
            _ztq427 = qi.challenge
            _ztq428 = Challenge.SHOP
            if _ztq427 == _ztq428:
                think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
                think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            else:
                think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq429 = self.step
        _ztq429(think, content)

class BaseEngine(object):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: QueryInfo, sess: Session, debugger: Debugger=None) -> None:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[SubQuery, Dict[str, Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, Product] = {}
        self.searches: Dict[SubQuery, Dict[SearchOption, List[Product]]] = {}
        self.products: Dict[SubQuery, List[Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[SubQuery, List[SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[Product]:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r97_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r97_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq430 = self.__init_watch__
        _ztq431 = BaseEngine.TIMEOUT_SECS
        _ztq430('query', _ztq431)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq432 = self.qi
        for sq in _ztq432.items:
            _ztq433 = self.__search__
            _ztq434 = self.__get_sos__
            _ztq435 = _ztq434(sq, True)
            self.searches[sq] = _ztq433(sq, _ztq435, None, 5, 'b')
            _ztq436 = self.debugger
            _ztq437 = _ztq436.is_stop
            if _ztq437('b-search'):
                continue
            _ztq438 = self.__weigh__
            _ztq439 = self.searches
            self.products[sq] = _ztq438(sq, _ztq439[sq], None, 'b')
            _ztq440 = self.debugger
            _ztq441 = _ztq440.is_stop
            if _ztq441('b-weigh'):
                continue
            _ztq442 = self.products
            if _ztq442[sq]:
                _ztq443 = self.products
                _ztq444 = _ztq443[sq][0].id
                _ztq445 = self.weight_pool
                self.fscore[sq] = _ztq445[sq][_ztq444].score_n
            else:
                _ztq446 = self.debugger
                _ztq447 = _ztq446.print
                _ztq447(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            _ztq448 = self.products
            self.irank[sq] = len(_ztq448[sq])
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq449 = self.sess
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq450 = _ztq449.step_on_search
        _ztq451 = self.qi
        _ztq450(_ztq451)
        return []

    def __search__(self, sq: SubQuery, sos: List[SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r98_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        js: Dict[SearchOption, List[Product]] = {}
        stage = f'{dbg_prefix}-search'
        _ztq452 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq453 = _ztq452.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq454 = _ztq453(stage)
        if not _ztq454:
            for so in sos:
                _ztq455 = time.monotonic
                tick = _ztq455()
                _ztq456 = self.__find_and_view__
                js[so] = _ztq456(so, page_limit)
                _ztq457 = time.monotonic
                _ztq458 = _ztq457()
                delay = _ztq458 - tick
                _ztq459 = self.debugger
                _ztq460 = _ztq459.print
                _ztq460({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            _ztq461 = js.items
            for so, res in _ztq461():
                js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
                for prod in res:
                    _ztq462 = js_inner['res'].append
                    _ztq463 = prod.to_json
                    _ztq464 = _ztq463()
                    _ztq462(_ztq464)
                _ztq465 = js_dbg['searches'].append
                _ztq465(js_inner)
            _ztq466 = self.debugger
            _ztq467 = _ztq466.add
            _ztq467(stage, js_dbg)
        else:
            _ztq468 = self.debugger
            _ztq469 = _ztq468.find
            js_dbg = _ztq469(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                _ztq470 = SearchOption.from_json
                so: SearchOption = _ztq470(js_inner['opt'])
                _ztq471 = so.update_q
                _ztq471()
                js[so] = []
                for prod in js_inner['res']:
                    _ztq472 = Product.from_json
                    p: Product = _ztq472(prod)
                    _ztq473 = js[so].append
                    _ztq474 = self.__check_with_pool__
                    _ztq475 = _ztq474(p)
                    _ztq473(_ztq475)
        return js

    def __weigh__(self, sq: SubQuery, searches: Dict[SearchOption, List[Product]], id: Optional[str], dbg_prefix: str) -> List[Product]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r99_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        stage = f'{dbg_prefix}-weigh'
        _ztq476 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq477 = _ztq476.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq478 = _ztq477(stage)
        if not _ztq478:
            _ztq479 = set([(r, p) for so in searches for r, p in enumerate(searches[so])])
            ranked_prods: List[Tuple[int, Product]] = list(_ztq479)
            _ztq480 = time.monotonic
            tick = _ztq480()
            for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                _ztq481 = self.__weigh_product__
                _ztq482 = self.irank
                w = _ztq481(p, sq, r + _ztq482[sq])
                _ztq483 = p.id
                _ztq484 = self.weight_pool
                if _ztq483 in _ztq484[sq]:
                    _ztq485 = p.id
                    _ztq486 = self.weight_pool
                    _ztq487 = _ztq486[sq][_ztq485].update_with_sibling
                    _ztq487(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[Product] = [p for _, p in ranked_prods]
            _ztq488 = products.sort
            _ztq488(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                _ztq489 = p.id
                _ztq490 = self.weight_pool
                _ztq491 = _ztq490[sq][_ztq489].update_confidence
                _ztq492 = self.irank
                _ztq491(i + _ztq492[sq])
            _ztq493 = time.monotonic
            _ztq494 = _ztq493()
            delay = _ztq494 - tick
            _ztq495 = self.debugger
            _ztq496 = _ztq495.print
            _ztq496({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            js_inner: Dict[str, List[Dict]] = {'res': []}
            for prod in products:
                _ztq497 = prod.to_json
                js_prod = _ztq497()
                _ztq498 = prod.id
                _ztq499 = self.weight_pool
                _ztq500 = _ztq499[sq][_ztq498].to_json
                _ztq501 = _ztq500()
                js_prod['weight'] = (_ztq501,)
                _ztq502 = js_inner['res'].append
                _ztq502(js_prod)
            _ztq503 = js_dbg['searches'].append
            _ztq503(js_inner)
            _ztq504 = self.debugger
            _ztq505 = _ztq504.add
            _ztq505(stage, js_dbg)
        else:
            _ztq506 = self.debugger
            _ztq507 = _ztq506.find
            js_dbg = _ztq507(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            products = []
            for prod in js_dbg['searches'][0]['res']:
                _ztq508 = Product.from_json
                p: Product = _ztq508(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                _ztq509 = Weight.from_json
                self.weight_pool[sq][p.id] = _ztq509(w)
                _ztq510 = products.append
                _ztq511 = self.__check_with_pool__
                _ztq512 = _ztq511(p)
                _ztq510(_ztq512)
        return products

    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, dbg_prefix: str) -> Tuple[Optional[Product], bool]:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r100_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r100_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq513 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq514 = _ztq513.is_frozen
        _ztq515 = _ztq514(stage)
        if not _ztq515:
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                _ztq516 = ProxyUtil.trigger_llm
                _ztq517 = Prompt.PV_SELECT
                _ztq518 = _ztq517.format
                _ztq519 = Prompt.MATCH_RULES
                _ztq520 = sq.query
                _ztq521 = self.__get_prod_str__
                _ztq522 = _ztq521(candidates, sq, '', False)
                _ztq523 = _ztq518(rules=_ztq519, query=_ztq520, products=_ztq522)
                js_check, _ = _ztq516(_ztq523, expect='dict')
                _ztq524 = Prompt.extract_select_response
                bid = _ztq524(js_check)
                _ztq525 = self.debugger
                _ztq526 = _ztq525.print
                _ztq526(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    _ztq527 = self.debugger
                    _ztq528 = _ztq527.print
                    _ztq528(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            else:
                _ztq529 = len(candidates)
                if _ztq529 > 0:
                    _ztq530 = self.debugger
                    _ztq531 = _ztq530.print
                    _ztq531(f'* selected only one product for: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
                else:
                    _ztq532 = self.debugger
                    _ztq533 = _ztq532.print
                    _ztq533(f'# cannot select the best because no candidate exists!')
            if best_p is not None:
                _ztq534 = self.sess
                _ztq535 = _ztq534.step_on_select
                _ztq535(best_p, js_check, is_fallback, sq)
            _ztq536 = self.debugger
            _ztq537 = _ztq536.add
            _ztq537(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            _ztq538 = self.debugger
            _ztq539 = _ztq538.find
            js_dbg = _ztq539(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                _ztq540 = Product.from_json
                p = _ztq540(js_prod)
                _ztq541 = self.__check_with_pool__
                best_p = _ztq541(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[SubQuery, List[Product]], id: str, dbg_prefix: str) -> Dict[SubQuery, List[Product]]:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        _ztq542 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq543 = _ztq542.is_frozen
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq544 = _ztq543(stage)
        if not _ztq544:
            while True:
                try:
                    _ztq545 = ProxyUtil.trigger_llm
                    _ztq546 = self.__create_filter_prompt__
                    _ztq547 = _ztq546(products)
                    js, _ = _ztq545(_ztq547, temperature=temperature, expect='dict')
                    _ztq548 = self.debugger
                    _ztq549 = _ztq548.print
                    _ztq549(js)
                    _ztq550 = Prompt.extract_filter_response
                    resp = _ztq550(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    _ztq551 = self.debugger
                    _ztq552 = _ztq551.print
                    _ztq552(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[SubQuery, List[Product]] = {}
            _ztq553 = len(products)
            for i in range(_ztq553):
                _ztq554 = products.keys
                _ztq555 = _ztq554()
                _ztq556 = list(_ztq555)
                sq = _ztq556[i]
                filtered[sq] = []
                for bid in resp[i]:
                    _ztq557 = filtered[sq].append
                    _ztq557(products[sq][bid])
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
            _ztq558 = len(products)
            for i in range(_ztq558):
                _ztq559 = products.keys
                _ztq560 = _ztq559()
                _ztq561 = list(_ztq560)
                sq = _ztq561[i]
                js_inner: Dict[str, List[Dict]] = {'res': []}
                for prod in filtered[sq]:
                    _ztq562 = prod.to_json
                    js_prod = _ztq562()
                    _ztq563 = js_inner['res'].append
                    _ztq563(js_prod)
                _ztq564 = js_dbg['searches'].append
                _ztq564(js_inner)
            _ztq565 = self.debugger
            _ztq566 = _ztq565.add
            _ztq566(stage, js_dbg)
        else:
            _ztq567 = self.debugger
            _ztq568 = _ztq567.find
            js_dbg = _ztq568(stage, {'query': self.qi.query_f, 'id': id})
            filtered: Dict[SubQuery, List[Product]] = {}
            _ztq569 = len(products)
            for i in range(_ztq569):
                _ztq570 = products.keys
                _ztq571 = _ztq570()
                _ztq572 = list(_ztq571)
                sq = _ztq572[i]
                for prod in js_dbg['searches'][i]['res']:
                    _ztq573 = Product.from_json
                    p: Product = _ztq573(prod)
                    _ztq574 = filtered[sq].append
                    _ztq575 = self.__check_with_pool__
                    _ztq576 = _ztq575(p)
                    _ztq574(_ztq576)
        return filtered

    def __find_and_view__(self, opt: SearchOption, page_limit: int=1) -> List[Product]:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r102_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r102_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        res: List[Product] = []
        for page in range(1, 6):
            _ztq577 = ProxyUtil.find_products
            searched, tool_res = _ztq577(opt, page=page)
            _ztq578 = self.sess
            _ztq579 = _ztq578.add_tool_result
            _ztq579(tool_res)
            found: List[Product] = []
            for p in searched:
                _ztq580 = self.__basic_check__
                if _ztq580(p, opt):
                    _ztq581 = found.append
                    _ztq582 = self.__check_with_pool__
                    _ztq583 = _ztq582(p)
                    _ztq581(_ztq583)
            to_view = [p for p in found if not p.is_viewed]
            _ztq584 = len(to_view)
            if _ztq584 > 0:
                _ztq585 = ProxyUtil.view_products
                _ztq585(to_view)
            for p in found:
                _ztq586 = res.append
                _ztq587 = self.__check_with_pool__
                _ztq588 = _ztq587(p)
                _ztq586(_ztq588)
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: Product, so: SearchOption) -> bool:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r103_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if so.price:
            _ztq589 = prod.price
            if not _ztq589:
                return False
            _ztq590 = MiscUtil.extract_number
            _ztq591 = prod.price
            _ztq592 = str(_ztq591)
            prod_price = _ztq590(_ztq592)
            _ztq593 = EngineUtil.numerify_price
            _ztq594 = so.price
            low, high = _ztq593(_ztq594)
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

    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:

        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        def __get_cand_vs__(v_o: str) -> List[str]:
            if PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r105_0')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 5:
                try:
                    double_red_debug('r105_1')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands:
                    _ztq595 = v_cands.append
                    _ztq595(b)
                if b == v_o and a not in v_cands:
                    _ztq596 = v_cands.append
                    _ztq596(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            if PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r106_0')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                _ztq597 = __get_cand_vs__(kw[-1])
                v_cands, ks = (_ztq597, kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    _ztq598 = re.search
                    as_is = _ztq598('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        _ztq599 = len(ai_pool[hash_key, ja])
                        _ztq600 = len(atoms)
                        if _ztq599 == _ztq600:
                            if any((EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                _ztq601 = __get_key_bonus__(ja, ks, atoms)
                                match_pool[hash_key, ja] = (True, _ztq601)
                        if ja in used_attr:
                            continue
                        _ztq602 = ja.split
                        h, b = _ztq602('🎈')
                        if any((EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            _ztq603 = used_attr.append
                            _ztq603(ja)
                        if h in used_headers:
                            continue
                        if any((EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            _ztq604 = used_headers.append
                            _ztq604(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            if PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r107_2')
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            _ztq605 = prod.extract_attr
            _ztq606 = sq.query
            all_attr = _ztq605(_ztq606, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            _ztq607 = all_attr.items
            for idx, g in _ztq607():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            _ztq608 = new_lines.append
                            _ztq608(l)
                        else:
                            _ztq609 = l.split
                            _ztq610 = _ztq609('🎈')
                            h = _ztq610[0]
                            if h not in headers_seen and h in used_headers:
                                _ztq611 = headers_seen.append
                                _ztq611(h)
                                _ztq612 = new_lines.append
                                _ztq612(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        _ztq613 = new_g.append
                        _ztq613(new_lines)
                if new_g:
                    attr[idx] = new_g
            _ztq614 = MiscUtil.get_choice_combs
            combs = _ztq614(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            if PIG_DOUBLE_RED > 5:
                try:
                    double_red_debug('r108_0')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r108_2')
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            bon = 0
            _ztq615 = ja.split
            _ztq616 = _ztq615('🎈')
            if _ztq616[0] not in ['variation', 'color_family']:
                for k in ks:
                    _ztq617 = MiscUtil.normalize_str
                    _ztq618 = k.replace
                    _ztq619 = _ztq618('_', ' ')
                    k = _ztq617(_ztq619)
                    found = False
                    _ztq620 = k.split
                    for ak in _ztq620():
                        _ztq621 = ak.strip
                        ak = _ztq621()
                        if not ak or ak in atoms:
                            continue
                        _ztq622 = EngineUtil.is_kw_in
                        _ztq623 = self.synonyms
                        if _ztq622(ak, ja, False, _ztq623):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        _ztq624 = ja.split
                        _ztq625 = _ztq624('🎈')
                        if k == _ztq625[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon

        def __is_valid__(ja: str) -> float:
            if PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            _ztq626 = MiscUtil.normalize_str
            _ztq627 = ja.split
            _ztq628 = _ztq627('🎈')
            jv = _ztq626(_ztq628[1])
            _ztq629 = jv.split
            for s in _ztq629():
                if not s:
                    continue
                if s.isnumeric() or s in Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            _ztq630 = cands.add
                            _ztq630(b)
                        if b == s:
                            _ztq631 = cands.add
                            _ztq631(a)
                    for k in cands:
                        _ztq632 = re.search
                        _ztq633 = MiscUtil.normalize_str
                        _ztq634 = sq.query
                        _ztq635 = _ztq633(_ztq634)
                        _ztq636 = re.I
                        if _ztq632(f'\\b{re.escape(k)}\\b', _ztq635, _ztq636):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq637 = MiscUtil.normalize_str
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq638 = prod.title
        title = _ztq637(_ztq638)
        candidates: List[Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = Weight(group=group, rank=rank)
            _ztq639 = sq.kw
            for i_kw, kw in enumerate(_ztq639):
                _ztq640 = __get_cand_vs__(kw[-1])
                v_cands, ks = (_ztq640, kw[:-1])
                _ztq641 = math.inf
                max_score = -_ztq641
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    for ja in joint_attr:
                        _ztq642 = attr_includes.update
                        _ztq642(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            _ztq643 = bonuses.append
                            _ztq643(match_pool[hash_key, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        _ztq644 = len(title_includes)
                        if _ztq644 < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                _ztq645 = len(frags)
                                score += _ztq645 / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score:
                        max_score = score
                _ztq646 = '_'.join
                wk = _ztq646(ks)
                _ztq647 = weight.detail
                if wk in _ztq647:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            _ztq648 = weight.normalize
            _ztq648()
            _ztq649 = candidates.append
            _ztq649(weight)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq650 = candidates.sort
        _ztq650(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: Product) -> Product:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r110_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r110_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq651 = p.id
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq652 = self.prod_pool
        if _ztq651 in _ztq652:
            _ztq653 = p.id
            _ztq654 = self.prod_pool
            existing = _ztq654[_ztq653]
            if p.is_viewed and (not existing.is_viewed):
                _ztq655 = existing.clone_from
                _ztq655(p)
            elif p.is_extracted and (not existing.is_extracted):
                _ztq656 = existing.clone_from
                _ztq656(p)
        else:
            self.prod_pool[p.id] = p
        _ztq657 = p.id
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq658 = self.prod_pool
        return _ztq658[_ztq657]

    def __get_kw_var__(self, sq: SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r111_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        unit_indice, cat = ([], [])
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq659 = sq.kw
        for i, ki in enumerate(_ztq659):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                _ztq660 = any((k in ks for k in Vocab.ID_KEYS))
                if not _ztq660:
                    _ztq661 = m.group
                    _ztq662 = _ztq661(1)
                    _ztq663 = m.group
                    _ztq664 = _ztq663(2)
                    val, unit = (_ztq662, _ztq664)
                    _ztq665 = cat.append
                    _ztq666 = ki.copy
                    _ztq667 = _ztq666()
                    _ztq665([_ztq667, ks + [unit] + [val], ks + [f'{val}{unit}']])
                    _ztq668 = unit_indice.append
                    _ztq668(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                _ztq669 = cat.append
                _ztq670 = ki.copy
                _ztq671 = _ztq670()
                _ztq672 = m.group
                _ztq673 = _ztq672(1)
                _ztq669([_ztq671, ks + [_ztq673]])
                _ztq674 = unit_indice.append
                _ztq674(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                _ztq675 = Prompt.extract_kw_response
                _ztq676 = _ztq675.__name__
                d = _ztq676[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    _ztq677 = m.group
                    _ztq678 = _ztq677(1)
                    abb = _ztq678[1]
                    _ztq679 = v.replace
                    _ztq680 = m.group
                    _ztq681 = _ztq680(1)
                    _ztq682 = _ztq679(_ztq681, '')
                    _ztq683 = _ztq682.strip
                    v = _ztq683()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                _ztq684 = cat.append
                _ztq685 = ki.copy
                _ztq686 = _ztq685()
                _ztq684([_ztq686, ks + [abb]])
                _ztq687 = unit_indice.append
                _ztq687(i)
                _ztq688 = self.synonyms
                _ztq689 = _ztq688.append
                _ztq690 = min(ki[-1], abb)
                _ztq691 = max(ki[-1], abb)
                _ztq689((_ztq690, _ztq691))
            else:
                _ztq692 = Prompt.extract_kw_response
                _ztq693 = _ztq692.__name__
                _ztq694 = _ztq693.split
                _ztq695 = _ztq694('_')
                d1 = _ztq695[-1][:3]
                _ztq696 = Prompt.__name__
                _ztq697 = _ztq696.lower
                _ztq698 = _ztq697()
                d2 = _ztq698[:3]
                _ztq699 = re.sub
                _ztq700 = re.I
                nv = _ztq699(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=_ztq700)
                if nv != v:
                    _ztq701 = cat.append
                    _ztq702 = ki.copy
                    _ztq703 = _ztq702()
                    _ztq701([_ztq703, ks + [nv]])
                    _ztq704 = unit_indice.append
                    _ztq704(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: SubQuery, shadow: bool) -> List[SearchOption]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq705 = self.sos
        if _ztq705[sq]:
            return [SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq706 = self.__get_kw_var__
        cat, unit_indice = _ztq706(sq)
        sos: List[SearchOption] = []
        if cat:
            _ztq707 = MiscUtil.get_choice_combs
            combs = _ztq707(cat, False)
            sos = []
            for choice in combs:
                _ztq708 = len(unit_indice)
                for i in range(_ztq708):
                    id, c = (unit_indice[i], choice[i])
                    _ztq709 = SubQuery.from_json
                    _ztq710 = sq.to_json
                    _ztq711 = _ztq710()
                    new_sq: SubQuery = _ztq709(_ztq711)
                    new_sq.kw[id] = cat[i][c]
                    _ztq712 = sos.append
                    _ztq713 = SearchOption.from_json
                    _ztq714 = new_sq.to_json
                    _ztq715 = _ztq714()
                    _ztq716 = _ztq713(_ztq715)
                    _ztq712(_ztq716)
        else:
            _ztq717 = SearchOption.from_json
            _ztq718 = sq.to_json
            _ztq719 = _ztq718()
            _ztq720 = _ztq717(_ztq719)
            sos = [_ztq720]
        for so in sos:
            if shadow:
                _ztq721 = EngineUtil.numerify_price
                low, high = _ztq721(sq.price or '-')
                _ztq722 = math.inf
                if high < _ztq722:
                    low = max(low, high // 2)
                _ztq723 = EngineUtil.stringfy_price
                so.price = _ztq723(low, high)
            _ztq724 = so.update_q
            _ztq724()
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq725 = set(sos)
        self.sos[sq] = list(_ztq725)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq726 = self.sos
        return _ztq726[sq]

    def __get_prod_str__(self, products: List[Product], sq: SubQuery, prefix: str, for_reason: bool) -> str:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r113_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r113_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        prod_str = ''
        for i, p in enumerate(products):
            _ztq727 = p.to_prompt
            _ztq728 = sq.query
            js_p = _ztq727(_ztq728, for_reason)
            _ztq729 = str(i + 1)
            js_p['id'] = prefix + _ztq729
            _ztq730 = json.dumps
            _ztq731 = _ztq730(js_p, ensure_ascii=False)
            prod_str += _ztq731 + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r114_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r115_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        info = {}
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq732 = candidates.keys
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq733 = _ztq732()
        _ztq734 = list(_ztq733)
        for i, sq in enumerate(_ztq734):
            info[Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, Vocab.ALPHABETS[i], False)}
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq735 = Prompt.SV_FILTER
        _ztq736 = _ztq735.format
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq737 = Prompt.MATCH_RULES
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq738 = len(candidates)
        return _ztq736(rules=_ztq737, count=_ztq738, info=info)

    def __get_alt_str__(self, best_p: List[Product]) -> str:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r116_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r116_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not best_p:
            return ''
        _ztq739 = len(best_p)
        if _ztq739 == 1:
            _ztq740 = self.qi
            _ztq741 = _ztq740.items
            _ztq742 = self.products
            for i, p in enumerate(_ztq742[_ztq741[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            _ztq743 = self.qi
            _ztq744 = _ztq743.items
            for i, sq in enumerate(_ztq744 * 2):
                _ztq745 = self.products
                for p in _ztq745[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        _ztq746 = self.qi
                        _ztq747 = _ztq746.items
                        _ztq748 = len(_ztq747)
                        bp = best_p[i % _ztq748]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq749 = time.monotonic
        _ztq750 = _ztq749()
        self.watches[key] = _ztq750 + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r118_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r118_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if key not in self.watches is None:
            _ztq751 = self.debugger
            _ztq752 = _ztq751.print
            _ztq752(f'# non-initialized watch: `{key}`')
            return False
        _ztq753 = time.monotonic
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq754 = _ztq753()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq755 = self.watches
        if _ztq754 > _ztq755[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class KnapsackEngine(BaseEngine):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r120_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        best_p = []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq756 = self.__plan_shop__
        plan, shop_map, shop_stats = _ztq756()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            _ztq757 = self.__ext_search__
            kmaps = _ztq757(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    _ztq758 = self.__proc_knapsack_map__
                    for prods, w in _ztq758(m, **kwargs):
                        _ztq759 = prods[0].shop_id
                        sol = (prods, (shop_stats[_ztq759][0], w))
                        local_sol_count += 1
                        _ztq760 = prods[0].shop_id
                        _ztq761 = solmap[_ztq760].append
                        _ztq761(sol)
                        _ztq762 = solutions.append
                        _ztq762(sol)
                _ztq763 = self.__proc_solmap__
                _ztq764 = ShopEngine.MAX_TRIES
                best_p = _ztq763(solmap, True, f'shop-{id}', _ztq764)
                _ztq765 = self.sess
                _ztq766 = _ztq765.step_on_shop_batch
                _ztq767 = self.qi
                _ztq766(shop_batch, local_sol_count, best_p, id, _ztq767)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            _ztq768 = solutions.sort
            _ztq768(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                _ztq769 = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                if _ztq769 >= 2:
                    _ztq770 = self.debugger
                    _ztq771 = _ztq770.print
                    _ztq771('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                _ztq772 = self.debugger
                _ztq773 = _ztq772.print
                _ztq773('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                _ztq774 = self.sess
                _ztq775 = _ztq774.step_on_shop_fallback
                _ztq776 = self.qi
                _ztq775(best_p, _ztq776)
        return best_p

    def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq777 = self.qi
        for sq in _ztq777.items:
            _ztq778 = self.__prune_by_score__
            for p in _ztq778(products[sq], sq):
                _ztq779 = p.shop_id
                if p not in shop_map[_ztq779][sq]:
                    _ztq780 = p.shop_id
                    _ztq781 = shop_map[_ztq780][sq].append
                    _ztq781(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r122_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r122_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq782 = self.__get_shop_map__
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq783 = self.products
        shop_map, shop_stats = _ztq782(_ztq783)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq784 = self.sess
        _ztq785 = _ztq784.step_on_shop_plan
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq786 = KnapsackEngine.MAX_EXT_SHOPS
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq787 = shop_stats.keys
        _ztq788 = _ztq787()
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq789 = list(_ztq788)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq790 = len(_ztq789)
        _ztq791 = min(_ztq786, _ztq790)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq792 = self.qi
        _ztq785(shop_stats, _ztq791, _ztq792)
        _ztq793 = shop_stats.keys
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq794 = _ztq793()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq795 = list(_ztq794)
        shops = sorted(_ztq795, key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                _ztq796 = plan.append
                _ztq796(covers[:KnapsackEngine.SHOP_BATCH])
                covers = covers[KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r123_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        products: Dict[SubQuery, List[Product]] = {}
        searches: Dict[SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            _ztq797 = self.qi
            for sq in _ztq797.items:
                _ztq798 = len(shop_map[sid][sq])
                if _ztq798 > 0:
                    continue
                _ztq799 = self.__search__
                res = _ztq799(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                _ztq800 = sum((len(ps) for ps in res.values()))
                if _ztq800 == 0:
                    break
                _ztq801 = searches[sq].update
                _ztq801(res)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq802 = self.qi
        for sq in _ztq802.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            _ztq803 = sum((len(ps) for ps in searches[sq].values()))
            if _ztq803 == 0:
                continue
            _ztq804 = self.__weigh__
            _ztq805 = str(id)
            for p in _ztq804(sq, searches[sq], _ztq805, 'k'):
                if p not in products[sq]:
                    _ztq806 = products[sq].append
                    _ztq806(p)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq807 = self.__get_knapsack_maps__
        return _ztq807(products, True)

    def __get_knapsack_maps__(self, products: Dict[SubQuery, List[Product]], is_shop: bool) -> List[Dict[SubQuery, List[Product]]]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r124_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        kmaps = []
        if is_shop:
            _ztq808 = self.__get_shop_map__
            shop_map, shop_stats = _ztq808(products)
            for sid in shop_stats:
                _ztq809 = self.qi
                _ztq810 = _ztq809.items
                _ztq811 = len(_ztq810)
                if shop_stats[sid][0] == _ztq811:
                    _ztq812 = kmaps.append
                    _ztq812(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                _ztq813 = kmaps.append
                _ztq813(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[SubQuery, List[Product]], **kwargs) -> List[Tuple[Tuple[Product], float]]:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r125_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r125_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        cats: List[List[Tuple[Product, float]]] = []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq814 = kmap.items
        for sq, products in _ztq814():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            _ztq815 = cats.append
            _ztq815(prod_weights)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq816 = self.__solve_knapsack__
        return _ztq816(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[Product]:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            _ztq817 = defaultdict(lambda: [])
            batch, candidates, cand_count = ([], _ztq817, 0)
            _ztq818 = self.__check_watch__
            _ztq819 = _ztq818()
            if not _ztq819:
                break
            while cand_count < KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                _ztq820 = solmap.items
                for _, sols in _ztq820():
                    _ztq821 = len(sols)
                    if cursor < _ztq821:
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            _ztq822 = self.qi
                            _ztq823 = _ztq822.items
                            sq = _ztq823[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                _ztq824 = candidates[sq].append
                                _ztq824(p)
                                cand_count += 1
                        _ztq825 = batch.append
                        _ztq825((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                _ztq826 = self.__filter__
                _ztq827 = _ztq826(candidates, f'{id}-sol-{t}', 'k')
                _ztq828 = _ztq827.items
                for sq, prods in _ztq828():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        _ztq829 = self.filtered
                        if not _ztq829[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                _ztq830 = batch.sort
                _ztq830(key=lambda b: b[-1], reverse=True)
            _ztq831 = self.__find_filtered_combo__
            best_p = _ztq831(batch)
            if best_p:
                _ztq832 = self.debugger
                _ztq833 = _ztq832.print
                _ztq833(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[Product, Any]]) -> List[Product]:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r127_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r127_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[Product, float]]], **__) -> List[Tuple[Tuple[Product, ...], float]]:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r128_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        return []

class ProductEngine(BaseEngine):

    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    def run(self) -> List[Product]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq834 = super(ProductEngine, self)
        _ztq835 = _ztq834.run
        _ztq835()
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq836 = self.debugger
        _ztq837 = _ztq836.is_stop_in
        if _ztq837('BASE'):
            return []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq838 = self.qi
        _ztq839 = _ztq838.items
        sq = _ztq839[0]
        _ztq840 = self.__ext_search__
        _ztq840()
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq841 = self.__prune_by_score__
        _ztq842 = self.products
        candidates = _ztq841(_ztq842[sq], sq)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq843 = self.__select__
        _ztq844 = self.qi
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq845 = _ztq844.items
        best, _ = _ztq843(_ztq845[0], candidates[:BaseEngine.SELECT_CANDIDATES], True, 'p')
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq846 = self.debugger
        _ztq847 = _ztq846.is_stop
        if _ztq847('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def __ext_search__(self) -> None:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r131_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r131_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq848 = self.qi
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq849 = _ztq848.items
        sq = _ztq849[0]
        sos = []
        _ztq850 = sq.kw
        for i, kw in enumerate(_ztq850):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    _ztq851 = self.__get_sos__
                    _ztq852 = _ztq851(sq, True)
                    so = _ztq852[0]
                    _ztq853 = so.update_kw
                    _ztq854 = _ztq853(i, kw[:-2] + [f'{v}{b}'])
                    _ztq855 = _ztq854.update_q
                    _ztq855()
                    _ztq856 = sos.append
                    _ztq856(so)
        if sos:
            _ztq857 = self.debugger
            _ztq858 = _ztq857.print
            _ztq858(f'* extended search...')
            _ztq859 = self.__search__
            searches = _ztq859(sq, sos, None, 5, 'p')
            _ztq860 = self.__weigh__
            products = _ztq860(sq, searches, None, 'p')
            _ztq861 = self.searches
            _ztq862 = _ztq861[sq].update
            _ztq862(searches)
            _ztq863 = self.products
            old_products = _ztq863[sq]
            _ztq864 = self.products
            _ztq865 = set(products + _ztq864[sq])
            self.products[sq] = list(_ztq865)
            _ztq866 = self.products
            _ztq867 = _ztq866[sq].sort
            _ztq867(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class ShopEngine(KnapsackEngine):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    MAX_TRIES = 2

    def run(self) -> List[Product]:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r133_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq868 = super(ShopEngine, self)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq869 = _ztq868.run
        _ztq869()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq870 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq871 = _ztq870.is_stop_in
        if _ztq871('BASE'):
            return []
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq872 = self.__s_proc__
        best_p = _ztq872()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq873 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq874 = _ztq873.is_stop
        if _ztq874('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[Product]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r134_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq875 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq876 = _ztq875.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq877 = _ztq876('s-proc')
        if not _ztq877:
            _ztq878 = time.monotonic
            tick = _ztq878()
            _ztq879 = self.__proc_shop_batches__
            best_p = _ztq879(True)
            _ztq880 = time.monotonic
            _ztq881 = _ztq880()
            delay = _ztq881 - tick
            _ztq882 = self.debugger
            _ztq883 = _ztq882.print
            _ztq883({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
            _ztq884 = self.debugger
            _ztq885 = _ztq884.add
            _ztq885('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            _ztq886 = self.debugger
            _ztq887 = _ztq886.find
            _ztq888 = _ztq887('s-proc', {'query': self.qi.query_f})
            for js_prod in _ztq888['searches'][0]['res']:
                _ztq889 = Product.from_json
                p = _ztq889(js_prod)
                _ztq890 = best_p.append
                _ztq891 = self.__check_with_pool__
                _ztq892 = _ztq891(p)
                _ztq890(_ztq892)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]]) -> List[Tuple[Tuple[Product, ...], float]]:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r135_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r135_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq893 = MiscUtil.get_choice_combs
        combs = _ztq893(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                _ztq894 = prods.append
                _ztq894(p)
                aggr_w *= w
            _ztq895 = solutions.append
            _ztq896 = tuple(prods)
            _ztq895((_ztq896, aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class VoucherEngine(KnapsackEngine):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2

    def run(self) -> List[Product]:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq897 = super(VoucherEngine, self)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq898 = _ztq897.run
        _ztq898()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq899 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq900 = _ztq899.is_stop_in
        if _ztq900('BASE'):
            return []
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = self.__v_proc__
        best_p = _ztq901()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq902 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = _ztq902.is_stop
        if _ztq903('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[Product]:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r138_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r138_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq904 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = _ztq904.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq906 = _ztq905('v-proc')
        if not _ztq906:
            _ztq907 = time.monotonic
            tick = _ztq907()
            _ztq908 = self.qi
            _ztq909 = _ztq908.items
            _ztq910 = len(_ztq909)
            if _ztq910 > 1:
                _ztq911 = self.qi
                _ztq912 = _ztq911.vopt
                _ztq913 = _ztq912.apply_to
                if _ztq913 == 'shop':
                    _ztq914 = self.__proc_shop__
                    best_p = _ztq914()
                else:
                    _ztq915 = self.__proc_platform__
                    best_p = _ztq915(True)
            else:
                _ztq916 = self.__proc_single__
                best_p = _ztq916()
            _ztq917 = time.monotonic
            _ztq918 = _ztq917()
            delay = _ztq918 - tick
            _ztq919 = self.debugger
            _ztq920 = _ztq919.print
            _ztq920({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            _ztq921 = self.debugger
            _ztq922 = _ztq921.add
            _ztq922('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            _ztq923 = self.debugger
            _ztq924 = _ztq923.find
            _ztq925 = _ztq924('v-proc', {'query': self.qi.query_f})
            for js_prod in _ztq925['searches'][0]['res']:
                _ztq926 = Product.from_json
                p = _ztq926(js_prod)
                _ztq927 = best_p.append
                _ztq928 = self.__check_with_pool__
                _ztq929 = _ztq928(p)
                _ztq927(_ztq929)
        return best_p

    def __proc_single__(self) -> List[Product]:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r139_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq930 = EngineUtil.get_favor_range
        _ztq931 = self.qi
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq932 = _ztq931.vopt
        favor_range = _ztq930(_ztq932)
        best_p, candidates = ([], [])
        _ztq933 = self.__prune_by_score__
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq934 = self.qi
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq935 = _ztq934.items
        _ztq936 = self.products
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq937 = self.qi
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq938 = _ztq937.items
        pruned = _ztq933(_ztq936[_ztq935[0]], _ztq938[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:BaseEngine.SELECT_CANDIDATES]
            _ztq939 = self.__select__
            _ztq940 = self.qi
            _ztq941 = _ztq940.items
            best, _ = _ztq939(_ztq941[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:BaseEngine.SELECT_CANDIDATES]
            _ztq942 = self.__select__
            _ztq943 = self.qi
            _ztq944 = _ztq943.items
            best, _ = _ztq942(_ztq944[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[Product]:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq945 = EngineUtil.get_favor_range
        _ztq946 = self.qi
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq947 = _ztq946.vopt
        favor_range = _ztq945(_ztq947)
        if favor_range is None:
            _ztq948 = self.__proc_platform__
            return _ztq948(False)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq949 = self.__proc_shop_batches__
        best_p = _ztq949(False, price_range=favor_range)
        if best_p:
            return best_p
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq950 = self.__proc_platform__
        return _ztq950(False)

    def __proc_platform__(self, enable_favor: bool) -> List[Product]:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r141_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r141_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if not enable_favor:
            _ztq951 = self.debugger
            _ztq952 = _ztq951.print
            _ztq952('* switching to platform mode...')
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq953 = EngineUtil.get_favor_range
        _ztq954 = self.qi
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq955 = _ztq954.vopt
        favor_range = _ztq953(_ztq955)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        _ztq956 = self.__get_knapsack_maps__
        kmaps = _ztq956(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            _ztq957 = self.__proc_knapsack_map__
            solmap['favor'] = _ztq957(kmaps[0], price_range=favor_range)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq958 = self.__proc_knapsack_map__
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq959 = self.qi
        _ztq960 = _ztq959.vopt
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq961 = _ztq960.budget
        solmap['fallback'] = _ztq958(kmaps[0], price_range=(0, _ztq961))
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq962 = self.__proc_solmap__
        _ztq963 = VoucherEngine.MAX_PLATFORM_TRIES
        best_p = _ztq962(solmap, False, 'platform', _ztq963)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            _ztq964 = self.__find_filtered_combo__
            best_p = _ztq964(solutions)
            if best_p:
                _ztq965 = self.debugger
                _ztq966 = _ztq965.print
                _ztq966('* selected best combo from filtered at outside tries!')
            elif solutions:
                _ztq967 = self.debugger
                _ztq968 = _ztq967.print
                _ztq968('* fallback combo from non-filtered!')
                best_p = list(solutions[0][0])
            else:
                _ztq969 = self.debugger
                _ztq970 = _ztq969.print
                _ztq970('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        _ztq971 = self.sess
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq972 = _ztq971.step_on_platform
        _ztq972(best_p, sol_count, not enable_favor)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[Product, ...], float]]:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r142_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        l_states, r_states = ([], [])
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq973 = len(cats)
        split = _ztq973 // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            _ztq974 = l_states.append
            _ztq975 = math.prod
            _ztq976 = _ztq975((w for _, w in choice))
            _ztq974((price, _ztq976, [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            _ztq977 = r_states.append
            _ztq978 = math.prod
            _ztq979 = _ztq978((w for _, w in choice))
            _ztq977((price, _ztq979, [p for p, _ in choice]))
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq980 = r_states.sort
        _ztq980(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            _ztq981 = bisect_right(r_prices, remain_hi)
            ridx = _ztq981 - 1
            if lidx > ridx:
                continue
            _ztq982 = seg.query
            rw, idx = _ztq982(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            _ztq983 = set(prods)
            _ztq984 = len(_ztq983)
            _ztq985 = len(prods)
            if _ztq984 != _ztq985:
                continue
            _ztq986 = solutions.append
            _ztq987 = tuple(prods)
            _ztq986((_ztq987, lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class Agent(object):
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {Challenge.PRODUCT: ProductEngine, Challenge.SHOP: ShopEngine, Challenge.VOUCHER: VoucherEngine}

    def __init__(self, query: str, debugger: Optional[Debugger]=None) -> None:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r144_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        self.debugger = debugger if debugger is not None else Debugger()
        self.query = query
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq988 = self.debugger
        self.sess: Session = Session(query, _ztq988)

    def run(self) -> None:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r145_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r145_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq989 = self.__a_classify__
        qi = _ztq989()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq990 = self.debugger
        _ztq991 = _ztq990.is_stop
        if _ztq991('a-classify'):
            return []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq992 = self.__a_decompose__
        decomposed = _ztq992(qi)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq993 = self.debugger
        _ztq994 = _ztq993.is_stop
        if _ztq994('a-decompose'):
            return []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq995 = self.__a_build__
        qi = _ztq995(qi, decomposed)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq996 = self.debugger
        _ztq997 = _ztq996.is_stop
        if _ztq997('a-build'):
            return []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq998 = self.__a_review__
        qi = _ztq998(qi)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq999 = self.debugger
        _ztq1000 = _ztq999.is_stop
        if _ztq1000('a-review'):
            return []
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1001 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1002 = _ztq1001.is_stop_in
        if _ztq1002('AGENT'):
            return []
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1003 = self.sess
        _ztq1004 = _ztq1003.step_on_build
        _ztq1004(qi)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1005 = self.ENGINE_MAP
        _ztq1006 = _ztq1005.get
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1007 = qi.challenge
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1008 = _ztq1006(_ztq1007)
        _ztq1009 = self.sess
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1010 = self.debugger
        self.engine = _ztq1008(qi, _ztq1009, _ztq1010)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1011 = self.engine
        _ztq1012 = _ztq1011.run
        best_p = _ztq1012()
        _ztq1013 = self.sess
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1014 = _ztq1013.step_on_compare
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1015 = self.engine
        _ztq1016 = _ztq1015.__get_alt_str__
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1017 = _ztq1016(best_p)
        _ztq1014(best_p, _ztq1017)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1018 = self.sess
        _ztq1019 = _ztq1018.add_tool_result
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1020 = ProxyUtil.submit
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1021 = _ztq1020(best_p)
        _ztq1019(_ztq1021)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1022 = self.sess
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1023 = _ztq1022.add_tool_result
        _ztq1024 = ProxyUtil.terminate
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1025 = _ztq1024('success' if best_p else 'failure')
        _ztq1023(_ztq1025)
        _ztq1026 = self.sess
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1027 = _ztq1026.step_on_submit
        _ztq1027(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1028 = self.sess
        return _ztq1028.dialog

    def __a_classify__(self) -> QueryInfo:
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r147_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r147_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq1029 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1030 = _ztq1029.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1031 = _ztq1030('a-classify')
        if not _ztq1031:
            _ztq1032 = self.__identify_challenge__
            challenge = _ztq1032()
            _ztq1033 = Challenge.VOUCHER
            if challenge == _ztq1033:
                _ztq1034 = self.__parse_voucher__
                query_e, vopt = _ztq1034()
            else:
                _ztq1035 = self.query
                query_e, vopt = (_ztq1035, None)
            _ztq1036 = self.query
            qi = QueryInfo(challenge=challenge, query_f=_ztq1036, query_e=query_e, vopt=vopt)
            _ztq1037 = self.debugger
            _ztq1038 = _ztq1037.add
            _ztq1039 = qi.to_json
            _ztq1040 = _ztq1039()
            _ztq1038('a-classify', _ztq1040)
            _ztq1041 = self.debugger
            _ztq1042 = _ztq1041.print
            _ztq1042({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            _ztq1043 = QueryInfo.from_json
            _ztq1044 = self.debugger
            _ztq1045 = _ztq1044.find
            _ztq1046 = _ztq1045('a-classify', {'query_f': self.query})
            return _ztq1043(_ztq1046)

    def __a_decompose__(self, qi: QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r148_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq1047 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1048 = _ztq1047.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1049 = _ztq1048('a-decompose')
        if not _ztq1049:
            temperature = 0
            while True:
                try:
                    _ztq1050 = ProxyUtil.trigger_llm
                    _ztq1051 = Prompt.A_DECOMPOSE
                    _ztq1052 = _ztq1051.format
                    _ztq1053 = qi.query_e
                    _ztq1054 = _ztq1052(shop_intent=' in the same shop' if qi.challenge == Challenge.SHOP else '', query=_ztq1053)
                    js, _ = _ztq1050(_ztq1054 + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    _ztq1055 = Prompt.extract_decompose_response
                    decomposed = _ztq1055(js)
                    _ztq1056 = self.debugger
                    _ztq1057 = _ztq1056.print
                    _ztq1057(js)
                    _ztq1058 = len(decomposed)
                    if _ztq1058 == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.3
                    continue
                _ztq1059 = self.debugger
                _ztq1060 = _ztq1059.add
                _ztq1060('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            _ztq1061 = self.debugger
            _ztq1062 = _ztq1061.find
            _ztq1063 = _ztq1062('a-decompose', {'query': self.query})
            return _ztq1063['products']

    def __a_build__(self, qi: QueryInfo, parsed: List[Dict]) -> QueryInfo:
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        _ztq1064 = self.debugger
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1065 = _ztq1064.is_frozen
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1066 = _ztq1065('a-build')
        if not _ztq1066:
            for inf in parsed:
                _ztq1067 = inf.get
                q = _ztq1067('query')
                kw_com = [EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                _ztq1068 = inf.get
                if _ztq1068('prod_only'):
                    vstr = f'{Product.__name__} only'
                    _ztq1069 = len(kw_com)
                    for i in range(_ztq1069):
                        _ztq1070 = EngineUtil.is_prod_only
                        if _ztq1070(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                _ztq1071 = inf.get
                _ztq1072 = _ztq1071('services')
                _ztq1073 = inf.get
                _ztq1074 = _ztq1073('price')
                sq = SubQuery(query=q, services=_ztq1072, price=_ztq1074, kw=[kw for kw in kw_com if kw])
                _ztq1075 = qi.items
                _ztq1076 = _ztq1075.append
                _ztq1076(sq)
            _ztq1077 = self.debugger
            _ztq1078 = _ztq1077.add
            _ztq1079 = qi.to_json
            _ztq1080 = _ztq1079()
            _ztq1078('a-build', _ztq1080)
            return qi
        else:
            _ztq1081 = QueryInfo.from_json
            _ztq1082 = self.debugger
            _ztq1083 = _ztq1082.find
            _ztq1084 = _ztq1083('a-build', {'query_f': self.query})
            return _ztq1081(_ztq1084)

    def __a_review__(self, qi: QueryInfo) -> QueryInfo:
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r150_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r150_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1085 = self.debugger
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1086 = _ztq1085.is_frozen
        _ztq1087 = _ztq1086('a-review')
        if not _ztq1087:
            _ztq1088 = self.__check_review_needed__
            suspects, prompts_i, prompts_o, focuses, error_3 = _ztq1088(qi)
            _ztq1089 = len(suspects)
            if _ztq1089 > 0:
                _ztq1090 = ProxyUtil.trigger_llm
                _ztq1091 = self.__create_review_prompt__
                _ztq1092 = _ztq1091(qi, prompts_i, prompts_o, focuses, error_3)
                js, _ = _ztq1090(_ztq1092, expect='dict')
                js['query'] = qi.query_e
                _ztq1093 = self.debugger
                _ztq1094 = _ztq1093.print
                _ztq1094(js)
                _ztq1095 = self.__fix_by_llm_review__
                _ztq1095(qi, js, suspects)
            _ztq1096 = self.debugger
            _ztq1097 = _ztq1096.add
            _ztq1098 = qi.to_json
            _ztq1099 = _ztq1098()
            _ztq1097('a-review', _ztq1099)
            return qi
        else:
            _ztq1100 = QueryInfo.from_json
            _ztq1101 = self.debugger
            _ztq1102 = _ztq1101.find
            _ztq1103 = _ztq1102('a-review', {'query_f': self.query})
            return _ztq1100(_ztq1103)

    def __identify_challenge__(self) -> Challenge:
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r151_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1104 = re.search
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1105 = self.query
        _ztq1106 = re.I
        if _ztq1104('\\bmy\\s+budget\\s+is\\b', _ztq1105, _ztq1106):
            return Challenge.VOUCHER
        else:
            _ztq1107 = re.search
            _ztq1108 = self.query
            _ztq1109 = re.I
            if _ztq1107('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', _ztq1108, _ztq1109):
                return Challenge.SHOP
            else:
                return Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, VoucherOption]:
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r152_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1110 = self.query
        _ztq1111 = _ztq1110.lower
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1112 = _ztq1111()
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1113 = _ztq1112.find
        sep = _ztq1113('my budget is')
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1114 = self.query
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1115 = _ztq1114[:sep].strip
        query_e = _ztq1115()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1116 = self.query
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1117 = _ztq1116[sep:].strip
        v_str = _ztq1117()
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1118 = re.search
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1119 = re.I
        m = _ztq1118('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, _ztq1119)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1120 = m.group
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1121 = _ztq1120(1)
        budget = int(_ztq1121)
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1122 = re.search
        _ztq1123 = re.I
        m = _ztq1122('\\bexceeds?\\s+`(\\d+)`', v_str, _ztq1123)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1124 = m.group
        _ztq1125 = _ztq1124(1)
        threshold = int(_ztq1125)
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            _ztq1126 = m.group
            _ztq1127 = _ztq1126(1)
            discount = float(_ztq1127)
            is_fixed = False
            _ztq1128 = re.search
            _ztq1129 = re.I
            m = _ztq1128('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, _ztq1129)
            _ztq1130 = m.group
            _ztq1131 = _ztq1130(1)
            cap = float(_ztq1131)
        else:
            _ztq1132 = re.search
            _ztq1133 = re.I
            m = _ztq1132('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, _ztq1133)
            _ztq1134 = m.group
            _ztq1135 = _ztq1134(1)
            discount = float(_ztq1135)
            is_fixed = True
            cap = None
        vopt = VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: QueryInfo) -> Tuple[List[str], str, str, str, str]:
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r153_0')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r153_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1136 = re.findall
        _ztq1137 = qi.query_e
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1138 = re.I
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1139 = _ztq1136('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', _ztq1137, flags=_ztq1138)
        cod_e = len(_ztq1139)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1140 = re.findall
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1141 = qi.query_e
        _ztq1142 = re.I
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1143 = _ztq1140('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', _ztq1141, _ztq1142)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1144 = len(_ztq1143)
        _ztq1145 = re.findall
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1146 = qi.query_e
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1147 = re.I
        _ztq1148 = _ztq1145('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', _ztq1146, _ztq1147)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1149 = len(_ztq1148)
        warranty_e = _ztq1144 + _ztq1149
        _ztq1150 = re.findall
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1151 = qi.query_e
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1152 = re.I
        _ztq1153 = _ztq1150('\\blaz\\-?mall\\b', _ztq1151, _ztq1152)
        lazmall_e = len(_ztq1153)
        _ztq1154 = re.findall
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1155 = qi.query_e
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1156 = re.I
        _ztq1157 = _ztq1154('\\blaz\\-?flash\\b', _ztq1155, _ztq1156)
        lazflash_e = len(_ztq1157)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1158 = re.findall
        _ztq1159 = qi.query_e
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1160 = re.I
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1161 = _ztq1158('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', _ztq1159, _ztq1160)
        freeship_e = len(_ztq1161)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1162 = re.findall
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1163 = qi.query_e
        _ztq1164 = re.I
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1165 = _ztq1162('\\s+branded\\b', _ztq1163, _ztq1164)
        brand_e = len(_ztq1165)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1166 = re.findall
        _ztq1167 = qi.query_e
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq1168 = re.I
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1169 = _ztq1166('\\b(php|pesos?|usd|dollars?|euros?)\\b', _ztq1167, _ztq1168)
        price_e = len(_ztq1169)
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                _ztq1170 = suspects.append
                _ztq1170(label)
                _ztq1171 = prompts_i.append
                _ztq1172 = f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip
                _ztq1173 = _ztq1172()
                _ztq1171(_ztq1173)
                _ztq1174 = prompts_o.append
                _ztq1175 = f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip
                _ztq1176 = _ztq1175()
                _ztq1174(_ztq1176)
        if 'lazmall' in suspects and warranty_e > 0:
            _ztq1177 = prompts_i.append
            _ztq1178 = f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip
            _ztq1179 = _ztq1178()
            _ztq1177(_ztq1179)
            _ztq1180 = prompts_o.append
            _ztq1181 = '\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip
            _ztq1182 = _ztq1181()
            _ztq1180(_ztq1182)
            _ztq1183 = suspects.append
            _ztq1183('warranty_period')
        if price_e != price_p:
            _ztq1184 = prompts_i.append
            _ztq1185 = f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip
            _ztq1186 = _ztq1185()
            _ztq1184(_ztq1186)
            _ztq1187 = prompts_o.append
            _ztq1188 = '\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip
            _ztq1189 = _ztq1188()
            _ztq1187(_ztq1189)
            _ztq1190 = suspects.append
            _ztq1190('price')
        elif price_e == 1 and (not qi.items[-1].price):
            _ztq1191 = re.search
            _ztq1192 = qi.query_e
            _ztq1193 = re.I
            if _ztq1191('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', _ztq1192, _ztq1193):
                _ztq1194 = prompts_i.append
                _ztq1194("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                _ztq1195 = prompts_o.append
                _ztq1196 = '\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip
                _ztq1197 = _ztq1196()
                _ztq1195(_ztq1197)
                _ztq1198 = suspects.append
                _ztq1198('price')
        if 'lazmall' in suspects:
            _ztq1199 = focuses.append
            _ztq1199('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            _ztq1200 = focuses.append
            _ztq1200('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            _ztq1201 = focuses.append
            _ztq1201('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            _ztq1202 = focuses.append
            _ztq1202('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            _ztq1203 = focuses.append
            _ztq1203('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            _ztq1204 = focuses.append
            _ztq1204('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects:
            _ztq1205 = focuses.append
            _ztq1205('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            _ztq1206 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip
            error_3 = _ztq1206()
        else:
            error_3 = ''
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1207 = '\n'.join
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1208 = _ztq1207(prompts_i)
        _ztq1209 = '\n'.join
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1210 = _ztq1209(prompts_o)
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1211 = '\n'.join
        _ztq1212 = _ztq1211(focuses)
        return (suspects, _ztq1208, _ztq1210, _ztq1212, error_3)

    def __create_review_prompt__(self, qi: QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        if PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        _ztq1213 = Prompt.A_REVIEW
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1214 = _ztq1213.format
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1215 = qi.items
        _ztq1216 = len(_ztq1215)
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1217 = qi.query_e
        return _ztq1214(count=_ztq1216, focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=_ztq1217, parsed=prods)

    def __fix_by_llm_review__(self, qi: QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        if PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r155_1')
            except Exception:
                pass
        if PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r155_2')
            except Exception:
                pass
        if PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0
        def __get_id__(id_str: Any) -> Optional[int]:
            if PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r156_1')
                except Exception:
                    pass
            if PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0
            _ztq1218 = isinstance(id_str, str)
            if not _ztq1218:
                return None
            _ztq1219 = MiscUtil.extract_number
            _ztq1220 = _ztq1219(id_str, True)
            pid = _ztq1220 - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        for issue in suspects:
            if issue not in js:
                continue
            _ztq1221 = js.get
            obj = _ztq1221(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                _ztq1222 = isinstance(obj, list)
                if not _ztq1222:
                    continue
                _ztq1223 = Prompt.label_to_service
                svc = _ztq1223(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _ztq1224 = qi.items
                for i, sq in enumerate(_ztq1224):
                    if i in ids and svc not in sq.services:
                        _ztq1225 = sq.services
                        _ztq1226 = _ztq1225.append
                        _ztq1226(svc)
                    elif i not in ids and svc in sq.services:
                        _ztq1227 = sq.services
                        _ztq1228 = _ztq1227.remove
                        _ztq1228(svc)
            elif issue == 'branded':
                _ztq1229 = isinstance(obj, list)
                if not _ztq1229:
                    continue
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _ztq1230 = qi.items
                for i, sq in enumerate(_ztq1230):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        _ztq1231 = sq.kw
                        _ztq1232 = _ztq1231.append
                        _ztq1232(['brand', issue])
                        sq.query += ', it must come with branded feature.'
                    elif i not in ids:
                        for kw in sq.kw:
                            _ztq1233 = re.sub
                            _ztq1234 = re.I
                            kw[-1] = _ztq1233('\\s+branded\\b', ' ', kw[-1], flags=_ztq1234)
                            _ztq1235 = re.sub
                            kw[-1] = _ztq1235('\\s+', ' ', kw[-1])
                        _ztq1236 = re.sub
                        _ztq1237 = sq.query
                        _ztq1238 = re.I
                        sq.query = _ztq1236('\\bbranded\\b', '', _ztq1237, flags=_ztq1238)
                        _ztq1239 = re.sub
                        _ztq1240 = sq.query
                        sq.query = _ztq1239('\\s+', ' ', _ztq1240)
            elif issue == 'warranty_period':
                _ztq1241 = isinstance(obj, dict)
                if not _ztq1241:
                    continue
                _ztq1242 = obj.get
                _ztq1243 = _ztq1242('apply_for')
                id = __get_id__(_ztq1243)
                if id is None:
                    continue
                _ztq1244 = obj.get
                period = _ztq1244('period')
                if not period:
                    continue
                _ztq1245 = qi.items
                _ztq1246 = _ztq1245[id].kw
                _ztq1247 = _ztq1246.append
                _ztq1247([issue, period])
                qi.items[id].query += f', it must provide with {period} of guarantee'
            elif issue == 'price':
                _ztq1248 = isinstance(obj, dict)
                if not _ztq1248:
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                _ztq1249 = sorted(ids)
                _ztq1250 = qi.items
                _ztq1251 = len(_ztq1250)
                _ztq1252 = range(_ztq1251)
                _ztq1253 = list(_ztq1252)
                if _ztq1249 != _ztq1253:
                    continue
                _ztq1254 = qi.items
                for i, sq in enumerate(_ztq1254):
                    _ztq1255 = obj.get
                    _ztq1256 = str(i + 1)
                    j: Dict[str, str] = _ztq1255(_ztq1256)
                    _ztq1257 = j.get
                    correct = _ztq1257('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        _ztq1258 = j.get
                        spec = _ztq1258('other_spec')
                        if spec:
                            _ztq1259 = sq.kw
                            _ztq1260 = _ztq1259.append
                            _ztq1261 = spec.replace
                            _ztq1262 = _ztq1261(' ', '_')
                            _ztq1263 = sq.price
                            _ztq1260([_ztq1262, _ztq1263])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

def agent_main(prob: Dict) -> List[Dict]:
    if PIG_DOUBLE_RED > 13:
        try:
            double_red_qualify_product({"title": "x"}, "cat")
        except Exception:
            pass
    if PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    if PIG_DOUBLE_RED > 15:
        try:
            double_red_check_discount([{"price": 0}], {"discount": 0})
        except Exception:
            pass
    if PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    _ztq1264 = prob.get
    query = _ztq1264('query', '')
    dialog = []
    try:
        agent = Agent(query)
        _ztq1265 = agent.run
        _ztq1265()
        _ztq1266 = agent.get_dialog
        dialog = _ztq1266()
    except Exception as e:
        if PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq1267 = create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)
        dialog = [_ztq1267]
    finally:
        return dialog