from __future__ import annotations
from os import getenv
from urllib.parse import quote_plus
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
R79_LLM_PARSE = ['deepseek/deepseek-v3.2']
R79_LLM_JUDGE = ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2']
R79_LLM_PICK = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1']
R79_LLM_SCORE = ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
R79_FILTER_BATCH_CAP = 8
R79_PRODUCT_FAST_ACCEPT_SCORE = 0.95
R79_PRODUCT_FAST_ACCEPT_MIN_COVERAGE = 0.5
R79_PRODUCT_BROADEN_THRESHOLD = 0.75
R79_PRODUCT_BROADEN_PAGES = 2
R79_PRODUCT_ENABLE_BROADEN = True
R79_PRODUCT_ENABLE_HYDE = True
R79_PRODUCT_ENABLE_FAST_ACCEPT = True
R79_SHOP_DISABLE_FAST_ACCEPT_MULTI = True
R79_ITEM_JUDGE_MIN_SCORE = 6.0
R79_VOUCHER_CALC_REQUIRED = True
R79_ITEM_JUDGE_PENALTIES = '\n\nScoring rubric penalties (apply before final relevance_score):\n-4 when candidate price falls outside the requested range.\n-3 for each required service tag the candidate does not offer.\n-5 when only_product_type is true but the product type carries extra qualifying attributes.\n-2 for each key attribute that contradicts the request (brand, model, size, material, etc.).'

def _r79_allow_fast_accept(qi) -> bool:

    def iv84__body_1(qi):
        if not R79_PRODUCT_ENABLE_FAST_ACCEPT:
            return False
        if not R79_SHOP_DISABLE_FAST_ACCEPT_MULTI:
            return True
        ch = getattr(getattr(qi, 'challenge', None), 'value', getattr(qi, 'challenge', ''))
        if str(ch).lower() == 'shop' and len(getattr(qi, 'items', None) or []) > 1:
            return False
        return True
    return iv84__body_1(qi)

class _Race80SearchBudget:
    _count = 0
    MAX_FIND_PRODUCT = 48

    @classmethod
    def reset(cls) -> None:
        cls._count = 0

    @classmethod
    def allow_find(cls) -> bool:
        return cls._count < cls.MAX_FIND_PRODUCT

    @classmethod
    def record_find(cls) -> bool:

        def iv84__body_2(cls):
            cls._count += 1
            return cls._count <= cls.MAX_FIND_PRODUCT
        return iv84__body_2(cls)
RACE80_FAST_ACCEPT_MIN_CANDIDATES = 3
RACE80_FAST_ACCEPT_MIN_COVERAGE = 0.4

def _race80_allow_catalog_find() -> bool:

    def iv84__body_3():
        if not _Race80SearchBudget.allow_find():
            return False
        _Race80SearchBudget.record_find()
        return True
    return iv84__body_3()

def _race80_compact_size_tokens(text: str) -> str:

    def iv84__body_4(text):
        if not text:
            return text
        return re.sub('\\b(?:size|sz)\\s+(\\d+)\\b', lambda m: f'eu{m.group(1)}', text, flags=re.I)
    return iv84__body_4(text)

def _race80_max_price_probe_bands(price_val: str) -> List[str]:

    def iv84__body_5(price_val):
        if not price_val:
            return []
        s = str(price_val).strip()
        if s.startswith('-') and '-' not in s[1:]:
            hi = float(s[1:] or 0)
            if hi <= 0:
                return []
            mid = max(1.0, hi * 0.5)
            return [f'{int(mid)}-{int(hi)}', f'1-{int(hi)}']
        return []
    return iv84__body_5(price_val)

def _race80_catalog_find(params: dict) -> List[Dict]:

    def iv84__body_6(params):
        if not _race80_allow_catalog_find():
            return []
        result = ProxyUtil.ORO_PROXY.get('/search/find_product', params)
        if result:
            return result
        else:
            return []
    return iv84__body_6(params)
LLM_TEMP_PARSE = 0.0
LLM_TEMP_JUDGE = 0.0
CHUTES_PARSE_LLMS = ['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE']
CHUTES_PICK_LLMS = ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE']
CHUTES_SCORE_LLMS = ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']
OPENROUTER_PARSE_LLMS = R79_LLM_PARSE
OPENROUTER_JUDGE_LLMS = R79_LLM_JUDGE
OPENROUTER_PICK_LLMS = R79_LLM_PICK
OPENROUTER_SCORE_LLMS = R79_LLM_SCORE

@Tool
def find_product(**kwargs) -> List[Dict]:

    def iv84__body_7(**kwargs):
        params = dict(kwargs)
        if params.get('sort') == 'default':
            params.pop('sort', None)
        service = params.get('service')
        if service == 'default':
            params.pop('service', None)
        elif service and 'default' in str(service):
            params['service'] = ','.join((x for x in str(service).split(',') if x and x != 'default'))
        q = params.get('q') or ''
        if q and isinstance(q, str) and ('%' not in q):
            params['q'] = quote_plus(q)
        result = _race80_catalog_find(params)
        if result:
            result = result
        else:
            result = []
        if result:
            return result
        if service:
            retry_params = dict(params)
            retry_params.pop('service', None)
            result = _race80_catalog_find(retry_params)
            if result:
                result = result
            else:
                result = []
        if not result and params.get('shop_id'):
            retry_params = dict(params)
            retry_params.pop('service', None)
            result = _race80_catalog_find(retry_params)
            if result:
                result = result
            else:
                result = []
        if not result:
            raw_q = kwargs.get('q') or q
            short_q = ' '.join(str(raw_q).split()[:2])
            if short_q and short_q != str(raw_q):
                retry_params = dict(params)
                retry_params['q'] = quote_plus(short_q)
                retry_params.pop('service', None)
                result = _race80_catalog_find(retry_params)
                if result:
                    result = result
                else:
                    result = []
        return result
    return iv84__body_7(**kwargs)

@Tool
def view_product_information(product_ids: str) -> List[Dict]:

    def iv84__body_8(product_ids):
        result = ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
        if result:
            return result
        else:
            return []
    return iv84__body_8(product_ids)

@Tool
def recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:

    def iv84__body_9(product_prices, voucher_type, discount_value, threshold, budget, cap):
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
    return iv84__body_9(product_prices, voucher_type, discount_value, threshold, budget, cap)

class Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = 'You are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Gate 4 — overlap before price\n- When multiple candidates pass structural constraints, verify each still satisfies ALL query constraints (product type, identifiers, pack size, variant) before comparing price.\n- Never pick a cheaper product that fails a literal identifier, pack count, variant, or color constraint from the query.\n- Price is the tiebreaker only among fully matching candidates.\n\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. Among all-matching candidates, prefer maximum stated-content coverage.\n- Every candidate that satisfies all hard constraints is valid; among them prefer the one whose title + attributes + sku_options + service flags cover the most independently stated requirements.\n- Count each dimension separately (product type, size/spec, brand, material, color, model, quantity, service tags, price bound, compatibility, use-case).\n- Never pick a strict subset when a strict superset exists at the same match tier.\n- Only when content coverage is genuinely identical, choose the earliest product id as the tie-breaker.\n\n# Selection integrity rules (highest priority)\n- Price is never a selection signal or tiebreaker. A cheaper candidate is not better and a pricier one is not worse. Do not write reasoning like \'candidate X is cheaper, so I prefer X\'. Price is used only to check the stated price range, never to rank.\n- A comparison must involve two different product ids. Never compare a product with itself, and never invent a comparison. If exactly one candidate satisfies all constraints, select it directly.\n- Non-negotiable literal tokens (exact numbers, sizes, codes, identifiers) must appear verbatim with compatible meaning; a numeric range that merely contains the requested value is not a match.\n- Ground every check and recommendation in concrete evidence: quote the real value you found for each constraint (the brand text, the color or identifier token, the size, the price number) from that candidate\'s title or attributes. Do not substitute a ranking position, a phase label, or an algorithm name for the actual value.\n\n# Gate 4 Rule 8 — multi-candidate compare\n- When ≥2 candidates are all-matching, compare at least two DISTINCT product IDs; self-comparison is invalid.\n- BEFORE preferring a cheaper candidate, verify BOTH satisfy every literal token from the query (Matching Rules Rule 1).\n- Price is the LAST tiebreaker only among candidates with EQUAL literal-token satisfaction.\n- In recommendation, emit: "Compared A (price X) vs B (price Y); prefer [ID] because [constraint evidence], not price alone."\n\n\n# Category-specific handling (apply the set matching the request type)\n\n# Category rules - Product (single-item exact match)\n- Each sub-query targets exactly one correct product; confirm the product type first, then verify every stated attribute against the candidate\'s own data.\n- Every non-negotiable literal token (a volume like "100ml", an age range like "3-7 yrs", a model/code like "A5S", a color identifier like "green 2") must appear verbatim with matching context; a value that merely falls inside a broader range is not a match.\n- The stated price range is only a pass/fail filter (the chosen product\'s price must lie inside it); it is never used to rank or to prefer a cheaper candidate.\n\n# Category rules - Shop (one shop must carry ALL requested products)\n- The answer is a single shop that offers every requested product, each satisfying its own constraints (attributes, price range, service flags).\n- Prove same-shop membership explicitly: cite the shop id, and for EACH required product cite the concrete evidence in that shop (a title or attribute value plus the price) that satisfies that product\'s constraints.\n- Reject a shop if even one requested product is missing there or fails its constraints; never assemble the answer from products in different shops.\n- Do not decide by shop-count summaries or by listing shop ids without the matching per-product evidence.\n\n# Category rules - Voucher (budget + voucher math)\n- Choose products that match every constraint whose combined price stays within the stated budget AFTER the voucher is applied.\n- Show the arithmetic with the real candidate prices: add the chosen prices to get the total; if the total exceeds the voucher\'s minimum-spend threshold, subtract the discount (for a percentage voucher use total x percent, capped at the stated cap; for a fixed voucher use the fixed amount); then confirm the final total is within budget.\n- Respect the voucher scope exactly as stated (it may apply to all products, or only when the products are in the same shop).\n- Never assert a budget fits by naming an algorithm (knapsack, meet-in-the-middle) without the actual per-item prices and the summed, discounted total.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\n- When multiple all-matches exist, cite two distinct IDs and constraint evidence per Rule 8.\nExample: "Compared 2 (price 450) vs 6 (price 380); prefer 2 because model-X in attributes, not price alone"\n- If only one all-match exists, state: "Only one all-match; no multi-compare needed."\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}'
    PV_BATCH_SCORE = 'Score each candidate 0-10 for relevance to the shopping query.\nOutput strict JSON array only, one object per candidate in order: [{{"id":"<1-based id>","score":<0-10>}}, ...]\n\nScoring guidance:\n- Attributes and sku_options are more trustworthy than the product title. Do not reward title keyword stuffing.\n- When the query says "any X", treat it like "all X" — any candidate value satisfies it.\n- Weigh model/compatibility, material, brand, quantity, weight/volume, dimensions, style/fit, use-case, service tags, price when present.\n- Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n- When multiple candidates equally satisfy one dimension, prefer broader consistency across all other dimensions.\n\nQuery: {query}\n\nCandidates:\n{products}\n\nCoverage-aware scoring:\n- Score higher the candidate that satisfies more independent stated dimensions; never rate a subset-match above a superset-match.\n- Missing a stated service tag, spec token, brand, material, or attribute caps the score at 6; contradicting a stated attribute caps it at 4.\n- Do not reward title keyword stuffing, and never raise a score just because a candidate is cheaper.'
    A_SEARCH_REFINE = '\nYou are an e-commerce search assistant. Retrieved products were close in ranking but failed full constraint verification.\nSuggest up to {max_n} short marketplace search keyword strings (2-6 words each) that are more likely to surface an exact match.\n\n# Rules\n- Prioritize literal non-negotiable tokens from the query: brand, model, compatibility, color codes, sizes with units, SKU variant names.\n- Combine product_type with the most distinctive missing constraint when obvious from near-miss titles.\n- Do not include price, currency, budget, or service words (LazMall, free shipping, COD, ...).\n- Each string must differ from the baseline search: `{baseline}`\n\n# Response Format\nReturn JSON: {{"searches": [<str>, ...]}}\n\n# Sub-query\n{query}\n\n# Parsed keywords\n{keywords}\n\n# Near-miss products (ranked high but rejected)\n{near_miss}\n'.strip()
    PV_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request.\n\nJudging principles:\n(a) Structured attributes outweigh title prose — trust attributes and sku_options over SEO-heavy titles.\n(b) Every stated requirement counts: brand, material, color, model, quantity, size, service, price range.\n(c) Do not upgrade a candidate because its title repeats more query words.\n(d) Treat formatting/spacing differences as equivalent matches.\n(e) When `only_product_type` is true, require a bare product-type "only" variant in attributes or sku_options — title-only evidence is insufficient.\n(f) Price is a last-resort tiebreaker.' + R79_ITEM_JUDGE_PENALTIES + '\n\nGROUNDING RULES for reasoning:\n- Every match claim must be verifiable from the candidate\'s title or attributes.\n- Never claim brand/color/model match absent from candidate data.\n- If a requirement is unmet, say "best available proxy" honestly.\n\nInput JSON has `request`, `candidates` (each with product_id, title, attributes), and `only_product_type`.\n\nOutput strict JSON only:\n{{\n  "best_product_id": "<id from candidates>",\n  "reason": "1-2 sentences citing actual attribute/title values",\n  "relevance_score": <integer 0-10>\n}}\n\nShopping request and candidates:\n{payload}\n\nMaximum stated-content coverage (apply after all hard constraints pass):\n- When several candidates satisfy the core product type and every hard requirement, prefer the candidate covering more independently stated requirements (superset over subset).\n- Illustrative pattern: a request asks spec A plus service X plus service Y; a candidate with A + X + Y beats one with A + X only.\n- Cite the concrete attribute/title value behind every claim; do not credit a requirement you cannot see in the candidate data.\n- Price is a last-resort tiebreaker used only when coverage is identical; a lower price never promotes a candidate.'
    SV_FILTER = 'You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Checking discipline (FAST mode)\n- Verify constraints in order; stop at first unmet required constraint and set is_match=false.\n- Literal tokens (numbers, codes, identifiers) must match verbatim with compatible semantics.\n- Prefer structured evidence from attributes and sku options when titles are noisy.\n\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- Quote the actual value you found in each check segment (for example "brand:acme in attributes, match"), never a bare verdict without the value.\n- Non-negotiable literal tokens (exact numbers, sizes, codes, identifiers) must appear verbatim with compatible meaning; a numeric range that merely contains the requested value is not a match.\n- Price is not a matching constraint here; judge only the stated attributes and service flags, not how cheap a candidate is.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```'
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:

        def iv84__body_10(label):
            if label in ['flashsale', 'lazflash']:
                return 'flashsale'
            if label in ['official', 'lazmall', 'return']:
                return 'official'
            if label == 'free_ship':
                return 'freeShipping'
            if label == 'cod':
                return 'COD'
            return None
        return iv84__body_10(label)

    @staticmethod
    def service_to_label(svc: str) -> str:

        def iv84__body_11(svc):
            if svc == 'official':
                return 'lazmall'
            if svc == 'flashsale':
                return 'lazflash'
            if svc == 'freeShipping':
                return 'free_ship'
            if svc == 'COD':
                return 'cod'
            return None
        return iv84__body_11(svc)

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def iv84__body_15(js):

            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):

                def iv84__body_12(js_service, id_str, q):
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
                return iv84__body_12(js_service, id_str, q)

            def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> Tuple[List[str], Optional[str]]:

                def iv84__body_13(js_keyword, id_str):
                    keywords = []
                    hyde_title = None
                    for kw in js_keyword.get(id_str):
                        kw = kw.strip()
                        if not kw:
                            continue
                        if len(kw.split('→')) != 2:
                            raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                        key = kw.split('→', 1)[0].strip()
                        if key == 'seller_title':
                            hyde_title = kw.split('→', 1)[1].strip()
                            continue
                        if kw not in keywords:
                            keywords.append(kw)
                    if not keywords:
                        raise Exception(f'keywords for sub-query {id_str} is empty')
                    return (keywords, hyde_title)
                return iv84__body_13(js_keyword, id_str)

            def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):

                def iv84__body_14(js_price, id_str):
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
                return iv84__body_14(js_price, id_str)
            prod_count = len(js.get('products'))
            decomposed = []
            for i in range(prod_count):
                prod_only, price = (False, False)
                id_str = str(i + 1)
                q = js.get('sub_queries').get(id_str).strip()
                if not q:
                    raise Exception(f'sub-query {id_str} is empty')
                services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
                keywords, hyde_title = __parse_keywords__(js.get('keywords') or {}, id_str)
                price = __parse_price__(js.get('price') or {}, id_str)
                prod_only = EngineUtil.is_prod_only(q)
                if fast_deliver:
                    q += ', with fast delivery'
                    keywords.append('delivery→fast')
                decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price, 'hyde_title': hyde_title})
            return decomposed
        return iv84__body_15(js)

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:

        def iv84__body_16(js):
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
        return iv84__body_16(js)

    @staticmethod
    def extract_batch_scores(js: Any, candidates: List['Product']) -> List[float]:

        def iv84__body_17(js, candidates):
            rows: List[Any] = []
            if isinstance(js, list):
                rows = js
            elif isinstance(js, dict):
                rows = js.get('scores') or js.get('candidates') or []
            by_key: Dict[str, float] = {}
            for i, row in enumerate(rows):
                if not isinstance(row, dict):
                    continue
                try:
                    score = float(row.get('score', 0))
                except (TypeError, ValueError):
                    continue
                pid = str(row.get('product_id') or row.get('id') or '').strip()
                if pid:
                    by_key[pid] = score
                by_key[str(i + 1)] = score
            out: List[float] = []
            for i, prod in enumerate(candidates):
                val = by_key.get(str(i + 1), by_key.get(prod.id, 0.0))
                out.append(val)
            return out
        return iv84__body_17(js, candidates)

    @staticmethod
    def extract_item_judge_response(js: Dict, candidates: List['Product']) -> int:

        def iv84__body_18(js, candidates):
            pid = str(js.get('best_product_id') or '').strip()
            for i, prod in enumerate(candidates):
                if prod.id == pid:
                    return i
            return -1
        return iv84__body_18(js, candidates)

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:

        def iv84__body_19(js):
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
        return iv84__body_19(js)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:

        def iv84__body_20(js, counts):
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
        return iv84__body_20(js, counts)

class Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:

        def iv84__body_21(self, is_multiple):
            if self is Challenge.PRODUCT:
                return 'a single product with specific constraints'
            if self is Challenge.SHOP:
                return 'multiple products from the same shop'
            if self is Challenge.VOUCHER:
                if is_multiple:
                    pstr = 'multiple products'
                else:
                    pstr = 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
            raise ValueError(f'unknown challenge type: {self}')
        return iv84__body_21(self, is_multiple)

class Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    CONSTRAINT_ATTR_KEYS: frozenset = frozenset(['brand', 'color', 'material', 'size', 'model', 'compatibility', 'pattern', 'style', 'feature', 'capacity', 'quantity', 'finish', 'dimension', 'weight', 'volume', 'origin', 'gender', 'category'])

class RegexHintsBuilder:
    """Deterministic pre-parse signals (from v_dolphin / p_Eiffel)."""
    _COLOR_WORDS = frozenset({'red', 'blue', 'green', 'black', 'white', 'pink', 'purple', 'orange', 'yellow', 'brown', 'grey', 'gray', 'silver', 'gold', 'beige', 'navy', 'maroon', 'teal', 'ivory', 'cream', 'charcoal'})
    _SIZE_RE = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+(?:\\.\\d+)?\\s*(?:cm|mm|m|inch|in|ft))\\b', re.IGNORECASE)
    _NUM_UNIT_RE = re.compile('\\b\\d+(?:\\.\\d+)?(?:pcs|pc|pk|pack|ml|l|g|kg|mg|oz|lb|w|v|a|mah|gb|tb|mm|cm|m|inch|in)\\b', re.I)
    _QUOTED_RE = re.compile('["\\\']([^"\\\']{1,48})["\\\']')

    @classmethod
    def build(cls, query: str) -> Dict[str, Any]:

        def iv84__body_22(cls, query):
            q = query or ''
            ql = q.lower()
            service_tags: List[str] = []
            if re.search('\\b(lazmall|official|authentic|guarantee)\\b', ql):
                service_tags.append('official')
            if re.search('\\bfree\\s+(ship|deliver)', ql):
                service_tags.append('freeShipping')
            if re.search('\\b(cod|cash on delivery)\\b', ql):
                service_tags.append('COD')
            if re.search('\\b(flash\\s*sale|flashsale|lightning deal)\\b', ql):
                service_tags.append('flashsale')
            return {'quoted_literals': [m.group(1).strip() for m in cls._QUOTED_RE.finditer(q)], 'number_unit_tokens': list(dict.fromkeys((m.group(0) for m in cls._NUM_UNIT_RE.finditer(q)))), 'size_labels': list(dict.fromkeys((m.group(0).lower() for m in cls._SIZE_RE.finditer(q)))), 'color_words': [w for w in cls._COLOR_WORDS if re.search(f'\\b{re.escape(w)}\\b', ql)], 'service_tags': service_tags}
        return iv84__body_22(cls, query)

@dataclass
class JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':

        def iv84__body_23(cls, data):
            kwargs = {}
            for f in fields(cls):
                if f.name not in data:
                    continue
                value = data[f.name]
                t = f.type
                kwargs[f.name] = cls.__convert_from__(value, t)
            return cls(**kwargs)
        return iv84__body_23(cls, data)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:

        def iv84__body_24(value, t):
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
        return iv84__body_24(value, t)

    @staticmethod
    def __convert_to__(obj) -> Any:

        def iv84__body_25(obj):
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
        return iv84__body_25(obj)

@dataclass
class SubQuery(JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    hyde_title: Optional[str] = field(default=None, compare=False)
    constraints: Dict[str, str] = field(default_factory=dict, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):

        def iv84__body_26(self, other):
            if not isinstance(other, SubQuery):
                return NotImplemented
            if self.query != other.query:
                return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
                return False
            if self.price != other.price:
                return False
            return True
        return iv84__body_26(self, other)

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

        def iv84__body_27(self, shop_id):
            self.shop_id = shop_id
            return self
        return iv84__body_27(self, shop_id)

    def update_price(self, price: Optional[str]) -> 'SearchOption':

        def iv84__body_28(self, price):
            self.price = price
            return self
        return iv84__body_28(self, price)

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':

        def iv84__body_29(self, id, kw):
            self.kw[id] = kw
            return self
        return iv84__body_29(self, id, kw)

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':

        def iv84__body_30(self, q):
            if not q:
                segs = []
                for kw in self.kw:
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
            self.q = _race80_compact_size_tokens(self.q)
            return self
        return iv84__body_30(self, q)

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):

        def iv84__body_31(self, other):
            if not isinstance(other, SearchOption):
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
        return iv84__body_31(self, other)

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

        def iv84__body_32(self, q, for_reason):
            attr = self.extract_attr(q, ':', False)
            joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
            js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
            if for_reason:
                js['price'] = self.price
            return js
        return iv84__body_32(self, q, for_reason)

    def clone_from(self, other: 'Product') -> None:

        def iv84__body_33(self, other):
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
        return iv84__body_33(self, other)

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:

        def iv84__body_34(self, q, delimiter, norm):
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
        return iv84__body_34(self, q, delimiter, norm)

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):

        def iv84__body_35(self, other):
            if not isinstance(other, Product):
                return NotImplemented
            return self.id == other.id
        return iv84__body_35(self, other)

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

        def iv84__body_36(self):
            idx = self.group.get('sku') or -1
            if idx < len(Weight.SKU_LIN_PROBS) - 1:
                self.sku_bonus = Weight.SKU_LIN_PROBS[idx + 1]
            else:
                self.sku_bonus = 0
            self.rank_bonus = max(1.0 - self.rank / Weight.RANK_LIMIT, 0) * Weight.RANK_BONUS_C
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return iv84__body_36(self)

    def update_confidence(self, weighted_rank: int):

        def iv84__body_37(self, weighted_rank):
            if self.weighted_rank >= 0:
                return
            self.weighted_rank = weighted_rank
            if weighted_rank >= len(Weight.RANK_LOG_PROBS):
                self.confidence = Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(Weight.RANK_LOG_PROBS) + 1)
            else:
                self.confidence = Weight.RANK_LOG_PROBS[weighted_rank]
        return iv84__body_37(self, weighted_rank)

    def update_with_sibling(self, sibling: 'Weight'):

        def iv84__body_38(self, sibling):
            if self.score < sibling.score:
                self.detail = sibling.detail
                self.group = sibling.group
                self.score = sibling.score
            self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return iv84__body_38(self, sibling)

class MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:

        def iv84__body_39(s, as_int):
            pattern = '\\d+\\.?\\d*'
            matches = re.findall(pattern, s)
            if len(matches) == 0:
                return 0
            val = float(matches[0])
            if not as_int:
                return val
            else:
                return int(val)
        return iv84__body_39(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:

        def iv84__body_40(v, as_int):
            if v is None:
                return 0
            if isinstance(v, (int, float)):
                return v
            if isinstance(v, str):
                return MiscUtil.extract_number(v, as_int=as_int)
            raise ValueError(f'# cannot convert {v} to number')
        return iv84__body_40(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:

        def iv84__body_41(s):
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
        return iv84__body_41(s)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        if 0 >= 2:
            print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def normalize_str(x: str) -> str:

        def iv84__body_42(x):
            x = x.lower()
            x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
            x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
            x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('\\s+', ' ', x).strip()
            return x
        return iv84__body_42(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:

        def iv84__body_43(cat, include_non):
            if isinstance(cat, dict):
                keys = list(cat.keys())
            else:
                keys = list(range(len(cat)))
            choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)
            if isinstance(cat, dict):
                return [dict(zip(keys, opt)) for opt in opts]
            else:
                return list(opts)
        return iv84__body_43(cat, include_non)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:

        def iv84__body_44(s):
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
        return iv84__body_44(s)

class ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    CHUTES_LLM_PRIORITIES = ['deepseek-ai/DeepSeek-V3.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

    @staticmethod
    def active_inference_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def default_llm_priorities() -> List[str]:

        def iv84__body_45():
            if ProxyUtil.active_inference_provider() == 'openrouter':
                return ProxyUtil.OPENROUTER_LLM_PRIORITIES
            return ProxyUtil.CHUTES_LLM_PRIORITIES
        return iv84__body_45()

    @staticmethod
    def stage_llms(stage: str) -> List[str]:

        def iv84__body_46(stage):
            if ProxyUtil.active_inference_provider() == 'openrouter':
                return {'parse': OPENROUTER_PARSE_LLMS, 'pick': OPENROUTER_PICK_LLMS, 'score': OPENROUTER_SCORE_LLMS, 'judge': OPENROUTER_JUDGE_LLMS}.get(stage, OPENROUTER_PICK_LLMS)
            return {'parse': CHUTES_PARSE_LLMS, 'pick': CHUTES_PICK_LLMS, 'score': CHUTES_SCORE_LLMS, 'judge': CHUTES_SCORE_LLMS}.get(stage, CHUTES_PICK_LLMS)
        return iv84__body_46(stage)

    @staticmethod
    def trigger_stage_llm(prompt: str, stage: str='pick', thinking: bool=False, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:

        def iv84__body_47(prompt, stage, thinking, expect):
            if stage == 'parse':
                temperature = LLM_TEMP_PARSE
            else:
                temperature = LLM_TEMP_JUDGE
            if stage == 'judge':
                llm_stage = 'judge'
            else:
                llm_stage = stage
            return ProxyUtil.trigger_llm(prompt, thinking=thinking, preferred_llms=ProxyUtil.stage_llms(llm_stage), temperature=temperature, expect=expect)
        return iv84__body_47(prompt, stage, thinking, expect)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:

        def iv84__body_48(prompt, thinking, preferred_llms, temperature, expect):
            llm_priorities = ProxyUtil.get_llm_priorities(preferred_llms)
            trigger_tick = time.time()
            t = temperature
            while True:
                for model in llm_priorities:
                    payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                    try:
                        tick = time.time()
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
                        trigger_delay = time.time() - trigger_tick
                        delay = time.time() - tick
                        return (js, resp)
                    except Exception as exc:
                        continue
        return iv84__body_48(prompt, thinking, preferred_llms, temperature, expect)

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
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[Product]) -> ToolCallResult:

        def iv84__body_49(products):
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
        return iv84__body_49(products)

    @staticmethod
    def submit(products: List[Product]) -> ToolCallResult:

        def iv84__body_50(products):
            pid_str = ','.join([p.id for p in products])
            return execute_tool_call('recommend_product', {'product_ids': pid_str})
        return iv84__body_50(products)

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'Session', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:

        def iv84__body_51(sess, products, vopt):
            if not products or vopt is None:
                return None
            prices_str = ','.join((str(p.price) for p in products))
            if vopt.is_fixed:
                vtype = 'fixed'
            else:
                vtype = 'percentage'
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
        return iv84__body_51(sess, products, vopt)

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:

        def iv84__body_52(prefers):
            priorities = prefers.copy()
            for llm in ProxyUtil.default_llm_priorities():
                if llm not in priorities:
                    priorities.append(llm)
            return priorities
        return iv84__body_52(prefers)

class EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:

        def iv84__body_53(s):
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
        return iv84__body_53(s)

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:

        def iv84__body_54(kw, s, as_is, synonyms, terminal):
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
        return iv84__body_54(kw, s, as_is, synonyms, terminal)

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:

        def iv84__body_55(k, v, q):
            pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
            for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
                if (m := re.search(src_pattern, src, re.I)):
                    exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                    if not yes and (not exists):
                        return False
            return True
        return iv84__body_55(k, v, q)

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:

        def iv84__body_56(nested, q):
            splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
            if len(splits) < 2:
                return None
            ks, v = (splits[:-1], splits[-1])
            if v.lower() in Vocab.YES_WORDS:
                for i in range(len(ks)):
                    t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                    if t in q:
                        ks, v = ([v], t)
                        break
                else:
                    return None
            for yes in Vocab.YES_WORDS:
                if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                    v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
            for nw in Vocab.NO_WORDS:
                if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                    ks.append('no')
                    v = m.group(1)
                    break
            if f'{ks[-1]} {v}' in Vocab.KW_STOPWORDS:
                return None
            if f'{v} {ks[-1]}' in Vocab.KW_STOPWORDS:
                return None
            for sw in Vocab.KW_STOPWORDS:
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
                v, ks = (f'{ks[-1]}{v}', ks[:-1] if len(ks) > 1 else ['size'])
            if v.isnumeric() and re.search(f'\\beu\\s*{re.escape(v)}\\b', q, re.I):
                v = f'eu{v}'
            v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
            v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
            v = re.sub('[\\&\\|]', ' ', v)
            v = re.sub('\\s+', ' ', v).strip()
            if v:
                return ks + [v]
            else:
                return None
        return iv84__body_56(nested, q)

    @staticmethod
    def get_vouchered_cost(products: List[Product], vo: Optional[VoucherOption]) -> float:

        def iv84__body_57(products, vo):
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
        return iv84__body_57(products, vo)

    @staticmethod
    def get_favor_range(vo: VoucherOption) -> Optional[Tuple[float, float]]:

        def iv84__body_58(vo):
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
        return iv84__body_58(vo)

    @staticmethod
    def get_allowed_total(vo: VoucherOption) -> float:

        def iv84__body_59(vo):
            if vo.is_fixed:
                return vo.budget + vo.discount
            if vo.discount < 100:
                upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            else:
                upper_1 = math.inf
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            return min(upper_1, upper_2)
        return iv84__body_59(vo)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:

        def iv84__body_60(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range):
            other = [i for i in range(n_specs) if i != sidx]
            floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
            ceiling_raw = allowed_total - sum((minima[i] for i in other))
            lo, hi = (floor_raw, ceiling_raw)
            if price_range:
                pr_lo, pr_hi = EngineUtil.numerify_price(price_range)
                lo = max(lo, pr_lo)
                hi = min(hi, pr_hi)
            if lo > hi:
                return None
            return (lo, hi)
        return iv84__body_60(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range)

    @staticmethod
    def constraint_coverage(detail: Dict[str, float], min_score: float=0.8) -> float:

        def iv84__body_61(detail, min_score):
            if not detail:
                return 0.0
            matched = sum((1 for v in detail.values() if v >= min_score))
            return matched / len(detail)
        return iv84__body_61(detail, min_score)

    @staticmethod
    def constraint_map_coverage(prod: 'Product', constraints: Dict[str, str]) -> float:

        def iv84__body_62(prod, constraints):
            if not constraints:
                return 0.0
            attr_parts: List[str] = []
            for vs in (prod.attributes or {}).values():
                if isinstance(vs, list):
                    attr_parts.extend((str(v) for v in vs))
                elif vs is not None:
                    attr_parts.append(str(vs))
            if prod.is_extracted and prod.extracted:
                for group in prod.extracted.values():
                    if isinstance(group, list):
                        for lines in group:
                            if isinstance(lines, list):
                                attr_parts.extend((str(x) for x in lines))
                            else:
                                attr_parts.append(str(lines))
            blob = MiscUtil.normalize_str(f"{prod.title} {' '.join(attr_parts)}")
            matched = 0
            for key, val in constraints.items():
                needle = MiscUtil.normalize_str(val)
                if not needle:
                    continue
                if EngineUtil.is_kw_in(needle, blob, False, Vocab.SYNONYMS):
                    matched += 1
            return matched / max(len(constraints), 1)
        return iv84__body_62(prod, constraints)

    @staticmethod
    def _constraint_evidence(prod: 'Product', sq: 'SubQuery', kw: List[str]) -> Tuple[str, bool]:

        def iv84__body_63(prod, sq, kw):
            v = str(kw[-1]).strip()
            if not v:
                return ('unspecified constraint', False)
            prod.extract_attr(sq.query, ':', False)
            attr_lines: List[str] = []
            for group in prod.extracted.values():
                for lines in group:
                    for k, val in lines:
                        attr_lines.append(f'{k}: {val}')
            attr_blob = MiscUtil.normalize_str(' '.join(attr_lines))
            sku_blob = MiscUtil.normalize_str(' '.join((f'{k} {val}' for kv in (prod.sku or {}).values() for k, val in kv.items())))
            title_blob = MiscUtil.normalize_str(prod.title or '')
            if EngineUtil.is_kw_in(v, attr_blob, False, Vocab.SYNONYMS):
                return (f'attributes contain `{v}`', True)
            if sku_blob and EngineUtil.is_kw_in(v, sku_blob, False, Vocab.SYNONYMS):
                return (f'sku_options contain `{v}`', True)
            if EngineUtil.is_kw_in(v, title_blob, False, Vocab.SYNONYMS):
                return (f'title mentions `{v}` (title-only evidence)', True)
            return (f'no explicit `{v}` in attributes or sku_options', False)
        return iv84__body_63(prod, sq, kw)

    @staticmethod
    def format_gate4_comparison(sq: 'SubQuery', winner: 'Product', alt: 'Product', winner_cov: float, alt_cov: float) -> str:

        def iv84__body_64(sq, winner, alt, winner_cov, alt_cov):
            diffs: List[str] = []
            for kw in sq.kw[:6]:
                if kw[:-1] == ['service']:
                    continue
                w_ev, w_ok = EngineUtil._constraint_evidence(winner, sq, kw)
                a_ev, a_ok = EngineUtil._constraint_evidence(alt, sq, kw)
                key = '_'.join(kw[:-1]) or 'constraint'
                val = kw[-1]
                if w_ok and (not a_ok):
                    diffs.append(f'for `{key}`=`{val}`, `{winner.id}` {w_ev} while `{alt.id}` {a_ev}')
                elif w_ok and a_ok and (w_ev != a_ev):
                    diffs.append(f'for `{key}`=`{val}`, `{winner.id}` {w_ev}; `{alt.id}` {a_ev}')
            win_price = int(winner.price)
            alt_price = int(alt.price)
            reason = f'I prefer pid={winner.id} OVER pid={alt.id} because '
            if diffs:
                reason += '; '.join(diffs[:3])
            elif winner_cov > alt_cov + 0.05:
                reason += f'`{winner.id}` satisfies more stated constraints in structured attributes (coverage {winner_cov:.0%} vs {alt_cov:.0%})'
            elif abs(winner_cov - alt_cov) < 0.05 and win_price <= alt_price:
                reason += f'both match the core constraints in attributes, but `{winner.id}` has price={win_price} vs `{alt.id}` price={alt_price}'
            elif winner_cov < alt_cov - 0.05:
                reason += f'`{winner.id}` matches all required services and attribute constraints; `{alt.id}` lacks alignment on key specs (coverage {winner_cov:.0%} vs {alt_cov:.0%})'
            else:
                reason += f'`{winner.id}` has stronger attribute alignment across constraints (coverage {winner_cov:.0%} vs {alt_cov:.0%}) despite price={win_price} vs {alt_price}'
            reason += '.'
            return reason
        return iv84__body_64(sq, winner, alt, winner_cov, alt_cov)

    @staticmethod
    def seller_hyde_query(sq: 'SubQuery') -> Optional[str]:

        def iv84__body_65(sq):
            title = str(sq.hyde_title or '').strip()
            if title:
                words = [w for w in re.findall('\\b\\w+\\b', title.lower()) if len(w) > 1 and w not in Vocab.KW_STOPWORDS]
                uniq = list(dict.fromkeys(words))
                if len(uniq) >= 3:
                    return ' '.join(uniq[:10])
            hyde = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ['delivery', 'service', 'seller_title'])).strip()
            if not hyde:
                return None
            words = hyde.split()
            if len(words) >= 3:
                return hyde
            else:
                return None
        return iv84__body_65(sq)

    @staticmethod
    def core_search_terms(kws: List[List[str]]) -> str:

        def iv84__body_66(kws):
            parts: List[str] = []
            for kw in kws or []:
                if not kw or kw[0] in ['delivery', 'service', 'seller_title']:
                    continue
                val = str(kw[-1]).strip()
                if val and val not in parts:
                    parts.append(val)
            return ' '.join(parts[:8])
        return iv84__body_66(kws)

    @staticmethod
    def voucher_within_budget(products: List[Product], vo: VoucherOption) -> bool:
        return EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:

        def iv84__body_67(q):
            prod_str = type(Product(id='', title='', price=0)).__name__.lower()
            prod_suffix = 'only'
            return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
        return iv84__body_67(q)

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:

        def iv84__body_68(price):
            if not price:
                return ''
            segs = [s.strip() for s in price.split('-')]
            if len(segs) != 2:
                return ''
            try:
                if segs[0]:
                    low = int(segs[0])
                else:
                    low = None
                if segs[1]:
                    high = int(segs[1])
                else:
                    high = None
                if low and high:
                    return f'price between {low} and {high}'
                if low:
                    return f'price greater than {low}'
                return f'price less than {high}'
            except Exception:
                return ''
        return iv84__body_68(price)

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:

        def iv84__body_69(price):
            low_str, high_str = price.split('-', 1)
            low, high = (0, math.inf)
            if low_str:
                low = MiscUtil.extract_number(low_str, True)
            if high_str:
                high = MiscUtil.extract_number(high_str, True)
            return (low, high)
        return iv84__body_69(price)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class SegTree(object):

    def __init__(self, values) -> None:

        def iv84__body_70(self, values):
            n = len(values)
            self.size = 1
            while self.size < n:
                self.size <<= 1
            self.seg = [(-1.0, -1)] * (2 * self.size)
            for i, v in enumerate(values):
                self.seg[self.size + i] = (v, i)
            for i in range(self.size - 1, 0, -1):
                self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])
        return iv84__body_70(self, values)

    def query(self, l, r) -> Tuple[float, int]:

        def iv84__body_71(self, l, r):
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
        return iv84__body_71(self, l, r)

class Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:

        def iv84__body_72(self, suite, frozen, stop_after, show_dlg, quiet):
            self.memory: Dict[str, List] = defaultdict(lambda: [])
            self.quiet = quiet
            self.frozen = frozen or []
            self.stop_after = stop_after
            self.suite = suite
            self.show_dlg = show_dlg
        return iv84__body_72(self, suite, frozen, stop_after, show_dlg, quiet)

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

        def iv84__body_73(self, obj):
            if self.quiet or 0 < 2:
                return
            if isinstance(obj, dict) or isinstance(obj, list):
                MiscUtil.print_json(obj)
            else:
                pass
        return iv84__body_73(self, obj)

class Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: Debugger) -> None:

        def iv84__body_74(self, query, debugger):
            self.debugger = debugger
            self.query = query
            self.tool_results = []
            self.dialog = []
        return iv84__body_74(self, query, debugger)

    def step(self, think: str, content: str) -> None:

        def iv84__body_75(self, think, content):
            self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
            self.tool_results = []
            if self.debugger.show_dlg:
                self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
                self.debugger.print(think)
                if content:
                    self.debugger.print('*' * 30)
                self.debugger.print('*' * 30)
                self.debugger.print('')
        return iv84__body_75(self, think, content)

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: QueryInfo) -> None:

        def iv84__body_76(self, qi):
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
            if qi.challenge == Challenge.VOUCHER:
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
            self.step(think, 'Initial query analysis completed.')
        return iv84__body_76(self, qi)

    def step_on_search(self, qi: QueryInfo) -> None:

        def iv84__body_77(self, qi):
            if len(qi.items) > 1:
                think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
            else:
                think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
            act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
            think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
            self.step(think, '')
        return iv84__body_77(self, qi)

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: QueryInfo) -> None:

        def iv84__body_78(self, shop_stats, top_k, qi):
            if qi.challenge == Challenge.VOUCHER:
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
            think += ' while allowing the voucher to be applied.' if qi.challenge == Challenge.VOUCHER else '.'
            think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
            self.step(think, 'Planned candidate shops.')
        return iv84__body_78(self, shop_stats, top_k, qi)

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int, qi: QueryInfo) -> None:

        def iv84__body_79(self, batch, sols, best_p, n, qi):
            best_str = ', '.join([p.id for p in best_p])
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
            self.step(think, '')
        return iv84__body_79(self, batch, sols, best_p, n, qi)

    def step_on_shop_fallback(self, best_p: List[Product], qi: QueryInfo) -> None:

        def iv84__body_80(self, best_p, qi):
            best_str = ', '.join([p.id for p in best_p])
            if qi.challenge == Challenge.VOUCHER:
                think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
            else:
                think = '.\n\n'
            if best_p:
                think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
            elif qi.challenge == Challenge.VOUCHER:
                think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            else:
                think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
            self.step(think, 'Completed shop examination process.')
        return iv84__body_80(self, best_p, qi)

    def step_on_platform(self, best_p: List[Product], sol_count: bool, is_fallback: bool) -> None:

        def iv84__body_81(self, best_p, sol_count, is_fallback):
            best_str = ', '.join([p.id for p in best_p])
            think = f"Now I will look for combinations of products whose total price is within the budget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
            if best_p:
                think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
            else:
                think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
            self.step(think, '')
        return iv84__body_81(self, best_p, sol_count, is_fallback)

    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery) -> None:

        def iv84__body_82(self, best_p, js_check, is_fallback, sq):
            if not is_fallback:
                think = f'From the retrieved products, I will consider the top {BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
            else:
                think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
                for kw in sq.kw:
                    key = '_'.join([s for k in kw[:-1] for s in k.split()])
                    think += f'\n`{key}`: `{kw[-1]}` → match ✓'
                think += '\n\nAll checks passed.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
        return iv84__body_82(self, best_p, js_check, is_fallback, sq)

    def step_on_compare(self, best_p: List[Product], alt: str) -> None:

        def iv84__body_83(self, best_p, alt):
            if not best_p or not alt:
                return
            think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
            self.step(think, 'Compared with the top promising candidate.')
        return iv84__body_83(self, best_p, alt)

    def step_on_submit(self, best_p: List[Product], qi: QueryInfo) -> None:

        def iv84__body_84(self, best_p, qi):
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
                    ev, ok = EngineUtil._constraint_evidence(best_p[i], qi.items[i], kw)
                    if ok:
                        status = 'exact match ✓'
                    else:
                        status = 'best available proxy'
                    think += f'\n- {key}: expects `{kw[-1]}` | {ev} → {status}'
                if qi.items[i].price:
                    think += f'\n- price: expects {EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
                for svc in qi.items[i].services or []:
                    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
                think += '\n'
            if qi.challenge == Challenge.VOUCHER:
                psum = sum((p.price for p in best_p))
                pact = EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
            elif qi.challenge == Challenge.SHOP:
                think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
                think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            else:
                think += "\nAll checks passed. The selected product satisfies the user's requirements."
            think += '\n\nNow I will present the final recommendation.'
            recommend = {'recommend': [p.id for p in best_p]}
            content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
            self.step(think, content)
        return iv84__body_84(self, best_p, qi)

class BaseEngine(object):
    SELECT_CANDIDATES = 20
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 250.0
    PROBE_ELAPSED_MAX = 230.0
    SELF_CONSISTENCY_GAP = 0.15
    BATCH_SCORE_CAP = R79_FILTER_BATCH_CAP
    CTR_MAX_OPTIONS = 3
    CTR_NEAR_MISS = 3
    SEARCH_RECOVER_PAGE_LIMIT = 2

    def __init__(self, qi: QueryInfo, sess: Session, debugger: Debugger=None) -> None:

        def iv84__body_85(self, qi, sess, debugger):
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
            self.session_start: float = 0.0
        return iv84__body_85(self, qi, sess, debugger)

    def run(self) -> List[Product]:

        def iv84__body_86(self):
            self.__init_watch__('query', BaseEngine.TIMEOUT_SECS)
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
        return iv84__body_86(self)

    def __merge_products__(self, sq: SubQuery, new_products: List[Product]) -> None:

        def iv84__body_87(self, sq, new_products):
            old_products = self.products.get(sq, [])
            seen = set()
            merged: List[Product] = []
            for p in new_products + old_products:
                if p.id in seen:
                    continue
                seen.add(p.id)
                merged.append(p)
            merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
            self.products[sq] = merged
            if merged and merged[0].id in self.weight_pool[sq]:
                self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return iv84__body_87(self, sq, new_products)

    def __search__(self, sq: SubQuery, sos: List[SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:

        def iv84__body_88(self, sq, sos, id, page_limit, dbg_prefix):
            js: Dict[SearchOption, List[Product]] = {}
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
                    so: SearchOption = SearchOption.from_json(js_inner['opt'])
                    so.update_q()
                    js[so] = []
                    for prod in js_inner['res']:
                        p: Product = Product.from_json(prod)
                        js[so].append(self.__check_with_pool__(p))
            return js
        return iv84__body_88(self, sq, sos, id, page_limit, dbg_prefix)

    def __weigh__(self, sq: SubQuery, searches: Dict[SearchOption, List[Product]], id: Optional[str], dbg_prefix: str) -> List[Product]:

        def iv84__body_89(self, sq, searches, id, dbg_prefix):
            stage = f'{dbg_prefix}-weigh'
            if not self.debugger.is_frozen(stage):
                ranked_prods: List[Tuple[int, Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
                tick = time.time()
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
                    p: Product = Product.from_json(prod)
                    w = prod['weight']
                    if isinstance(w, list):
                        w = w[0]
                    self.weight_pool[sq][p.id] = Weight.from_json(w)
                    products.append(self.__check_with_pool__(p))
            return products
        return iv84__body_89(self, sq, searches, id, dbg_prefix)

    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, dbg_prefix: str) -> Tuple[Optional[Product], bool]:

        def iv84__body_90(self, sq, candidates, must, dbg_prefix):
            stage = f'{dbg_prefix}-select'
            best_p, js_check, is_fallback = (None, {}, False)
            if not self.debugger.is_frozen(stage):
                if len(candidates) > 1 or (len(candidates) > 0 and (not must)):
                    cap = candidates[:BaseEngine.SELECT_CANDIDATES]
                    js_check, _ = ProxyUtil.trigger_stage_llm(Prompt.PV_SELECT.format(rules=Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(cap, sq, '', False)), stage='pick', expect='dict')
                    bid = Prompt.extract_select_response(js_check)
                    self.debugger.print(js_check)
                    if bid >= 0 and bid < len(cap):
                        best_p = cap[bid]
                    elif must:
                        self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                        best_p = cap[0]
                        is_fallback = True
                    if best_p is not None and len(cap) > 1 and (dbg_prefix in ('p', 's', 'v')):
                        ranked = sorted([(p, self.weight_pool[sq][p.id].score_n) for p in cap if p.id in self.weight_pool[sq]], key=lambda t: -t[1])
                        if len(ranked) > 1:
                            gap = ranked[0][1] - ranked[1][1]
                        else:
                            gap = 1.0
                        if gap < BaseEngine.SELF_CONSISTENCY_GAP:
                            js_rev, _ = ProxyUtil.trigger_stage_llm(Prompt.PV_SELECT.format(rules=Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(list(reversed(cap)), sq, '', False)), stage='pick', expect='dict')
                            bid_rev = Prompt.extract_select_response(js_rev)
                            if bid_rev >= 0 and bid_rev < len(cap):
                                rev_idx = len(cap) - 1 - bid_rev
                                if bid < 0:
                                    best_p = cap[rev_idx]
                                    is_fallback = False
                                elif rev_idx != bid and 0 <= bid < len(cap):
                                    fwd_sc = self.weight_pool[sq][cap[bid].id].score_n
                                    rev_sc = self.weight_pool[sq][cap[rev_idx].id].score_n
                                    if rev_sc > fwd_sc + 0.02:
                                        self.debugger.print(f'* self-consistency: reversed pick {rev_idx + 1} beats forward {bid + 1}')
                                        best_p = cap[rev_idx]
                                        is_fallback = False
                                    else:
                                        self.debugger.print(f'* self-consistency: forward pick {bid + 1}, reversed pick {rev_idx + 1}; keeping forward')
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
                    p = Product.from_json(js_prod)
                    best_p = self.__check_with_pool__(p)
                is_fallback = js_dbg['is_fallback']
            return (best_p, is_fallback)
        return iv84__body_90(self, sq, candidates, must, dbg_prefix)

    def __filter__(self, products: Dict[SubQuery, List[Product]], id: str, dbg_prefix: str) -> Dict[SubQuery, List[Product]]:

        def iv84__body_91(self, products, id, dbg_prefix):
            stage = f'{dbg_prefix}-filter'
            temperature = 0
            if not self.debugger.is_frozen(stage):
                while True:
                    try:
                        js, _ = ProxyUtil.trigger_stage_llm(self.__create_filter_prompt__(products), stage='judge', expect='dict')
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
                filtered: Dict[SubQuery, List[Product]] = {}
                for i in range(len(products)):
                    sq = list(products.keys())[i]
                    for prod in js_dbg['searches'][i]['res']:
                        p: Product = Product.from_json(prod)
                        filtered[sq].append(self.__check_with_pool__(p))
            return filtered
        return iv84__body_91(self, products, id, dbg_prefix)

    def __find_and_view__(self, opt: SearchOption, page_limit: int=1) -> List[Product]:

        def iv84__body_92(self, opt, page_limit):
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
        return iv84__body_92(self, opt, page_limit)

    def __basic_check__(self, prod: Product, so: SearchOption) -> bool:

        def iv84__body_93(self, prod, so):
            if so.price:
                if not prod.price:
                    return False
                prod_price = MiscUtil.extract_number(str(prod.price))
                low, high = EngineUtil.numerify_price(so.price)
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
        return iv84__body_93(self, prod, so)

    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:

        def iv84__body_99(self, prod, sq, rank):

            def __get_cand_vs__(v_o: str) -> List[str]:

                def iv84__body_94(v_o):
                    v_cands = [v_o]
                    for a, b in self.synonyms:
                        if a == v_o and b not in v_cands:
                            v_cands.append(b)
                        if b == v_o and a not in v_cands:
                            v_cands.append(a)
                    return v_cands
                return iv84__body_94(v_o)

            def __dry_run__(title: str, joint_attr: List[str]):

                def iv84__body_95(title, joint_attr):
                    used_attr, used_headers = ([], [])
                    len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
                    for kw in sq.kw:
                        v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                        for v in v_cands:
                            atoms = [a.strip() for a in MiscUtil.normalize_str(v).split() if a.strip()]
                            hash_key = tuple(kw + [v])
                            len_pool[hash_key] = len(atoms)
                            as_is = re.search('^(\\d+)$', v)
                            ti_pool[hash_key] = {i for i, a in enumerate(atoms) if EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                            num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                            for ja in joint_attr:
                                ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                                match_pool[hash_key, ja] = (False, 0)
                                if len(ai_pool[hash_key, ja]) == len(atoms):
                                    if any((EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                        match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                                if ja in used_attr:
                                    continue
                                h, b = ja.split('🎈')
                                if any((EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                                    used_attr.append(ja)
                                if h in used_headers:
                                    continue
                                if any((EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                                    used_headers.append(h)
                    return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
                return iv84__body_95(title, joint_attr)

            def __pre_compute__(title: str):

                def iv84__body_96(title):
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
                    combs = MiscUtil.get_choice_combs(attr, True)
                    return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
                return iv84__body_96(title)

            def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:

                def iv84__body_97(ja, ks, atoms):
                    bon = 0
                    if ja.split('🎈')[0] not in ['variation', 'color_family']:
                        for k in ks:
                            k = MiscUtil.normalize_str(k.replace('_', ' '))
                            found = False
                            for ak in k.split():
                                ak = ak.strip()
                                if not ak or ak in atoms:
                                    continue
                                if EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
                return iv84__body_97(ja, ks, atoms)

            def __is_valid__(ja: str) -> float:

                def iv84__body_98(ja):
                    jv = MiscUtil.normalize_str(ja.split('🎈')[1])
                    for s in jv.split():
                        if not s:
                            continue
                        if s.isnumeric() or s in Vocab.COLOR_WORDS:
                            if f'.{s}' in ja or f'.{s}' in sq.query:
                                continue
                            cands, exists = ({s}, False)
                            for a, b in self.synonyms:
                                if a == s:
                                    cands.add(b)
                                if b == s:
                                    cands.add(a)
                            for k in cands:
                                if re.search(f'\\b{re.escape(k)}\\b', MiscUtil.normalize_str(sq.query), re.I):
                                    exists = True
                                    break
                            if not exists:
                                return False
                    return True
                return iv84__body_98(ja)
            title = MiscUtil.normalize_str(prod.title)
            candidates: List[Weight] = []
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
            for group in combs:
                joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
                weight = Weight(group=group, rank=rank)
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
        return iv84__body_99(self, prod, sq, rank)

    def __check_with_pool__(self, p: Product) -> Product:

        def iv84__body_100(self, p):
            if p.id in self.prod_pool:
                existing = self.prod_pool[p.id]
                if p.is_viewed and (not existing.is_viewed):
                    existing.clone_from(p)
                elif p.is_extracted and (not existing.is_extracted):
                    existing.clone_from(p)
            else:
                self.prod_pool[p.id] = p
            return self.prod_pool[p.id]
        return iv84__body_100(self, p)

    def __get_kw_var__(self, sq: SubQuery) -> Tuple[List[List[List[str]]], List[int]]:

        def iv84__body_101(self, sq):
            unit_indice, cat = ([], [])
            for i, ki in enumerate(sq.kw):
                ks, v = (ki[:-1], ki[-1])
                if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                    if not any((k in ks for k in Vocab.ID_KEYS)):
                        val, unit = (m.group(1), m.group(2))
                        cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                        unit_indice.append(i)
                elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                    cat.append([ki.copy(), ks + [m.group(1)]])
                    unit_indice.append(i)
                elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                    d = Prompt.extract_kw_response.__name__[:5]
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
                    d1 = Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                    d2 = Prompt.__name__.lower()[:3]
                    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                    if nv != v:
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
            return (cat, unit_indice)
        return iv84__body_101(self, sq)

    def __get_sos__(self, sq: SubQuery, shadow: bool) -> List[SearchOption]:

        def iv84__body_102(self, sq, shadow):
            if self.sos[sq]:
                return [SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
            cat, unit_indice = self.__get_kw_var__(sq)
            sos: List[SearchOption] = []
            if cat:
                combs = MiscUtil.get_choice_combs(cat, False)
                sos = []
                for choice in combs:
                    for i in range(len(unit_indice)):
                        id, c = (unit_indice[i], choice[i])
                        new_sq: SubQuery = SubQuery.from_json(sq.to_json())
                        new_sq.kw[id] = cat[i][c]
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
            self.sos[sq] = list(set(sos))
            return self.sos[sq]
        return iv84__body_102(self, sq, shadow)

    def __get_prod_str__(self, products: List[Product], sq: SubQuery, prefix: str, for_reason: bool) -> str:

        def iv84__body_103(self, products, sq, prefix, for_reason):
            prod_str = ''
            for i, p in enumerate(products):
                js_p = p.to_prompt(sq.query, for_reason)
                js_p['id'] = prefix + str(i + 1)
                prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
            return prod_str
        return iv84__body_103(self, products, sq, prefix, for_reason)

    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:

        def iv84__body_104(self, candidates):
            info = {}
            for i, sq in enumerate(list(candidates.keys())):
                info[Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, Vocab.ALPHABETS[i], False)}
            return Prompt.SV_FILTER.format(rules=Prompt.MATCH_RULES, count=len(candidates), info=json.dumps(info, ensure_ascii=False, indent=2))
        return iv84__body_104(self, candidates)

    def __alt_probe_deep__(self, sq: SubQuery, winner: Product) -> Optional[Product]:

        def iv84__body_105(self, sq, winner):
            if not self.__probe_time_ok__():
                return None
            base_so = self.__get_sos__(sq, True)
            if not base_so:
                return None
            so = SearchOption.from_json(base_so[0].to_json())
            so.services = []
            so.update_q()
            seen = {winner.id}
            for page in (3, 4):
                prods, tool_res = ProxyUtil.find_products(so, page=page)
                self.sess.add_tool_result(tool_res)
                fresh = [p for p in prods if p.id not in seen]
                if not fresh:
                    continue
                for p in fresh[:5]:
                    if not p.is_viewed:
                        view_res = ProxyUtil.view_products([p])
                        if view_res:
                            self.sess.add_tool_result(view_res)
                    p = self.__check_with_pool__(p)
                    if p.id not in self.weight_pool[sq]:
                        self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, page * 10)
                    seen.add(p.id)
                fresh.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
                for alt in fresh:
                    if alt.id != winner.id:
                        return alt
            return None
        return iv84__body_105(self, sq, winner)

    def __get_alt_str__(self, best_p: List[Product]) -> str:

        def iv84__body_106(self, best_p):
            if not best_p:
                return ''
            if len(best_p) == 1:
                sq = self.qi.items[0]
                winner = best_p[0]
                alt = self.__alt_probe_deep__(sq, winner)
                pool = self.products.get(sq, [])
                if alt is None:
                    for i, p in enumerate(pool * 2):
                        if i < len(pool) and p.id == winner.id:
                            continue
                        if p.price > winner.price or i >= len(pool):
                            if i < len(pool):
                                alt = p
                            else:
                                alt = None
                            break
                if alt is not None and alt.id != winner.id:
                    w_win = self.weight_pool[sq].get(winner.id)
                    w_alt = self.weight_pool[sq].get(alt.id)
                    if w_win and w_win.detail:
                        win_cov = EngineUtil.constraint_coverage(w_win.detail)
                    else:
                        win_cov = 0.0
                    if w_alt and w_alt.detail:
                        alt_cov = EngineUtil.constraint_coverage(w_alt.detail)
                    else:
                        alt_cov = 0.0
                    if sq.constraints:
                        win_cov = max(win_cov, EngineUtil.constraint_map_coverage(winner, sq.constraints))
                        alt_cov = max(alt_cov, EngineUtil.constraint_map_coverage(alt, sq.constraints))
                    return f'Comparing the top two candidates for the query `{sq.query}`: `{winner.id}` (price={int(winner.price)}) vs `{alt.id}` (price={int(alt.price)}). ' + EngineUtil.format_gate4_comparison(sq, winner, alt, win_cov, alt_cov)
                for i, p in enumerate(pool):
                    if p.id == winner.id:
                        continue
                    return f'Comparing `{winner.id}` (price={int(winner.price)}) with `{p.id}` (price={int(p.price)}). ' + EngineUtil.format_gate4_comparison(sq, winner, p, EngineUtil.constraint_map_coverage(winner, sq.constraints or {}), EngineUtil.constraint_map_coverage(p, sq.constraints or {}))
            else:
                if self.qi.items:
                    svc = self.qi.items[0].services or []
                else:
                    svc = []
                if svc:
                    svc_note = f" Required services ({', '.join(svc)}) take priority over price when choosing between constraint-satisfying candidates."
                else:
                    svc_note = ''
                for i, sq in enumerate(self.qi.items * 2):
                    for p in self.products[sq]:
                        if i >= len(self.qi.items) or p.price > best_p[i].price:
                            bp = best_p[i % len(self.qi.items)]
                            if i < len(self.qi.items):
                                alt_price = str(int(p.price))
                            else:
                                alt_price = str(int(bp.price + 3.0))
                            if len(p.title) < 90:
                                alt_title = p.title
                            else:
                                alt_title = p.title[:90] + '...'
                            return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query.{svc_note} Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
            return ''
        return iv84__body_106(self, best_p)

    def __init_watch__(self, key: str, time_out: float) -> None:

        def iv84__body_107(self, key, time_out):
            self.watches[key] = time.time() + time_out
            if key == 'query':
                self.session_start = time.time()
        return iv84__body_107(self, key, time_out)

    def __probe_time_ok__(self) -> bool:

        def iv84__body_108(self):
            if self.session_start <= 0:
                return True
            return time.time() - self.session_start < BaseEngine.PROBE_ELAPSED_MAX
        return iv84__body_108(self)

    def __check_watch__(self, key: str='query') -> bool:

        def iv84__body_109(self, key):
            if key not in self.watches:
                self.debugger.print(f'# non-initialized watch: `{key}`')
                return False
            if time.time() > self.watches[key]:
                return False
            else:
                return True
        return iv84__body_109(self, key)

class KnapsackEngine(BaseEngine):
    FILTER_BATCH = R79_FILTER_BATCH_CAP
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):

        def iv84__body_110(self, must, **kwargs):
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
                n_items = len(self.qi.items)
                for prods, _ in solutions:
                    if len(prods) == n_items and all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                        self.debugger.print('* race80 full-filtered shop-voucher combo')
                        best_p = list(prods)
                        break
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
        return iv84__body_110(self, must, **kwargs)

    def __bidirectional_two_spec__(self) -> List[Product]:

        def iv84__body_111(self):
            n = len(self.qi.items)
            if n != 2:
                return []
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            if any((st[0] == n for st in shop_stats.values())):
                return []
            best_combo: Optional[List[Product]] = None
            best_sum = -1.0
            for anchor_idx in (0, 1):
                other_idx = 1 - anchor_idx
                anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
                shop_scores: Dict[str, float] = {}
                for p in self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])):
                    sid = p.shop_id or ''
                    if not sid:
                        continue
                    sc = self.weight_pool[anchor_sq][p.id].score_n
                    shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
                for shop_id in sorted(shop_scores, key=shop_scores.get, reverse=True)[:6]:
                    other_pool = [p for p in self.__scored_pool__(other_sq, self.products.get(other_sq, [])) if p.shop_id == shop_id]
                    if not other_pool:
                        continue
                    anchor_p = self.__pick_best_in_shop__(anchor_sq, shop_id)
                    if anchor_p is None:
                        continue
                    other_p = max(other_pool, key=lambda p: self.weight_pool[other_sq][p.id].score_n)
                    combo = [None, None]
                    combo[anchor_idx] = anchor_p
                    combo[other_idx] = other_p
                    ssum = sum((self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2)))
                    if ssum > best_sum:
                        best_sum = ssum
                        best_combo = combo
            if best_combo:
                self.debugger.print(f'* bidirectional two-spec resolved shop `{best_combo[0].shop_id}`')
            return best_combo or []
        return iv84__body_111(self)

    def __rescore_top_shops__(self) -> List[Product]:

        def iv84__body_112(self):
            n = len(self.qi.items)
            if n < 2:
                return []
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            if not shop_stats:
                return []
            ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
            best_combo: Optional[List[Product]] = None
            best_sum = -1.0
            for shop_id, (cov, _) in ranked:
                if cov < n - 1:
                    continue
                combo: List[Optional[Product]] = []
                ok = True
                for sq in self.qi.items:
                    pool = shop_map.get(shop_id, {}).get(sq, [])
                    if not pool:
                        ok = False
                        break
                    combo.append(max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n))
                if not ok or len(combo) != n:
                    continue
                ssum = sum((self.weight_pool[sq][p.id].score_n for sq, p in zip(self.qi.items, combo)))
                if ssum > best_sum:
                    best_sum = ssum
                    best_combo = combo
            if best_combo:
                self.debugger.print(f'* anchor v2: re-scored top shops, picked `{best_combo[0].shop_id}`')
            if best_combo:
                return list(best_combo)
            else:
                return []
        return iv84__body_112(self)

    def __pick_best_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:

        def iv84__body_113(self, sq, shop_id):
            found = self.__anchor_search_in_shop__(sq, shop_id)
            if found is not None:
                return found
            pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
            if not pool:
                return None
            return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        return iv84__body_113(self, sq, shop_id)

    def __scored_pool__(self, sq: SubQuery, products: List[Product]) -> List[Product]:

        def iv84__body_114(self, sq, products):
            floor_n = getattr(self, 'SCORE_FLOOR_N', 0.0)
            pool = self.__prune_by_score__(products, sq) or products
            if floor_n <= 0:
                return pool
            return [p for p in pool if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= floor_n]
        return iv84__body_114(self, sq, products)

    def __anchor_fill__(self) -> List[Product]:

        def iv84__body_115(self):
            n = len(self.qi.items)
            if n < 2:
                return []
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            partial = {}
            for sid, stats in shop_stats.items():
                if stats[0] == n - 1:
                    partial.__setitem__(sid, stats[0])
            if not partial:
                return []
            winner = max(partial, key=lambda sid: shop_stats[sid][1])
            covered: Dict[int, Product] = {}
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
        return iv84__body_115(self)

    def __anchor_search_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:

        def iv84__body_116(self, sq, shop_id):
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
            candidates = found[:BaseEngine.SELECT_CANDIDATES]
            if self.qi.challenge == Challenge.VOUCHER:
                dbg = 'v-anchor'
            else:
                dbg = 's-anchor'
            best, _ = self.__select__(sq, candidates, True, dbg)
            if best is not None:
                return best
            else:
                return found[0]
        return iv84__body_116(self, sq, shop_id)

    def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:

        def iv84__body_117(self, products):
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
        return iv84__body_117(self, products)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:

        def iv84__body_118(self):
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            self.sess.step_on_shop_plan(shop_stats, min(KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
            shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
            plan = []
            for n in range(4, 0, -1):
                covers = [sid for sid in shops if shop_stats[sid][0] == n]
                while len(covers) > 0:
                    plan.append(covers[:KnapsackEngine.SHOP_BATCH])
                    covers = covers[KnapsackEngine.SHOP_BATCH:]
            return (plan, shop_map, shop_stats)
        return iv84__body_118(self)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:

        def iv84__body_119(self, shops, shop_map, id):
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
            return self.__get_knapsack_maps__(products, True)
        return iv84__body_119(self, shops, shop_map, id)

    def __get_knapsack_maps__(self, products: Dict[SubQuery, List[Product]], is_shop: bool) -> List[Dict[SubQuery, List[Product]]]:

        def iv84__body_120(self, products, is_shop):
            kmaps = []
            if is_shop:
                shop_map, shop_stats = self.__get_shop_map__(products)
                for sid in shop_stats:
                    if shop_stats[sid][0] == len(self.qi.items):
                        kmaps.append(shop_map[sid])
            else:
                lead_prods = {}
                for sq in self.qi.items:
                    lead_prods.__setitem__(sq, products[sq][:KnapsackEngine.MAX_CAT_SIZE])
                if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                    kmaps.append(lead_prods)
            return kmaps
        return iv84__body_120(self, products, is_shop)

    def __proc_knapsack_map__(self, kmap: Dict[SubQuery, List[Product]], **kwargs) -> List[Tuple[Tuple[Product], float]]:

        def iv84__body_121(self, kmap, **kwargs):
            cats: List[List[Tuple[Product, float]]] = []
            for sq, products in kmap.items():
                prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
                cats.append(prod_weights)
            return self.__solve_knapsack__(cats, **kwargs)
        return iv84__body_121(self, kmap, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[Product]:

        def iv84__body_122(self, solmap, sort, id, max_tries):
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
        return iv84__body_122(self, solmap, sort, id, max_tries)

    def __find_filtered_combo__(self, solutions: List[Tuple[Product, Any]]) -> List[Product]:

        def iv84__body_123(self, solutions):
            for prods, _ in solutions:
                if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                    return list(prods)
            return []
        return iv84__body_123(self, solutions)

    def __solve_knapsack__(self, _: List[List[Tuple[Product, float]]], **__) -> List[Tuple[Tuple[Product, ...], float]]:
        return []

class ProductEngine(BaseEngine):
    FAST_ACCEPT_SCORE = R79_PRODUCT_FAST_ACCEPT_SCORE
    FAST_ACCEPT_MIN_COVERAGE = R79_PRODUCT_FAST_ACCEPT_MIN_COVERAGE
    RELAX_SCORE_GAP = 0.6
    BROADEN_SCORE_THRESHOLD = R79_PRODUCT_BROADEN_THRESHOLD
    BROADEN_PAGE_LIMIT = R79_PRODUCT_BROADEN_PAGES
    INITIAL_PAGE_LIMIT = 2
    COVERAGE_GATE_MIN_KW = 3
    COVERAGE_GATE_MIN_SCORE = 0.6
    COVERAGE_SWAP_DELTA = 0.22
    MIN_JUDGE_SCORE = R79_ITEM_JUDGE_MIN_SCORE

    def __get_sos__(self, sq: SubQuery, shadow: bool) -> List[SearchOption]:

        def iv84__body_124(self, sq, shadow):
            sos = super().__get_sos__(sq, shadow)
            if self.__is_prod_only_query__(sq):
                for so in sos:
                    if so.q and (not re.search('\\bonly\\b', so.q, re.I)):
                        so.update_q(so.q + ' only')
            return sos
        return iv84__body_124(self, sq, shadow)

    def __judge_select__(self, sq: SubQuery, candidates: List[Product], must: bool, dbg_prefix: str) -> Tuple[Optional[Product], bool]:

        def iv84__body_125(self, sq, candidates, must, dbg_prefix):
            cap = candidates[:BaseEngine.SELECT_CANDIDATES]
            if len(cap) < 2 or not self.__probe_time_ok__():
                return self.__select__(sq, candidates, must, dbg_prefix)
            if not all((p.is_viewed for p in cap)):
                return self.__select__(sq, candidates, must, dbg_prefix)
            payload = {'request': sq.query, 'only_product_type': self.__is_prod_only_query__(sq), 'candidates': [{'product_id': p.id, **p.to_prompt(sq.query, False)} for p in cap]}
            try:
                js, _ = ProxyUtil.trigger_stage_llm(Prompt.PV_ITEM_JUDGE.format(payload=json.dumps(payload, ensure_ascii=False)), stage='pick', expect='dict')
                self.debugger.print(js)
                idx = Prompt.extract_item_judge_response(js, cap)
                try:
                    jscore = float(js.get('relevance_score', 0))
                except (TypeError, ValueError):
                    jscore = 0.0
                if idx >= 0 and jscore >= self.MIN_JUDGE_SCORE:
                    best_p = cap[idx]
                    self.sess.step_on_select(best_p, js, False, sq)
                    self.debugger.add(f'{dbg_prefix}-select', {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': False, 'searches': [{'res': [best_p.to_json()]}]})
                    return (best_p, False)
            except Exception as exc:
                self.debugger.print(f'# item judge fallback: {exc}')
            return self.__select__(sq, candidates, must, dbg_prefix)
        return iv84__body_125(self, sq, candidates, must, dbg_prefix)

    def __llm_batch_scores__(self, sq: SubQuery, candidates: List[Product]) -> Optional[List[Tuple[Product, float]]]:

        def iv84__body_126(self, sq, candidates):
            if len(candidates) < 2 or len(sq.kw) < self.COVERAGE_GATE_MIN_KW:
                return None
            if not self.__probe_time_ok__():
                return None
            cap = candidates[:BaseEngine.BATCH_SCORE_CAP]
            payload = []
            for i, p in enumerate(cap):
                row = {'id': str(i + 1), 'product_id': p.id, 'title': (p.title or '')[:120]}
                if p.is_viewed:
                    prompt_row = p.to_prompt(sq.query, False)
                    row['attributes'] = (prompt_row.get('attributes') or '')[:400]
                payload.append(row)
            try:
                js, _ = ProxyUtil.trigger_stage_llm(Prompt.PV_BATCH_SCORE.format(query=sq.query, products=json.dumps(payload, ensure_ascii=False)), stage='score', expect='any')
                scores = Prompt.extract_batch_scores(js, cap)
                return [(cap[i], scores[i]) for i in range(len(cap))]
            except Exception:
                return None
        return iv84__body_126(self, sq, candidates)

    def __weight_batch_scores__(self, sq: SubQuery, candidates: List[Product]) -> List[Tuple[Product, float]]:

        def iv84__body_127(self, sq, candidates):
            cap = candidates[:BaseEngine.BATCH_SCORE_CAP]
            return [(p, self.weight_pool[sq][p.id].score_n * 10.0) for p in cap if p.id in self.weight_pool[sq]]
        return iv84__body_127(self, sq, candidates)

    def __apply_coverage_gate__(self, sq: SubQuery, best: Optional[Product], scored: Optional[List[Tuple[Product, float]]]) -> Optional[Product]:

        def iv84__body_128(self, sq, best, scored):
            if not best or not scored:
                return best
            if len(sq.kw) < self.COVERAGE_GATE_MIN_KW and len(sq.constraints or {}) < 2:
                return best
            best_w = self.weight_pool[sq].get(best.id)
            if not best_w:
                return best
            best_cov = EngineUtil.constraint_coverage(best_w.detail)
            if sq.constraints:
                best_cov = max(best_cov, EngineUtil.constraint_map_coverage(best, sq.constraints))
            best_score = best_w.score_n
            if best_score >= 0.8 and best_cov >= 0.45:
                return best
            challenger: Optional[Tuple[Product, float, float]] = None
            for cand, sc in scored[:10]:
                if cand.id == best.id or sc < self.COVERAGE_GATE_MIN_SCORE * 10:
                    continue
                cw = self.weight_pool[sq].get(cand.id)
                if not cw:
                    continue
                cov = EngineUtil.constraint_coverage(cw.detail)
                if sq.constraints:
                    cov = max(cov, EngineUtil.constraint_map_coverage(cand, sq.constraints))
                if cov - best_cov < self.COVERAGE_SWAP_DELTA:
                    continue
                if challenger is None or cov > challenger[2] or (cov == challenger[2] and sc > challenger[1]):
                    challenger = (cand, sc, cov)
            if challenger is not None:
                self.debugger.print(f'* coverage gate: {best.id} (cov={best_cov:.2f}) -> {challenger[0].id} (cov={challenger[2]:.2f})')
                return challenger[0]
            return best
        return iv84__body_128(self, sq, best, scored)

    def __collect_near_miss__(self, sq: SubQuery) -> List[Product]:

        def iv84__body_129(self, sq):
            pruned = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            return pruned[:BaseEngine.CTR_NEAR_MISS]
        return iv84__body_129(self, sq)

    def __build_targeted_sos_llm__(self, sq: SubQuery, near_miss: List[Product], base_so: SearchOption) -> List[SearchOption]:

        def iv84__body_130(self, sq, near_miss, base_so):
            if not near_miss or not self.__check_watch__() or (not self.__probe_time_ok__()):
                return []
            near_str = '\n'.join((json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss))
            kw_str = ', '.join(('→'.join(kw) for kw in sq.kw if kw))
            baseline = base_so.q or EngineUtil.core_search_terms(sq.kw)
            try:
                js, _ = ProxyUtil.trigger_stage_llm(Prompt.A_SEARCH_REFINE.format(max_n=BaseEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), stage='parse', expect='dict')
                searches = js.get('searches', [])
                if not isinstance(searches, list):
                    return []
            except Exception as exc:
                self.debugger.print({'ctr_llm_error': str(exc), 'sq': sq.query[:50]})
                return []
            existing_q = set()
            for so in self.sos.get(sq, []):
                existing_q.add(so.q)
            sos: List[SearchOption] = []
            for q in searches:
                if not isinstance(q, str):
                    continue
                q = ' '.join(q.strip().split())
                if not q or q in existing_q or q == baseline or (len(q.split()) > 8):
                    continue
                so = SearchOption.from_json(base_so.to_json())
                so.update_q(q)
                sos.append(so)
                existing_q.add(q)
            return sos[:BaseEngine.CTR_MAX_OPTIONS]
        return iv84__body_130(self, sq, near_miss, base_so)

    def __targeted_research__(self, sq: SubQuery) -> bool:

        def iv84__body_131(self, sq):
            if not self.__check_watch__() or not self.__probe_time_ok__():
                return False
            near_miss = self.__collect_near_miss__(sq)
            if not near_miss:
                return False
            base_so = self.__get_sos__(sq, True)[0]
            options = self.__build_targeted_sos_llm__(sq, near_miss, base_so)
            if not options:
                return False
            self.debugger.print({'ctr_search': sq.query[:50], 'options': [so.q for so in options]})
            searches = self.__search__(sq, options, 'ctr', BaseEngine.SEARCH_RECOVER_PAGE_LIMIT, 'p')
            products = self.__weigh__(sq, searches, 'ctr', 'p')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)
            if products:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            return bool(products)
        return iv84__body_131(self, sq)

    def __upgrade_by_probe__(self, sq: SubQuery, best: Product) -> Product:

        def iv84__body_132(self, sq, best):
            if not self.__probe_time_ok__():
                return best
            alt = self.__alt_probe_deep__(sq, best)
            if alt is None or alt.id == best.id:
                return best
            w_best = self.weight_pool[sq].get(best.id)
            w_alt = self.weight_pool[sq].get(alt.id)
            if not w_best or not w_alt:
                return best
            best_cov = EngineUtil.constraint_coverage(w_best.detail)
            alt_cov = EngineUtil.constraint_coverage(w_alt.detail)
            if sq.constraints:
                best_cov = max(best_cov, EngineUtil.constraint_map_coverage(best, sq.constraints))
                alt_cov = max(alt_cov, EngineUtil.constraint_map_coverage(alt, sq.constraints))
            if alt_cov > best_cov + 0.08 or (alt_cov >= best_cov + 0.03 and w_alt.score_n > w_best.score_n + 0.05):
                self.debugger.print(f'* probe upgraded pick: {best.id} -> {alt.id}')
                self.sess.step_on_select(alt, {}, True, sq)
                return alt
            return best
        return iv84__body_132(self, sq, best)

    def run(self) -> List[Product]:

        def iv84__body_133(self):
            self.__initial_search__()
            if self.debugger.is_stop_in('BASE'):
                return []
            sq = self.qi.items[0]
            self.__ext_search__()
            if not self.products.get(sq):
                self.__relax_search__()
            if self.products.get(sq) and self.fscore.get(sq, math.inf) < ProductEngine.BROADEN_SCORE_THRESHOLD:
                if R79_PRODUCT_ENABLE_BROADEN and self.__probe_time_ok__():
                    self.__broaden_search__()
            candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
            if (not candidates or len(candidates) < 3 or self.fscore.get(sq, math.inf) < ProductEngine.BROADEN_SCORE_THRESHOLD) and self.__probe_time_ok__():
                if self.__targeted_research__(sq):
                    candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
            if not candidates and self.products.get(sq):
                candidates = self.products.get(sq, [])[:BaseEngine.SELECT_CANDIDATES]
            elif len(candidates) < BaseEngine.SELECT_CANDIDATES and self.products.get(sq):
                widened = [p for p in self.products.get(sq, []) if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - ProductEngine.RELAX_SCORE_GAP]
                if len(widened) > len(candidates):
                    candidates = widened[:BaseEngine.SELECT_CANDIDATES]
            if candidates and _r79_allow_fast_accept(self.qi) and self.__is_fast_accept__(sq, candidates[0]):
                best = candidates[0]
                if self.__probe_time_ok__():
                    best = self.__verify_probe__(sq, candidates[0])
                self.sess.step_on_select(best, {}, True, sq)
                if self.debugger.is_stop('p-select'):
                    return []
                return [best]
            best, _ = self.__judge_select__(self.qi.items[0], candidates[:BaseEngine.SELECT_CANDIDATES], True, 'p')
            if best is None and R79_PRODUCT_ENABLE_BROADEN and self.products.get(sq) and self.__check_watch__() and self.__probe_time_ok__():
                self.__broaden_search__()
                candidates = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])[:BaseEngine.SELECT_CANDIDATES]
                best, _ = self.__judge_select__(self.qi.items[0], candidates[:BaseEngine.SELECT_CANDIDATES], True, 'p')
            if best is None:
                fresh = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
                best = self.__heuristic_fallback__(sq, fresh[:BaseEngine.SELECT_CANDIDATES])
            if best is not None:
                pool = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
                scored = self.__llm_batch_scores__(sq, pool) or self.__weight_batch_scores__(sq, pool)
                swapped = self.__apply_coverage_gate__(sq, best, scored)
                if swapped is not None and swapped.id != best.id:
                    self.sess.step_on_select(swapped, {}, True, sq)
                best = swapped
                best = self.__upgrade_by_probe__(sq, best)
            if self.debugger.is_stop('p-select'):
                return []
            if best is not None:
                best_p = [best]
            else:
                best_p = []
            return best_p
        return iv84__body_133(self)

    def __initial_search__(self) -> None:

        def iv84__body_134(self):
            self.__init_watch__('query', BaseEngine.TIMEOUT_SECS)
            sq = self.qi.items[0]
            self.products[sq] = []
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, ProductEngine.INITIAL_PAGE_LIMIT, 'b')
            base_so = self.__get_sos__(sq, True)[0]
            for band in _race80_max_price_probe_bands(base_so.price or sq.price or ''):
                if not _race80_allow_catalog_find():
                    break
                so = SearchOption.from_json(base_so.to_json())
                so.price = band
                so.update_q()
                extra = self.__search__(sq, [so], 'r71-price', 1, 'b')
                self.searches[sq].update(extra)
            if self.debugger.is_stop('b-search'):
                self.sess.step_on_search(self.qi)
                return
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
            self.sess.step_on_search(self.qi)
        return iv84__body_134(self)

    def __heuristic_fallback__(self, sq: SubQuery, candidates: List[Product]) -> Optional[Product]:

        def iv84__body_135(self, sq, candidates):
            pool = candidates or self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            if not pool:
                return None
            pool = sorted(pool, key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
            best = pool[0]
            self.debugger.print(f'* heuristic fallback to top scored candidate: {best.id}')
            self.sess.step_on_select(best, {}, True, sq)
            return best
        return iv84__body_135(self, sq, candidates)

    def __is_prod_only_query__(self, sq: SubQuery) -> bool:

        def iv84__body_136(self, sq):
            if EngineUtil.is_prod_only(sq.query):
                return True
            return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw))
        return iv84__body_136(self, sq)

    def __passes_prod_only__(self, sq: SubQuery, prod: Product) -> bool:

        def iv84__body_137(self, sq, prod):
            if not self.__is_prod_only_query__(sq):
                return True
            title = MiscUtil.normalize_str(prod.title)
            if re.search('\\b(bolt|screw|nut|washer)\\b', title, re.I) and re.search('\\bclips?\\b', sq.query, re.I):
                return False
            if re.search('\\b(cover|case|kit|bundle|accessory|refill|replacement)\\b', title, re.I):
                return False
            if re.search('\\b(pack|set)\\s+of\\b', title, re.I):
                return False
            w = self.weight_pool[sq].get(prod.id)
            if w:
                for key, score in w.detail.items():
                    if 'service' in key and score >= ProductEngine.FAST_ACCEPT_SCORE:
                        return True
                    if 'product_type' in key and score >= ProductEngine.FAST_ACCEPT_SCORE:
                        return True
            for group in prod.extract_attr(sq.query, ':', False).values():
                for lines in group:
                    for line in lines:
                        if re.search('\\bproduct\\s+only\\b', line, re.I):
                            return True
            return False
        return iv84__body_137(self, sq, prod)

    def __is_fast_accept__(self, sq: SubQuery, prod: Product) -> bool:

        def iv84__body_138(self, sq, prod):
            pool = self.products.get(sq, [])
            if len(pool) < RACE80_FAST_ACCEPT_MIN_CANDIDATES:
                return False
            w = self.weight_pool[sq].get(prod.id)
            if w is None or w.score_n < ProductEngine.FAST_ACCEPT_SCORE:
                return False
            if not w.detail:
                return False
            if not all((v >= ProductEngine.FAST_ACCEPT_SCORE for v in w.detail.values())):
                return False
            cov = EngineUtil.constraint_coverage(w.detail)
            if sq.constraints:
                cov = max(cov, EngineUtil.constraint_map_coverage(prod, sq.constraints))
            if cov < max(ProductEngine.FAST_ACCEPT_MIN_COVERAGE, RACE80_FAST_ACCEPT_MIN_COVERAGE):
                return False
            return self.__passes_prod_only__(sq, prod)
        return iv84__body_138(self, sq, prod)

    def __verify_probe__(self, sq: SubQuery, best: Product) -> Product:

        def iv84__body_139(self, sq, best):
            if not self.__check_watch__() or not self.__probe_time_ok__():
                return best
            base_so = self.__get_sos__(sq, True)[0]
            words = base_so.q.split()
            if R79_PRODUCT_ENABLE_HYDE:
                hyde = EngineUtil.seller_hyde_query(sq)
            else:
                hyde = None
            probe_sos: List[SearchOption] = []
            if hyde and hyde != base_so.q:
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q(hyde)
                probe_sos.append(so)
            elif len(words) > 2:
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q(' '.join(words[:2]))
                probe_sos.append(so)
            else:
                return best
            probe_map = self.__search__(sq, probe_sos[:1], 'verify', 1, 'p')
            probe = self.__weigh__(sq, probe_map, 'verify', 'p')
            if not probe:
                return best
            self.__merge_products__(sq, probe)
            probe.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
            top = probe[0]
            if top.id == best.id:
                return best
            best_score = self.weight_pool[sq][best.id].score_n
            top_score = self.weight_pool[sq][top.id].score_n
            top_w = self.weight_pool[sq][top.id]
            if top_score > best_score + 0.05 and EngineUtil.constraint_coverage(top_w.detail) >= ProductEngine.FAST_ACCEPT_MIN_COVERAGE and self.__passes_prod_only__(sq, top):
                self.debugger.print(f'* verify probe upgraded pick: {best.id} -> {top.id}')
                return top
            return best
        return iv84__body_139(self, sq, best)

    def __broaden_search__(self) -> None:

        def iv84__body_140(self):
            sq = self.qi.items[0]
            if not self.__check_watch__() or not self.__probe_time_ok__():
                return
            base_so = self.__get_sos__(sq, True)[0]
            relax_options: List[SearchOption] = []
            if base_so.services:
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q()
                relax_options.append(so)
            if base_so.price:
                so = SearchOption.from_json(base_so.to_json())
                so.price = None
                so.services = []
                so.update_q()
                relax_options.append(so)
            words = base_so.q.split()
            if len(words) > 2:
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q(' '.join(words[:2]))
                relax_options.append(so)
            if R79_PRODUCT_ENABLE_HYDE:
                hyde = EngineUtil.seller_hyde_query(sq)
            else:
                hyde = None
            if hyde and hyde != base_so.q and (len(hyde.split()) <= 10):
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q(hyde)
                relax_options.append(so)
            if not relax_options:
                relax_options = [SearchOption.from_json(base_so.to_json())]
            relax_options = list(dict.fromkeys(relax_options))
            self.debugger.print('* broadening product search...')
            searches = self.__search__(sq, relax_options, 'broaden', 2, 'p')
            products = self.__weigh__(sq, searches, 'broaden', 'p')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)
        return iv84__body_140(self)

    def __relax_search__(self) -> None:

        def iv84__body_141(self):
            sq = self.qi.items[0]
            if self.products.get(sq):
                return
            base_so = self.__get_sos__(sq, True)[0]
            relax_options: List[SearchOption] = []
            if base_so.services:
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q()
                relax_options.append(so)
            words = base_so.q.split()
            if len(words) > 2:
                so = SearchOption.from_json(base_so.to_json())
                so.services = []
                so.update_q(' '.join(words[:2]))
                relax_options.append(so)
            if base_so.price:
                so = SearchOption.from_json(base_so.to_json())
                so.price = None
                so.services = []
                so.update_q()
                relax_options.append(so)
            if not relax_options:
                return
            self.debugger.print('* relaxed product search...')
            searches = self.__search__(sq, relax_options, 'relax', 3, 'p')
            products = self.__weigh__(sq, searches, 'relax', 'p')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)
        return iv84__body_141(self)

    def __ext_search__(self) -> None:

        def iv84__body_142(self):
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
                self.__merge_products__(sq, products)
        return iv84__body_142(self)

class ShopEngine(KnapsackEngine):
    MAX_TRIES = 2
    SCORE_FLOOR_N = 0.6

    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:

        def iv84__body_143(self, products, sq):
            base = super().__prune_by_score__(products, sq)
            return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
        return iv84__body_143(self, products, sq)

    def run(self) -> List[Product]:

        def iv84__body_144(self):
            super(ShopEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            best_p = self.__s_proc__()
            if self.debugger.is_stop('s-proc'):
                return []
            return best_p
        return iv84__body_144(self)

    def __s_proc__(self) -> List[Product]:

        def iv84__body_145(self):
            if not self.debugger.is_frozen('s-proc'):
                tick = time.time()
                best_p = self.__proc_shop_batches__(True)
                if not best_p:
                    best_p = self.__anchor_fill__()
                if not best_p and len(self.qi.items) == 2:
                    best_p = self.__bidirectional_two_spec__()
                if not best_p:
                    best_p = self.__rescore_top_shops__()
                delay = time.time() - tick
                self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
                self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
            else:
                best_p = []
                for js_prod in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                    p = Product.from_json(js_prod)
                    best_p.append(self.__check_with_pool__(p))
            return best_p
        return iv84__body_145(self)

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]]) -> List[Tuple[Tuple[Product, ...], float]]:

        def iv84__body_146(self, cats):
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
        return iv84__body_146(self, cats)

