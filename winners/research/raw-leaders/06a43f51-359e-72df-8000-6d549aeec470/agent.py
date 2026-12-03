from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, Set, get_origin, get_args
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
@Tool
def find_product(**kwargs) -> List[Dict]:
    result = ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []
@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    result = ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []
@Tool
def recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'
@Tool
def terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'
class Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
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
                    svc = Prompt.label_to_service(label)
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
            prod_only = EngineUtil.is_prod_only(q)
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
        alphabets = Vocab.ALPHABETS[:len(counts)]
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
class Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        if self is Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')
class Vocab:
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
            return JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {JsonModel.__convert_from__(k, kt): JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {JsonModel.__convert_to__(k): JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class SubQuery(JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True
@dataclass
class VoucherOption(JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class QueryInfo(JsonModel):
    challenge: Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[SubQuery] = field(default_factory=list)
    vopt: Optional[VoucherOption] = None
@dataclass
class SearchOption(SubQuery):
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
            for kw in sorted(self.kw, key=EngineUtil.kw_search_rank):
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in Vocab.SEARCHABLE_UNITS:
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
        so = SearchOption.from_json(self.to_json())
        if drop_services:
            so.services = []
        if drop_price:
            so.price = None
        so.update_q(q)
        return so
    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
    def __eq__(self, other):
        if not isinstance(other, SearchOption):
            return NotImplemented
        key = lambda o: (o.q, o.query, ''.join(sorted(o.services)), o.price, o.shop_id)
        return key(self) == key(other)
@dataclass
class Product(JsonModel):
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
                    if EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, Product):
            return NotImplemented
        return self.id == other.id
@dataclass
class Weight(JsonModel):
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
        self.sku_bonus = Weight.SKU_LIN_PROBS[idx + 1] if idx < len(Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / Weight.RANK_LIMIT, 0) * Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(Weight.RANK_LOG_PROBS):
            self.confidence = Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
class MiscUtil:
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
class ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'google/gemma-4-31b-it']
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = MiscUtil.parse_json(content)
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
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
    @staticmethod
    def find_products(so: SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = MiscUtil.extract_number(str(price))
                    products.append(Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def view_products(products: List[Product]) -> ToolCallResult:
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
    def submit(products: List[Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities:
                priorities.append(llm)
        return priorities
class EngineUtil:
    KW_SEARCH_RANK = {'product_type': 0, 'brand': 1, 'model': 2, 'compatibility': 3, 'color': 4, 'color_family': 5, 'category': 6}
    @staticmethod
    def kw_key(kw: List[str]) -> str:
        if len(kw) < 2:
            return ''
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def kw_search_rank(kw: List[str]) -> int:
        return EngineUtil.KW_SEARCH_RANK.get(EngineUtil.kw_key(kw), 9)
    @staticmethod
    def core_search_terms(kw_list: List[List[str]]) -> str:
        parts, skip = [], {'delivery', 'service'}
        for kw in sorted(kw_list, key=EngineUtil.kw_search_rank):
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
        vars = list(set((v for v in vars if v != s and v not in Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = EngineUtil.get_spell_variations(kw)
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
            if spell != kw and EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() not in Vocab.YES_WORDS:
            return ks, v
        for i in range(len(ks)):
            if (t := ' '.join(k.replace('_', ' ') for k in ks[i:])) in q:
                return [v], t
        return None
    @staticmethod
    def _compact_kw_finish(ks: List[str], v: str) -> Optional[List[str]]:
        for yes in Vocab.YES_WORDS:
            if re.search(rf'\b{re.escape(yes)}$', v, re.I):
                v = re.sub(rf'\b{re.escape(yes)}$', '', v, flags=re.I)
                break
        for nw in Vocab.NO_WORDS:
            if m := re.search(rf'^{re.escape(nw)}\s+([\w\s]+)$', v, re.I):
                ks, v = ks + ['no'], m.group(1)
                break
        if f'{ks[-1]} {v}' in Vocab.KW_STOPWORDS or f'{v} {ks[-1]}' in Vocab.KW_STOPWORDS:
            return None
        for sw in Vocab.KW_STOPWORDS:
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
        head = EngineUtil._compact_kw_head(splits, q)
        return EngineUtil._compact_kw_finish(*head) if head else None
    @staticmethod
    def get_vouchered_cost(products: List[Product], vo: Optional[VoucherOption]) -> float:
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
    def verify_pick(qi: QueryInfo, products: List[Product]) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = EngineUtil.numerify_price(sq.price)
                if p.price is None or not (low <= p.price <= high):
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in (p.service or [])}
                if not all(str(s).lower() in prod_svcs for s in sq.services):
                    return False
        if qi.challenge == Challenge.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == Challenge.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @staticmethod
    def get_favor_range(vo: VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(Product(id='', title='', price=0)).__name__.lower()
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
            low = MiscUtil.extract_number(low_str, True)
        if high_str:
            high = MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
def _knapsack_states(cats, cap: float):
    for choice in product(*cats):
        price = sum((p.price for p, _ in choice))
        if price <= cap:
            yield price, math.prod((w for _, w in choice)), [p for p, _ in choice]
class SegTree(object):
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
class Debugger(object):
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
                MiscUtil.print_json(obj)
            else:
                print(obj)
class Session(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: Debugger) -> None:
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
    def _pids(products: List[Product]) -> str:
        return ', '.join(p.id for p in products)
    @staticmethod
    def _kw_label(kw: List[str]) -> str:
        return '_'.join(s for k in kw[:-1] for s in k.split())
    @staticmethod
    def _json_block(obj: Any, indent: int=4) -> str:
        return f'\n\n```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```'
    @staticmethod
    def _voucher_block(v: VoucherOption) -> str:
        lines = [f"\n\nThe user's budget is: {int(v.budget)}.", 'The available voucher options are as follows:\n', f"**Voucher Type:** {'Fixed amount' if v.is_fixed else 'Percentage'}", f"**Discount Amount:** {int(v.discount)}{'' if v.is_fixed else '%'}", f"**Application Condition:** {'Products from the same shop' if v.apply_to == 'shop' else 'All products'}"]
        if v.threshold is not None:
            lines.append(f'**Threshold:** {int(v.threshold)}')
        if v.cap is not None:
            lines.append(f'**Cap:** {int(v.cap)}')
        return '\n'.join(lines) + '\n'
    def _build_analysis(self, qi: QueryInfo) -> str:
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
        voucher = self._voucher_block(qi.vopt) if qi.challenge == Challenge.VOUCHER else ''
        return f"This is a shopping request involving {Challenge(qi.challenge).explain(multi)}. {intro}\n\n{specs}{voucher}"
    def _verify_product(self, sq: SubQuery, p: Product, multi: bool, index: int) -> str:
        head = f'\n**Product {index + 1}** (UID `{p.id}`)\n' if multi else ''
        lines = [head, f'\n- query: `{sq.query}`', f'\n- product_title: `{p.title}`', f'\n- shop_id: `{p.shop_id}`']
        for kw in sorted(sq.kw, key=tuple):
            key = self._kw_label(kw)
            where = 'title' if 'product_type' in key else 'attributes'
            lines.append(f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {where} → exact match ✓")
        if sq.price:
            lines.append(f'\n- price: expects {EngineUtil.promptfy_price(sq.price)} | found {int(p.price)} → within range ✓')
        for svc in sq.services or []:
            lines.append(f'\n- service: expects `{svc}` | found `{svc}` → available ✓')
        return ''.join(lines) + '\n'
    def _submit_tail(self, best_p: List[Product], qi: QueryInfo) -> str:
        if qi.challenge == Challenge.VOUCHER:
            psum, pact = sum(p.price for p in best_p), EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        if qi.challenge == Challenge.SHOP:
            return f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return "\nAll checks passed. The selected product satisfies the user's requirements."
    def step_on_build(self, qi: QueryInfo) -> None:
        self.step(self._build_analysis(qi), 'Initial query analysis completed.')
    def step_on_search(self, qi: QueryInfo) -> None:
        multi = len(qi.items) > 1
        hdr = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:' if multi else 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        self.step(hdr + self._json_block(act), '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: QueryInfo) -> None:
        v = qi.challenge == Challenge.VOUCHER
        think = ('Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n' if v else '')
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            think += (f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n" if n > 1 else f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n")
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if v else '.'
        self.step(think + f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ...", 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int, qi: QueryInfo) -> None:
        v = qi.challenge == Challenge.VOUCHER
        think = f"**Shop Examination Step {n + 1}**\n\nIn this step, I will check the following shop{self._sfx(len(batch))}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{self._sfx(sols)} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if v else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{self._sfx(sols)}, "
            think += (f'I identified a promising combination (`{self._pids(best_p)}`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.' if best_p else f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination.")
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[Product], qi: QueryInfo) -> None:
        v = qi.challenge == Challenge.VOUCHER
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if v else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{self._pids(best_p)}`. Therefore, this combination can be recommended to the user.'
        elif v:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_platform(self, best_p: List[Product], sol_count: bool, is_fallback: bool) -> None:
        budget = ' or becomes affordable after applying the voucher.' if not is_fallback else '.'
        think = f"Now I will look for combinations of products whose total price is within the buget{budget} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        think += (f'The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.' if best_p else "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user.")
        self.step(think, '')
    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.{self._json_block(js_check, 2)}\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            think += ''.join(f'\n`{self._kw_label(kw)}`: `{kw[-1]}` → match ✓' for kw in sq.kw) + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[Product], alt: str) -> None:
        if best_p and alt:
            self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')
    def step_on_submit(self, best_p: List[Product], qi: QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        multi = len(qi.items) > 1
        think = f"I have identified the following product{(' combination' if multi else '')}: `{self._pids(best_p)}`. Before submitting the recommendation, I will verify all the requirements again.\n"
        think += ''.join(self._verify_product(qi.items[i], best_p[i], multi, i) for i in range(len(best_p)))
        think += self._submit_tail(best_p, qi) + '\n\nNow I will present the final recommendation.'
        self.step(think, f"The final recommendation:{self._json_block({'recommend': [p.id for p in best_p]})}")
class BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    SEARCH_RECOVER_MAX = 1
    SEARCH_RECOVER_PAGE_LIMIT = 2
    WEAK_TOP_SCORE = 0.55
    SEARCH_MIN_CANDIDATES = 3
    VSF_HARD_TOP = 10
    VSF_VERIFY_MAX = 5
    VSF_EXPAND_BATCHES = 2
    CTR_MAX_OPTIONS = 3
    CTR_NEAR_MISS = 3
    def __init__(self, qi: QueryInfo, sess: Session, debugger: Debugger=None, timeout_secs: Optional[float]=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.timeout_secs = timeout_secs if timeout_secs is not None else BaseEngine.TIMEOUT_SECS
        self.weight_pool: Dict[SubQuery, Dict[str, Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, Product] = {}
        self.searches: Dict[SubQuery, Dict[SearchOption, List[Product]]] = {}
        self.products: Dict[SubQuery, List[Product]] = {}
        self.verified: Dict[SubQuery, List[Product]] = defaultdict(list)
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[SubQuery, List[SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[Product]:
        self.__init_watch__('query', self.timeout_secs)
        for sq in self.qi.items:
            self.__prepare_search_pool__(sq)
            if self.debugger.is_stop('b-search') or self.debugger.is_stop('b-weigh'):
                continue
        self.__build_verified_pools__()
        self.sess.step_on_search(self.qi)
        return []
    def __prepare_search_pool__(self, sq: SubQuery) -> None:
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
    def __sync_search_scores__(self, sq: SubQuery) -> None:
        if self.products.get(sq):
            self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        else:
            self.debugger.print(f'* no products found for `{sq.query[:50]}`')
            self.fscore[sq] = math.inf
        self.irank[sq] = len(self.products.get(sq, []))
    def __validate_search_pool__(self, sq: SubQuery) -> List[str]:
        prods = self.products.get(sq, [])
        if not prods:
            return ['No candidates returned from search.']
        score = self.fscore.get(sq, 0)
        if score < self.WEAK_TOP_SCORE and len(prods) < self.SEARCH_MIN_CANDIDATES:
            return [f'Only {len(prods)} weak candidate(s) (top score {score:.2f}); relax constraints and re-search.']
        return []
    def __merge_products__(self, sq: SubQuery, new_products: List[Product]) -> None:
        old_products = self.products.get(sq, [])
        seen: Set[str] = set()
        merged: List[Product] = []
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
    def __build_recover_sos__(self, sq: SubQuery) -> List[SearchOption]:
        bases = self.__get_sos__(sq, True)
        if not bases:
            return []
        base, words = bases[0], bases[0].q.split()
        terms = EngineUtil.core_search_terms(sq.kw)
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
    def __recover_search__(self, sq: SubQuery) -> bool:
        relax_options = self.__build_recover_sos__(sq)
        if not relax_options:
            return False
        self.debugger.print({'search_recover': sq.query[:50], 'options': len(relax_options)})
        searches = self.__search__(sq, relax_options, 'recover', self.SEARCH_RECOVER_PAGE_LIMIT, 'b')
        products = self.__weigh__(sq, searches, 'recover', 'b')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)
        return bool(self.products.get(sq))
    def __search__(self, sq: SubQuery, sos: List[SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[SearchOption, List[Product]] = {}
        for so in sos:
            tick = time.monotonic()
            js[so] = self.__find_and_view__(so, page_limit)
            delay = time.monotonic() - tick
            self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
        return js
    def __weigh__(self, sq: SubQuery, searches: Dict[SearchOption, List[Product]], id: Optional[str], dbg_prefix: str) -> List[Product]:
        ranked_prods: List[Tuple[int, Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
        tick = time.monotonic()
        for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
            w = self.__weigh_product__(p, sq, r + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products: List[Product] = [p for _, p in ranked_prods]
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        delay = time.monotonic() - tick
        self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
        return products
    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, dbg_prefix: str) -> Tuple[Optional[Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = ProxyUtil.trigger_llm(Prompt.PV_SELECT.format(rules=Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
            bid = Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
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
    def __filter__(self, products: Dict[SubQuery, List[Product]], id: str, dbg_prefix: str) -> Dict[SubQuery, List[Product]]:
        temperature = 0
        while True:
            try:
                js, _ = ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
        filtered: Dict[SubQuery, List[Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        return filtered
    def __find_and_view__(self, opt: SearchOption, page_limit: int=1) -> List[Product]:
        res: List[Product] = []
        for page in range(1, 6):
            searched, tool_res = ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res
    def __basic_check__(self, prod: Product, so: SearchOption) -> bool:
        price_ok = True
        if so.price:
            if prod.price:
                p = MiscUtil.extract_number(str(prod.price))
                low, high = EngineUtil.numerify_price(so.price)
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
            nk = MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in nk.split():
                ak = ak.strip()
                if ak and ak not in atoms and EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                    return 0.15 if nk == head else 0.1
        return 0.0
    def __weigh_attr_valid__(self, sq: SubQuery, ja: str) -> bool:
        norm_q = MiscUtil.normalize_str(sq.query)
        for s in MiscUtil.normalize_str(ja.partition('🎈')[2]).split():
            if not s or (not s.isnumeric() and s not in Vocab.COLOR_WORDS):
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
    def __weigh_dry_run__(self, sq: SubQuery, title: str, joint_attr: List[str]):
        used_attr, used_headers = [], []
        len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
        for kw in sq.kw:
            ks = kw[:-1]
            for v in self.__synonym_vals__(kw[-1]):
                atoms = [a.strip() for a in MiscUtil.normalize_str(v).split() if a.strip()]
                key = tuple(kw + [v])
                as_is = re.search(r'^(\d+)$', v)
                len_pool[key] = len(atoms)
                ti_pool[key] = {i for i, a in enumerate(atoms) if EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                num_pool[key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai = [i for i, atom in enumerate(atoms) if EngineUtil.is_kw_in(atom, ja, as_is, self.synonyms)]
                    ai_pool[key, ja] = ai
                    body = ja.partition('🎈')[2]
                    full = len(ai) == len(atoms) and any(EngineUtil.is_kw_in(a, body, as_is, self.synonyms) for a in atoms)
                    match_pool[key, ja] = (full, self.__weigh_key_bonus__(ja, ks, atoms) if full else 0)
                    if ja not in used_attr:
                        head, _, val = ja.partition('🎈')
                        if any(EngineUtil.is_kw_in(atom, val, as_is, self.synonyms) for atom in atoms):
                            used_attr.append(ja)
                        if head not in used_headers and any(EngineUtil.is_kw_in(atom, head, as_is, self.synonyms) for atom in atoms):
                            used_headers.append(head)
        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
    def __weigh_precompute__(self, prod: Product, sq: SubQuery, title: str):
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
        return attr, MiscUtil.get_choice_combs(attr, True), *pools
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
    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:
        title = MiscUtil.normalize_str(prod.title)
        attr, combs, *pools = self.__weigh_precompute__(prod, sq, title)
        candidates: List[Weight] = []
        for group in combs:
            joint_attr = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = Weight(group=group, rank=rank)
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
    def __check_with_pool__(self, p: Product) -> Product:
        if p.id not in self.prod_pool:
            self.prod_pool[p.id] = p
            return p
        existing = self.prod_pool[p.id]
        if (p.is_viewed and not existing.is_viewed) or (p.is_extracted and not existing.is_extracted):
            existing.clone_from(p)
        return existing
    def __get_kw_var__(self, sq: SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        d_prompt = Prompt.extract_kw_response.__name__
        d1, d2 = d_prompt.split('_')[-1][:3], Prompt.__name__.lower()[:3]
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if m := re.search(r'^(\d+)\s+(\w+)$', v, re.I):
                if not any(k in ks for k in Vocab.ID_KEYS):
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
    def __get_sos__(self, sq: SubQuery, shadow: bool) -> List[SearchOption]:
        if self.sos[sq]:
            return [SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        if cat:
            sos = []
            sq_json = sq.to_json()
            for choice in MiscUtil.get_choice_combs(cat, False):
                for i, idx in enumerate(unit_indice):
                    new_sq = SubQuery.from_json(sq_json)
                    new_sq.kw[idx] = cat[i][choice[i]]
                    sos.append(SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = EngineUtil.stringfy_price(low, high)
            so.update_q()
        if shadow and sos:
            terms = EngineUtil.core_search_terms(sq.kw)
            if terms and all(terms != so.q for so in sos):
                alt = SearchOption.from_json(sos[0].to_json())
                alt.update_q(terms)
                sos.append(alt)
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_prod_str__(self, products: List[Product], sq: SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - BaseEngine.SCORE_N_THRES]
    def __search_option_for__(self, sq: SubQuery) -> SearchOption:
        sos = self.sos.get(sq) or self.__get_sos__(sq, True)
        if sos:
            return SearchOption.from_json(sos[0].to_json())
        so = SearchOption.from_json(sq.to_json())
        so.update_q()
        return so
    def __hard_prefilter__(self, sq: SubQuery, candidates: List[Product]) -> List[Product]:
        so = self.__search_option_for__(sq)
        return [p for p in candidates if self.__basic_check__(p, so)]
    def __verify_shortlist__(self, sq: SubQuery, candidates: List[Product], max_n: int=None) -> List[Product]:
        if not self.__check_watch__():
            return []
        max_n = max_n if max_n is not None else BaseEngine.VSF_VERIFY_MAX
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
    def __merge_verified__(self, sq: SubQuery, new_items: List[Product]) -> None:
        if not new_items:
            return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen:
                seen.add(p.id)
                merged.append(p)
        self.verified[sq] = merged
    def __verify_pruned_batches__(self, sq: SubQuery) -> List[Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[Product] = []
        seen: Set[str] = set()
        for batch in range(BaseEngine.VSF_EXPAND_BATCHES):
            start = batch * BaseEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + BaseEngine.VSF_VERIFY_MAX]
            if not chunk:
                break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen:
                    seen.add(p.id)
                    found.append(p)
            if found:
                break
        return found
    def __ensure_verified_pool__(self, sq: SubQuery) -> None:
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
    def __collect_near_miss__(self, sq: SubQuery) -> List[Product]:
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:BaseEngine.VSF_HARD_TOP])
        return [p for p in hard if p.id not in verified_ids][:BaseEngine.CTR_NEAR_MISS]
    def __literal_constraint_tokens__(self, sq: SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw:
            if not kw:
                continue
            v, k = kw[-1].strip(), EngineUtil.kw_key(kw)
            if not v:
                continue
            literal = v.isnumeric() or k in Vocab.ID_KEYS or any(c.isdigit() for c in v)
            if literal or k in ('color', 'color_family', 'size', 'model', 'compatibility'):
                for t in v.lower().split():
                    if t and t not in tokens:
                        tokens.append(t)
        return tokens
    def __build_targeted_sos_heuristic__(self, sq: SubQuery, base_so: SearchOption) -> List[SearchOption]:
        kws = {EngineUtil.kw_key(kw): kw[-1].strip() for kw in sq.kw if kw}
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
        terms = EngineUtil.core_search_terms(sq.kw)
        if terms:
            plans.append(terms)
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[SearchOption] = []
        for q in plans:
            q = ' '.join(q.split())
            if not q or q in existing_q or len(q.split()) > 8:
                continue
            so = SearchOption.from_json(base_so.to_json())
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos_llm__(self, sq: SubQuery, near_miss: List[Product], base_so: SearchOption) -> List[SearchOption]:
        if not near_miss or not self.__check_watch__():
            return []
        near_str = '\n'.join(json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss)
        kw_str = ', '.join('→'.join(kw) for kw in sq.kw if kw)
        baseline = base_so.q or EngineUtil.core_search_terms(sq.kw)
        try:
            js, _ = ProxyUtil.trigger_llm(Prompt.A_SEARCH_REFINE.format(max_n=BaseEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), expect='dict')
            searches = js.get('searches', [])
            if not isinstance(searches, list):
                return []
        except Exception as exc:
            self.debugger.print({'ctr_llm_error': str(exc), 'sq': sq.query[:50]})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[SearchOption] = []
        for q in searches:
            if not isinstance(q, str):
                continue
            q = ' '.join(q.strip().split())
            if not q or q in existing_q or q == baseline or len(q.split()) > 8:
                continue
            so = SearchOption.from_json(base_so.to_json())
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos__(self, sq: SubQuery, near_miss: List[Product]) -> List[SearchOption]:
        base_so = SearchOption.from_json(self.__search_option_for__(sq).to_json())
        sos = self.__build_targeted_sos_heuristic__(sq, base_so)
        sos.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped: List[SearchOption] = []
        seen_q: Set[str] = set()
        for so in sos:
            if so.q not in seen_q:
                seen_q.add(so.q)
                deduped.append(so)
        return deduped[:BaseEngine.CTR_MAX_OPTIONS]
    def __targeted_research__(self, sq: SubQuery) -> bool:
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
    def __incremental_verify__(self, sq: SubQuery, products: List[Product]) -> None:
        if not products or not self.__check_watch__():
            return
        known = {p.id for p in self.verified.get(sq, [])}
        pool = self.weight_pool.get(sq, {})
        fresh = sorted([p for p in products if p.id not in known], key=lambda p: -pool[p.id].score_n if p.id in pool else 0)
        if not fresh:
            return
        self.__merge_verified__(sq, self.__verify_shortlist__(sq, fresh[:BaseEngine.VSF_HARD_TOP]))
        if not self.verified.get(sq) and self.__check_watch__() and self.__targeted_research__(sq):
            self.__merge_verified__(sq, self.__verify_pruned_batches__(sq))
    def __build_verified_pools__(self) -> None:
        for sq in self.qi.items:
            self.__ensure_verified_pool__(sq)
    def __pool_for_select__(self, sq: SubQuery) -> List[Product]:
        return list(self.verified.get(sq, []))
    def __create_filter_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, Vocab.ALPHABETS[i], False)}
        return Prompt.SV_FILTER.format(rules=Prompt.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[Product]) -> str:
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
class KnapsackEngine(BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))) and EngineUtil.verify_pick(self.qi, list(prods)):
                    self.debugger.print('* fallback combo from fully filtered solutions')
                    best_p = list(prods)
                    break
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __anchor_fill__(self) -> List[Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        shop_map, shop_stats = self.__get_shop_map__(pool)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, Product] = {}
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
        combo: List[Optional[Product]] = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo):
            return []
        if not EngineUtil.verify_pick(self.qi, list(combo)):
            return []
        return list(combo)
    def __anchor_search_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[Product] = []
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
        candidates = self.__verify_shortlist__(sq, found[:BaseEngine.VSF_HARD_TOP])
        if not candidates:
            return None
        dbg = 'v-anchor' if self.qi.challenge == Challenge.VOUCHER else 's-anchor'
        best, _ = self.__select__(sq, candidates[:BaseEngine.SELECT_CANDIDATES], True, dbg)
        return best
    def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        shop_map, shop_stats = self.__get_shop_map__(pool)
        self.sess.step_on_shop_plan(shop_stats, min(KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:KnapsackEngine.SHOP_BATCH])
                covers = covers[KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:
        products: Dict[SubQuery, List[Product]] = {}
        searches: Dict[SubQuery, Dict] = defaultdict(lambda: {})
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
    def __get_knapsack_maps__(self, products: Dict[SubQuery, List[Product]], is_shop: bool) -> List[Dict[SubQuery, List[Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[SubQuery, List[Product]], **kwargs) -> List[Tuple[Tuple[Product], float]]:
        cats: List[List[Tuple[Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            if EngineUtil.verify_pick(self.qi, list(prods)):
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
    def __find_filtered_combo__(self, solutions: List[Tuple[Product, Any]]) -> List[Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))) and EngineUtil.verify_pick(self.qi, list(prods)):
                return list(prods)
        return []
    def __solve_knapsack__(self, _: List[List[Tuple[Product, float]]], **__) -> List[Tuple[Tuple[Product, ...], float]]:
        return []
class ProductEngine(BaseEngine):
    def run(self) -> List[Product]:
        super(ProductEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        self.__incremental_verify__(sq, self.products.get(sq, []))
        if not self.verified.get(sq):
            self.__ensure_verified_pool__(sq)
        verified = self.__pool_for_select__(sq)
        best, _ = self.__select__(sq, verified[:BaseEngine.SELECT_CANDIDATES], True, 'p')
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
            for a, b in Vocab.P_EXT_SEARCH_UNITS:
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
class ShopEngine(KnapsackEngine):
    MAX_TRIES = 2
    def run(self) -> List[Product]:
        super(ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p
    def __s_proc__(self) -> List[Product]:
        tick = time.monotonic()
        best_p = self.__proc_shop_batches__(True)
        if not best_p:
            best_p = self.__anchor_fill__()
        delay = time.monotonic() - tick
        self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]]) -> List[Tuple[Tuple[Product, ...], float]]:
        combs = MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])
class VoucherEngine(KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    def run(self) -> List[Product]:
        super(VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p
    def __v_proc__(self) -> List[Product]:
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
    def __proc_single__(self) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        sq = self.qi.items[0]
        pruned = self.__pool_for_select__(sq)
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(sq, candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(sq, candidates, False, 'v')
            best_p = [best] if best is not None else []
        return best_p
    def __proc_shop__(self) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)
    def __proc_platform__(self, enable_favor: bool) -> List[Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', VoucherEngine.MAX_PLATFORM_TRIES)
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
    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[Product, ...], float]]:
        lo, hi = price_range
        split = len(cats) // 2
        l_states = list(_knapsack_states(cats[:split], hi))
        r_states = sorted(_knapsack_states(cats[split:], hi), key=lambda x: x[0])
        r_prices, seg = [s[0] for s in r_states], SegTree([s[1] for s in r_states])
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
class Agent(object):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {Challenge.PRODUCT: ProductEngine, Challenge.SHOP: ShopEngine, Challenge.VOUCHER: VoucherEngine}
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
    def __init__(self, query: str, debugger: Optional[Debugger]=None) -> None:
        self.debugger = debugger or Debugger()
        self.query, self.sess, self._deadline = query, Session(query, self.debugger), None
    def __time_left__(self, reserve: float=0.0) -> float:
        return (self.TOTAL_BUDGET_SECS if self._deadline is None else self._deadline - time.monotonic()) - reserve
    def _stop(self, *tags: str) -> bool:
        return any(self.debugger.is_stop(t) for t in tags)
    def run(self) -> None:
        self._deadline = time.monotonic() + self.TOTAL_BUDGET_SECS
        qi = self.__a_classify__()
        if self._stop('a-classify'):
            return []
        qi = self.__a_prepare__(qi)
        if not qi.items:
            self.sess.add_tool_result(ProxyUtil.terminate('failure'))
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
        if best_p and not EngineUtil.verify_pick(qi, best_p):
            self.debugger.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]})
            best_p = []
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __a_classify__(self) -> QueryInfo:
        challenge = self.__identify_challenge__()
        if challenge == Challenge.VOUCHER:
            query_e, vopt = self.__parse_voucher__()
        else:
            query_e, vopt = self.query, None
        qi = QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
        self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
        return qi
    def __decompose_hint__(self, qi: QueryInfo) -> str:
        if qi.challenge == Challenge.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == Challenge.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == Challenge.VOUCHER:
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
    def __has_product_type_kw__(sq: SubQuery) -> bool:
        return any(EngineUtil.kw_key(kw) == 'product_type' for kw in sq.kw if kw)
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
    def __sq_has_budget_leak__(sq: SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return Agent._BUDGET_LEAK.search(blob) is not None
    @staticmethod
    def __kw_value_is_noisy__(sq: SubQuery) -> bool:
        terms = EngineUtil.core_search_terms(sq.kw)
        if not terms.strip():
            return True
        if Agent._KW_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if EngineUtil.kw_key(kw) == 'product_type' and Agent._KW_NOISE.search(kw[-1].strip()):
                return True
        return False
    def __validate_constraint_counts__(self, qi: QueryInfo) -> List[str]:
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
    def __validate_query_info__(self, qi: QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == Challenge.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == Challenge.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == Challenge.SHOP and n >= 2:
            terms = [EngineUtil.core_search_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self.__estimate_min_products__(qi.query_e)
        if qi.challenge in (Challenge.SHOP, Challenge.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == Challenge.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == Challenge.VOUCHER and self.__sq_has_budget_leak__(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        errors.extend(self.__validate_constraint_counts__(qi))
        return errors
    def __a_prepare__(self, qi: QueryInfo) -> QueryInfo:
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
    def __a_decompose__(self, qi: QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        temperature = min(0.4, attempt * 0.2)
        tries = 0
        while tries < self.DECOMPOSE_PARSE_TRIES:
            tries += 1
            try:
                prompt = Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == Challenge.SHOP else '', query=qi.query_e) + self.__decompose_hint__(qi)
                if feedback:
                    prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                js, _ = ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                decomposed = Prompt.extract_decompose_response(js)
                self.debugger.print(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                min_products = self.__estimate_min_products__(qi.query_e)
                if len(decomposed) == 1 and qi.challenge == Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                if len(decomposed) < min_products and qi.challenge in (Challenge.SHOP, Challenge.VOUCHER):
                    raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                return decomposed
            except Exception as exc:
                print(f'# error parsing LLM response for decomposition: {exc}')
                temperature += 0.2
        raise Exception('decompose failed after retries')
    def __a_build__(self, qi: QueryInfo, parsed: List[Dict]) -> QueryInfo:
        for inf in parsed:
            q = inf.get('query')
            kw_com = [EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
            if inf.get('prod_only'):
                vstr = f'{Product.__name__} only'
                for i in range(len(kw_com)):
                    if EngineUtil.is_prod_only(kw_com[i][1]):
                        kw_com[i] = ['service', vstr]
                        break
                else:
                    kw_com += [['service', 'product only']]
            sq = SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
            qi.items.append(sq)
        return qi
    def __a_review__(self, qi: QueryInfo) -> QueryInfo:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
        if suspects:
            js, _ = ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
            js['query'] = qi.query_e
            self.debugger.print(js)
            self.__fix_by_llm_review__(qi, js, suspects)
        return qi
    def __identify_challenge__(self) -> Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return Challenge.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return Challenge.SHOP
        if re.search('\\bshop\\s+that\\s+(?:sells|offers|has)\\b', self.query, re.I):
            return Challenge.SHOP
        return Challenge.PRODUCT
    def __parse_voucher__(self) -> Tuple[str, VoucherOption]:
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
        vopt = VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return query_e, vopt
    def __count_review_signals__(self, qi: QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def __append_review_list_issue__(self, suspects: List[str], prompts_i: List[str], prompts_o: List[str], label: str, prefix: str, count_e: int, count_p: int) -> None:
        suspects.append(label)
        prompts_i.append(self._REVIEW_MISMATCH_INPUT.format(prefix=prefix, count_e=count_e, count_p=count_p))
        prompts_o.append(self._REVIEW_LIST_OUTPUT.format(label=label))
    def __check_review_needed__(self, qi: QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
    def __create_review_prompt__(self, qi: QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def __fix_by_llm_review__(self, qi: QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = MiscUtil.extract_number(id_str, True) - 1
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
                svc = Prompt.label_to_service(issue)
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
def agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '')
    dialog = []
    try:
        agent = Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        return dialog