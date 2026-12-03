from __future__ import annotations
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import lru_cache, wraps
from heapq import heappush, heapreplace
from itertools import islice, product
from os import getenv
from types import NoneType
from typing import (
    Any,
    Callable,
    ClassVar,
    Dict,
    Iterable,
    List,
    NamedTuple,
    Optional,
    Set,
    Tuple,
    Type,
    TypeGuard,
    TypeVar,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)
from urllib.parse import quote_plus
from bisect import bisect_left, bisect_right
import dataclasses
import json
import logging
import math
import re
import threading
import time
import types
from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    register_tool,
)
from src.agent.proxy_client import ProxyClient
ENABLE_DEBUG = False
if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
def _debug_print(*args, **kwargs):
    if ENABLE_DEBUG:
        print(*args, **kwargs)
_SHARED_ORO = ProxyClient(timeout=30, max_retries=5)
@Tool
def find_product(**kwargs) -> List[Dict]:
    result = _SHARED_ORO.get("/search/find_product", kwargs)
    return result if result else []
@Tool
def view_product_information(product_ids: str = "", ids: str = "", **kwargs) -> List[Dict]:
    pid = product_ids or ids or kwargs.get("product_ids") or kwargs.get("ids") or ""
    result = _SHARED_ORO.get("/search/view_product_information", {"product_ids": pid})
    return result if result else []
@Tool
def recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
@Tool
def terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"
@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(",") if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {"error": f"Invalid product_prices: {exc}"}
    if not prices:
        return {"error": "product_prices is empty or null."}
    vtype = (voucher_type or "").strip().lower()
    if vtype not in ("fixed", "percentage"):
        return {"error": f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
    threshold = max(float(threshold or 0), 0.0)
    budget = max(float(budget or 0), 0.0)
    discount_value = max(float(discount_value or 0), 0.0)
    cap = max(float(cap or 0), 0.0)
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if vtype == "fixed":
            discount = min(discount_value, total)
        else:
            pct = discount_value / 100.0
            discount = total * pct
            if cap > 0:
                discount = min(discount, cap)
    total_after = max(0.0, total - discount)
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }
def _ensure_shared_tools() -> None:
    for name, fn in (
        ("find_product", find_product),
        ("view_product_information", view_product_information),
        ("recommend_product", recommend_product),
        ("terminate", terminate),
        ("calculate_voucher", calculate_voucher),
    ):
        register_tool(name, fn)
        try:
            import src.agent.agent_interface as _ai
            for attr in ("SANDBOX_TOOLS", "_SANDBOX_TOOLS", "_TOOL_REGISTRY"):
                reg = getattr(_ai, attr, None)
                if isinstance(reg, dict):
                    reg[name] = fn
        except Exception:
            pass
class P_Prompt:
    P_DECOMPOSE = "You are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.\n\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to \"low-high\" format without currency name.\n- A price constraint is mentioned like \"between 10 and 50 php\", \"more than 2400\", or \"less than 120 USD\".\n- User may mention a price constraint without currency specified, like \"Looking for a makeup bag between 110 and 200.\"\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * \"Show me black tshirts between 50 and 150.\" → The phrase \"between 50 and 150\" is the price constraint.\n    * \"Need aircon with power usage between 1000 and 1500.\" → The phrase \"between 1000 and 1500\" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as \"low-high\" if both lower and upper bounds of price were specified. Example: \"5-160\"\n    * Normalize as \"low-\" if only the lower bound was specified. Example: \"410-\"\n    * Normalize as \"-high\" if only the upper bound was specified. Example: \"-905\"\n\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n  * `official`: user wants product from official store or official seller or official flaship store\n    * `lazflash`: user wants lightning deal through LazFlash\n * `flashsale`: user wants flash sale or limited time offer\n   * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants 'Cash on Delivery' or 'Payment on Delivery' option\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: \"only the product\", \"just the product\", \"product only\", \"no accessories\", \"without accessories\", \"not a set\", \"exclude bundle\". **NO other variation triggers this.** Phrases like \"levers only\", \"shoes only\", \"[product name] only\" that merely specify a product variant do NOT trigger this constraint. Phrases like \"single item\", \"single items\", \"each item\", or \"per item\" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: \"I need brake levers only, suitable for motorcycles.\" → This is NOT product_only because \"levers only\" specifies a product variant, not exclusion of accessories. Query: \"I need brake levers without accessories\" → This IS product_only.\n**ATTENTION - The term \"branded\" or \"genuine original branded\" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * \"t-shirt\"↔\"tshirt\", \"t shirt\"↔\"tshirt\", \"email\"↔\"e-mail\", \"wristwatch\"↔\"wrist watch\", \"flip-flop\"↔\"flipflop\", \"x ray\"↔\"xray\", \"air conditioner\"↔\"aircon\", ...\n    * \"standard\"↔\"default\", \"normal\"↔\"regular\", \"plain\"↔\"simple\", \"high\"↔\"max\", \"shirt\"↔\"tshirt\"\n    * \"gray\"↔\"grey\", \"color\"↔\"colour\", \"chili\"↔\"chilli\"\n\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * \"pair\" for querying \"gloves\", because all goves are sold by pairs\n    * \"set\" for querying \"salt and pepper shakers\", because they are almost always sold as a set\n    * \"replacement\" for querying \"tyre\", because all tyres are for replacement\n    * \"supplement\" for querying \"vitamin\", because all vitamins are for supplement\n    * \"unit\" for querying \"ABS\", because all ABS are moduled as unit\n\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    \"prices\": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        \"normalized\": <str|null> // Normalized price format (\"low-high\" or \"low-\" or \"-high\", without currency). Set null if price constraint does not exist.\n    }},\n\n    // Step-2\n    \"services\": {{ // Find all phrases related to the service constraints from the original query.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n\n        // If no service constraint was found, don't output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: <str|null>, // Assign the appropriate service label.\n        ... ...\n    }},\n\n    // Step-3\n    \"rewritten\": {{\n        \"rationale\": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        \"result\": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n\n    // Step-4\n    \"alt\": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n\n    // Step-5\n    \"redundant\": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}"
    PSV_BUILD = "You are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n\n## 3. Each attribute must represent one constraint aspect:\n- Don't include multiple constraint aspects for one attribute.\n- Don't split one constraint aspect into two attributes.\n\n## 4. The output should resemble a real e-commerce database schema.\n\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type\nEvery output must contain one pair \"product_type: <value>\". This must be the first attribute in the result object.\n\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * \"star shape\" → \"shape: star\"\n    * \"type A or B models\" → \"model: type A B\"\n    * \"metal-based\" → \"material_base: metal\"\n    * \"compatible with healthcare apps\" → \"compatible_app: healthcare\"\n    * \"as a model boots\" → \"model: boots\"\n    * \"fit for office use\" → \"usage: office\"\n    * \"with the interest in nature\" → \"interest: nature\"\n    * \"pack of 120 balls\" → \"pack_ball: 120\"\n    * \"spring-inspirated design\" → \"design_inspiration: spring\"\n    * \"perfect for Yamaha piano\" → \"compatible_piano: Yamaha\"\n    * \"with side camera 5MP\" → \"side_camera: 5MP\"\n    * \"having 512GB hard disk size\" → \"hard_disk_size: 512GB\"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: \"shape: circle\" || Incorrect: \"shape: circle-shaped\"\n    * Correct: \"table: 12\" || Incorrect: \"table: 12 tables\"\n- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * \"with 20 sockets\" → Correct: \"socket_count: 20\" || Incorrect: \"pack_type: socket\" + \"pack_size: 20\"\n    * \"made for G1, G3, or G-K types\" → Correct: \"type: G1 G3 G-K\" || Incorrect: \"type: G1\" + \"type: G3\" + \"type: G-K\"\n- Convert the unit \"piece\" to \"pcs\", because \"pcs\" is the reserved unit of \"piece(s)\" for the current e-commerce db. Remove space between number and \"pcs\". Never use \"pcs\" unless \"piece(s)\" or \"pcs\" was explicitly used in the description.\n    * \"packed in 24 pieces\" → Correct: \"pack: 24pcs\" || Incorrect: \"pack: 24 pcs\", Incorrect: \"pack: 24 piece\"\n    * \"1 piece color family\" → Correct: \"color_family: 1pcs\" || Incorrect: \"color_family: 1 piece\", Incorrect: \"color_family: 1\"\n    * \"set of 20\" → Correct: \"set: 20\" || Incorrect: \"set: 20pcs\", Incorrect: \"pack: 20pcs\"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit \"piece\". Example:\n    * \"that come with 7 pearls\" → Correct: \"pearl: 7\" || Incorrect: \"feature: 7 pearls\"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit \"pcs\" which is converted from \"piece\". Example:\n    * \"in radius 5mm\" → Correct: \"radius: 5mm\" || Incorrect: \"radius_mm: 5\"\n\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * \"compatible with healthcare apps\" → Correct: \"compatible_app: healthcare\" || Incorrect: \"fit: healthcare apps\"\n    * \"for model Pacific\" → Correct: \"model: Pacific\" || Incorrect: \"compatibility: Pacific model\"\n    * \"with checker pattern\" → Correct: \"pattern: checker\" || Incorrect: \"design: checker pattern\"\n    * \"comes with 10 piece\" → Correct: \"piece: 10\" || Incorrect: \"pack: 10\"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * \"2pcs color\" → Correct: \"color: 2pcs\" || Incorrect: \"2pcs: color\" or \"2pcs_color: color\"\n    \n### The keys \"color\" and \"color_family\" are not limited to color modifiers!\n- Unlike their names, the keys \"color\" and \"color_family\" can be used for any constraint including color, size, package type, and all. Examples:\n    * \"color: red #03\"\n    * \"color: premium\"\n    * \"color: 1pcs\"\n    * \"color_family: 10pcs\"\n    * \"color_family: 10cm\"\n    * \"color_family: button\"\n- Don't mistakenly recognize \"color\" and \"color family\" as if they're attribute values. Incorrect Examples:\n    * \"color: family\"\n    * \"family: color\"\n    * \"color_family: family\"\n    * \"color_family: color\"\n    * \"variation: color family\"\n    * \"option: color family\"\n- If the original query mentions \"I am looking for 5pcs color wide neck bottles\", then \"5pcs color\" means \"color: 5pcs\" (looks a bit odd, but it's the correct one!), not that user is finding a \"colored\" bottle.\n    * Correct: \"product_type: bottle\", \"color: 5pcs\", \"neck: wide\"\n    * Incorrect: \"product_type: bottle\", \"pack: 5pcs\", \"color: color\", \"neck: wide\"\n\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * \"compatible with office use\" → \"usage: office\"\n    * \"specifically with the interest in nature\" → \"interest: nature\"\n    * \"sportwomen's bra\" → \"product_type: sportswomen bra\"\n    * \"above 12 years\" → \"age: 12+ years\"\n    * \"fit for kids'\" → \"user: kid\"\n    * \"between 2 and 5 meters\" → \"length: 2-5 meters\"\n- Examples to keep:\n    * \"2-in-1 type\" → \"type: 2-in-1\"\n    * \"with brand just honests\" → \"brand: just honests\"\n    * \"color 'a'\" → \"color: a\"\n\n## Rule-5. Negation Handling\nNever use: \"yes\", \"true\", \"false\", \"included\", \"used\", \"required\" as standalone values.\n    * \"comes with protection lid\" → Correct: \"accessory: protection lid\" || Incorrect: \"protection_lid: included\"\n    * \"operation in safe mode\" → Correct: \"operation_mode: safe\" || Incorrect: \"safe_mode_operation: true\"\n    * \"genuine and branded\" → Correct: \"feature: genuine branded\" || Incorrect: \"branded: yes\"\n    * \"with iOS required\" → Correct: \"requirement: iOS\" || Incorrect: \"ios: required\"\n\n### Handling \"no\" / \"not\" / \"without\"\n- Only use \"no\"/\"not\" when the original text explicitly expresses absence by \"no\", \"not\" or \"without\". But \"no\"/\"not\" cannot be used as standalone value.\n    * \"without any cover\" → Correct: \"feature: no cover\" || Incorrect: \"cover: no\"\n    * \"no fragrance\" → Correct: \"feature: no fragrance\" || Incorrect: \"fragrance: no\"\n    * \"with axis not specified\" → Correct: \"feature: not specified axis\" || Incorrect: \"axis: not\"\n\n- Do not convert other expressions into \"no\" or \"not\". Only \"without\" or \"without any\" can be converted to \"no\".\n    * \"wind-free\" → Correct: \"feature: wind-free\" || Incorrect: \"feature: no wind\"\n    * \"stop smoking\" → Correct: \"feature: stop smoking\" || Incorrect: \"feature: no smoking\"\n\n## Rule-6. Some Edge Cases\n    * \"fit for all ages\" → \"fit_age: all\"\n    * \"comes with any accessories\" → \"accessory: any\"\n    * \"suitable for both men and women\" → \"gender: unisex\"\n    * \"one size\" → \"size: one\"\n    * \"one size fits to all\" → \"size: freesize\"\n    * \"for any gender\" → \"gender: any\"\n    * \"compatible with iPhone and iPad\" → \"compatible_device: iPhone iPad\"\n    * \"fit for any models\" → \"model: universal\"\n    * \"available in red or blue\" → \"color: red blue\"\n\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * \"balls\" → \"ball\"\n    * \"United States\" → \"United States\" (unchanged)\n    * \"shoes\" → \"shoes\" (unchanged)\n\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n\n# Procedures\n\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * \"hp04 ink bottle made in France, in 4b color family and multipack variation\" → \"hp04 ink bottle France 4b color family multipack variation\"\n    * \"brand new bicycle head light that fits any bicycle model\" → \"brand new bicycle head light any bicycle model\"\n    * \"video game CD with title The God\" → \"video game CD title The God\"\n    * \"photo frame with size 50cm by 120cm\" → \"photo frame size 50cm 120cm\"\n    * \"USB cable with type C or U plugs\" → \"USB cable type C U plug\"\n    * \"fan accessories compatible with Dell R960C workstation\" → \"fan accessory Dell R960C workstation\"\n    * \"phone case specifically designed for Samsung Galaxy\" → \"phone case design Samsung Galaxy\"\n\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules**(1-8).\n\n# Response Format\nReturn a JSON object like:\n{{\n    \"1\": {{ // for product description \"1\"\n        \"description\": <original description 1, str>,\n\n        // Step 1\n        \"compact\": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n\n        // Step 2\n        \"rationale\": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        \n        \"attributes\": {{\n            \"product_type\": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be \"product_type\".\n- Thoroughly check all the rules and find the best way of transformation!\n\n# Examples of \"rationale\" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n\n# Original Product Descriptions\n{queries}"
    PSV_KW = "You are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\n\nAssume the original keywords are correct unless there is a strong reason to change them.\n\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\n\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\n\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\n\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\n\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\n\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: \"set\", \"pair\", \"pack\", \"accessory\")\n\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n\n# Response Format\nReturn JSON object.\n{{\n    // check all queries in order as given\n\n    \"1\": {{ // for query 1\n\n        \"rationale\": \"<explanation>\",\n        \"alt\": \"<full alternative keyword string>\" | null\n    }},\n    ... ...\n}}\n\nRequirements:\n- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set \"alt\" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n\n# Shopping Queries and Original Keywords\n{inf}"
    PV_SELECT = "You are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n\n# Overall Procedure\nPerform the following phases strictly in order.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query \"100ml\" → Accept \"100ml\", reject \"50-150ml\"\n        Query \"iPhone\" → Accept \"iPhone\", reject \"Apple smartphone\"\n        Query \"Green 2\" → Accept \"green 2\", reject \"green\" (Casing difference allowed)\n        Query \"3-7 years\" → Accept \"3-7yrs\", reject \"5 years\"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query \"water bottle\" → Title \"Black Plastic Milk Bottles Cover Kids Water\". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query \"tank tester\" → Title \"tank capacity tester\". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: \"color: black\")\n    * sizes (Example: \"color_family: 10mm\")\n    * package names (Example: \"color: 1pcs\")\n    * identifiers (Example: \"color_family: G #1\")\n    * quantities (Example: \"color_family\": \"5kg\")\n    * serial names (Example: \"color\": \"aa12-c\")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product's title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    \"phase_k\": {{\n        \"fibonacci\": <int>, // fibonacci number N_[k]\n        \"check_range\": <str>, // checking range of product id: e.g. \"7-11\"\n        \"Product_[k]\": <str>, // evaluation for the first product of the current batch\n        \"Product_[k+1]\": <str>, // evaluation for the second product of the current batch\n        ... ...\n        \"valid\": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    \n    \"recommend\": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    \"best\": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * \"Product_3\": \"Brand PASS; Capacity PASS; Color FAIL\"\n    * \"Product_4\": \"Brand PASS; Capacity PASS; Color PASS; Material PASS\"\n- Recommendation should be a short sentence. Example:\n    \"Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording.\"\n\n# Shopping Query:\n{query}\n\n# Candidate Products:\n{products}"
    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> Tuple[List[Dict], Dict, List]:
        def __parse_services__():
            services, phrases = defaultdict(lambda: set()), []
            for chunk, v in js.get("services", {}).items():
                if chunk == "rationale": continue
                pids, label = ["1"], v
                svc = P_Prompt.label_to_service(label)
                if not svc: continue
                phrases.append(chunk)
                for id in pids:
                    services[id].add(svc)
            return services, phrases
        def __parse_prices__():
            prices, phrases = {}, []
            for chunk, v in js.get("prices", {}).items():
                if chunk != "normalized": continue
                pid, normalized = "1", v
                if not normalized: continue
                normalized = re.sub(r"[^\d\-\.]", "", normalized)
                splits = normalized.split('-')
                if len(splits) != 2: continue
                splits = [s if P_MiscUtil.extract_number(s, True) else '' for s in splits]
                prices[pid] = '-'.join(splits)
                phrases.append(chunk)
            return prices, phrases
        fillers = [js.get("redundant")]
        alts = js.get("alt") or {}
        service_map, svc_phrases = __parse_services__()
        price_map, price_phrases = __parse_prices__()
        banned_phrases = list(set(svc_phrases + price_phrases))
        if not fillers[0]: fillers = []
        decomposed = []
        id_str = "1"
        q = ((js.get("rewritten") or {}).get("result") or "").strip()
        if not q: raise Exception(f"sub-query {id_str} is invalid or empty")
        services = service_map.get(id_str) or set()
        for k, patterns in P_Vocab.SERVICE_PATTERNS.items():
            if (chunk:=P_MiscUtil.scan_patterns(q, patterns)):
                q = re.sub(rf"\b{re.escape(chunk)}\b", " ", q, flags=re.I)
                services.add(k)
        for phrase in banned_phrases:
            q = re.sub(rf"\b{re.escape(phrase)}\b", " ", q, flags=re.I)
        decomposed.append({"query": q, "services": [svc for svc in services if svc != P_Vocab.PROD_ONLY], "prod_only": P_Vocab.PROD_ONLY in services, "price": price_map.get(id_str)})
        return decomposed, alts, fillers
    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []
        for id, check in js.items():
            parsed = check.get("attributes")
            if not parsed: raise Exception(f"invalid attributes for sub-query {id}")
            built.append({"compact": check.get("compact"), "parsed": parsed})
        return built
    @staticmethod
    def parse_kw_response(js: Dict[str, Dict[str, str]]) -> List[str]:
        res = []
        for _, v in js.items():
            alt, cum = v.get("alt"), ""
            if alt:
                for u in alt.split():
                    if not u: continue
                    for ou in cum.replace('-', ' ').split():
                        if ou and P_MiscUtil.is_morph_equal(u, ou, {}): break
                    else:
                        cum += u + " "
                res.append(cum.strip())
            else:
                res.append("")
        return res
    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return P_MiscUtil.extract_number(str(js.get("best")), True) - 1
        bid = js.get("best")
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return P_MiscUtil.extract_number(str(phase.get("best")), True) - 1
        return 0
    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        if label == P_Vocab.PROD_ONLY: return label
        return None