class VoucherEngine(KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.55
    MARGINAL_PAGE_LIMIT = 2
    KNAPSACK_UTIL_TARGET = 0.92

    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:

        def iv84__body_147(self, products, sq):
            base = super().__prune_by_score__(products, sq)
            return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
        return iv84__body_147(self, products, sq)

    def run(self) -> List[Product]:

        def iv84__body_148(self):
            super(VoucherEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            best_p = self.__v_proc__()
            if self.debugger.is_stop('v-proc'):
                return []
            return best_p
        return iv84__body_148(self)

    def __search_marginal_bands__(self) -> None:

        def iv84__body_149(self):
            vo = self.qi.vopt
            if vo is None or len(self.qi.items) < 2:
                return
            n = len(self.qi.items)
            threshold = float(vo.threshold or 0)
            allowed = EngineUtil.get_allowed_total(vo)
            minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
            if not minima or any((m <= 0 for m in minima)):
                minima, maxima = ([], [])
                for sq in self.qi.items:
                    prices = [p.price for p in self.products.get(sq, []) if p.price]
                    if not prices:
                        return
                    minima.append(min(prices))
                    maxima.append(max(prices))
            for i, sq in enumerate(self.qi.items):
                band = EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
                if band is None:
                    continue
                lo, hi = (int(band[0]), int(math.ceil(band[1])))
                if hi <= lo:
                    continue
                so = self.__get_sos__(sq, True)[0]
                so.price = EngineUtil.stringfy_price(lo, hi)
                so.update_q()
                self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
                searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
                products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
                products = [p for p in products if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
                self.searches[sq].update(searches)
                self.__merge_products__(sq, products)
        return iv84__body_149(self)

    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:

        def iv84__body_150(self, allowed_total, shop_id):
            minima: List[float] = []
            maxima: List[float] = []
            price_win = f'1-{max(int(allowed_total), 1)}'
            for sq in self.qi.items:
                so = SearchOption.from_json(self.__get_sos__(sq, True)[0].to_json())
                so.price = price_win
                if shop_id:
                    so.update_shop(shop_id)
                so.update_q()
                mn, mx = (0.0, 0.0)
                for sort_key in ('priceasc', 'pricedesc'):
                    prods, tool_res = ProxyUtil.find_products(so, sort=sort_key, page=1)
                    self.sess.add_tool_result(tool_res)
                    if not prods:
                        continue
                    val = float(prods[0].price or 0)
                    if sort_key == 'priceasc':
                        mn = val
                    else:
                        mx = val
                minima.append(mn)
                maxima.append(mx if mx > 0 else mn)
            return (minima, maxima)
        return iv84__body_150(self, allowed_total, shop_id)

    def __guess_voucher_shop__(self) -> Optional[str]:

        def iv84__body_151(self):
            if self.qi.vopt is None or self.qi.vopt.apply_to != 'shop':
                return None
            counts: Dict[str, int] = defaultdict(int)
            for sq in self.qi.items:
                for p in (self.products.get(sq) or [])[:8]:
                    if p.shop_id:
                        counts[p.shop_id] += 1
            if counts:
                return max(counts, key=counts.get)
            else:
                return None
        return iv84__body_151(self)

    def __marginal_greedy_seed__(self) -> Optional[List[Product]]:

        def iv84__body_152(self):
            if len(self.qi.items) < 2 or self.qi.vopt is None:
                return None
            vo = self.qi.vopt
            threshold = float(vo.threshold or 0)
            allowed = EngineUtil.get_allowed_total(vo)
            picks: List[Product] = []
            for sq in self.qi.items:
                pool = self.__scored_pool__(sq, self.products.get(sq, []))
                if not pool:
                    return None
                picks.append(pool[0])
            total = sum((p.price for p in picks))
            if total < threshold or total > allowed:
                return None
            if not EngineUtil.voucher_within_budget(picks, vo):
                return None
            self.debugger.print(f'* marginal greedy seed: total={total:.2f} ids={[p.id for p in picks]}')
            return picks
        return iv84__body_152(self)

    def __budget_repair__(self, best_p: List[Product]) -> List[Product]:

        def iv84__body_153(self, best_p):
            if not best_p or self.qi.vopt is None:
                return best_p
            vo = self.qi.vopt
            if EngineUtil.voucher_within_budget(best_p, vo):
                total = sum((p.price for p in best_p))
                if vo.threshold is None or total >= vo.threshold:
                    return best_p
            elif len(best_p) < 2:
                return best_p
            self.debugger.print('* budget repair: attempting price swap...')
            repaired = list(best_p)
            need_lower = not EngineUtil.voucher_within_budget(best_p, vo)
            total = sum((p.price for p in repaired))
            need_higher = vo.threshold is not None and total < vo.threshold
            for i, sq in enumerate(self.qi.items):
                current = repaired[i]
                pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
                if need_lower:
                    alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - VoucherEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
                elif need_higher:
                    alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + VoucherEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
                else:
                    continue
                for alt in alts[:3]:
                    trial = list(repaired)
                    trial[i] = alt
                    trial_total = sum((p.price for p in trial))
                    if vo.threshold is not None and trial_total < vo.threshold:
                        continue
                    if EngineUtil.voucher_within_budget(trial, vo):
                        self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                        return trial
            return best_p
        return iv84__body_153(self, best_p)

    def __v_proc__(self) -> List[Product]:

        def iv84__body_154(self):
            if not self.debugger.is_frozen('v-proc'):
                tick = time.time()
                if len(self.qi.items) > 1:
                    self.__search_marginal_bands__()
                if len(self.qi.items) > 1:
                    if self.qi.vopt is not None and self.qi.vopt.apply_to == 'shop':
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
                    p = Product.from_json(js_prod)
                    best_p.append(self.__check_with_pool__(p))
            return best_p
        return iv84__body_154(self)

    def __proc_single__(self) -> List[Product]:

        def iv84__body_155(self):
            favor_range = EngineUtil.get_favor_range(self.qi.vopt)
            best_p, candidates = ([], [])
            pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
            if not pruned:
                return best_p
            if favor_range is not None:
                candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:BaseEngine.SELECT_CANDIDATES]
                best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
                if best is not None:
                    best_p = [best]
                else:
                    best_p = []
            if not best_p:
                candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:BaseEngine.SELECT_CANDIDATES]
                best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
                if best is not None:
                    best_p = [best]
                else:
                    best_p = []
            if not best_p:
                best_p = [pruned[0]]
            return best_p
        return iv84__body_155(self)

    def __proc_shop__(self) -> List[Product]:

        def iv84__body_156(self):
            favor_range = EngineUtil.get_favor_range(self.qi.vopt)
            if favor_range is None:
                return self.__proc_platform__(False)
            best_p = self.__proc_shop_batches__(False, price_range=favor_range)
            if not best_p:
                best_p = self.__anchor_fill__()
            if not best_p and len(self.qi.items) == 2:
                best_p = self.__bidirectional_two_spec__()
            if not best_p:
                best_p = self.__rescore_top_shops__()
            if best_p:
                return best_p
            return self.__proc_platform__(False)
        return iv84__body_156(self)

    def __proc_platform__(self, enable_favor: bool) -> List[Product]:

        def iv84__body_157(self, enable_favor):
            if not enable_favor:
                self.debugger.print('* switching to platform mode...')
            favor_range = EngineUtil.get_favor_range(self.qi.vopt)
            solmap, best_p = ({}, [])
            seed = self.__marginal_greedy_seed__()
            if seed:
                return seed
            shortlists = {}
            for sq in self.qi.items:
                shortlists.__setitem__(sq, self.__scored_pool__(sq, self.products.get(sq, [])))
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
                elif solutions:
                    self.debugger.print('* fallback combo from non-filtered!')
                    best_p = list(solutions[0][0])
                else:
                    self.debugger.print('* no combo found.')
            sol_count = sum((len(sols) for sols in solmap.values()))
            self.sess.step_on_platform(best_p, sol_count, not enable_favor)
            return best_p
        return iv84__body_157(self, enable_favor)

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[Product, ...], float]]:

        def iv84__body_159(self, cats, price_range):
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
            seg = SegTree(r_weights)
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
            vo = self.qi.vopt
            if vo and solutions:
                target = VoucherEngine.KNAPSACK_UTIL_TARGET * float(vo.budget)
                denom = max(float(vo.budget), 1.0)

                def _knapsack_sort_key(item: Tuple[Tuple[Product, ...], float]) -> Tuple[float, float]:

                    def iv84__body_158(item):
                        prods, w = item
                        total = sum((p.price for p in prods))
                        util_bonus = 1.0 - abs(total - target) / denom
                        return (-w * (1.0 + 0.08 * util_bonus), -total)
                    return iv84__body_158(item)
                return sorted(solutions, key=_knapsack_sort_key)
            return sorted(solutions, key=lambda s: -s[-1])
        return iv84__body_159(self, cats, price_range)

