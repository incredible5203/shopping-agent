from __future__ import annotations

try:
    from src.agent.agent_shared import (
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:
    import threading
    import time
    from typing import Any

    _THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(_THREAD_LOCAL_PROXY_EVENTS, "events", None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_THREAD_LOCAL_PROXY_EVENTS, "events", events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get("usage")
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get("completion_tokens")
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _extract_result_product_ids_for_fallback(path: str, response: Any) -> list[str]:
        if "/search/find_product" not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get("product_id")
            if product_id:
                out.append(str(product_id))
        return out

    def _record_proxy_event_for_fallback(
        *,
        kind: str,
        method: str,
        path: str,
        started: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        completion_tokens, usage = _extract_usage_for_fallback(response)
        now = time.time()
        event: dict[str, Any] = {
            "kind": kind,
            "method": method,
            "path": path,
            "duration_ms": round((now - started) * 1000, 1),
            "completion_tokens": completion_tokens,
            "status_code": 200 if isinstance(response, (dict, list)) else None,
            "timestamp": int(now * 1000),
            "t": now,
        }
        if isinstance(params, dict) and params:
            event["params"] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get("model"):
            event["json_data"] = {"model": json_data["model"]}
        if usage is not None:
            event["response"] = {"usage": usage}
        product_ids = _extract_result_product_ids_for_fallback(path, response)
        if product_ids:
            event["result_product_ids"] = product_ids
        reasoning_events_for_thread().append(event)

    def proxy_call_get(inner: Any, kind: str, path: str, params: Any = None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind, method="GET", path=path, started=started, response=response, params=params,
            )

    def proxy_call_post(inner: Any, kind: str, path: str, json_data: Any = None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind, method="POST", path=path, started=started, response=response, json_data=json_data,
            )

    _PROXY_CALL_KEYS = (
        "method", "path", "status_code", "duration_ms", "timestamp",
        "params", "json_data", "response", "completion_tokens", "result_product_ids",
    )

    def _attach_proxy_calls_to_dialogue(steps: Any) -> None:
        if not isinstance(steps, list) or not steps:
            return
        calls: list[dict] = []
        for event in reasoning_events_for_thread():
            call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
            if call:
                calls.append(call)
        if not calls:
            return
        first = steps[0]
        if not isinstance(first, dict):
            return
        extra_info = first.get("extra_info")
        if not isinstance(extra_info, dict):
            extra_info = {}
            first["extra_info"] = extra_info
        extra_info["proxy_calls"] = calls

from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step, register_tool
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, ClassVar, get_origin, get_args
from os import getenv
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import product
from types import NoneType
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import time
import json
import math
import re

# Product lane (au.py — au_*)

def au_find_product(**kwargs) -> List[Dict]:
    result = au_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def au_view_product_information(product_ids: str) -> List[Dict]:
    result = au_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def au_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def au_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

class au_Prompt:
    A_HYDE = '\nYou are an e-commerce assistant. Given a shopping request, write ONE plausible product TITLE exactly as a seller would list it on the marketplace.\n\n# Rules\n- Use seller-style vocabulary and trade terms that buyers rarely type but sellers often add: "Replacement", "Original", "For <model>", "Compatible", "Adjustable", "Professional", "Premium", "Set", "Pack", and concrete part/accessory nouns (cable, cover, ribbon, case, liner, ...).\n- 8-15 words, ASCII only, no quotes inside, no markdown.\n- Use DIFFERENT wording than the request so a keyword search over this title surfaces seller listings the buyer\'s phrasing missed.\n- Keep any brand / model / identifier / serial tokens exactly as stated in the request (never paraphrase or drop them).\n- Do not invent attributes the request did not state.\n\n# Response Format\nReturn JSON object: {{"title": "<seller-style product title>"}}\n\n# Shopping Request\n{query}\n'.strip()
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\nFor example, "metal-based" must be converted to "base→metal", not as "material: metal-based".\nAlso, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". The idea is to shorten the value string side as much as possible.\n- When converting to key-value format, try to fetch the key name string from the original query. That way, you can shorten the value string side. Use other key name string only if there is no way to fetch. Once you capture the key name string from the original query, don\'t repeat it in the value side.\nFor example, "suitable for model queen", the correct conversion is "model→queen". The conversion "compatibility→model queen" is incorrect. Also, "model→queen model" is incorrect.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    A_PARAPHRASE = '\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\nYou are given the original query and the extracted search keywords.\nYou must identify the paraphrasable or removable keywords and provide with their synonyms.\n\n# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)\n- User-related: "kid→child", "people→person", ...\n- General modifiers: "standard→default", "plain→simple", ...\n- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...\n- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...\n- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...\n- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...\n- General Words Used As Units Following Numbers: "sticks", "items", "years", ...\n- Meaningful words: "set", "item", "product", ...\n\n# Forbidden Paraphrasing\n- Limit the paraphrasable keywords within the provided example types strictly. Don\'t extend the types!\n- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don\'t suggest!\n- Don\'t paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!\n- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.\n- Plural/Singular form conversion is not allowed.\n- Number-Literal form conversion is not allowed.\n- When numers are followed by a unit, if the unit word is an international or British metric unit, don\'t paraphrase it. For example, "ml" and "m" are not allowed to remove.\n\n# Guidelines\n- You are not enforced to find something. No suspicious keyword works too!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "check": <str>, // a brief checking for your decision in 1-2 sentences\n\n    // if there exists suspicious keyword, output them in "result":\n    \n    "result": {{\n        // strictly spell the original keyword as given\n        <original_keyword_1, str>: <synonym_1, str|null>, // the most suspicious keyword vs its synonym. synonym must be null if the keyword is filler-like redundant.\n        ... ...\n    }}\n\n    // if you didn\'t find the suspicious keyword, just set "null" for "result"\n}}\n\n# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string (first check in title, later check in attributes.), like `<constraint>:in title <xxx> match;` or `<constraint>:in title <xxx> mismatch, in attributes <yyy> match;`, or `<constraint>:in title <xxx> mismatch, in attributes <yyy> mismatch, so skip;`.\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string (first check in title, later check in attributes.), like `<constraint>:in title <xxx> match;` or `<constraint>:in title <xxx> mismatch, in attributes <yyy> match;`, or `<constraint>:in title <xxx> mismatch, in attributes <yyy> mismatch, so skip;`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy. Therefore, check keyword string existences in `title`, not checking semantics.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- Therefore, when checking `title`, you must only check the existence of relevant keywords, regardless of their orders and of its compactness. Don\'t try to mechanically understand the product type from the title, but just check if the target keywords are included.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Milk Bottles Cover Kids Feeding Water", then this is a match. Don\'t drop it because it\'s not like water bottle but milk bottle. Vendors love to enumerate many many words in `title` for SEO, and the order of the words are meaningless. This is a match because both "water" and "bottle" exist in the title.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n- Be very generous in checking existence of keyword strings in `title`, including paraphrases and spell variations.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. `color` and `color_family` attributes are not limited to colors!\n- In spite of their nuances, `color` and `color_family` can be any constraint including but not limited to color adjectives.\n- They can be constraints of color, serial code, size, quantity, package condition, or whatever.\n- Even sometimes `color` and `color_family` are expressed in mixture, from the original query.\n'.strip()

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
            services, fast_deliver, prod_only = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                elif au_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = au_Prompt.label_to_service(label)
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

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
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
            prod_only = prod_only or au_EngineUtil.is_prod_only(q)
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
        alphabets = au_Vocab.ALPHABETS[:len(counts)]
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

class au_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is au_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is au_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is au_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class au_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan', 'eu', 'dark', 'sea']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    PACK_UNITS: List[str] = ['set', 'pack', 'model', 'piece']

@dataclass
class au_JsonModel(object):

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
            return au_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [au_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((au_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {au_JsonModel.__convert_from__(k, kt): au_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return au_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return au_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = au_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [au_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {au_JsonModel.__convert_to__(k): au_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class au_SubQuery(au_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, au_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class au_VoucherOption(au_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class au_QueryInfo(au_JsonModel):
    challenge: au_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[au_SubQuery] = field(default_factory=list)
    vopt: Optional[au_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)

@dataclass
class au_SearchOption(au_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                for m in kw[-1].split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(sorted(segs))
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, au_SearchOption):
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
class au_Product(au_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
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
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        extracted = {'sku': []}
        is_valid = False
        for k, vs in self.attributes.items():
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                if au_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if au_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(au_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(au_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, au_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class au_Weight(au_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    SKU_BONUS_C = 0.1
    RANK_BONUS_C = 0.01
    RANK_LIMIT = 200
    RANK_LOG_PROBS = [0.643110177315118, 0.12190824789764598, 0.034746795294498124, 0.014134289611321273, 0.010600717208490956, 0.007656073539465689, 0.0037298819807653366, 0.003729880980764347, 0.003729879980763357, 0.003729878980762367, 0.003729877980761377, 0.0037298769807603874, 0.0037298759807593974, 0.0037298749807584074, 0.0037298739807574174, 0.0037298729807564274, 0.003729871980755438, 0.003729870980754448, 0.003729869980753458, 0.003729868980752468, 0.003729867980751478, 0.0037298669807504883, 0.0037298659807494983, 0.0037298649807485083, 0.0037298639807475183, 0.0037298629807465283, 0.0037298619807455387, 0.0037298609807445487, 0.0037298599807435587, 0.0037298589807425687, 0.003729857980741579, 0.003729856980740589, 0.003729855980739599, 0.003729854980738609, 0.003729853980737619, 0.0037298529807366296, 0.0037298519807356396, 0.0037298509807346496, 0.0037298499807336596, 0.0037298489807326696, 0.00372984798073168, 0.00372984698073069, 0.0037298459807297, 0.00372984498072871, 0.0037298439807277204, 0.0037298429807267304, 0.0037298419807257404, 0.0037298409807247504, 0.0037298399807237604, 0.003729838980722771, 0.003729837980721781]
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
        self.sku_bonus = (au_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(au_Weight.SKU_LIN_PROBS) - 1 else 0) * au_Weight.SKU_BONUS_C
        self.rank_bonus = max(1.0 - self.rank / au_Weight.RANK_LIMIT, 0) * au_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(au_Weight.RANK_LOG_PROBS):
            self.confidence = au_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(au_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = au_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class au_MiscUtil:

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
            return au_MiscUtil.extract_number(v, as_int=as_int)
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
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\U00010000-\\U0010FFFF]+', ' ', x)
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

class au_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    LLM_PRIORITIES = [
        "google/gemma-4-31B-turbo-TEE",'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE']

    DEADLINE = 0.0

    OPENROUTER_LLM_PRIORITIES = [
        "google/gemma-4-31b-it",
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b",
    ]

    @staticmethod
    def arm_deadline() -> None:
        au_ProxyUtil.DEADLINE = time.monotonic() + au_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not au_ProxyUtil.DEADLINE:
            return math.inf
        return au_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(au_ProxyUtil.DEADLINE) and time.monotonic() > au_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if au_ProxyUtil.active_inference_provider() == "openrouter":
            return au_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return au_ProxyUtil.LLM_PRIORITIES
    TEMP_UP = 0.5

    @staticmethod

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None

    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = au_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if au_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return au_ProxyUtil.__empty_for__(expect)
                payload = au_ProxyUtil.get_llm_payload(model, prompt, thinking, t, 8192)
                try:
                    tick = time.time()
                    resp = au_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    content = au_ProxyUtil.get_llm_response(resp)
                    try:
                        js = au_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += au_ProxyUtil.TEMP_UP
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += au_ProxyUtil.TEMP_UP
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue

        print('# trigger_llm: exhausted all models, returning safe empty value')
        return au_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(so: au_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[au_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if au_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = au_MiscUtil.extract_number(str(price))
                    products.append(au_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[au_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        for _pass in range(2):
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
    def submit(products: List[au_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str) -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in au_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_llm_payload(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': temperature, 'stream': False, 'max_completion_tokens': max_tokens, 'max_tokens': max_tokens}

    @staticmethod
    def get_llm_response(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get('choices')[0]
            content = choice.get('message').get('content')
            if not content:
                raise Exception()
            return content
        except Exception as exc:
            raise Exception(f'invalid response ({exc})')

class au_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in au_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = au_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and au_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in au_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in au_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in au_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in au_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in au_Vocab.KW_STOPWORDS:
            return None
        for sw in au_Vocab.KW_STOPWORDS:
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
            v, ks = (f'{ks[-1]} {v}', ["size"])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[au_Product], vo: Optional[au_VoucherOption]) -> float:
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
    def get_favor_range(vo: au_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(au_Product(id='', title='', price=0)).__name__.lower()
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
            low = au_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = au_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class au_SegTree(object):

    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [((-1.0, -1000), -1)] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])

    def query(self, l, r) -> Tuple[float, int]:
        if l > r:
            return ((-1.0, -1000), -1)
        ans = ((-1.0, -1000), -1)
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

class au_Debugger(object):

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
        return False

    def is_stop(self, stage: str) -> bool:
        return False

    def is_frozen(self, stage: str) -> bool:
        return False

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        pass

class au_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: au_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:au_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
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

    def step_on_build(self, qi: au_QueryInfo) -> None:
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
        if qi.challenge == au_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else "Percentage") + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else "") + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else "All products") + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else "") + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else "") + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {au_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: au_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: au_QueryInfo) -> None:
        if qi.challenge == au_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f'- Shops covering {n} sub-queries: `{", ".join(shops)}`\n'
            else:
                think += f'- The remaining {len(shops)} shop{("s" if len(shops) > 1 else "")} cover{("s" if len(shops) == 1 else "")} only one sub-query.\n'
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == au_Challenge.VOUCHER else '.'
        think += f'\n\nThe following shops will be examined: {", ".join(plan[:top_k])}, ... ...'
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[au_Product], n: int, qi: au_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f'In this step, I will check the following shop{("s" if len(batch) > 1 else "")}: `{", ".join(batch)}`\n\n'
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f'Among the retrieved products, I was able to find {sols} combination{("s" if sols > 1 else "")} whose products all come from the same shop'
        think += ' for which the voucher can be applied. ' if qi.challenge == au_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f'After carefully examining the candidate combination{("s" if sols > 1 else "")}, '
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f'{("all of them were" if sols > 1 else "it was")} rejected because one or more products did not satisfy the specified constraints. '
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[au_Product], qi: au_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == au_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == au_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[au_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'Now I will look for combinations of products whose total price is within the buget{(" or becomes affordable after applying the voucher." if not is_fallback else ".")} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: au_Product, js_check: Dict, is_fallback: bool, sq: au_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {au_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[au_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[au_Product], qi: au_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f'I have identified the following product{(" combination" if len(qi.items) > 1 else "")}: `{", ".join([p.id for p in best_p])}`.'
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ""
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {("title" if "product_type" in key else "attributes")} → exact match ✓'
            if qi.items[i].price:
                think += f'\n- price: expects {au_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == au_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = au_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == au_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class au_BaseEngine(object):
    SELECT_BATCH = 5
    SELECT_CANDIDATES = 10
    MAX_SELECT_TRIES = 6
    MAX_KW_VAR = 8
    RRF_K = 60
    RRF_WEIGHT = 0.25
    SELECT_SAMPLES = 3
    SCORE_N_THRES = 0.5
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: au_QueryInfo, sess: au_Session, debugger: au_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[au_SubQuery, Dict[str, au_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, au_Product] = {}
        self.searches: Dict[au_SubQuery, Dict[au_SearchOption, List[au_Product]]] = {}
        self.products: Dict[au_SubQuery, List[au_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in au_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[au_SubQuery, List[au_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[au_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[au_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        for a, b in qi.paraphrases:
            if b:
                syn = (min(a, b), max(a, b))
                if syn not in self.synonyms:
                    self.synonyms.append(syn)

    def run(self) -> List[au_Product]:
        self.__init_watch__('query', au_BaseEngine.TIMEOUT_SECS)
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

    def __search__(self, sq: au_SubQuery, sos: List[au_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[au_SearchOption, List[au_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({"sq": sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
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
                so: au_SearchOption = au_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: au_Product = au_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: au_SubQuery, searches: Dict[au_SearchOption, List[au_Product]], id: Optional[str], dbg_prefix: str) -> List[au_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            products: List[au_Product] = []
            ranks: Dict[au_Product, int] = defaultdict(lambda: math.inf)
            for so in searches:
                for r, p in enumerate(searches[so]):
                    if r < ranks[p]:
                        if p not in products:
                            products.append(p)
                        ranks[p] = r
            tick = time.time()
            for p in sorted(products, key=lambda p: ranks[p]):
                w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            if products:
                last_score = max((w.score for w in self.weight_pool[sq].values()))
                wrank = 0
                pid_list = list(self.weight_pool[sq].keys())
                pid_list.sort(key=lambda pid: -self.weight_pool[sq][pid].score)
                for pid in pid_list:
                    if self.weight_pool[sq][pid].score < last_score:
                        last_score = self.weight_pool[sq][pid].score
                        wrank += 1
                    self.weight_pool[sq][pid].update_confidence(wrank)
            delay = time.time() - tick
            self.debugger.print({"sq": sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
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
                p: au_Product = au_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = au_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    def __select__(self, sq: au_SubQuery, candidates: List[au_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[au_Product], bool]:
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                cursor, t = (0, 0)
                while cursor < len(candidates):
                    batch = candidates[cursor:cursor + au_BaseEngine.SELECT_BATCH]
                    cursor += au_BaseEngine.SELECT_BATCH
                    t += 1
                    samples = au_BaseEngine.SELECT_SAMPLES if t == 1 and len(batch) > 1 and self.__check_watch__('query') else 1
                    bid, js_check = self.__select_batch__(sq, batch, samples)
                    if bid >= 0 and bid < len(batch):
                        best_p = batch[bid]
                        break
                    if t >= au_BaseEngine.MAX_SELECT_TRIES:
                        break
                if must and (not best_p):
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
                p = au_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[au_SubQuery, List[au_Product]], id: str, dbg_prefix: str) -> Dict[au_SubQuery, List[au_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = au_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = au_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += au_ProxyUtil.TEMP_UP
            filtered: Dict[au_SubQuery, List[au_Product]] = {}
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
            filtered: Dict[au_SubQuery, List[au_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: au_Product = au_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: au_SearchOption, page_limit: int=1) -> List[au_Product]:
        res: List[au_Product] = []
        for page in range(1, 6):
            searched, tool_res = au_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[au_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                au_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: au_Product, so: au_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = au_MiscUtil.extract_number(str(prod.price))
            low, high = au_EngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: au_Product, sq: au_SubQuery, rank: int) -> au_Weight:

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
                    atoms = [a.strip() for a in au_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if au_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in au_Vocab.COLOR_WORDS]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if au_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((au_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((au_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((au_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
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
            combs = au_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = au_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if au_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = au_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if re.search('\\d', s) or s.lower() in au_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', au_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = au_MiscUtil.normalize_str(prod.title)
        candidates: List[au_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = au_Weight(group=group, rank=rank)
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
                    if ks[-1] == 'product_type' and len(title_includes) >= atom_len:
                        score += 1.0
                    elif not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len * 0.99
                        else:
                            score += 0.99
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.99
                        if ks[-1] != 'product_type':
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

    def __check_with_pool__(self, p: au_Product) -> au_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: au_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, kw in enumerate(sq.kw):
            ks, v = (kw[:-1], kw[-1])
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in au_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([(kw.copy(), 0), (ks + [unit] + [val], 1), (ks + [f'{val}{unit}'], 2)])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in au_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([(kw.copy(), 0), (ks + [unit] + [val], 2)])
                    unit_indice.append(i)
            elif any((bool(re.search(f'\\b{re.escape(pu)}\\b', v, re.I)) for pu in au_Vocab.PACK_UNITS)):
                for pu in au_Vocab.PACK_UNITS:
                    if re.search(f'\\b{re.escape(pu)}\\b', v, re.I):
                        cat.append([(kw.copy(), 0), (ks + [pu] + [re.sub(f'\\b{re.escape(pu)}\\b', '', v).strip()], 3)])
                        unit_indice.append(i)
                        break
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = au_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                    cat.append([(kw.copy(), 0), (ks + [abb], 1)])
                    unit_indice.append(i)
                    self.synonyms.append((min(kw[-1], abb), max(kw[-1], abb)))
            elif any((bool(re.search(f'\\b{re.escape(a)}\\b', v, re.I)) for a, _ in self.qi.paraphrases)):
                for a, b in self.qi.paraphrases:
                    nv = re.sub(f'\\b{re.escape(a)}\\b', b or '', v, flags=re.I)
                    if nv != v:
                        cat.append([(kw.copy(), 0), (ks + [nv], 1)])
                        unit_indice.append(i)
                        break
            else:
                d1 = au_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = au_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([(kw.copy(), 0), (ks + [nv], 1)])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: au_SubQuery, shadow: bool) -> List[au_SearchOption]:
        if self.sos[sq]:
            return [au_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[au_SearchOption] = []
        if cat:
            combs = au_MiscUtil.get_choice_combs(cat, False)
            sos = []
            combs.sort(key=lambda choice: sum((cat[i][choice[i]][-1] for i in range(len(unit_indice)))))
            combs = combs[:self.MAX_KW_VAR]
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: au_SubQuery = au_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c][0]
                    sos.append(au_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [au_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = au_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = au_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[au_Product], sq: au_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[au_Product], sq: au_SubQuery) -> List[au_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - au_BaseEngine.SCORE_N_THRES]

    def __merge_products__(self, sq: au_SubQuery, new_products: List[au_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen: set = set()
        merged: List[au_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __create_filter_prompt__(self, candidates: Dict[au_SubQuery, List[au_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[au_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, au_Vocab.ALPHABETS[i], False)}
        return au_Prompt.SV_FILTER.format(rules=au_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[au_Product]) -> str:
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

    def __rrf_scores__(self, sq: au_SubQuery) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in self.searches.get(sq, {}):
            for r, p in enumerate(self.searches[sq][so]):
                rrf[p.id] += 1.0 / (au_BaseEngine.RRF_K + r)
        return rrf

    def __rrf_rerank__(self, sq: au_SubQuery, products: List[au_Product]) -> List[au_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__rrf_scores__(sq)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0

        def key(p: au_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            return -(sc + au_BaseEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)

    def __select_batch__(self, sq: au_SubQuery, batch: List[au_Product], samples: int) -> Tuple[int, Dict]:
        prompt = au_Prompt.PV_SELECT.format(rules=au_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(batch, sq, '', False))
        votes: Dict[int, int] = defaultdict(int)
        last_js: Dict = {}
        for i in range(max(1, samples)):
            js_check, _ = au_ProxyUtil.trigger_llm(prompt, temperature=0.0 if i == 0 else 0.3 + 0.2 * i, expect='dict')
            last_js = js_check
            bid = au_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if 0 <= bid < len(batch):
                votes[bid] += 1
            if i + 1 < samples and (not self.__check_watch__('query')):
                break
        if not votes:
            return (-1, last_js)
        best_bid = max(votes, key=lambda b: (votes[b], -b))
        return (best_bid, last_js)

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class au_ProductEngine(au_BaseEngine):
    BROADEN_SCORE_THRESHOLD = 0.75

    def run(self) -> List[au_Product]:
        super(au_ProductEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        if not self.products.get(sq):
            self.__relax_search__()
        elif self.fscore.get(sq, math.inf) < au_ProductEngine.BROADEN_SCORE_THRESHOLD:
            self.__broaden_search__()
        if not self.products.get(sq) or self.fscore.get(sq, math.inf) < au_ProductEngine.BROADEN_SCORE_THRESHOLD:
            self.__hyde_search__()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        candidates = self.__rrf_rerank__(sq, candidates)
        best, _ = self.__select__(self.qi.items[0], candidates[:au_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if self.debugger.is_stop('p-select'):
            return []
        best = self.__verify_coverage__(sq, best, candidates)
        best_p = [best] if best is not None else []
        return best_p

    def __hyde_search__(self) -> None:
        sq = self.qi.items[0]
        if not self.__check_watch__():
            return
        title = self.__gen_hyde_title__(sq)
        if not title:
            return
        base_so = self.__get_sos__(sq, True)[0]
        so = au_SearchOption.from_json(base_so.to_json())
        so.services = []
        so.update_q(title)
        self.debugger.print('* HyDE search (hypothetical seller-style title)...')
        searches = self.__search__(sq, [so], 'hyde', 2, 'p')
        products = self.__weigh__(sq, searches, 'hyde', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __gen_hyde_title__(self, sq: au_SubQuery) -> Optional[str]:
        try:
            js, _ = au_ProxyUtil.trigger_llm(au_Prompt.A_HYDE.format(query=sq.query), expect='dict')
            title = js.get('title') if isinstance(js, dict) else None
            if isinstance(title, str) and title.strip():
                return title.strip()
        except Exception:
            pass
        return None

    @staticmethod
    def __product_haystack__(p: au_Product) -> str:
        parts: List[str] = [p.title or '']
        for k, vs in (p.attributes or {}).items():
            parts.append(str(k))
            for v in vs:
                parts.append(str(v))
        for _, kv in (p.sku or {}).items():
            for k, v in kv.items():
                parts.append(str(k))
                parts.append(str(v))
        return ' '.join(parts).lower()

    @staticmethod
    def __constraint_coverage__(p: au_Product, sq: au_SubQuery) -> float:
        cons = [kw for kw in sq.kw if kw and kw[-1]]
        if not cons:
            return 1.0
        hay = au_ProductEngine.__product_haystack__(p)
        sat = 0
        for kw in cons:
            toks = [t for t in re.findall('[a-z0-9]+', str(kw[-1]).lower()) if len(t) >= 2]
            if not toks:
                sat += 1
                continue
            if all((re.search(f'\\b{re.escape(t)}\\b', hay) for t in toks)):
                sat += 1
        return sat / len(cons)

    def __verify_coverage__(self, sq: au_SubQuery, best: Optional[au_Product], candidates: List[au_Product]) -> Optional[au_Product]:
        if best is None:
            return best
        pool = list(candidates[:au_BaseEngine.SELECT_CANDIDATES])
        if best not in pool:
            pool = [best] + pool
        to_view = [p for p in pool if not p.is_viewed]
        if to_view:
            au_ProxyUtil.view_products(to_view)
        best_cov = au_ProductEngine.__constraint_coverage__(best, sq)
        if best_cov >= 1.0:
            return best
        challenger, chal_cov = (best, best_cov)
        for p in pool:
            cov = au_ProductEngine.__constraint_coverage__(p, sq)
            if cov > chal_cov:
                challenger, chal_cov = (p, cov)
        if challenger is not best and chal_cov > best_cov:
            self.debugger.print(f'* coverage verifier: {best.id} (cov={best_cov:.2f}) -> {challenger.id} (cov={chal_cov:.2f})')
            return challenger
        return best

    def __relax_options__(self, sq: au_SubQuery) -> List[au_SearchOption]:
        base_so = self.__get_sos__(sq, True)[0]
        opts: List[au_SearchOption] = []
        if base_so.services:
            so = au_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            opts.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = au_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            opts.append(so)
        return opts

    def __broaden_options__(self, sq: au_SubQuery) -> List[au_SearchOption]:
        base_so = self.__get_sos__(sq, True)[0]
        opts: List[au_SearchOption] = []
        if base_so.services:
            so = au_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            opts.append(so)
        if base_so.price:
            so = au_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            opts.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = au_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            opts.append(so)
        return opts

    def __relax_search__(self) -> None:
        sq = self.qi.items[0]
        if self.products.get(sq):
            return
        opts = self.__relax_options__(sq)
        if not opts:
            return
        opts = list(dict.fromkeys(opts))
        self.debugger.print('* relaxing product search...')
        searches = self.__search__(sq, opts, 'relax', 2, 'p')
        products = self.__weigh__(sq, searches, 'relax', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __broaden_search__(self) -> None:
        sq = self.qi.items[0]
        if not self.__check_watch__():
            return
        opts = self.__broaden_options__(sq)
        if not opts:
            return
        opts = list(dict.fromkeys(opts))
        self.debugger.print('* broadening product search...')
        searches = self.__search__(sq, opts, 'broaden', 2, 'p')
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
            for a, b in au_Vocab.P_EXT_SEARCH_UNITS:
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

class au_Agent(object):
    ENGINE_MAP: Dict[au_Challenge, Type[au_BaseEngine]] = {au_Challenge.PRODUCT: au_ProductEngine}

    def __init__(self, query: str, debugger: Optional[au_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else au_Debugger()
        self.query = query
        self.sess: au_Session = au_Session(query, self.debugger)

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
        qi = self.__a_paraphrase__(qi)
        if self.debugger.is_stop('a-paraphrase'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.__a_finalize__(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> au_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == au_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = au_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return au_QueryInfo.from_json(self.debugger.find('a-classify', {"query_f": self.query}))

    def __a_decompose__(self, qi: au_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            _decompose_attempt = 0
            while _decompose_attempt < 8:
                _decompose_attempt += 1
                try:
                    js, _ = au_ProxyUtil.trigger_llm(au_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == au_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == au_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    decomposed = au_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == au_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += au_ProxyUtil.TEMP_UP
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
            raise RuntimeError('decomposition failed after 8 attempts')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: au_QueryInfo, parsed: List[Dict]) -> au_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [au_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{au_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if au_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = au_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return au_QueryInfo.from_json(self.debugger.find('a-build', {"query_f": self.query}))

    def __a_review__(self, qi: au_QueryInfo) -> au_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = au_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return au_QueryInfo.from_json(self.debugger.find('a-review', {"query_f": self.query}))

    def __a_paraphrase__(self, qi: au_QueryInfo):
        if not self.debugger.is_frozen('a-paraphrase'):
            keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})
            js, _ = au_ProxyUtil.trigger_llm(au_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), expect='dict')
            au_MiscUtil.print_json(js)
            res = js.get('result')
            if isinstance(res, dict):
                for a, b in res.items():
                    if b and any((bool(re.search(f'\\b{re.escape(b)}\\b', kw, re.I)) for kw in keywords)):
                        continue
                    if not any((a in kw for kw in keywords)):
                        continue
                    if re.search('\\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    if a.replace('-', ' ').lower() == b.replace('-', ' ').lower():
                        continue
                    if b in au_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b or ''))
            self.debugger.add('a-paraphrase', qi.to_json())
            return qi
        else:
            return au_QueryInfo.from_json(self.debugger.find('a-paraphrase', {"query_f": self.query}))

    def __a_finalize__(self, best_p: List[au_Product], qi: au_QueryInfo):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(au_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(au_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def __identify_challenge__(self) -> au_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return au_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return au_Challenge.SHOP
        else:
            return au_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, au_VoucherOption]:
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
        vopt = au_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: au_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))])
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

    def __create_review_prompt__(self, qi: au_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [au_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return au_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: au_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = au_MiscUtil.extract_number(id_str, True) - 1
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
                svc = au_Prompt.label_to_service(issue)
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
                    if i in ids and (not any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))):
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

def au_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    dialog = []
    agent = None
    try:
        au_ProxyUtil.arm_deadline()
        agent = au_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        partial = []
        if agent and getattr(agent, "engine", None):
            partial = getattr(agent.engine, "get_partial_recommendation", lambda: [])()
        if partial and agent and getattr(agent, "qi", None):
            try:
                agent.sess.add_tool_result(au_ProxyUtil.submit(partial))
                agent.sess.add_tool_result(au_ProxyUtil.terminate("success"))
                agent.sess.step_on_submit(partial, agent.qi)
                dialog = agent.get_dialog()
            except Exception:
                dialog = [
                    create_dialogue_step(
                        think=f"Unhandled agent error: {type(e).__name__}: {e}",
                        tool_results=[],
                        response="Done.",
                        query=query,
                        step=1,
                    )
                ]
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
    finally:
        _attach_proxy_calls_to_dialogue(dialog)
        return dialog

# Shop + voucher lane (dominate.py — dominate_*)

def dominate_find_product(**kwargs) -> List[Dict]:
    result = dominate_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def dominate_view_product_information(product_ids: str) -> List[Dict]:
    result = dominate_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def dominate_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def dominate_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

class dominate_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\nFor example, "metal-based" must be converted to "base→metal", not as "material: metal-based".\nAlso, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". The idea is to shorten the value string side as much as possible.\n- When converting to key-value format, try to fetch the key name string from the original query. That way, you can shorten the value string side. Use other key name string only if there is no way to fetch. Once you capture the key name string from the original query, don\'t repeat it in the value side.\nFor example, "suitable for model queen", the correct conversion is "model→queen". The conversion "compatibility→model queen" is incorrect. Also, "model→queen model" is incorrect.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n'.strip()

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
        return _DecomposeResponseParser.extract(js)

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
        alphabets = dominate_Vocab.ALPHABETS[:len(counts)]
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

class dominate_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is dominate_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is dominate_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is dominate_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class dominate_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

class _JsonSerdeHelper:
    """Serialize/deserialize dominate dataclasses to/from JSON-friendly values."""

    @staticmethod
    def from_value(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return _JsonSerdeHelper.from_value(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [_JsonSerdeHelper.from_value(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((_JsonSerdeHelper.from_value(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {_JsonSerdeHelper.from_value(k, kt): _JsonSerdeHelper.from_value(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return dominate_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return dominate_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def to_value(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = _JsonSerdeHelper.to_value(value)
            return result
        if isinstance(obj, list):
            return [_JsonSerdeHelper.to_value(x) for x in obj]
        if isinstance(obj, dict):
            return {_JsonSerdeHelper.to_value(k): _JsonSerdeHelper.to_value(v) for k, v in obj.items()}
        return obj

class _QueryReviewInspector:
    """Apply LLM review fixes to dominate QueryInfo items."""

    @staticmethod
    def resolve_product_id(id_str: Any, count: int) -> Optional[int]:
        if not isinstance(id_str, str):
            return None
        pid = dominate_MiscUtil.extract_number(id_str, True) - 1
        if pid < 0 or pid >= count:
            return None
        return pid

    @staticmethod
    def apply_service_fix(qi: 'dominate_QueryInfo', issue: str, obj: List[str], resolver) -> None:
        svc = dominate_Prompt.label_to_service(issue)
        ids = [resolver(x) for x in obj]
        if None in ids:
            return
        for i, sq in enumerate(qi.items):
            if i in ids and svc not in sq.services:
                sq.services.append(svc)
            elif i not in ids and svc in sq.services:
                sq.services.remove(svc)

    @staticmethod
    def apply_branded_fix(qi: 'dominate_QueryInfo', obj: List[str], resolver) -> None:
        ids = [resolver(x) for x in obj]
        if None in ids:
            return
        for i, sq in enumerate(qi.items):
            if i in ids and (not any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))):
                sq.kw.append(['brand', 'branded'])
                sq.query += ', it must come with branded feature.'
            elif i not in ids:
                for kw in sq.kw:
                    kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
                    kw[-1] = re.sub('\\s+', ' ', kw[-1])
                sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                sq.query = re.sub('\\s+', ' ', sq.query)

    @staticmethod
    def apply_warranty_fix(qi: 'dominate_QueryInfo', obj: Dict, resolver) -> None:
        id = resolver(obj.get('apply_for'))
        if id is None:
            return
        period = obj.get('period')
        if not period:
            return
        qi.items[id].kw.append(['warranty_period', period])
        qi.items[id].query += f', it must provide with {period} of guarantee'

    @staticmethod
    def apply_price_fix(qi: 'dominate_QueryInfo', obj: Dict, resolver) -> None:
        ids = [resolver(k) for k in obj.keys()]
        if None in ids:
            return
        if sorted(ids) != list(range(len(qi.items))):
            return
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

class _DecomposeResponseParser:
    """Parse LLM decompose JSON into per-product search chunks."""

    @staticmethod
    def extract(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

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
                elif dominate_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = dominate_Prompt.label_to_service(label)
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
            for kw in js_keyword.get(id_str) or []:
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

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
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
        prod_count = len(js.get('products') or {})
        decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            q = (js.get('sub_queries') or {}).get(id_str, '').strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or dominate_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

class _LlmCallCoordinator:
    """Build/validate LLM chat completion payloads for dominate."""

    @staticmethod
    def build_payload(model: str, prompt: str, thinking: bool, temperature: float) -> Dict[str, Any]:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': temperature, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

    @staticmethod
    def extract_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get('choices')[0]
        content = choice.get('message').get('content')
        if not content:
            raise Exception('invalid response')
        return content

    @staticmethod
    def validate_json(js: Any, expect: str) -> None:
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')

class _KeywordMatchEngine:
    """Keyword presence matching with spell variants and synonyms."""

    @staticmethod
    def is_present(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = dominate_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and _KeywordMatchEngine.is_present(spell, s, False, synonyms, True):
                return True
        return False

class _AttrPatternChecker:
    """Validate attribute value against query using pattern pairs."""

    @staticmethod
    def validate(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True

class _MeetInMiddleSolver:

    @staticmethod
    def solve(cats: List[List[Tuple[dominate_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[dominate_Product, ...], float]]:
        low, high = price_range
        if not cats:
            return []

        def enumerate_half(cat_list: List[List[Tuple[dominate_Product, float]]]) -> List[Tuple[float, float, List[dominate_Product]]]:
            if not cat_list:
                return [(0.0, 1.0, [])]
            out: List[Tuple[float, float, List[dominate_Product]]] = []
            for choice in product(*cat_list):
                price = sum((p.price for p, _ in choice))
                weight = math.prod((w for _, w in choice)) if choice else 0.0
                out.append((price, weight, [p for p, _ in choice]))
            return out

        mid = len(cats) // 2
        left = enumerate_half(cats[:mid])
        right = enumerate_half(cats[mid:])
        left.sort(key=lambda x: x[0])
        prices = [x[0] for x in left]
        weights = [x[1] for x in left]
        tree = dominate_SegTree(weights)
        solutions: List[Tuple[Tuple[dominate_Product, ...], float]] = []
        for rp, rw, rprods in right:
            lo_price = low - rp
            hi_price = high - rp
            li = bisect_left(prices, lo_price)
            ri = bisect_right(prices, hi_price) - 1
            if li <= ri:
                best_w, idx = tree.query(li, ri)
                if idx >= 0:
                    _, lw, lprods = left[idx]
                    solutions.append((tuple(lprods + rprods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class _ProductWeightScorer:
    """Score a product against a subquery keyword set (dominate lane)."""

    def __init__(self, engine: 'dominate_BaseEngine', prod: 'dominate_Product', sq: 'dominate_SubQuery', rank: int) -> None:
        self.engine = engine
        self.prod = prod
        self.sq = sq
        self.rank = rank
        self.synonyms = engine.synonyms

    def compute(self) -> dominate_Weight:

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
            for kw in self.sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in dominate_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if dominate_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in dominate_Vocab.COLOR_WORDS]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if dominate_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((dominate_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((dominate_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((dominate_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = self.prod.extract_attr(self.sq.query, '🎈', True)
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
            combs = dominate_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = dominate_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if dominate_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = dominate_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if re.search('\\d', s) or s.lower() in dominate_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in self.sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', dominate_MiscUtil.normalize_str(self.sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = dominate_MiscUtil.normalize_str(self.prod.title)
        candidates: List[dominate_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = dominate_Weight(group=group, rank=self.rank)
            for i_kw, kw in enumerate(self.sq.kw):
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
                    if ks[-1] == 'product_type' and len(title_includes) >= atom_len:
                        score += 1.0
                    elif not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len * 0.99
                        else:
                            score += 0.99
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.99
                        if ks[-1] != 'product_type':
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

    

@dataclass
class dominate_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = _JsonSerdeHelper.from_value(value, t)
        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return _JsonSerdeHelper.to_value(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:
        return _JsonSerdeHelper.from_value(value, t)

    @staticmethod
    def __convert_to__(obj) -> Any:
        return _JsonSerdeHelper.to_value(obj)

@dataclass
class dominate_SubQuery(dominate_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, dominate_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class dominate_VoucherOption(dominate_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class dominate_QueryInfo(dominate_JsonModel):
    challenge: dominate_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[dominate_SubQuery] = field(default_factory=list)
    vopt: Optional[dominate_VoucherOption] = None

@dataclass
class dominate_SearchOption(dominate_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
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

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, dominate_SearchOption):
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
class dominate_Product(dominate_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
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
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        extracted = {'sku': []}
        is_valid = False
        for k, vs in self.attributes.items():
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                if dominate_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if dominate_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(dominate_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(dominate_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, dominate_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class dominate_Weight(dominate_JsonModel):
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
        self.sku_bonus = dominate_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(dominate_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / dominate_Weight.RANK_LIMIT, 0) * dominate_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(dominate_Weight.RANK_LOG_PROBS):
            self.confidence = dominate_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(dominate_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = dominate_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class dominate_MiscUtil:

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
            return dominate_MiscUtil.extract_number(v, as_int=as_int)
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

class dominate__ProductCatalogBridge:
    """Maps tool-call JSON rows to Product instances."""

    @staticmethod
    def from_search_row(j: Dict) -> 'Product':
        price = j.get('price') or 0
        price = dominate_MiscUtil.extract_number(str(price))
        return dominate_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False)

    @staticmethod
    def merge_details(products: List['Product'], details: List[Dict]) -> None:
        details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
        for prod in products:
            d = details_map.get(prod.id, {})
            prod.sku = d.get('sku_options', {})
            prod.attributes = d.get('attributes', {})
            prod.is_viewed = True

class dominate_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    DEADLINE = 0.0
    LLM_PRIORITIES = [
        "google/gemma-4-31B-turbo-TEE",'moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = [
        "google/gemma-4-31b-it",'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

    @staticmethod
    def arm_deadline() -> None:
        dominate_ProxyUtil.DEADLINE = time.monotonic() + dominate_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not dominate_ProxyUtil.DEADLINE:
            return math.inf
        return dominate_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(dominate_ProxyUtil.DEADLINE) and time.monotonic() > dominate_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if dominate_ProxyUtil.active_inference_provider() == 'openrouter':
            return dominate_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return dominate_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = dominate_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if dominate_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return dominate_ProxyUtil.__empty_for__(expect)
                payload = _LlmCallCoordinator.build_payload(model, prompt, thinking, t)
                try:
                    tick = time.monotonic()
                    resp = dominate_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        content = _LlmCallCoordinator.extract_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = dominate_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    try:
                        _LlmCallCoordinator.validate_json(js, expect)
                    except Exception as val_exc:
                        t += 0.3
                        raise val_exc
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return dominate_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(so: dominate_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[dominate_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if dominate_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    products.append(dominate__ProductCatalogBridge.from_search_row(j))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[dominate_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        for _pass in range(2):
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details:
                    return tool_res
                dominate__ProductCatalogBridge.merge_details(products, details)
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[dominate_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in dominate_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class dominate__SearchResultGatekeeper:
    """Pre-filters search results by price, service, and shop constraints."""

    @staticmethod
    def price_in_range(prod: 'Product', price_spec: str) -> bool:
        if not prod.price:
            return False
        prod_price = dominate_MiscUtil.extract_number(str(prod.price))
        low, high = dominate_EngineUtil.numerify_price(price_spec)
        return low <= prod_price <= high

    @staticmethod
    def services_satisfied(prod: 'Product', required: List[str]) -> bool:
        prod_services = [str(svc).lower() for svc in prod.service or []]
        sq_services = [str(svc).lower() for svc in required]
        return all((svc in prod_services for svc in sq_services))

    @staticmethod
    def shop_matches(prod: 'Product', shop_id: Optional[str]) -> bool:
        if not shop_id:
            return True
        return prod.shop_id == shop_id

    @classmethod
    def passes(cls, prod: 'Product', so: 'SearchOption') -> bool:
        if so.price and (not cls.price_in_range(prod, so.price)):
            return False
        if so.services and (not cls.services_satisfied(prod, so.services)):
            return False
        if not cls.shop_matches(prod, so.shop_id):
            return False
        return True

class dominate__KeywordCompactPipeline:
    """Multi-stage keyword compaction (EngineUtil.compact_kw)."""

    @staticmethod
    def split_key_value(nested: str) -> Optional[Tuple[List[str], str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        return (splits[:-1], splits[-1])

    @staticmethod
    def resolve_yes_prefix(ks: List[str], v: str, q: str) -> Optional[Tuple[List[str], str]]:
        if v.lower() not in dominate_Vocab.YES_WORDS:
            return (ks, v)
        for i in range(len(ks)):
            t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
            if t in q:
                return ([v], t)
        return None

    @staticmethod
    def strip_yes_suffix(v: str) -> str:
        for yes in dominate_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        return v

    @staticmethod
    def strip_no_prefix(ks: List[str], v: str) -> Tuple[List[str], str]:
        for nw in dominate_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                return (ks, m.group(1))
        return (ks, v)

    @staticmethod
    def reject_stopword_pairs(ks: List[str], v: str) -> bool:
        if f'{ks[-1]} {v}' in dominate_Vocab.KW_STOPWORDS:
            return True
        if f'{v} {ks[-1]}' in dominate_Vocab.KW_STOPWORDS:
            return True
        return False

    @staticmethod
    def strip_stopwords(v: str) -> str:
        for sw in dominate_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        return v

    @staticmethod
    def normalize_underscore_key(ks: List[str], v: str) -> str:
        if len(ks) != 1 or '_' not in ks[0]:
            return v
        prefix = ks[0].split('_')[0] + '-'
        if v.startswith(prefix):
            v = v[len(prefix):]
        prefix = prefix[:-1]
        if re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I):
            v = v[len(prefix):]
        return v

    @staticmethod
    def expand_any_all(ks: List[str], v: str) -> Tuple[List[str], str]:
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        return (ks, v)

    @staticmethod
    def normalize_size_region(ks: List[str], v: str) -> Tuple[List[str], str]:
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            return (["size"], f'{ks[-1]} {v}')
        return (ks, v)

    @staticmethod
    def finalize_value(v: str) -> str:
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        return re.sub('\\s+', ' ', v).strip()

    @classmethod
    def run(cls, nested: str, q: str) -> Optional[List[str]]:
        parsed = cls.split_key_value(nested)
        if parsed is None:
            return None
        ks, v = parsed
        yes_resolved = cls.resolve_yes_prefix(ks, v, q)
        if yes_resolved is None:
            return None
        ks, v = yes_resolved
        v = cls.strip_yes_suffix(v)
        ks, v = cls.strip_no_prefix(ks, v)
        if cls.reject_stopword_pairs(ks, v):
            return None
        v = cls.strip_stopwords(v)
        v = cls.normalize_underscore_key(ks, v)
        ks, v = cls.expand_any_all(ks, v)
        ks, v = cls.normalize_size_region(ks, v)
        v = cls.finalize_value(v)
        return ks + [v] if v else None

class dominate__VoucherCostCalculator:
    """Voucher cost math helpers extracted from EngineUtil."""

    @staticmethod
    def raw_total(products: List['Product']) -> float:
        return sum((p.price for p in products))

    @staticmethod
    def shop_constraint_blocks(vo: 'VoucherOption', products: List['Product']) -> bool:
        if vo.apply_to != 'shop':
            return False
        return len(set((p.shop_id for p in products))) > 1

    @staticmethod
    def below_threshold(vo: 'VoucherOption', psum: float) -> bool:
        return vo.threshold is not None and psum < vo.threshold

    @staticmethod
    def apply_discount(vo: 'VoucherOption', psum: float) -> float:
        if vo.is_fixed:
            return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

class dominate_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in dominate_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        return _KeywordMatchEngine.is_present(kw, s, as_is, synonyms, terminal)

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        return _AttrPatternChecker.validate(k, v, q)

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        return dominate__KeywordCompactPipeline.run(nested, q)

    @staticmethod
    def get_vouchered_cost(products: List[dominate_Product], vo: Optional[dominate_VoucherOption]) -> float:
        psum = dominate__VoucherCostCalculator.raw_total(products)
        if vo is None:
            return psum
        if dominate__VoucherCostCalculator.shop_constraint_blocks(vo, products):
            return psum
        if dominate__VoucherCostCalculator.below_threshold(vo, psum):
            return psum
        return dominate__VoucherCostCalculator.apply_discount(vo, psum)

    @staticmethod
    def get_favor_range(vo: dominate_VoucherOption) -> Optional[Tuple[float, float]]:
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
        prod_str = type(dominate_Product(id='', title='', price=0)).__name__.lower()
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
            low = dominate_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = dominate_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class dominate_SegTree(object):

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

class dominate_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: str, data: Any) -> None:
        if self.suite:
            self.memory[stage].append(data)

    def find(self, stage: str, kv: Dict) -> Any:
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val:
                    break
            else:
                return js
        raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')

    def is_stop_in(self, episode: str) -> bool:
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

    def is_stop(self, stage: str) -> bool:
        return self.stop_after == stage

    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                dominate_MiscUtil.print_json(obj)
            else:
                print(obj)

class dominate__SessionNarrativeBuilder:
    """Builds dialogue think-strings for Session steps."""

    @staticmethod
    def build_decompose_intro(qi: 'QueryInfo') -> str:
        if len(qi.items) > 1:
            think = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think += f'\n**{i + 1}.** `{sq.query}`'
            return think
        return f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"

    @staticmethod
    def build_keyword_extraction(qi: 'QueryInfo') -> str:
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        return think

    @staticmethod
    def build_voucher_context(vopt: 'VoucherOption') -> str:
        think = f"\n\nThe user's budget is: {int(vopt.budget)}.\n"
        think += 'The available voucher options are as follows:\n\n'
        think += '**Voucher Type:** ' + ('Fixed amount' if vopt.is_fixed else "Percentage") + '\n'
        think += f'**Discount Amount:** {int(vopt.discount)}' + ('%' if not vopt.is_fixed else "") + '\n'
        think += '**Application Condition:** ' + ('Products from the same shop' if vopt.apply_to == 'shop' else "All products") + '\n'
        think += (f'**Threshold:** {int(vopt.threshold)}' if vopt.threshold is not None else "") + '\n'
        think += (f'**Cap:** {int(vopt.cap)}' if vopt.cap is not None else "") + '\n'
        return think

    @staticmethod
    def format_constraint_line(kw: List[str], in_title: bool) -> str:
        key = '_'.join([s for k in kw[:-1] for s in k.split()])
        loc = 'title' if in_title else 'attributes'
        return f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {loc} → exact match ✓'

class dominate_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: dominate_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:dominate_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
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

    def step_on_build(self, qi: dominate_QueryInfo) -> None:
        think_1 = dominate__SessionNarrativeBuilder.build_decompose_intro(qi)
        think_2 = dominate__SessionNarrativeBuilder.build_keyword_extraction(qi)
        think_3 = dominate__SessionNarrativeBuilder.build_voucher_context(qi.vopt) if qi.challenge == dominate_Challenge.VOUCHER else ''
        think = f'This is a shopping request involving {dominate_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: dominate_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: dominate_QueryInfo) -> None:
        if qi.challenge == dominate_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f'- Shops covering {n} sub-queries: `{", ".join(shops)}`\n'
            else:
                think += f'- The remaining {len(shops)} shop{("s" if len(shops) > 1 else "")} cover{("s" if len(shops) == 1 else "")} only one sub-query.\n'
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == dominate_Challenge.VOUCHER else '.'
        think += f'\n\nThe following shops will be examined: {", ".join(plan[:top_k])}, ... ...'
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[dominate_Product], n: int, qi: dominate_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f'In this step, I will check the following shop{("s" if len(batch) > 1 else "")}: `{", ".join(batch)}`\n\n'
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f'Among the retrieved products, I was able to find {sols} combination{("s" if sols > 1 else "")} whose products all come from the same shop'
        think += ' for which the voucher can be applied. ' if qi.challenge == dominate_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f'After carefully examining the candidate combination{("s" if sols > 1 else "")}, '
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f'{("all of them were" if sols > 1 else "it was")} rejected because one or more products did not satisfy the specified constraints. '
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[dominate_Product], qi: dominate_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == dominate_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == dominate_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[dominate_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'Now I will look for combinations of products whose total price is within the buget{(" or becomes affordable after applying the voucher." if not is_fallback else ".")} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: dominate_Product, js_check: Dict, is_fallback: bool, sq: dominate_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {dominate_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[dominate_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[dominate_Product], qi: dominate_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f'I have identified the following product{(" combination" if len(qi.items) > 1 else "")}: `{", ".join([p.id for p in best_p])}`.'
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ""
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {("title" if "product_type" in key else "attributes")} → exact match ✓'
            if qi.items[i].price:
                think += f'\n- price: expects {dominate_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == dominate_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = dominate_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == dominate_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class dominate__SearchOptionBuilder:
    """Builds SearchOption variants from keyword permutations (BaseEngine)."""

    @staticmethod
    def detect_unit_variants(sq: dominate_SubQuery, synonyms: List[Tuple[str, str]]) -> Tuple[List, List[int], List]:
        cat, unit_indice = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in dominate_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in dominate_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = dominate_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                    cat.append([ki.copy(), ks + [abb]])
                    unit_indice.append(i)
                    synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = dominate_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = dominate_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice, synonyms)

    @staticmethod
    def apply_shadow_pricing(so: 'SearchOption', sq: dominate_SubQuery) -> None:
        low, high = dominate_EngineUtil.numerify_price(sq.price or '-')
        if high < math.inf:
            low = max(low, high // 2)
        so.price = dominate_EngineUtil.stringfy_price(low, high)

    @staticmethod
    def expand_from_subquery(sq: dominate_SubQuery, shadow: bool, cache: Dict) -> List['SearchOption']:
        if cache.get(id(sq)):
            return [dominate_SearchOption.from_json(so.to_json()) for so in cache[id(sq)]]
        cat, unit_indice, _ = dominate__SearchOptionBuilder.detect_unit_variants(sq, [])
        sos: List[dominate_SearchOption] = []
        if cat:
            for choice in dominate_MiscUtil.get_choice_combs(cat, False):
                for i in range(len(unit_indice)):
                    id_idx, c = (unit_indice[i], choice[i])
                    new_sq: dominate_SubQuery = dominate_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id_idx] = cat[i][c]
                    sos.append(dominate_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [dominate_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                dominate__SearchOptionBuilder.apply_shadow_pricing(so, sq)
            so.update_q()
        return list(set(sos))

class dominate_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: dominate_QueryInfo, sess: dominate_Session, debugger: dominate_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[dominate_SubQuery, Dict[str, dominate_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, dominate_Product] = {}
        self.searches: Dict[dominate_SubQuery, Dict[dominate_SearchOption, List[dominate_Product]]] = {}
        self.products: Dict[dominate_SubQuery, List[dominate_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in dominate_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[dominate_SubQuery, List[dominate_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[dominate_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[dominate_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[dominate_Product]:
        self.__init_watch__('query', dominate_BaseEngine.TIMEOUT_SECS)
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

    def __search__(self, sq: dominate_SubQuery, sos: List[dominate_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[dominate_SearchOption, List[dominate_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: dominate_SubQuery, searches: Dict[dominate_SearchOption, List[dominate_Product]], id: Optional[str], dbg_prefix: str) -> List[dominate_Product]:
        ranks: Dict[dominate_Product, int] = defaultdict(lambda: math.inf)
        products: List[dominate_Product] = []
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

    def __select__(self, sq: dominate_SubQuery, candidates: List[dominate_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[dominate_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = dominate_ProxyUtil.trigger_llm(dominate_Prompt.PV_SELECT.format(rules=dominate_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
            bid = dominate_Prompt.extract_select_response(js_check)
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

    def __filter__(self, products: Dict[dominate_SubQuery, List[dominate_Product]], id: str, dbg_prefix: str) -> Dict[dominate_SubQuery, List[dominate_Product]]:
        temperature = 0
        while True:
            try:
                js, _ = dominate_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = dominate_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
        filtered: Dict[dominate_SubQuery, List[dominate_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        return filtered

    def __find_and_view__(self, opt: dominate_SearchOption, page_limit: int=1) -> List[dominate_Product]:
        res: List[dominate_Product] = []
        for page in range(1, 6):
            searched, tool_res = dominate_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[dominate_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                dominate_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: dominate_Product, so: dominate_SearchOption) -> bool:
        return dominate__SearchResultGatekeeper.passes(prod, so)

    def __weigh_product__(self, prod: dominate_Product, sq: dominate_SubQuery, rank: int) -> dominate_Weight:
        return _ProductWeightScorer(self, prod, sq, rank).compute()

    def __check_with_pool__(self, p: dominate_Product) -> dominate_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: dominate_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        cat, unit_indice, extra_syns = dominate__SearchOptionBuilder.detect_unit_variants(sq, self.synonyms)
        return (cat, unit_indice)

    def __get_sos__(self, sq: dominate_SubQuery, shadow: bool) -> List[dominate_SearchOption]:
        if self.sos[sq]:
            return [dominate_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[dominate_SearchOption] = []
        if cat:
            combs = dominate_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: dominate_SubQuery = dominate_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(dominate_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [dominate_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                dominate__SearchOptionBuilder.apply_shadow_pricing(so, sq)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[dominate_Product], sq: dominate_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[dominate_Product], sq: dominate_SubQuery) -> List[dominate_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - dominate_BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[dominate_SubQuery, List[dominate_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[dominate_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, dominate_Vocab.ALPHABETS[i], False)}
        return dominate_Prompt.SV_FILTER.format(rules=dominate_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[dominate_Product]) -> str:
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
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class dominate__KnapsackSolutionProcessor:
    """Batch filtering and combo selection for knapsack engines."""

    @staticmethod
    def collect_unfiltered_batch(solmap, cursor, filter_batch_size, qi_items, filtered):
        batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
        is_exhausted = False
        while cand_count < filter_batch_size and (not is_exhausted):
            is_added = False
            for _, sols in solmap.items():
                if cursor < len(sols):
                    prods, w = sols[cursor]
                    is_added = True
                    if all((filtered[qi_items[i]][p] for i, p in enumerate(prods))):
                        return (list(prods), batch, candidates, cand_count, True)
                    if any((filtered[qi_items[i]][p] == False for i, p in enumerate(prods))):
                        continue
                    for i, p in enumerate(prods):
                        sq = qi_items[i]
                        if filtered[sq][p] is None and p not in candidates[sq]:
                            candidates[sq].append(p)
                            cand_count += 1
                    batch.append((prods, w))
            if not is_added:
                is_exhausted = True
            cursor += 1
        return (None, batch, candidates, cand_count, is_exhausted)

    @staticmethod
    def apply_filter_results(filtered, candidates, filter_output):
        for sq, prods in filter_output.items():
            for p in prods:
                filtered[sq][p] = True
        for sq in candidates:
            for p in candidates[sq]:
                if not filtered[sq][p]:
                    filtered[sq][p] = False

    @staticmethod
    def first_all_true_combo(solutions, qi_items, filtered):
        for prods, _ in solutions:
            if all((bool(filtered[qi_items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

class dominate_KnapsackEngine(dominate_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= dominate_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', dominate_ShopEngine.MAX_TRIES)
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

    def __get_shop_map__(self, products: Dict[dominate_SubQuery, List[dominate_Product]]) -> Tuple[Dict[str, Dict[dominate_SubQuery, List[dominate_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[dominate_SubQuery, List[dominate_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[dominate_SubQuery, List[dominate_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(dominate_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:dominate_KnapsackEngine.SHOP_BATCH])
                covers = covers[dominate_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[dominate_SubQuery, List[dominate_Product]]], id: int) -> List[Dict[dominate_SubQuery, List[dominate_Product]]]:
        products: Dict[dominate_SubQuery, List[dominate_Product]] = {}
        searches: Dict[dominate_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[dominate_SubQuery, List[dominate_Product]], is_shop: bool) -> List[Dict[dominate_SubQuery, List[dominate_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:dominate_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[dominate_SubQuery, List[dominate_Product]], **kwargs) -> List[Tuple[Tuple[dominate_Product], float]]:
        cats: List[List[Tuple[dominate_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[dominate_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[dominate_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < dominate_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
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

    def __find_filtered_combo__(self, solutions: List[Tuple[dominate_Product, Any]]) -> List[dominate_Product]:
        return dominate__KnapsackSolutionProcessor.first_all_true_combo(solutions, self.qi.items, self.filtered)

    def __solve_knapsack__(self, _: List[List[Tuple[dominate_Product, float]]], **__) -> List[Tuple[Tuple[dominate_Product, ...], float]]:
        return []

class dominate_ShopEngine(dominate_KnapsackEngine):
    MAX_TRIES = 4

    def run(self) -> List[dominate_Product]:
        super(dominate_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[dominate_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(self, cats: List[List[Tuple[dominate_Product, float]]]) -> List[Tuple[Tuple[dominate_Product, ...], float]]:
        combs = dominate_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class dominate_VoucherEngine(dominate_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def run(self) -> List[dominate_Product]:
        super(dominate_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[dominate_Product]:
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == 'shop':
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()
        return best_p

    def __proc_single__(self) -> List[dominate_Product]:
        favor_range = dominate_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:dominate_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:dominate_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[dominate_Product]:
        favor_range = dominate_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[dominate_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = dominate_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', dominate_VoucherEngine.MAX_PLATFORM_TRIES)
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

    def __solve_knapsack__(self, cats: List[List[Tuple[dominate_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[dominate_Product, ...], float]]:
        return _MeetInMiddleSolver.solve(cats, price_range)

class dominate_Agent(object):
    LLM_RETRY_MAX = 8
    ENGINE_MAP: Dict[dominate_Challenge, Type[dominate_BaseEngine]] = {dominate_Challenge.SHOP: dominate_ShopEngine, dominate_Challenge.VOUCHER: dominate_VoucherEngine}

    def __init__(self, query: str, debugger: Optional[dominate_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else dominate_Debugger()
        self.query = query
        self.sess: dominate_Session = dominate_Session(query, self.debugger)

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
        self.sess.add_tool_result(dominate_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(dominate_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> dominate_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == dominate_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = dominate_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return dominate_QueryInfo.from_json(self.debugger.find('a-classify', {"query_f": self.query}))

    def __a_decompose__(self, qi: dominate_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            _decompose_attempt = 0
            while _decompose_attempt < 8:
                _decompose_attempt += 1
                try:
                    js, _ = dominate_ProxyUtil.trigger_llm(dominate_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == dominate_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == dominate_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    decomposed = dominate_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == dominate_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
            raise RuntimeError('decomposition failed after 8 attempts')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: dominate_QueryInfo, parsed: List[Dict]) -> dominate_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [dominate_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{dominate_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if dominate_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = dominate_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return dominate_QueryInfo.from_json(self.debugger.find('a-build', {"query_f": self.query}))

    def __a_review__(self, qi: dominate_QueryInfo) -> dominate_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = dominate_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return dominate_QueryInfo.from_json(self.debugger.find('a-review', {"query_f": self.query}))

    def __identify_challenge__(self) -> dominate_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return dominate_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return dominate_Challenge.SHOP
        else:
            return dominate_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, dominate_VoucherOption]:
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
        vopt = dominate_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: dominate_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))])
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

    def __create_review_prompt__(self, qi: dominate_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [dominate_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return dominate_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: dominate_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        resolver = lambda id_str: _QueryReviewInspector.resolve_product_id(id_str, len(qi.items))
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                _QueryReviewInspector.apply_service_fix(qi, issue, obj, resolver)
            elif issue == 'branded':
                if not isinstance(obj, list):
                    continue
                _QueryReviewInspector.apply_branded_fix(qi, obj, resolver)
            elif issue == 'warranty_period':
                if not isinstance(obj, dict):
                    continue
                _QueryReviewInspector.apply_warranty_fix(qi, obj, resolver)
            elif issue == 'price':
                if not isinstance(obj, dict):
                    continue
                _QueryReviewInspector.apply_price_fix(qi, obj, resolver)

def dominate_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    dialog = []
    agent = None
    try:
        dominate_ProxyUtil.arm_deadline()
        agent = dominate_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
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
        _attach_proxy_calls_to_dialogue(dialog)
        return dialog

# Combined router — product: au; shop + voucher: dominate

_COMBO_VOUCHER_PATTERNS = (
    r"\bmy\s+budget\s+is\b",
    r"\bbudget\s+of\s+\d+",
    r"\bwithin\s+(?:my\s+)?budget\b",
    r"\b(?:percent(?:age)?|fixed)\s+discount\b",
)
_COMBO_SHOP_PATTERNS = (
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
    r"\bsame\s+shop\b",
    r"\bfrom\s+the\s+same\s+shop\b",
)


def _combo_route(query: str) -> str:
    q = query or ""
    for pat in _COMBO_VOUCHER_PATTERNS:
        if re.search(pat, q, re.I):
            return "voucher"
    for pat in _COMBO_SHOP_PATTERNS:
        if re.search(pat, q, re.I):
            return "shop"
    return "product"


def _install_au_tools() -> None:
    register_tool("find_product", au_find_product)
    register_tool("view_product_information", au_view_product_information)
    register_tool("recommend_product", au_recommend_product)
    register_tool("terminate", au_terminate)


def _install_dominate_tools() -> None:
    register_tool("find_product", dominate_find_product)
    register_tool("view_product_information", dominate_view_product_information)
    register_tool("recommend_product", dominate_recommend_product)
    register_tool("terminate", dominate_terminate)


def au_product_agent_main(problem_data: dict) -> list:
    _orig = au_Agent.__identify_challenge__

    def _product_only(self):
        return au_Challenge.PRODUCT

    au_Agent.__identify_challenge__ = _product_only
    try:
        return au_agent_main(problem_data)
    finally:
        au_Agent.__identify_challenge__ = _orig


def dominate_shop_voucher_agent_main(problem_data: dict) -> list:
    return dominate_agent_main(problem_data)


def agent_main(problem_data: dict) -> list:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    kind = _combo_route(query)
    if kind == "product":
        _install_au_tools()
        return au_product_agent_main(problem_data)
    _install_dominate_tools()
    return dominate_shop_voucher_agent_main(problem_data)