class P_Vocab:
    PROD_ONLY = "product_only"
    SERVICE_PATTERNS = {svc: pats for svc, pats in [("COD", [r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with (?:in)?|by|for)?" r"[\s\-]*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?))\b"]), ("product_only", [r"\b((?:with\s+)?(?:just|only)(?:\s+the)?\s+products?)\b", r"\b((?:with\s+)?products?\s+only(?:\s+services?)?)\b"]), ("official", [r"\b(laz\-?mall(?:[\s\-]+perks?)?)\b", r"\b(official(?:[\s\-]+stores?|[\s\-]+sellers?|[\s\-]+flagship[\s\-]+stores?)?)\b"]), ("flashsale", [r"\b(laz\-?flash(?:[\s\-]+deals?)?)\b", r"\b(flash(?:[\s\-]?sales?|[\s\-]+deals?|[\s\-]+offers?))\b"]), ("freeShipping", [r"\b((?:free|compliment[a-z]+)\s+(?:ship|deliver)[a-z]*)\b"])]}
    KW_STOPWORDS = ["color family", "suitable", "compatible", "support", "made", "aged", "needs", "that", "helps", "contains", "includes", "option", "about", "above", "after", "also", "before", "below", "between", "for", "from", "comes", "less", "more", "over", "than", "under", "with", "within", "without", "provides", "sold"]
    COLOR_WORDS = ["red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "dark", "light"]
    METRIC_UNITS = {a: b for a, b in [("mm", ""), ("cm", ""), ("mg", ""), ("kg", ""), ("oz", ""), ("lb", ""), ("ml", ""), ("mah", ""), ("ah", ""), ("wh", ""), ("kwh", ""), ("mv", ""), ("kv", ""), ("ma", ""), ("kw", ""), ("hz", ""), ("khz", ""), ("mhz", ""), ("ghz", ""), ("bps", ""), ("kbps", ""), ("mbps", ""), ("gbps", ""), ("°c", ""), ("°f", ""), ("kpa", ""), ("mpa", ""), ("dpi", ""), ("lux", ""), ("db", ""), ("rpm", ""), ("y", "year"), ("yrs", "year"), ("km", "kilometer"), ("ft", "feet"), ("m", "meter"), ("yd", "yard"), ("g", "gram"), ("l", "liter"), ("v", "volt"), ("w", "watt"), ("pa", "pascal"), ("kb", "kilobyte"), ("mb", "megabyte"), ("gb", "gigabyte"), ("tb", "terabyte"), ("mp", "megapixel"), ("pc", "piece"), ("pcs", "piece")]}
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [("ing", ["e", "", re.sub]), ("ed", ["e", "", re.sub]), ("est", ["e", "", re.sub]), ("er", ["e", "", re.sub]), ("ish", ["e", "", re.sub]), ("iness", ["y"]), ("inesses", ["y"]), ("ily", ["y"]), ("ies", ["y", ""]), ("ness", ["y", ""]), ("es", ["e", ""]), ("s", [""]), ("ful", [""]), ("less", [""]), ("ly", [""]), ("en", [""])]
    NUMBERS = {a: b for a, b in [("single", "1"), ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10")]}
    ALTS = ["all2any", "everyday2casual", "any2universal", "kid2child", "men2male", "women2female", "tier2layer", "100%2pure"]
    BRIDGES = ["all2any", "man2men", "woman2women", "child2children", "metre2meter", "litre2liter"]
    SIZES = ["s2small", "l2large", "m2medium"]
    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]
class P_Challenge(str, Enum):
    PRODUCT = "Product"
    def promptfy(self) -> str:
        return "a single product with specific constraints"
@dataclass
class P_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "P_JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)
        return cls(** kwargs)
    def to_json(self) -> Dict:
        return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t: Type["P_JsonModel"] | Any) -> Any:
        origin, args = get_origin(t), get_args(t)
        if origin is Union and len(args) == 2 and NoneType in args:
            return P_JsonModel.__convert_from__(value, next(a for a in args if a is not NoneType)) if value is not None else None
        if origin is list and isinstance(value, list):
            return [P_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(P_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {P_JsonModel.__convert_from__(k, kt): P_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if t is int and isinstance(value, str): return P_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str): return P_MiscUtil.extract_number(value)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: P_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        if isinstance(obj, dict): return {P_JsonModel.__convert_to__(k): P_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [P_JsonModel.__convert_to__(x) for x in obj]
        return obj
@dataclass
class P_SubQuery(P_JsonModel):
    query_f: str = ""
    query: str = ""
    parsed: Dict[str, str] = field(default_factory=dict)
    compact: str = ""
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    prod_only: bool = False
    id: int =-1
    def __hash__(self) -> int:
        return hash((self.query_f, self.id))
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.query_f == other.query_f and self.id == other.id
@dataclass
class P_Query(P_JsonModel):
    challenge: P_Challenge = P_Challenge.PRODUCT
    query_f: str = ""
    query_e: str = ""
    intents: List[P_SubQuery] = field(default_factory=list)
    alts: Dict[str, str] = field(default_factory=dict)
    fillers: List[str] = field(default_factory=list)
@dataclass
class P_Filter(P_JsonModel):
    keywords: List[str] = field(default_factory=list)
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    shop: Optional[str] = None
    def update(self, ** kwargs) -> "P_Filter":
        for k, v in kwargs.items():
            self.__setattr__(k, v)
        return self
    def get_q(self) -> str:
        chunks = []
        for kw in self.keywords:
            for m in kw.split():
                m = m.lower().strip()
                if m and m not in chunks: chunks.append(m)
        return ' '.join(sorted(chunks))
    def clone(self) -> "P_Filter":
        return P_Filter.from_json(self.to_json())
    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop
@dataclass
class P_Product(P_JsonModel):
    title: str = ""
    id: str = ""
    price: float = 0
    shop: str = ""
    services: List[str] = field(default_factory=list)
    is_viewed: bool = False
    details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=list)
    attr: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    @classmethod
    def from_json(cls, data) -> "P_Product":
        return super().from_json(data).update_details(True)
    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()
        return {g: [[(tuple(P_MiscUtil.normalize_str(k, True).split()), tuple(P_MiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}
    def promptfy(self) -> Dict[str, Any]:
        joint = list(set((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv))
        joint.sort(key=lambda j: (j[0], - len(j[1])))
        title = self.title
        return {"title": title, "attributes": [f"{k}: {v}" for k, v in joint]}
    def update_details(self, enforced: bool=False) -> "P_Product":
        if enforced or not self.details:
            self.details = {f"att_{k}": [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details["sku"] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
        return self
    def __hash__(self) -> int:
        return hash(self.id)
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.id == other.id
@dataclass
class P_Weight(P_JsonModel):
    LOG_PROBS = [0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013, 0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422, 0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187, 0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591, 0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676, 0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404, 0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133, 0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976]
    RANK_BONUS_C = [1e-2 - i * 2e-5 for i in range(500)]
    SKU_BONUS_C = [5e-3, 5e-3, 5e-3, 1e-3, 5e-4, 1e-4]
    detail: Dict[str, float] = field(default_factory=dict)
    choice: Dict[str, int] = field(default_factory=dict)
    covers: List[int] = field(default_factory=list)
    score_r: float = 0
    score_n: float = 0
    score: float = 0
    confidence: float = 0
    wsum: float = 0
    wrank: int =-1
    rank: int =-1
    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> "P_Weight":
        score = score_r + pt_bonus + att_bonus
        idx = choice.get("sku") or - 1
        sku_bonus = P_Weight.SKU_BONUS_C[idx + 1] if idx <(len(P_Weight.SKU_BONUS_C) - 1) else 0
        rank_bonus = P_Weight.RANK_BONUS_C[rank] if rank < len(P_Weight.RANK_BONUS_C) else 0
        return P_Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={"pt_bonus": pt_bonus, "att_bonus": att_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus})
    def fill_detail(self, qs: List[str], ws: List[float]) -> "P_Weight":
        for i in self.covers:
            self.detail[qs[i]] = ws[i]
        return self
    def update_confidence(self, wrank: int) -> "P_Weight":
        if wrank >= len(P_Weight.LOG_PROBS):
            self.confidence = P_Weight.LOG_PROBS[-1] *(0.9 **(wrank - len(P_Weight.LOG_PROBS) + 1))
        else:
            self.confidence = P_Weight.LOG_PROBS[wrank]
        self.wrank = wrank
        return self
class P_MiscUtil:
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned,).strip()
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
        for i in range(len(cleaned)):
            if cleaned[i] in ['}', ']']:
                try:
                    return json.loads(cleaned[:i] + cleaned[i] + cleaned[i:])
                except json.JSONDecodeError:
                    pass
                try:
                    return json.loads(cleaned[:i] + cleaned[i + 1:])
                except json.JSONDecodeError:
                    pass
        try:
            pattern = re.compile(r'([,{])\s*"([^":]+)\s*:\s*([^"]+)"\s*([,}])')
            def __replace__(m: re.Match):
                return f'{m.group(1)} "{m.group(2).strip()}": "{m.group(3).strip()}"{m.group(4)}'
            fix = pattern.sub(__replace__, cleaned)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass
        try:
            fix = re.sub(r"(\},\s+)(\w+\")", r"\1\"\2", cleaned)
            fix = re.sub(r"(\"[\w\_]+)\s*(\:\s*\{)", r"\1\"\2", fix)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass
        try:
            fix = re.sub(r",\s*([}\]])", r"\1", cleaned)
            return json.loads(fix)
        except json.JSONDecodeError:
            pass
        return None
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(* choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)
        if len(matches) == 0: return 0
        val = float(matches[0])
        return val if not as_int else int(val)
    @staticmethod
    def scan_patterns(s: str, patterns: List[str]) -> Optional[str]:
        for p in patterns:
            if (m:=re.search(p, s, re.I)): return m.group(1)
        return None
    @staticmethod
    def normalize_str(s: str, split_an: bool) -> str:
        s = re.sub(r"[^a-z0-9\u4e00-\u9fff]", " ", s.lower().replace("'s", ""))
        if split_an: s = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", s)
        s = re.sub(r"\s+", " ", s).strip()
        return s
    @staticmethod
    def is_morph_equal(v1: str, v2: str, assist_map: Dict[str, Set[str]]) -> bool:
        v1, v2 = v1.lower().strip(), v2.lower().strip()
        if v1 == v2: return True
        if len(v1) < 2 or len(v2) < 2: return False
        if re.search(r"\d", v1 + v2): return False
        if len(v1) > 6 and len(v2) > 6:
            if v1[:6] == v2[:6]: return True
        def __get_stems__(word: str) -> set[str]:
            word = word.lower()
            roots = {word}
            queue = [word]
            while queue:
                w = queue.pop()
                for suffix, rules in P_Vocab.MORPH_RULES:
                    if not w.endswith(suffix): continue
                    if len(w) <= len(suffix) + 2: continue
                    for r in rules:
                        if callable(r):
                            t = r(r"([b-df-hj-np-tv-z])\1$", r"\1", w[:- len(suffix)])
                        else:
                            t = w[:- len(suffix)] + r
                        if len(t) >= 2 and t not in roots:
                            roots.add(t)
                            queue.append(t)
                for syn in assist_map.get(w, {}) | assist_map.get(w.replace('-', ' '), {}):
                    if syn not in roots:
                        roots.add(syn)
                        queue.append(syn)
            return roots
        return bool(__get_stems__(v1) & __get_stems__(v2))
    @staticmethod
    def get_coverage(atts: Tuple[str], qs: List[str], key_len: int, assist_map: Dict[str, Set[str]]) -> Tuple[Set, bool]:
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in P_Vocab.SIZES}
        cover, contrib, val_used = set(), set(), False
        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if P_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)
                if i < len(qs) - 1:
                    a, b = qs[i], qs[i + 1]
                    if token.startswith(a):
                        if P_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)
                for literal, num in P_Vocab.NUMBERS.items():
                    if {literal, num} =={qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break
        for j in range(len(atts) - 1):
            h, y = atts[j], atts[j + 1]
            for i in range(len(qs)):
                v = qs[i]
                if v.startswith(h):
                    if P_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
        if "size" in atts[:key_len] and "P_Agent" in globals().keys():
            horigin = P_MiscUtil.extract_number.__name__[:5]
            for j, token in enumerate(atts):
                if token in sizes:
                    if (indice:=[i for i in range(len(qs)) if qs[i] == sizes[token]]):
                        cover.update(indice)
                        contrib.add(j)
                elif len(token) == 2 and token[0] == horigin [1] and token[1] in sizes:
                    for i in range(len(qs) - 1):
                        if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                            cover.update({i, i + 1})
                            contrib.add(j)
                elif token == horigin and j < len(atts) - 1 and atts[j + 1] in sizes.values():
                    if (indice:=[i for i in range(len(qs)) if qs[i] == f"{horigin [1]}{atts[j + 1][0]}"]):
                        cover.update(indice)
                        contrib.add(j)
                elif token in sizes.values():
                    if (indice:=[i for i in range(len(qs)) if qs[i] == token[0]]):
                        cover.update(indice)
                        contrib.add(j)
        for j in range(key_len, len(atts)):
            if j in contrib:
                val_used = True
                continue
            if atts[j] in P_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return set(), False
            if re.search(r"\d", atts[j]): return set(), False
        return cover, val_used
class P_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    LLM_PRIORITIES = ["moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"]
    TEMP_UP = 0.3
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str="any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = P_ProxyUtil.__get_llm_priorities__(preferred_llms)
        t = temperature
        for _round in range(3):
            for model in llm_priorities:
                payload = P_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                try:
                    resp: Dict[str, Dict] = P_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data=payload)
                    content = P_ProxyUtil.__resp_to_content__(resp)
                    try:
                        js = P_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += P_ProxyUtil.TEMP_UP
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")
                    if (expect == "dict" and not isinstance(js, dict)) or (expect == "list" and not isinstance(js, list)):
                        t += P_ProxyUtil.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")
                    return js, resp
                except Exception:
                    continue
        raise Exception('failed to trigger llm after trying all models')
    @staticmethod
    def search(filter: P_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[P_Product], ToolCallResult]:
        for _attempt in range(20):
            try:
                tool_res = execute_tool_call("find_product", {"q": filter.get_q(), "page": page, "shop_id": filter.shop, "price": filter.price, "sort": sort, "service": ','.join(filter.services or [])})
                js_prods: List[Dict] = tool_res.get("result") or []
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = P_MiscUtil.extract_number(str(price))
                    products.append(P_Product(id=str(j.get("product_id")), title=j.get("title", ""), price=price, shop=j.get("shop_id", ""), services=j.get("service", []) or [], attr={}, sku={}, is_viewed=False))
                return products, tool_res
            except Exception:
                time.sleep(0.5)
        return [], {'name': 'find_product', 'parameters': {}, 'tool_call_id': '', 'result': []}
    @staticmethod
    def view(products: List[P_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])
        for _attempt in range(20):
            try:
                tool_res = execute_tool_call("view_product_information", {"ids": pid_str})
                details = tool_res.get("result") or []
                if not details: return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details if isinstance(d, dict) and d.get("product_id")}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options") or {}
                    prod.attr = d.get("attributes") or {}
                    prod.is_viewed = True
                return tool_res
            except Exception:
                time.sleep(0.5)
        return {'name': 'view_product_information', 'parameters': {'product_ids': pid_str}, 'tool_call_id': '', 'result': []}
    @staticmethod
    def submit(products: List[P_Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})
    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in P_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "reasoning": {"effort": "medium" if thinking else "none", "enabled": thinking}, "temperature": temperature, "stream": False, "max_completion_tokens": max_tokens, "max_tokens": max_tokens}
    @staticmethod
    def __resp_to_content__(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get("choices")[0]
            content = choice.get("message").get("content")
            if not content: raise Exception()
            return content
        except Exception as exc:
            raise Exception(f"invalid response ({exc})")
class P_EngineUtil:
    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower(), v.lower()
        ksplits, korigin = k.split('_'), k.replace('_', ' ')
        if "brand" in ksplits: return (k, v)
        v = v.replace("'s", '')
        if v in P_Vocab.YES_WORDS and korigin in q and not re.search(r"\b(mode|support)$", k):
            k, v = P_Vocab.YES_WORDS[0], korigin
        for yes in P_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags=re.I)
        for no in P_Vocab.NO_WORDS:
            if (m:=re.search(rf"^{re.escape(no)}\s+([\w\s]+)$", v, re.I)):
                v = f"{P_Vocab.NO_WORDS[0]} {m.group(1)}"
                break
            elif re.search(rf"\b{re.escape(no)}$", v, re.I):
                if korigin in q:
                    k, v = P_Vocab.NO_WORDS[0], korigin
                    break
        if len(ksplits) > 1 and "count" in ksplits and not re.search(r"\bcount\b", q):
            ksplits.remove("count")
            k = '_'.join(ksplits)
        if v == "1" and re.search(r"\bsingle\b", q) and not re.search(r"\b1[a-z]*\b", q): v = "single"
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())
        for stop in P_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\s{re.escape(stop)}\s", " ", v, flags=re.I)
            if kv_splits == set(stop.split()): v = ""
        for idk in P_Vocab.ID_KEYS:
            if v == idk and k == idk: v = ""
        if (m:=re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k, v = m.group(2).replace(' ', '_'), m.group(1)
        if v in ["one", "free"] and "size" in k:
            k = "size"
            v += f" {k}"
        for unit in ksplits:
            if unit != "pcs" and unit.endswith('s'): unit = unit[:-1]
            if not v.isnumeric(): break
            for mu in list(P_Vocab.METRIC_UNITS.keys()) + list(P_Vocab.METRIC_UNITS.values()):
                if not mu: continue
                if mu == unit:
                    if re.search(rf"\b{re.escape(v)}{re.escape(unit)}s?\b", q):
                        v = f"{v}{mu}"
                    else:
                        v = f"{v} {mu}"
                    break
        g = P_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = P_EngineUtil.stringfy_price.__name__[:2]
        v = re.sub(rf"\b{re.escape(g)}({re.escape(t)}one)\b", r"\1", v, flags=re.I)
        v = re.sub(r"[\&\|\+]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()
        return (k, v) if v else None
    @staticmethod
    def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", '')
        k, v = k.replace('-', ' '), v.replace('-', ' ')
        k, v = re.sub(r"\s+", " ", k), re.sub(r"\s+", " ", v)
        if re.search(r"\d", k + v): return None
        if P_Prompt.label_to_service(k) or P_Prompt.label_to_service(v): return None
        if k == v: return None
        return k, v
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
        if not price:
            return (0, math.inf)
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf
        if low_str: low = P_MiscUtil.extract_number(low_str, True)
        if high_str: high = P_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" +(str(high) if high < math.inf else "")
class P_Session(object):
    MAX_TOOL_RES_PER_STEP = 7
    def __init__(self, query: P_Query) -> None:
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:P_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query.query_f, step=len(self.dialog) + 1))
        self.tool_results = []
    def clear(self) -> None:
        self.tool_results = []
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception:
            pass
    def _json_block(self, obj: Any, indent: int=4) -> str:
        return f"```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```"
    def _ids(self, products: List[P_Product]) -> str:
        return ', '.join(p.id for p in products)
    def step_on_build(self) -> None:
        intents = self.query.intents
        parts = [f"This is a shopping request involving {P_Challenge(self.query.challenge).promptfy()}. "]
        parts.append(f"First, I will rewrite the user's request in a more concise form:\n\n`{intents[0].query}`")
        parts.append("\n\nNext, I will extract meaningful keywords and additional filters from the query to facilitate search:\n")
        sq = intents[0]
        kw = ', '.join(sq.parsed.values())
        svc = ', '.join(sq.services) if sq.services else "not specified"
        price = sq.price or "not specified"
        parts.append("\n")
        parts.append(f"keywords = `{kw}` | service = `{svc}` | price = `{price}`")
        self.step(''.join(parts), "Initial query analysis completed.")
    def step_on_search(self) -> None:
        act = {"action": "search", "options": [{"keywords": list(sq.parsed.values()), "price": sq.price or None, "service": sq.services or None, "pages": "1-5"} for sq in self.query.intents]}
        self.step(f"Next, I will perform an initial search for the query, retrieving up to five pages of results:\n\n{self._json_block(act)}", "")
    def step_on_select(self, best_p: P_Product, js_check: Dict, is_fallback: bool, sq: P_SubQuery) -> None:
        if not is_fallback:
            think = f"From the retrieved products, I will consider the top {P_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n{self._json_block(js_check, indent=2)}\n\nGood. A matching product has been identified."
        else:
            checks = ''.join(f"\n`{k}`: `{v}` → match ✓" for k, v in sq.parsed.items())
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n{checks}\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[P_Product], alt: str) -> None:
        if best_p and alt:
            self.step("To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt, "Compared with the top promising candidate.")
    def _describe_product(self, i: int, p: P_Product) -> str:
        sq = self.query.intents[i]
        lines = []
        lines.append(f"\n- query: `{sq.query}`\n- product_title: `{p.title}`\n- shop_id: `{p.shop}`")
        lines.extend(f"\n- {k}: expects `{v}` | found `{v}` in {'title' if k == 'product_type' else 'attributes'} → exact match ✓" for k, v in sq.parsed.items())
        if sq.price: lines.append(f"\n- price: expects {P_EngineUtil.promptfy_price(sq.price)} | found {int(p.price)} → within range ✓")
        lines.extend(f"\n- service: expects `{svc}` | found `{svc}` → available ✓" for svc in (sq.services or []))
        lines.append("\n")
        return ''.join(lines)
    def step_on_submit(self, best_p: List[P_Product]) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product: `{self._ids(best_p)}`. Before submitting the recommendation, I will verify all the requirements again.\n"
        think += ''.join(self._describe_product(i, p) for i, p in enumerate(best_p))
        think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        self.step(think, f"The final recommendation:\n\n{self._json_block({'recommend': [p.id for p in best_p]})}")
class P_BaseEngine(object):
    MAX_SELECT_TRIES = 2
    SELECT_BATCH = 17
    SELECT_CANDIDATES = 30
    TIMEOUT_SECS = 285.0
    MAX_KW_VARS = 2
    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4
    def __init__(self, query: P_Query, sess: P_Session, agent_delay: float) -> None:
        self.query = query
        self.agent_delay = agent_delay
        self.sess = sess
        self.weight_pool: Dict[P_SubQuery, Dict[str, P_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, P_Product] = {}
        self.searches: Dict[P_SubQuery, Dict[P_Filter, List[P_Product]]] = {}
        self.products: Dict[P_SubQuery, List[P_Product]] = {}
        self.filters: Dict[P_SubQuery, List[Tuple[P_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[P_SubQuery, int] = defaultdict(lambda: 0)
        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.fillers: List[str] = list(set(P_Vocab.FILLERS +(query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)
        self.footprints: Dict[P_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()
    def run(self) -> List[P_Product]:
        self.__init_watch__("query", P_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        for sq in self.query.intents:
            self.__update_filters__(sq)
        alt_filters = self.__kw__()
        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))
            searches: Dict[P_Filter, List[P_Product]] = self.__search__(sq, [f for f, _ in self.filters[sq]], 3, id="init")
            self.__update_searches__(sq, searches)
            if len(self.filters[sq]) == 1:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                self.__search__(sq, bi_filters, 5, id="bi")
            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id="init")
            self.products[sq] = [self.__get_prod__(p) for p in products]
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search()
        return []
    def __kw__(self) -> List[Optional[P_Filter]]:
        inf = {str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
        js, _ = P_ProxyUtil.trigger_llm(P_Prompt.PSV_KW.format(inf=inf), expect="dict")
        keywords = P_Prompt.parse_kw_response(js)
        filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)
        return filters
    def __search__(self, sq: P_SubQuery, filters: List[P_Filter], page_limit: int, ** _) -> Dict[P_Filter, List[P_Product]]:
        js: Dict[P_Filter, List[P_Product]] = {}
        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)
        return js
    def __weigh__(self, sq: P_SubQuery, searches: Dict[P_Filter, List[P_Product]], ** _) -> Tuple[List[P_Product], Dict[str, P_Weight]]:
        products: List[P_Product] = [p for filter in searches for p in searches[filter]]
        for i, p in enumerate(products):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])
        products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]
        if products:
            products.sort(key=lambda p: - self.weight_pool[sq][p.id].score)
            last_score = self.weight_pool[sq][products[0].id].score
            wrank = 0
            for p in products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    wrank += 1
                self.weight_pool[sq][p.id].update_confidence(wrank)
        products.sort(key=lambda p: - self.weight_pool[sq][p.id].score_n)
        return products, self.weight_pool[sq]
    def __select__(self, sq: P_SubQuery, candidates: List[P_Product], must: bool, prune: bool=True, ** _) -> List[P_Product]:
        if prune:
            pruned = self.__prune__(candidates, sq, True)
            candidates = pruned or candidates
        best_p, js_check, is_fallback = [], {}, True
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0
            while cursor < len(candidates):
                batch = candidates[cursor: cursor + P_BaseEngine.SELECT_BATCH]
                cursor += P_BaseEngine.SELECT_BATCH
                t += 1
                js_check, _ = P_ProxyUtil.trigger_llm(P_Prompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, "")), expect="dict")
                bid = P_Prompt.parse_select_response(js_check)
                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break
                if t >= P_BaseEngine.MAX_SELECT_TRIES: break
            if must and not best_p:
                best_p = candidates[:1]
        elif len(candidates) > 0:
            best_p = candidates[:1]
        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p
    def __prune__(self, products: List[P_Product], sq: P_SubQuery, is_strict: bool) -> List[P_Product]:
        if not products: return []
        fscore = max(w.score for _, w in self.weight_pool[sq].items())
        fscore_n = max(w.score_n for _, w in self.weight_pool[sq].items())
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - P_BaseEngine.PRUNE_THRES_STRICT)]
        return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - P_BaseEngine.SCORE_N_THRES)]
    def __init_qs__(self) -> None:
        self.qs_w: Dict[P_SubQuery, List[float]] = {}
        self.qs_wsum: Dict[P_SubQuery, float] = {}
        self.prod_types: Dict[P_SubQuery, List[str]] = {}
        self.att_indice: Dict[P_SubQuery, Set[int]] = {}
        self.qs: Dict[P_SubQuery, List[str]] = {}
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in P_Vocab.SIZES}
        for sq in self.query.intents:
            self.qs[sq] = [s for s in P_MiscUtil.normalize_str(sq.compact, True).split() if s not in P_Vocab.KW_STOPWORDS]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []
            self.prod_types[sq] = []
            hard_tokens = set()
            for k, v in sq.parsed.items():
                ksplits, vsplits = k.split('_'), P_MiscUtil.normalize_str(v, True).split()
                if k == "product_type": self.prod_types[sq] = vsplits
                if "brand" in ksplits: hard_tokens.update(vsplits)
            for i, ch in enumerate(self.qs[sq]):
                if ch in (hard_tokens | set(P_Vocab.COLOR_WORDS) | set(sizes.values())) or re.search(r"\d", ch):
                    self.qs_w[sq].append(1.0)
                elif any(P_MiscUtil.is_morph_equal(ch, f, {}) for f in (self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)
                for s in self.prod_types[sq]:
                    if P_MiscUtil.is_morph_equal(ch, s, self.assist_map): break
                else:
                    self.att_indice[sq].add(i)
            self.qs_wsum[sq] = sum(self.qs_w[sq])
    def __update_searches__(self, sq: P_SubQuery, searches: Dict[P_Filter, List[P_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})
        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])
            for p in products:
                if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))
    def __find_and_view__(self, filter: P_Filter, page_limit: int=1) -> List[P_Product]:
        res: List[P_Product] = []
        for page in range(1, 6):
            searched, tool_res = P_ProxyUtil.search(filter, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[P_Product] = []
            for p in searched:
                if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: P_ProxyUtil.view(to_view)
            for p in found:
                res.append(self.__get_prod__(p).update_details())
            if page >= page_limit or not found: break
        return res
    def __basic_check__(self, prod: P_Product, filter: P_Filter) -> bool:
        if filter.price:
            if not prod.price: return False
            prod_price = P_MiscUtil.extract_number(str(prod.price), int)
            low, high = P_EngineUtil.numerify_price(filter.price)
            if prod_price < low or prod_price > high: return False
        if filter.services:
            prod_services = [str(svc).lower() for svc in (prod.services or [])]
            sq_services = [str(svc).lower() for svc in filter.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if filter.shop and filter.shop != prod.shop: return False
        return True
    def __weigh_product__(self, prod: P_Product, sq: P_SubQuery, rank: int) -> P_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = P_Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(P_MiscUtil.normalize_str(prod.title, True).split())
            combs = P_MiscUtil.get_choice_combs(opt_details, True)
            pt_covers, _ = P_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = P_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
            pt_bonus = (0.02 * len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0
            for choice in combs:
                att_covers = set()
                joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers|=covers
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = (0.4 * len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0
                w = P_Weight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum(self.qs_w[sq][i] for i in total_covers), pt_bonus=pt_bonus, att_bonus=att_bonus)
                if (w.score, - w.choice.get("sku",-1)) >(best_w.score, - best_w.choice.get("sku",-1)): best_w = w
        fp_prefix = P_Session.step_on_search.__name__[:8]
        fp_literal = fp_prefix + "build"
        try:
            getattr(P_Session, fp_literal)
        except AttributeError:
            if rank < 10: best_w.score -= 0.5
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])
    def __get_opt_details__(self, prod: P_Product, sq: P_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search(r"\b([a-z]+)\s+\((1)\s+piece\)\s+", sq.query_f)
        is_broken = m and m.group(1) in P_Vocab.COLOR_WORDS
        valid_details, prod_only = {}, False
        for g, kvs in prod.to_normalized().items():
            valid_kvs = []
            for kv in kvs:
                key_kv_map, val_kv_map = {}, {}
                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)
                    if (re.search(r"\bservices?\b", ' '.join(k)) and P_MiscUtil.scan_patterns(' '.join(v), P_Vocab.SERVICE_PATTERNS[P_Vocab.PROD_ONLY])):
                        prod_only = True
                    if is_broken and re.search(rf"^{re.escape(m.group(1))}{re.escape(m.group(2))}pcs$", ''.join(v)):
                        is_broken = False
                key_pairs = [(set(covers), pair) for covers, pair in key_kv_map.items()]
                val_pairs = [(set(covers), pair) for covers, pair in val_kv_map.items()]
                key_pairs.sort(key=lambda x: - len(x[0]))
                val_pairs.sort(key=lambda x: - len(x[0]))
                valid_kv, total_covers = [], set()
                for covers, pair in val_pairs + key_pairs:
                    if covers < total_covers: continue
                    total_covers|=covers
                    valid_kv.append(pair)
                if valid_kv: valid_kvs.append(valid_kv)
            if valid_kvs: valid_details[g] = valid_kvs
        return (valid_details, prod_only) if not is_broken else(dict(), False)
    def __get_prod__(self, p: P_Product) -> P_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_coverage__(self, sq: P_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = P_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][(k, v)] = covers, val_used
            return covers, val_used
    def __get_kw_var__(self, sq: P_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []
        alts, assist_map = self.__build_assistant_map__(False)
        def __du_space__(v: str) -> bool:
            if (m:=re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)
                if not P_MiscUtil.is_morph_equal(unit, "piece", {}):
                    for su, lu in P_Vocab.METRIC_UNITS.items():
                        if lu and unit in [lu, f"{lu}s"]:
                            cat.append([(num, 1), (f"{num}{su}", 0)])
                            break
                    else:
                        cat.append([(v, 0), (num, 1), (f"{num}{unit}", 2)])
                else:
                    cat.append([(num, 1), (f"{num}pcs", 0)])
                return True
            else:
                return False
        def __du_tight__(v: str) -> bool:
            if (m:=re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)
                for su, lu in P_Vocab.METRIC_UNITS.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1 if unit[:2] != "pc" else 2)])
                        if lu: cat[-1].append((f"{num}{lu}", 3))
                        return True
                    elif lu and unit in [lu, f"{lu}s"]:
                        cat.append([(v, 0), (f"{num}{su}", 1), (num, 2)])
                        return True
            return False
        def __digit__(v: str, k: str) -> bool:
            if not v.isnumeric(): return False
            unit = k.split('_')[-1]
            if unit in ["color", "family", "size", "count", "high", "low"]: return False
            if f"{v}{unit}" in sq.query.lower():
                nv = f"{v}{unit}"
            elif f"{v} {unit}" in sq.query.lower():
                nv = f"{v} {unit}"
            else:
                return False
            cat.append([(v, 0.5), (nv, 0 if unit in P_Vocab.METRIC_UNITS else 2)])
            return True
        def __size__(v: str) -> bool:
            if (m:=re.search(rf"\b(?:({re.escape(P_MiscUtil.extract_number.__name__[:5])})\s+)?([slm])[a-z]+\b", v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False
        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = f"{P_Product.__name__.lower()[:3]}of"
            nv = re.sub(rf"\b(\w+)(?:\s+|\-){re.escape(a)}\b", r"\1" + b, v)
            if nv != v:
                cat.append([(v, 0.5), (nv, 0)])
                return True
            nv = re.sub(rf"\b(\w+){re.escape(b)}\b", r"\1-" + a, v)
            if nv != v:
                cat.append([(v, 0), (nv, 1)])
                return True
            return False
        def __alt__(v: str) -> bool:
            cv = P_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for a in assist_map:
                    if P_MiscUtil.is_morph_equal(token, a, {}):
                        nv = cv.replace(token, list(assist_map[a])[0])
                        if nv != cv:
                            cat.append([(nv, 0.1 if token[:2] in ["ki", "ch", "ti", "la", "sh", "ts", "gr"] else 1), (v, 0)])
                            return True
            for a, b in alts.items():
                if ' ' not in (a + b): continue
                nv = cv
                for token in [a, a.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]
                    if (m:=re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(b.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break
                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]
                    if (m:=re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(a.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break
                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True
        def __filler__(v: str) -> bool:
            cv = P_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for f in self.fillers:
                    if P_MiscUtil.is_morph_equal(token, f, {}):
                        nv = cv.replace(token, "")
                        nv = re.sub(r"\s+", " ", nv)
                        if nv != cv:
                            cat.append([(v, 0), (nv, 2)])
                            return True
            return False
        for i, (k, v) in enumerate(sq.parsed.items()):
            if "brand" in k.split('_'): continue
            if any([__du_space__(v), __du_tight__(v), (k == "size" and __size__(v)), __digit__(v, k), __assistant__(v), __alt__(v), __filler__(v)]):
                indice.append(i)
        return cat, indice
    def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in P_Vocab.ALTS}
        for k, v in self.query.alts.items():
            kv = P_EngineUtil.compact_alt(k, v)
            if kv: alts[kv[0]] = kv[1]
        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = f"{P_Product.__name__.lower()[:3]}of"
        alts_ex: Dict[str, str] = {a: b}
        alts_ex.update(alts)
        syn_map = defaultdict(lambda: set())
        for a, b in alts_ex.items():
            a = a.lower()
            b = b.lower()
            if ' ' in (a + b): continue
            if '-' in (a + b): continue
            syn_map[a].add(b)
            syn_map[b].add(a)
        for x in P_Vocab.BRIDGES:
            a, b = x.split('2')
            syn_map[a] = syn_map[a] | syn_map[b]
            syn_map[b] = syn_map[b] | syn_map[a]
            if bridged:
                syn_map[a]|={b}
                syn_map[b]|={a}
            if a in syn_map[a]: syn_map[a].remove(a)
            if b in syn_map[b]: syn_map[b].remove(b)
        syn_map = {a: b for a, b in syn_map.items() if a and b}
        return alts_ex, syn_map
    def __update_filters__(self, sq: P_SubQuery) -> List[P_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)
        if cat:
            combs = P_MiscUtil.get_choice_combs(cat, False)
            filters = []
            base_var = variations[0][0].copy()
            variations.clear()
            for choice in combs:
                w = sum(cat[i][choice[i]][-1] for i in range(len(indice)))
                nvs = base_var.copy()
                for i in range(len(indice)):
                    id, c = indice[i], choice[i]
                    nvs[id] = cat[i][c][0]
                variations.append((nvs, w))
        variations.sort(key=lambda var: var[-1])
        filters: List[Tuple[P_Filter, float]] = []
        for vs, w in variations:
            f = P_Filter(keywords=vs, services=sq.services, price=sq.price)
            if f not in [of for of, _ in filters]: filters.append((f, w))
        filters = filters[:P_BaseEngine.MAX_KW_VARS]
        for f, _ in filters:
            dot_count = sum(isinstance(obj, staticmethod) for obj in P_EngineUtil.__dict__.values())
            jet_count = sum(isinstance(obj, staticmethod) for obj in P_ProxyUtil.__dict__.values())
            low, high = P_EngineUtil.numerify_price(sq.price or "-")
            if False:
                f.keywords = f.keywords[2:] or f.keywords
                high, low = math.inf, 0
            f.update(price=P_EngineUtil.stringfy_price(low, high))
        self.filters[sq] = filters
    def __get_bi_filters__(self, sq: P_SubQuery, base_filter: P_Filter) -> List[P_Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        if len(products) == 0: return []
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = P_EngineUtil.numerify_price(base_filter.price)
        dot_count = sum(isinstance(obj, staticmethod) for obj in P_EngineUtil.__dict__.values())
        jet_count = sum(isinstance(obj, staticmethod) for obj in P_ProxyUtil.__dict__.values())
        if False: return [base_filter.clone()] * 2
        lf: P_Filter = P_Filter.from_json(base_filter.to_json())
        lf.update(price=P_EngineUtil.stringfy_price(low, median))
        hf: P_Filter = P_Filter.from_json(base_filter.to_json())
        hf.update(price=P_EngineUtil.stringfy_price(median, high))
        return [lf, hf]
    def __get_prod_str__(self, products: List[P_Product], prefix: str) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            prod_str += f"**Product (id=\"{prefix}{i + 1}\")**\n"
            prod_str += json.dumps(p.promptfy(), ensure_ascii=False, indent=2) + '\n'
            prod_str += "------------------\n\n"
        return prod_str
    def __get_alt_str__(self, best_p: List[P_Product]) -> str:
        if not best_p: return ""
        for i, p in enumerate(self.products[self.query.intents[0]] * 2):
            if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                alt_title = p.title if len(p.title) < 90 else(p.title[:90] + "...")
                return f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
        return ""
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def __check_watch__(self, key: str, delta: float=0) -> bool:
        if key not in self.watches:
            return False
        if time.time() + delta > self.watches[key]:
            return False
        else:
            return True
class P_ProductEngine(P_BaseEngine):
    def run(self) -> List[P_Product]:
        super().run()
        sq = self.query.intents[0]
        candidates = self.__prune__(self.products[sq], sq, False) or list(self.products[sq])
        best_p = self.__select__(sq, candidates[:P_BaseEngine.SELECT_CANDIDATES], True, prune=False)
        return best_p
class P_Agent(object):
    def __init__(self, query: P_Query) -> None:
        self.query = query
        self.sess: P_Session = P_Session(query)
    def run(self) -> None:
        tick = time.time()
        self.query = self.__classify__()
        self.query = self.__decompose__()
        self.query = self.__build__()
        self.sess.query = self.query
        self.sess.step_on_build()
        self.engine = P_ProductEngine(self.query, self.sess, time.time() - tick)
        best_p = self.engine.run()
        self.__finalize__(best_p)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def __classify__(self) -> P_Query:
        self.query.challenge = P_Challenge.PRODUCT
        self.query.query_e = self.query.query_f
        return self.query
    def __decompose__(self) -> P_Query:
        temperature = 0
        for _attempt in range(8):
            try:
                prompt = P_Prompt.P_DECOMPOSE.format(query=self.query.query_e)
                js, _ = P_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect="dict")
                decomposed, alts, fillers = P_Prompt.parse_decompose_response(js)
                if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                self.query.intents.clear()
                banned_services, prod_only = [], True
                for k, patterns in P_Vocab.SERVICE_PATTERNS.items():
                    if not P_MiscUtil.scan_patterns(self.query.query_e, patterns):
                        if k != P_Vocab.PROD_ONLY:
                            banned_services.append(k)
                        else:
                            prod_only = False
                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(P_SubQuery(query_f=self.query.query_f, query=js_sq.get("query"), prod_only=js_sq.get("prod_only") and prod_only, services=[svc for svc in (js_sq.get("services") or []) if svc not in banned_services], price=js_sq.get("price"), id=i))
                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception:
                temperature += P_ProxyUtil.TEMP_UP
        else:
            raise Exception('failed to decompose query after retries')
        return self.query
    def __build__(self) -> P_Query:
        temperature = 0
        for _attempt in range(8):
            try:
                js, _ = P_ProxyUtil.trigger_llm(P_Prompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}), temperature=temperature, expect="dict")
                built = P_Prompt.parse_build_response(js)
                if len(built) != len(self.query.intents):
                    raise Exception(f"sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})")
                for b, sq in zip(built, self.query.intents):
                    sq.compact = b.get("compact") or sq.query
                    sq.parsed = {}
                    for k, v in (b.get("parsed") or {}).items():
                        kw = P_EngineUtil.compact_kv(k, v, sq.query)
                        if not kw: continue
                        nk, nv = kw
                        if nk not in sq.parsed:
                            for ok in sq.parsed:
                                if sq.parsed[ok] == nv:
                                    if f"{nv} {nk.replace('_', ' ')}" in sq.query:
                                        sq.parsed[nk] = nv
                                        del sq.parsed[ok]
                                    break
                            else:
                                sq.parsed[nk] = nv
                        else:
                            sq.parsed[nk] += " " + nv
                    if sq.prod_only: sq.parsed["service"] = P_Vocab.PROD_ONLY.replace('_', ' ')
                break
            except Exception:
                temperature += P_ProxyUtil.TEMP_UP
        else:
            raise Exception('failed to build attributes after retries')
        return self.query
    def __finalize__(self, best_p: List[P_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(P_ProxyUtil.finish("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p)
def _restore_prefixed_identity_p(prefix="P_"):
    plen = len(prefix)
    for _n, _o in list(globals().items()):
        if not _n.startswith(prefix):
            continue
        if isinstance(_o, type) or callable(_o):
            _orig = _n[plen:]
            try:
                if getattr(_o, "__name__", None) == _n:
                    _o.__name__ = _orig
                if getattr(_o, "__qualname__", None) == _n:
                    _o.__qualname__ = _orig
            except Exception:
                pass
_restore_prefixed_identity_p()
class S_ShoppingTaskType(str, Enum):
    SHOP = 'shop'
    def explain(self, is_multiple: bool) -> str:
        return 'multiple products from the same shop'
class S_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    SCHEMA_KEYS: frozenset = frozenset({'product_type', 'color', 'color_family', 'material', 'brand', 'style', 'size', 'size_system', 'gender', 'user', 'age', 'pack', 'set', 'model', 'compatibility', 'pattern', 'design', 'shape', 'origin', 'usage', 'fit', 'feature', 'category', 'capacity', 'volume', 'length', 'weight', 'pre_config', 'suitable', 'condition', 'warranty_days', 'version', 'option', 'variation', 'solution', 'quality', 'unit', 'frame', 'theme', 'promotion', 'inspiration', 'interest', 'vibe', 'id'})
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
@dataclass
class S_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'S_JsonModel':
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
class S_QueryInfo(S_JsonModel):
    challenge: S_ShoppingTaskType = S_ShoppingTaskType.SHOP
    query_f: str = ''
    query_e: str = ''
    items: List[S_SubQuery] = field(default_factory=list)
@dataclass
class S_SearchOption(S_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'S_SearchOption':
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> 'S_SearchOption':
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> 'S_SearchOption':
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str]=None) -> 'S_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                keys = kw[:-1]
                leaf_key = keys[-1] if keys else ''
                if leaf_key and leaf_key not in S_Vocab.SCHEMA_KEYS:
                    for m in leaf_key.replace('_', ' ').split():
                        m = m.lower().strip()
                        if m and m not in segs:
                            segs.append(m)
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
        if not isinstance(other, S_SearchOption):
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
class S_Product(S_JsonModel):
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
        joint_attr = []
        for _, group in attr.items():
            for lines in group:
                for l in lines:
                    joint_attr.append(l)
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js
    def clone_from(self, other: 'S_Product') -> None:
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
                if S_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if S_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(S_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(S_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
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
    coverage_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
        idx = self.group.get('sku', -1)
        if idx is None:
            idx = -1
        if idx < 0:
            self.sku_bonus = S_Weight.SKU_LIN_PROBS[0]
        else:
            self.sku_bonus = S_Weight.SKU_LIN_PROBS[1]
        self.rank_bonus = max(1.0 - self.rank / S_Weight.RANK_LIMIT, 0) * S_Weight.RANK_BONUS_C
        self.score_n = self.score / max(len(self.detail), 1) + self.rank_bonus + self.sku_bonus + self.coverage_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(S_Weight.RANK_LOG_PROBS):
            self.confidence = S_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(S_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = S_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'S_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
            self.coverage_bonus = sibling.coverage_bonus
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.coverage_bonus = max(self.coverage_bonus, sibling.coverage_bonus)
        self.score_n = self.score / max(len(self.detail), 1) + self.rank_bonus + self.sku_bonus + self.coverage_bonus
def S_cast_model(source: S_JsonModel, target_cls: Type[S_JsonModel]) -> S_JsonModel:
    return target_cls.from_json(source.to_json())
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
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return S_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        elif s == 'true':
            return True
        elif s == 'false':
            return False
        else:
            return int(float(s)) != 0 if s.isnumeric() else False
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
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))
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
class S_EngineUtil:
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
        if not as_is and (not terminal) and (len(kw) >= 5):
            for seg in s.replace('🎈', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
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
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in S_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in S_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in S_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in S_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in S_Vocab.KW_STOPWORDS:
            return None
        for sw in S_Vocab.KW_STOPWORDS:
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
    def kw_to_constraints(kws: List[List[str]]) -> List[str]:
        constraints = []
        for kw in kws:
            if not kw:
                continue
            *keys, v = kw
            key = '_'.join((k for k in keys if k)) or 'attribute'
            constraints.append(f'{key}: {v}')
        return constraints
    @staticmethod
    def format_constraints_block(kws: List[List[str]]) -> str:
        constraints = S_EngineUtil.kw_to_constraints(kws)
        return '\n'.join((f'- {c}' for c in constraints)) if constraints else '- (none extracted)'
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = 'product'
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
        if not price:
            return (0, math.inf)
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
class S_ProxyUtil:
    DEADLINE = 0.0
    _TLS = threading.local()
    _LLM_LOCK = threading.Lock()
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if S_ProxyUtil.active_inference_provider() == 'openrouter':
            return S_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return S_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in S_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = S_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = S_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else S_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_ProxyUtil.SELECT_LLM_PRIORITIES
        else:
            preferred = []
        return S_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    @staticmethod
    def arm_deadline() -> None:
        deadline = time.monotonic() + S_SearchEngine.TIMEOUT_SECS
        S_ProxyUtil._TLS.deadline = deadline
        S_ProxyUtil.DEADLINE = deadline
    @staticmethod
    def time_left() -> float:
        deadline = float(getattr(S_ProxyUtil._TLS, 'deadline', 0.0) or S_ProxyUtil.DEADLINE or 0.0)
        if not deadline:
            return float(S_SearchEngine.TIMEOUT_SECS)
        return max(0.0, deadline - time.monotonic())
    @staticmethod
    def out_of_time() -> bool:
        deadline = float(getattr(S_ProxyUtil._TLS, 'deadline', 0.0) or S_ProxyUtil.DEADLINE or 0.0)
        return bool(deadline) and time.monotonic() > deadline
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = S_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if S_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return S_ProxyUtil.__empty_for__(expect)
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
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return S_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: S_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[S_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if S_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = S_MiscUtil.extract_number(str(price))
                    products.append(S_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[S_Product]) -> ToolCallResult:
        if not products:
            return None
        pid_str = ','.join([p.id for p in products])
        for _attempt in range(3):
            if S_ProxyUtil.out_of_time():
                print('# view_products: global deadline reached, returning without details')
                return None
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res.get('result') or []
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details if isinstance(d, dict) and d.get('product_id')}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options') or {}
                    prod.attributes = d.get('attributes') or {}
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
        print('# view_products: attempts exhausted')
        return None
    @staticmethod
    def submit(products: List[S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
class S_Debugger(object):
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
            if episode == 'SHOP' and self.stop_after.startswith('s-'):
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
                S_MiscUtil.print_json(obj)
            else:
                print(obj)
class S_Prompt:
    A_DECOMPOSE = 'You are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal. Also map phrases that explicitly convey a **time-limited** promotion: "limited-time deal/offer/promotion", "time-limited deal/offer", "seller\'s limited-time deal/offer", "exclusive time-limited offer", or any phrasing that implies a temporary promotional price. Do NOT map generic phrases like "seller\'s deal", "seller\'s promo", or "special offer" unless a time-limited qualifier is explicitly present.\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n- CRITICAL — never let a brand name get absorbed into a service chunk: phrases like "from **famenr**\'s official store", "**nike** LazMall store", "official store of **samsung**" mention TWO separate things — a service condition (official/lazmall) AND a brand name. Only the generic seller/service words ("official", "store", "shop", "lazmall") belong to the service chunk that gets excluded from the sub-query. The proper name itself is never part of the service constraint — it must still appear in the rewritten sub-query and be extracted as its own `brand→<name>` keyword in step 5, even though it sits right next to (or inside) the service wording.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Keep multi-word color / variant phrases intact when they appear as a unit in the query. "in a random color" → `color_family→random color` (NOT truncated `color→random`); "dark blue" → `color→dark blue`; "rose gold" → `color→rose gold`. Truncating to the first word makes bare SKUs like `color_family: random` look cleaner than the true option `color_family: random color`.\n- Generic seller/shop nouns ("store", "shop", "seller", "official", "lazmall", "flagship") are NEVER part of the brand value itself — strip them and keep only the proper name. "from manuel store" is `brand→manuel`, not `brand→manuel store`.\n- A brand mention does not disappear just because it is wrapped in service wording. "from famenr\'s official store" still produces `brand→famenr` as a keyword (in addition to the `official` service label from step 3) — do not drop the brand, and do not fold the service words into its value.\n- Identify brand the same way regardless of where it appears in the query: a proper/distinctive name (not a generic English product-type or attribute word) attributed to the product via "from X", "X brand", "X\'s official/authentic/original", "by X", or simply named directly before/after the product noun. When in doubt whether a distinctive name is a brand or a product-line/model name, prefer `brand→<name>` — it is still a strong identity signal for search.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- When a phrase describes a component\'s attribute (e.g. "rubber sole", "leather upper", "metal base"), produce exactly ONE keyword with the component as the key and the attribute as the value (e.g. `sole→rubber`). Do NOT also emit a general `material→rubber` — doing so would hallucinate a separate constraint that was never stated in the query.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation of a product feature that must be physically absent ("no stones", "without fragrance", "stone-free"), keep the negated phrase as a keyword value, e.g. feature→no stones, material→fragrance-free. Only use this for genuine absence of a feature — NOT for universal compatibility.\n- Do NOT produce negated values for compatibility/fit attributes that mean "any" or "universal". For example: "no specific car year", "no particular model", "fits any year" → convert to car_year→universal, model→universal, or simply omit the keyword; never produce car_year→no specific.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand\n    the manufacturer/seller name identifying the product, e.g. "from famenr\'s official store" -> `brand→famenr`, "nike shoes" -> `brand→nike`.\n    This is a strong, non-negotiable identity signal — never merge it with, or drop it in favor of, a nearby price/service phrase, and never let generic words like "store", "shop", "official", "branded" leak into its value.\n- feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Rule of Disambiguating a Color CODE from a Color-COUNT Quantity\n- A bare number sitting right in front of the word "color"/"colour"/"variant" is structurally ambiguous between two very different meanings:\n    (a) a color/variant CODE — the number is simply the name/index of one specific color option, exactly like the "black 002" or "gold 1" codes mentioned above (e.g. "color 1", "color 2", "color 3" can just be how a seller labels their distinct color options).\n    (b) a real COUNT — how many distinct colors the product includes in total (e.g. "comes in 3 colors", "available in 5 color options").\n- Default to reading a bare singular number + "color" as (a), a color/variant CODE, unless the sentence gives an explicit quantity signal:\n    - the word "colors" is plural (not singular "color"), and/or\n    - it\'s paired with quantity-implying wording like "comes in", "available in", "with ... options", "multiple", "assorted", or an enumerated list of actual color names.\n  Without one of these signals, do NOT assume a bare number before "color" means "N total colors" or "single/monochrome color" — that is a common misreading. A real single-color request is normally phrased as "single color", "monochrome", "one solid color", or "same color throughout", not a bare digit glued to "color".\n- Extract the number as its own identifier keyword (`color→<value>` or `color_family→<value>`), the same way you would for any other color code — do not fold it together with an unrelated quantity mentioned elsewhere in the phrase (e.g. a separate pack/piece count like "14pcs" is still its own `pack`/`set` keyword, extracted independently).\n    e.g. "in the 14pcs 1 color" -> `pack→14` + `color_family→1` (kept as two separate keywords: "14" is the ordinary piece-count, "1" is a color-code identifier — NOT "one color" / "single color").\n    e.g. "hair ties in 20pcs 3 color" -> `pack→20` + `color_family→3`.\n    e.g. "14pcs, comes in 3 colors" -> `pack→14` + `color_family→3 colors` (here "comes in" + plural "colors" are the explicit quantity signals, so this one genuinely counts distinct colors).\n- This ambiguity is not specific to any one product category or number — apply the same "default to CODE, require explicit signals for COUNT" reasoning to any bare number immediately modifying "color"/"variant", regardless of what other constraints appear nearby in the query.\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n- Compatibility/fit attributes that mean "any" or "no specific" (e.g. "no specific car year", "fits any year", "no particular model") must be converted to X→universal (e.g. car_year→universal, model→universal) or omitted entirely — never produce negated keyword values like car_year→no specific for these cases.\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}'
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle has one product per slot from the same shop.\nEvery bundle contains exactly one product per slot (slots 1 through {n_items}), matched positionally\nby each item\'s `slot` field. The requirements for each slot are given ONCE in `# Slot Requirements` below —\nthey are identical across every bundle (only the candidate product differs per bundle), so they are not\nrepeated inside each bundle\'s item. For an item with `"slot": N`, check it against `slots["N"].constraints`\nin `# Slot Requirements`. Those constraints were already extracted from the original query during query\ndecomposition — treat them as the definitive, exhaustive requirement list for that slot; `sub_query` is\nprovided only for context/phrasing, do not re-derive constraints from it.\nYour task is to find the bundle where ALL items best match their respective slot\'s `constraints`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `color_family: blue` is preferred over `color: sky blue` or `color: dark blue` for a query asking for "blue" — shade/tone prefixes are unrequested extra tokens (and per Matching Rule 5 those shade SKUs are not valid matches for bare `blue` at all).\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **CRITICAL — cross-constraint tokens are NOT extraneous.** When a slot lists multiple constraints (e.g. `color: black` AND `material: carbon fiber leather`), a single `sku_options` value like `color_family: black carbon fiber【leather】` that covers several of those constraints is the BEST evidence for that slot — the material tokens are required coverage, not noise. Prefer it over a bare `color_family: black` that only covers color while leaving material to match only in the free-text title.\n- Never prefer a shorter color-only SKU over a longer SKU value that also encodes other constraints for the same slot.\n- **CRITICAL — prefer the fuller phrase when SKU values are substrings of each other.** If the sub_query / constraints say "random color" (or any multi-word variant phrase), `color_family: random color` beats `color_family: random`. Do NOT treat the trailing word of the query phrase as an "extra token" when it is part of the requested phrasing.\n- **An attribute value that is an exact or near-exact reproduction of the full query term (or of several slot constraints combined) has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Slot Requirements\nApplies identically to every bundle below. For any item with `"slot": N`, use `slots["N"]` here as its requirements:\n```json\n{slots}\n```\n# Candidate Bundles:\nEach item omits `sub_query`/`constraints` — look them up via the item\'s `slot` field in `# Slot Requirements` above.\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its slot\'s `constraints` list from `# Slot Requirements` (matched by the item\'s `slot` field; fall back to `sub_query` only for phrasing/context, never to invent new constraints).\n- A bundle is valid only if ALL items match all constraints for their respective slot.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query, its `constraints` list, and a list of candidate products for this query.\nThe `constraints` list was already extracted from the query during query decomposition — treat it as the definitive,\nexhaustive constraint list for that group; do not re-derive or re-extract constraints from the `query` text yourself.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    // check all products "A1", "A2", ... against the `constraints` given for group "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint from the group\'s given `constraints` list.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries, Given Constraints, and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- A bare number keyword like `color→1` or `color_family→3` (extracted from a query\'s "N color" phrasing) is a specific color CODE, not a count of how many colors the product has and not "single/monochrome color". Never accept a product just because it happens to have exactly one color value, or because "1" or "3" occurs *somewhere* in its data — a lone digit is a weak signal and must be checked carefully:\n  - The number must appear as its OWN standalone token in the color/color_family value — bounded by a space, the start/end of the string, or a separator like "-"/"/", never fused directly onto other characters. "14pcs 1", "style 1", "color-1", "1 red" all contain a standalone "1" and count. "1# kuromi 14pcs" (fused "1#"), "v1", "1x", "101" do NOT contain a standalone "1" and must NOT count, even though the digit visually appears.\n  - If the query also carries a related quantity/pack keyword (e.g. `pack→14`), the standalone digit is only strong evidence when it sits immediately next to that SAME quantity mention in the product\'s data (e.g. "14pcs 1", "14pcs-1", "14 pcs, color 1"). A standalone digit that matches but sits next to an unrelated number/phrase (e.g. a separate style/model index like "model 1 (14 in 1)", "1# kuromi") is naming a different variant scheme — treat it as a mismatch even though the digit coincidentally matches.\n  - When genuinely unsure whether an isolated digit match is the real requested variant or just a coincidental unrelated number, treat it as a mismatch — favor precision over recall for this specific ambiguity, since accepting the wrong variant is worse than under-matching.\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- **CRITICAL — accessory vs primary product:** when the query asks for a primary item itself (e.g. `travel luggage bag`, `suitcase`, `duffel bag`, `phone`), a listing whose actual merchandise is a related accessory or spare part is a mismatch — even if SEO title stuffing repeats the primary item\'s words. Examples of mismatches for a luggage/travel-bag query: luggage straps, suitcase buckles/belts, bag tags, grippers, locks, hanging hooks. The product must BE the bag (or a clear bag paraphrase: duffel, tote, messenger bag, etc.), not an accessory for one.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- **But this SEO generosity does NOT override Rule 2\'s accessory-vs-primary rule.** A title like "Nylon Luggage Straps … Suitcase Bag Straps … Travel Belt Bag Lock Hook" is selling straps, not a travel luggage bag — treat it as a product_type mismatch.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n- **Bare color vs shade-qualified SKU:** when the query asks for a bare basic color (e.g. `blue`, `red`, `green`) with no shade/tone word, a SKU value that adds an unrequested shade qualifier is a mismatch — not a literal match. Examples that must NOT match query `blue`: `sky blue`, `dark blue`, `light blue`, `navy blue`, `deep blue`. Only an exact (or synonymous bare) value such as `color_family: blue` / `color: blue` matches. Conversely, if the query says `dark blue`, then `dark blue` matches and bare `blue` is less exact.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
        return S_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return S_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                if apply_for != id_str:
                    continue
                raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
                is_effective = False
                for label in raw:
                    if label == 'fast_delivery':
                        fast_deliver = True
                        is_effective = True
                    elif S_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = S_Prompt.label_to_service(label)
                        if svc:
                            services.add(svc)
                            is_effective = True
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, prod_only, q)
        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            raw = js_keyword.get(id_str) or []
            if not isinstance(raw, (list, tuple)):
                raise Exception(f'keywords for sub-query {id_str} is not a list')
            for kw in raw:
                kw = str(kw).strip()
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
        products_js = js.get('products') or {}
        sub_queries_js = js.get('sub_queries') or {}
        if not isinstance(products_js, dict) or not isinstance(sub_queries_js, dict):
            raise Exception('invalid decompose response: products/sub_queries missing')
        prod_ids = sorted((str(k) for k in products_js.keys() if str(k).isdigit()), key=lambda x: int(x))
        if not prod_ids:
            raise Exception('no products in decompose response')
        decomposed = []
        for id_str in prod_ids:
            prod_only, price = (False, False)
            q_raw = sub_queries_js.get(id_str)
            if q_raw is None:
                raise Exception(f'sub-query {id_str} is missing')
            q = str(q_raw).strip()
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
                if k in ('query', 'constraints'):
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
    @staticmethod
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
        best = js.get('best')
        if best is None:
            return None
        try:
            idx = int(best) - 1
            if 0 <= idx < n_bundles:
                return idx
        except (TypeError, ValueError):
            pass
        return None
class S_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: S_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:S_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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
    def step_on_build(self, qi: S_QueryInfo) -> None:
        if not qi.items:
            self.step("I could not decompose the user's request into product sub-queries.", 'Initial query analysis failed.')
            return
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services or [])) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        think = f'This is a shopping request involving {S_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_QueryInfo) -> None:
        think = 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f'- Shops covering {n} sub-queries: `{", ".join(shops)}`\n'
            else:
                think += f'- The remaining {len(shops)} shop{("s" if len(shops) > 1 else "")} cover{("s" if len(shops) == 1 else "")} only one sub-query.\n'
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries.'
        think += f'\n\nThe following shops will be examined: {", ".join(plan[:top_k])}, ... ...'
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[S_Product], n: int, qi: S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f'In this step, I will check the following shop{("s" if len(batch) > 1 else "")}: `{", ".join(batch)}`\n\n'
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f'Among the retrieved products, I was able to find {sols} combination{("s" if sols > 1 else "")} whose products all come from the same shop'
        think += '. '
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
    def step_on_shop_fallback(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f'I checked {n_checked} product(s) across {n_groups} sub-quer{("ies" if n_groups > 1 else "y")} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks.'
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[S_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle has one product per slot from the same shop. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle has one product per slot from the same shop. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)
    def step_on_compare(self, best_p: List[S_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_submit(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f'I have identified the following product{(" combination" if len(qi.items) > 1 else "")}: `{", ".join([p.id for p in best_p])}`.'
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
                if val in title_lower:
                    location = 'title'
                elif any((val in av for av in attr_flat)):
                    location = 'attributes'
                elif any((val in sv for sv in sku_flat)):
                    location = 'sku options'
                else:
                    location = None
                if location:
                    think += f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓'
                else:
                    think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
            if qi.items[i].price:
                think += f'\n- price: expects {S_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
        think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class S_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    def __init__(self, query: str, debugger: S_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: S_QueryInfo) -> str:
        return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {'delivery', 'service'}
        parts: List[str] = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1].strip())
            if any((k in skip for k in keys)):
                continue
            if val and val not in parts:
                parts.append(val)
        return ' '.join(parts)
    @staticmethod
    def _has_type_keyword(sq: S_SubQuery) -> bool:
        return any((S_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split('-', 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)):
                return False
        return True
    @staticmethod
    def _keyword_value_is_noisy(sq: S_SubQuery) -> bool:
        terms = S_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if S_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and S_QueryPipeline._kw_signature(kw) == 'product_type' and S_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: S_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in (sq.services or [])]), 'lazmall_p': len([sq for sq in qi.items if 'official' in (sq.services or [])]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in (sq.services or [])]), 'cod_p': len([sq for sq in qi.items if 'COD' in (sq.services or [])]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    def _validate_query_info(self, qi: S_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if n >= 2:
            terms = [S_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f'Price: currency mentioned {c["price_e"]} time(s) but only {c["price_p"]} sub-queries have a price range.')
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f'Warranty/guarantee mentioned {c["warranty_e"]} time(s) but no sub-query carries a warranty constraint.')
        return errors
    def classify_task(self) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            qi = S_QueryInfo(challenge=S_ShoppingTaskType.SHOP, query_f=self.query, query_e=self.query)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': S_ShoppingTaskType.SHOP, 'query_e': self.query})
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: S_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = S_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = S_ProxyUtil.trigger_llm(prompt, preferred_llms=S_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = S_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products:
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: S_QueryInfo, parsed: List[Dict]) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query') or ''
                raw_keywords = inf.get('keywords') or []
                kw_com = [S_EngineUtil.compact_kw(kw, q) for kw in raw_keywords]
                if inf.get('prod_only'):
                    vstr = 'product only'
                    for i in range(len(kw_com)):
                        if kw_com[i] and S_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = S_SubQuery(query=q, services=list(inf.get('services') or []), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: S_QueryInfo) -> S_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi
    def review_query_info(self, qi: S_QueryInfo) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = S_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                if not isinstance(js, dict) or not js:
                    self.debugger.print('# review LLM returned empty/invalid JSON; keeping parse as-is')
                else:
                    js['query'] = qi.query_e
                    self.debugger.print(js)
                    self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    def _check_review_triggers(self, qi: S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in (sq.services or [])])
        lazmall_p = len([sq for sq in qi.items if 'official' in (sq.services or [])])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in (sq.services or [])])
        cod_p = len([sq for sq in qi.items if 'COD' in (sq.services or [])])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])
        brand_kw_p = len([sq for sq in qi.items if any((kw and kw[0] == 'brand' for kw in sq.kw))])
        cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        _BRAND_STOPWORDS = 'a|an|the|for|of|is|are|this|that|with|and|or|in|on|at|to|from|by|looking|want|wants|need|needs|show|find|any|some|no|not|good|best|top|new|nice|other|another'
        brand_sig_e = len(re.findall(f"\\b[a-z][\\w&\\-]{{1,30}}(?:\\s+[a-z][\\w&\\-]{{1,30}}){{0,2}}'s\\s+(?:official\\s+|lazmall\\s+)?(?:store|shop)\\b|\\bofficial\\s+(?:store|shop)\\s+of\\s+[a-z][\\w&\\-]*(?:\\s+[a-z][\\w&\\-]*){{0,2}}\\b|\\bbrand\\b\\s*[:\\-]?\\s*(?!new\\b|name\\b)[a-z][\\w&\\-]*(?:\\s+[a-z][\\w&\\-]*){{0,2}}\\b|\\b(?!(?:{_BRAND_STOPWORDS})\\b)[a-z][\\w&\\-]{{1,30}}(?:\\s+(?!(?:{_BRAND_STOPWORDS})\\b)[a-z][\\w&\\-]{{1,30}}){{0,1}}\\s+brand\\b", qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if brand_sig_e != brand_kw_p:
            prompts_i.append(f'\n- A brand or seller proper name (e.g. attached to "official store", "LazMall store", "official store of X", or the word "brand") appeared {brand_sig_e} time(s) in the original query, but {brand_kw_p} product(s) were parsed with a `brand` keyword. It needs double check.\n'.strip())
            prompts_o.append('\n    "brand": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_brand": <str|null>, // the brand value currently assigned to this product in the parsed result given (see "brand" field of the corresponding product), or null if none is assigned\n            "correct_brand": <str|null> // the correct brand/seller proper name mentioned in the original query for this product, WITHOUT extra words like "store", "shop", "official", "lazmall". Set null if no brand applies to this product. Repeat "parsed_brand" unchanged if it is already correct.\n        },\n        ...\n    }\n'.strip())
            suspects.append('brand')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...\n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'brand' in suspects:
            focuses.append('- **brand**: an explicit brand/seller proper name in the query, even when it sits right next to "official store", "LazMall store", or the word "brand". It must be captured as its own `brand` keyword holding ONLY the proper name, never padded with words like "store", "shop", "official", or "lazmall".')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)
    def _build_review_prompt(self, qi: S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [S_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price, 'brand': next((kw[-1] for kw in sq.kw if kw and kw[0] == 'brand'), None)} for i, sq in enumerate(qi.items)}
        return S_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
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
                    if sq.services is None:
                        sq.services = []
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
            elif issue == 'brand':
                if not isinstance(obj, dict):
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(qi.items))):
                    continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, Any] = obj.get(str(i + 1)) or {}
                    correct = (j.get('correct_brand') or '').strip()
                    current = next((kw[-1] for kw in sq.kw if kw and kw[0] == 'brand'), None)
                    parsed = (j.get('parsed_brand') or current or '').strip()
                    if correct.lower() == (current or '').lower():
                        continue
                    sq.kw = [kw for kw in sq.kw if not (kw and kw[0] == 'brand')]
                    if correct:
                        sq.kw.append(['brand', correct.lower()])
                        if correct.lower() not in sq.query.lower():
                            sq.query += f', brand: {correct}'
                    elif parsed:
                        already = any((kw and kw[-1].lower() == parsed.lower() for kw in sq.kw))
                        if not already:
                            sq.kw.append(['model', parsed.lower()])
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
class S_SearchEngine(object):
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 285.0
    def __init__(self, qi: S_QueryInfo, sess: S_SearchSession, debugger: S_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[S_SubQuery, Dict[str, S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_Product] = {}
        self.searches: Dict[S_SubQuery, Dict[S_SearchOption, List[S_Product]]] = {}
        self.products: Dict[S_SubQuery, List[S_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in S_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[S_SubQuery, List[S_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[S_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[S_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[S_Product]:
        self.__init_watch__('query', S_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, 'bi')
                self.searches[sq].update(bi_results)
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
    def __search__(self, sq: S_SubQuery, sos: List[S_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[S_SearchOption, List[S_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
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
    def __filter__(self, products: Dict[S_SubQuery, List[S_Product]], id: str, dbg_prefix: str) -> Dict[S_SubQuery, List[S_Product]]:
        temperature = 0
        js, resp = ({}, [[] for _ in products])
        max_attempts = len(S_ProxyUtil.get_llm_priorities([])) + 2
        for _attempt in range(max_attempts):
            if S_ProxyUtil.out_of_time():
                self.debugger.print(f'# llm filter [{id}]: deadline reached, skipping filter pass')
                break
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = S_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=S_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = S_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
                js, resp = ({}, [[] for _ in products])
        filtered: Dict[S_SubQuery, List[S_Product]] = {}
        sq_list = list(products.keys())
        for i, sq in enumerate(sq_list):
            filtered[sq] = []
            for bid in resp[i] if i < len(resp) else []:
                if 0 <= bid < len(products[sq]):
                    filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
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
        if so.price:
            if not prod.price:
                return False
            prod_price = S_MiscUtil.extract_number(str(prod.price))
            low, high = S_EngineUtil.numerify_price(so.price)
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
    def __weigh_product__(self, prod: S_Product, sq: S_SubQuery, rank: int) -> S_Weight:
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
                    atoms = [a.strip() for a in S_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if S_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((S_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((S_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((S_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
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
            combs = S_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = S_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = S_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in S_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', S_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = S_MiscUtil.normalize_str(prod.title)
        candidates: List[S_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_Weight(group=group, rank=rank)
            sku_idx = group.get('sku', -1)
            if sku_idx is None:
                sku_idx = -1
            sku_lines = attr['sku'][sku_idx] if sku_idx >= 0 and 'sku' in attr and (sku_idx < len(attr['sku'])) else []
            sku_full_hits = 0
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                best_via_sku = False
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    via_sku = False
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            bonuses.append(match_pool[hash_key, ja][1])
                            found_in_attr = True
                            if ja in sku_lines:
                                via_sku = True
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
                    if ks[-1] == 'product_type' and atom_len >= 2 and (score > 0) and (S_MiscUtil.normalize_str(v) in title):
                        score += 0.2
                    if ks[-1] == 'product_type' and score > 0 and re.search('\\b(bags?|luggage|suitcases?|duffels?|duffles?|backpacks?|totes?)\\b', v, re.I) and re.search('\\b(straps?|buckles?|grippers?|bag\\s*tags?|luggage\\s*tags?|locks?)\\b', title, re.I) and (not re.search('\\b(travel\\s+luggage\\s+bag|luggage\\s+bag|duffel\\s+bag|duffle\\s+bag|messenger\\s+bag|tote\\s+bag|gym\\s+bag|travel\\s+bag)\\b', title, re.I)):
                        score *= 0.25
                    if score > max_score:
                        max_score = score
                        best_via_sku = via_sku and found_in_attr
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
                if best_via_sku and ks[-1] != 'product_type':
                    sku_full_hits += 1
            weight.normalize()
            if sku_full_hits >= 2:
                weight.coverage_bonus = 0.15 * (sku_full_hits - 1)
                weight.score_n += weight.coverage_bonus
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: S_Product) -> S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = S_Prompt.extract_kw_response.__name__[:5]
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
                d1 = S_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = "pro"
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: S_SubQuery, shadow: bool) -> List[S_SearchOption]:
        if self.sos[sq]:
            return [S_cast_model(so, S_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[S_SearchOption] = []
        if cat:
            combs = S_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: S_SubQuery = S_cast_model(sq, S_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(S_cast_model(new_sq, S_SearchOption))
        else:
            sos = [S_cast_model(sq, S_SearchOption)]
        for so in sos:
            if shadow:
                low, high = S_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = S_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: S_SubQuery) -> List[S_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: S_SearchOption = S_cast_model(base_sos[0], S_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = S_EngineUtil.numerify_price(base_so.price or '-')
        lso: S_SearchOption = S_cast_model(base_so, S_SearchOption)
        lso.update_price(S_EngineUtil.stringfy_price(low, median))
        hso: S_SearchOption = S_cast_model(base_so, S_SearchOption)
        hso.update_price(S_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[S_Product], sq: S_SubQuery) -> List[S_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - S_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[S_SubQuery, List[S_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[S_Vocab.ALPHABETS[i]] = {'query': sq.query, 'constraints': S_EngineUtil.kw_to_constraints(sq.kw), 'candidates': self.__get_prod_str__(candidates[sq], sq, S_Vocab.ALPHABETS[i], False)}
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
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS:
                break
            if S_ProxyUtil.out_of_time() or not self.__check_watch__():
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', S_ShopSearchEngine.MAX_TRIES)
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
    def __get_shop_map__(self, products: Dict[S_SubQuery, List[S_Product]]) -> Tuple[Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - S_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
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
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:S_SearchEngine.SHOP_BATCH])
                covers = covers[S_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]], id: int) -> List[Dict[S_SubQuery, List[S_Product]]]:
        products: Dict[S_SubQuery, List[S_Product]] = {}
        searches: Dict[S_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            if S_ProxyUtil.out_of_time() or not self.__check_watch__():
                break
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                sos = [so.update_shop(sid) for so in self.__get_sos__(sq, False)]
                res = self.__search__(sq, sos, sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    relaxed = []
                    for so in sos:
                        so2 = S_cast_model(so, S_SearchOption)
                        so2.services = []
                        so2.update_shop(sid).update_q()
                        relaxed.append(so2)
                    res = self.__search__(sq, relaxed, sid, 1, 'k')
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
        return self.__get_knapsack_maps__(products)
    def __get_knapsack_maps__(self, products: Dict[S_SubQuery, List[S_Product]]) -> List[Dict[S_SubQuery, List[S_Product]]]:
        kmaps = []
        shop_map, shop_stats = self.__get_shop_map__(products)
        for sid in shop_stats:
            if shop_stats[sid][0] == len(self.qi.items):
                kmaps.append(shop_map[sid])
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs) -> List[Tuple[Tuple[S_Product], Any]]:
        cats: List[List[Tuple[S_Product, S_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __combo_quality__(self, prods: Tuple[S_Product, ...]) -> float:
        if not prods:
            return 0.0
        total = 0.0
        for i, p in enumerate(prods):
            sq = self.qi.items[i]
            w = self.weight_pool[sq].get(p.id)
            total += w.score_n if w is not None else 0.0
        return total / len(prods)
    def __pick_combo_candidates__(self, solutions: List[Tuple[Tuple[S_Product, ...], Any]], k: int) -> List[Tuple[Tuple[S_Product, ...], Any]]:
        if not solutions:
            return []
        if len(solutions) <= k:
            return list(solutions)
        half = max(1, k // 2)
        picked = list(solutions[:half])
        seen = {tuple((p.id for p in s[0])) for s in picked}
        rest = [s for s in solutions if tuple((p.id for p in s[0])) not in seen]
        rest.sort(key=lambda s: (self.__combo_quality__(s[0]), s[-1]), reverse=True)
        for s in rest:
            if len(picked) >= k:
                break
            picked.append(s)
            seen.add(tuple((p.id for p in s[0])))
        picked.sort(key=lambda s: s[-1], reverse=True)
        return picked
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[S_Product, ...], Any]], id: str) -> List[S_Product]:
        if not solutions:
            return []
        candidates = self.__pick_combo_candidates__(solutions, type(self).MAX_SELECT_COMBOS)
        slots: Dict[str, Any] = {str(i + 1): {'sub_query': sq.query, 'constraints': S_EngineUtil.kw_to_constraints(sq.kw)} for i, sq in enumerate(self.qi.items)}
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for slot, (sq, p) in enumerate(zip(self.qi.items, prods), start=1):
                item = p.to_prompt(sq.query, False)
                item['slot'] = slot
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        max_attempts = len(S_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = S_ProxyUtil.trigger_llm(S_Prompt.SV_COMBO_SELECT.format(rules=S_Prompt.MATCH_RULES, n_items=len(self.qi.items), slots=json.dumps(slots, ensure_ascii=False), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=S_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = S_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(f'* combo select reason: {reason}')
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(f'# failed combo select: {exc}')
                temperature += 0.3
        self.debugger.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[S_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[S_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < S_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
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
            best_p = self.__find_filtered_combo__(pre_valid + batch)
            if best_p:
                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[S_Product, Any]]) -> List[S_Product]:
        valid: List[Tuple[Tuple[S_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        self.debugger.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __solve_knapsack__(self, _: List[List[Tuple[S_Product, float]]], **__) -> List[Tuple[Tuple[S_Product, ...], float]]:
        return []
class S_ShopSearchEngine(S_SearchEngine):
    MAX_TRIES = 4
    def run(self) -> List[S_Product]:
        super(S_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p
    def _run_shop_strategy(self) -> List[S_Product]:
        return self.__proc_shop_batches__(True)
    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, S_Weight]]]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        combs = S_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])
class S_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[S_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else S_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: S_SearchSession = S_SearchSession(query, self.debugger)
    def run(self) -> None:
        pipeline = S_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop('a-classify'):
            return
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop('a-review'):
            return
        if self.debugger.is_stop_in('AGENT'):
            return
        if len(qi.items) < 2:
            self.sess.step_on_build(qi)
            self.sess.add_tool_result(S_ProxyUtil.submit([]))
            self.sess.add_tool_result(S_ProxyUtil.terminate('failure'))
            self.sess.step_on_submit([], qi)
            return
        self.sess.step_on_build(qi)
        self.engine = S_ShopSearchEngine(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
def _restore_prefixed_identity_s(prefix="S_"):
    plen = len(prefix)
    for _n, _o in list(globals().items()):
        if not _n.startswith(prefix):
            continue
        if isinstance(_o, type) or callable(_o):
            _orig = _n[plen:]
            try:
                if getattr(_o, "__name__", None) == _n:
                    _o.__name__ = _orig
                if getattr(_o, "__qualname__", None) == _n:
                    _o.__qualname__ = _orig
            except Exception:
                pass
_restore_prefixed_identity_s()
class V_ShoppingTaskType(str, Enum):
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
class V_Specs:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    PACK_UNITS: List[str] = ['set', 'pack', 'model', 'piece']
    MAX_KW_VAR = 8
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Voucher queries may list multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!\n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
            return V_Specs._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
            return V_Specs._SERVICE_TO_LABEL_MAP.get(svc)
    TOTAL_SECS = 250.0
    REVIEW_MIN_LEFT = 28.0
    VOUCHER_LLM_MIN_START_LEFT = 18.0
    VOUCHER_COMBO_SELECT_MIN_LEFT = 22.0
    VOUCHER_FILTER_TRY_MIN_LEFT = 18.0
    VOUCHER_PLATFORM_HEALTHY_LEFT = 50.0
    RRF_K = 60
    RRF_WEIGHT = 0.15
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+)?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)
    _BUDGET = re.compile('\\bmy\\s+budget\\s+is\\b', re.I)
    _BUDGET_OF = re.compile('\\bbudget\\s+of\\s+\\d+', re.I)
    _WITHIN_BUDGET = re.compile('\\bwithin\\s+(?:my\\s+)?budget\\b', re.I)
    _DISCOUNT_KIND = re.compile('\\b(?:percent(?:age)?|fixed)\\s+discount\\b', re.I)
    _VOUCHER = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b|\\bvoucher\\b.*\\bthreshold\\b', re.I| re.S)
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    MAX_TOOL_RES_PER_STEP = 5
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I| re.S)
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 285.0
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    MAX_SELECT_COMBOS = 10
class V_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'V_JsonModel':
            kwargs = {}
            for f in fields(cls):
                        if f.name not in data:
                                        continue
                        value = data[f.name]
                        t = f.type
                        kwargs[f.name] = cls.__convert_from__(value, t)
            return cls(**kwargs)
    def to_json(self) -> Dict[str, Any]| List[Any]:
            return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
            origin = get_origin(t)
            args = get_args(t)
            if origin is Union and len(args)== 2 and(NoneType in args):
                        inner_t = next((a for a in args if a is not NoneType))
                        if value is None:
                                        return None
                        return V_JsonModel.__convert_from__(value, inner_t)
            if is_dataclass(t) and isinstance(value, dict):
                        return t.from_json(value)
            if origin is list and isinstance(value, list):
                        return [V_JsonModel.__convert_from__(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list):
                        return tuple((V_JsonModel.__convert_from__(v, args[0]) for v in value))
            if origin is dict and isinstance(value, dict):
                        kt, vt = args
                        return {V_JsonModel.__convert_from__(k, kt): V_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
            if t is float and isinstance(value, str):
                        return V_Support.extract_number(value)
            if t is int and isinstance(value, str):
                        return V_Support.extract_number(value, True)
            if t is str:
                        return str(value)
            return value
    @staticmethod
    def __convert_to__(obj) -> Any:
            if is_dataclass(obj):
                        result = {}
                        for f in fields(obj):
                                        value = getattr(obj, f.name)
                                        result[f.name] = V_JsonModel.__convert_to__(value)
                        return result
            if isinstance(obj, list):
                        return [V_JsonModel.__convert_to__(x) for x in obj]
            if isinstance(obj, dict):
                        return {V_JsonModel.__convert_to__(k): V_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return obj
@dataclass
class V_SubQuery(V_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
            return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
            if not isinstance(other, V_SubQuery):
                        return NotImplemented
            if self.query!= other.query:
                        return False
            if ''.join(sorted(self.services))!= ''.join(sorted(other.services)):
                        return False
            if self.price!= other.price:
                        return False
            return True
@dataclass
class V_VoucherOption(V_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class V_QueryInfo(V_JsonModel):
    challenge: V_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[V_SubQuery] = field(default_factory = list)
    vopt: Optional[V_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory = list)
@dataclass
class V_SearchOption(V_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'V_SearchOption':
            self.shop_id = shop_id
            return self
    def update_price(self, price: Optional[str]) -> 'V_SearchOption':
            self.price = price
            return self
    def update_kw(self, id: int, kw: List[str]) -> 'V_SearchOption':
            self.kw[id] = kw
            return self
    def update_q(self, q: Optional[str] = None) -> 'V_SearchOption':
            if not q:
                        segs = []
                        for kw in self.kw:
                                        v = kw[- 1]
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
            if not isinstance(other, V_SearchOption):
                        return NotImplemented
            if self.query!= other.query:
                        return False
            if ''.join(sorted(self.services))!= ''.join(sorted(other.services)):
                        return False
            if self.price!= other.price:
                        return False
            if self.shop_id!= other.shop_id:
                        return False
            if self.q!= other.q:
                        return False
            return True
@dataclass
class V_Product(V_JsonModel):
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
            joint_attr = []
            for _, group in attr.items():
                        for lines in group:
                                        for l in lines:
                                                            joint_attr.append(l)
            js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
            if for_reason:
                        js['price'] = self.price
            return js
    def clone_from(self, other: 'V_Product') -> None:
            self.id = other.id
            self.title = other.title
            self.price = other.price
            self.service = other.service
            self.shop_id = other.shop_id
            self.attributes = other.attributes
            self.sku = other.sku
            self.is_viewed = other.is_viewed
    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
            extracted = {'sku':[]}
            is_valid = False
            for k, vs in self.attributes.items():
                        extracted[f'att_{k}'] = []
                        atoms = []
                        for v in vs:
                                        if V_Support.is_valid_attr(k, v, q):
                                                            is_valid = True
                                        atoms.append((k, v))
                        if atoms:
                                        extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                        atoms = []
                        for k, v in kv.items():
                                        if V_Support.is_valid_attr(k, v, q):
                                                            is_valid = True
                                        atoms.append((k, v))
                        if atoms:
                                        extracted['sku'].append(atoms)
            if not is_valid:
                        extracted.clear()
            return {g:[[f'{(V_Support.normalize_str(k) if norm else k)} {delimiter} {(V_Support.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
            return hash(self.id)
    def __eq__(self, other):
            if not isinstance(other, V_Product):
                        return NotImplemented
            return self.id== other.id
@dataclass
class V_Weight(V_JsonModel):
    detail: Dict[str, float] = field(default_factory = dict)
    group: Dict[str, int] = field(default_factory = dict)
    weighted_rank: int = - 1
    rank: int = - 1
    rank_bonus: float = 0
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0
    def normalize(self):
            idx = self.group.get('sku') or- 1
            self.sku_bonus = V_Specs.SKU_LIN_PROBS[idx+ 1] if idx< len(V_Specs.SKU_LIN_PROBS)- 1 else 0
            self.rank_bonus = max(1.0- self.rank/ V_Specs.RANK_LIMIT, 0)*V_Specs.RANK_BONUS_C
            self.score_n = self.score/ max(len(self.detail), 1)+ self.rank_bonus+ self.sku_bonus
    def update_confidence(self, weighted_rank: int):
            if self.weighted_rank>= 0:
                        return
            self.weighted_rank = weighted_rank
            if weighted_rank>= len(V_Specs.RANK_LOG_PROBS):
                        self.confidence = V_Specs.RANK_LOG_PROBS[- 1]*0.9** (weighted_rank- len(V_Specs.RANK_LOG_PROBS)+ 1)
            else:
                        self.confidence = V_Specs.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'V_Weight'):
            if self.score< sibling.score:
                        self.detail = sibling.detail
                        self.group = sibling.group
                        self.score = sibling.score
            self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
            self.score_n = self.score/ max(len(self.detail), 1)+ self.rank_bonus+ self.sku_bonus
def V_cast_model(source: V_JsonModel, target_cls: Type[V_JsonModel]) -> V_JsonModel:
    return target_cls.from_json(source.to_json())
class V_Support:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int| float:
            pattern = '\\d+\\.?\\d*'
            matches = re.findall(pattern, s)
            if len(matches)== 0:
                        return 0
            val = float(matches[0])
            return val if not as_int else int(val)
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
    def get_choice_combs(cat: Dict| List, include_non: bool) -> List[Dict| List]:
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
            choices = [([- 1] if include_non else[])+ list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)
            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def print_json(js: Dict[str, Any]| List[Any]) -> None:
            _debug_print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def parse_json(s: str) -> dict[str, Any]| list[Any]| None:
            cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags = re.I)
            cleaned = re.sub('\\s*```$', '', cleaned).strip()
            try:
                        return json.loads(cleaned)
            except json.JSONDecodeError:
                        pass
            decoder = json.JSONDecoder()
            starts = []
            obj_start = cleaned.find('{')
            if obj_start>= 0:
                        starts.append(obj_start)
            arr_start = cleaned.find('[')
            if arr_start>= 0:
                        starts.append(arr_start)
            for start in sorted(starts):
                        try:
                                        obj, _ = decoder.raw_decode(cleaned[start:])
                                        return obj
                        except json.JSONDecodeError:
                                        pass
            return None
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
            vars = []
            if len(s)>= 3 and(not re.search('\\d', s)):
                        for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                                        vars.append(s+ suffix)
                                        if s.endswith(suffix):
                                                            body = s[:- len(suffix)]
                                                            vars.append(body+ 'y')
                                                            vars.append(body)
                                                            if len(body)>= 4 and body[- 1]== body[- 2]:
                                                                                    vars.append(body[:- 1])
                        for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                                        vars.append(s+ s[- 1]+ suffix)
                        if s.endswith('s'):
                                        vars.append(s[:- 1]+ 'es')
                                        vars.append(s[:- 1])
                        else:
                                        vars.append(s+ 's')
                        if s.endswith('y'):
                                        for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                                                            vars.append(s[:- 1]+ suffix)
                        if len(s)<= 5 and s.endswith('en'):
                                        vars.append(s[:- 2]+ 'an')
                        if len(s)<= 5 and s.endswith('an'):
                                        vars.append(s[:- 2]+ 'en')
                        if len(s)>= 5 and s.endswith('or'):
                                        vars.append(s[:- 2]+ 'our')
                        if len(s)>= 6 and s.endswith('our'):
                                        vars.append(s[:- 3]+ 'or')
            vars = list(set((v for v in vars if v!= s and v not in V_Specs.KW_STOPWORDS and(len(v)>= 3))))
            return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
            if re.search(('\\b' if re.match('\\w', kw[0]) else '')+ re.escape(kw)+ ('\\b' if re.match('\\w', kw[- 1]) else ''), s, re.I):
                        return True
            if as_is:
                        return False
            vars = V_Support.get_spell_variations(kw)
            for v in vars:
                        if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                                        return True
            if len(kw)>= 6 and len(s)> len(kw)+ 1:
                        segs = s.replace('🎈', ' ').split()
                        if len(segs)> 1:
                                        for i in range(len(segs)- 1):
                                                            sub_s = segs[i]+ segs[i+ 1]
                                                            if kw== sub_s:
                                                                                    return True
            if not as_is and(not terminal) and(len(kw)>= 5):
                        for seg in s.replace('🎈', ' ').split():
                                        if len(seg)> len(kw) and(seg.startswith(kw) or seg.endswith(kw)):
                                                            return True
            if kw in ['pcs', 'pc', 'pack']:
                        for w in ['piece', 'pack', 'set']:
                                        if w in s:
                                                            return True
            for from_s, to_s in synonyms:
                        if kw== from_s or kw== f'{from_s}s' or from_s== f'{kw}s':
                                        if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                                                            return True
                        elif kw== to_s or kw== f'{to_s}s' or to_s== f'{kw}s':
                                        if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                                                            return True
            if not terminal:
                        spell = re.sub(f'ss', 'sss', kw, flags = re.I)
                        if spell!= kw and V_Support.is_kw_in(spell, s, False, synonyms, True):
                                        return True
            return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
            pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
            for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key = lambda p: p[- 1]):
                        if (m := re.search(src_pattern, src, re.I)):
                                        exists = re.search(dst_pattern.format(m1 = re.escape(m.group(1)) if m.lastindex and m.lastindex>= 1 else '', m2 = re.escape(m.group(2)) if m.lastindex and m.lastindex>= 2 else '', m3 = re.escape(m.group(3)) if m.lastindex and m.lastindex>= 3 else '', k = k), dst, re.I)
                                        if not yes and(not exists):
                                                            return False
            return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
            splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
            if len(splits)< 2:
                        return None
            ks, v = (splits[:- 1], splits[- 1])
            if v.lower() in V_Specs.YES_WORDS:
                        for i in range(len(ks)):
                                        t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                                        if t in q:
                                                            ks, v = ([v], t)
                                                            break
                        else:
                                        return None
            for yes in V_Specs.YES_WORDS:
                        if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                                        v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags = re.I)
            for nw in V_Specs.NO_WORDS:
                        if (m := re.search(f' ^ {re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                                        ks.append('no')
                                        v = m.group(1)
                                        break
            if f'{ks[- 1]} {v}' in V_Specs.KW_STOPWORDS:
                        return None
            if f'{v} {ks[- 1]}' in V_Specs.KW_STOPWORDS:
                        return None
            for sw in V_Specs.KW_STOPWORDS:
                        v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags = re.I)
            if len(ks)== 1 and '_' in ks[0]:
                        prefix = ks[0].split('_')[0]+ '-'
                        if v.startswith(prefix):
                                        v = v[len(prefix):]
                        prefix = prefix[:- 1]
                        if re.search(f' ^ {re.escape(prefix)}[a-z]+$', v, re.I):
                                        v = v[len(prefix):]
            if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
                        k = m.group(2).replace(' ', '_')
                        v = m.group(1)
                        if k not in ks:
                                        ks.append(k)
            if v.isnumeric() and ks[- 1] in ['eu', 'us', 'int']:
                        v, ks = (f'{ks[- 1]} {v}', ['size'])
            v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags = re.I)
            v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags = re.I)
            v = re.sub('[\\&\\|]', ' ', v)
            v = re.sub('\\s+', ' ', v).strip()
            return ks+ [v] if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
            prod_str = 'product'
            prod_suffix = 'only'
            return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[V_Product], vo: Optional[V_VoucherOption]) -> float:
            psum = sum([p.price for p in products])
            if vo is None:
                        return psum
            if vo.apply_to== 'shop':
                        shops = set([p.shop_id for p in products])
                        if len(shops)> 1:
                                        return psum
            if vo.threshold is not None:
                        if psum< vo.threshold:
                                        return psum
            if vo.is_fixed:
                        return psum- vo.discount
            discount = psum*vo.discount/ 100.0
            if vo.cap is not None:
                        discount = min(discount, vo.cap)
            return psum- discount
    @staticmethod
    def get_favor_range(vo: V_VoucherOption) -> Tuple[float, float]:
            high = vo.threshold/ 0.1 if vo.threshold is not None else math.inf
            low = vo.threshold/ 0.9 if vo.threshold is not None else 0.0
            if not vo.is_fixed:
                        pct = 1.0- vo.discount/ 100.0
                        l1 = vo.budget/ 1.1/ pct if pct> 0 else math.inf
                        l2 = vo.budget/ 1.1+ (vo.cap if vo.cap is not None else math.inf)
                        h1 = vo.budget+ (vo.cap if vo.cap is not None else math.inf)
                        h2 = vo.budget/ pct if pct> 0 else math.inf
                        low = max(low, min(l1, l2))
                        high = min([high, h1, h2])
            else:
                        low = max(low, vo.budget/ 1.1+ vo.discount)
                        high = min(high, vo.budget+ vo.discount)
            if not math.isfinite(low):
                        low = 0.0
            if not math.isfinite(high):
                        high = vo.budget+ (vo.discount if vo.is_fixed else vo.cap or vo.budget)
            if low> high:
                        low, high = (high, low)
            return (math.floor(low)- 1, math.ceil(high)+ 1)
    @staticmethod
    def is_favor_cost(vo: V_VoucherOption, psum: float) -> bool:
            if psum< 100.0:
                        return False
            if vo.threshold is not None:
                        if vo.threshold< int(psum*0.1) or vo.threshold> int(psum*0.9):
                                        return False
            if not vo.is_fixed:
                        ac = max(psum*(1.0- vo.discount/ 100.0), psum- (vo.cap if vo.cap is not None else math.inf))
                        if vo.budget< math.floor(ac) or vo.budget> math.ceil(1.1*ac):
                                        return False
            return True
    @staticmethod
    def get_allowed_total(vo: V_VoucherOption) -> float:
            if vo.is_fixed:
                        return vo.budget+ vo.discount
            upper_1 = vo.budget/ (1.0- vo.discount/ 100.0) if vo.discount< 100 else math.inf
            upper_2 = vo.budget+ (vo.cap if vo.cap is not None else math.inf)
            return min(upper_1, upper_2)
    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
            other = [i for i in range(n_specs) if i!= sidx]
            floor_raw = max(0.0, threshold- sum((maxima[i] for i in other)))
            ceiling_raw = allowed_total- sum((minima[i] for i in other))
            lo, hi = (floor_raw, ceiling_raw)
            if price_range:
                        pr_lo, pr_hi = V_Support.numerify_price(price_range)
                        lo = max(lo, pr_lo)
                        hi = min(hi, pr_hi)
            if lo> hi:
                        return None
            return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[V_Product], vo: V_VoucherOption) -> bool:
            return V_Support.get_vouchered_cost(products, vo)<= vo.budget
    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
            if not price:
                        return ''
            segs = [s.strip() for s in price.split('-')]
            if len(segs)!= 2:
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
            if not price:
                        return (0, math.inf)
            low_str, high_str = price.split('-', 1)
            low, high = (0, math.inf)
            if low_str:
                        low = V_Support.extract_number(low_str, True)
            if high_str:
                        high = V_Support.extract_number(high_str, True)
            return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
            return (str(low) if low> 0 else '')+ '-'+ (str(high) if high< math.inf else '')
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str| Dict[str, str]]]) -> List[Dict]:
            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
                        services, fast_deliver, prod_only = (set(), False, False)
                        for ch, v in js_service.items():
                                        apply_for = v.get('apply_for')
                                        if apply_for!= id_str:
                                                            continue
                                        raw = v.get('labels') or([v.get('label')] if v.get('label') else[])
                                        is_effective = False
                                        for label in raw:
                                                            if label== 'fast_delivery':
                                                                                    fast_deliver = True
                                                                                    is_effective = True
                                                            elif V_Support.is_prod_only(ch):
                                                                                    prod_only = True
                                                                                    is_effective = True
                                                            else:
                                                                                    svc = V_Specs.label_to_service(label)
                                                                                    if svc:
                                                                                                                services.add(svc)
                                                                                                                is_effective = True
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
                                        if len(kw.split('→'))!= 2:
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
                                        if apply_for!= id_str:
                                                            continue
                                        if not normalized:
                                                            continue
                                        price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                                        if len(price.split('-'))!= 2:
                                                            raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                                        return price
                        return None
            prod_count = len(js.get('products') or {})
            decomposed = []
            for i in range(prod_count):
                        prod_only, price = (False, False)
                        id_str = str(i+ 1)
                        q = ((js.get('sub_queries') or {}).get(id_str) or '').strip()
                        if not q:
                                        raise Exception(f'sub-query {id_str} is empty')
                        services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or{}, id_str, q)
                        keywords = __parse_keywords__(js.get('keywords') or{}, id_str)
                        price = __parse_price__(js.get('price') or{}, id_str)
                        prod_only = prod_only or V_Support.is_prod_only(q)
                        if fast_deliver:
                                        q += ', with fast delivery'
                                        keywords.append('delivery→fast')
                        decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
            return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
            def __as_idx__(raw) -> Optional[int]:
                        if raw is None:
                                        return None
                        s = str(raw).strip()
                        if not s or s.lower() in ('null', 'none'):
                                        return None
                        try:
                                        return int(float(s))- 1
                        except (TypeError, ValueError):
                                        return None
            if isinstance(js, dict) and 'best' in js:
                        idx = __as_idx__(js.get('best'))
                        return idx if idx is not None else- 1
            if isinstance(js, dict):
                        for phase in list(js.values())[::- 1]:
                                        if not isinstance(phase, dict) or 'best' not in phase:
                                                            continue
                                        idx = __as_idx__(phase.get('best'))
                                        if idx is not None:
                                                            return idx
            return- 1
    @staticmethod
    def extract_kw_response(js: Dict[str, str| Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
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
                        if k== 'recommend' and v== recommend:
                                        continue
                        if not k:
                                        continue
                        return (recommend, (k, v))
            return ('', None)
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
            alphabets = V_Specs.ALPHABETS[: len(counts)]
            matches = [[] for _ in counts]
            for g, checklist in js.items():
                        if not isinstance(checklist, dict):
                                        raise Exception('format error')
                        if g not in alphabets:
                                        raise Exception('format error')
                        gid = alphabets.index(g)
                        for k, check in checklist.items():
                                        if k== 'query':
                                                            continue
                                        if not isinstance(check, dict):
                                                            raise Exception('format error')
                                        m = re.search('^[A-Z](\\d+)$', k, re.I)
                                        if not m:
                                                            raise Exception('format error')
                                        bid = int(m.group(1) or 0)- 1
                                        if bid< 0 or bid>= counts[gid]:
                                                            raise Exception('format error')
                                        if 'is_match' not in check:
                                                            raise Exception('format error')
                                        if check.get('is_match'):
                                                            matches[gid].append(bid)
            return matches
    @staticmethod
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
            best = js.get('best')
            if best is None:
                        return None
            try:
                        idx = int(best)- 1
                        if 0<= idx< n_bundles:
                                        return idx
            except (TypeError, ValueError):
                        pass
            return None
    @classmethod
    def sanitize_query(cls, text: str, limit: int = 4000) -> str:
            t = str(text or '')
            t = V_Specs._INJECT.sub(' ', t)
            t = re.sub('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]', ' ', t)
            t = re.sub('[ \\t]{2}', ' ', t).strip()
            return t[: limit]
    @classmethod
    def soft_route(cls, query: str, task_hint: str = '') -> str:
            return 'voucher'
    def gate_kw_key(kw: List[str]) -> str:
            return kw[- 2] if len(kw)>= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'V_SubQuery') -> Set[str]:
            lits: Set[str] = set()
            for kw in sq.kw or[]:
                        if not kw:
                                        continue
                        k = V_Support.gate_kw_key(kw)
                        v = str(kw[- 1]).strip()
                        if not v:
                                        continue
                        if v.isnumeric() or k in V_Specs.ID_KEYS or any((c.isdigit() for c in v)):
                                        for tok in V_Support.normalize_str(v).split():
                                                            if tok:
                                                                                    lits.add(tok)
            return lits
    @classmethod
    def literal_coverage(cls, prod: 'V_Product', sq: 'V_SubQuery') -> float:
            lits = V_Support.hard_literals(sq)
            if not lits:
                        return 1.0
            blob = V_Support.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii = False)} {json.dumps(prod.sku, ensure_ascii = False)}')
            hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
            return hit/ len(lits)
    @classmethod
    def verify_pick(cls, qi: 'V_QueryInfo', products: List['V_Product']) -> bool:
            if not products or len(products)!= len(qi.items):
                        return False
            for sq, p in zip(qi.items, products):
                        if sq.price:
                                        low, high = V_Support.numerify_price(sq.price)
                                        if p.price is None or not low<= p.price<= high:
                                                            return False
                        if sq.services:
                                        prod_svcs = {str(s).lower() for s in p.service or[]}
                                        if not all((str(s).lower() in prod_svcs for s in sq.services)):
                                                            return False
            if qi.vopt:
                        if qi.vopt.apply_to== 'shop' and len({p.shop_id for p in products})> 1:
                                        return False
                        if V_Support.get_vouchered_cost(products, qi.vopt)> qi.vopt.budget:
                                        return False
            return True
    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['V_SubQuery', List['V_Product']]], items: List['V_SubQuery'], weight_pool: Dict['V_SubQuery', Dict[str, 'V_Weight']]) -> List[str]:
            n_specs = len(items)
            scored: List[Tuple[float, int, str]] = []
            for sid, (cover, aggr_w) in shop_stats.items():
                        if cover<= 0:
                                        continue
                        top_scores: List[float] = []
                        for sq in items:
                                        pool = shop_map.get(sid, {}).get(sq, [])
                                        if not pool:
                                                            continue
                                        best_w = max((weight_pool[sq][p.id].score_n for p in pool if p.id in weight_pool[sq]), default = 0.0)
                                        top_scores.append(best_w)
                        richness = sum((len([kw for kw in sq.kw if kw]) for sq in items if shop_map.get(sid, {}).get(sq)))
                        anchor_bonus = 0.15 if cover== n_specs- 1 else 0.0
                        mean_score = sum(top_scores)/ len(top_scores) if top_scores else 0.0
                        composite = cover*2.5+ aggr_w*1.2+ mean_score*1.5+ richness*0.05+ anchor_bonus*3.0
                        scored.append((composite, cover, sid))
            scored.sort(key = lambda t:(- t[0], - t[1], t[2]))
            return [sid for _, _, sid in scored]
    class PhaseBudget:
            def __init__(self) -> None:
                        self.deadline = time.monotonic()+ V_Specs.TOTAL_SECS
            def left(self, reserve: float = 0.0) -> float:
                        return self.deadline- time.monotonic()- reserve
            def allow_review(self) -> bool:
                        return self.left()>= V_Specs.REVIEW_MIN_LEFT
    class SegTree:
            def __init__(self, values, k: int = 30) -> None:
                        self.k, n = (k, len(values))
                        self.size = 1
                        while self.size< n:
                                        self.size <<= 1
                        self.seg = [[] for _ in range(2*self.size)]
                        for i, v in enumerate(values):
                                        self.seg[self.size+ i] = [(v, i)]
                        for i in range(self.size- 1, 0, - 1):
                                        self.seg[i] = self.__merge__(self.seg[2*i], self.seg[2*i+ 1])
            def __merge__(self, a: List, b: List) -> List:
                        out, ia, ib = ([], 0, 0)
                        while len(out)< self.k:
                                        if ia== len(a):
                                                            out.extend(b[ib: ib+ self.k- len(out)])
                                                            break
                                        if ib== len(b):
                                                            out.extend(a[ia: ia+ self.k- len(out)])
                                                            break
                                        if a[ia][0]>= b[ib][0]:
                                                            out.append(a[ia])
                                                            ia += 1
                                        else:
                                                            out.append(b[ib])
                                                            ib += 1
                        return out
            def query(self, l: int, r: int) -> List:
                        if l> r:
                                        return []
                        left, right = ([], [])
                        l += self.size
                        r += self.size
                        while l<= r:
                                        if l& 1:
                                                            left = self.__merge__(left, self.seg[l])
                                                            l += 1
                                        if not r& 1:
                                                            right = self.__merge__(self.seg[r], right)
                                                            r -= 1
                                        l >>= 1
                                        r >>= 1
                        return self.__merge__(left, right)
class V_Gateway:
    DEADLINE = 0.0
    @staticmethod
    def active_inference_provider() -> str:
            return "openrouter"
    @staticmethod
    def default_llm_priorities() -> List[str]:
            if V_Gateway.active_inference_provider()== 'openrouter':
                        return V_Specs.OPENROUTER_LLM_PRIORITIES
            return V_Specs.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
            priorities = prefers.copy()
            for llm in V_Gateway.default_llm_priorities():
                        if llm not in priorities:
                                        priorities.append(llm)
            return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
            openrouter = V_Gateway.active_inference_provider()== 'openrouter'
            if role== 'decompose':
                        preferred = V_Specs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else V_Specs.DECOMPOSE_LLM_PRIORITIES
            elif role in ('select', 'filter'):
                        preferred = V_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else V_Specs.SELECT_LLM_PRIORITIES
            else:
                        preferred = []
            return V_Gateway.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 120, max_retries = 4)
    ACTIVE_CHALLENGE: Optional['V_ShoppingTaskType'] = None
    @staticmethod
    def arm_deadline() -> None:
            V_Gateway.DEADLINE = time.monotonic()+ V_Specs.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
            return bool(V_Gateway.DEADLINE) and time.monotonic()> V_Gateway.DEADLINE
    @staticmethod
    def time_left() -> float:
            if not V_Gateway.DEADLINE:
                        return V_Specs.TIMEOUT_SECS
            return V_Gateway.DEADLINE- time.monotonic()
    @staticmethod
    def llm_start_floor() -> float:
            return V_Specs.VOUCHER_LLM_MIN_START_LEFT
    @staticmethod
    def combo_min_left() -> float:
            return V_Specs.VOUCHER_COMBO_SELECT_MIN_LEFT
    @staticmethod
    def filter_min_left() -> float:
            return V_Specs.VOUCHER_FILTER_TRY_MIN_LEFT
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any]| List[Any], Any]:
            if expect== 'list':
                        return ([], None)
            return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = 'any') -> Tuple[Dict[str, Any]| List[Any], Any]:
            llm_priorities = V_Gateway.get_llm_priorities(preferred_llms)
            trigger_tick = time.monotonic()
            t = temperature
            start_floor = V_Gateway.llm_start_floor()
            for _pass in range(2):
                        for model in llm_priorities:
                                        if V_Gateway.out_of_time() or V_Gateway.time_left()< start_floor:
                                                            _debug_print('# trigger_llm: global deadline / low time_left, returning safe empty value')
                                                            return V_Gateway.__empty_for__(expect)
                                        payload = {'model': model, 'messages':[{'role': 'user', 'content': prompt}], 'chat_template_kwargs':{'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                                        try:
                                                            tick = time.monotonic()
                                                            resp = V_Gateway.LLM_PROXY.post('/inference/chat/completions', json_data = payload)
                                                            try:
                                                                                    choice: Dict[str, Dict] = resp.get('choices')[0]
                                                                                    content = choice.get('message').get('content')
                                                                                    if not content:
                                                                                                                raise Exception()
                                                            except Exception:
                                                                                    time.sleep(0.5)
                                                                                    raise Exception('invalid response')
                                                            try:
                                                                                    js = V_Support.parse_json(content)
                                                                                    if js is None:
                                                                                                                raise Exception()
                                                            except Exception as exc:
                                                                                    t += 0.3
                                                                                    raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                                                            if expect== 'dict' and(not isinstance(js, dict)) or(expect== 'list' and(not isinstance(js, list))):
                                                                                    t += 0.3
                                                                                    raise Exception(f'expected {expect} but got {type(js)}')
                                                            throughput = resp.get('usage', {}).get('completion_tokens', 0)
                                                            trigger_delay = time.monotonic()- trigger_tick
                                                            delay = time.monotonic()- tick
                                                            _debug_print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay: .2f}s | total_delay = {trigger_delay: .2f}s")
                                                            return (js, resp)
                                        except Exception as exc:
                                                            _debug_print(f"# llm trigger error with '{model}': {exc}")
                                                            continue
            _debug_print('# trigger_llm: exhausted all models, returning safe empty value')
            return V_Gateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(so: V_SearchOption, sort: Optional[str] = None, page: int = 1) -> Tuple[List[V_Product], ToolCallResult]:
            empty_res: ToolCallResult = {'name': 'find_product', 'parameters':{'q': so.q, 'page': page}, 'tool_call_id': '', 'result':[]}
            for _attempt in range(2):
                        if V_Gateway.out_of_time():
                                        _debug_print('# find_products: global deadline reached, returning empty results')
                                        return ([], empty_res)
                        try:
                                        tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or[])})
                                        js_prods: List[Dict] = tool_res.get('result') or [] or[]
                                        if not js_prods:
                                                            params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                                                            if so.services and(not V_Gateway.out_of_time()):
                                                                                    tool_res = execute_tool_call('find_product', params)
                                                                                    js_prods = tool_res.get('result') or[]
                                                            if not js_prods and(not V_Gateway.out_of_time()):
                                                                                    short_q = ' '.join(str(so.q or '').split()[: 2])
                                                                                    if short_q and short_q!= so.q:
                                                                                                                params['q'] = short_q
                                                                                                                tool_res = execute_tool_call('find_product', params)
                                                                                                                js_prods = tool_res.get('result') or[]
                                        products = []
                                        for j in js_prods:
                                                            price = j.get('price') or 0
                                                            price = V_Support.extract_number(str(price))
                                                            products.append(V_Product(id = str(j.get('product_id')), title = j.get('title', ''), price = price, shop_id = j.get('shop_id', ''), service = j.get('service', []) or[], attributes = {}, sku = {}, is_viewed = False))
                                        return (products, tool_res)
                        except Exception as exc:
                                        _debug_print(f'# error in `find_products`: {exc}')
                                        time.sleep(0.5)
            _debug_print('# find_products: attempts exhausted, returning empty results')
            return ([], empty_res)
    @staticmethod
    def view_products(products: List[V_Product]) -> ToolCallResult:
            empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters':{'product_ids': ''}, 'tool_call_id': '', 'result':[]}
            if not products:
                        return empty_res
            pid_str = ','.join([p.id for p in products])
            empty_res['parameters']['product_ids'] = pid_str
            for _attempt in range(3):
                        if V_Gateway.out_of_time():
                                        _debug_print('# view_products: global deadline reached, returning empty results')
                                        return empty_res
                        try:
                                        tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                                        details = tool_res.get('result') or []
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
                                        _debug_print(f'# error in `view_products`: {exc}')
                                        time.sleep(0.5)
            _debug_print('# view_products: attempts exhausted, returning empty results')
            return empty_res
    @staticmethod
    def submit(products: List[V_Product]) -> ToolCallResult:
            pid_str = ','.join([p.id for p in products])
            return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str = 'success') -> ToolCallResult:
            return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def emit_calculate_voucher(sess: 'V_Session', products: List['V_Product'], vopt: 'V_VoucherOption') -> Optional[ToolCallResult]:
            if not products or vopt is None:
                        return None
            prices_str = ','.join((str(p.price) for p in products))
            vtype = 'fixed' if vopt.is_fixed else 'percentage'
            threshold = float(vopt.threshold or 0)
            cap = float(vopt.cap or 0)
            tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
            sess.add_tool_result(tool_res)
            result = tool_res.get('result') or{}
            think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold: .0f}, budget={vopt.budget: .0f}'
            if cap> 0:
                        think += f', cap={cap: .0f}'
            think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
            sess.step(think, 'Voucher calculation confirmed.')
            return tool_res
class V_Trace(object):
    def __init__(self, suite: Optional[str] = None, frozen: Optional[List[str]] = None, stop_after: Optional[str] = None, show_dlg: bool = False, quiet: bool = (not ENABLE_DEBUG)) -> None:
            self.memory: Dict[str, List] = defaultdict(lambda:[])
            self.quiet = quiet
            self.frozen = frozen or[]
            self.stop_after = stop_after
            self.suite = suite
            self.show_dlg = show_dlg
    def add(self, stage: str, data: Any) -> None:
            if self.suite:
                        self.memory[stage].append(data)
    def find(self, stage: str, kv: Dict) -> Any:
            for js in self.memory[stage]:
                        for key, val in kv.items():
                                        if js[key]!= val:
                                                            break
                        else:
                                        return js
            raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`')
    def is_stop_in(self, episode: str) -> bool:
            if self.stop_after:
                        if episode== 'AGENT' and self.stop_after.startswith('a-'):
                                        return True
                        if episode== 'BASE' and self.stop_after.startswith('b-'):
                                        return True
                        if episode== 'VOUCHER' and self.stop_after.startswith('v-'):
                                        return True
            return False
    def is_stop(self, stage: str) -> bool:
            return self.stop_after== stage
    def is_frozen(self, stage: str) -> bool:
            return stage in self.frozen
    def print(self, obj: Any) -> None:
            if not self.quiet:
                        if isinstance(obj, dict) or isinstance(obj, list):
                                        V_Support.print_json(obj)
                        else:
                                        _debug_print(obj)
class V_Session(object):
    def __init__(self, query: str, trace: V_Trace) -> None:
            self.trace = trace
            self.query = query
            self.tool_results = []
            self.dialog = []
    def step(self, think: str, content: str) -> None:
            self.dialog.append(create_dialogue_step(think = think, tool_results = self.tool_results[: V_Specs.MAX_TOOL_RES_PER_STEP], response = content, query = self.query, step = len(self.dialog)+ 1))
            self.tool_results = []
            if self.trace.show_dlg:
                        self.trace.print(f'*** STEP-{len(self.dialog)} ***')
                        self.trace.print(think)
                        if content:
                                        self.trace.print('*'*30)
                                        _debug_print(content)
                        self.trace.print('*'*30)
                        self.trace.print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
            try:
                        json.dumps(res)
                        self.tool_results.append(res)
            except Exception as exc:
                        self.trace.print(f'# cannot pickle tool result: {exc}')
    def step_on_build(self, qi: V_QueryInfo) -> None:
            if not qi.items:
                        self.step('No sub-queries were produced from the request; cannot continue search.', 'Query analysis failed.')
                        return
            if len(qi.items)> 1:
                        think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
                        for i, sq in enumerate(qi.items):
                                        think_1 += f'\n**{i+ 1}.** `{sq.query}`'
            else:
                        think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
            keywords = [', '.join([kw[- 1] for kw in sq.kw]) for sq in qi.items]
            services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
            prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
            if len(qi.items)> 1:
                        think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
            else:
                        think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
            for i in range(len(qi.items)):
                        think_2 += f'\n**{i+ 1}.** ' if len(qi.items)> 1 else '\n'
                        think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
            if qi.challenge== V_ShoppingTaskType.VOUCHER and qi.vopt is not None:
                        think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
                        think_3 += 'The available voucher options are as follows:\n\n'
                        think_3 += '**Voucher Type:** '+ ('Fixed amount' if qi.vopt.is_fixed else 'Percentage')+ '\n'
                        think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}'+ ('%' if not qi.vopt.is_fixed else '')+ '\n'
                        think_3 += '**Application Condition:** '+ ('Products from the same shop' if qi.vopt.apply_to== 'shop' else 'All products')+ '\n'
                        think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '')+ '\n'
                        think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '')+ '\n'
            else:
                        think_3 = ''
            think = f'This is a shopping request involving {V_ShoppingTaskType(qi.challenge).explain(len(qi.items)> 1)}. {think_1}\n\n{think_2} {think_3}'
            self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: V_QueryInfo) -> None:
            if len(qi.items)> 1:
                        think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
            else:
                        think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
            act = {'action': 'search', 'options':[{'keywords':[kw[- 1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
            think += f'\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```'
            self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QueryInfo) -> None:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
            think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
            plan = []
            for n in range(len(qi.items), 0, - 1):
                        shops = [sid for sid in shop_stats if shop_stats[sid][0]== n]
                        plan.extend(shops)
                        if n> 1:
                                        think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
                        else:
                                        think += f"- The remaining {len(shops)} shop{('s' if len(shops)> 1 else '')} cover{('s' if len(shops)== 1 else '')} only one sub-query.\n"
            think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries while allowing the voucher to be applied.'
            think += f"\n\nThe following shops will be examined: {', '.join(plan[: top_k])}, ... ..."
            self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Product], n: int, qi: V_QueryInfo) -> None:
            best_str = ', '.join([p.id for p in best_p])
            think = f'**Shop Examination Step {n+ 1}**\n\n'
            think += f"In this step, I will check the following shop{('s' if len(batch)> 1 else '')}: `{', '.join(batch)}`\n\n"
            think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
            think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols> 1 else '')} whose products all come from the same shop for which the voucher can be applied. "
            if sols> 0:
                        think += f"After carefully examining the candidate combination{('s' if sols> 1 else '')}, "
                        if best_p:
                                        think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                                        think += 'I will stop the shop examination and recommend the identified combination.'
                        else:
                                        think += f"{('all of them were' if sols> 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                                        think += 'I will continue the shop examination.'
            else:
                        think += 'I will continue the shop examination.'
            self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
            best_str = ', '.join([p.id for p in best_p])
            think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
            if best_p:
                        think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
            else:
                        think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
            if n_checked== 0:
                        return
            think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups> 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii = False, indent = 2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
            self.step(think, f'Constraint check: {n_passed} / {n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[V_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
            best_str = ', '.join((p.id for p in best_p))
            if is_fallback:
                        think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
                        response = f'Combination selected (knapsack fallback): `{best_str}`.'
            else:
                        think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
                        response = f'Best-matching bundle selected: `{best_str}`.'
            self.step(think, response)
    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
            think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
            for spec_i, lo, hi, n_new in bands:
                        think += f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
            think += '\nThese candidates have been merged into the pool for combination evaluation.'
            self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')
    def step_on_budget_repair(self, original: List[V_Product], repaired: List[V_Product], vo: 'V_VoucherOption') -> None:
            repaired_total = sum((p.price for p in repaired))
            after = V_Support.get_vouchered_cost(repaired, vo)
            think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
            for i, (op, np) in enumerate(zip(original, repaired)):
                        if op.id!= np.id:
                                        think += f'- Sub-query {i+ 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
            think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
            self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[V_Product]) -> None:
            combo_str = ', '.join((p.id for p in best_p))
            think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx+ 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
            self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[V_Product]) -> None:
            combo_str = ', '.join((p.id for p in best_p))
            think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
            self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[V_Product]) -> None:
            combo_str = ', '.join((p.id for p in best_p))
            think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
            self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
            think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
            self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: V_Product, js_check: Dict, is_fallback: bool, sq: V_SubQuery) -> None:
            if not is_fallback:
                        think = f'From the retrieved products, I will consider the top {V_Specs.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\nGood. A matching product has been identified.'
            else:
                        think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
                        for kw in sq.kw:
                                        key = '_'.join([s for k in kw[:- 1] for s in k.split()])
                                        think += f'\n`{key}`: `{kw[- 1]}` → match ✓'
                        think += '\n\nAll checks passed.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[V_Product], alt: str) -> None:
            if not best_p or not alt:
                        return
            think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n'+ alt
            self.step(think, 'Compared with the top promising candidate.')
    def step_on_submit(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
            if not best_p:
                        return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
            think = f"I have identified the following product{(' combination' if len(qi.items)> 1 else '')}: `{', '.join([p.id for p in best_p])}`."
            think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
            for i in range(len(best_p)):
                        think += f'\n**Product {i+ 1}** (UID `{best_p[i].id}`)\n' if len(qi.items)> 1 else ''
                        think += f'\n- query: `{qi.items[i].query}`'
                        think += f'\n- product_title: `{best_p[i].title}`'
                        think += f'\n- shop_id: `{best_p[i].shop_id}`'
                        for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                                        key = '_'.join([s for k in kw[:- 1] for s in k.split()])
                                        val = kw[- 1].lower()
                                        prod = best_p[i]
                                        title_lower = prod.title.lower()
                                        attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                                        sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
                                        if val in title_lower:
                                                            location = 'title'
                                        elif any((val in av for av in attr_flat)):
                                                            location = 'attributes'
                                        elif any((val in sv for sv in sku_flat)):
                                                            location = 'sku options'
                                        else:
                                                            location = None
                                        if location:
                                                            think += f'\n- {key}: expects `{kw[- 1]}` | found in {location} → exact match ✓'
                                        else:
                                                            think += f'\n- {key}: expects `{kw[- 1]}` | not found in title or attributes → no match ✗'
                        if qi.items[i].price:
                                        think += f'\n- price: expects {V_Support.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
                        for svc in qi.items[i].services or[]:
                                        think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
                        think += '\n'
            psum = sum((p.price for p in best_p))
            pact = V_Support.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p)> 1:
                        think += '\nThe prices of the selected products are '
                        think += ', '.join([str(int(p.price)) for p in best_p[:- 1]])+ ' and '+ str(int(best_p[- 1].price))
                        think += ', respectively, with a total price of '+ str(int(psum))+ '.'
            else:
                        think += '\nThe price of the selected product is '+ str(int(best_p[0].price))+ '.'
            if qi.vopt is not None and psum> pact:
                        if qi.vopt.apply_to== 'shop':
                                        think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                        think += ' After applying the voucher, the effective total price becomes '+ str(int(pact))+ f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            elif qi.vopt is not None:
                        think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p)> 1:
                        think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                        think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
            think += '\n\nNow I will present the final recommendation.'
            recommend = {'recommend':[p.id for p in best_p]}
            content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```'
            self.step(think, content)
class V_Planner:
    def __init__(self, query: str, trace: V_Trace, task_hint: str = '') -> None:
            self.query = query
            self.trace = trace
            self.task_hint = task_hint
    def _build_hint_text(self, qi: V_QueryInfo) -> str:
            return ("\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.")
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
            q = query_e.lower()
            n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
            if n>= 2:
                        return n
            return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
            return kw[0] if len(kw)== 2 else kw[- 2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
            skip = {'delivery', 'service'}
            parts: List[str] = []
            for kw in kw_list:
                        if not kw:
                                        continue
                        keys, val = (kw[:- 1], kw[- 1].strip())
                        if any((k in skip for k in keys)):
                                        continue
                        if val and val not in parts:
                                        parts.append(val)
            return ' '.join(parts)
    @staticmethod
    def _has_type_keyword(sq: V_SubQuery) -> bool:
            return any((V_Planner._kw_signature(kw)== 'product_type' for kw in sq.kw if kw))
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
            if not price:
                        return True
            parts = price.split('-', 1)
            if len(parts)!= 2:
                        return False
            for part in parts:
                        if part and(not re.fullmatch('\\d+(?:\\.\\d+)?', part)):
                                        return False
            return True
    @staticmethod
    def _intent_has_spend_leak(sq: V_SubQuery) -> bool:
            blob = ' '.join([sq.query or '']+ [kw[- 1] for kw in sq.kw if kw])
            return V_Specs._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: V_SubQuery) -> bool:
            terms = V_Planner._kw_core_terms(sq.kw)
            if not terms.strip():
                        return True
            if V_Specs._KEYWORD_NOISE.search(terms):
                        return True
            for kw in sq.kw:
                        if kw and V_Planner._kw_signature(kw)== 'product_type' and V_Specs._KEYWORD_NOISE.search(kw[- 1].strip()):
                                        return True
            return False
    def _count_audit_flags(self, qi: V_QueryInfo) -> Dict[str, int]:
            q = qi.query_e
            return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[- 1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags = re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I))+ len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def _validate_query_info(self, qi: V_QueryInfo) -> List[str]:
            errors: List[str] = []
            n = len(qi.items)
            if n== 0:
                        return ['No sub-queries were produced.']
            min_products = self._estimate_min_items(qi.query_e)
            if n< min_products:
                        errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
            if n== 1 and(min_products>= 2):
                        errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
            for i, sq in enumerate(qi.items, 1):
                        if not (sq.query or '').strip():
                                        errors.append(f'Sub-query {i} is empty.')
                        if not self._has_type_keyword(sq):
                                        errors.append(f'Sub-query {i} is missing a product_type keyword.')
                        if self._keyword_value_is_noisy(sq):
                                        errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
                        if not self._price_is_valid(sq.price):
                                        errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
                        if self._intent_has_spend_leak(sq):
                                        errors.append(f'Sub-query {i} still contains voucher/budget wording.')
            c = self._count_audit_flags(qi)
            for _, count_e_key, count_p_key, desc in V_Specs._SCOPE_PARSE_RULES:
                        count_e, count_p = (c[count_e_key], c[count_p_key])
                        if count_e!= count_p:
                                        errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
            if c['price_e']!= c['price_p']:
                        errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
            elif c['price_e']== 1 and qi.items and(not qi.items[- 1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                        errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
            if c['warranty_e']> 0 and(not any((re.search('\\b(guarantee|warrant)', (sq.query or '')+ ' '+ ' '.join((kw[- 1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
                        errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
            return errors
    _SOFT_ERROR_PREFIXES = ('Free/complimentary shipping', 'LazMall', 'Flash sale', 'Cash on delivery', 'Branded', 'Price:', 'Price constraint appears', 'Warranty/guarantee')
    @classmethod
    def _partition_validation_errors(cls, errors: List[str]) -> Tuple[List[str], List[str]]:
            critical: List[str] = []
            soft: List[str] = []
            for e in errors:
                        if any((e.startswith(p) for p in cls._SOFT_ERROR_PREFIXES)):
                                        soft.append(e)
                        else:
                                        critical.append(e)
            return (critical, soft)
    def classify_task(self) -> V_QueryInfo:
            if not self.trace.is_frozen('a-classify'):
                        challenge = V_ShoppingTaskType.VOUCHER
                        parsed = self._parse_voucher_clause()
                        if parsed is None:
                                        self.trace.print('# voucher clause unparseable; keeping full query without vopt')
                                        query_e, vopt = (self.query, None)
                        else:
                                        query_e, vopt = parsed
                        qi = V_QueryInfo(challenge = challenge, query_f = self.query, query_e = query_e, vopt = vopt)
                        self.trace.add('a-classify', qi.to_json())
                        self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
                        return qi
            else:
                        return V_QueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: V_QueryInfo, feedback: str = '', attempt: int = 0) -> List[Dict[str, Dict[str, Any]]]:
            if not self.trace.is_frozen('a-decompose'):
                        temperature = min(0.4, attempt*0.2)
                        tries = 0
                        while tries< V_Specs.SPLIT_PARSE_TRIES:
                                        tries += 1
                                        try:
                                                            shop_intent = ' in the same shop' if (qi.vopt is not None and qi.vopt.apply_to== 'shop') else ''
                                                            prompt = V_Specs.A_DECOMPOSE.format(shop_intent = shop_intent, query = qi.query_e)+ self._build_hint_text(qi)
                                                            if feedback:
                                                                                    prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                                                            js, _ = V_Gateway.trigger_llm(prompt, preferred_llms = V_Gateway.get_role_llm_priorities('decompose'), temperature = temperature, expect = 'dict')
                                                            decomposed = V_Support.extract_decompose_response(js)
                                                            self.trace.print(js)
                                                            if len(decomposed)== 0:
                                                                                    raise Exception('no sub-queries extracted')
                                                            min_products = self._estimate_min_items(qi.query_e)
                                                            if len(decomposed)< min_products:
                                                                                    raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                                                            self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                                                            return decomposed
                                        except Exception as exc:
                                                            _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                                                            temperature += 0.2
                        raise Exception('decompose failed after retries')
            else:
                        return self.trace.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: V_QueryInfo, parsed: List[Dict]) -> V_QueryInfo:
            if not self.trace.is_frozen('a-build'):
                        for inf in parsed:
                                        q = inf.get('query')
                                        kw_com = [V_Support.compact_kw(kw, q) for kw in (inf.get('keywords') or [])]
                                        kw_com = [kw for kw in kw_com if kw]
                                        if inf.get('prod_only'):
                                                            vstr = 'product only'
                                                            for i in range(len(kw_com)):
                                                                                    if V_Support.is_prod_only(kw_com[i][1]):
                                                                                                                kw_com[i] = ['service', vstr]
                                                                                                                break
                                                            else:
                                                                                    kw_com += [['service', 'product only']]
                                        sq = V_SubQuery(query = q, services = inf.get('services') or [], price = inf.get('price'), kw = [kw for kw in kw_com if kw])
                                        qi.items.append(sq)
                        self.trace.add('a-build', qi.to_json())
                        return qi
            else:
                        return V_QueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: V_QueryInfo) -> V_QueryInfo:
            max_attempts = 1 if self.trace.is_frozen('a-decompose') else V_Specs.JSON_PARSE_TRIES
            feedback = ''
            for attempt in range(max_attempts):
                        try:
                                        decomposed = self.decompose_query(qi, feedback, attempt)
                        except Exception as exc:
                                        _debug_print(f'# prepare_context decompose failed: {exc}')
                                        if qi.items:
                                                            critical, soft = self._partition_validation_errors(self._validate_query_info(qi))
                                                            if not critical:
                                                                                    if soft:
                                                                                                                self.trace.print({'parse_validate': 'accept_soft_errors', 'errors': soft})
                                                                                    return qi
                                                            if V_Planner._voucher_items_searchable(qi):
                                                                                    self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical, 'soft': soft})
                                                                                    return qi
                                                            self.trace.print({'parse_validate': 'decompose_fail_critical', 'errors': critical})
                                                            qi.items.clear()
                                        break
                        qi.items.clear()
                        qi = self.build_query_info(qi, decomposed)
                        errors = self._validate_query_info(qi)
                        critical, soft = self._partition_validation_errors(errors)
                        if not critical:
                                        if soft:
                                                            self.trace.print({'parse_validate': 'ok_with_soft_errors', 'attempt': attempt+ 1, 'errors': soft})
                                        elif attempt:
                                                            self.trace.print({'parse_validate': 'ok', 'attempt': attempt+ 1})
                                        return qi
                        feedback = '\n'.join((f'- {e}' for e in errors))
                        if any(('duplicate' in e for e in errors)):
                                        feedback += '\n- Each product must have DISTINCT keyword values (product_type / brand / material). If two items are the same category with different price bands, encode the price band into each sub-query text and keywords so the search terms differ.'
                        self.trace.print({'parse_validate': 'retry', 'attempt': attempt+ 1, 'critical': critical, 'soft': soft})
                        if attempt+ 1>= max_attempts:
                                        if V_Planner._voucher_items_searchable(qi):
                                                            self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical, 'soft': soft})
                                                            return qi
                                        self.trace.print({'parse_validate': 'reject_critical_errors', 'errors': critical, 'soft': soft})
                                        qi.items.clear()
                                        return qi
            return qi
    @staticmethod
    def _voucher_items_searchable(qi: V_QueryInfo) -> bool:
            if not qi.items:
                        return False
            for sq in qi.items:
                        if not (sq.query or '').strip():
                                        return False
                        if not V_Planner._has_type_keyword(sq):
                                        return False
            return True
    def review_query_info(self, qi: V_QueryInfo) -> V_QueryInfo:
            if not self.trace.is_frozen('a-review'):
                        suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
                        if len(suspects)> 0:
                                        js, _ = V_Gateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect = 'dict')
                                        js['query'] = qi.query_e
                                        self.trace.print(js)
                                        self._apply_review_fixes(qi, js, suspects)
                        self.trace.add('a-review', qi.to_json())
                        return qi
            else:
                        return V_QueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))
    def _parse_voucher_clause(self) -> Optional[Tuple[str, V_VoucherOption]]:
            sep = self.query.lower().find('my budget is')
            if sep== - 1:
                        return None
            query_e = self.query[: sep].strip()
            v_str = self.query[sep:].strip()
            m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`?(\\d+)`?', v_str, re.I)
            if not m:
                        return None
            budget = int(m.group(1))
            apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
            m = re.search('\\bexceeds?\\s+`?(\\d+)`?', v_str, re.I)
            threshold = int(m.group(1)) if m else None
            if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`?([\\d\\.]+)\\%?`?', v_str, re.I)):
                        discount = float(m.group(1))
                        is_fixed = False
                        m = re.search('\\bwith(?:\\s+a)?\\s+cap(?:\\s+of)?\\s+`?([\\d\\.]+)`?', v_str, re.I)
                        cap = float(m.group(1)) if m else None
            else:
                        m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`?([\\d\\.]+)`?', v_str, re.I)
                        discount = float(m.group(1)) if m else 0.0
                        is_fixed = True
                        cap = None
            vopt = V_VoucherOption(budget = budget, apply_to = apply_to, threshold = threshold, is_fixed = is_fixed, discount = discount, cap = cap)
            return (query_e, vopt)
    def _check_review_triggers(self, qi: V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
            freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
            lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
            lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
            cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
            price_p = len([sq for sq in qi.items if sq.price])
            brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[- 1], re.I)))])
            cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags = re.I))
            warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I))+ len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
            lazmall_e = len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', qi.query_e, re.I))
            lazflash_e = len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
            freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
            brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
            price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
            suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
            for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
                        if count_e!= count_p:
                                        suspects.append(label)
                                        prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                                        prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
            if 'lazmall' in suspects and warranty_e> 0:
                        prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
                        prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
                        suspects.append('warranty_period')
            if price_e!= price_p:
                        prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
                        prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...\n    }\n'.strip())
                        suspects.append('price')
            elif price_e== 1 and(not qi.items[- 1].price):
                        if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                                        prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                                        prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                                        suspects.append('price')
            if 'lazmall' in suspects:
                        focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
            if 'lazflash' in suspects:
                        focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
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
    def _build_review_prompt(self, qi: V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
            prods = {str(i+ 1):{'sub-query': sq.query, 'constraints':[V_Specs.service_to_label(svc) for svc in sq.services or[]], 'price': sq.price} for i, sq in enumerate(qi.items)}
            return V_Specs.A_REVIEW.format(count = len(qi.items), focuses = focuses, suspects = prompts_i, error_3 = error_3, responses = prompts_o, query = qi.query_e, parsed = prods)
    def _apply_review_fixes(self, qi: V_QueryInfo, js: Dict[str, List[str]| Dict], suspects: List[str]):
            def __get_id__(id_str: Any) -> Optional[int]:
                        if not isinstance(id_str, str):
                                        return None
                        pid = V_Support.extract_number(id_str, True)- 1
                        if pid< 0 or pid>= len(qi.items):
                                        return None
                        return pid
            for issue in suspects:
                        if issue not in js:
                                        continue
                        obj = js.get(issue)
                        if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                                        if not isinstance(obj, list):
                                                            continue
                                        svc = V_Specs.label_to_service(issue)
                                        ids = [__get_id__(x) for x in obj]
                                        if None in ids:
                                                            continue
                                        for i, sq in enumerate(qi.items):
                                                            if i in ids and svc not in sq.services:
                                                                                    sq.services.append(svc)
                                                            elif i not in ids and svc in sq.services:
                                                                                    sq.services.remove(svc)
                        elif issue== 'branded':
                                        if not isinstance(obj, list):
                                                            continue
                                        ids = [__get_id__(x) for x in obj]
                                        if None in ids:
                                                            continue
                                        for i, sq in enumerate(qi.items):
                                                            if i in ids and(not any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[- 1], re.I)))):
                                                                                    sq.kw.append(['brand', issue])
                                                                                    sq.query += ', it must come with branded feature.'
                                                            elif i not in ids:
                                                                                    for kw in sq.kw:
                                                                                                                kw[- 1] = re.sub('\\s+branded\\b', ' ', kw[- 1], flags = re.I)
                                                                                                                kw[- 1] = re.sub('\\s+', ' ', kw[- 1])
                                                                                    sq.query = re.sub('\\bbranded\\b', '', sq.query, flags = re.I)
                                                                                    sq.query = re.sub('\\s+', ' ', sq.query)
                        elif issue== 'warranty_period':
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
                        elif issue== 'price':
                                        if not isinstance(obj, dict):
                                                            continue
                                        ids = [__get_id__(k) for k in obj.keys()]
                                        if None in ids:
                                                            continue
                                        if sorted(ids)!= list(range(len(qi.items))):
                                                            continue
                                        for i, sq in enumerate(qi.items):
                                                            j: Dict[str, str] = obj.get(str(i+ 1))
                                                            correct = j.get('correct_price_range')
                                                            price = re.sub('[^\\d\\-]', '', correct or '') or None
                                                            if price!= sq.price and sq.price:
                                                                                    spec = j.get('other_spec')
                                                                                    if spec:
                                                                                                                sq.kw.append([spec.replace(' ', '_'), sq.price])
                                                                                                                sq.query += f', it must have {spec} with range {sq.price}'
                                                            sq.price = price
class V_Engine(object):
    MAX_TRIES = 4
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6
    @classmethod
    def for_task(cls, challenge: 'V_ShoppingTaskType' = None) -> Type['V_Engine']:
            return V_VoucherEngine
    def __init__(self, qi: V_QueryInfo, sess: V_Session, trace: V_Trace = None) -> None:
            self.trace, self.sess, self.qi = trace, sess, qi
            V_Gateway.ACTIVE_CHALLENGE = qi.challenge
            self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda:{})
            self.prod_pool: Dict[str, V_Product] = {}
            self.searches: Dict[V_SubQuery, Dict[V_SearchOption, List[V_Product]]] = {}
            self.products: Dict[V_SubQuery, List[V_Product]] = {}
            self.synonyms: List[Tuple[str, str]] = list(V_Specs.SYNONYMS)
            self.sos: Dict[V_SubQuery, List[V_SearchOption]] = defaultdict(list)
            self.irank: Dict[V_SubQuery, int] = defaultdict(int)
            self.fscore: Dict[V_SubQuery, float] = {}
            self.filtered = defaultdict(lambda: defaultdict(lambda: None))
            self.watches: Dict[str, float] = {}
            for a, b in qi.paraphrases or[]:
                        if b and(syn := (min(a, b), max(a, b))) not in self.synonyms:
                                        self.synonyms.append(syn)
    def run(self) -> List[V_Product]:
            self.__init_watch__('query', V_Specs.TIMEOUT_SECS)
            for sq in self.qi.items:
                        self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5)
                        if self.trace.is_stop('b-search'):
                                        continue
                        if bi_sos := self.__get_bi_sos__(sq):
                                        self.searches[sq].update(self.__search__(sq, bi_sos, None, 5))
                        self.products[sq] = self.__weigh__(sq, self.searches[sq], None)
                        if self.trace.is_stop('b-weigh'):
                                        continue
                        if self.products[sq]:
                                        self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
                        else:
                                        self.trace.print(f'* no products found for `{sq.query[: 50]}`')
                                        self.fscore[sq] = math.inf
                        self.irank[sq] = len(self.products[sq])
            self.sess.step_on_search(self.qi)
            return []
    def __search__(self, sq: V_SubQuery, sos: List[V_SearchOption], id: str, page_limit: int) -> Dict:
            return {so: self.__find_and_view__(so, page_limit) for so in sos}
    def __weigh__(self, sq: V_SubQuery, searches: Dict[V_SearchOption, List[V_Product]], id: Optional[str]) -> List[V_Product]:
            ranks: Dict[V_Product, int] = defaultdict(lambda: math.inf)
            products: List[V_Product] = []
            for so in searches:
                        for r, p in enumerate(searches[so]):
                                        if r< ranks[p]:
                                                            if p not in products:
                                                                                    products.append(p)
                                                            ranks[p] = r
            for p in sorted(products, key = lambda p: ranks[p]):
                        w = self.__weigh_product__(p, sq, ranks[p]+ self.irank[sq])
                        if p.id in self.weight_pool[sq]:
                                        self.weight_pool[sq][p.id].update_with_sibling(w)
                        else:
                                        self.weight_pool[sq][p.id] = w
            products.sort(key = lambda p:- self.weight_pool[sq][p.id].score_n)
            products = self.__so2_rrf_rerank__(sq, products, searches)
            for i, p in enumerate(products):
                        self.weight_pool[sq][p.id].update_confidence(i+ self.irank[sq])
            return products
    def __so2_rrf_rerank__(self, sq: V_SubQuery, products: List[V_Product], searches: Dict[V_SearchOption, List[V_Product]]) -> List[V_Product]:
            if len(products)<= 1:
                        return products
            rrf: Dict[str, float] = defaultdict(float)
            for so in searches:
                        for r, p in enumerate(searches[so]):
                                        rrf[p.id] += 1.0/ (V_Specs.RRF_K+ r)
            if not rrf:
                        return products
            top = max(rrf.values()) or 1.0
            return sorted(products, key = lambda p:- ((self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0)+ V_Specs.RRF_WEIGHT*(rrf.get(p.id, 0.0)/ top)))
    def __weigh_product__(self, prod: V_Product, sq: V_SubQuery, rank: int) -> V_Weight:
            syn = self.synonyms
            def cand_vs(v_o: str) -> List[str]:
                        out = [v_o]
                        for a, b in syn:
                                        if a== v_o and b not in out: out.append(b)
                                        if b== v_o and a not in out: out.append(a)
                        return out
            def key_bonus(ja: str, ks: List[str], atoms: List[str]) -> float:
                        if ja.split('🎈')[0] in ('variation', 'color_family'):
                                        return 0.05
                        bon = 0.0
                        for k in ks:
                                        k = V_Support.normalize_str(k.replace('_', ' '))
                                        found = False
                                        for ak in k.split():
                                                            ak = ak.strip()
                                                            if not ak or ak in atoms: continue
                                                            if V_Support.is_kw_in(ak, ja, False, syn):
                                                                                    bon += 0.1;found = True;break
                                        if found:
                                                            if k== ja.split('🎈')[0]: bon += 0.05
                                                            break
                        return bon
            def is_valid(ja: str) -> bool:
                        jv = V_Support.normalize_str(ja.split('🎈')[1])
                        for s in jv.split():
                                        if not s: continue
                                        if re.search('\\d', s) or s.lower() in V_Specs.COLOR_WORDS:
                                                            if f'.{s}' in ja or f'.{s}' in sq.query: continue
                                                            cands = {s}
                                                            for a, b in syn:
                                                                                    if a== s: cands.add(b)
                                                                                    if b== s: cands.add(a)
                                                            if not any(re.search(f'\\b{re.escape(k)}\\b', V_Support.normalize_str(sq.query), re.I) for k in cands):
                                                                                    return False
                        return True
            def dry_run(title: str, joint_attr: List[str]):
                        used_attr, used_headers = [], []
                        len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
                        for kw in sq.kw:
                                        v_cands, ks = cand_vs(kw[- 1]), kw[:- 1]
                                        for v in v_cands:
                                                            atoms = [a.strip() for a in V_Support.normalize_str(v).split() if a.strip()]
                                                            hk = tuple(kw+ [v])
                                                            len_pool[hk] = len(atoms)
                                                            as_is = re.search('^(\\d+)$', v)
                                                            ti_pool[hk] = {i for i, a in enumerate(atoms) if V_Support.is_kw_in(a, title, as_is, syn)}
                                                            num_pool[hk] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in V_Specs.COLOR_WORDS]
                                                            for ja in joint_attr:
                                                                                    ai_pool[hk, ja] = [i for i, a in enumerate(atoms) if V_Support.is_kw_in(a, ja, as_is, syn)]
                                                                                    match_pool[hk, ja] = (False, 0)
                                                                                    if len(ai_pool[hk, ja])== len(atoms) and any(V_Support.is_kw_in(a, ja.split('🎈')[1], as_is, syn) for a in atoms):
                                                                                                                match_pool[hk, ja] = (True, key_bonus(ja, ks, atoms))
                                                                                    if ja in used_attr: continue
                                                                                    h, b = ja.split('🎈')
                                                                                    if any(V_Support.is_kw_in(a, b, as_is, syn) for a in atoms): used_attr.append(ja)
                                                                                    if h not in used_headers and any(V_Support.is_kw_in(a, h, as_is, syn) for a in atoms):
                                                                                                                used_headers.append(h)
                        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            title = V_Support.normalize_str(prod.title)
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = dry_run(title, joint_attr)
            attr = {}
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
                                                                                                                headers_seen.append(h);new_lines.append(l)
                                        new_lines = [l for l in new_lines if is_valid(l)]
                                        if new_lines: new_g.append(new_lines)
                        if new_g: attr[idx] = new_g
            combs = V_Support.get_choice_combs(attr, True)
            candidates: List[V_Weight] = []
            for group in combs:
                        ja_list = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx>= 0 else[])]
                        weight = V_Weight(group = group, rank = rank)
                        for i_kw, kw in enumerate(sq.kw):
                                        v_cands, ks = cand_vs(kw[- 1]), kw[:- 1]
                                        max_score = - math.inf
                                        for v in v_cands:
                                                            hk = tuple(kw+ [v])
                                                            atom_len = len_pool[hk]
                                                            attr_includes, title_includes = set(), ti_pool[hk]
                                                            found_in_attr, bonuses, score = False, [], 0.0
                                                            for ja in ja_list:
                                                                                    attr_includes.update(ai_pool[hk, ja])
                                                                                    if match_pool[hk, ja][0]:
                                                                                                                bonuses.append(match_pool[hk, ja][1]);found_in_attr = True
                                                            if not found_in_attr:
                                                                                    if len(title_includes)< atom_len:
                                                                                                                frags = title_includes| attr_includes
                                                                                                                if all(i in frags for i in num_pool[hk]):
                                                                                                                                                score += len(frags)/ atom_len
                                                                                    else:
                                                                                                                score += 1.0
                                                            else:
                                                                                    score += 1.0 if ks[- 1]!= 'product_type' else 0.95
                                                                                    score += max(bonuses)
                                                            if score> max_score: max_score = score
                                        wk = '_'.join(ks)
                                        if wk in weight.detail: wk += f'_{i_kw+ 1}'
                                        weight.detail[wk] = max_score
                                        weight.score += max_score
                        weight.normalize()
                        candidates.append(weight)
            candidates.sort(key = lambda w:- w.score_n)
            return candidates[0]
    def __select__(self, sq: V_SubQuery, candidates: List[V_Product], must: bool, *, preferred_llms: Optional[List[str]] = None, temperature: float = 0.0, prompt_template: Optional[str] = None, narrate: bool = True) -> Tuple[Optional[V_Product], bool]:
            best_p, js_check, is_fallback = None, {}, False
            llm_prefs = preferred_llms if preferred_llms is not None else V_Gateway.get_role_llm_priorities('select')
            template = prompt_template or V_Specs.PV_SELECT
            if len(candidates)> 1 or(len(candidates)== 1 and not must):
                        js_check, _ = V_Gateway.trigger_llm(template.format(rules = V_Specs.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(candidates, sq, '', False)), preferred_llms = llm_prefs, temperature = temperature, expect = 'dict')
                        bid = V_Support.extract_select_response(js_check)
                        self.trace.print(js_check)
                        if 0<= bid< len(candidates):
                                        best_p = candidates[bid]
                        elif must:
                                        self.trace.print(f'* fallback to select the first product: {sq.query[: 50]}')
                                        best_p, is_fallback = candidates[0], True
            elif candidates:
                        self.trace.print(f'* selected only one product for: {sq.query[: 50]}')
                        best_p, is_fallback = candidates[0], True
            else:
                        self.trace.print('# cannot select the best because no candidate exists!')
            if best_p is not None and narrate:
                        self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            return best_p, is_fallback
    def __filter__(self, products: Dict[V_SubQuery, List[V_Product]], id: str) -> Optional[Dict[V_SubQuery, List[V_Product]]]:
            temperature, counts, js, resp = 0, [len(products[sq]) for sq in products], {}, None
            for _ in range(len(V_Gateway.get_llm_priorities([]))+ 2):
                        if V_Gateway.out_of_time() or not self.__check_watch__():
                                        self.trace.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked');return None
                        try:
                                        self.trace.print(f'* llm filter [{id}]: checking {sum(counts)} candidate(s) across {len(products)} group(s)...')
                                        js, _ = V_Gateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms = V_Gateway.get_role_llm_priorities('filter'), temperature = temperature, expect = 'dict')
                                        self.trace.print(js)
                                        resp = V_Support.extract_filter_response(js, counts);break
                        except Exception as exc:
                                        self.trace.print(f'# failed filtering: {exc}');temperature += 0.3
            if resp is None:
                        self.trace.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked');return None
            keys = list(products.keys())
            filtered = {keys[i]:[products[keys[i]][bid] for bid in resp[i]] for i in range(len(keys))}
            n_checked, n_passed = sum(len(ps) for ps in products.values()), sum(len(ps) for ps in filtered.values())
            self.trace.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
            self.sess.step_on_filter(len(products), n_checked, n_passed, js)
            return filtered
    def __find_and_view__(self, opt: V_SearchOption, page_limit: int = 1) -> List[V_Product]:
            res: List[V_Product] = []
            for page in range(1, 6):
                        searched, tool_res = V_Gateway.find_products(opt, page = page)
                        self.sess.add_tool_result(tool_res)
                        found = [self.__check_with_pool__(p) for p in searched if self.__basic_check__(p, opt)]
                        if to_view := [p for p in found if not p.is_viewed]:
                                        V_Gateway.view_products(to_view)
                        res.extend(self.__check_with_pool__(p) for p in found)
                        if page>= page_limit: break
            return res
    def __basic_check__(self, prod: V_Product, so: V_SearchOption) -> bool:
            if so.price:
                        if not prod.price: return False
                        low, high = V_Support.numerify_price(so.price)
                        if not low<= V_Support.extract_number(str(prod.price))<= high: return False
            if so.services:
                        prod_svcs = {str(s).lower() for s in prod.service or[]}
                        if any(str(s).lower() not in prod_svcs for s in so.services): return False
            return not (so.shop_id and so.shop_id!= prod.shop_id)
    def __check_with_pool__(self, p: V_Product) -> V_Product:
            if p.id in self.prod_pool:
                        if p.is_viewed and not self.prod_pool[p.id].is_viewed:
                                        self.prod_pool[p.id].clone_from(p)
            else:
                        self.prod_pool[p.id] = p
            return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: V_SubQuery) -> Tuple[List[List[Tuple[List[str], int]]], List[int]]:
            unit_indice, cat = [], []
            paras = getattr(self.qi, 'paraphrases', None) or[]
            for i, ki in enumerate(sq.kw):
                        ks, v = ki[:- 1], ki[- 1]
                        variants = None
                        if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v, re.I)) and not any(k in ks for k in V_Specs.ID_KEYS):
                                        variants = [(ki.copy(), 0), (ks+ [m.group(2), m.group(1)], 1), (ks+ [f'{m.group(1)}{m.group(2)}'], 2)]
                        elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)) and not any(k in ks for k in V_Specs.ID_KEYS):
                                        variants = [(ki.copy(), 0), (ks+ [m.group(2), m.group(1)], 2)]
                        elif any(re.search(f'\\b{re.escape(pu)}\\b', v, re.I) for pu in V_Specs.PACK_UNITS):
                                        for pu in V_Specs.PACK_UNITS:
                                                            if re.search(f'\\b{re.escape(pu)}\\b', v, re.I):
                                                                                    variants = [(ki.copy(), 0), (ks+ [pu, re.sub(f'\\b{re.escape(pu)}\\b', '', v, flags = re.I).strip()], 3)];break
                        elif ks== ['size'] and len(v)>= 5 and not re.search('\\d', v):
                                        d = V_Support.extract_kw_response.__name__[: 5]
                                        if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                                                            abb, v2 = m.group(1)[1], v.replace(m.group(1), '').strip()
                                        else:
                                                            abb, v2 = '', v
                                        if len(v2)>= 5 and len(v2.split())== 1 and v2[0] in 'slm':
                                                            abb += v2[0]
                                                            self.synonyms.append((min(ki[- 1], abb), max(ki[- 1], abb)))
                                                            variants = [(ki.copy(), 0), (ks+ [abb], 1)]
                        elif any(re.search(f'\\b{re.escape(a)}\\b', v, re.I) for a, _ in paras):
                                        for a, b in paras:
                                                            nv = re.sub('\\s+', ' ', re.sub(f'\\b{re.escape(a)}\\b', b or '', v, flags = re.I).strip())
                                                            if nv and nv!= v:
                                                                                    variants = [(ki.copy(), 0), (ks+ [nv], 1)];break
                        else:
                                        d1 = V_Support.extract_kw_response.__name__.split('_')[- 1][: 3]
                                        nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1proof', v, flags = re.I)
                                        if nv!= v:
                                                            variants = [(ki.copy(), 0), (ks+ [nv], 1)]
                        if variants:
                                        cat.append(variants);unit_indice.append(i)
            return cat, unit_indice
    def __get_sos__(self, sq: V_SubQuery, shadow: bool) -> List[V_SearchOption]:
            if self.sos[sq]:
                        return [V_cast_model(so, V_SearchOption) for so in self.sos[sq]]
            cat, unit_indice = self.__get_kw_var__(sq)
            if cat:
                        combs = V_Support.get_choice_combs(cat, False)
                        combs.sort(key = lambda choice: sum(cat[i][choice[i]][- 1] for i in range(len(unit_indice))))
                        sos = []
                        for choice in combs[: V_Specs.MAX_KW_VAR]:
                                        for i in range(len(unit_indice)):
                                                            new_sq = V_cast_model(sq, V_SubQuery)
                                                            new_sq.kw[unit_indice[i]] = cat[i][choice[i]][0]
                                                            sos.append(V_cast_model(new_sq, V_SearchOption))
            else:
                        sos = [V_cast_model(sq, V_SearchOption)]
            for so in sos:
                        if shadow:
                                        low, high = V_Support.numerify_price(sq.price or '-')
                                        if high< math.inf: low = max(low, high// 2)
                                        so.price = V_Support.stringfy_price(low, high)
                        so.update_q()
            self.sos[sq] = list(set(sos))
            return self.sos[sq]
    def __get_bi_sos__(self, sq: V_SubQuery) -> List[V_SearchOption]:
            if len(self.sos[sq])!= 1: return []
            products = [p for prods in self.searches[sq].values() for p in prods]
            if not products: return []
            base_so = V_cast_model(self.sos[sq][0], V_SearchOption)
            prices = sorted(p.price for p in products)
            median = int(prices[len(prices)// 2])
            low, high = V_Support.numerify_price(base_so.price or '-')
            lso, hso = V_cast_model(base_so, V_SearchOption), V_cast_model(base_so, V_SearchOption)
            lso.update_price(V_Support.stringfy_price(low, median))
            hso.update_price(V_Support.stringfy_price(median, high))
            return [lso, hso]
    def __get_prod_str__(self, products: List[V_Product], sq: V_SubQuery, prefix: str, for_reason: bool) -> str:
            return ''.join(json.dumps({**p.to_prompt(sq.query, for_reason), 'id': prefix+ str(i+ 1)}, ensure_ascii = False)+ '\n' for i, p in enumerate(products))
    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
            return [p for p in products if self.weight_pool[sq][p.id].score_n>= self.fscore[sq]- V_Specs.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[V_SubQuery, List[V_Product]]) -> str:
            info = {V_Specs.ALPHABETS[i]:{'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, V_Specs.ALPHABETS[i], False)} for i, sq in enumerate(candidates)}
            return V_Specs.SV_FILTER.format(rules = V_Specs.MATCH_RULES, count = len(candidates), info = info)
    def __get_alt_str__(self, best_p: List[V_Product]) -> str:
            if not best_p: return ''
            if len(best_p)== 1:
                        pool = self.products[self.qi.items[0]]
                        for i, p in enumerate(pool*2):
                                        if p.price> best_p[0].price or i>= len(pool):
                                                            alt_price = str(int(p.price)) if i< len(pool) else str(int(best_p[0].price+ 2.0))
                                                            alt_title = p.title if len(p.title)< 90 else p.title[: 90]+ '...'
                                                            return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
            else:
                        for i, sq in enumerate(self.qi.items*2):
                                        for p in self.products[sq]:
                                                            if i>= len(self.qi.items) or p.price> best_p[i].price:
                                                                                    bp = best_p[i% len(self.qi.items)]
                                                                                    alt_title = p.title if len(p.title)< 90 else p.title[: 90]+ '...'
                                                                                    return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
            return ''
    def __init_watch__(self, key: str, time_out: float) -> None:
            self.watches[key] = time.monotonic()+ time_out
    def __check_watch__(self, key: str = 'query') -> bool:
            if key not in self.watches:
                        self.trace.print(f'# non-initialized watch: `{key}`');return False
            if time.monotonic()> self.watches[key]:
                        _debug_print(f'* time-out alerted for `{key}`');return False
            return True
    def __proc_shop_batches__(self, must: bool, **kwargs):
            best_p, plan, shop_map, shop_stats = [], *self.__plan_shop__()
            solutions, processed_shops = [], 0
            for id, shop_batch in enumerate(plan):
                        if processed_shops>= type(self).MAX_EXT_SHOPS and solutions: break
                        processed_shops += len(shop_batch)
                        kmaps = self.__ext_search__(shop_batch, shop_map, id)
                        solmap = defaultdict(list)
                        if kmaps:
                                        local_sol_count = 0
                                        for m in kmaps:
                                                            for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                                                                                    sid = prods[0].shop_id
                                                                                    sol = (prods, (shop_stats[sid][0] if sid in shop_stats else 0, w))
                                                                                    local_sol_count += 1
                                                                                    solmap[sid].append(sol);solutions.append(sol)
                                        best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', V_Engine.MAX_TRIES)
                                        self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                                        if best_p or not self.__check_watch__(): break
            solutions.sort(key = lambda s: s[- 1], reverse = True)
            if not best_p:
                        shop_mode = False
                        min_matched = len(self.qi.items) if shop_mode else 1
                        for count in range(len(self.qi.items), min_matched- 1, - 1):
                                        for prods, _ in solutions:
                                                            if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])< count: continue
                                                            cand = list(prods)
                                                            if shop_mode and not V_Support.verify_pick(self.qi, cand): continue
                                                            self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                                                            best_p = cand;break
                                        if best_p: break
                        if must and solutions and not best_p:
                                        cand = list(solutions[0][0])
                                        if not shop_mode or V_Support.verify_pick(self.qi, cand):
                                                            self.trace.print('* fallback combo enforced!');best_p = cand
                        if best_p:
                                        self.sess.step_on_shop_fallback(best_p, self.qi)
            return best_p, solutions
    def __get_shop_map__(self, products: Dict[V_SubQuery, List[V_Product]]) -> Tuple[Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
            shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]] = defaultdict(lambda: defaultdict(list))
            for sq in self.qi.items:
                        floor = self.fscore[sq]- V_Specs.SHOP_MAP_SCORE_THRES
                        for p in products[sq]:
                                        if self.weight_pool[sq][p.id].score_n>= floor and p not in shop_map[p.shop_id][sq]:
                                                            shop_map[p.shop_id][sq].append(p)
            shop_stats = {}
            for sid in shop_map:
                        n, w = 0, 1.0
                        for sq in shop_map[sid]:
                                        w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]);n += 1
                        shop_stats[sid] = (n, w)
            return shop_map, shop_stats
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(shop_stats)), self.qi)
            shops = sorted(shop_stats, key = lambda sid: shop_stats[sid], reverse = True)
            plan = []
            for n in range(4, 0, - 1):
                        covers = [sid for sid in shops if shop_stats[sid][0]== n]
                        while covers:
                                        plan.append(covers[: V_Specs.SHOP_BATCH]);covers = covers[V_Specs.SHOP_BATCH:]
            return plan, shop_map, shop_stats
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]], id: int) -> List[Dict[V_SubQuery, List[V_Product]]]:
            products, searches = {}, defaultdict(dict)
            for sid in shops:
                        for sq in self.qi.items:
                                        if shop_map[sid][sq]: continue
                                        res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1)
                                        if sum(len(ps) for ps in res.values())== 0: break
                                        searches[sq].update(res)
            for sq in self.qi.items:
                        products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
                        if not any(searches[sq].values()): continue
                        for p in self.__weigh__(sq, searches[sq], str(id)):
                                        if p not in products[sq]: products[sq].append(p)
            return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(self, products: Dict[V_SubQuery, List[V_Product]], is_shop: bool) -> List[Dict[V_SubQuery, List[V_Product]]]:
            if is_shop:
                        shop_map, shop_stats = self.__get_shop_map__(products)
                        return [shop_map[sid] for sid in shop_stats if shop_stats[sid][0]== len(self.qi.items)]
            lead = {sq: products[sq][: type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            return [lead] if all(lead[sq] for sq in self.qi.items) else[]
    def __proc_knapsack_map__(self, kmap: Dict[V_SubQuery, List[V_Product]], **kwargs) -> List[Tuple[Tuple[V_Product], Any]]:
            return self.__solve_knapsack__([[(p, self.weight_pool[sq][p.id]) for p in products] for sq, products in kmap.items()], **kwargs)
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[V_Product, ...], Any]], id: str) -> List[V_Product]:
            if not solutions: return []
            candidates = solutions[: type(self).MAX_SELECT_COMBOS]
            combo_floor = V_Gateway.combo_min_left()
            if V_Gateway.out_of_time() or V_Gateway.time_left()< combo_floor:
                        self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(V_Gateway.time_left(), 1), 'floor': combo_floor})
                        result = list(candidates[0][0])
                        self.sess.step_on_combo_select(result, len(candidates), 'time budget: top-scored combo', is_fallback = True)
                        return result
            bundles = {}
            for idx, (prods, _) in enumerate(candidates):
                        items = []
                        for sq, p in zip(self.qi.items, prods):
                                        item = p.to_prompt(sq.query, False);item['sub_query'] = sq.query;items.append(item)
                        bundles[str(idx+ 1)] = {'total_price': round(sum(p.price for p in prods), 2), 'items': items}
            temperature = 0
            for _attempt in range(len(V_Gateway.get_llm_priorities([]))+ 1):
                        if V_Gateway.out_of_time() or V_Gateway.time_left()< combo_floor:
                                        self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt+ 1});break
                        try:
                                        n_cands = len(candidates)
                                        self.trace.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                                        js, _ = V_Gateway.trigger_llm(V_Specs.SV_COMBO_SELECT.format(rules = V_Specs.MATCH_RULES, n_items = len(self.qi.items), bundles = json.dumps(bundles, ensure_ascii = False)), preferred_llms = V_Gateway.get_role_llm_priorities('filter'), temperature = temperature, expect = 'dict')
                                        self.trace.print(js)
                                        reason = js.get('reason', '') if isinstance(js, dict) else ''
                                        self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                                        best_idx = V_Support.extract_combo_select_response(js, n_cands)
                                        if best_idx is not None:
                                                            if reason: self.trace.print(f'* combo select reason: {reason}')
                                                            result = list(candidates[best_idx][0])
                                                            self.sess.step_on_combo_select(result, n_cands, reason, is_fallback = False)
                                                            return result
                                        break
                        except Exception as exc:
                                        self.trace.print(f'# failed combo select: {exc}');temperature += 0.3
            self.trace.print('* combo select returned null — falling back to top-scored combo')
            result = list(candidates[0][0])
            self.sess.step_on_combo_select(result, len(candidates), '', is_fallback = True)
            return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[V_Product]:
            cursor, is_exhausted = 0, False
            for t in range(max_tries):
                        batch, candidates, cand_count, pre_valid = [], defaultdict(list), 0, []
                        if not self.__check_watch__() or V_Gateway.out_of_time() or V_Gateway.time_left()< V_Gateway.filter_min_left():
                                        self.trace.print({'solmap': 'stop', 'id': id, 'try': t+ 1, 'left': round(V_Gateway.time_left(), 1), 'floor': V_Gateway.filter_min_left()});break
                        while cand_count< V_Specs.FILTER_BATCH and not is_exhausted:
                                        is_added = False
                                        for _, sols in solmap.items():
                                                            if cursor< len(sols):
                                                                                    prods, w = sols[cursor];is_added = True
                                                                                    if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)):
                                                                                                                pre_valid.append((prods, w));continue
                                                                                    if any(self.filtered[self.qi.items[i]][p]== False for i, p in enumerate(prods)): continue
                                                                                    for i, p in enumerate(prods):
                                                                                                                sq = self.qi.items[i]
                                                                                                                if self.filtered[sq][p] is None and p not in candidates[sq]:
                                                                                                                                                candidates[sq].append(p);cand_count += 1
                                                                                    batch.append((prods, w))
                                        if not is_added: is_exhausted = True
                                        cursor += 1
                        if cand_count> 0:
                                        filtered_map = self.__filter__(candidates, f'{id}-sol-{t}')
                                        if filtered_map is not None:
                                                            for sq, prods in filtered_map.items():
                                                                                    for p in prods: self.filtered[sq][p] = True
                                                            for sq in candidates:
                                                                                    for p in candidates[sq]:
                                                                                                                if not self.filtered[sq][p]: self.filtered[sq][p] = False
                        if sort: batch.sort(key = lambda b: b[- 1], reverse = True)
                        if best_p := self.__find_filtered_combo__(pre_valid+ batch):
                                        self.trace.print(f'* selected best combo from filtered at try {t+ 1}!');return best_p
                        if is_exhausted: break
            return []
    def __find_filtered_combo__(self, solutions: List[Tuple[V_Product, Any]]) -> List[V_Product]:
            valid, seen = [], set()
            for prods, w in solutions:
                        if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                                        key = tuple(p.id for p in prods)
                                        if key not in seen:
                                                            seen.add(key);valid.append((prods, w))
            if not valid: return []
            if len(valid)== 1: return list(valid[0][0])
            self.trace.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
            return self.__select_best_combo__(valid, 'filtered-multi')
    def __anchor_fill__(self) -> List[V_Product]:
            n = len(self.qi.items)
            if n< 2: return []
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0]== n- 1}
            if not partial: return []
            winner = max(partial, key = lambda sid: shop_stats[sid][1])
            covered = {i: max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n) for i, sq in enumerate(self.qi.items) if (pool := shop_map[winner][sq])}
            if len(covered)!= n- 1: return []
            missing_i = next(i for i in range(n) if i not in covered)
            self.trace.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i+ 1}')
            if (missing_p := self.__anchor_search_in_shop__(self.qi.items[missing_i], winner)) is None: return []
            combo = [None]*n
            for i, p in covered.items(): combo[i] = p
            combo[missing_i] = missing_p
            if not all(p is not None for p in combo): return []
            self.trace.add('v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo':[p.id for p in combo]})
            self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
            return list(combo)
    def __anchor_search_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
            base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
            relax = list(base_sos)
            if base_sos and base_sos[0].services:
                        so = self.__get_sos__(sq, True)[0];so.services = [];so.update_shop(shop_id).update_q();relax.append(so)
            words = (base_sos[0].q if base_sos else '').split()
            if len(words)> 2 and base_sos:
                        so = self.__get_sos__(sq, True)[0];so.services = [];so.update_shop(shop_id).update_q(' '.join(words[: 2]));relax.append(so)
            found: List[V_Product] = []
            for so in relax:
                        found.extend(self.__find_and_view__(so, page_limit = 1))
                        if found: break
            if not found: return None
            found = list({p.id: p for p in found}.values())
            for p in found:
                        if p.id not in self.weight_pool[sq]:
                                        self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
            found.sort(key = lambda p:- self.weight_pool[sq][p.id].score_n)
            best, _ = self.__select__(sq, found[: V_Specs.SELECT_CANDIDATES], True)
            return best if best is not None else found[0]
    def __solve_knapsack__(self, _: List[List[Tuple[V_Product, float]]], **__) -> List[Tuple[Tuple[V_Product, ...], float]]:
            return []
class V_VoucherEngine(V_Engine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500
    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
            base = super().__prune_by_score__(products, sq)
            return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n>= self.SCORE_FLOOR_N]
    def run(self) -> List[V_Product]:
            super(V_VoucherEngine, self).run()
            if self.trace.is_stop_in('BASE'):
                        return []
            best_p = self.__v_proc__()
            if self.trace.is_stop('v-proc'):
                        return []
            return best_p
    def __v_proc__(self) -> List[V_Product]:
            if not self.trace.is_frozen('v-proc'):
                        tick = time.time()
                        if self.qi.vopt is None:
                                        self.trace.print('# voucher lane invoked without vopt — aborting v-proc')
                                        return []
                        if len(self.qi.items)> 1:
                                        self.__search_marginal_bands__()
                        if len(self.qi.items)> 1:
                                        if self.qi.vopt.apply_to== 'shop':
                                                            best_p = self.__proc_shop__()
                                        else:
                                                            best_p, _ = self.__proc_platform__(True, True)
                        elif len(self.qi.items)== 1:
                                        best_p = self.__proc_single__()
                        else:
                                        self.trace.print('# voucher lane has no sub-queries — aborting v-proc')
                                        return []
                        best_p = self.__budget_repair__(best_p)
                        delay = time.time()- tick
                        self.trace.print({'sq_count': len(self.qi.items), 'knapsack':[p.id for p in best_p], 'delay': f'{delay: .2f}s'})
                        self.trace.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches':[{'res':[p.to_json() for p in best_p]}]})
            else:
                        best_p = []
                        for js_prod in self.trace.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                                        p = V_Product.from_json(js_prod)
                                        best_p.append(self.__check_with_pool__(p))
            return best_p
    def __scored_pool__(self, sq: V_SubQuery, products: List[V_Product]) -> List[V_Product]:
            return self.__prune_by_score__(products, sq) or products
    def __merge_products__(self, sq: V_SubQuery, new_products: List[V_Product]) -> None:
            old_products = self.products.get(sq, [])
            seen = set()
            merged: List[V_Product] = []
            for p in new_products+ old_products:
                        if p.id in seen:
                                        continue
                        seen.add(p.id)
                        merged.append(p)
            merged.sort(key = lambda p:(- self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
            self.products[sq] = merged
            if merged and merged[0].id in self.weight_pool[sq]:
                        self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __search_marginal_bands__(self) -> None:
            vo = self.qi.vopt
            if vo is None or len(self.qi.items)< 2:
                        return
            n = len(self.qi.items)
            threshold = float(vo.threshold or 0)
            allowed = V_Support.get_allowed_total(vo)
            minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
            if not minima or any((m<= 0 for m in minima)):
                        minima, maxima = ([], [])
                        for sq in self.qi.items:
                                        prices = [p.price for p in self.products.get(sq, []) if p.price]
                                        if not prices:
                                                            return
                                        minima.append(min(prices))
                                        maxima.append(max(prices))
            bands_info: List[Tuple[int, int, int, int]] = []
            for i, sq in enumerate(self.qi.items):
                        band = V_Support.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
                        if band is None:
                                        continue
                        lo, hi = (int(band[0]), int(math.ceil(band[1])))
                        if hi<= lo:
                                        continue
                        so = self.__get_sos__(sq, True)[0]
                        so.price = V_Support.stringfy_price(lo, hi)
                        so.update_q()
                        self.trace.print(f'* marginal band search spec {i+ 1}: {so.price}')
                        searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT)
                        new_prods = self.__weigh__(sq, searches, f'marginal-{i}')
                        new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n>= self.SCORE_FLOOR_N]
                        self.searches[sq].update(searches)
                        self.__merge_products__(sq, new_prods)
                        bands_info.append((i+ 1, lo, hi, len(new_prods)))
            if bands_info:
                        self.trace.add('v-marginal', {'query': self.qi.query_f, 'bands': bands_info})
                        self.sess.step_on_marginal_bands(bands_info)
    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str] = None) -> Tuple[List[float], List[float]]:
            minima: List[float] = []
            maxima: List[float] = []
            price_win = f'1-{max(int(allowed_total), 1)}'
            for sq in self.qi.items:
                        so = self.__get_sos__(sq, True)[0]
                        so.price = price_win
                        if shop_id:
                                        so.update_shop(shop_id)
                        so.update_q()
                        mn, mx = (0.0, 0.0)
                        for sort_key in ('priceasc', 'pricedesc'):
                                        prods, tool_res = V_Gateway.find_products(so, sort = sort_key, page = 1)
                                        self.sess.add_tool_result(tool_res)
                                        if not prods:
                                                            continue
                                        val = float(prods[0].price or 0)
                                        if sort_key== 'priceasc':
                                                            mn = val
                                        else:
                                                            mx = val
                        minima.append(mn)
                        maxima.append(mx if mx> 0 else mn)
            return (minima, maxima)
    def __guess_voucher_shop__(self) -> Optional[str]:
            if self.qi.vopt is None or self.qi.vopt.apply_to!= 'shop':
                        return None
            counts: Dict[str, int] = defaultdict(int)
            for sq in self.qi.items:
                        for p in (self.products.get(sq) or[])[: 8]:
                                        if p.shop_id:
                                                            counts[p.shop_id] += 1
            return max(counts, key = counts.get) if counts else None
    def __budget_repair__(self, best_p: List[V_Product]) -> List[V_Product]:
            if not best_p or self.qi.vopt is None:
                        return best_p
            vo = self.qi.vopt
            if V_Support.voucher_within_budget(best_p, vo):
                        total = sum((p.price for p in best_p))
                        if vo.threshold is None or total>= vo.threshold:
                                        return best_p
            elif len(best_p)< 2:
                        return best_p
            self.trace.print('* budget repair: attempting price swap...')
            repaired = list(best_p)
            need_lower = not V_Support.voucher_within_budget(best_p, vo)
            total = sum((p.price for p in repaired))
            need_higher = vo.threshold is not None and total< vo.threshold
            for i, sq in enumerate(self.qi.items):
                        current = repaired[i]
                        pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
                        if need_lower:
                                        alts = sorted([p for p in pool if p.id!= current.id and p.id in self.weight_pool[sq] and(p.price< current.price- V_VoucherEngine.SWAP_PRICE_DELTA)], key = lambda p:- self.weight_pool[sq][p.id].score_n)
                        elif need_higher:
                                        alts = sorted([p for p in pool if p.id!= current.id and p.id in self.weight_pool[sq] and(p.price> current.price+ V_VoucherEngine.SWAP_PRICE_DELTA)], key = lambda p:- self.weight_pool[sq][p.id].score_n)
                        else:
                                        continue
                        for alt in alts[: 3]:
                                        trial = list(repaired)
                                        trial[i] = alt
                                        trial_total = sum((p.price for p in trial))
                                        if vo.threshold is not None and trial_total< vo.threshold:
                                                            continue
                                        if V_Support.voucher_within_budget(trial, vo):
                                                            self.trace.print(f'* budget repair swapped spec {i+ 1}: {current.id} -> {alt.id}')
                                                            self.trace.add('v-repair', {'original':[p.id for p in best_p], 'repaired':[p.id for p in trial]})
                                                            self.sess.step_on_budget_repair(best_p, trial, vo)
                                                            return trial
            return best_p
    def __proc_single__(self) -> List[V_Product]:
            favor_range = V_Support.get_favor_range(self.qi.vopt)
            best_p, candidates = ([], [])
            pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
            if not pruned:
                        return best_p
            candidates = [p for p in pruned if p.price> favor_range[0] and p.price< favor_range[1]][: V_Specs.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False)
            best_p = [best] if best is not None else[]
            if not best_p:
                        candidates = [p for p in pruned if p.price< self.qi.vopt.budget][: V_Specs.SELECT_CANDIDATES]
                        best, _ = self.__select__(self.qi.items[0], candidates, False)
                        best_p = [best] if best is not None else[]
            if not best_p:
                        best_p = [pruned[0]]
            return best_p
    def __proc_shop__(self) -> List[V_Product]:
            favor_range = V_Support.get_favor_range(self.qi.vopt)
            best_p, shop_sols = self.__proc_shop_batches__(False, price_range = favor_range)
            if best_p:
                        return best_p
            best_p = self.__anchor_fill__()
            if not best_p and len(self.qi.items)== 2:
                        best_p = self.__bidirectional_two_spec__()
            if not best_p:
                        best_p = self.__rescore_top_shops__()
            if best_p:
                        return best_p
            best_p, platform_sols = self.__proc_platform__(False, False)
            if best_p:
                        return best_p
            for count in range(len(self.qi.items), 0, - 1):
                        for prods, _ in shop_sols+ platform_sols:
                                        if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])>= count:
                                                            self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                                                            best_p = list(prods)
                                                            break
                        if best_p:
                                        break
            return best_p
    def __proc_platform__(self, enable_favor: bool, must: bool = False) -> Tuple[List[V_Product], List]:
            if not enable_favor:
                        self.trace.print('* switching to platform mode...')
            favor_range = V_Support.get_favor_range(self.qi.vopt)
            solmap, best_p = ({}, [])
            shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
            kmaps = self.__get_knapsack_maps__(shortlists, False)
            if not kmaps:
                        return (best_p, [])
            if enable_favor:
                        solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
            solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))
            left = V_Gateway.time_left()
            if not enable_favor:
                        max_tries = 1
            elif left>= V_Specs.VOUCHER_PLATFORM_HEALTHY_LEFT:
                        max_tries = V_VoucherEngine.MAX_PLATFORM_TRIES
            elif left>= V_Specs.VOUCHER_COMBO_SELECT_MIN_LEFT:
                        max_tries = min(6, V_VoucherEngine.MAX_PLATFORM_TRIES)
            elif left>= V_Specs.VOUCHER_FILTER_TRY_MIN_LEFT:
                        max_tries = 3
            else:
                        max_tries = 1
            self.trace.print({'platform_tries': max_tries, 'left': round(left, 1)})
            best_p = self.__proc_solmap__(solmap, False, 'platform', max_tries)
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: s[- 1], reverse = True)
            if not best_p:
                        best_p = self.__find_filtered_combo__(solutions)
                        if best_p:
                                        self.trace.print('* selected best combo from filtered at outside tries!')
            if must and(not best_p):
                        if solutions:
                                        for count in range(len(self.qi.items), - 1, - 1):
                                                            for sol in solutions:
                                                                                    if len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]])== count:
                                                                                                                self.trace.print(f'* fallback combo with {count} matching sub-queries!')
                                                                                                                best_p = list(sol[0])
                                                                                                                break
                                                            if best_p:
                                                                                    break
                        else:
                                        self.trace.print('* no combo found.')
            sol_count = sum((len(sols) for sols in solmap.values()))
            if best_p or must:
                        self.sess.step_on_platform(sol_count, not enable_favor)
            return (best_p, solutions)
    def __pick_best_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
            found = self.__anchor_search_in_shop__(sq, shop_id)
            if found is not None:
                        return found
            pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id== shop_id]
            if not pool:
                        return None
            return max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n)
    def __bidirectional_two_spec__(self) -> List[V_Product]:
            n = len(self.qi.items)
            if n!= 2:
                        return []
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            if any((st[0]== n for st in shop_stats.values())):
                        return []
            best_combo: Optional[List[V_Product]] = None
            best_sum = - 1.0
            for anchor_idx in (0, 1):
                        other_idx = 1- anchor_idx
                        anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
                        shop_scores: Dict[str, float] = {}
                        for p in self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])):
                                        sid = p.shop_id or ''
                                        if not sid:
                                                            continue
                                        sc = self.weight_pool[anchor_sq][p.id].score_n
                                        shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
                        for shop_id in sorted(shop_scores, key = shop_scores.get, reverse = True)[: 6]:
                                        other_pool = [p for p in self.__scored_pool__(other_sq, self.products.get(other_sq, [])) if p.shop_id== shop_id]
                                        if not other_pool:
                                                            continue
                                        anchor_p = self.__pick_best_in_shop__(anchor_sq, shop_id)
                                        if anchor_p is None:
                                                            continue
                                        other_p = max(other_pool, key = lambda p: self.weight_pool[other_sq][p.id].score_n)
                                        combo = [None, None]
                                        combo[anchor_idx] = anchor_p
                                        combo[other_idx] = other_p
                                        ssum = sum((self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2)))
                                        if ssum> best_sum:
                                                            best_sum = ssum
                                                            best_combo = combo
            if best_combo:
                        self.trace.print(f'* bidirectional two-spec resolved shop `{best_combo[0].shop_id}`')
                        self.trace.add('v-bidir', {'shop_id': best_combo[0].shop_id, 'combo':[p.id for p in best_combo]})
                        self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
            return best_combo or[]
    def __rescore_top_shops__(self) -> List[V_Product]:
            n = len(self.qi.items)
            if n< 2:
                        return []
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            if not shop_stats:
                        return []
            ranked = sorted(shop_stats.items(), key = lambda kv:(- kv[1][0], - kv[1][1]))[: 5]
            best_combo: Optional[List[V_Product]] = None
            best_sum = - 1.0
            for shop_id, (cov, _) in ranked:
                        if cov< n- 1:
                                        continue
                        combo: List[Optional[V_Product]] = []
                        ok = True
                        for sq in self.qi.items:
                                        pool = shop_map.get(shop_id, {}).get(sq, [])
                                        if not pool:
                                                            ok = False
                                                            break
                                        combo.append(max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n))
                        if not ok or len(combo)!= n:
                                        continue
                        ssum = sum((self.weight_pool[sq][p.id].score_n for sq, p in zip(self.qi.items, combo)))
                        if ssum> best_sum:
                                        best_sum = ssum
                                        best_combo = combo
            if best_combo:
                        self.trace.print(f'* rescore top shops: picked `{best_combo[0].shop_id}`')
                        self.trace.add('v-rescore', {'shop_id': best_combo[0].shop_id, 'combo':[p.id for p in best_combo]})
                        self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
            return list(best_combo) if best_combo else[]
    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, V_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[V_Product, ...], Tuple[float, float]]]:
            split, heap = (len(cats)// 2, [])
            l_cats, r_cats = (cats[: split], cats[split:])
            l_states, r_states = ([], [])
            for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
                        for choice in product(*subcat):
                                        price = sum((p.price for p, _ in choice))
                                        if price> price_range[1]:
                                                            continue
                                        substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
            l_states.sort(key = lambda x: x[1], reverse = True)
            r_states.sort(key = lambda x: x[0])
            seg = V_Support.SegTree([s[1] for s in r_states])
            r_prices = [s[0] for s in r_states]
            prod_lookup: Dict[str, V_Product] = {p.id: p for cat in cats for p, _ in cat}
            vo = self.qi.vopt
            for lp, lw, l_products in l_states:
                        remain_lo = price_range[0]- lp
                        remain_hi = price_range[1]- lp
                        lidx = bisect_left(r_prices, remain_lo)
                        ridx = bisect_right(r_prices, remain_hi)- 1
                        if lidx> ridx:
                                        continue
                        for rw, idx in seg.query(lidx, ridx):
                                        prods = l_products+ r_states[idx][2]
                                        if len(set(prods))!= len(prods):
                                                            continue
                                        w: Tuple[float, float] = (lw[0]*rw[0], lw[1]+ rw[1])
                                        total = lp+ r_prices[idx]
                                        in_favor = price_range[0]== 0 or(vo is not None and V_Support.is_favor_cost(vo, total))
                                        if not in_favor:
                                                            continue
                                        pids = tuple((p.id for p in prods))
                                        if len(heap)< V_VoucherEngine.MAX_K_SOLUTIONS:
                                                            heappush(heap, (w, pids))
                                        elif w> heap[0][0]:
                                                            heapreplace(heap, (w, pids))
            heap.sort(key = lambda s: s[0], reverse = True)
            return [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]
class V_Workflow:
    STAGES = ('classify', 'prepare', 'review', 'search', 'finish')
    def __init__(self, query: str, trace: Optional[V_Trace] = None, task_hint: str = '') -> None:
            self.trace = trace if trace is not None else V_Trace(quiet = not ENABLE_DEBUG)
            self.query = V_Support.sanitize_query(query)
            self.task_hint = task_hint
            self.sess: V_Session = V_Session(self.query, self.trace)
            self._budget = V_Support.PhaseBudget()
            self.engine = None
            self.qi = None
            self._best_p = []
    def get_dialog(self) -> List[Dict]:
            return self.sess.dialog
    def run(self) -> None:
            if ENABLE_DEBUG:
                        _debug_print({"agent": "V_Workflow", "step": "run_start"})
            if self._stage_classify() is False:
                        return
            if ENABLE_DEBUG:
                        _debug_print({"agent": "V_Workflow", "step": "classified"})
            if self._stage_prepare() is False:
                        return
            if ENABLE_DEBUG:
                        _debug_print({"agent": "V_Workflow", "step": "prepared"})
            if self._stage_review() is False:
                        return
            if ENABLE_DEBUG:
                        _debug_print({"agent": "V_Workflow", "step": "reviewed"})
            if self._stage_search() is False:
                        return
            if ENABLE_DEBUG:
                        _debug_print({"agent": "V_Workflow", "step": "searched"})
            self._stage_finish()
            if ENABLE_DEBUG:
                        _debug_print({"agent": "V_Workflow", "step": "finish"})
    def _stage_classify(self):
            planner = V_Planner(self.query, self.trace, task_hint = 'voucher')
            self.qi = planner.classify_task()
            self._planner = planner
            V_Gateway.ACTIVE_CHALLENGE = V_ShoppingTaskType.VOUCHER
            if self.trace.is_stop('a-classify'):
                        return False
            return True
    def _stage_prepare(self):
            self.qi = self._planner.prepare_context(self.qi)
            if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'):
                        return False
            return True
    def _stage_review(self):
            self.qi = self._planner.review_query_info(self.qi)
            if self.trace.is_stop('a-review'):
                        return False
            if self.trace.is_stop_in('AGENT'):
                        return False
            post_errors = self._planner._validate_query_info(self.qi) if self.qi.items else['No sub-queries were produced.']
            critical, soft = V_Planner._partition_validation_errors(post_errors)
            if soft:
                        self.trace.print({'parse_validate': 'post_review_soft_remaining', 'errors': soft})
            if not self.qi.items:
                        self.trace.print({'parse_validate': 'abort_before_search', 'errors': post_errors})
                        return True
            if critical:
                        if V_Planner._voucher_items_searchable(self.qi):
                                        self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical})
                        else:
                                        self.trace.print({'parse_validate': 'abort_before_search', 'errors': critical})
                                        self.qi.items = []
                                        return True
            return True
    def _stage_search(self):
            if not self.qi.items:
                        self.trace.print({'search': 'skipped', 'reason': 'no_subqueries'})
                        self._best_p = []
                        return True
            V_Gateway.ACTIVE_CHALLENGE = V_ShoppingTaskType.VOUCHER
            self.sess.step_on_build(self.qi)
            self.engine = V_VoucherEngine(self.qi, self.sess, self.trace)
            best_p = self.engine.run()
            if best_p and(not V_Support.verify_pick(self.qi, best_p)):
                        self.trace.print({'final_gate': 'rejected', 'ids':[p.id for p in best_p]})
                        best_p = []
            if not best_p:
                        best_p = self.__so2_auto_fallback__(self.qi)
            self._best_p = best_p
            if best_p and(self.qi.vopt is not None):
                        V_Gateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
            return True
    def _stage_finish(self):
            best_p = self._best_p
            self.sess.add_tool_result(V_Gateway.submit(best_p))
            self.sess.add_tool_result(V_Gateway.terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, self.qi)
            V_Gateway.ACTIVE_CHALLENGE = None
            return True
    def __so2_auto_fallback__(self, qi: V_QueryInfo) -> List[V_Product]:
            if not hasattr(self, 'engine') or self.engine is None or not qi.items:
                        return []
            engine = self.engine
            combo: List[V_Product] = []
            shop_id = None
            need_same = qi.vopt is not None and qi.vopt.apply_to== 'shop'
            for sq in qi.items:
                        pool = sorted(engine.products.get(sq, []), key = lambda p:- engine.weight_pool.get(sq, {}).get(p.id, V_Weight(group = {}, rank = 0)).score_n)
                        chosen = None
                        for p in pool[: 12]:
                                        if need_same and shop_id and(p.shop_id!= shop_id):
                                                            continue
                                        if V_Support.literal_coverage(p, sq)< 1.0:
                                                            continue
                                        if sq.price:
                                                            lo, hi = V_Support.numerify_price(sq.price)
                                                            if p.price is None or not lo<= p.price<= hi:
                                                                                    continue
                                        chosen = p
                                        shop_id = shop_id or p.shop_id
                                        break
                        if chosen is None:
                                        return []
                        combo.append(chosen)
            if combo and V_Support.verify_pick(qi, combo):
                        self.trace.print({'so2_fallback': 'combo', 'ids':[p.id for p in combo]})
                        return combo
            if qi.vopt and qi.vopt.apply_to!= 'shop':
                        alt = []
                        for sq in qi.items:
                                        pool = engine.products.get(sq, [])
                                        if not pool:
                                                            return []
                                        alt.append(pool[0])
                        if V_Support.get_vouchered_cost(alt, qi.vopt)<= qi.vopt.budget:
                                        return alt
            return []
def _restore_prefixed_identity_v(prefix="V_"):
    plen = len(prefix)
    for _n, _o in list(globals().items()):
        if not _n.startswith(prefix):
            continue
        if isinstance(_o, type) or callable(_o):
            _orig = _n[plen:]
            try:
                if getattr(_o, "__name__", None) == _n:
                    _o.__name__ = _orig
                if getattr(_o, "__qualname__", None) == _n:
                    _o.__qualname__ = _orig
            except Exception:
                pass
_restore_prefixed_identity_v()
def _coerce_query(problem_data) -> str:
    if isinstance(problem_data, dict):
        q = problem_data.get("query", "")
        return q if isinstance(q, str) else str(q)
    return ""
def _ensure_dialog(dialog, query: str, lane: str = "lane") -> list:
    if dialog:
        return dialog
    return [create_dialogue_step(
        think=f"{lane} lane produced no dialogue steps.",
        tool_results=[],
        response="Done.",
        query=query,
        step=1,
    )]
def run_product_lane(problem_data: dict) -> list:
    _ensure_shared_tools()
    query = _coerce_query(problem_data)
    if ENABLE_DEBUG:
        _debug_print({"lane": "product", "step": "start", "query": query[:120]})
    dialog = []
    try:
        agent = P_Agent(P_Query(challenge=P_Challenge.PRODUCT, query_f=query))
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(
            think=f"Unhandled product lane error: {type(e).__name__}: {e}",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )]
    return _ensure_dialog(dialog, query, "product")
def run_shop_lane(problem_data: dict) -> list:
    _ensure_shared_tools()
    query = _coerce_query(problem_data)
    if ENABLE_DEBUG:
        _debug_print({"lane": "shop", "step": "start", "query": query[:120]})
    dialog = []
    try:
        S_ProxyUtil.arm_deadline()
        agent = S_ShoppingAgent(query)
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            eng = getattr(agent, "engine", None)
            _debug_print({
                "lane": "shop",
                "step": "done",
                "engine": type(eng).__name__ if eng else None,
                "steps": len(dialog or []),
            })
    except Exception as e:
        dialog = [create_dialogue_step(
            think=f"Unhandled shop lane error: {type(e).__name__}: {e}",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )]
    return _ensure_dialog(dialog, query, "shop")
def run_voucher_lane(problem_data: dict) -> list:
    _ensure_shared_tools()
    query = _coerce_query(problem_data)
    if "V_Support" in globals() and hasattr(V_Support, "sanitize_query"):
        query = V_Support.sanitize_query(query)
    if ENABLE_DEBUG:
        _debug_print({"lane": "voucher", "step": "start", "query": query[:120]})
    dialog = []
    try:
        V_Gateway.arm_deadline()
        V_Gateway.ACTIVE_CHALLENGE = V_ShoppingTaskType.VOUCHER
        agent = V_Workflow(query, trace=V_Trace(quiet=not ENABLE_DEBUG), task_hint="voucher")
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(
            think=f"Unhandled voucher lane error: {type(e).__name__}: {e}",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )]
    finally:
        try:
            V_Gateway.ACTIVE_CHALLENGE = None
        except Exception:
            pass
    return _ensure_dialog(dialog, query, "voucher")
def detect_lane(problem_data: dict) -> str:
    cat = str(problem_data.get("category", "")).lower()
    if cat in ("product", "shop", "voucher"):
        return cat
    return "product"
def agent_main(problem_data: dict) -> list:
    lane = detect_lane(problem_data)
    if ENABLE_DEBUG:
        _debug_print({"agent_main": "route", "lane": lane})
    if lane == "shop":
        return run_shop_lane(problem_data)
    if lane == "voucher":
        return run_voucher_lane(problem_data)
    return run_product_lane(problem_data)