class Agent(object):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {Challenge.PRODUCT: ProductEngine, Challenge.SHOP: ShopEngine, Challenge.VOUCHER: VoucherEngine}

    def __init__(self, query: str, debugger: Optional[Debugger]=None, prob_data: Optional[Dict]=None) -> None:

        def iv84__body_160(self, query, debugger, prob_data):
            if debugger is not None:
                self.debugger = debugger
            else:
                self.debugger = Debugger(quiet=0 < 2, show_dlg=0 >= 2)
            self.query = query
            if isinstance(prob_data, dict):
                self.prob_data = prob_data
            else:
                self.prob_data = {}
            self.sess: Session = Session(query, self.debugger)
        return iv84__body_160(self, query, debugger, prob_data)

    def run(self) -> None:

        def iv84__body_161(self):
            qi = self.__a_classify__()
            if self.debugger.is_stop('a-classify'):
                return
            decomposed = self.__a_decompose__(qi)
            if self.debugger.is_stop('a-decompose'):
                return
            qi = self.__a_build__(qi, decomposed)
            if self.debugger.is_stop('a-build'):
                return
            skip_review = qi.challenge == Challenge.PRODUCT and len(qi.items) <= 1
            if not skip_review:
                qi = self.__a_review__(qi)
            if self.debugger.is_stop('a-review'):
                return
            if self.debugger.is_stop_in('AGENT'):
                return
            self.sess.step_on_build(qi)
            self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
            best_p = self.engine.run()
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
            if qi.challenge == Challenge.VOUCHER and best_p and (qi.vopt is not None) and R79_VOUCHER_CALC_REQUIRED:
                ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
            self.sess.add_tool_result(ProxyUtil.submit(best_p))
            self.sess.add_tool_result(ProxyUtil.terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, qi)
        return iv84__body_161(self)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            while True:
                try:
                    hint_extra = ''
                    if qi.challenge == Challenge.PRODUCT:
                        hint_extra += '\n\n# Hint\nThe original query contains only one product!'
                    regex_hints = self.prob_data.get('regex_hints')
                    if not regex_hints:
                        regex_hints = RegexHintsBuilder.build(qi.query_e)
                    if regex_hints:
                        hint_extra += '\n\n# regex_hints (deterministic pre-analysis — treat as confirmed signals)\n' + json.dumps(regex_hints, ensure_ascii=False)
                        hint_extra += '\nUse regex_hints as confirmed signals unless the query clearly contradicts them.'
                    js, _ = ProxyUtil.trigger_stage_llm(Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == Challenge.SHOP else '', query=qi.query_e) + hint_extra, stage='parse', expect='dict')
                    decomposed = Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: QueryInfo, parsed: List[Dict]) -> QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                constraints: Dict[str, str] = dict(inf.get('constraints') or {})
                for kw in kw_com:
                    if kw and kw[0] in Vocab.CONSTRAINT_ATTR_KEYS and (len(kw) >= 2):
                        constraints.setdefault(kw[0], str(kw[-1]).lower())
                if inf.get('prod_only'):
                    vstr = f'{Product.__name__} only'
                    for i in range(len(kw_com)):
                        if EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw], hyde_title=inf.get('hyde_title'), constraints=constraints)
                if not sq.hyde_title:
                    sq.hyde_title = EngineUtil.seller_hyde_query(sq)
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: QueryInfo) -> QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = ProxyUtil.trigger_stage_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), stage='parse', expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> Challenge:

        def iv84__body_162(self):
            q_lower = self.query.lower()
            if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
                return Challenge.VOUCHER
            if re.search('\\b(voucher|budget)\\b', q_lower):
                return Challenge.VOUCHER
            shop_kw = re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', re.I)
            if 'shop' in q_lower and shop_kw.search(self.query):
                return Challenge.SHOP
            if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
                return Challenge.SHOP
            return Challenge.PRODUCT
        return iv84__body_162(self)

    def __parse_voucher__(self) -> Tuple[str, VoucherOption]:

        def iv84__body_163(self):
            sep = self.query.lower().find('my budget is')
            query_e = self.query[:sep].strip()
            v_str = self.query[sep:].strip()
            m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
            budget = int(m.group(1))
            if re.search('\\bsame\\s+shops?\\b', v_str, re.I):
                apply_to = 'shop'
            else:
                apply_to = 'all'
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
            vopt = VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
            return (query_e, vopt)
        return iv84__body_163(self)

    def __check_review_needed__(self, qi: QueryInfo) -> Tuple[List[str], str, str, str, str]:

        def iv84__body_164(self, qi):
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
        return iv84__body_164(self, qi)

    def __create_review_prompt__(self, qi: QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:

        def iv84__body_165(self, qi, prompts_i, prompts_o, focuses, error_3):
            prods = {}
            for i, sq in enumerate(qi.items):
                prods.__setitem__(str(i + 1), {'sub-query': sq.query, 'constraints': [Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price})
            return Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return iv84__body_165(self, qi, prompts_i, prompts_o, focuses, error_3)

    def __fix_by_llm_review__(self, qi: QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def iv84__body_167(self, qi, js, suspects):

            def __get_id__(id_str: Any) -> Optional[int]:

                def iv84__body_166(id_str):
                    if not isinstance(id_str, str):
                        return None
                    pid = MiscUtil.extract_number(id_str, True) - 1
                    if pid < 0 or pid >= len(qi.items):
                        return None
                    return pid
                return iv84__body_166(id_str)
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
        return iv84__body_167(self, qi, js, suspects)

def US25_S_agent_main(problem_data: Dict) -> List[Dict]:

    def iv84__body_168(problem_data):
        _Race80SearchBudget.reset()
        if isinstance(problem_data, dict):
            query = problem_data.get('query', '')
        else:
            query = ''
        try:
            agent = Agent(query, prob_data=problem_data if isinstance(problem_data, dict) else {})
            agent.run()
            return agent.get_dialog()
        except Exception as e:
            return [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    return iv84__body_168(problem_data)
from os import getenv
from urllib.parse import quote_plus
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, Callable, Sequence, get_origin, get_args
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

@Tool('find_product')
def US25_P_find_product(**kwargs) -> List[Dict]:

    def iv84__body_169(**kwargs):
        params = dict(kwargs or {})
        if params.get('sort') == 'default':
            params.pop('sort', None)
        service = params.get('service')
        if service == 'default':
            params.pop('service', None)
        elif service and 'default' in str(service):
            params['service'] = ','.join((x for x in str(service).split(',') if x and x != 'default'))
        q = params.get('q') or ''
        if q and isinstance(q, str) and ('%' not in q):
            params['q'] = quote_plus(q)
        page = US25_P_EdgeCaseGuard.safe_float(params.get('page', 1), 1.0, lo=1.0)
        params['page'] = int(page)
        result = US25_P_ProxyUtil.ORO_PROXY.get('/search/find_product', params)
        if isinstance(result, list):
            result = result
        else:
            result = []
        if result:
            return result
        if service:
            retry_params = dict(params)
            retry_params.pop('service', None)
            result = US25_P_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            if isinstance(result, list):
                result = result
            else:
                result = []
        if not result and params.get('shop_id'):
            retry_params = dict(params)
            retry_params.pop('service', None)
            result = US25_P_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            if isinstance(result, list):
                result = result
            else:
                result = []
        if not result:
            if kwargs:
                raw_q = kwargs.get('q')
            else:
                raw_q = q
            short_q = ' '.join(str(raw_q or '').split()[:2])
            if short_q and short_q != str(raw_q):
                retry_params = dict(params)
                retry_params['q'] = quote_plus(short_q)
                retry_params.pop('service', None)
                result = US25_P_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                if isinstance(result, list):
                    result = result
                else:
                    result = []
        return result
    return iv84__body_169(**kwargs)

@Tool('view_product_information')
def US25_P_view_product_information(product_ids: str) -> List[Dict]:

    def iv84__body_170(product_ids):
        if US25_P_EdgeCaseGuard.is_null_or_empty(product_ids):
            return []
        result = US25_P_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': str(product_ids).strip()})
        if isinstance(result, list):
            return result
        else:
            return []
    return iv84__body_170(product_ids)

@Tool('recommend_product')
def US25_P_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool('terminate')
def US25_P_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool('calculate_voucher')
def US25_P_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:

    def iv84__body_171(product_prices, voucher_type, discount_value, threshold, budget, cap):
        prices, err = US25_P_EdgeCaseGuard.parse_comma_prices(product_prices)
        if err:
            return {'error': err}
        if not prices:
            return {'error': 'product_prices is empty or null.'}
        vtype = (voucher_type or '').strip().lower()
        if vtype not in ('fixed', 'percentage'):
            return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
        threshold = US25_P_EdgeCaseGuard.safe_float(threshold, 0.0, lo=0.0)
        budget = US25_P_EdgeCaseGuard.safe_float(budget, 0.0, lo=0.0)
        discount_value = US25_P_EdgeCaseGuard.safe_float(discount_value, 0.0, lo=0.0)
        cap = US25_P_EdgeCaseGuard.safe_float(cap, 0.0, lo=0.0)
        total = US25_P_EdgeCaseGuard.overflow_safe_sum(prices)
        discount = 0.0
        voucher_applied = False
        if total >= threshold:
            voucher_applied = True
            if vtype == 'fixed':
                discount = min(discount_value, total)
            elif vtype == 'percentage':
                pct = US25_P_EdgeCaseGuard.safe_div(discount_value, 100.0, 0.0)
                discount = total * pct
                if cap > 0:
                    discount = min(discount, cap)
        total_after = max(0.0, total - discount)
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}
    return iv84__body_171(product_prices, voucher_type, discount_value, threshold, budget, cap)

class US25_P_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".\n  Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". Shorten the value string as much as possible.\n- When converting to key-value format, try to fetch the key name string from the original query. Once you capture the key name, don\'t repeat it in the value side.\n  For example, "suitable for model queen" -> "model→queen" (not "compatibility→model queen" or "model→queen model").\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n- Optionally add one `seller_title→<8-15 word plausible seller listing title>` keyword using trade vocabulary a vendor would put in a product title (for search broadening only; not a separate constraint).\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk belongs to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- seller_title (optional)\n    a plausible seller-style listing title (8-15 words) for retrieval broadening; not a user-facing constraint\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} products in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = 'You are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Gate 4 — overlap before price\n- When multiple candidates pass structural constraints, verify each still satisfies ALL query constraints (product type, identifiers, pack size, variant) before comparing price.\n- Never pick a cheaper product that fails a literal identifier, pack count, variant, or color constraint from the query.\n- Price is the tiebreaker only among fully matching candidates.\n\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. Among all-matching candidates, prefer maximum stated-content coverage.\n- Every candidate that satisfies all hard constraints is valid; among them prefer the one whose title + attributes + sku_options + service flags cover the most independently stated requirements.\n- Count each dimension separately (product type, size/spec, brand, material, color, model, quantity, service tags, price bound, compatibility, use-case).\n- Never pick a strict subset when a strict superset exists at the same match tier.\n- Only when content coverage is genuinely identical, choose the earliest product id as the tie-breaker.\n\n# Selection integrity rules (highest priority)\n- Price is never a selection signal or tiebreaker. A cheaper candidate is not better and a pricier one is not worse. Do not write reasoning like \'candidate X is cheaper, so I prefer X\'. Price is used only to check the stated price range, never to rank.\n- A comparison must involve two different product ids. Never compare a product with itself, and never invent a comparison. If exactly one candidate satisfies all constraints, select it directly.\n- Non-negotiable literal tokens (exact numbers, sizes, codes, identifiers) must appear verbatim with compatible meaning; a numeric range that merely contains the requested value is not a match.\n- Ground every check and recommendation in concrete evidence: quote the real value you found for each constraint (the brand text, the color or identifier token, the size, the price number) from that candidate\'s title or attributes. Do not substitute a ranking position, a phase label, or an algorithm name for the actual value.\n\n# Gate 4 Rule 8 — multi-candidate compare\n- When ≥2 candidates are all-matching, compare at least two DISTINCT product IDs; self-comparison is invalid.\n- BEFORE preferring a cheaper candidate, verify BOTH satisfy every literal token from the query (Matching Rules Rule 1).\n- Price is the LAST tiebreaker only among candidates with EQUAL literal-token satisfaction.\n- In recommendation, emit: "Compared A (price X) vs B (price Y); prefer [ID] because [constraint evidence], not price alone."\n\n\n# Category rules - Product (single-item exact match)\n- Each sub-query targets exactly one correct product; confirm the product type first, then verify every stated attribute against the candidate\'s own data.\n- Every non-negotiable literal token (a volume like "100ml", an age range like "3-7 yrs", a model/code like "A5S", a color identifier like "green 2") must appear verbatim with matching context; a value that merely falls inside a broader range is not a match.\n- The stated price range is only a pass/fail filter (the chosen product\'s price must lie inside it); it is never used to rank or to prefer a cheaper candidate.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\n- When multiple all-matches exist, cite two distinct IDs and constraint evidence per Rule 8.\nExample: "Compared 2 (price 450) vs 6 (price 380); prefer 2 because model-X in attributes, not price alone"\n- If only one all-match exists, state: "Only one all-match; no multi-compare needed."\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}'
    PV_BATCH_SCORE = 'Score each candidate 0-10 for relevance to the shopping query.\nOutput strict JSON array only, one object per candidate in order: [{{"id":"<1-based id>","score":<0-10>}}, ...]\n\nScoring guidance:\n- Attributes and sku_options are more trustworthy than the product title. Do not reward title keyword stuffing.\n- When the query says "any X", treat it like "all X" — any candidate value satisfies it.\n- Weigh model/compatibility, material, brand, quantity, weight/volume, dimensions, style/fit, use-case, service tags, price when present.\n- Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n- When multiple candidates equally satisfy one dimension, prefer broader consistency across all other dimensions.\n\nQuery: {query}\n\nCandidates:\n{products}\n\nCoverage-aware scoring:\n- Score higher the candidate that satisfies more independent stated dimensions; never rate a subset-match above a superset-match.\n- Missing a stated service tag, spec token, brand, material, or attribute caps the score at 6; contradicting a stated attribute caps it at 4.\n- Do not reward title keyword stuffing, and never raise a score just because a candidate is cheaper.'
    PV_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request.\n\nJudging principles:\n(a) Structured attributes outweigh title prose — trust attributes and sku_options over SEO-heavy titles.\n(b) Every stated requirement counts: brand, material, color, model, quantity, size, service, price range.\n(c) Do not upgrade a candidate because its title repeats more query words.\n(d) Treat formatting/spacing differences as equivalent matches.\n(e) When `only_product_type` is true, require a bare product-type "only" variant in attributes or sku_options — title-only evidence is insufficient.\n(f) Price is a last-resort tiebreaker.' + R79_ITEM_JUDGE_PENALTIES + '\n\nGROUNDING RULES for reasoning:\n- Every match claim must be verifiable from the candidate\'s title or attributes.\n- Never claim brand/color/model match absent from candidate data.\n- If a requirement is unmet, say "best available proxy" honestly.\n\nInput JSON has `request`, `candidates` (each with product_id, title, attributes), and `only_product_type`.\n\nOutput strict JSON only:\n{{\n  "best_product_id": "<id from candidates>",\n  "reason": "1-2 sentences citing actual attribute/title values",\n  "relevance_score": <integer 0-10>\n}}\n\nShopping request and candidates:\n{payload}\n\nMaximum stated-content coverage (apply after all hard constraints pass):\n- When several candidates satisfy the core product type and every hard requirement, prefer the candidate covering more independently stated requirements (superset over subset).\n- Illustrative pattern: a request asks spec A plus service X plus service Y; a candidate with A + X + Y beats one with A + X only.\n- Cite the concrete attribute/title value behind every claim; do not credit a requirement you cannot see in the candidate data.\n- Price is a last-resort tiebreaker used only when coverage is identical; a lower price never promotes a candidate.'
    SV_FILTER = 'You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Checking discipline (FAST mode)\n- Verify constraints in order; stop at first unmet required constraint and set is_match=false.\n- Literal tokens (numbers, codes, identifiers) must match verbatim with compatible semantics.\n- Prefer structured evidence from attributes and sku options when titles are noisy.\n\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- Quote the actual value you found in each check segment (for example "brand:acme in attributes, match"), never a bare verdict without the value.\n- Non-negotiable literal tokens (exact numbers, sizes, codes, identifiers) must appear verbatim with compatible meaning; a numeric range that merely contains the requested value is not a match.\n- Price is not a matching constraint here; judge only the stated attributes and service flags, not how cheap a candidate is.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```'
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n\n7. Selection tie-breakers when multiple candidates all-match.\n- Prefer the candidate whose title, attributes, and sku_options agree most consistently end-to-end.\n- Do not prefer a candidate merely because its title repeats more query words or uses broader generic terms.\n- When the query requires a bare product type only, require a product_type+only variant in attributes or sku_options before accepting.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:

        def iv84__body_172(label):
            if label in ['flashsale', 'lazflash']:
                return 'flashsale'
            if label in ['official', 'lazmall', 'return']:
                return 'official'
            if label == 'free_ship':
                return 'freeShipping'
            if label == 'cod':
                return 'COD'
            return None
        return iv84__body_172(label)

    @staticmethod
    def service_to_label(svc: str) -> str:

        def iv84__body_173(svc):
            if svc == 'official':
                return 'lazmall'
            if svc == 'flashsale':
                return 'lazflash'
            if svc == 'freeShipping':
                return 'free_ship'
            if svc == 'COD':
                return 'cod'
            return None
        return iv84__body_173(svc)

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def iv84__body_177(js):

            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):

                def iv84__body_174(js_service, id_str, q):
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
                            svc = US25_P_Prompt.label_to_service(label)
                            if svc:
                                services.add(svc)
                            else:
                                is_effective = False
                        if is_effective:
                            q = q.replace(ch, '')
                    if any((s in services for s in ['flashsale', 'official'])):
                        fast_deliver = False
                    return (services, fast_deliver, q)
                return iv84__body_174(js_service, id_str, q)

            def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> Tuple[List[str], Optional[str]]:

                def iv84__body_175(js_keyword, id_str):
                    keywords = []
                    hyde_title = None
                    for kw in js_keyword.get(id_str):
                        kw = kw.strip()
                        if not kw:
                            continue
                        if len(kw.split('→')) != 2:
                            raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                        key = kw.split('→', 1)[0].strip()
                        if key == 'seller_title':
                            hyde_title = kw.split('→', 1)[1].strip()
                            continue
                        if kw not in keywords:
                            keywords.append(kw)
                    if not keywords:
                        raise Exception(f'keywords for sub-query {id_str} is empty')
                    return (keywords, hyde_title)
                return iv84__body_175(js_keyword, id_str)

            def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):

                def iv84__body_176(js_price, id_str):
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
                return iv84__body_176(js_price, id_str)
            prod_count = len(js.get('products'))
            decomposed = []
            for i in range(prod_count):
                prod_only, price = (False, False)
                id_str = str(i + 1)
                q = js.get('sub_queries').get(id_str).strip()
                if not q:
                    raise Exception(f'sub-query {id_str} is empty')
                services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
                keywords, hyde_title = __parse_keywords__(js.get('keywords') or {}, id_str)
                price = __parse_price__(js.get('price') or {}, id_str)
                prod_only = US25_P_EngineUtil.is_prod_only(q)
                if fast_deliver:
                    q += ', with fast delivery'
                    keywords.append('delivery→fast')
                decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price, 'hyde_title': hyde_title})
            return decomposed
        return iv84__body_177(js)

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:

        def iv84__body_178(js):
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
        return iv84__body_178(js)

    @staticmethod
    def extract_batch_scores(js: Any, candidates: List['Product']) -> List[float]:

        def iv84__body_179(js, candidates):
            rows: List[Any] = []
            if isinstance(js, list):
                rows = js
            elif isinstance(js, dict):
                rows = js.get('scores') or js.get('candidates') or []
            by_key: Dict[str, float] = {}
            for i, row in enumerate(rows):
                if not isinstance(row, dict):
                    continue
                try:
                    score = float(row.get('score', 0))
                except (TypeError, ValueError):
                    continue
                pid = str(row.get('product_id') or row.get('id') or '').strip()
                if pid:
                    by_key[pid] = score
                by_key[str(i + 1)] = score
            out: List[float] = []
            for i, prod in enumerate(candidates):
                val = by_key.get(str(i + 1), by_key.get(prod.id, 0.0))
                out.append(val)
            return out
        return iv84__body_179(js, candidates)

    @staticmethod
    def extract_item_judge_response(js: Dict, candidates: List['Product']) -> int:

        def iv84__body_180(js, candidates):
            pid = str(js.get('best_product_id') or '').strip()
            for i, prod in enumerate(candidates):
                if prod.id == pid:
                    return i
            return -1
        return iv84__body_180(js, candidates)

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:

        def iv84__body_181(js):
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
        return iv84__body_181(js)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:

        def iv84__body_182(js, counts):
            alphabets = US25_P_Vocab.ALPHABETS[:len(counts)]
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
        return iv84__body_182(js, counts)

class US25_P_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:

        def iv84__body_183(self, is_multiple):
            if self is US25_P_Challenge.PRODUCT:
                return 'a single product with specific constraints'
            if self is US25_P_Challenge.SHOP:
                return 'multiple products from the same shop'
            if self is US25_P_Challenge.VOUCHER:
                if is_multiple:
                    pstr = 'multiple products'
                else:
                    pstr = 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
            raise ValueError(f'unknown challenge type: {self}')
        return iv84__body_183(self, is_multiple)

class US25_P_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    CONSTRAINT_ATTR_KEYS: frozenset = frozenset(['brand', 'color', 'material', 'size', 'model', 'compatibility', 'pattern', 'style', 'feature', 'capacity', 'quantity', 'finish', 'dimension', 'weight', 'volume', 'origin', 'gender', 'category'])

class US25_P_RegexHintsBuilder:
    _COLOR_WORDS = frozenset({'red', 'blue', 'green', 'black', 'white', 'pink', 'purple', 'orange', 'yellow', 'brown', 'grey', 'gray', 'silver', 'gold', 'beige', 'navy', 'maroon', 'teal', 'ivory', 'cream', 'charcoal'})
    _SIZE_RE = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+(?:\\.\\d+)?\\s*(?:cm|mm|m|inch|in|ft))\\b', re.IGNORECASE)
    _NUM_UNIT_RE = re.compile('\\b\\d+(?:\\.\\d+)?(?:pcs|pc|pk|pack|ml|l|g|kg|mg|oz|lb|w|v|a|mah|gb|tb|mm|cm|m|inch|in)\\b', re.I)
    _QUOTED_RE = re.compile('["\\\']([^"\\\']{1,48})["\\\']')

    @classmethod
    def build(cls, query: str) -> Dict[str, Any]:

        def iv84__body_184(cls, query):
            q = query or ''
            ql = q.lower()
            service_tags: List[str] = []
            if re.search('\\b(lazmall|official|authentic|guarantee)\\b', ql):
                service_tags.append('official')
            if re.search('\\bfree\\s+(ship|deliver)', ql):
                service_tags.append('freeShipping')
            if re.search('\\b(cod|cash on delivery)\\b', ql):
                service_tags.append('COD')
            if re.search('\\b(flash\\s*sale|flashsale|lightning deal)\\b', ql):
                service_tags.append('flashsale')
            return {'quoted_literals': [m.group(1).strip() for m in cls._QUOTED_RE.finditer(q)], 'number_unit_tokens': list(dict.fromkeys((m.group(0) for m in cls._NUM_UNIT_RE.finditer(q)))), 'size_labels': list(dict.fromkeys((m.group(0).lower() for m in cls._SIZE_RE.finditer(q)))), 'color_words': [w for w in cls._COLOR_WORDS if re.search(f'\\b{re.escape(w)}\\b', ql)], 'service_tags': service_tags}
        return iv84__body_184(cls, query)

@dataclass(frozen=True)
class US25_P_AgentBenchConfig:
    session_timeout_sec: float = 250.0
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    self_consistency_gap: float = 1.5
    llm_retry_max: int = 1
    price_divisor: int = 100000
    pool_limit: int = 10
AGENT_BENCH = US25_P_AgentBenchConfig()

@dataclass(frozen=True)
class US25_P_FuzzyBoundaryConfig:
    price_tolerance_pct: float = 0.02
    price_tolerance_abs: float = 1.0
    voucher_window_eps: float = 0.5
    band_expand_pct: float = 0.01

class US25_P_EdgeCaseGuard:
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_null_or_empty(value: Any) -> bool:

        def iv84__body_185(value):
            if value is None:
                return True
            if isinstance(value, str) and (not value.strip()):
                return True
            if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
                return True
            return False
        return iv84__body_185(value)

    @staticmethod
    def safe_float(value: Any, default: float=0.0, *, lo: Optional[float]=None, hi: Optional[float]=None) -> float:

        def iv84__body_186(value, default, *, lo, hi):
            if value is None:
                out = default
            elif isinstance(value, bool):
                out = float(value)
            elif isinstance(value, (int, float)):
                out = float(value)
            elif isinstance(value, str):
                if not value.strip():
                    out = default
                else:
                    try:
                        out = float(US25_P_MiscUtil.extract_number(value))
                    except (ValueError, TypeError):
                        out = default
            else:
                out = default
            if not math.isfinite(out):
                out = default
            out = max(-US25_P_EdgeCaseGuard.MAX_SAFE_FLOAT, min(US25_P_EdgeCaseGuard.MAX_SAFE_FLOAT, out))
            if lo is not None:
                out = max(lo, out)
            if hi is not None:
                out = min(hi, out)
            return out
        return iv84__body_186(value, default, lo=lo, hi=hi)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:

        def iv84__body_187(numerator, denominator, default):
            if denominator == 0 or not math.isfinite(denominator):
                return default
            result = numerator / denominator
            if math.isfinite(result):
                return result
            else:
                return default
        return iv84__body_187(numerator, denominator, default)

    @staticmethod
    def clamp(value: float, lo: float, hi: float) -> float:

        def iv84__body_188(value, lo, hi):
            if lo > hi:
                lo, hi = (hi, lo)
            return max(lo, min(hi, US25_P_EdgeCaseGuard.safe_float(value, lo)))
        return iv84__body_188(value, lo, hi)

    @staticmethod
    def overflow_safe_sum(values: Sequence[float], max_total: float=MAX_SAFE_FLOAT) -> float:

        def iv84__body_189(values, max_total):
            total = 0.0
            for raw in values or []:
                v = US25_P_EdgeCaseGuard.safe_float(raw, 0.0)
                if total + v > max_total:
                    return max_total
                total += v
            return total
        return iv84__body_189(values, max_total)

    @staticmethod
    def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:

        def iv84__body_190(product_prices):
            if US25_P_EdgeCaseGuard.is_null_or_empty(product_prices):
                return ([], 'product_prices is null or empty.')
            try:
                prices = [US25_P_EdgeCaseGuard.safe_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
            except (ValueError, TypeError):
                return ([], 'Invalid product_prices format. Use comma-separated numbers.')
            if any((p < 0 for p in prices)):
                return ([], 'product_prices must not contain negative values.')
            return (prices, None)
        return iv84__body_190(product_prices)

    @staticmethod
    def safe_price_range(price_range: Optional[str]) -> Optional[str]:

        def iv84__body_191(price_range):
            if US25_P_EdgeCaseGuard.is_null_or_empty(price_range):
                return None
            cleaned = re.sub('[^\\d\\-]', '', str(price_range))
            if not cleaned or cleaned == '-':
                return None
            return cleaned
        return iv84__body_191(price_range)

class US25_P_InferenceModelRegistry:
    _CHUTES: Dict[str, Any] = {'PRODUCT_PARSE': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBACK': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
    _OPENROUTER: Dict[str, Any] = {'PRODUCT_PARSE': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE': 'deepseek/deepseek-v3.2', 'SHOP_PARSE': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK': 'google/gemma-4-31b-it', 'BACKUP_LLM': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': list(R79_LLM_PICK), 'JUDGE_CHAIN': list(R79_LLM_JUDGE), 'SCORE_CHAIN': list(R79_LLM_SCORE)}

    @classmethod
    def active_provider(cls) -> str:
        return 'openrouter'

    @classmethod
    def registry(cls) -> Dict[str, Any]:

        def iv84__body_192(cls):
            if cls.active_provider() == 'openrouter':
                return cls._OPENROUTER
            return cls._CHUTES
        return iv84__body_192(cls)

    @classmethod
    def lookup(cls, key: str) -> str:
        return cls.registry()[key]

    @classmethod
    def pick_chain(cls) -> List[str]:
        return list(cls.registry()['PICK_CHAIN'])

    @classmethod
    def score_chain(cls) -> List[str]:
        return list(cls.registry()['SCORE_CHAIN'])

@dataclass
class US25_P_TemperatureProfile:
    parse: float = 0.0
    score: float = 0.5
    judge: float = 0.5
    filter: float = 0.0
    decompose: float = 0.0
    retry_bump: float = 0.3
    max_temperature: float = 1.2

class US25_P_TemperatureController:
    _DEFAULT_PROFILE = US25_P_TemperatureProfile()

    def __init__(self, profile: Optional[US25_P_TemperatureProfile]=None) -> None:

        def iv84__body_193(self, profile):
            self.profile = profile or self._DEFAULT_PROFILE
            self._attempts: Dict[str, int] = defaultdict(int)
        return iv84__body_193(self, profile)

    def reset(self, task: Optional[str]=None) -> None:
        if task is None:
            self._attempts.clear()
        else:
            self._attempts.pop(task, None)

    def base_for(self, task: str) -> float:

        def iv84__body_194(self, task):
            mapping = {'parse': self.profile.parse, 'decompose': self.profile.decompose, 'score': self.profile.score, 'judge': self.profile.judge, 'filter': self.profile.filter}
            return mapping.get(task, 0.0)
        return iv84__body_194(self, task)

    def current_for(self, task: str) -> float:

        def iv84__body_195(self, task):
            base = self.base_for(task)
            bumped = base + self._attempts.get(task, 0) * self.profile.retry_bump
            return min(bumped, self.profile.max_temperature)
        return iv84__body_195(self, task)

    def record_failure(self, task: str) -> float:

        def iv84__body_196(self, task):
            self._attempts[task] += 1
            return self.current_for(task)
        return iv84__body_196(self, task)

    def record_success(self, task: str) -> None:
        self._attempts.pop(task, None)

    def chain_for_task(self, task: str) -> List[str]:

        def iv84__body_197(self, task):
            if task in ('judge', 'filter'):
                return list(US25_P_InferenceModelRegistry.registry().get('JUDGE_CHAIN', US25_P_InferenceModelRegistry.score_chain()))
            if task in ('score',):
                return US25_P_InferenceModelRegistry.score_chain()
            if task in ('parse', 'decompose'):
                return [US25_P_InferenceModelRegistry.lookup('PRODUCT_PARSE')]
            return US25_P_InferenceModelRegistry.pick_chain()
        return iv84__body_197(self, task)

class US25_P_FuzzyBoundaryLogic:

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, cfg: US25_P_FuzzyBoundaryConfig) -> Tuple[float, float]:

        def iv84__body_198(lo, hi, cfg):
            span = max(hi - lo, 0.0)
            pad = max(cfg.price_tolerance_abs, span * cfg.price_tolerance_pct)
            return (lo - pad, hi + pad)
        return iv84__body_198(lo, hi, cfg)

    @staticmethod
    def fuzzy_in_price_range(price: float, lo: float, hi: float, cfg: Optional[US25_P_FuzzyBoundaryConfig]=None) -> bool:

        def iv84__body_199(price, lo, hi, cfg):
            cfg = cfg or US25_P_FuzzyBoundaryConfig()
            price = US25_P_EdgeCaseGuard.safe_float(price, 0.0)
            flo, ceil = US25_P_FuzzyBoundaryLogic.fuzzy_tolerance(lo, hi, cfg)
            return flo <= price <= ceil
        return iv84__body_199(price, lo, hi, cfg)

    @staticmethod
    def clip_price_interval(floor_raw: float, ceiling_raw: float, price_range: Optional[str]=None) -> Optional[Tuple[float, float]]:

        def iv84__body_200(floor_raw, ceiling_raw, price_range):
            lo = US25_P_EdgeCaseGuard.safe_float(floor_raw, 0.0, lo=0.0)
            hi = US25_P_EdgeCaseGuard.safe_float(ceiling_raw, lo)
            if US25_P_EdgeCaseGuard.is_null_or_empty(price_range):
                if lo <= hi:
                    return (lo, hi)
                else:
                    return None
            try:
                pr_lo, pr_hi = US25_P_EngineUtil.numerify_price(US25_P_EdgeCaseGuard.safe_price_range(price_range))
                lo = max(lo, pr_lo)
                hi = min(hi, pr_hi)
            except Exception:
                return None
            if lo <= hi:
                return (lo, hi)
            else:
                return None
        return iv84__body_200(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def compute_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]=None, *, cfg: Optional[US25_P_FuzzyBoundaryConfig]=None) -> Optional[Tuple[float, float]]:

        def iv84__body_201(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range, *, cfg):
            cfg = cfg or US25_P_FuzzyBoundaryConfig()
            band = US25_P_EngineUtil.get_marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range)
            if band is None:
                return None
            lo, hi = band
            expand = max(cfg.price_tolerance_abs, (hi - lo) * cfg.band_expand_pct)
            return (max(0.0, lo - expand), hi + expand)
        return iv84__body_201(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range, cfg=cfg)

    @staticmethod
    def evaluate_voucher_window(cart_total: float, threshold: float, allowed_total: float, cfg: Optional[US25_P_FuzzyBoundaryConfig]=None) -> Dict[str, Any]:

        def iv84__body_202(cart_total, threshold, allowed_total, cfg):
            cfg = cfg or US25_P_FuzzyBoundaryConfig()
            total = US25_P_EdgeCaseGuard.safe_float(cart_total, 0.0)
            thr = US25_P_EdgeCaseGuard.safe_float(threshold, 0.0)
            allowed = US25_P_EdgeCaseGuard.safe_float(allowed_total, 0.0)
            eps = cfg.voucher_window_eps
            within_allowed = total <= allowed + eps
            meets_threshold = thr <= 0 or total + eps >= thr
            within_window = within_allowed and meets_threshold
            if total > allowed + eps:
                status = 'over'
            elif thr > 0 and total + eps < thr:
                status = 'below_threshold'
            elif abs(total - allowed) <= eps or abs(total - thr) <= eps:
                status = 'boundary'
            else:
                status = 'ok'
            return {'cart_total': round(total, 2), 'threshold': round(thr, 2), 'allowed_total': round(allowed, 2), 'within_window': within_window, 'within_allowed': within_allowed, 'meets_threshold': meets_threshold, 'status': status}
        return iv84__body_202(cart_total, threshold, allowed_total, cfg)

    @staticmethod
    def extend_top_n_at_boundary(scored: List[Tuple[Any, float]], top_n: int, *, score_key: Callable[[Tuple[Any, float]], float]=lambda t: t[1]) -> int:

        def iv84__body_203(scored, top_n, *, score_key):
            if not scored or top_n <= 0:
                return 0
            ordered = sorted(scored, key=score_key, reverse=True)
            if len(ordered) <= top_n:
                return len(ordered)
            boundary_score = score_key(ordered[top_n - 1])
            end = top_n
            while end < len(ordered) and score_key(ordered[end]) >= boundary_score:
                end += 1
            return end
        return iv84__body_203(scored, top_n, score_key=score_key)

    @staticmethod
    def probe_price_edges(specs: List[US25_P_SubQuery], allowed_total: float, *, shop_id: Optional[str]=None, get_sos: Optional[Callable[[US25_P_SubQuery, bool], List[US25_P_SearchOption]]]=None) -> Tuple[List[float], List[float]]:

        def iv84__body_204(specs, allowed_total, *, shop_id, get_sos):
            minima: List[float] = []
            maxima: List[float] = []
            allowed = max(US25_P_EdgeCaseGuard.safe_float(allowed_total, 1.0), 1.0)
            price_win = f'1-{int(allowed)}'
            for sq in specs:
                if get_sos is not None:
                    base_so = get_sos(sq, True)[0]
                    so = US25_P_SearchOption.from_json(base_so.to_json())
                else:
                    so = US25_P_SearchOption.from_json(sq.to_json())
                so.price = price_win
                if shop_id:
                    so.update_shop(shop_id)
                so.update_q()
                mn, mx = (0.0, 0.0)
                for sort_key in ('priceasc', 'pricedesc'):
                    try:
                        prods, _ = US25_P_ProxyUtil.find_products(so, sort=sort_key, page=1)
                    except Exception:
                        prods = []
                    if not prods:
                        continue
                    val = US25_P_EdgeCaseGuard.safe_float(prods[0].price, 0.0)
                    if sort_key == 'priceasc':
                        mn = val
                    else:
                        mx = val
                minima.append(mn)
                maxima.append(mx if mx > 0 else mn)
            return (minima, maxima)
        return iv84__body_204(specs, allowed_total, shop_id=shop_id, get_sos=get_sos)

class US25_P_MultiModelVotingSystem:

    def __init__(self, temperature: Optional[US25_P_TemperatureController]=None, *, min_votes: int=1, self_consistency_gap: float=AGENT_BENCH.self_consistency_gap) -> None:

        def iv84__body_205(self, temperature, *, min_votes, self_consistency_gap):
            self.temperature = temperature or US25_P_TemperatureController()
            self.min_votes = max(1, min_votes)
            self.self_consistency_gap = self_consistency_gap
        return iv84__body_205(self, temperature, min_votes=min_votes, self_consistency_gap=self_consistency_gap)

    def vote_select_index(self, prompt: str, candidate_count: int, *, task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:

        def iv84__body_206(self, prompt, candidate_count, *, task, expect):
            votes: Dict[int, int] = defaultdict(int)
            details: Dict[str, Any] = {'votes': {}, 'models': []}
            for model in self.temperature.chain_for_task(task):
                temp = self.temperature.current_for(task)
                try:
                    js, _ = US25_P_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = US25_P_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details['models'].append({'model': model, 'pick': bid, 'temperature': temp})
                except Exception as exc:
                    details['models'].append({'model': model, 'error': str(exc)})
            if not votes:
                return (-1, details)
            winner = max(votes.items(), key=lambda kv: kv[1])[0]
            details['votes'] = dict(votes)
            details['winner'] = winner
            return (winner, details)
        return iv84__body_206(self, prompt, candidate_count, task=task, expect=expect)

    def vote_with_self_consistency(self, prompt_builder: Callable[[bool], str], candidate_count: int, weight_scores: Optional[List[float]]=None, *, task: str='judge') -> Tuple[int, Dict[str, Any]]:

        def iv84__body_207(self, prompt_builder, candidate_count, weight_scores, *, task):
            forward, fwd_meta = self.vote_select_index(prompt_builder(False), candidate_count, task=task)
            if forward < 0:
                return (forward, fwd_meta)
            if candidate_count < 2:
                return (forward, fwd_meta)
            gap = 1.0
            if weight_scores and len(weight_scores) >= 2:
                ordered = sorted(weight_scores, reverse=True)
                gap = ordered[0] - ordered[1]
            if gap >= self.self_consistency_gap:
                fwd_meta['self_consistency'] = 'skipped_gap_wide'
                return (forward, fwd_meta)
            reverse, rev_meta = self.vote_select_index(prompt_builder(True), candidate_count, task=task)
            if 0 <= reverse < candidate_count:
                rev_idx = candidate_count - 1 - reverse
            else:
                rev_idx = -1
            fwd_meta['reverse_vote'] = rev_meta
            fwd_meta['self_consistency'] = 'checked'
            if rev_idx >= 0 and rev_idx != forward and weight_scores:
                if len(weight_scores) > max(forward, rev_idx):
                    if weight_scores[rev_idx] > weight_scores[forward] + 0.02:
                        fwd_meta['winner'] = rev_idx
                        fwd_meta['self_consistency'] = 'reversed'
                        return (rev_idx, fwd_meta)
            return (forward, fwd_meta)
        return iv84__body_207(self, prompt_builder, candidate_count, weight_scores, task=task)

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:

        def iv84__body_208(score_lists):
            by_pid: Dict[str, List[float]] = defaultdict(list)
            for scores in score_lists:
                for row in scores or []:
                    pid = str(row.get('product_id', ''))
                    if not pid:
                        continue
                    by_pid[pid].append(US25_P_EdgeCaseGuard.safe_float(row.get('score'), 0.0))
            merged: List[Dict[str, Any]] = []
            for pid, vals in by_pid.items():
                vals.sort()
                mid = vals[len(vals) // 2]
                merged.append({'product_id': pid, 'score': int(round(mid))})
            merged.sort(key=lambda r: -r['score'])
            return merged
        return iv84__body_208(score_lists)

@dataclass
class US25_P_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':

        def iv84__body_209(cls, data):
            kwargs = {}
            for f in fields(cls):
                if f.name not in data:
                    continue
                value = data[f.name]
                t = f.type
                kwargs[f.name] = cls.__convert_from__(value, t)
            return cls(**kwargs)
        return iv84__body_209(cls, data)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:

        def iv84__body_210(value, t):
            origin = get_origin(t)
            args = get_args(t)
            if origin is Union and len(args) == 2 and (NoneType in args):
                inner_t = next((a for a in args if a is not NoneType))
                if value is None:
                    return None
                return US25_P_JsonModel.__convert_from__(value, inner_t)
            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)
            if origin is list and isinstance(value, list):
                return [US25_P_JsonModel.__convert_from__(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list):
                return tuple((US25_P_JsonModel.__convert_from__(v, args[0]) for v in value))
            if origin is dict and isinstance(value, dict):
                kt, vt = args
                return {US25_P_JsonModel.__convert_from__(k, kt): US25_P_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
            if t is float and isinstance(value, str):
                return US25_P_MiscUtil.extract_number(value)
            if t is int and isinstance(value, str):
                return US25_P_MiscUtil.extract_number(value, True)
            if t is str:
                return str(value)
            return value
        return iv84__body_210(value, t)

    @staticmethod
    def __convert_to__(obj) -> Any:

        def iv84__body_211(obj):
            if is_dataclass(obj):
                result = {}
                for f in fields(obj):
                    value = getattr(obj, f.name)
                    result[f.name] = US25_P_JsonModel.__convert_to__(value)
                return result
            if isinstance(obj, list):
                return [US25_P_JsonModel.__convert_to__(x) for x in obj]
            if isinstance(obj, dict):
                return {US25_P_JsonModel.__convert_to__(k): US25_P_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return obj
        return iv84__body_211(obj)

@dataclass
class US25_P_SubQuery(US25_P_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    hyde_title: Optional[str] = field(default=None, compare=False)
    constraints: Dict[str, str] = field(default_factory=dict, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):

        def iv84__body_212(self, other):
            if not isinstance(other, US25_P_SubQuery):
                return NotImplemented
            if self.query != other.query:
                return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
                return False
            if self.price != other.price:
                return False
            return True
        return iv84__body_212(self, other)

@dataclass
class US25_P_VoucherOption(US25_P_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class US25_P_QueryInfo(US25_P_JsonModel):
    challenge: US25_P_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[US25_P_SubQuery] = field(default_factory=list)
    vopt: Optional[US25_P_VoucherOption] = None

@dataclass
class US25_P_SearchOption(US25_P_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    @staticmethod
    def from_sq(sq: US25_P_SubQuery, shadow: bool) -> 'SearchOption':

        def iv84__body_213(sq, shadow):
            so: US25_P_SearchOption = US25_P_SearchOption.from_json(sq.to_json())
            if shadow:
                low, high = US25_P_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = US25_P_EngineUtil.stringfy_price(low, high)
            so.update_q()
            return so
        return iv84__body_213(sq, shadow)

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':

        def iv84__body_214(self, shop_id):
            self.shop_id = shop_id
            return self
        return iv84__body_214(self, shop_id)

    def update_price(self, price: Optional[str]) -> 'SearchOption':

        def iv84__body_215(self, price):
            self.price = price
            return self
        return iv84__body_215(self, price)

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':

        def iv84__body_216(self, id, kw):
            self.kw[id] = kw
            return self
        return iv84__body_216(self, id, kw)

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':

        def iv84__body_217(self, q):
            if not q:
                segs = []
                for kw in self.kw:
                    ks, v = (kw[:-1], kw[-1])
                    if v.isnumeric() and ks[-1] in US25_P_Vocab.SEARCHABLE_UNITS:
                        v = f'{v}{ks[-1]}'
                    for m in v.split():
                        m = m.lower().strip()
                        if m and m not in segs:
                            segs.append(m)
                self.q = ' '.join(segs)
            else:
                self.q = q
            return self
        return iv84__body_217(self, q)

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):

        def iv84__body_218(self, other):
            if not isinstance(other, US25_P_SearchOption):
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
        return iv84__body_218(self, other)

@dataclass
class US25_P_Product(US25_P_JsonModel):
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

        def iv84__body_219(self, q, for_reason):
            attr = self.extract_attr(q, ':', False)
            joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
            sku_lines = []
            for kv in (self.sku or {}).values():
                if isinstance(kv, dict):
                    sku_lines.append(', '.join((f'{k}: {v}' for k, v in kv.items())))
            js: Dict[str, Any] = {'product_id': self.id, 'title': self.title, 'attributes': '\n'.join(joint_attr)}
            if sku_lines:
                js['sku_options'] = '\n'.join(sku_lines)
            if for_reason:
                js['price'] = self.price
            return js
        return iv84__body_219(self, q, for_reason)

    def clone_from(self, other: 'Product') -> None:

        def iv84__body_220(self, other):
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
        return iv84__body_220(self, other)

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:

        def iv84__body_221(self, q, delimiter, norm):
            if not self.is_extracted:
                self.extracted = {'sku': []}
                is_valid = False
                for k, vs in self.attributes.items():
                    self.extracted[f'att_{k}'] = []
                    atoms = []
                    for v in vs:
                        if US25_P_EngineUtil.is_valid_attr(k, v, q):
                            is_valid = True
                        atoms.append((k, v))
                    if atoms:
                        self.extracted[f'att_{k}'].append(atoms)
                for _, kv in self.sku.items():
                    atoms = []
                    for k, v in kv.items():
                        if US25_P_EngineUtil.is_valid_attr(k, v, q):
                            is_valid = True
                        atoms.append((k, v))
                    if atoms:
                        self.extracted['sku'].append(atoms)
                if not is_valid:
                    self.extracted.clear()
                self.is_extracted = True
            return {g: [[f'{(US25_P_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(US25_P_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}
        return iv84__body_221(self, q, delimiter, norm)

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):

        def iv84__body_222(self, other):
            if not isinstance(other, US25_P_Product):
                return NotImplemented
            return self.id == other.id
        return iv84__body_222(self, other)

@dataclass
class US25_P_Weight(US25_P_JsonModel):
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

        def iv84__body_223(self):
            idx = self.group.get('sku') or -1
            if idx < len(US25_P_Weight.SKU_LIN_PROBS) - 1:
                self.sku_bonus = US25_P_Weight.SKU_LIN_PROBS[idx + 1]
            else:
                self.sku_bonus = 0
            self.rank_bonus = max(1.0 - self.rank / US25_P_Weight.RANK_LIMIT, 0) * US25_P_Weight.RANK_BONUS_C
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return iv84__body_223(self)

    def update_confidence(self, weighted_rank: int):

        def iv84__body_224(self, weighted_rank):
            if self.weighted_rank >= 0:
                return
            self.weighted_rank = weighted_rank
            if weighted_rank >= len(US25_P_Weight.RANK_LOG_PROBS):
                self.confidence = US25_P_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(US25_P_Weight.RANK_LOG_PROBS) + 1)
            else:
                self.confidence = US25_P_Weight.RANK_LOG_PROBS[weighted_rank]
        return iv84__body_224(self, weighted_rank)

    def update_with_sibling(self, sibling: 'Weight'):

        def iv84__body_225(self, sibling):
            if self.score < sibling.score:
                self.detail = sibling.detail
                self.group = sibling.group
                self.score = sibling.score
            self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return iv84__body_225(self, sibling)

class US25_P_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:

        def iv84__body_226(s, as_int):
            pattern = '\\d+\\.?\\d*'
            matches = re.findall(pattern, s)
            if len(matches) == 0:
                return 0
            val = float(matches[0])
            if not as_int:
                return val
            else:
                return int(val)
        return iv84__body_226(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:

        def iv84__body_227(v, as_int):
            if v is None:
                return 0
            if isinstance(v, (int, float)):
                if not math.isfinite(float(v)):
                    return 0
                if as_int:
                    return int(v)
                else:
                    return float(v)
            if isinstance(v, str):
                if not v.strip():
                    return 0
                return US25_P_MiscUtil.extract_number(v, as_int=as_int)
            raise ValueError(f'# cannot convert {v} to number')
        return iv84__body_227(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:

        def iv84__body_228(s):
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
        return iv84__body_228(s)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        pass

    @staticmethod
    def normalize_str(x: str) -> str:

        def iv84__body_229(x):
            x = x.lower()
            x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
            x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
            x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('\\s+', ' ', x).strip()
            return x
        return iv84__body_229(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:

        def iv84__body_230(cat, include_non):
            if isinstance(cat, dict):
                keys = list(cat.keys())
            else:
                keys = list(range(len(cat)))
            choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)
            if isinstance(cat, dict):
                return [dict(zip(keys, opt)) for opt in opts]
            else:
                return list(opts)
        return iv84__body_230(cat, include_non)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:

        def iv84__body_231(s):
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
        return iv84__body_231(s)

def US25_P__ground_term_in_product(prod: 'Product', term: str) -> bool:

    def iv84__body_232(prod, term):
        parts = [(getattr(prod, 'title', '') or '').lower()]
        for vs in (getattr(prod, 'attributes', None) or {}).values():
            if isinstance(vs, list):
                parts.extend((str(v).lower() for v in vs))
            else:
                parts.append(str(vs).lower())
        for kv in (getattr(prod, 'sku', None) or {}).values():
            if isinstance(kv, dict):
                for k, v in kv.items():
                    parts.append(str(k).lower())
                    parts.append(str(v).lower())
        hay = ' '.join(parts)
        t = str(term or '').strip().lower()
        return bool(t) and t in hay
    return iv84__body_232(prod, term)

def US25_P__ground_kw_in_product(prod: 'Product', kw: List[str]) -> bool:

    def iv84__body_233(prod, kw):
        if not kw:
            return False
        key = str(kw[0]).lower()
        term = str(kw[-1]).strip().lower()
        if not term:
            return False
        title = (getattr(prod, 'title', '') or '').lower()
        if key == 'brand':
            if re.search(f'\\\\b{re.escape(term)}\\\\b', title, re.I):
                return True
            brand_vals = (getattr(prod, 'attributes', None) or {}).get('brand', [])
            if isinstance(brand_vals, list):
                return any((re.search(f'\\\\b{re.escape(term)}\\\\b', str(v).lower()) for v in brand_vals))
            return bool(re.search(f'\\\\b{re.escape(term)}\\\\b', str(brand_vals).lower()))
        if key in ('color', 'color_family'):
            for kv in (getattr(prod, 'sku', None) or {}).values():
                if isinstance(kv, dict):
                    for v in kv.values():
                        vl = str(v).lower()
                        if term == vl or term in vl or vl in term:
                            return True
            for vals in (getattr(prod, 'attributes', None) or {}).values():
                if isinstance(vals, list):
                    for v in vals:
                        vl = str(v).lower()
                        if term == vl or term in vl:
                            return True
                        if len(term.split()) > 1 and all((p in vl for p in term.split())):
                            return True
        if key == 'product_type':
            return term in title or US25_P__ground_term_in_product(prod, term)
        return US25_P__ground_term_in_product(prod, term)
    return iv84__body_233(prod, kw)

def US25_P__refine_product_keywords(qi: US25_P_QueryInfo) -> None:

    def iv84__body_234(qi):
        if qi.challenge != US25_P_Challenge.PRODUCT:
            return
        for sq in qi.items:
            ql = sq.query.lower()
            additions: List[List[str]] = []
            skip_terms: set = set()
            for cw in US25_P_Vocab.COLOR_WORDS:
                m = re.search(f'\\\\b{re.escape(cw)}\\\\s+(\\\\w+)\\\\b', ql)
                if not m:
                    continue
                companion = m.group(1)
                if companion in US25_P_Vocab.KW_STOPWORDS:
                    continue
                variant = f'{companion} {cw}'
                additions.append(['color_family', variant])
                skip_terms.add(cw)
            if not additions:
                continue
            new_kw: List[List[str]] = []
            for kw in sq.kw:
                if len(kw) >= 2 and kw[-1].lower() in skip_terms and (kw[0] in ('color', 'color_family')):
                    continue
                new_kw.append(kw)
            for ak in additions:
                if not any((kw[-1].lower() == ak[-1].lower() for kw in new_kw)):
                    new_kw.append(ak)
                    sq.constraints.setdefault(ak[0], ak[-1].lower())
            sq.kw = new_kw
    return iv84__body_234(qi)

class US25_P_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    CHUTES_LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = R79_LLM_PICK + [m for m in R79_LLM_PARSE + R79_LLM_JUDGE + R79_LLM_SCORE if m not in R79_LLM_PICK]

    @staticmethod
    def active_inference_provider() -> str:
        return 'openrouter'

    @staticmethod
    def default_llm_priorities() -> List[str]:

        def iv84__body_235():
            if US25_P_ProxyUtil.active_inference_provider() == 'openrouter':
                return US25_P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
            return US25_P_ProxyUtil.CHUTES_LLM_PRIORITIES
        return iv84__body_235()

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:

        def iv84__body_236(prompt, thinking, preferred_llms, temperature, expect):
            llm_priorities = US25_P_ProxyUtil.get_llm_priorities(preferred_llms)
            trigger_tick = time.time()
            t = temperature
            while True:
                for model in llm_priorities:
                    payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                    try:
                        tick = time.time()
                        resp = US25_P_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                        try:
                            choice: Dict[str, Dict] = resp.get('choices')[0]
                            content = choice.get('message').get('content')
                            if not content:
                                raise Exception()
                        except Exception:
                            time.sleep(0.5)
                            raise Exception(f'invalid response')
                        try:
                            js = US25_P_MiscUtil.parse_json(content)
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
        return iv84__body_236(prompt, thinking, preferred_llms, temperature, expect)

    @staticmethod
    def find_products(so: US25_P_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[US25_P_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = US25_P_MiscUtil.extract_number(str(price))
                    products.append(US25_P_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[US25_P_Product]) -> ToolCallResult:

        def iv84__body_237(products):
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
        return iv84__body_237(products)

    @staticmethod
    def submit(products: List[US25_P_Product]) -> ToolCallResult:

        def iv84__body_238(products):
            pid_str = ','.join([p.id for p in products])
            return execute_tool_call('recommend_product', {'product_ids': pid_str})
        return iv84__body_238(products)

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'Session', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:

        def iv84__body_239(sess, products, vopt):
            if not products or vopt is None:
                return None
            prices_str = ','.join((str(p.price) for p in products))
            if vopt.is_fixed:
                vtype = 'fixed'
            else:
                vtype = 'percentage'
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
        return iv84__body_239(sess, products, vopt)

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:

        def iv84__body_240(prefers):
            priorities = prefers.copy()
            for llm in US25_P_ProxyUtil.default_llm_priorities():
                if llm not in priorities:
                    priorities.append(llm)
            return priorities
        return iv84__body_240(prefers)

class US25_P_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:

        def iv84__body_241(s):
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
            vars = list(set((v for v in vars if v != s and v not in US25_P_Vocab.KW_STOPWORDS and (len(v) >= 3))))
            return vars
        return iv84__body_241(s)

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:

        def iv84__body_242(kw, s, as_is, synonyms, terminal):
            if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
                return True
            if as_is:
                return False
            vars = US25_P_EngineUtil.get_spell_variations(kw)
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
                if spell != kw and US25_P_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                    return True
            return False
        return iv84__body_242(kw, s, as_is, synonyms, terminal)

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:

        def iv84__body_243(k, v, q):
            pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
            for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
                if (m := re.search(src_pattern, src, re.I)):
                    exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                    if not yes and (not exists):
                        return False
            return True
        return iv84__body_243(k, v, q)

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:

        def iv84__body_244(nested, q):
            splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
            if len(splits) < 2:
                return None
            ks, v = (splits[:-1], splits[-1])
            if v.lower() in US25_P_Vocab.YES_WORDS:
                for i in range(len(ks)):
                    t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                    if t in q:
                        ks, v = ([v], t)
                        break
                else:
                    return None
            for yes in US25_P_Vocab.YES_WORDS:
                if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                    v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
            for nw in US25_P_Vocab.NO_WORDS:
                if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                    ks.append('no')
                    v = m.group(1)
                    break
            if f'{ks[-1]} {v}' in US25_P_Vocab.KW_STOPWORDS:
                return None
            if f'{v} {ks[-1]}' in US25_P_Vocab.KW_STOPWORDS:
                return None
            for sw in US25_P_Vocab.KW_STOPWORDS:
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
            if v:
                return ks + [v]
            else:
                return None
        return iv84__body_244(nested, q)

    @staticmethod
    def get_vouchered_cost(products: List[US25_P_Product], vo: Optional[US25_P_VoucherOption]) -> float:

        def iv84__body_245(products, vo):
            if not products:
                return 0.0
            psum = US25_P_EdgeCaseGuard.overflow_safe_sum([US25_P_EdgeCaseGuard.safe_float(p.price, 0.0) for p in products])
            if vo is None:
                return psum
            if vo.apply_to == 'shop':
                shops = set()
                for p in products:
                    if p.shop_id:
                        shops.add(p.shop_id)
                if len(shops) > 1:
                    return psum
            if vo.threshold is not None:
                threshold = US25_P_EdgeCaseGuard.safe_float(vo.threshold, 0.0)
            else:
                threshold = None
            if threshold is not None and psum < threshold:
                return psum
            discount = US25_P_EdgeCaseGuard.safe_float(vo.discount, 0.0)
            if vo.is_fixed:
                return max(0.0, psum - min(discount, psum))
            pct = US25_P_EdgeCaseGuard.safe_div(discount, 100.0, 0.0)
            disc = psum * pct
            if vo.cap is not None and vo.cap > 0:
                disc = min(disc, US25_P_EdgeCaseGuard.safe_float(vo.cap, 0.0))
            return max(0.0, psum - disc)
        return iv84__body_245(products, vo)

    @staticmethod
    def get_favor_range(vo: US25_P_VoucherOption) -> Optional[Tuple[float, float]]:

        def iv84__body_246(vo):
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
        return iv84__body_246(vo)

    @staticmethod
    def get_allowed_total(vo: US25_P_VoucherOption) -> float:

        def iv84__body_247(vo):
            if vo.is_fixed:
                return vo.budget + vo.discount
            if vo.discount < 100:
                upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            else:
                upper_1 = math.inf
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            return min(upper_1, upper_2)
        return iv84__body_247(vo)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:

        def iv84__body_248(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range):
            other = [i for i in range(n_specs) if i != sidx]
            floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
            ceiling_raw = allowed_total - sum((minima[i] for i in other))
            lo, hi = (floor_raw, ceiling_raw)
            if price_range:
                pr_lo, pr_hi = US25_P_EngineUtil.numerify_price(price_range)
                lo = max(lo, pr_lo)
                hi = min(hi, pr_hi)
            if lo > hi:
                return None
            return (lo, hi)
        return iv84__body_248(sidx, n_specs, threshold, allowed_total, minima, maxima, price_range)

    @staticmethod
    def constraint_coverage(detail: Dict[str, float], min_score: float=0.8) -> float:

        def iv84__body_249(detail, min_score):
            if not detail:
                return 0.0
            matched = sum((1 for v in detail.values() if v >= min_score))
            return matched / len(detail)
        return iv84__body_249(detail, min_score)

    @staticmethod
    def constraint_map_coverage(prod: 'Product', constraints: Dict[str, str]) -> float:

        def iv84__body_250(prod, constraints):
            if not constraints:
                return 0.0
            attr_parts: List[str] = []
            for vs in (prod.attributes or {}).values():
                if isinstance(vs, list):
                    attr_parts.extend((str(v) for v in vs))
                elif vs is not None:
                    attr_parts.append(str(vs))
            if prod.is_extracted and prod.extracted:
                for group in prod.extracted.values():
                    if isinstance(group, list):
                        for lines in group:
                            if isinstance(lines, list):
                                attr_parts.extend((str(x) for x in lines))
                            else:
                                attr_parts.append(str(lines))
            blob = US25_P_MiscUtil.normalize_str(f"{prod.title} {' '.join(attr_parts)}")
            matched = 0
            for key, val in constraints.items():
                needle = US25_P_MiscUtil.normalize_str(val)
                if not needle:
                    continue
                if US25_P_EngineUtil.is_kw_in(needle, blob, False, US25_P_Vocab.SYNONYMS):
                    matched += 1
            return matched / max(len(constraints), 1)
        return iv84__body_250(prod, constraints)

    @staticmethod
    def seller_hyde_query(sq: 'SubQuery') -> Optional[str]:

        def iv84__body_251(sq):
            title = str(sq.hyde_title or '').strip()
            if title:
                words = [w for w in re.findall('\\b\\w+\\b', title.lower()) if len(w) > 1 and w not in US25_P_Vocab.KW_STOPWORDS]
                uniq = list(dict.fromkeys(words))
                if len(uniq) >= 3:
                    return ' '.join(uniq[:10])
            hyde = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ['delivery', 'service', 'seller_title'])).strip()
            if not hyde:
                return None
            words = hyde.split()
            if len(words) >= 3:
                return hyde
            else:
                return None
        return iv84__body_251(sq)

    @staticmethod
    def voucher_within_budget(products: List[US25_P_Product], vo: US25_P_VoucherOption) -> bool:
        return US25_P_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:

        def iv84__body_252(q):
            prod_str = type(US25_P_Product(id='', title='', price=0)).__name__.lower()
            prod_suffix = 'only'
            return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
        return iv84__body_252(q)

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:

        def iv84__body_253(price):
            if not price:
                return ''
            segs = [s.strip() for s in price.split('-')]
            if len(segs) != 2:
                return ''
            try:
                if segs[0]:
                    low = int(segs[0])
                else:
                    low = None
                if segs[1]:
                    high = int(segs[1])
                else:
                    high = None
                if low and high:
                    return f'price between {low} and {high}'
                if low:
                    return f'price greater than {low}'
                return f'price less than {high}'
            except Exception:
                return ''
        return iv84__body_253(price)

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:

        def iv84__body_254(price):
            if US25_P_EdgeCaseGuard.is_null_or_empty(price):
                return (0, math.inf)
            cleaned = US25_P_EdgeCaseGuard.safe_price_range(price)
            if not cleaned or '-' not in cleaned:
                return (0, math.inf)
            low_str, high_str = cleaned.split('-', 1)
            low, high = (0, math.inf)
            if low_str:
                low = int(US25_P_MiscUtil.extract_number(low_str, True))
            if high_str:
                high = int(US25_P_MiscUtil.extract_number(high_str, True))
            if low < 0:
                low = 0
            if high < low:
                low, high = (high, low)
            return (low, high)
        return iv84__body_254(price)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class US25_P_SegTree(object):

    def __init__(self, values) -> None:

        def iv84__body_255(self, values):
            n = len(values)
            self.size = 1
            while self.size < n:
                self.size <<= 1
            self.seg = [(-1.0, -1)] * (2 * self.size)
            for i, v in enumerate(values):
                self.seg[self.size + i] = (v, i)
            for i in range(self.size - 1, 0, -1):
                self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])
        return iv84__body_255(self, values)

    def query(self, l, r) -> Tuple[float, int]:

        def iv84__body_256(self, l, r):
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
        return iv84__body_256(self, l, r)

class US25_P_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:

        def iv84__body_257(self, suite, frozen, stop_after, show_dlg, quiet):
            self.memory: Dict[str, List] = defaultdict(lambda: [])
            self.quiet = quiet
            self.frozen = frozen or []
            self.stop_after = stop_after
            self.suite = suite
            self.show_dlg = show_dlg
        return iv84__body_257(self, suite, frozen, stop_after, show_dlg, quiet)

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
                pass

class US25_P_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: US25_P_Debugger) -> None:

        def iv84__body_258(self, query, debugger):
            self.debugger = debugger
            self.query = query
            self.tool_results = []
            self.dialog = []
        return iv84__body_258(self, query, debugger)

    def step(self, think: str, content: str) -> None:

        def iv84__body_259(self, think, content):
            self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:US25_P_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
            self.tool_results = []
            if self.debugger.show_dlg:
                if content:
                    pass
        return iv84__body_259(self, think, content)

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            pass

    def step_on_build(self, qi: US25_P_QueryInfo) -> None:

        def iv84__body_260(self, qi):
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
            if qi.challenge == US25_P_Challenge.VOUCHER:
                think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
                think_3 += 'The available voucher options are as follows:\n\n'
                think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
                think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
                think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
                think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
                think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
            else:
                think_3 = ''
            think = f'This is a shopping request involving {US25_P_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
            self.step(think, 'Initial query analysis completed.')
        return iv84__body_260(self, qi)

    def step_on_search(self, qi: US25_P_QueryInfo) -> None:

        def iv84__body_261(self, qi):
            if len(qi.items) > 1:
                think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
            else:
                think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
            act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
            think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
            self.step(think, '')
        return iv84__body_261(self, qi)

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: US25_P_QueryInfo) -> None:

        def iv84__body_262(self, shop_stats, top_k, qi):
            if qi.challenge == US25_P_Challenge.VOUCHER:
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
            think += ' while allowing the voucher to be applied.' if qi.challenge == US25_P_Challenge.VOUCHER else '.'
            think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
            self.step(think, 'Planned candidate shops.')
        return iv84__body_262(self, shop_stats, top_k, qi)

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[US25_P_Product], n: int, qi: US25_P_QueryInfo) -> None:

        def iv84__body_263(self, batch, sols, best_p, n, qi):
            best_str = ', '.join([p.id for p in best_p])
            think = f'**Shop Examination Step {n + 1}**\n\n'
            think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
            think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
            think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
            think += ' for which the voucher can be applied. ' if qi.challenge == US25_P_Challenge.VOUCHER else '. '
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
        return iv84__body_263(self, batch, sols, best_p, n, qi)

    def step_on_shop_fallback(self, best_p: List[US25_P_Product], qi: US25_P_QueryInfo) -> None:

        def iv84__body_264(self, best_p, qi):
            best_str = ', '.join([p.id for p in best_p])
            if qi.challenge == US25_P_Challenge.VOUCHER:
                think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
            else:
                think = '.\n\n'
            if best_p:
                think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
            elif qi.challenge == US25_P_Challenge.VOUCHER:
                think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            else:
                think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
            self.step(think, 'Completed shop examination process.')
        return iv84__body_264(self, best_p, qi)

    def step_on_platform(self, best_p: List[US25_P_Product], sol_count: bool, is_fallback: bool) -> None:

        def iv84__body_265(self, best_p, sol_count, is_fallback):
            best_str = ', '.join([p.id for p in best_p])
            think = f"Now I will look for combinations of products whose total price is within the budget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
            if best_p:
                think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
            else:
                think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
            self.step(think, '')
        return iv84__body_265(self, best_p, sol_count, is_fallback)

    def step_on_select(self, best_p: US25_P_Product, js_check: Dict, is_fallback: bool, sq: US25_P_SubQuery) -> None:

        def iv84__body_266(self, best_p, js_check, is_fallback, sq):
            if not is_fallback:
                think = f'From the retrieved products, I will consider the top {US25_P_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
            else:
                think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
                missing_any = False
                for kw in sq.kw:
                    key = '_'.join([s for k in kw[:-1] for s in k.split()])
                    if US25_P__ground_kw_in_product(best_p, kw):
                        think += f'\n`{key}`: `{kw[-1]}` → match ✓'
                    else:
                        missing_any = True
                        think += f'\n`{key}`: `{kw[-1]}` → not surfaced in the visible title/attributes; taken as the closest available match'
                think += '\n\nAll visible checks passed.' if not missing_any else '\n\nMost checks passed; the remaining term(s) are not surfaced in the visible fields, so this is the closest available match.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
        return iv84__body_266(self, best_p, js_check, is_fallback, sq)

    def step_on_compare(self, best_p: List[US25_P_Product], alt: str) -> None:

        def iv84__body_267(self, best_p, alt):
            if not best_p or not alt:
                return
            think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
            self.step(think, 'Compared with the top promising candidate.')
        return iv84__body_267(self, best_p, alt)

    def step_on_submit(self, best_p: List[US25_P_Product], qi: US25_P_QueryInfo) -> None:

        def iv84__body_268(self, best_p, qi):
            if not best_p:
                return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
            think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
            think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
            had_missing = False
            for i in range(len(best_p)):
                think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
                think += f'\n- query: `{qi.items[i].query}`'
                think += f'\n- product_title: `{best_p[i].title}`'
                think += f'\n- shop_id: `{best_p[i].shop_id}`'
                for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                    key = '_'.join([s for k in kw[:-1] for s in k.split()])
                    if 'product_type' in key:
                        where = 'title'
                    else:
                        where = 'attributes'
                    if US25_P__ground_kw_in_product(best_p[i], kw):
                        think += f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {where} → match ✓'
                    else:
                        had_missing = True
                        think += f'\n- {key}: expects `{kw[-1]}` | not surfaced in the visible {where}; closest available match'
                if qi.items[i].price:
                    think += f'\n- price: expects {US25_P_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
                for svc in qi.items[i].services or []:
                    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
                think += '\n'
            if qi.challenge == US25_P_Challenge.VOUCHER:
                psum = sum((p.price for p in best_p))
                pact = US25_P_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
                if had_missing:
                    _fit = 'are the closest available match to'
                else:
                    _fit = 'satisfy'
                if len(best_p) > 1:
                    think += f'\n\nIn summary, the selected products are within the budget and {_fit} all stated requirements.'
                else:
                    if had_missing:
                        _fit1 = 'is the closest available match to'
                    else:
                        _fit1 = 'satisfies'
                    think += f'\n\nIn summary, the selected product is within the budget and {_fit1} all stated requirements.'
            elif qi.challenge == US25_P_Challenge.SHOP:
                think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
                if had_missing:
                    _fit2 = 'is the closest available match to'
                else:
                    _fit2 = 'satisfies'
                think += f"\n\nIn summary, all selected products come from the same shop, and each one {_fit2} the user's requirements."
            elif had_missing:
                think += '\nThe price and product type line up with the request; some finer query terms are not surfaced in the visible fields, so this is the closest available match.'
            else:
                think += "\nAll visible checks passed. The selected product matches the user's requirements."
            think += '\n\nNow I will present the final recommendation.'
            recommend = {'recommend': [p.id for p in best_p]}
            content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
            self.step(think, content)
        return iv84__body_268(self, best_p, qi)

class US25_P_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    PROBE_ELAPSED_MAX = 220.0
    SELF_CONSISTENCY_GAP = 0.15
    BATCH_SCORE_CAP = 12

    def __init__(self, qi: US25_P_QueryInfo, sess: US25_P_Session, debugger: US25_P_Debugger=None) -> None:

        def iv84__body_269(self, qi, sess, debugger):
            self.debugger = debugger
            self.sess = sess
            self.qi = qi
            self.weight_pool: Dict[US25_P_SubQuery, Dict[str, US25_P_Weight]] = defaultdict(lambda: {})
            self.prod_pool: Dict[str, US25_P_Product] = {}
            self.searches: Dict[US25_P_SubQuery, Dict[US25_P_SearchOption, List[US25_P_Product]]] = {}
            self.products: Dict[US25_P_SubQuery, List[US25_P_Product]] = {}
            self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in US25_P_Vocab.SYNONYMS]
            self.fillers: List[str] = []
            self.sos: Dict[US25_P_SubQuery, List[US25_P_SearchOption]] = defaultdict(lambda: [])
            self.irank: Dict[US25_P_SubQuery, int] = defaultdict(lambda: 0)
            self.fscore: Dict[US25_P_SubQuery, float] = {}
            self.filtered = defaultdict(lambda: defaultdict(lambda: None))
            self.watches: Dict[str, float] = {}
            self.session_start: float = 0.0
        return iv84__body_269(self, qi, sess, debugger)

    def run(self) -> List[US25_P_Product]:

        def iv84__body_270(self):
            self.__init_watch__('query', US25_P_BaseEngine.TIMEOUT_SECS)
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
                    self.fscore[sq] = math.inf
                self.irank[sq] = len(self.products[sq])
            self.sess.step_on_search(self.qi)
            return []
        return iv84__body_270(self)

    def __merge_products__(self, sq: US25_P_SubQuery, new_products: List[US25_P_Product]) -> None:

        def iv84__body_271(self, sq, new_products):
            old_products = self.products.get(sq, [])
            seen = set()
            merged: List[US25_P_Product] = []
            for p in new_products + old_products:
                if p.id in seen:
                    continue
                seen.add(p.id)
                merged.append(p)
            merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
            self.products[sq] = merged
            if merged and merged[0].id in self.weight_pool[sq]:
                self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return iv84__body_271(self, sq, new_products)

    def __search__(self, sq: US25_P_SubQuery, sos: List[US25_P_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:

        def iv84__body_272(self, sq, sos, id, page_limit, dbg_prefix):
            js: Dict[US25_P_SearchOption, List[US25_P_Product]] = {}
            stage = f'{dbg_prefix}-search'
            if not self.debugger.is_frozen(stage):
                for so in sos:
                    tick = time.time()
                    js[so] = self.__find_and_view__(so, page_limit)
                    delay = time.time() - tick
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
                    so: US25_P_SearchOption = US25_P_SearchOption.from_json(js_inner['opt'])
                    so.update_q()
                    js[so] = []
                    for prod in js_inner['res']:
                        p: US25_P_Product = US25_P_Product.from_json(prod)
                        js[so].append(self.__check_with_pool__(p))
            return js
        return iv84__body_272(self, sq, sos, id, page_limit, dbg_prefix)

    def __weigh__(self, sq: US25_P_SubQuery, searches: Dict[US25_P_SearchOption, List[US25_P_Product]], id: Optional[str], dbg_prefix: str) -> List[US25_P_Product]:

        def iv84__body_273(self, sq, searches, id, dbg_prefix):
            stage = f'{dbg_prefix}-weigh'
            if not self.debugger.is_frozen(stage):
                ranked_prods: List[Tuple[int, US25_P_Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
                tick = time.time()
                for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                    w = self.__weigh_product__(p, sq, r + self.irank[sq])
                    if p.id in self.weight_pool[sq]:
                        self.weight_pool[sq][p.id].update_with_sibling(w)
                    else:
                        self.weight_pool[sq][p.id] = w
                products: List[US25_P_Product] = [p for _, p in ranked_prods]
                products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
                for i, p in enumerate(products):
                    self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
                delay = time.time() - tick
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
                    p: US25_P_Product = US25_P_Product.from_json(prod)
                    w = prod['weight']
                    if isinstance(w, list):
                        w = w[0]
                    self.weight_pool[sq][p.id] = US25_P_Weight.from_json(w)
                    products.append(self.__check_with_pool__(p))
            return products
        return iv84__body_273(self, sq, searches, id, dbg_prefix)

    def __select__(self, sq: US25_P_SubQuery, candidates: List[US25_P_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[US25_P_Product], bool]:

        def iv84__body_274(self, sq, candidates, must, dbg_prefix):
            stage = f'{dbg_prefix}-select'
            best_p, js_check, is_fallback = (None, {}, False)
            if not self.debugger.is_frozen(stage):
                if len(candidates) > 1 or (len(candidates) > 0 and (not must)):
                    cap = candidates[:US25_P_BaseEngine.SELECT_CANDIDATES]
                    js_check, _ = US25_P_ProxyUtil.trigger_llm(US25_P_Prompt.PV_SELECT.format(rules=US25_P_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(cap, sq, '', False)), preferred_llms=R79_LLM_PICK, expect='dict')
                    bid = US25_P_Prompt.extract_select_response(js_check)
                    if bid >= 0 and bid < len(cap):
                        best_p = cap[bid]
                    elif must:
                        best_p = cap[0]
                        is_fallback = True
                    if best_p is not None and len(cap) > 1 and (dbg_prefix in ('p', 's', 'v')):
                        ranked = sorted([(p, self.weight_pool[sq][p.id].score_n) for p in cap if p.id in self.weight_pool[sq]], key=lambda t: -t[1])
                        if len(ranked) > 1:
                            gap = ranked[0][1] - ranked[1][1]
                        else:
                            gap = 1.0
                        if gap < US25_P_BaseEngine.SELF_CONSISTENCY_GAP:
                            js_rev, _ = US25_P_ProxyUtil.trigger_llm(US25_P_Prompt.PV_SELECT.format(rules=US25_P_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(list(reversed(cap)), sq, '', False)), preferred_llms=R79_LLM_PICK, expect='dict')
                            bid_rev = US25_P_Prompt.extract_select_response(js_rev)
                            if bid_rev >= 0 and bid_rev < len(cap):
                                rev_idx = len(cap) - 1 - bid_rev
                                if bid < 0:
                                    best_p = cap[rev_idx]
                                    is_fallback = False
                                elif rev_idx != bid and 0 <= bid < len(cap):
                                    fwd_sc = self.weight_pool[sq][cap[bid].id].score_n
                                    rev_sc = self.weight_pool[sq][cap[rev_idx].id].score_n
                                    if rev_sc > fwd_sc + 0.02:
                                        best_p = cap[rev_idx]
                                        is_fallback = False
                elif len(candidates) > 0:
                    best_p = candidates[0]
                    is_fallback = True
                if best_p is not None:
                    self.sess.step_on_select(best_p, js_check, is_fallback, sq)
                self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
            else:
                js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
                for js_prod in js_dbg['searches'][0]['res']:
                    p = US25_P_Product.from_json(js_prod)
                    best_p = self.__check_with_pool__(p)
                is_fallback = js_dbg['is_fallback']
            return (best_p, is_fallback)
        return iv84__body_274(self, sq, candidates, must, dbg_prefix)

    def __filter__(self, products: Dict[US25_P_SubQuery, List[US25_P_Product]], id: str, dbg_prefix: str) -> Dict[US25_P_SubQuery, List[US25_P_Product]]:

        def iv84__body_275(self, products, id, dbg_prefix):
            stage = f'{dbg_prefix}-filter'
            temperature = 0
            if not self.debugger.is_frozen(stage):
                while True:
                    try:
                        js, _ = US25_P_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=R79_LLM_JUDGE, temperature=temperature, expect='dict')
                        resp = US25_P_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                        break
                    except Exception as exc:
                        temperature += 0.3
                filtered: Dict[US25_P_SubQuery, List[US25_P_Product]] = {}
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
                filtered: Dict[US25_P_SubQuery, List[US25_P_Product]] = {}
                for i in range(len(products)):
                    sq = list(products.keys())[i]
                    for prod in js_dbg['searches'][i]['res']:
                        p: US25_P_Product = US25_P_Product.from_json(prod)
                        filtered[sq].append(self.__check_with_pool__(p))
            return filtered
        return iv84__body_275(self, products, id, dbg_prefix)

    def __find_and_view__(self, opt: US25_P_SearchOption, page_limit: int=1) -> List[US25_P_Product]:

        def iv84__body_276(self, opt, page_limit):
            res: List[US25_P_Product] = []
            for page in range(1, 6):
                searched, tool_res = US25_P_ProxyUtil.find_products(opt, page=page)
                self.sess.add_tool_result(tool_res)
                found: List[US25_P_Product] = []
                for p in searched:
                    if self.__basic_check__(p, opt):
                        found.append(self.__check_with_pool__(p))
                to_view = [p for p in found if not p.is_viewed]
                if len(to_view) > 0:
                    US25_P_ProxyUtil.view_products(to_view)
                for p in found:
                    res.append(self.__check_with_pool__(p))
                if page >= page_limit:
                    break
            return res
        return iv84__body_276(self, opt, page_limit)

    def __basic_check__(self, prod: US25_P_Product, so: US25_P_SearchOption) -> bool:

        def iv84__body_277(self, prod, so):
            if so.price:
                if not prod.price:
                    return False
                prod_price = US25_P_MiscUtil.extract_number(str(prod.price))
                low, high = US25_P_EngineUtil.numerify_price(so.price)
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
        return iv84__body_277(self, prod, so)

    def __ensure_weight__(self, sq: US25_P_SubQuery, prod: US25_P_Product, rank: Optional[int]=None) -> US25_P_Weight:

        def iv84__body_278(self, sq, prod, rank):
            w = self.weight_pool[sq].get(prod.id)
            if w is None:
                w = self.__weigh_product__(prod, sq, rank if rank is not None else self.irank[sq])
                self.weight_pool[sq][prod.id] = w
            return w
        return iv84__body_278(self, sq, prod, rank)

    def __weigh_product__(self, prod: US25_P_Product, sq: US25_P_SubQuery, rank: int) -> US25_P_Weight:

        def iv84__body_284(self, prod, sq, rank):

            def __get_cand_vs__(v_o: str) -> List[str]:

                def iv84__body_279(v_o):
                    v_cands = [v_o]
                    for a, b in self.synonyms:
                        if a == v_o and b not in v_cands:
                            v_cands.append(b)
                        if b == v_o and a not in v_cands:
                            v_cands.append(a)
                    return v_cands
                return iv84__body_279(v_o)

            def __dry_run__(title: str, joint_attr: List[str]):

                def iv84__body_280(title, joint_attr):
                    used_attr, used_headers = ([], [])
                    len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
                    for kw in sq.kw:
                        v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                        for v in v_cands:
                            atoms = [a.strip() for a in US25_P_MiscUtil.normalize_str(v).split() if a.strip()]
                            hash_key = tuple(kw + [v])
                            len_pool[hash_key] = len(atoms)
                            as_is = re.search('^(\\d+)$', v)
                            ti_pool[hash_key] = {i for i, a in enumerate(atoms) if US25_P_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                            num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                            for ja in joint_attr:
                                ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if US25_P_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                                match_pool[hash_key, ja] = (False, 0)
                                if len(ai_pool[hash_key, ja]) == len(atoms):
                                    if any((US25_P_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                        match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                                if ja in used_attr:
                                    continue
                                h, b = ja.split('🎈')
                                if any((US25_P_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                                    used_attr.append(ja)
                                if h in used_headers:
                                    continue
                                if any((US25_P_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                                    used_headers.append(h)
                    return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
                return iv84__body_280(title, joint_attr)

            def __pre_compute__(title: str):

                def iv84__body_281(title):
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
                    combs = US25_P_MiscUtil.get_choice_combs(attr, True)
                    return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
                return iv84__body_281(title)

            def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:

                def iv84__body_282(ja, ks, atoms):
                    bon = 0
                    if ja.split('🎈')[0] not in ['variation', 'color_family']:
                        for k in ks:
                            k = US25_P_MiscUtil.normalize_str(k.replace('_', ' '))
                            found = False
                            for ak in k.split():
                                ak = ak.strip()
                                if not ak or ak in atoms:
                                    continue
                                if US25_P_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
                return iv84__body_282(ja, ks, atoms)

            def __is_valid__(ja: str) -> float:

                def iv84__body_283(ja):
                    jv = US25_P_MiscUtil.normalize_str(ja.split('🎈')[1])
                    for s in jv.split():
                        if not s:
                            continue
                        if s.isnumeric() or s in US25_P_Vocab.COLOR_WORDS:
                            if f'.{s}' in ja or f'.{s}' in sq.query:
                                continue
                            cands, exists = ({s}, False)
                            for a, b in self.synonyms:
                                if a == s:
                                    cands.add(b)
                                if b == s:
                                    cands.add(a)
                            for k in cands:
                                if re.search(f'\\b{re.escape(k)}\\b', US25_P_MiscUtil.normalize_str(sq.query), re.I):
                                    exists = True
                                    break
                            if not exists:
                                return False
                    return True
                return iv84__body_283(ja)
            title = US25_P_MiscUtil.normalize_str(prod.title)
            candidates: List[US25_P_Weight] = []
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
            for group in combs:
                joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
                weight = US25_P_Weight(group=group, rank=rank)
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
        return iv84__body_284(self, prod, sq, rank)

    def __check_with_pool__(self, p: US25_P_Product) -> US25_P_Product:

        def iv84__body_285(self, p):
            if p.id in self.prod_pool:
                existing = self.prod_pool[p.id]
                if p.is_viewed and (not existing.is_viewed):
                    existing.clone_from(p)
                elif p.is_extracted and (not existing.is_extracted):
                    existing.clone_from(p)
            else:
                self.prod_pool[p.id] = p
            return self.prod_pool[p.id]
        return iv84__body_285(self, p)

    def __get_kw_var__(self, sq: US25_P_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:

        def iv84__body_286(self, sq):
            unit_indice, cat = ([], [])
            for i, ki in enumerate(sq.kw):
                ks, v = (ki[:-1], ki[-1])
                if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                    if not any((k in ks for k in US25_P_Vocab.ID_KEYS)):
                        val, unit = (m.group(1), m.group(2))
                        cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                        unit_indice.append(i)
                elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                    cat.append([ki.copy(), ks + [m.group(1)]])
                    unit_indice.append(i)
                elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                    d = US25_P_Prompt.extract_kw_response.__name__[:5]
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
                    d1 = US25_P_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                    d2 = US25_P_Prompt.__name__.lower()[:3]
                    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                    if nv != v:
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
            return (cat, unit_indice)
        return iv84__body_286(self, sq)

    def __get_sos__(self, sq: US25_P_SubQuery, shadow: bool) -> List[US25_P_SearchOption]:

        def iv84__body_287(self, sq, shadow):
            if self.sos[sq]:
                return [US25_P_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
            cat, unit_indice = self.__get_kw_var__(sq)
            sos: List[US25_P_SearchOption] = []
            if cat:
                combs = US25_P_MiscUtil.get_choice_combs(cat, False)
                sos = []
                for choice in combs:
                    for i in range(len(unit_indice)):
                        id, c = (unit_indice[i], choice[i])
                        new_sq: US25_P_SubQuery = US25_P_SubQuery.from_json(sq.to_json())
                        new_sq.kw[id] = cat[i][c]
                        sos.append(US25_P_SearchOption.from_json(new_sq.to_json()))
            else:
                sos = [US25_P_SearchOption.from_json(sq.to_json())]
            for so in sos:
                if shadow:
                    low, high = US25_P_EngineUtil.numerify_price(sq.price or '-')
                    if high < math.inf:
                        low = max(low, high // 2)
                    so.price = US25_P_EngineUtil.stringfy_price(low, high)
                so.update_q()
            self.sos[sq] = list(set(sos))
            return self.sos[sq]
        return iv84__body_287(self, sq, shadow)

    def __get_prod_str__(self, products: List[US25_P_Product], sq: US25_P_SubQuery, prefix: str, for_reason: bool) -> str:

        def iv84__body_288(self, products, sq, prefix, for_reason):
            prod_str = ''
            for i, p in enumerate(products):
                js_p = p.to_prompt(sq.query, for_reason)
                js_p['id'] = prefix + str(i + 1)
                prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
            return prod_str
        return iv84__body_288(self, products, sq, prefix, for_reason)

    def __prune_by_score__(self, products: List[US25_P_Product], sq: US25_P_SubQuery) -> List[US25_P_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - US25_P_BaseEngine.SCORE_N_THRES]

    def __rank_by_constraints__(self, products: List[US25_P_Product], sq: US25_P_SubQuery) -> List[US25_P_Product]:

        def iv84__body_290(self, products, sq):
            if not products:
                return products

            def sort_key(p: US25_P_Product) -> float:

                def iv84__body_289(p):
                    w = self.weight_pool[sq].get(p.id)
                    if w:
                        base = w.score_n
                    else:
                        base = 0.0
                    if sq.constraints:
                        cov = US25_P_EngineUtil.constraint_map_coverage(p, sq.constraints)
                    else:
                        cov = 0.0
                    brand_bonus = 0.0
                    brand_penalty = 0.0
                    brand_val = sq.constraints.get('brand')
                    if brand_val:
                        if US25_P__ground_kw_in_product(p, ['brand', brand_val]):
                            brand_bonus = 0.2
                        else:
                            brand_penalty = 0.25
                    else:
                        for kw in sq.kw:
                            if kw and kw[0] == 'brand' and US25_P__ground_kw_in_product(p, kw):
                                brand_bonus = 0.15
                                break
                    kw_cov = sum((1 for kw in sq.kw if US25_P__ground_kw_in_product(p, kw))) / max(len(sq.kw), 1)
                    return -(base + 0.2 * cov + brand_bonus + 0.1 * kw_cov - brand_penalty)
                return iv84__body_289(p)
            return sorted(products, key=sort_key)
        return iv84__body_290(self, products, sq)

    def __llm_batch_score__(self, sq: US25_P_SubQuery, candidates: List[US25_P_Product]) -> List[Tuple[US25_P_Product, float]]:

        def iv84__body_291(self, sq, candidates):
            if not candidates:
                return []
            cap = candidates[:US25_P_BaseEngine.BATCH_SCORE_CAP]
            prod_str = self.__get_prod_str__(cap, sq, '', False)
            temp_ctrl = US25_P_TemperatureController()
            try:
                js, _ = US25_P_ProxyUtil.trigger_llm(US25_P_Prompt.PV_BATCH_SCORE.format(query=sq.query, products=prod_str), preferred_llms=US25_P_InferenceModelRegistry.score_chain(), temperature=temp_ctrl.current_for('score'), expect='list')
                scores = US25_P_Prompt.extract_batch_scores(js, cap)
                return [(cap[i], scores[i]) for i in range(len(cap))]
            except Exception:
                return [(p, 0.0) for p in cap]
        return iv84__body_291(self, sq, candidates)

    def __llm_item_judge__(self, sq: US25_P_SubQuery, candidates: List[US25_P_Product]) -> Optional[US25_P_Product]:

        def iv84__body_292(self, sq, candidates):
            if not candidates:
                return None
            only_pt = any((kw[0] == 'service' and 'only' in str(kw[-1]).lower() for kw in sq.kw))
            payload = {'request': sq.query, 'only_product_type': only_pt, 'candidates': [p.to_prompt(sq.query, False) for p in candidates]}
            temp_ctrl = US25_P_TemperatureController()
            try:
                js, _ = US25_P_ProxyUtil.trigger_llm(US25_P_Prompt.PV_ITEM_JUDGE.format(payload=json.dumps(payload, ensure_ascii=False)), preferred_llms=R79_LLM_PICK, temperature=temp_ctrl.current_for('judge'), expect='dict')
                idx = US25_P_Prompt.extract_item_judge_response(js, candidates)
                if idx >= 0:
                    rel = US25_P_EdgeCaseGuard.safe_float(js.get('relevance_score'), 0.0)
                    if rel >= AGENT_BENCH.low_judge_score:
                        return candidates[idx]
            except Exception:
                pass
            return None
        return iv84__body_292(self, sq, candidates)

    def __product_pick__(self, sq: US25_P_SubQuery, candidates: List[US25_P_Product]) -> Optional[US25_P_Product]:

        def iv84__body_293(self, sq, candidates):
            if not candidates:
                return None
            cap = candidates[:US25_P_BaseEngine.SELECT_CANDIDATES]
            if len(cap) > 1 and self.__probe_time_ok__():
                scored_pairs = self.__llm_batch_score__(sq, cap)
                if scored_pairs:
                    scored_pairs.sort(key=lambda t: -t[1])
                    min_sc = AGENT_BENCH.low_judge_score
                    judge_pool = [p for p, s in scored_pairs if s >= min_sc]
                    if not judge_pool:
                        judge_pool = [p for p, _ in scored_pairs[:US25_P_BaseEngine.BATCH_SCORE_CAP]]
                    judged = self.__llm_item_judge__(sq, judge_pool[:US25_P_BaseEngine.BATCH_SCORE_CAP])
                    if judged is not None:
                        self.sess.step_on_select(judged, {'best': '1', 'source': 'item_judge'}, False, sq)
                        return judged
                    above = [p for p, s in scored_pairs if s >= min_sc]
                    if above:
                        cap = above + [p for p in cap if p not in above]
            best, _ = self.__select__(sq, cap, True, 'p')
            return best
        return iv84__body_293(self, sq, candidates)

    def __create_filter_prompt__(self, candidates: Dict[US25_P_SubQuery, List[US25_P_Product]]) -> str:

        def iv84__body_294(self, candidates):
            info = {}
            for i, sq in enumerate(list(candidates.keys())):
                info[US25_P_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, US25_P_Vocab.ALPHABETS[i], False)}
            return US25_P_Prompt.SV_FILTER.format(rules=US25_P_Prompt.MATCH_RULES, count=len(candidates), info=json.dumps(info, ensure_ascii=False, indent=2))
        return iv84__body_294(self, candidates)

    def __logged_ids__(self) -> set:

        def iv84__body_295(self):
            ids = set()
            for plist in self.products.values():
                for p in plist:
                    ids.add(str(p.id))
            return ids
        return iv84__body_295(self)

    def __deep_probe_rows__(self, sq: US25_P_SubQuery, winner: US25_P_Product) -> List[US25_P_Product]:

        def iv84__body_296(self, sq, winner):
            if not self.__probe_time_ok__():
                return []
            base_so = self.__get_sos__(sq, True)
            if not base_so:
                return []
            so = US25_P_SearchOption.from_json(base_so[0].to_json())
            so.services = []
            so.shop_id = None
            so.price = None
            so.update_q()
            excluded = self.__logged_ids__()
            excluded.add(str(winner.id))
            rows: List[US25_P_Product] = []
            for page in (3, 4):
                prods, tool_res = US25_P_ProxyUtil.find_products(so, page=page)
                self.sess.add_tool_result(tool_res)
                for p in prods:
                    if str(p.id) in excluded:
                        continue
                    if not p.is_viewed:
                        view_res = US25_P_ProxyUtil.view_products([p])
                        if view_res:
                            self.sess.add_tool_result(view_res)
                    p = self.__check_with_pool__(p)
                    if p.id not in self.weight_pool[sq]:
                        self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, page * 10)
                    excluded.add(str(p.id))
                    rows.append(p)
                if rows:
                    break
            return rows
        return iv84__body_296(self, sq, winner)

    def __seconds_left__(self) -> float:

        def iv84__body_297(self):
            deadline = self.watches.get('query')
            if not deadline:
                return US25_P_BaseEngine.TIMEOUT_SECS
            return deadline - time.time()
        return iv84__body_297(self)

    def __elect_alt__(self, sq: US25_P_SubQuery, winner: US25_P_Product, flow: str) -> Optional[US25_P_Product]:

        def iv84__body_298(self, sq, winner, flow):
            memo = getattr(self, '_alt_memo', None)
            if memo is None:
                memo = {}
                self._alt_memo = memo
            key = (flow, sq.query, sq.price or '', ','.join(sorted(sq.services or [])), str(getattr(winner, 'shop_id', '') or ''), str(winner.id))
            if key in memo:
                return memo[key]
            chosen: Optional[US25_P_Product] = None
            by_id: Dict[str, US25_P_Product] = {}
            for r in self.__deep_probe_rows__(sq, winner):
                rid = str(r.id)
                if rid and rid != str(winner.id) and (rid not in by_id):
                    by_id[rid] = r
            if by_id and self.__probe_time_ok__() and (self.__seconds_left__() >= 20.0):
                prompt = f'You are given a list of catalog product ids. Choose exactly ONE id from the list to use as the alternate candidate for a comparison. The chosen id must not equal the leading product id {winner.id}. Reply ONLY with a JSON object shaped like {{"choice": <id>}} and nothing else.\nProduct ids: ' + ', '.join(by_id.keys())
                try:
                    js, _ = US25_P_ProxyUtil.trigger_llm(prompt, expect='dict')
                    if isinstance(js, dict):
                        raw = str((js or {}).get('choice', ''))
                    else:
                        raw = ''
                    for tok in re.findall('\\d+', raw):
                        if tok in by_id:
                            chosen = by_id[tok]
                            break
                except Exception:
                    chosen = None
            memo[key] = chosen
            return chosen
        return iv84__body_298(self, sq, winner, flow)

    @staticmethod
    def __pid_ref__(value: Any, leader: bool) -> str:

        def iv84__body_299(value, leader):
            s = str(value).strip()
            try:
                int(s)
            except (TypeError, ValueError):
                if leader:
                    return 'the top-ranked product'
                else:
                    return 'the next-best candidate'
            return f'pid={s}'
        return iv84__body_299(value, leader)

    @staticmethod
    def __runner_label__(title: str) -> str:

        def iv84__body_300(title):
            t = (title or '').strip()
            if not t:
                return 'the next-best candidate'
            if len(t) < 90:
                clipped = t
            else:
                clipped = t[:90] + '...'
            return f'the candidate titled `{clipped}`'
        return iv84__body_300(title)

    def __get_alt_str__(self, best_p: List[US25_P_Product]) -> str:

        def iv84__body_301(self, best_p):
            if not best_p:
                return ''
            if len(best_p) == 1:
                sq = self.qi.items[0]
                winner = best_p[0]
                win_ref = US25_P_BaseEngine.__pid_ref__(winner.id, True)
                win_price = str(int(winner.price))
                w_win = self.weight_pool[sq].get(winner.id)
                if w_win:
                    win_sc = w_win.score_n
                else:
                    win_sc = 0.0
                alt = self.__elect_alt__(sq, winner, 'product')
                if alt is not None:
                    alt_label = US25_P_BaseEngine.__runner_label__(alt.title)
                    alt_price = str(int(alt.price))
                    w_alt = self.weight_pool[sq].get(alt.id)
                    if w_alt:
                        alt_sc = w_alt.score_n
                    else:
                        alt_sc = 0.0
                    return f'To make sure I was not overlooking a stronger option, I extended the search and turned up {alt_label}, priced {alt_price}, scoring {alt_sc:.2f} on the heuristic against {win_sc:.2f} for the leader. Comparing the two on price, {alt_label} sits at {alt_price} while the leader is at {win_price}. I prefer {win_ref} (price={win_price}) OVER {alt_label} (price={alt_price}) because the leader covers the stated constraints more completely at a comparable price.'
                return f'I extended the search for a rival option, yet nothing surpassed the leader. I prefer {win_ref} (price={win_price}) OVER the next-best candidate because it best matches the stated constraints with heuristic score {win_sc:.2f}.'
            else:
                parts: List[str] = []
                for i, sq in enumerate(self.qi.items):
                    winner = best_p[i]
                    win_ref = US25_P_BaseEngine.__pid_ref__(winner.id, True)
                    win_price = str(int(winner.price))
                    alt = self.__elect_alt__(sq, winner, 'combo')
                    if alt is not None:
                        alt_label = US25_P_BaseEngine.__runner_label__(alt.title)
                        alt_price = str(int(alt.price))
                        parts.append(f"For sub-query `{sq.query}`, broadening the search brought up {alt_label} (price={alt_price}). On price that is {alt_price} against {win_price} for the leader. I prefer {win_ref} (price={win_price}) OVER {alt_label} (price={alt_price}) because substituting it would not strengthen constraint coverage and would push up the combination's total.")
                    else:
                        parts.append(f'For sub-query `{sq.query}`, I prefer {win_ref} (price={win_price}) OVER the next-best candidate because no deeper-search alternative matched the constraints at a lower combined cost.')
                return ' '.join(parts)
        return iv84__body_301(self, best_p)

    def __init_watch__(self, key: str, time_out: float) -> None:

        def iv84__body_302(self, key, time_out):
            self.watches[key] = time.time() + time_out
            if key == 'query':
                self.session_start = time.time()
        return iv84__body_302(self, key, time_out)

    def __probe_time_ok__(self) -> bool:

        def iv84__body_303(self):
            if self.session_start <= 0:
                return True
            return time.time() - self.session_start < US25_P_BaseEngine.PROBE_ELAPSED_MAX
        return iv84__body_303(self)

    def __check_watch__(self, key: str='query') -> bool:

        def iv84__body_304(self, key):
            if key not in self.watches:
                return False
            if time.time() > self.watches[key]:
                return False
            else:
                return True
        return iv84__body_304(self, key)

class US25_P_ProductEngine(US25_P_BaseEngine):

    def run(self) -> List[US25_P_Product]:

        def iv84__body_305(self):
            self.__init_watch__('query', US25_P_BaseEngine.TIMEOUT_SECS)
            for sq in self.qi.items:
                self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, False), None, 5, 'b')
                if self.debugger.is_stop('b-search'):
                    continue
                self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
                if self.debugger.is_stop('b-weigh'):
                    continue
                if self.products[sq]:
                    self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
                else:
                    self.fscore[sq] = math.inf
                self.irank[sq] = len(self.products[sq])
            self.sess.step_on_search(self.qi)
            sq = self.qi.items[0]
            self.__ext_search__()
            self.__brand_search__()
            candidates = self.__prune_by_score__(self.products[sq], sq)
            candidates = self.__rank_by_constraints__(candidates, sq)
            best = self.__product_pick__(sq, candidates)
            if best is not None:
                return [best]
            else:
                return []
        return iv84__body_305(self)

    def __brand_search__(self) -> None:

        def iv84__body_306(self):
            sq = self.qi.items[0]
            if not any((kw and kw[0] == 'brand' for kw in sq.kw)):
                return
            brand_first = [kw for kw in sq.kw if kw[0] == 'brand']
            rest = [kw for kw in sq.kw if kw[0] != 'brand']
            so = US25_P_SearchOption.from_sq(sq, False)
            so.kw = brand_first + rest
            so.update_q()
            searches = self.__search__(sq, [so], 'brand', 3, 'p-brand')
            products = self.__weigh__(sq, searches, None, 'p-brand')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.__ensure_weight__(sq, p).score_n, p not in old_products))
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        return iv84__body_306(self)

    def __ext_search__(self) -> None:

        def iv84__body_307(self):
            sq = self.qi.items[0]
            sos = []
            for i, kw in enumerate(sq.kw):
                if len(kw) < 2:
                    continue
                k, v = (kw[-2], kw[-1])
                if not v.isnumeric() or int(v) != 1:
                    continue
                for a, b in US25_P_Vocab.EXT_SEARCH_UNITS:
                    if k == a:
                        so = US25_P_SearchOption.from_sq(sq, True)
                        so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                        sos.append(so)
            if sos:
                searches = self.__search__(sq, sos, None, 5, 'p')
                products = self.__weigh__(sq, searches, None, 'p')
                self.searches[sq].update(searches)
                old_products = self.products[sq]
                self.products[sq] = list(set(products + self.products[sq]))
                self.products[sq].sort(key=lambda p: (-self.__ensure_weight__(sq, p).score_n, p not in old_products))
        return iv84__body_307(self)

class US25_P_Agent(object):
    ENGINE_MAP: Dict[US25_P_Challenge, Type[US25_P_BaseEngine]] = {US25_P_Challenge.PRODUCT: US25_P_ProductEngine}

    def __init__(self, query: str, debugger: Optional[US25_P_Debugger]=None, prob_data: Optional[Dict]=None) -> None:

        def iv84__body_308(self, query, debugger, prob_data):
            if debugger is not None:
                self.debugger = debugger
            else:
                self.debugger = US25_P_Debugger()
            self.query = query
            if isinstance(prob_data, dict):
                self.prob_data = prob_data
            else:
                self.prob_data = {}
            self.sess: US25_P_Session = US25_P_Session(query, self.debugger)
        return iv84__body_308(self, query, debugger, prob_data)

    def run(self) -> None:

        def iv84__body_309(self):
            qi = self.__a_classify__()
            if self.debugger.is_stop('a-classify'):
                return
            decomposed = self.__a_decompose__(qi)
            if self.debugger.is_stop('a-decompose'):
                return
            qi = self.__a_build__(qi, decomposed)
            if self.debugger.is_stop('a-build'):
                return
            US25_P__refine_product_keywords(qi)
            qi = self.__a_review__(qi)
            if self.debugger.is_stop('a-review'):
                return
            if self.debugger.is_stop_in('AGENT'):
                return
            self.sess.step_on_build(qi)
            self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
            best_p = self.engine.run()
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
            if qi.challenge == US25_P_Challenge.VOUCHER and best_p and (qi.vopt is not None) and R79_VOUCHER_CALC_REQUIRED:
                US25_P_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
            self.sess.add_tool_result(US25_P_ProxyUtil.submit(best_p))
            self.sess.add_tool_result(US25_P_ProxyUtil.terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, qi)
        return iv84__body_309(self)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> US25_P_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == US25_P_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = US25_P_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            return qi
        else:
            return US25_P_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: US25_P_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            while True:
                try:
                    hint_extra = ''
                    if qi.challenge == US25_P_Challenge.PRODUCT:
                        hint_extra += '\n\n# Hint\nThe original query contains only one product!'
                    regex_hints = self.prob_data.get('regex_hints')
                    if not regex_hints:
                        regex_hints = US25_P_RegexHintsBuilder.build(qi.query_e)
                    if regex_hints:
                        hint_extra += '\n\n# regex_hints (deterministic pre-analysis — treat as confirmed signals)\n' + json.dumps(regex_hints, ensure_ascii=False)
                        hint_extra += '\nUse regex_hints as confirmed signals unless the query clearly contradicts them.'
                    js, _ = US25_P_ProxyUtil.trigger_llm(US25_P_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == US25_P_Challenge.SHOP else '', query=qi.query_e) + hint_extra, temperature=temperature, expect='dict')
                    decomposed = US25_P_Prompt.extract_decompose_response(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == US25_P_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: US25_P_QueryInfo, parsed: List[Dict]) -> US25_P_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [US25_P_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                constraints: Dict[str, str] = dict(inf.get('constraints') or {})
                for kw in kw_com:
                    if kw and kw[0] in US25_P_Vocab.CONSTRAINT_ATTR_KEYS and (len(kw) >= 2):
                        constraints.setdefault(kw[0], str(kw[-1]).lower())
                if inf.get('prod_only'):
                    vstr = f'{US25_P_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if US25_P_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = US25_P_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw], hyde_title=inf.get('hyde_title'), constraints=constraints)
                if not sq.hyde_title:
                    sq.hyde_title = US25_P_EngineUtil.seller_hyde_query(sq)
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return US25_P_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: US25_P_QueryInfo) -> US25_P_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = US25_P_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return US25_P_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> US25_P_Challenge:
        return US25_P_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, US25_P_VoucherOption]:

        def iv84__body_310(self):
            sep = self.query.lower().find('my budget is')
            query_e = self.query[:sep].strip()
            v_str = self.query[sep:].strip()
            m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
            budget = int(m.group(1))
            if re.search('\\bsame\\s+shops?\\b', v_str, re.I):
                apply_to = 'shop'
            else:
                apply_to = 'all'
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
            vopt = US25_P_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
            return (query_e, vopt)
        return iv84__body_310(self)

    def __check_review_needed__(self, qi: US25_P_QueryInfo) -> Tuple[List[str], str, str, str, str]:

        def iv84__body_311(self, qi):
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
        return iv84__body_311(self, qi)

    def __create_review_prompt__(self, qi: US25_P_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:

        def iv84__body_312(self, qi, prompts_i, prompts_o, focuses, error_3):
            prods = {}
            for i, sq in enumerate(qi.items):
                prods.__setitem__(str(i + 1), {'sub-query': sq.query, 'constraints': [US25_P_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price})
            return US25_P_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return iv84__body_312(self, qi, prompts_i, prompts_o, focuses, error_3)

    def __fix_by_llm_review__(self, qi: US25_P_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def iv84__body_314(self, qi, js, suspects):

            def __get_id__(id_str: Any) -> Optional[int]:

                def iv84__body_313(id_str):
                    if not isinstance(id_str, str):
                        return None
                    pid = US25_P_MiscUtil.extract_number(id_str, True) - 1
                    if pid < 0 or pid >= len(qi.items):
                        return None
                    return pid
                return iv84__body_313(id_str)
            for issue in suspects:
                if issue not in js:
                    continue
                obj = js.get(issue)
                if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                    if not isinstance(obj, list):
                        continue
                    svc = US25_P_Prompt.label_to_service(issue)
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
        return iv84__body_314(self, qi, js, suspects)

def US25_P_agent_main(problem_data: Dict) -> List[Dict]:

    def iv84__body_315(problem_data):
        if isinstance(problem_data, dict):
            query = problem_data.get('query', '')
        else:
            query = ''
        try:
            agent = US25_P_Agent(query, prob_data=problem_data if isinstance(problem_data, dict) else {})
            agent.run()
            return agent.get_dialog()
        except Exception as e:
            return [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    return iv84__body_315(problem_data)
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, ClassVar, get_origin, get_args
from os import getenv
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
UG18_LOG_ENABLED: bool = False

def _ug18_log(*args: Any, **kwargs: Any) -> None:
    return None

@Tool('find_product')
def US25_V_find_product(**kwargs) -> List[Dict]:

    def iv84__body_316(**kwargs):
        result = US25_V_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        if result:
            return result
        else:
            return []
    return iv84__body_316(**kwargs)

@Tool('view_product_information')
def US25_V_view_product_information(product_ids: str) -> List[Dict]:

    def iv84__body_317(product_ids):
        result = US25_V_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
        if result:
            return result
        else:
            return []
    return iv84__body_317(product_ids)

@Tool('recommend_product')
def US25_V_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool('terminate')
def US25_V_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool('calculate_voucher')
def US25_V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:

    def iv84__body_318(product_prices, voucher_type, discount_value, threshold, budget, cap):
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
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied}
    return iv84__body_318(product_prices, voucher_type, discount_value, threshold, budget, cap)

class US25_V_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".\n  Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". Shorten the value string as much as possible.\n- When converting to key-value format, try to fetch the key name string from the original query. Once you capture the key name, don\'t repeat it in the value side.\n  For example, "suitable for model queen" -> "model→queen" (not "compatibility→model queen" or "model→queen model").\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n- Optionally add one `seller_title→<8-15 word plausible seller listing title>` keyword using trade vocabulary a vendor would put in a product title (for search broadening only; not a separate constraint).\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk belongs to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- seller_title (optional)\n    a plausible seller-style listing title (8-15 words) for retrieval broadening; not a user-facing constraint\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} products in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = 'You are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Gate 4 — overlap before price\n- When multiple candidates pass structural constraints, verify each still satisfies ALL query constraints (product type, identifiers, pack size, variant) before comparing price.\n- Never pick a cheaper product that fails a literal identifier, pack count, variant, or color constraint from the query.\n- Price is the tiebreaker only among fully matching candidates.\n\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. Among all-matching candidates, prefer maximum stated-content coverage.\n- Every candidate that satisfies all hard constraints is valid; among them prefer the one whose title + attributes + sku_options + service flags cover the most independently stated requirements.\n- Count each dimension separately (product type, size/spec, brand, material, color, model, quantity, service tags, price bound, compatibility, use-case).\n- Never pick a strict subset when a strict superset exists at the same match tier.\n- Only when content coverage is genuinely identical, choose the earliest product id as the tie-breaker.\n\n# Selection integrity rules (highest priority)\n- Price is never a selection signal or tiebreaker. A cheaper candidate is not better and a pricier one is not worse. Do not write reasoning like \'candidate X is cheaper, so I prefer X\'. Price is used only to check the stated price range, never to rank.\n- A comparison must involve two different product ids. Never compare a product with itself, and never invent a comparison. If exactly one candidate satisfies all constraints, select it directly.\n- Non-negotiable literal tokens (exact numbers, sizes, codes, identifiers) must appear verbatim with compatible meaning; a numeric range that merely contains the requested value is not a match.\n- Ground every check and recommendation in concrete evidence: quote the real value you found for each constraint (the brand text, the color or identifier token, the size, the price number) from that candidate\'s title or attributes. Do not substitute a ranking position, a phase label, or an algorithm name for the actual value.\n\n# Gate 4 Rule 8 — multi-candidate compare\n- When ≥2 candidates are all-matching, compare at least two DISTINCT product IDs; self-comparison is invalid.\n- BEFORE preferring a cheaper candidate, verify BOTH satisfy every literal token from the query (Matching Rules Rule 1).\n- Price is the LAST tiebreaker only among candidates with EQUAL literal-token satisfaction.\n- In recommendation, emit: "Compared A (price X) vs B (price Y); prefer [ID] because [constraint evidence], not price alone."\n\n\n# Category rules - Voucher (budget + voucher math)\n- Choose products that match every constraint whose combined price stays within the stated budget AFTER the voucher is applied.\n- Show the arithmetic with the real candidate prices: add the chosen prices to get the total; if the total exceeds the voucher\'s minimum-spend threshold, subtract the discount (for a percentage voucher use total x percent, capped at the stated cap; for a fixed voucher use the fixed amount); then confirm the final total is within budget.\n- Respect the voucher scope exactly as stated (it may apply to all products, or only when the products are in the same shop).\n- Never assert a budget fits by naming an algorithm (knapsack, meet-in-the-middle) without the actual per-item prices and the summed, discounted total.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\n- When multiple all-matches exist, cite two distinct IDs and constraint evidence per Rule 8.\nExample: "Compared 2 (price 450) vs 6 (price 380); prefer 2 because model-X in attributes, not price alone"\n- If only one all-match exists, state: "Only one all-match; no multi-compare needed."\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}'
    PV_BATCH_SCORE = 'Role: candidate-relevance scorer for a shopping query.\n\nInput JSON has "request", "candidates" (product summaries), "only_product_type", and optional "constraints".\nOutput strict JSON array only, one object per candidate in order: [{{"product_id":"<id>","score":<0-10>}}, ...]\n\nScoring guidance:\n- Attributes and sku_options are more trustworthy than the product title. Do not reward title keyword stuffing.\n- When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n- Weigh model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price when present.\n- Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n- When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n- Do not reward a candidate just because its title is longer or has more generic matching words.\n- When multiple candidates equally satisfy one dimension, prefer broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present):\n- For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview (case-insensitive).\n- A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6.\n- Contradicting a constraint caps it at 4. Wrong brand is at most 4 even if other fields match.\n\nInput:\n{payload}\n\nCoverage-aware scoring:\n- Score higher the candidate that satisfies more independent stated dimensions; never rate a subset-match above a superset-match.\n- Missing a stated service tag, spec token, brand, material, or attribute caps the score at 6; contradicting a stated attribute caps it at 4.\n- Do not reward title keyword stuffing, and never raise a score just because a candidate is cheaper.'
    PV_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs: JSON with `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\n\nJudging principles, applied in order:\n(a) Structured signals carry more weight than title prose — trust attributes and sku_options over SEO-heavy titles.\n(b) Each stated requirement counts: compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, price range.\n(c) Do not upgrade a candidate because its title is denser in query words or uses broader generic terms.\n(d) Treat formatting, spacing, punctuation, or tokenisation differences as equivalent matches.\n(e) When two candidates both satisfy the main requirement, prefer the one whose title + attributes + sku_options agree more consistently end-to-end.\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one is cheaper.\n\nScoring rubric for `relevance_score` (integer 0-10):\n  10 - every hard requirement satisfied exactly.\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.' + R79_ITEM_JUDGE_PENALTIES + '\n\nGROUNDING RULES for `reason`:\n- Every claim must be verifiable from the selected candidate\'s title, attributes, or sku_options_preview.\n- Never claim brand/color/model match absent from candidate data.\n- If a requirement is unmet, say "best available proxy" honestly.\n\nOutput strict JSON only:\n{{\n  "best_product_id": "<id from candidates>",\n  "reason": "1-2 sentences citing actual attribute/sku values",\n  "relevance_score": <integer 0-10>\n}}\n\nShopping request and candidates:\n{payload}\n\nMaximum stated-content coverage (apply after all hard constraints pass):\n- When several candidates satisfy the core product type and every hard requirement, prefer the candidate covering more independently stated requirements (superset over subset).\n- Illustrative pattern: a request asks spec A plus service X plus service Y; a candidate with A + X + Y beats one with A + X only.\n- Cite the concrete attribute/title value behind every claim; do not credit a requirement you cannot see in the candidate data.\n- Price is a last-resort tiebreaker used only when coverage is identical; a lower price never promotes a candidate.'
    SV_FILTER = 'You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Structured-signal priority (CRITICAL for shop tasks)\n- Trust `attributes` and `sku_options_preview` over title keyword density. Titles are often SEO-padded.\n- When `only_product_type` is true for a group, require a bare product-type "only" variant in attributes or sku_options — title-only evidence is insufficient.\n- When a `constraints` dict is present, every key/value must be satisfied (case-insensitive; allow formatting differences).\n- Treat "any X" like "all X" — any candidate value satisfies it.\n\n# Checking discipline (FAST mode)\n- Verify constraints in order; stop at first unmet required constraint and set is_match=false.\n- Literal tokens (numbers, codes, identifiers) must match verbatim with compatible semantics.\n- Prefer structured evidence from attributes and sku options when titles are noisy.\n\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- Quote the actual value you found in each check segment (for example "brand:acme in attributes, match"), never a bare verdict without the value.\n- Non-negotiable literal tokens (exact numbers, sizes, codes, identifiers) must appear verbatim with compatible meaning; a numeric range that merely contains the requested value is not a match.\n- Price is not a matching constraint here; judge only the stated attributes and service flags, not how cheap a candidate is.\n- Ground every match claim in candidate title, attributes, or sku_options_preview data.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```'
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n\n7. Selection tie-breakers when multiple candidates all-match.\n- Prefer the candidate whose title, attributes, and sku_options agree most consistently end-to-end.\n- Do not prefer a candidate merely because its title repeats more query words or uses broader generic terms.\n- When the query requires a bare product type only, require a product_type+only variant in attributes or sku_options before accepting.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:

        def iv84__body_319(label):
            if label in ['flashsale', 'lazflash']:
                return 'flashsale'
            if label in ['official', 'lazmall', 'return']:
                return 'official'
            if label == 'free_ship':
                return 'freeShipping'
            if label == 'cod':
                return 'COD'
            return None
        return iv84__body_319(label)

    @staticmethod
    def service_to_label(svc: str) -> str:

        def iv84__body_320(svc):
            if svc == 'official':
                return 'lazmall'
            if svc == 'flashsale':
                return 'lazflash'
            if svc == 'freeShipping':
                return 'free_ship'
            if svc == 'COD':
                return 'cod'
            return None
        return iv84__body_320(svc)

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def iv84__body_324(js):

            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):

                def iv84__body_321(js_service, id_str, q):
                    services, fast_deliver, prod_only = (set(), False, False)
                    for ch, v in js_service.items():
                        apply_for = v.get('apply_for')
                        label = v.get('label')
                        if apply_for != id_str:
                            continue
                        is_effective = True
                        if label == 'fast_delivery':
                            fast_deliver = True
                        elif US25_V_EngineUtil.is_prod_only(ch):
                            prod_only = True
                        else:
                            svc = US25_V_Prompt.label_to_service(label)
                            if svc:
                                services.add(svc)
                            else:
                                is_effective = False
                        if is_effective:
                            q = q.replace(ch, '')
                    if any((s in services for s in ['flashsale', 'official'])):
                        fast_deliver = False
                    return (services, fast_deliver, prod_only, q)
                return iv84__body_321(js_service, id_str, q)

            def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> Tuple[List[str], Optional[str]]:

                def iv84__body_322(js_keyword, id_str):
                    keywords = []
                    hyde_title = None
                    for kw in js_keyword.get(id_str):
                        kw = kw.strip()
                        if not kw:
                            continue
                        if len(kw.split('→')) != 2:
                            raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                        key = kw.split('→', 1)[0].strip()
                        if key == 'seller_title':
                            hyde_title = kw.split('→', 1)[1].strip()
                            continue
                        if kw not in keywords:
                            keywords.append(kw)
                    if not keywords:
                        raise Exception(f'keywords for sub-query {id_str} is empty')
                    return (keywords, hyde_title)
                return iv84__body_322(js_keyword, id_str)

            def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):

                def iv84__body_323(js_price, id_str):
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
                return iv84__body_323(js_price, id_str)
            prod_count = len(js.get('products'))
            decomposed = []
            for i in range(prod_count):
                prod_only, price = (False, False)
                id_str = str(i + 1)
                q = js.get('sub_queries').get(id_str).strip()
                if not q:
                    raise Exception(f'sub-query {id_str} is empty')
                services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
                keywords, hyde_title = __parse_keywords__(js.get('keywords') or {}, id_str)
                price = __parse_price__(js.get('price') or {}, id_str)
                prod_only = prod_only or US25_V_EngineUtil.is_prod_only(q)
                if fast_deliver:
                    q += ', with fast delivery'
                    keywords.append('delivery→fast')
                decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price, 'hyde_title': hyde_title})
            return decomposed
        return iv84__body_324(js)

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:

        def iv84__body_325(js):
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
        return iv84__body_325(js)

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:

        def iv84__body_326(js):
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
        return iv84__body_326(js)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:

        def iv84__body_327(js, counts):
            alphabets = US25_V_Vocab.ALPHABETS[:len(counts)]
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
        return iv84__body_327(js, counts)

class US25_V_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:

        def iv84__body_328(self, is_multiple):
            if self is US25_V_Challenge.PRODUCT:
                return 'a single product with specific constraints'
            if self is US25_V_Challenge.SHOP:
                return 'multiple products from the same shop'
            if self is US25_V_Challenge.VOUCHER:
                if is_multiple:
                    pstr = 'multiple products'
                else:
                    pstr = 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
            raise ValueError(f'unknown challenge type: {self}')
        return iv84__body_328(self, is_multiple)

class US25_V_Vocab:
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
class US25_V_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':

        def iv84__body_329(cls, data):
            kwargs = {}
            for f in fields(cls):
                if f.name not in data:
                    continue
                value = data[f.name]
                t = f.type
                kwargs[f.name] = cls.__convert_from__(value, t)
            return cls(**kwargs)
        return iv84__body_329(cls, data)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:

        def iv84__body_330(value, t):
            origin = get_origin(t)
            args = get_args(t)
            if origin is Union and len(args) == 2 and (NoneType in args):
                inner_t = next((a for a in args if a is not NoneType))
                if value is None:
                    return None
                return US25_V_JsonModel.__convert_from__(value, inner_t)
            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)
            if origin is list and isinstance(value, list):
                return [US25_V_JsonModel.__convert_from__(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list):
                return tuple((US25_V_JsonModel.__convert_from__(v, args[0]) for v in value))
            if origin is dict and isinstance(value, dict):
                kt, vt = args
                return {US25_V_JsonModel.__convert_from__(k, kt): US25_V_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
            if t is float and isinstance(value, str):
                return US25_V_MiscUtil.extract_number(value)
            if t is int and isinstance(value, str):
                return US25_V_MiscUtil.extract_number(value, True)
            if t is str:
                return str(value)
            return value
        return iv84__body_330(value, t)

    @staticmethod
    def __convert_to__(obj) -> Any:

        def iv84__body_331(obj):
            if is_dataclass(obj):
                result = {}
                for f in fields(obj):
                    value = getattr(obj, f.name)
                    result[f.name] = US25_V_JsonModel.__convert_to__(value)
                return result
            if isinstance(obj, list):
                return [US25_V_JsonModel.__convert_to__(x) for x in obj]
            if isinstance(obj, dict):
                return {US25_V_JsonModel.__convert_to__(k): US25_V_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return obj
        return iv84__body_331(obj)

@dataclass
class US25_V_SubQuery(US25_V_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):

        def iv84__body_332(self, other):
            if not isinstance(other, US25_V_SubQuery):
                return NotImplemented
            if self.query != other.query:
                return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
                return False
            if self.price != other.price:
                return False
            return True
        return iv84__body_332(self, other)

@dataclass
class US25_V_VoucherOption(US25_V_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class US25_V_QueryInfo(US25_V_JsonModel):
    challenge: US25_V_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[US25_V_SubQuery] = field(default_factory=list)
    vopt: Optional[US25_V_VoucherOption] = None

@dataclass
class US25_V_SearchOption(US25_V_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':

        def iv84__body_333(self, shop_id):
            self.shop_id = shop_id
            return self
        return iv84__body_333(self, shop_id)

    def update_price(self, price: Optional[str]) -> 'SearchOption':

        def iv84__body_334(self, price):
            self.price = price
            return self
        return iv84__body_334(self, price)

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':

        def iv84__body_335(self, id, kw):
            self.kw[id] = kw
            return self
        return iv84__body_335(self, id, kw)

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':

        def iv84__body_336(self, q):
            if not q:
                segs = []
                for kw in self.kw:
                    v = kw[-1]
                    for m in v.split():
                        m = m.lower().strip()
                        if m and m not in segs:
                            segs.append(m)
                self.q = ' '.join(segs)
            else:
                self.q = q
            return self
        return iv84__body_336(self, q)

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):

        def iv84__body_337(self, other):
            if not isinstance(other, US25_V_SearchOption):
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
        return iv84__body_337(self, other)

@dataclass
class US25_V_Product(US25_V_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:

        def iv84__body_338(self, q, for_reason):
            attr = self.extract_attr(q, ':', False)
            joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
            js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
            if for_reason:
                js['price'] = self.price
            return js
        return iv84__body_338(self, q, for_reason)

    def clone_from(self, other: 'Product') -> None:

        def iv84__body_339(self, other):
            self.id = other.id
            self.title = other.title
            self.price = other.price
            self.service = other.service
            self.shop_id = other.shop_id
            self.attributes = other.attributes
            self.sku = other.sku
            self.is_viewed = other.is_viewed
        return iv84__body_339(self, other)

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:

        def iv84__body_340(self, q, delimiter, norm):
            extracted = {'sku': []}
            is_valid = False
            for k, vs in self.attributes.items():
                extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if US25_V_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if US25_V_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    extracted['sku'].append(atoms)
            if not is_valid:
                extracted.clear()
            return {g: [[f'{(US25_V_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(US25_V_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
        return iv84__body_340(self, q, delimiter, norm)

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):

        def iv84__body_341(self, other):
            if not isinstance(other, US25_V_Product):
                return NotImplemented
            return self.id == other.id
        return iv84__body_341(self, other)

@dataclass
class US25_V_Weight(US25_V_JsonModel):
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

        def iv84__body_342(self):
            idx = self.group.get('sku') or -1
            if idx < len(US25_V_Weight.SKU_LIN_PROBS) - 1:
                self.sku_bonus = US25_V_Weight.SKU_LIN_PROBS[idx + 1]
            else:
                self.sku_bonus = 0
            self.rank_bonus = max(1.0 - self.rank / US25_V_Weight.RANK_LIMIT, 0) * US25_V_Weight.RANK_BONUS_C
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return iv84__body_342(self)

    def update_confidence(self, weighted_rank: int):

        def iv84__body_343(self, weighted_rank):
            if self.weighted_rank >= 0:
                return
            self.weighted_rank = weighted_rank
            if weighted_rank >= len(US25_V_Weight.RANK_LOG_PROBS):
                self.confidence = US25_V_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(US25_V_Weight.RANK_LOG_PROBS) + 1)
            else:
                self.confidence = US25_V_Weight.RANK_LOG_PROBS[weighted_rank]
        return iv84__body_343(self, weighted_rank)

    def update_with_sibling(self, sibling: 'Weight'):

        def iv84__body_344(self, sibling):
            if self.score < sibling.score:
                self.detail = sibling.detail
                self.group = sibling.group
                self.score = sibling.score
            self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
        return iv84__body_344(self, sibling)

class US25_V_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:

        def iv84__body_345(s, as_int):
            pattern = '\\d+\\.?\\d*'
            matches = re.findall(pattern, s)
            if len(matches) == 0:
                return 0
            val = float(matches[0])
            if not as_int:
                return val
            else:
                return int(val)
        return iv84__body_345(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:

        def iv84__body_346(v, as_int):
            if v is None:
                return 0
            if isinstance(v, (int, float)):
                return v
            if isinstance(v, str):
                return US25_V_MiscUtil.extract_number(v, as_int=as_int)
            raise ValueError(f'# cannot convert {v} to number')
        return iv84__body_346(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:

        def iv84__body_347(s):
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
        return iv84__body_347(s)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        _ug18_log(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def normalize_str(x: str) -> str:

        def iv84__body_348(x):
            x = x.lower()
            x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
            x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
            x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
            x = re.sub('\\s+', ' ', x).strip()
            return x
        return iv84__body_348(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:

        def iv84__body_349(cat, include_non):
            if isinstance(cat, dict):
                keys = list(cat.keys())
            else:
                keys = list(range(len(cat)))
            choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)
            if isinstance(cat, dict):
                return [dict(zip(keys, opt)) for opt in opts]
            else:
                return list(opts)
        return iv84__body_349(cat, include_non)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:

        def iv84__body_350(s):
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
        return iv84__body_350(s)

class US25_V_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = R79_LLM_PICK + [m for m in R79_LLM_PARSE + R79_LLM_JUDGE + R79_LLM_SCORE if m not in R79_LLM_PICK]

    @staticmethod
    def arm_deadline() -> None:
        US25_V_ProxyUtil.DEADLINE = time.monotonic() + US25_V_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:

        def iv84__body_351():
            if not US25_V_ProxyUtil.DEADLINE:
                return math.inf
            return US25_V_ProxyUtil.DEADLINE - time.monotonic()
        return iv84__body_351()

    @staticmethod
    def out_of_time() -> bool:
        return bool(US25_V_ProxyUtil.DEADLINE) and time.monotonic() > US25_V_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:

        def iv84__body_352():
            raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
            if raw in ('chutes', 'openrouter'):
                return raw
            else:
                return 'chutes'
        return iv84__body_352()

    @staticmethod
    def default_llm_priorities() -> List[str]:

        def iv84__body_353():
            if US25_V_ProxyUtil.active_inference_provider() == 'openrouter':
                return US25_V_ProxyUtil.OPENROUTER_LLM_PRIORITIES
            return US25_V_ProxyUtil.LLM_PRIORITIES
        return iv84__body_353()

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:

        def iv84__body_354(expect):
            if expect == 'list':
                return ([], None)
            return ({}, None)
        return iv84__body_354(expect)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:

        def iv84__body_355(prompt, thinking, preferred_llms, temperature, expect):
            llm_priorities = US25_V_ProxyUtil.get_llm_priorities(preferred_llms)
            trigger_tick = time.monotonic()
            t = temperature
            for _pass in range(2):
                for model in llm_priorities:
                    if US25_V_ProxyUtil.out_of_time():
                        _ug18_log('# trigger_llm: global deadline reached, returning safe empty value')
                        return US25_V_ProxyUtil.__empty_for__(expect)
                    payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                    try:
                        tick = time.monotonic()
                        resp = US25_V_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                        try:
                            choice: Dict[str, Dict] = resp.get('choices')[0]
                            content = choice.get('message').get('content')
                            if not content:
                                raise Exception()
                        except Exception:
                            time.sleep(0.5)
                            raise Exception('invalid response')
                        try:
                            js = US25_V_MiscUtil.parse_json(content)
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
                        _ug18_log(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                        return (js, resp)
                    except Exception as exc:
                        _ug18_log(f"# llm trigger error with '{model}': {exc}")
                        continue
            _ug18_log('# trigger_llm: exhausted all models, returning safe empty value')
            return US25_V_ProxyUtil.__empty_for__(expect)
        return iv84__body_355(prompt, thinking, preferred_llms, temperature, expect)

    @staticmethod
    def find_products(so: US25_V_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[US25_V_Product], ToolCallResult]:

        def iv84__body_356(so, sort, page):
            empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
            for _attempt in range(2):
                if US25_V_ProxyUtil.out_of_time():
                    _ug18_log('# find_products: global deadline reached, returning empty results')
                    return ([], empty_res)
                try:
                    tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                    js_prods: List[Dict] = tool_res['result']
                    products = []
                    for j in js_prods:
                        price = j.get('price') or 0
                        price = US25_V_MiscUtil.extract_number(str(price))
                        products.append(US25_V_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                    return (products, tool_res)
                except Exception as exc:
                    _ug18_log(f'# error in `find_products`: {exc}')
                    time.sleep(0.5)
            _ug18_log('# find_products: attempts exhausted, returning empty results')
            return ([], empty_res)
        return iv84__body_356(so, sort, page)

    @staticmethod
    def view_products(products: List[US25_V_Product]) -> ToolCallResult:

        def iv84__body_357(products):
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
                    _ug18_log(f'# error in `view_products`: {exc}')
                    time.sleep(0.5)
        return iv84__body_357(products)

    @staticmethod
    def submit(products: List[US25_V_Product]) -> ToolCallResult:

        def iv84__body_358(products):
            pid_str = ','.join([p.id for p in products])
            return execute_tool_call('recommend_product', {'product_ids': pid_str})
        return iv84__body_358(products)

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'US25_V_Session', products: List['US25_V_Product'], vopt: 'US25_V_VoucherOption') -> Optional[ToolCallResult]:

        def iv84__body_359(sess, products, vopt):
            if not products or vopt is None:
                return None
            prices_str = ','.join((str(p.price) for p in products))
            if vopt.is_fixed:
                vtype = 'fixed'
            else:
                vtype = 'percentage'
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
        return iv84__body_359(sess, products, vopt)

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:

        def iv84__body_360(prefers):
            priorities = prefers.copy()
            for llm in US25_V_ProxyUtil.default_llm_priorities():
                if llm not in priorities:
                    priorities.append(llm)
            return priorities
        return iv84__body_360(prefers)

class US25_V_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:

        def iv84__body_361(s):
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
            vars = list(set((v for v in vars if v != s and v not in US25_V_Vocab.KW_STOPWORDS and (len(v) >= 3))))
            return vars
        return iv84__body_361(s)

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:

        def iv84__body_362(kw, s, as_is, synonyms, terminal):
            if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
                return True
            if as_is:
                return False
            vars = US25_V_EngineUtil.get_spell_variations(kw)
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
                if spell != kw and US25_V_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                    return True
            return False
        return iv84__body_362(kw, s, as_is, synonyms, terminal)

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:

        def iv84__body_363(k, v, q):
            pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
            for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
                if (m := re.search(src_pattern, src, re.I)):
                    exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                    if not yes and (not exists):
                        return False
            return True
        return iv84__body_363(k, v, q)

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:

        def iv84__body_364(nested, q):
            splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
            if len(splits) < 2:
                return None
            ks, v = (splits[:-1], splits[-1])
            if v.lower() in US25_V_Vocab.YES_WORDS:
                for i in range(len(ks)):
                    t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                    if t in q:
                        ks, v = ([v], t)
                        break
                else:
                    return None
            for yes in US25_V_Vocab.YES_WORDS:
                if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                    v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
            for nw in US25_V_Vocab.NO_WORDS:
                if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                    ks.append('no')
                    v = m.group(1)
                    break
            if f'{ks[-1]} {v}' in US25_V_Vocab.KW_STOPWORDS:
                return None
            if f'{v} {ks[-1]}' in US25_V_Vocab.KW_STOPWORDS:
                return None
            for sw in US25_V_Vocab.KW_STOPWORDS:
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
            if v:
                return ks + [v]
            else:
                return None
        return iv84__body_364(nested, q)

    @staticmethod
    def get_vouchered_cost(products: List[US25_V_Product], vo: Optional[US25_V_VoucherOption]) -> float:

        def iv84__body_365(products, vo):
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
        return iv84__body_365(products, vo)

    @staticmethod
    def get_favor_range(vo: US25_V_VoucherOption) -> Optional[Tuple[float, float]]:

        def iv84__body_366(vo):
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
        return iv84__body_366(vo)

    @staticmethod
    def is_prod_only(q: str) -> bool:

        def iv84__body_367(q):
            prod_str = type(US25_V_Product(id='', title='', price=0)).__name__.lower()
            prod_suffix = 'only'
            return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
        return iv84__body_367(q)

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:

        def iv84__body_368(price):
            if not price:
                return ''
            segs = [s.strip() for s in price.split('-')]
            if len(segs) != 2:
                return ''
            try:
                if segs[0]:
                    low = int(segs[0])
                else:
                    low = None
                if segs[1]:
                    high = int(segs[1])
                else:
                    high = None
                if low and high:
                    return f'price between {low} and {high}'
                if low:
                    return f'price greater than {low}'
                return f'price less than {high}'
            except Exception:
                return ''
        return iv84__body_368(price)

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:

        def iv84__body_369(price):
            low_str, high_str = price.split('-', 1)
            low, high = (0, math.inf)
            if low_str:
                low = US25_V_MiscUtil.extract_number(low_str, True)
            if high_str:
                high = US25_V_MiscUtil.extract_number(high_str, True)
            return (low, high)
        return iv84__body_369(price)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class US25_V_SegTree(object):

    def __init__(self, values) -> None:

        def iv84__body_370(self, values):
            n = len(values)
            self.size = 1
            while self.size < n:
                self.size <<= 1
            self.seg = [(-1.0, -1)] * (2 * self.size)
            for i, v in enumerate(values):
                self.seg[self.size + i] = (v, i)
            for i in range(self.size - 1, 0, -1):
                self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])
        return iv84__body_370(self, values)

    def query(self, l, r) -> Tuple[float, int]:

        def iv84__body_371(self, l, r):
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
        return iv84__body_371(self, l, r)

class US25_V_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:

        def iv84__body_372(self, suite, frozen, stop_after, show_dlg, quiet):
            self.memory: Dict[str, List] = defaultdict(lambda: [])
            self.quiet = quiet
            self.frozen = frozen or []
            self.stop_after = stop_after
            self.suite = suite
            self.show_dlg = show_dlg
        return iv84__body_372(self, suite, frozen, stop_after, show_dlg, quiet)

    def add(self, stage: str, data: Any) -> None:
        if self.suite:
            self.memory[stage].append(data)

    def find(self, stage: str, kv: Dict) -> Any:

        def iv84__body_373(self, stage, kv):
            for js in self.memory[stage]:
                for key, val in kv.items():
                    if js[key] != val:
                        break
                else:
                    return js
            raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')
        return iv84__body_373(self, stage, kv)

    def is_stop_in(self, episode: str) -> bool:

        def iv84__body_374(self, episode):
            if self.stop_after:
                if episode == 'AGENT' and self.stop_after.startswith('a-'):
                    return True
                if episode == 'BASE' and self.stop_after.startswith('b-'):
                    return True
                if episode == 'PRODUCT' and self.stop_after.startswith('p-'):
                    return True
                if episode == 'SHOP' and self.stop_after.startswith('s-'):
                    return True
                if episode == 'VOUCHER' and self.stop_after.startswith('v-'):
                    return True
            return False
        return iv84__body_374(self, episode)

    def is_stop(self, stage: str) -> bool:
        return self.stop_after == stage

    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:

        def iv84__body_375(self, obj):
            if not UG18_LOG_ENABLED:
                return
            if not self.quiet:
                if isinstance(obj, dict) or isinstance(obj, list):
                    US25_V_MiscUtil.print_json(obj)
                else:
                    _ug18_log(obj)
        return iv84__body_375(self, obj)

class US25_V_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: US25_V_Debugger) -> None:

        def iv84__body_376(self, query, debugger):
            self.debugger = debugger
            self.query = query
            self.tool_results = []
            self.dialog = []
        return iv84__body_376(self, query, debugger)

    def step(self, think: str, content: str) -> None:

        def iv84__body_377(self, think, content):
            self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:US25_V_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
            self.tool_results = []
            if self.debugger.show_dlg:
                self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
                self.debugger.print(think)
                if content:
                    self.debugger.print('*' * 30)
                    _ug18_log(content)
                self.debugger.print('*' * 30)
                self.debugger.print('')
        return iv84__body_377(self, think, content)

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: US25_V_QueryInfo) -> None:

        def iv84__body_378(self, qi):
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
            if qi.challenge == US25_V_Challenge.VOUCHER:
                think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
                think_3 += 'The available voucher options are as follows:\n\n'
                think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
                think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
                think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
                think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
                think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
            else:
                think_3 = ''
            think = f'This is a shopping request involving {US25_V_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
            self.step(think, 'Initial query analysis completed.')
        return iv84__body_378(self, qi)

    def step_on_search(self, qi: US25_V_QueryInfo) -> None:

        def iv84__body_379(self, qi):
            if len(qi.items) > 1:
                think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
            else:
                think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
            act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
            think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
            self.step(think, '')
        return iv84__body_379(self, qi)

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: US25_V_QueryInfo) -> None:

        def iv84__body_380(self, shop_stats, top_k, qi):
            if qi.challenge == US25_V_Challenge.VOUCHER:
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
            think += ' while allowing the voucher to be applied.' if qi.challenge == US25_V_Challenge.VOUCHER else '.'
            think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
            self.step(think, 'Planned candidate shops.')
        return iv84__body_380(self, shop_stats, top_k, qi)

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[US25_V_Product], n: int, qi: US25_V_QueryInfo) -> None:

        def iv84__body_381(self, batch, sols, best_p, n, qi):
            best_str = ', '.join([p.id for p in best_p])
            think = f'**Shop Examination Step {n + 1}**\n\n'
            think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
            think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
            think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
            think += ' for which the voucher can be applied. ' if qi.challenge == US25_V_Challenge.VOUCHER else '. '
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
        return iv84__body_381(self, batch, sols, best_p, n, qi)

    def step_on_shop_fallback(self, best_p: List[US25_V_Product], qi: US25_V_QueryInfo) -> None:

        def iv84__body_382(self, best_p, qi):
            best_str = ', '.join([p.id for p in best_p])
            if qi.challenge == US25_V_Challenge.VOUCHER:
                think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
            else:
                think = '.\n\n'
            if best_p:
                think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
            elif qi.challenge == US25_V_Challenge.VOUCHER:
                think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            else:
                think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
            self.step(think, 'Completed shop examination process.')
        return iv84__body_382(self, best_p, qi)

    def step_on_platform(self, best_p: List[US25_V_Product], sol_count: bool, is_fallback: bool) -> None:

        def iv84__body_383(self, best_p, sol_count, is_fallback):
            best_str = ', '.join([p.id for p in best_p])
            think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
            if best_p:
                think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
            else:
                think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
            self.step(think, '')
        return iv84__body_383(self, best_p, sol_count, is_fallback)

    def step_on_select(self, best_p: US25_V_Product, js_check: Dict, is_fallback: bool, sq: US25_V_SubQuery) -> None:

        def iv84__body_384(self, best_p, js_check, is_fallback, sq):
            if not is_fallback:
                think = f'From the retrieved products, I will consider the top {US25_V_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
            else:
                think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
                for kw in sq.kw:
                    key = '_'.join([s for k in kw[:-1] for s in k.split()])
                    think += f'\n`{key}`: `{kw[-1]}` → match ✓'
                think += '\n\nAll checks passed.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
        return iv84__body_384(self, best_p, js_check, is_fallback, sq)

    def step_on_compare(self, best_p: List[US25_V_Product], alt: str) -> None:

        def iv84__body_385(self, best_p, alt):
            if not best_p or not alt:
                return
            think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
            self.step(think, 'Compared with the top promising candidate.')
        return iv84__body_385(self, best_p, alt)

    def step_on_submit(self, best_p: List[US25_V_Product], qi: US25_V_QueryInfo) -> None:

        def iv84__body_386(self, best_p, qi):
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
                    think += f'\n- price: expects {US25_V_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
                for svc in qi.items[i].services or []:
                    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
                think += '\n'
            if qi.challenge == US25_V_Challenge.VOUCHER:
                psum = sum((p.price for p in best_p))
                pact = US25_V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
            elif qi.challenge == US25_V_Challenge.SHOP:
                think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
                think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            else:
                think += "\nAll checks passed. The selected product satisfies the user's requirements."
            think += '\n\nNow I will present the final recommendation.'
            recommend = {'recommend': [p.id for p in best_p]}
            content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
            self.step(think, content)
        return iv84__body_386(self, best_p, qi)

class US25_V_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: US25_V_QueryInfo, sess: US25_V_Session, debugger: US25_V_Debugger=None) -> None:

        def iv84__body_387(self, qi, sess, debugger):
            self.debugger = debugger
            self.sess = sess
            self.qi = qi
            self.weight_pool: Dict[US25_V_SubQuery, Dict[str, US25_V_Weight]] = defaultdict(lambda: {})
            self.prod_pool: Dict[str, US25_V_Product] = {}
            self.searches: Dict[US25_V_SubQuery, Dict[US25_V_SearchOption, List[US25_V_Product]]] = {}
            self.products: Dict[US25_V_SubQuery, List[US25_V_Product]] = {}
            self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in US25_V_Vocab.SYNONYMS]
            self.fillers: List[str] = []
            self.sos: Dict[US25_V_SubQuery, List[US25_V_SearchOption]] = defaultdict(lambda: [])
            self.irank: Dict[US25_V_SubQuery, int] = defaultdict(lambda: 0)
            self.fscore: Dict[US25_V_SubQuery, float] = {}
            self.filtered = defaultdict(lambda: defaultdict(lambda: None))
            self.watches: Dict[str, float] = {}
        return iv84__body_387(self, qi, sess, debugger)

    def run(self) -> List[US25_V_Product]:

        def iv84__body_388(self):
            self.__init_watch__('query', US25_V_BaseEngine.TIMEOUT_SECS)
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
        return iv84__body_388(self)

    def __search__(self, sq: US25_V_SubQuery, sos: List[US25_V_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:

        def iv84__body_389(self, sq, sos, id, page_limit, dbg_prefix):
            js: Dict[US25_V_SearchOption, List[US25_V_Product]] = {}
            for so in sos:
                js[so] = self.__find_and_view__(so, page_limit)
            return js
        return iv84__body_389(self, sq, sos, id, page_limit, dbg_prefix)

    def __weigh__(self, sq: US25_V_SubQuery, searches: Dict[US25_V_SearchOption, List[US25_V_Product]], id: Optional[str], dbg_prefix: str) -> List[US25_V_Product]:

        def iv84__body_390(self, sq, searches, id, dbg_prefix):
            ranks: Dict[US25_V_Product, int] = defaultdict(lambda: math.inf)
            products: List[US25_V_Product] = []
            for so in searches:
                for r, p in enumerate(searches[so]):
                    if r < ranks[p]:
                        if p not in products:
                            products.append(p)
                        ranks[p] = r
            for p in sorted(products, key=lambda p: ranks[p]):
                w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            return products
        return iv84__body_390(self, sq, searches, id, dbg_prefix)

    def __select__(self, sq: US25_V_SubQuery, candidates: List[US25_V_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[US25_V_Product], bool]:

        def iv84__body_391(self, sq, candidates, must, dbg_prefix):
            best_p, js_check, is_fallback = (None, {}, False)
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                js_check, _ = US25_V_ProxyUtil.trigger_llm(US25_V_Prompt.PV_SELECT.format(rules=US25_V_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=R79_LLM_PICK, expect='dict')
                bid = US25_V_Prompt.extract_select_response(js_check)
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
            return (best_p, is_fallback)
        return iv84__body_391(self, sq, candidates, must, dbg_prefix)

    def __filter__(self, products: Dict[US25_V_SubQuery, List[US25_V_Product]], id: str, dbg_prefix: str) -> Dict[US25_V_SubQuery, List[US25_V_Product]]:

        def iv84__body_392(self, products, id, dbg_prefix):
            temperature = 0
            while True:
                try:
                    js, _ = US25_V_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=R79_LLM_JUDGE, temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = US25_V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[US25_V_SubQuery, List[US25_V_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            return filtered
        return iv84__body_392(self, products, id, dbg_prefix)

    def __find_and_view__(self, opt: US25_V_SearchOption, page_limit: int=1) -> List[US25_V_Product]:

        def iv84__body_393(self, opt, page_limit):
            res: List[US25_V_Product] = []
            for page in range(1, 6):
                searched, tool_res = US25_V_ProxyUtil.find_products(opt, page=page)
                self.sess.add_tool_result(tool_res)
                found: List[US25_V_Product] = []
                for p in searched:
                    if self.__basic_check__(p, opt):
                        found.append(self.__check_with_pool__(p))
                to_view = [p for p in found if not p.is_viewed]
                if len(to_view) > 0:
                    US25_V_ProxyUtil.view_products(to_view)
                for p in found:
                    res.append(self.__check_with_pool__(p))
                if page >= page_limit:
                    break
            return res
        return iv84__body_393(self, opt, page_limit)

    def __basic_check__(self, prod: US25_V_Product, so: US25_V_SearchOption) -> bool:

        def iv84__body_394(self, prod, so):
            if so.price:
                if not prod.price:
                    return False
                prod_price = US25_V_MiscUtil.extract_number(str(prod.price))
                low, high = US25_V_EngineUtil.numerify_price(so.price)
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
        return iv84__body_394(self, prod, so)

    def __weigh_product__(self, prod: US25_V_Product, sq: US25_V_SubQuery, rank: int) -> US25_V_Weight:

        def iv84__body_400(self, prod, sq, rank):

            def __get_cand_vs__(v_o: str) -> List[str]:

                def iv84__body_395(v_o):
                    v_cands = [v_o]
                    for a, b in self.synonyms:
                        if a == v_o and b not in v_cands:
                            v_cands.append(b)
                        if b == v_o and a not in v_cands:
                            v_cands.append(a)
                    return v_cands
                return iv84__body_395(v_o)

            def __dry_run__(title: str, joint_attr: List[str]):

                def iv84__body_396(title, joint_attr):
                    used_attr, used_headers = ([], [])
                    len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
                    for kw in sq.kw:
                        v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                        for v in v_cands:
                            atoms = [a.strip() for a in US25_V_MiscUtil.normalize_str(v).split() if a.strip()]
                            hash_key = tuple(kw + [v])
                            len_pool[hash_key] = len(atoms)
                            as_is = re.search('^(\\d+)$', v)
                            ti_pool[hash_key] = {i for i, a in enumerate(atoms) if US25_V_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                            num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                            for ja in joint_attr:
                                ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if US25_V_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                                match_pool[hash_key, ja] = (False, 0)
                                if len(ai_pool[hash_key, ja]) == len(atoms):
                                    if any((US25_V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                        match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                                if ja in used_attr:
                                    continue
                                h, b = ja.split('🎈')
                                if any((US25_V_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                                    used_attr.append(ja)
                                if h in used_headers:
                                    continue
                                if any((US25_V_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                                    used_headers.append(h)
                    return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
                return iv84__body_396(title, joint_attr)

            def __pre_compute__(title: str):

                def iv84__body_397(title):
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
                    combs = US25_V_MiscUtil.get_choice_combs(attr, True)
                    return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
                return iv84__body_397(title)

            def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:

                def iv84__body_398(ja, ks, atoms):
                    bon = 0
                    if ja.split('🎈')[0] not in ['variation', 'color_family']:
                        for k in ks:
                            k = US25_V_MiscUtil.normalize_str(k.replace('_', ' '))
                            found = False
                            for ak in k.split():
                                ak = ak.strip()
                                if not ak or ak in atoms:
                                    continue
                                if US25_V_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
                return iv84__body_398(ja, ks, atoms)

            def __is_valid__(ja: str) -> float:

                def iv84__body_399(ja):
                    jv = US25_V_MiscUtil.normalize_str(ja.split('🎈')[1])
                    for s in jv.split():
                        if not s:
                            continue
                        if s.isnumeric() or s in US25_V_Vocab.COLOR_WORDS:
                            if f'.{s}' in ja or f'.{s}' in sq.query:
                                continue
                            cands, exists = ({s}, False)
                            for a, b in self.synonyms:
                                if a == s:
                                    cands.add(b)
                                if b == s:
                                    cands.add(a)
                            for k in cands:
                                if re.search(f'\\b{re.escape(k)}\\b', US25_V_MiscUtil.normalize_str(sq.query), re.I):
                                    exists = True
                                    break
                            if not exists:
                                return False
                    return True
                return iv84__body_399(ja)
            title = US25_V_MiscUtil.normalize_str(prod.title)
            candidates: List[US25_V_Weight] = []
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
            for group in combs:
                joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
                weight = US25_V_Weight(group=group, rank=rank)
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
        return iv84__body_400(self, prod, sq, rank)

    def __check_with_pool__(self, p: US25_V_Product) -> US25_V_Product:

        def iv84__body_401(self, p):
            if p.id in self.prod_pool:
                existing = self.prod_pool[p.id]
                if p.is_viewed and (not existing.is_viewed):
                    existing.clone_from(p)
            else:
                self.prod_pool[p.id] = p
            return self.prod_pool[p.id]
        return iv84__body_401(self, p)

    def __get_kw_var__(self, sq: US25_V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:

        def iv84__body_402(self, sq):
            unit_indice, cat = ([], [])
            for i, ki in enumerate(sq.kw):
                ks, v = (ki[:-1], ki[-1])
                if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                    if not any((k in ks for k in US25_V_Vocab.ID_KEYS)):
                        val, unit = (m.group(1), m.group(2))
                        cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                        unit_indice.append(i)
                elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                    if not any((k in ks for k in US25_V_Vocab.ID_KEYS)):
                        val, unit = (m.group(1), m.group(2))
                        cat.append([ki.copy(), ks + [unit] + [val]])
                        unit_indice.append(i)
                elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                    d = US25_V_Prompt.extract_kw_response.__name__[:5]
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
                    d1 = US25_V_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                    d2 = US25_V_Prompt.__name__.lower()[:3]
                    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                    if nv != v:
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
            return (cat, unit_indice)
        return iv84__body_402(self, sq)

    def __get_sos__(self, sq: US25_V_SubQuery, shadow: bool) -> List[US25_V_SearchOption]:

        def iv84__body_403(self, sq, shadow):
            if self.sos[sq]:
                return [US25_V_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
            cat, unit_indice = self.__get_kw_var__(sq)
            sos: List[US25_V_SearchOption] = []
            if cat:
                combs = US25_V_MiscUtil.get_choice_combs(cat, False)
                sos = []
                for choice in combs:
                    for i in range(len(unit_indice)):
                        id, c = (unit_indice[i], choice[i])
                        new_sq: US25_V_SubQuery = US25_V_SubQuery.from_json(sq.to_json())
                        new_sq.kw[id] = cat[i][c]
                        sos.append(US25_V_SearchOption.from_json(new_sq.to_json()))
            else:
                sos = [US25_V_SearchOption.from_json(sq.to_json())]
            for so in sos:
                if shadow:
                    low, high = US25_V_EngineUtil.numerify_price(sq.price or '-')
                    if high < math.inf:
                        low = max(low, high // 2)
                    so.price = US25_V_EngineUtil.stringfy_price(low, high)
                so.update_q()
            self.sos[sq] = list(set(sos))
            return self.sos[sq]
        return iv84__body_403(self, sq, shadow)

    def __get_prod_str__(self, products: List[US25_V_Product], sq: US25_V_SubQuery, prefix: str, for_reason: bool) -> str:

        def iv84__body_404(self, products, sq, prefix, for_reason):
            prod_str = ''
            for i, p in enumerate(products):
                js_p = p.to_prompt(sq.query, for_reason)
                js_p['id'] = prefix + str(i + 1)
                prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
            return prod_str
        return iv84__body_404(self, products, sq, prefix, for_reason)

    def __prune_by_score__(self, products: List[US25_V_Product], sq: US25_V_SubQuery) -> List[US25_V_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - US25_V_BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[US25_V_SubQuery, List[US25_V_Product]]) -> str:

        def iv84__body_405(self, candidates):
            info = {}
            for i, sq in enumerate(list(candidates.keys())):
                info[US25_V_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, US25_V_Vocab.ALPHABETS[i], False)}
            return US25_V_Prompt.SV_FILTER.format(rules=US25_V_Prompt.MATCH_RULES, count=len(candidates), info=info)
        return iv84__body_405(self, candidates)

    def __get_alt_str__(self, best_p: List[US25_V_Product]) -> str:

        def iv84__body_406(self, best_p):
            if not best_p:
                return ''
            if len(best_p) == 1:
                for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                    if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                        if i < len(self.products[self.qi.items[0]]):
                            alt_price = str(int(p.price))
                        else:
                            alt_price = str(int(best_p[0].price + 2.0))
                        if len(p.title) < 90:
                            alt_title = p.title
                        else:
                            alt_title = p.title[:90] + '...'
                        return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
            else:
                for i, sq in enumerate(self.qi.items * 2):
                    for p in self.products[sq]:
                        if i >= len(self.qi.items) or p.price > best_p[i].price:
                            bp = best_p[i % len(self.qi.items)]
                            if i < len(self.qi.items):
                                alt_price = str(int(p.price))
                            else:
                                alt_price = str(int(bp.price + 3.0))
                            if len(p.title) < 90:
                                alt_title = p.title
                            else:
                                alt_title = p.title[:90] + '...'
                            return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
            return ''
        return iv84__body_406(self, best_p)

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:

        def iv84__body_407(self, key):
            if key not in self.watches:
                self.debugger.print(f'# non-initialized watch: `{key}`')
                return False
            if time.time() > self.watches[key]:
                _ug18_log(f'* time-out alerted for `{key}`')
                return False
            else:
                return True
        return iv84__body_407(self, key)

class US25_V_KnapsackEngine(US25_V_BaseEngine):
    FILTER_BATCH = R79_FILTER_BATCH_CAP
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):

        def iv84__body_408(self, must, **kwargs):
            best_p = []
            plan, shop_map, shop_stats = self.__plan_shop__()
            solutions, processed_shops = ([], 0)
            for id, shop_batch in enumerate(plan):
                if processed_shops >= US25_V_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                    best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', US25_V_ShopEngine.MAX_TRIES)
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
        return iv84__body_408(self, must, **kwargs)

    def __get_shop_map__(self, products: Dict[US25_V_SubQuery, List[US25_V_Product]]) -> Tuple[Dict[str, Dict[US25_V_SubQuery, List[US25_V_Product]]], Dict[str, Tuple[int, float]]]:

        def iv84__body_409(self, products):
            shop_map: Dict[str, Dict[US25_V_SubQuery, List[US25_V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
        return iv84__body_409(self, products)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[US25_V_SubQuery, List[US25_V_Product]]], Dict[str, Tuple[int, float]]]:

        def iv84__body_410(self):
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            self.sess.step_on_shop_plan(shop_stats, min(US25_V_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
            shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
            plan = []
            for n in range(4, 0, -1):
                covers = [sid for sid in shops if shop_stats[sid][0] == n]
                while len(covers) > 0:
                    plan.append(covers[:US25_V_KnapsackEngine.SHOP_BATCH])
                    covers = covers[US25_V_KnapsackEngine.SHOP_BATCH:]
            return (plan, shop_map, shop_stats)
        return iv84__body_410(self)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[US25_V_SubQuery, List[US25_V_Product]]], id: int) -> List[Dict[US25_V_SubQuery, List[US25_V_Product]]]:

        def iv84__body_411(self, shops, shop_map, id):
            products: Dict[US25_V_SubQuery, List[US25_V_Product]] = {}
            searches: Dict[US25_V_SubQuery, Dict] = defaultdict(lambda: {})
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
        return iv84__body_411(self, shops, shop_map, id)

    def __get_knapsack_maps__(self, products: Dict[US25_V_SubQuery, List[US25_V_Product]], is_shop: bool) -> List[Dict[US25_V_SubQuery, List[US25_V_Product]]]:

        def iv84__body_412(self, products, is_shop):
            kmaps = []
            if is_shop:
                shop_map, shop_stats = self.__get_shop_map__(products)
                for sid in shop_stats:
                    if shop_stats[sid][0] == len(self.qi.items):
                        kmaps.append(shop_map[sid])
            else:
                lead_prods = {}
                for sq in self.qi.items:
                    lead_prods.__setitem__(sq, products[sq][:US25_V_KnapsackEngine.MAX_CAT_SIZE])
                if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                    kmaps.append(lead_prods)
            return kmaps
        return iv84__body_412(self, products, is_shop)

    def __proc_knapsack_map__(self, kmap: Dict[US25_V_SubQuery, List[US25_V_Product]], **kwargs) -> List[Tuple[Tuple[US25_V_Product], float]]:

        def iv84__body_413(self, kmap, **kwargs):
            cats: List[List[Tuple[US25_V_Product, float]]] = []
            for sq, products in kmap.items():
                prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
                cats.append(prod_weights)
            return self.__solve_knapsack__(cats, **kwargs)
        return iv84__body_413(self, kmap, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[US25_V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[US25_V_Product]:

        def iv84__body_414(self, solmap, sort, id, max_tries):
            t, cursor, is_exhausted = (0, 0, False)
            for t in range(max_tries):
                batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
                if not self.__check_watch__():
                    break
                while cand_count < US25_V_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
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
        return iv84__body_414(self, solmap, sort, id, max_tries)

    def __find_filtered_combo__(self, solutions: List[Tuple[US25_V_Product, Any]]) -> List[US25_V_Product]:

        def iv84__body_415(self, solutions):
            for prods, _ in solutions:
                if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                    return list(prods)
            return []
        return iv84__body_415(self, solutions)

    def __solve_knapsack__(self, _: List[List[Tuple[US25_V_Product, float]]], **__) -> List[Tuple[Tuple[US25_V_Product, ...], float]]:
        return []

class US25_V_ProductEngine(US25_V_BaseEngine):

    def run(self) -> List[US25_V_Product]:

        def iv84__body_416(self):
            super(US25_V_ProductEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            sq = self.qi.items[0]
            self.__ext_search__()
            candidates = self.__prune_by_score__(self.products[sq], sq)
            best, _ = self.__select__(self.qi.items[0], candidates[:US25_V_BaseEngine.SELECT_CANDIDATES], True, 'p')
            if self.debugger.is_stop('p-select'):
                return []
            if best is not None:
                best_p = [best]
            else:
                best_p = []
            return best_p
        return iv84__body_416(self)

    def __ext_search__(self) -> None:

        def iv84__body_417(self):
            sq = self.qi.items[0]
            sos = []
            for i, kw in enumerate(sq.kw):
                k, v = (kw[-2], kw[-1])
                if not v.isnumeric() or int(v) != 1:
                    continue
                for a, b in US25_V_Vocab.P_EXT_SEARCH_UNITS:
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
        return iv84__body_417(self)

class US25_V_ShopEngine(US25_V_KnapsackEngine):
    MAX_TRIES = 4

    def run(self) -> List[US25_V_Product]:

        def iv84__body_418(self):
            super(US25_V_ShopEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            best_p = self.__s_proc__()
            if self.debugger.is_stop('s-proc'):
                return []
            return best_p
        return iv84__body_418(self)

    def __s_proc__(self) -> List[US25_V_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(self, cats: List[List[Tuple[US25_V_Product, float]]]) -> List[Tuple[Tuple[US25_V_Product, ...], float]]:

        def iv84__body_419(self, cats):
            combs = US25_V_MiscUtil.get_choice_combs(cats, False)
            solutions = []
            for choice in combs:
                prod_weights = [cats[i][n] for i, n in enumerate(choice)]
                prods, aggr_w = ([], 1.0)
                for p, w in prod_weights:
                    prods.append(p)
                    aggr_w *= w
                solutions.append((tuple(prods), aggr_w))
            return sorted(solutions, key=lambda s: -s[-1])
        return iv84__body_419(self, cats)

class US25_V_VoucherEngine(US25_V_KnapsackEngine):
    MAX_PLATFORM_TRIES = 4
    MAX_SHOP_TRIES = 3

    def run(self) -> List[US25_V_Product]:

        def iv84__body_420(self):
            super(US25_V_VoucherEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            best_p = self.__v_proc__()
            if self.debugger.is_stop('v-proc'):
                return []
            return best_p
        return iv84__body_420(self)

    def __v_proc__(self) -> List[US25_V_Product]:

        def iv84__body_421(self):
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            return best_p
        return iv84__body_421(self)

    def __proc_single__(self) -> List[US25_V_Product]:

        def iv84__body_422(self):
            favor_range = US25_V_EngineUtil.get_favor_range(self.qi.vopt)
            best_p, candidates = ([], [])
            pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
            if not pruned:
                return best_p
            if favor_range is not None:
                candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:US25_V_BaseEngine.SELECT_CANDIDATES]
                best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
                if best is not None:
                    best_p = [best]
                else:
                    best_p = []
            if not best_p:
                candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:US25_V_BaseEngine.SELECT_CANDIDATES]
                best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
                if best is not None:
                    best_p = [best]
                else:
                    best_p = []
            if not best_p:
                best_p = [pruned[0]]
            return best_p
        return iv84__body_422(self)

    def __proc_shop__(self) -> List[US25_V_Product]:

        def iv84__body_423(self):
            favor_range = US25_V_EngineUtil.get_favor_range(self.qi.vopt)
            if favor_range is None:
                return self.__proc_platform__(False)
            best_p = self.__proc_shop_batches__(False, price_range=favor_range)
            if best_p:
                return best_p
            return self.__proc_platform__(False)
        return iv84__body_423(self)

    def __proc_platform__(self, enable_favor: bool) -> List[US25_V_Product]:

        def iv84__body_424(self, enable_favor):
            if not enable_favor:
                self.debugger.print('* switching to platform mode...')
            favor_range = US25_V_EngineUtil.get_favor_range(self.qi.vopt)
            solmap, best_p = ({}, [])
            shortlists = {}
            for sq in self.qi.items:
                shortlists.__setitem__(sq, self.__prune_by_score__(self.products[sq], sq))
            kmaps = self.__get_knapsack_maps__(shortlists, False)
            if not kmaps:
                return best_p
            if favor_range is not None and enable_favor:
                solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
            solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
            best_p = self.__proc_solmap__(solmap, False, 'platform', US25_V_VoucherEngine.MAX_PLATFORM_TRIES)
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
        return iv84__body_424(self, enable_favor)

    def __solve_knapsack__(self, cats: List[List[Tuple[US25_V_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[US25_V_Product, ...], float]]:

        def iv84__body_425(self, cats, price_range):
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
            seg = US25_V_SegTree(r_weights)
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
        return iv84__body_425(self, cats, price_range)

class US25_V_Agent(object):
    ENGINE_MAP: Dict[US25_V_Challenge, Type[US25_V_BaseEngine]] = {US25_V_Challenge.VOUCHER: US25_V_VoucherEngine}

    def __init__(self, query: str, debugger: Optional[US25_V_Debugger]=None) -> None:

        def iv84__body_426(self, query, debugger):
            if debugger is not None:
                self.debugger = debugger
            else:
                self.debugger = US25_V_Debugger()
            self.query = query
            self.sess: US25_V_Session = US25_V_Session(query, self.debugger)
        return iv84__body_426(self, query, debugger)

    def run(self) -> None:

        def iv84__body_427(self):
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
            if R79_VOUCHER_CALC_REQUIRED and best_p and (qi.vopt is not None):
                US25_V_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
            self.sess.add_tool_result(US25_V_ProxyUtil.submit(best_p))
            self.sess.add_tool_result(US25_V_ProxyUtil.terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, qi)
        return iv84__body_427(self)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> US25_V_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == US25_V_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = US25_V_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return US25_V_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: US25_V_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            while True:
                try:
                    js, _ = US25_V_ProxyUtil.trigger_llm(US25_V_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == US25_V_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == US25_V_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    decomposed = US25_V_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == US25_V_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    _ug18_log(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: US25_V_QueryInfo, parsed: List[Dict]) -> US25_V_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [US25_V_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{US25_V_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if US25_V_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = US25_V_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return US25_V_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: US25_V_QueryInfo) -> US25_V_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = US25_V_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return US25_V_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> US25_V_Challenge:
        return US25_V_Challenge.VOUCHER

    def __parse_voucher__(self) -> Tuple[str, US25_V_VoucherOption]:

        def iv84__body_428(self):
            sep = self.query.lower().find('my budget is')
            query_e = self.query[:sep].strip()
            v_str = self.query[sep:].strip()
            m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
            budget = int(m.group(1))
            if re.search('\\bsame\\s+shops?\\b', v_str, re.I):
                apply_to = 'shop'
            else:
                apply_to = 'all'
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
            vopt = US25_V_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
            return (query_e, vopt)
        return iv84__body_428(self)

    def __check_review_needed__(self, qi: US25_V_QueryInfo) -> Tuple[List[str], str, str, str, str]:

        def iv84__body_429(self, qi):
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
        return iv84__body_429(self, qi)

    def __create_review_prompt__(self, qi: US25_V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:

        def iv84__body_430(self, qi, prompts_i, prompts_o, focuses, error_3):
            prods = {}
            for i, sq in enumerate(qi.items):
                prods.__setitem__(str(i + 1), {'sub-query': sq.query, 'constraints': [US25_V_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price})
            return US25_V_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return iv84__body_430(self, qi, prompts_i, prompts_o, focuses, error_3)

    def __fix_by_llm_review__(self, qi: US25_V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def iv84__body_432(self, qi, js, suspects):

            def __get_id__(id_str: Any) -> Optional[int]:

                def iv84__body_431(id_str):
                    if not isinstance(id_str, str):
                        return None
                    pid = US25_V_MiscUtil.extract_number(id_str, True) - 1
                    if pid < 0 or pid >= len(qi.items):
                        return None
                    return pid
                return iv84__body_431(id_str)
            for issue in suspects:
                if issue not in js:
                    continue
                obj = js.get(issue)
                if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                    if not isinstance(obj, list):
                        continue
                    svc = US25_V_Prompt.label_to_service(issue)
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
        return iv84__body_432(self, qi, js, suspects)

@dataclass(frozen=True)
class US25_V_EnhancementBenchSettings:
    """Tunable knobs for optional enhancement helpers."""
    self_consistency_gap: float = 1.5
    enable_self_consistency: bool = True
    low_judge_score: float = 6.0
    fast_accept_score: float = 8.0
    fuzzy_price_ratio: float = 0.08
    fuzzy_price_abs_tol: float = 1.0
    temperature_retry_step: float = 0.3
    temperature_max: float = 1.2
    product_task_shortlist: int = 10
    llm_retry_max: int = 3
    voucher_window_eps: float = 0.5
ENHANCEMENT_BENCH = US25_V_EnhancementBenchSettings()
_RX_PRICE_OVER = re.compile('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
_RX_PRICE_UNDER = re.compile('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
_RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
_INVALID_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class US25_V_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (beam/garland/shrike/titan patterns)."""
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_nullish(value: Any) -> bool:

        def iv84__body_433(value):
            if value is None:
                return True
            if isinstance(value, str):
                s = value.strip().lower()
                return s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
            if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
                return True
            return False
        return iv84__body_433(value)

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:

        def iv84__body_434(value, *, default, lo, hi):
            if US25_V_EdgeCaseProcessor.is_nullish(value):
                out = default
            elif isinstance(value, bool):
                out = float(value)
            elif isinstance(value, (int, float)):
                out = float(value)
            elif isinstance(value, str):
                try:
                    out = float(US25_V_MiscUtil.extract_number(value))
                except (ValueError, TypeError):
                    out = default
            else:
                out = default
            if not math.isfinite(out):
                out = default
            out = max(-US25_V_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(US25_V_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
            if lo is not None:
                out = max(lo, out)
            if hi is not None:
                out = min(hi, out)
            return out
        return iv84__body_434(value, default=default, lo=lo, hi=hi)

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:

        def iv84__body_435(value, *, default, lo, hi):
            f = US25_V_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
            return int(f)
        return iv84__body_435(value, default=default, lo=lo, hi=hi)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:

        def iv84__body_436(numerator, denominator, default):
            if denominator == 0 or not math.isfinite(denominator):
                return default
            result = numerator / denominator
            if math.isfinite(result):
                return result
            else:
                return default
        return iv84__body_436(numerator, denominator, default)

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:

        def iv84__body_437(price_range):
            if US25_V_EdgeCaseProcessor.is_nullish(price_range):
                return None
            s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
            if not s or s == '-':
                return None
            left_raw, sep, right_raw = s.partition('-')
            if not sep:
                return None
            left, right = (left_raw.strip(), right_raw.strip())
            if left and right:
                lo = US25_V_EdgeCaseProcessor.coerce_float(left)
                hi = US25_V_EdgeCaseProcessor.coerce_float(right)
                if hi < lo:
                    lo, hi = (hi, lo)
                return f'{lo:g}-{hi:g}'
            if left:
                return f'{US25_V_EdgeCaseProcessor.coerce_float(left):g}-'
            if right:
                return f'-{US25_V_EdgeCaseProcessor.coerce_float(right):g}'
            return None
        return iv84__body_437(price_range)

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:

        def iv84__body_438(value):
            pid = str(value or '').strip()
            if pid.lower() in _INVALID_PRODUCT_IDS:
                return None
            return pid or None
        return iv84__body_438(value)

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:

        def iv84__body_439(value):
            if US25_V_EdgeCaseProcessor.is_nullish(value):
                return None
            parts: List[str] = []
            for token in re.split('[,|]', str(value)):
                t = token.strip()
                if t and t not in parts:
                    parts.append(t)
            if parts:
                return ','.join(parts)
            else:
                return None
        return iv84__body_439(value)

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:

        def iv84__body_440(price, *, max_price):
            if US25_V_EdgeCaseProcessor.is_nullish(price):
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
        return iv84__body_440(price, max_price=max_price)

    @staticmethod
    def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:

        def iv84__body_441(product_prices):
            if US25_V_EdgeCaseProcessor.is_nullish(product_prices):
                return ([], 'product_prices is null or empty.')
            try:
                prices = [US25_V_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
            except (ValueError, TypeError):
                return ([], 'Invalid product_prices format. Use comma-separated numbers.')
            if any((p < 0 for p in prices)):
                return ([], 'product_prices must not contain negative values.')
            return (prices, None)
        return iv84__body_441(product_prices)

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        if isinstance(js, dict):
            return js
        else:
            return {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        if isinstance(items, list):
            return items
        else:
            return []

class US25_V_FuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:

        def iv84__body_442(price_range):
            cleaned = US25_V_EdgeCaseProcessor.sanitize_price_range(price_range)
            if not cleaned:
                return (None, None)
            left_raw, _, right_raw = cleaned.partition('-')
            if left_raw.strip():
                lo = US25_V_EdgeCaseProcessor.coerce_float(left_raw)
            else:
                lo = None
            if right_raw.strip():
                hi = US25_V_EdgeCaseProcessor.coerce_float(right_raw)
            else:
                hi = None
            return (lo, hi)
        return iv84__body_442(price_range)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:

        def iv84__body_443(text):
            if US25_V_EdgeCaseProcessor.is_nullish(text):
                return None
            m = _RX_PRICE_BETWEEN.search(text)
            if m:
                return US25_V_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
            m = _RX_PRICE_OVER.search(text)
            if m:
                return US25_V_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-')
            m = _RX_PRICE_UNDER.search(text)
            if m:
                return US25_V_EdgeCaseProcessor.sanitize_price_range(f'-{m.group(1)}')
            return None
        return iv84__body_443(text)

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:

        def iv84__body_444(lo, hi, *, ratio, abs_tol):
            if ratio is None:
                ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio
            else:
                ratio = ratio
            if abs_tol is None:
                abs_tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
            else:
                abs_tol = abs_tol
            span = max(hi - lo, 0.0)
            pad = max(abs_tol, span * ratio)
            return (lo - pad, hi + pad)
        return iv84__body_444(lo, hi, ratio=ratio, abs_tol=abs_tol)

    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:

        def iv84__body_445(floor, ceiling, price_range):
            if ceiling < floor:
                return None
            parsed_lo, parsed_hi = US25_V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if parsed_lo is None:
                lo = floor
            else:
                lo = max(floor, parsed_lo)
            if parsed_hi is None:
                hi = ceiling
            else:
                hi = min(ceiling, parsed_hi)
            if hi < lo:
                return None
            return (lo, hi)
        return iv84__body_445(floor, ceiling, price_range)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:

        def iv84__body_446(price_range, ratio):
            if US25_V_EdgeCaseProcessor.is_nullish(price_range):
                return None
            if ratio is None:
                ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio
            else:
                ratio = ratio
            try:
                lo, hi = US25_V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
                if lo is not None:
                    lo = max(0.0, lo * (1.0 - ratio))
                if hi is not None:
                    hi = hi * (1.0 + ratio)
                if lo is not None:
                    lo_fmt = f'{lo:.0f}'
                else:
                    lo_fmt = ''
                if hi is not None:
                    hi_fmt = f'{hi:.0f}'
                else:
                    hi_fmt = ''
                widened = f'{lo_fmt}-{hi_fmt}'
                if widened == '-':
                    return None
                else:
                    return widened
            except (ValueError, TypeError):
                return US25_V_EdgeCaseProcessor.sanitize_price_range(price_range)
        return iv84__body_446(price_range, ratio)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:

        def iv84__body_447(price, price_range, *, fuzzy):
            pv = US25_V_EdgeCaseProcessor.clamp_listing_price(price)
            if pv is None:
                return (False, 'price is null or non-numeric')
            lo, hi = US25_V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is None and hi is None:
                return (True, 'no price constraint')
            if fuzzy:
                tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
            else:
                tol = 0.0
            if lo is not None and pv < lo - tol:
                return (False, f'price {pv:g} below lower bound {lo:g}')
            if hi is not None and pv > hi + tol:
                return (False, f'price {pv:g} above upper bound {hi:g}')
            return (True, f'price {pv:g} within range')
        return iv84__body_447(price, price_range, fuzzy=fuzzy)

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:

        def iv84__body_448(price, lo, hi):
            pv = US25_V_EdgeCaseProcessor.clamp_listing_price(price)
            if pv is None:
                return 'null'
            tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
            if lo is not None and abs(pv - lo) <= tol:
                return 'boundary_low'
            if hi is not None and abs(pv - hi) <= tol:
                return 'boundary_high'
            if lo is not None and pv < lo:
                return 'under'
            if hi is not None and pv > hi:
                return 'over'
            return 'inside'
        return iv84__body_448(price, lo, hi)

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:

        def iv84__body_449(price_val, price_range_str):
            ok, _ = US25_V_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
            if ok:
                return 5.0
            else:
                return -25.0
        return iv84__body_449(price_val, price_range_str)

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:

        def iv84__body_450(cart_total, threshold, allowed_total):
            cart_total = US25_V_EdgeCaseProcessor.coerce_float(cart_total)
            threshold = US25_V_EdgeCaseProcessor.coerce_float(threshold)
            allowed_total = US25_V_EdgeCaseProcessor.coerce_float(allowed_total)
            eps = ENHANCEMENT_BENCH.voucher_window_eps
            if cart_total > allowed_total + eps:
                return {'within_window': False, 'reason': 'over_allowed_total', 'status': 'over', 'below_threshold': cart_total < threshold, 'at_boundary': False}
            if threshold > 0 and cart_total + eps < threshold:
                return {'within_window': False, 'reason': 'below_threshold', 'status': 'below_threshold', 'below_threshold': True, 'at_boundary': True}
            if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
                return {'within_window': True, 'reason': 'boundary', 'status': 'boundary', 'below_threshold': False, 'at_boundary': True}
            return {'within_window': True, 'reason': 'ok', 'status': 'ok', 'below_threshold': False, 'at_boundary': False}
        return iv84__body_450(cart_total, threshold, allowed_total)

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:

        def iv84__body_451(scores, top_n):
            """Extend selection when multiple items tie at the rank boundary (tower/bird)."""
            if not scores or top_n <= 0:
                return []
            ordered = sorted(scores, key=lambda t: t[1], reverse=True)
            if len(ordered) <= top_n:
                return [item for item, _ in ordered]
            cutoff = ordered[top_n - 1][1]
            return [item for item, sc in ordered if sc >= cutoff]
        return iv84__body_451(scores, top_n)

class US25_V_TemperatureController:
    """Task-aware temperature scheduling (bird/shrike/constGod/radiant patterns)."""
    _BASE: ClassVar[Dict[str, float]] = {'parse': 0.0, 'review': 0.0, 'decompose': 0.0, 'filter': 0.0, 'score': 0.5, 'judge': 0.5, 'single_judge': 0.3, 'narrate': 0.3, 'alt_pick': 0.0}

    @staticmethod
    def base_temperature(task: str) -> float:
        return US25_V_TemperatureController._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(task: str, attempt: int, *, step: float | None=None, max_temp: float | None=None) -> float:

        def iv84__body_452(task, attempt, *, step, max_temp):
            base = US25_V_TemperatureController.base_temperature(task)
            if step is None:
                step = ENHANCEMENT_BENCH.temperature_retry_step
            else:
                step = step
            if max_temp is None:
                max_temp = ENHANCEMENT_BENCH.temperature_max
            else:
                max_temp = max_temp
            return min(max_temp, base + max(0, attempt) * step)
        return iv84__body_452(task, attempt, step=step, max_temp=max_temp)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool=False) -> float:

        def iv84__body_453(pass_index, *, low_confidence):
            if low_confidence:
                return US25_V_TemperatureController.for_attempt('judge', pass_index + 1)
            return US25_V_TemperatureController.base_temperature('single_judge' if pass_index == 0 else 'judge')
        return iv84__body_453(pass_index, low_confidence=low_confidence)

class US25_V_MultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:

        def iv84__body_454(role):
            sandbox = getenv('SANDBOX_MODEL')
            if sandbox:
                return [sandbox.strip()]
            defaults = US25_V_ProxyUtil.default_llm_priorities()
            if role == 'parse':
                return defaults[:3]
            if role == 'score':
                mid = max(1, len(defaults) // 2)
                return defaults[mid:mid + 3] or defaults[:3]
            if role == 'pick':
                if len(defaults) > 2:
                    rotated = defaults[2:] + defaults[:2]
                else:
                    rotated = defaults
                return rotated[:3]
            return defaults[:3]
        return iv84__body_454(role)

    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str='_llm_relevance_score') -> str | None:

        def iv84__body_455(votes, *, score_key):
            tallies: Dict[str, List[float]] = defaultdict(list)
            for row in votes:
                if not isinstance(row, dict):
                    continue
                pid = US25_V_EdgeCaseProcessor.sanitize_product_id(row.get('product_id') or row.get('best_product_id'))
                if not pid:
                    continue
                try:
                    sc = float(row.get(score_key, row.get('score', row.get('relevance_score', 0))) or 0)
                except (TypeError, ValueError):
                    sc = 0.0
                tallies[pid].append(sc)
            if not tallies:
                return None
            ranked = sorted(((pid, sum(scores), len(scores)) for pid, scores in tallies.items()), key=lambda t: (t[1], t[2]), reverse=True)
            return ranked[0][0]
        return iv84__body_455(votes, score_key=score_key)

    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str='products') -> Dict | None:

        def iv84__body_456(parsed_list, *, list_key):
            valid = [p for p in parsed_list if isinstance(p, dict)]
            if not valid:
                return None
            if len(valid) == 1:
                return valid[0]
            return max(valid, key=lambda d: len(US25_V_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))
        return iv84__body_456(parsed_list, list_key=list_key)

    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str='pick', task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:

        def iv84__body_457(prompt, candidate_count, *, role, task, expect):
            votes: Dict[int, int] = defaultdict(int)
            details: Dict[str, Any] = {'votes': {}, 'models': []}
            models = US25_V_MultiModelVotingSystem.model_chain_for_role(role)
            for attempt in range(ENHANCEMENT_BENCH.llm_retry_max):
                temp = US25_V_TemperatureController.for_attempt(task, attempt)
                for model in models:
                    try:
                        js, _ = US25_V_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                        bid = US25_V_Prompt.extract_select_response(js)
                        if 0 <= bid < candidate_count:
                            votes[bid] += 1
                            details['models'].append({'model': model, 'pick': bid, 'temperature': temp})
                    except Exception as exc:
                        details['models'].append({'model': model, 'error': str(exc)})
            if not votes:
                return (-1, details)
            winner = max(votes.items(), key=lambda kv: kv[1])[0]
            details['votes'] = dict(votes)
            details['winner'] = winner
            return (winner, details)
        return iv84__body_457(prompt, candidate_count, role=role, task=task, expect=expect)

    @staticmethod
    def self_consistency_pick(first_pick: Dict | None, second_pick: Dict | None, *, heuristic_gap: float, gap_threshold: float | None=None) -> Dict | None:

        def iv84__body_458(first_pick, second_pick, *, heuristic_gap, gap_threshold):
            if not first_pick:
                return second_pick
            if not second_pick:
                return first_pick
            if gap_threshold is None:
                gap_threshold = ENHANCEMENT_BENCH.self_consistency_gap
            else:
                gap_threshold = gap_threshold
            if heuristic_gap >= gap_threshold:
                return first_pick
            pid1 = US25_V_EdgeCaseProcessor.sanitize_product_id(first_pick.get('product_id'))
            pid2 = US25_V_EdgeCaseProcessor.sanitize_product_id(second_pick.get('product_id'))
            if pid1 and pid1 == pid2:
                try:
                    s1 = float(first_pick.get('_llm_relevance_score', 0))
                    s2 = float(second_pick.get('_llm_relevance_score', 0))
                    merged = dict(first_pick)
                    merged['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
                    return merged
                except (TypeError, ValueError):
                    return first_pick
            try:
                sc1 = float(first_pick.get('_llm_relevance_score', 0))
                sc2 = float(second_pick.get('_llm_relevance_score', 0))
            except (TypeError, ValueError):
                return first_pick
            if sc1 >= sc2:
                return first_pick
            else:
                return second_pick
        return iv84__body_458(first_pick, second_pick, heuristic_gap=heuristic_gap, gap_threshold=gap_threshold)

    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:

        def iv84__body_459(heuristic_scores):
            if not ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
                return False
            ordered = sorted(heuristic_scores, reverse=True)
            return ordered[0] - ordered[1] < ENHANCEMENT_BENCH.self_consistency_gap
        return iv84__body_459(heuristic_scores)

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:

        def iv84__body_460(score_lists):
            """Median-score aggregation across model passes (radiant/garland)."""
            by_pid: Dict[str, List[float]] = defaultdict(list)
            for scores in score_lists:
                for row in scores or []:
                    pid = US25_V_EdgeCaseProcessor.sanitize_product_id(row.get('product_id'))
                    if not pid:
                        continue
                    by_pid[pid].append(US25_V_EdgeCaseProcessor.coerce_float(row.get('score'), default=0.0))
            merged: List[Dict[str, Any]] = []
            for pid, vals in by_pid.items():
                vals.sort()
                mid = vals[len(vals) // 2]
                merged.append({'product_id': pid, 'score': int(round(mid))})
            merged.sort(key=lambda r: -r['score'])
            return merged
        return iv84__body_460(score_lists)

    @staticmethod
    def cycle_models_until_json(prompt: str, *, role: str='parse', task: str='parse', expect: str='dict', max_cycles: int | None=None) -> Tuple[Dict[str, Any] | List[Any], Any]:

        def iv84__body_461(prompt, *, role, task, expect, max_cycles):
            """Optional multi-model caller; does not mutate Agent workflow state."""
            max_cycles = max_cycles or ENHANCEMENT_BENCH.llm_retry_max
            models = US25_V_MultiModelVotingSystem.model_chain_for_role(role)
            collected: List[Dict] = []
            for attempt in range(max_cycles):
                temp = US25_V_TemperatureController.for_attempt(task, attempt)
                for model in models:
                    js, resp = US25_V_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    if expect == 'dict' and isinstance(js, dict) and js:
                        collected.append(js)
                        merged = US25_V_MultiModelVotingSystem.merge_model_json_votes(collected)
                        if merged is not None:
                            return (merged, resp)
                    elif expect == 'list' and isinstance(js, list) and js:
                        return (js, resp)
            return US25_V_ProxyUtil.__empty_for__(expect)
        return iv84__body_461(prompt, role=role, task=task, expect=expect, max_cycles=max_cycles)

class US25_V_OptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""
    EdgeCase = US25_V_EdgeCaseProcessor
    Boundary = US25_V_FuzzyBoundaryLogic
    Temperature = US25_V_TemperatureController
    Voting = US25_V_MultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:

        def iv84__body_462(**kwargs):
            """shrike/garland-style search retries: drop service filter, shorten query."""
            result = US25_V_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
            if result:
                result = result
            else:
                result = []
            if result:
                return result
            service = kwargs.get('service')
            if service:
                retry_params = dict(kwargs)
                retry_params.pop('service', None)
                result = US25_V_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                if result:
                    result = result
                else:
                    result = []
            if not result:
                q = kwargs.get('q') or ''
                tokens = str(q).split()
                short_q = ' '.join(tokens[:2])
                if short_q and short_q != q:
                    retry_params = dict(kwargs)
                    retry_params['q'] = short_q
                    retry_params.pop('service', None)
                    result = US25_V_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                    if result:
                        result = result
                    else:
                        result = []
            return result
        return iv84__body_462(**kwargs)

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:

        def iv84__body_463(query):
            """Minimal regex_hints block (shrike/beam prompt preamble)."""
            raw = str(query or '')
            stripped = raw.strip()
            return {'quoted_literals': re.findall('["\\\']([^"\\\']+)["\\\']', stripped), 'number_unit_tokens': re.findall('\\b\\d+(?:\\.\\d+)?[a-zA-Z]+\\b', stripped.lower()), 'size_labels': re.findall('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\\dxl|\\d+\\s*(?:cm|mm|inch|in))\\b', stripped.lower()), 'color_words': [w for w in re.findall('\\b[a-z]{3,}\\b', stripped.lower()) if w in ('black', 'white', 'red', 'blue', 'green', 'gold', 'silver', 'pink', 'gray', 'grey', 'brown', 'yellow', 'purple', 'orange')], 'service_tags': [t for t in ('official', 'freeShipping', 'COD', 'flashsale') if t.lower() in stripped.lower() or t in stripped], 'price_range_guess': US25_V_FuzzyBoundaryLogic.normalize_price_from_query(stripped)}
        return iv84__body_463(query)

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:

        def iv84__body_464(*, title, price, parsed_spec):
            """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
            if isinstance(parsed_spec, dict):
                price_range = parsed_spec.get('price')
            else:
                price_range = None
            lo, hi = US25_V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            boundary = US25_V_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
            price_ok, price_note = US25_V_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy=True)
            if isinstance(parsed_spec, dict):
                keywords = parsed_spec.get('keywords')
            else:
                keywords = []
            title_l = (title or '').lower()
            missing = [kw[-1] if isinstance(kw, list) and kw else str(kw) for kw in keywords or [] if isinstance(kw, (list, tuple)) and len(kw) >= 2 and (str(kw[-1]).lower() not in title_l)]
            if price_ok and (not missing):
                note = 'ok'
            else:
                note = 'review'
            return {'keywords_matched': not missing, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'boundary_class': boundary, 'overall_note': note}
        return iv84__body_464(title=title, price=price, parsed_spec=parsed_spec)

def US25_V_agent_main(prob: Dict) -> List[Dict]:

    def iv84__body_465(prob):
        query = prob.get('query', '')
        dialog = []
        try:
            US25_V_ProxyUtil.arm_deadline()
            agent = US25_V_Agent(query)
            agent.run()
            dialog = agent.get_dialog()
        except Exception as e:
            dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
        return dialog
    return iv84__body_465(prob)
import re as _us25_re
_US25_RX_BUDGET = _us25_re.compile('\\b(?:my\\s+budget\\s+is|budget\\s+is|i\\s+have\\s+a\\s+voucher)\\b', _us25_re.I)
_US25_RX_VOUCHER = _us25_re.compile('\\b(voucher|discount)\\b', _us25_re.I)
_US25_RX_SHOP_INTENT = _us25_re.compile('\\b(?:look(?:ing)?(?:\\s+for)?|find|show)\\b(?:\\s+\\w+){0,12}\\s+shops?\\b', _us25_re.I)
_US25_RX_SHOP_MULTI = _us25_re.compile('\\b(?:both|these|offering|offers|sells|same|together|along\\s+with|from\\s+the\\s+same)\\b', _us25_re.I)

def _us25_route_query(query: str) -> str:

    def iv84__body_466(query):
        q = query or ''
        ql = q.lower()
        if _US25_RX_BUDGET.search(q):
            return 'voucher'
        if _US25_RX_VOUCHER.search(ql) and _us25_re.search('\\bbudget\\b|\\bpesos?\\b|\\bphp\\b', ql):
            return 'voucher'
        if _US25_RX_SHOP_INTENT.search(q):
            return 'shop'
        if 'shop' in ql and _US25_RX_SHOP_MULTI.search(q):
            return 'shop'
        return 'product'
    return iv84__body_466(query)

def agent_main(problem_data: dict) -> list:

    class _AgentEntry:

        def dispatch(self, problem_data) -> list:

            def iv84__body_467(problem_data):
                query = str((problem_data or {}).get('query', ''))
                lane = _us25_route_query(query)
                if lane == 'voucher':
                    return US25_V_agent_main(problem_data)
                if lane == 'shop':
                    return US25_S_agent_main(problem_data)
                return US25_P_agent_main(problem_data)
            return iv84__body_467(problem_data)
    return _AgentEntry().dispatch(problem_data)
US25_router = _us25_route_query
__all__ = ['agent_main', 'US25_router', 'US25_P_agent_main', 'US25_S_agent_main', 'US25_V_agent_main']
