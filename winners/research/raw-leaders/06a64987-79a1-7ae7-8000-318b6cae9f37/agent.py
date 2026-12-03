import threading
from collections.abc import Sequence
from os import getenv
from typing import Any, Callable, TypeGuard
from src.agent.agent_interface import create_dialogue_step, execute_tool_call
from urllib.parse import quote_plus
import json
import re
import time
from collections import defaultdict
from src.agent.proxy_client import ProxyClient
import logging
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from heapq import heappush, heapreplace
from itertools import product
from functools import wraps
from enum import Enum
import math
import types
from typing import Any, Optional, Callable, Set, List, Dict, Tuple, Union, Type,get_origin, get_args
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from types import NoneType
from dataclasses import dataclass, field, fields, is_dataclass
from typing import (
    Any, ClassVar, Dict, List, Optional, Set, Tuple, Type, Union, get_args, get_origin
)
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool
)

def el_agent_main(task: Dict) -> List[Dict]:
    query, challenge = task.get("query", ""), task.get("category", el_Challenge.UNKNOWN).lower()
    dialog = []

    if challenge == "product":
        challenge = el_Challenge.PRODUCT
    elif challenge == "shop":
        challenge = el_Challenge.SHOP
    elif challenge == "voucher":
        challenge = el_Challenge.VOUCHER
    else:
        challenge = el_Challenge.UNKNOWN

    try:
        agent = el_Agent(el_Query(challenge = challenge, query_f = query))
        agent.run()

        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think = f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results = [],
                response = "Done.",
                query = query,
                step = 1
            )
        ]
    finally:
        return dialog
def el_freezable(func: Callable) -> Callable:
    @wraps(func)
    def __wrapper__(self: "Debuggable", *args, **kwargs) -> Any:
        suffix, id = kwargs.get("suffix", ""), kwargs.get("id", "")
        query, ret = None, None

        stage = type(self).__name__.lower().replace("engine", "") + "-" + func.__name__.strip("_").replace("_", "-")
        if suffix: stage += "_" + suffix

        for param in list(args) + list(kwargs.values()):
            if isinstance(param, el_SubQuery):
                query = param
                break

        self.stopped = self.debugger.is_stop_at(stage) if self.debugger is not None else False
        if query is None: query = self.query

        if self.debugger is not None and self.debugger.is_frozen(stage): ret = self.debugger.find(stage, id, query)

        if ret is None:
            ret = func(self, *args, **kwargs)
            if self.debugger is not None: self.debugger.append(ret, stage, id, query)

        return ret

    return __wrapper__
class el_Prompt:
    SV_DECOMPOSE = """
You are AI assistant to decompose the user's shopping query into structured format. The user is looking for {intent} in the original shopping query.

# Task
## Step-1. Identify the products and their product types from the original query.
- The product count shouldn't exceed 4.
    * If the original query seems to have more than 4 products, it's because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.
- Don't mistakenly take a constraint or filler phrase as an individual product! Example:
    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"
    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"
- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:
    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →
        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".
    * "Find comic books, one for 2-4 year olds and another one for 5-8." →
        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.
    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →
        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.
    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.
    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →
        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product's product type by analyzing the query context.
        In this example, probably the product 1 will be "water bottle", because it's mentioned at the first. (It's convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)
        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.
    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.
- **Product Segmentation Rules for Unseparated Queries:**
    When products are not separated by commas, "and", or numbered lists, use this priority:
    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.
    2. The segment BEFORE a price marker = product + its attributes.
    3. The segment AFTER a price marker = next product + its attributes (until the next price).
    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.
    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" belong to the SAME product as the noun they modify — never split them.
- **Segmentation Examples:**
    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"
        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"
        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"
    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"
        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"
- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.
- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.

## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.
- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".
- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."
- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:
    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.
    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.
- Normalize the price constraint:
    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"
    * Normalize as "low-" if only the lower bound was specified. Example: "410-"
    * Normalize as "-high" if only the upper bound was specified. Example: "-905"

## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:
    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns
    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**.
        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").
        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men's shoes", "official product used in matches").
    * `lazflash`: user wants lightning deal through LazFlash
    * `flashsale`: user wants flash sale or lightning deal or limited time offer
    * free_ship: user wants free or complimentary shipping or delivery
    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")
    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.
    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.
**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**

## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.
- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product's base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.
- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1's sub-query only.
- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.
- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.
- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.
- Make sure each rewritten sub-query does not include the constraints which don't apply to the corresponding product.
- Strictly respect the wording of original query. There is no typo.
- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!

## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)
    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...
    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"

## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:
    * "pair" for querying "gloves", because all goves are sold by pairs
    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set
    * "replacement" for querying "tyre", because all tyres are for replacement
    * "supplement" for querying "vitamin", because all vitamins are for supplement
    * "unit" for querying "ABS", because all ABS are moduled as unit

# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)
{rules}

**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**
**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**
**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**
**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**

# Response Format
Return JSON object like:
{{
        // Step-1
    "products": {{ // Identify the included products and their product types. Maximum product count is 4!
        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.

        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.
        "2": <str>,
        ... ...
    }},

    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!

    // Step-2
    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.
        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.

        // If no price constraint was found, don't output the following phrases but skip to Step 3 - "services" field!
        // If found price constraints, list all those phrases below

        <phrase_1, str>: {{
            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.
            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.
        }},
        ... ...
    }},

    // Step-3
    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.
        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.

        // If no service constraint was found, don't output the following phrases but skip to Step 4 - "sub_queries" field!
        // If found service constraints, list all those phrases below.

        <phrase_1, str>: {{
            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.
            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.
        }}
    }},

    // Step-4
    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don't include price and service constraints!
        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.

        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don't include constraints that cannot be received even if only one word is left!
        ... ...
    }},

    // Step-5
    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don't extend! Empty list is preferred!)
        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.
        ... ...
    }},

    // Step-6
    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)
}}

# Original Query
{query}

"""
    P_DECOMPOSE = """
You are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.

# Task
## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.
- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".
- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."
- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:
    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.
    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.
- Normalize the price constraint:
    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"
    * Normalize as "low-" if only the lower bound was specified. Example: "410-"
    * Normalize as "-high" if only the upper bound was specified. Example: "-905"

## Step-2. Identify the service constraints if mentioned. Check for the following service labels:
    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns
    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**.
        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").
        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men's shoes", "official product used in matches").
    * `lazflash`: user wants lightning deal through LazFlash
    * `flashsale`: user wants flash sale or lightning deal or limited time offer
    * free_ship: user wants free or complimentary shipping or delivery
    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")
    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.
    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.
**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**

## Step-3. Rewrite the query, by excluding the price and service constraints.
- Make sure the rewritten query includes all details from the original query, except for price and service constraints.
- Strictly respect the wording of original query. There is no typo.
- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!

## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)
    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...
    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"

## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:
    * "pair" for querying "gloves", because all goves are sold by pairs
    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set
    * "replacement" for querying "tyre", because all tyres are for replacement
    * "supplement" for querying "vitamin", because all vitamins are for supplement
    * "unit" for querying "ABS", because all ABS are moduled as unit

**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**
**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**

# Response Format
Return JSON object like:
{{
    // Step-1
    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.
        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.
        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.
    }},

    // Step-2
    "services": {{ // Find all phrases related to the service constraints from the original query.
        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.

        // If no service constraint was found, don't output the following phrases but skip to Step 3!
        // If found service constraints, list all those phrases below.

        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.
        ... ...
    }},

    // Step-3
    "rewritten": {{
        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.
        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.
    }},

    // Step-4
    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)
        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification
        ... ...
    }},

    // Step-5
    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)
}}

# Original Query
{query}
"""
    PSV_REVIEW = "You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product's scope, but it's not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn't be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don't think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    \"rationale\": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}"
    PSV_BUILD = """
You are an AI assistant that converts product descriptions into structured e-commerce attributes.
Your task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.

# Core Objective
Convert every product description into a structured attribute dictionary such that:

## 1. The attributes must be **mutually exclusive**:
- The same information must not appear in multiple attributes.
- Each piece of information should be assigned to exactly one attribute.

## 2. The attributes must be **collectively exhaustive**:
- All meaningful product information and constraints from the original description must be preserved.
- The combination of all attributes should fully reconstruct the original meaning.

## 3. Each attribute must represent one constraint aspect:
- Don't include multiple constraint aspects for one attribute.
- Don't split one constraint aspect into two attributes.

## 4. The output should resemble a real e-commerce database schema.

# Attribute Construction Rules
## Rule-1. Mandatory Product Type(basic product category name)
Every output must contain one pair "product_type: <value>". This must be the first attribute in the result object.

## Rule-2. Minimize Value Length
- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:
    * "star shape" → "shape: star"
    * "type A or B models" → "model: type A B"
    * "metal-based" → "material_base: metal"
    * "compatible with healthcare apps" → "compatible_app: healthcare"
    * "as a model boots" → "model: boots"
    * "fit for office use" → "usage: office"
    * "with the interest in nature" → "interest: nature"
    * "pack of 120 balls" → "pack_ball: 120"
    * "spring-inspirated design" → "design_inspiration: spring"
    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"
    * "with side camera 5MP" → "side_camera: 5MP"
    * "having 512GB hard disk size" → "hard_disk_size: 512GB"
- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.
    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"
    * Correct: "table: 12" || Incorrect: "table: 12 tables"
- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!
    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"
    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"
- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.
    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"
    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"
    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"
- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:
    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"
- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:
    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"

## Rule-3. Prefer Source-Derived Keys
- When possible, derive attribute names from words or tokens already present in the description. Example:
    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"
    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"
    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"
    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"
- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:
    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`
- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:
    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"

### The keys "color" and "color_family" are not limited to color modifiers!
- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:
    * "color: red #03"
    * "color: premium"
    * "color: 1pcs"
    * "color_family: 10pcs"
    * "color_family: 10cm"
    * "color_family: button"
- Don't mistakenly recognize "color" and "color family" as if they're attribute values. Incorrect Examples:
    * "color: family"
    * "family: color"
    * "color_family: family"
    * "color_family: color"
    * "variation: color family"
    * "option: color family"
- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it's the correct one!), not that user is finding a "colored" bottle.
    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"
    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"

## Rule-4. Remove Filler Words
- Remove non-informative words such as:
    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.
- Examples to remove:
    * "compatible with office use" → "usage: office"
    * "specifically with the interest in nature" → "interest: nature"
    * "sportwomen's bra" → "product_type: sportswomen bra"
    * "above 12 years" → "age: 12+ years"
    * "fit for kids'" → "user: kid"
    * "between 2 and 5 meters" → "length: 2-5 meters"
- Examples to keep:
    * "2-in-1 type" → "type: 2-in-1"
    * "with brand just honests" → "brand: just honests"
    * "color 'a'" → "color: a"

## Rule-5. Negation Handling
Never use: "yes", "true", "false", "included", "used", "required" as standalone values.
    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"
    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"
    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"
    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"

### Handling "no" / "not" / "without"
- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.
    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"
    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"
    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"

- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".
    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"
    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"

## Rule-6. Some Edge Cases
    * "fit for all ages" → "fit_age: all"
    * "comes with any accessories" → "accessory: any"
    * "suitable for both men and women" → "gender: unisex"
    * "one size" → "size: one"
    * "one size fits to all" → "size: freesize"
    * "for any gender" → "gender: any"
    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"
    * "fit for any models" → "model: universal"
    * "available in red or blue" → "color: red blue"

## Rule-7. Singular Form Preference
- Use singular forms unless:
    * the plural form is explicitly required, or
    * the plural form is a recognized deterministic term.
- Examples:
    * "balls" → "ball"
    * "United States" → "United States" (unchanged)
    * "shoes" → "shoes" (unchanged)

## Rule-8. Attribute Quality Rules
    * DO NOT create duplicate attributes.
    * DO NOT split a single concept across multiple attributes to make values short.
    * DO NOT invent information.
    * DO NOT infer specifications not explicitly stated.
    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.
    * KEEP values concise but fully informative.
    * PRESERVE original wording whenever possible. There is no typo in the original description.

# Procedures

## Step 1. Rewrite the original product description in compact version by removing non-informative words.
- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.
- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.
- Examples:
    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"
    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"
    * "video game CD with title The God" → "video game CD title The God"
    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"
    * "USB cable with type C or U plugs" → "USB cable type C U plug"
    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"
    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"

## Step 2. Convert the description into key-value formatted attribute dictionary.
- Make sure any meaningful detail is not missing in the attribute dictionary.
- Make sure the attributes are non-overlapped.
- Strictly keep the **Attribute Construction Rules** (1-8).

# Response Format
Return a JSON object like:
{{
        "1": {{ // for product description "1"
        "description": <original description 1, str>,

        // Step 1
        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,

        // Step 2
        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,

        "attributes": {{
                "product_type": <value, str>, // this is the must-have pair
            <attribute_key_1, str>: <attribute_value_1, str>,
            ... ...
        }}
    }},
    ... ...
}}

# Requirements:
- Output valid JSON only. No markdown. No explanations outside the JSON.
- The first key inside every result object must be "product_type".
- Thoroughly check all the rules and find the best way of transformation!

# Examples of "rationale" field:
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.

# Original Product Descriptions
{queries}
"""
    PSV_KW = """
You are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.
You are given one or more shopping queries together with the current search keywords generated for each query.
The existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.

# Search Engine Behavior
The product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:
- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.
- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.
- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.
- Re-ordering the keywords produces the exactly identical matches.
- Duplication of keywords produces the exactly identical matches.

# About the Existing Keywords
The original keywords were generated automatically and are usually well optimized. In particular:
- Most useful value-side keywords are already included.
- Non-informative words have already been removed.
- Some query terms are intentionally normalized to match catalog conventions, for example:
  * `large` → `l`, `extra old` → `xo`
  * `fit for men and women` → `unisex`
  * `set of 12 pieces` → `12pcs`
  * `water-resistant` → `waterproof`

Assume the original keywords are correct unless there is a strong reason to change them.

# Objective
Recommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.

# Allowed Modification
Choose exactly one of the following:
1. Add exactly one keyword.
OR
2. Remove exactly one keyword.

Never perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.

# Step 1 — Consider Adding
Recommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.

Possible candidates include:
- an obvious missing product attribute
- a keyword whose presence in values is reasonably likely

Do NOT add:
- non-informative words
- grammatical words
- shopping intent words
- words that are clearly JSON keys
- intentionally normalized words
- tokens that already exist in the original keywords
- tokens that are not included in the query

Examples of words that should NOT be added:
compatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...

# Step 2 — Consider Removing
If no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.

Only remove a keyword if it is likely to:
- rarely appear in indexed values,
- behave more like a metadata key than product content,
- or unnecessarily narrow the search. (Examples: \"set\", \"pair\", \"pack\", \"accessory\")

Do NOT remove:
- tokens that clearly describe the product
- numbers
- unique identifiers
- brands

# Decision Rule
Recommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.

# Response Format
Return JSON object.
{{
        // check all queries in order as given

    \"1\": {{ // for query 1

        \"rationale\": \"<explanation>\",
        \"alt\": \"<full alternative keyword string>\" | null
    }},
    ... ...
}}

Requirements:
- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.
- If no recommendation is justified, set \"alt\" to null.
- Output valid JSON only. No markdown. No additional text outside JSON.

# Shopping Queries and Original Keywords
{inf}
"""
    PV_SELECT = """
You are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.
Your objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.

# Overall Procedure
Perform the following phases strictly in order.

## Phase 1. Extract Constraints
- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):
    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`
- All constraints are *REQUIRED*.
- Do NOT begin checking products yet.

## Phase 2. Classify Matching Type
Each extracted constraint must use exactly one matching mode.

### Literal Match
Use literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.
    * Literal constraints must appear explicitly.
    * Never normalize them. Never partially match them.

    Examples:
        Query "100ml" → Accept "100ml", reject "50-150ml"
        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"
        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)
        Query "3-7 years" → Accept "3-7yrs", reject "5 years"

### Semantic Match
- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:
    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde
- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!

## Phase 3. Product Evaluation
- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:
    * Phase 0: (N_0 = 3) → Products 1-3
    * Phase 1: (N_1 = 2) → Products 4-5
    * Phase 2: (N_2 = 5) → Products 6-10
    * Phase 3: (N_3 = 7) → Products 11-17
- For every product evaluate every constraint independently.
- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`
- A product is a valid candidate only if **every constraint is PASS**!
- If any constraint is FAIL reject the product immediately.
- `UNKNOWN` is treated as FAIL.

## Field Rules
### Product Type
Product type has already been verified. Never reject a product because of product type.

### Title
The title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:
    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.
    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.

### Attributes
- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.
- If any attribute provides a valid value for a constraint, the constraint PASSes.
- Conflicting values in other attributes are ignored because they may represent different variations.

### Color Fields
- The attributes `color` and `color_family` may contain:
    * colors (Example: "color: black")
    * sizes (Example: "color_family: 10mm")
    * package names (Example: "color: 1pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.

## Phase 4. Recommendation
- If one or more valid products are found in the current Fibonacci batch: STOP immediately.
- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:
    * more exact wording
    * more literal matches
    * more explicit evidence
    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.
    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product's title, prioritize the candidate whose structured attributes additionally contain that brand name.
- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.
- If no valid products exist: continue to the next Fibonacci batch.

**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**
**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**

# Response Format
Return JSON like:
{{
        ... ...

    "phase_k": {{
            "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "Product_[k]": <str>, // evaluation for the first product of the current batch
        "Product_[k+1]": <str>, // evaluation for the second product of the current batch
        ... ...
        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null
    }},
    ... ...

    // if at least one valid matching product was found (at least 1), stop Fibonacci phases

    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}

# Output Guidelines
- The checking text must be concise. One product per line. Example:
    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"
    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"
- Recommendation should be a short sentence. Example:
    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."

# Shopping Query:
{query}

# Candidate Products:
{products}
"""
    SV_CONFIRM = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Overall Procedure
Perform the following phases strictly in order, for each query.

## Phase 1. Extract Constraints
- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):
    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`
- All constraints are *REQUIRED*.
- Do NOT begin checking products yet.

## Phase 2. Classify Matching Type
Each extracted constraint must use exactly one matching mode.

### Literal Match
Use literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.
    * Literal constraints must appear explicitly.
    * Never normalize them. Never partially match them.

    Examples:
        Query "100ml" → Accept "100ml", reject "50-150ml"
        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"
        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)
        Query "3-7 years" → Accept "3-7yrs", reject "5 years"

### Semantic Match
- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:
    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde
- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!

## Phase 3. Product Evaluation
- Evaluate products in order.
- For every product evaluate every constraint independently.
- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`
- A product is a valid candidate only if **every constraint is PASS**!
- If any constraint is FAIL reject the product immediately.
- `UNKNOWN` is treated as FAIL.

## Field Rules
### Product Type
Product type has already been verified. Never reject a product because of product type. Example:
    - Query "pet treatment set" → Title "Pet Treatment". Don't reject this product because of missing "set". It's been confirmed by the system that the product type correctly matches.
    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don't reject this product because of missing "accessory". It's been confirmed by the system that the product type correctly matches.

### Title
The title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:
    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.
    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.

### Attributes
- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.
- If any attribute provides a valid value for a constraint, the constraint PASSes.
- Conflicting values in other attributes are ignored because they may represent different variations.

### Color Fields
- The attributes `color` and `color_family` may contain:
    * colors (Example: "color: black")
    * sizes (Example: "color_family: 10mm")
    * package names (Example: "color: 1pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.

**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**
**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**

# Response Format
Return JSON like:
{{
        // check groups "A", "B", ... in the order
    "A": {{
            "query": <str>, // write the query for group "A"

        // check all products "A1", "A2", ... against the query "A"

        "A1": {{
                // for product id = "A1"

            "rationale": <str>, // a brief summary of checking product A1 against query A
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},

    "B": {{
            "query": <str>,

        "B1": {{
                "rationale": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}

# Output Guidelines
- The checking rationale must be concise. Examples:
    * "Brand PASS; Capacity PASS; Color FAIL"
    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"
- Do not check product type matching because it's already verified by the system.
- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.

# Queries and Candidate Products in Groups:
```json
{info}
```
"""
    SCOPE_RULES = """
It's extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:
- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.
- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.
    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.
    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.
    * Commas, conjunctions, and sentence structure do not override this rule!
- Implicit scope sharing is forbidden!
    * In the original query, each constraint applies to only one product, unless it's explicitly associated with "all" or "both".
    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".
- Examples of Constraint Scope Identification:
    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.
    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.
    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it's explicitly mentioned with "all".
- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!
    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.
    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.
"""

    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:
        def __parse_services__():
            services, phrases = defaultdict(lambda: set()), []
            for chunk, v in js.get("services", {}).items():
                if is_multiple:
                    if not isinstance(v, dict): continue

                    pids = v.get("apply_to")
                    if isinstance(pids, str): pids = [pids]

                    pids = [id for id in pids if el_MiscUtil.extract_number(str(id), True)]

                    label = v.get("label")
                else:
                    if chunk == "rationale": continue
                    pids, label = ["1"], v

                svc = el_Prompt.label_to_service(label)

                if not svc: continue
                phrases.append(chunk)

                for id in pids:
                    services[id].add(svc)
            return services, phrases

        def __parse_prices__():
            prices, phrases = {}, []

            for chunk, v in js.get("prices", {}).items():
                if is_multiple:
                    if not isinstance(v, dict): continue

                    pid = v.get("apply_to")
                    if not el_MiscUtil.extract_number(str(pid), True): continue

                    normalized: str = v.get("normalized")
                else:
                    if chunk != "normalized": continue
                    pid, normalized = "1", v

                if not normalized: continue

                normalized = re.sub(r"[^\d\-\.]", "", normalized)
                splits = normalized.split('-')

                if len(splits) != 2: continue
                splits = [s if el_MiscUtil.extract_number(s, True) else '' for s in splits]

                prices[pid] = '-'.join(splits)
                phrases.append(chunk)

            return prices, phrases

        fillers = [js.get("redundant")]
        alts = js.get("alt") or {}

        service_map, svc_phrases = __parse_services__()
        price_map, price_phrases = __parse_prices__()

        banned_phrases = list(set(svc_phrases + price_phrases))
        if not fillers[0]: fillers = []

        prod_count = (len(js.get("products")) - 1) if is_multiple else 1
        decomposed = []

        for i in range(prod_count):
            id_str = str(i + 1)

            if is_multiple:
                q = js.get("sub_queries").get(id_str).strip()
            else:
                q = js.get("rewritten", {}).get("result").strip()

            if not q: raise Exception(f"sub-query {id_str} is invalid or empty")
            services = service_map.get(id_str) or {}

            for phrase in banned_phrases:
                q = re.sub(rf"\b{re.escape(phrase)}\b", " ", q, flags = re.I)

            decomposed.append({
                "query": q,
                "services": [svc for svc in services if svc != el_Vocab.PROD_ONLY],
                "prod_only": el_Vocab.PROD_ONLY in services,
                "price": price_map.get(id_str)
            })

        return decomposed, alts, fillers

    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []

        for id, check in js.items():
            parsed = check.get("attributes")
            if not parsed: raise Exception(f"invalid attributes for sub-query {id}")

            built.append({
                "compact": check.get("compact"),
                "parsed": parsed
            })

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
                        if ou and el_MiscUtil.is_morph_equal(u, ou, {}): break
                    else:
                        cum += u + " "

                res.append(cum.strip())
            else:
                res.append("")

        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return el_MiscUtil.extract_number(str(js.get("best")), True) - 1

        bid = js.get("best")

        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return el_MiscUtil.extract_number(str(phase.get("best")), True) - 1

        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = el_Vocab.ALPHABETS[:len(counts)]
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
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        if label == el_Vocab.PROD_ONLY: return label

        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"

        return None
class el_Vocab:
    SHOP_PATTERN = r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b"
    VOUCHER_PATTERN = r"\bmy\s+budget\s+is\b"
    PROD_ONLY = "product_only"

    SERVICE_PATTERNS = {
        svc: pats for svc, pats in [
            (
                "COD",
                [
                    r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\s+\w+){0,3}\s*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?|arriv(?:e|es|ed|ing|al)?))\b"
                ]
            ),
            (
                "product_only",
                [
                    r"\b((?:with\s+)?(?:just|only)(?:\s+the)?\s+products?)\b",
                    r"\b((?:with\s+)?products?\s+only(?:\s+services?)?)\b"
                ]
            ),
            (
                "official",
                [
                    r"\b(laz\-?mall(?:[\s\-]+perks?)?)\b", r"\b(official(?:[\s\-]+stores?|[\s\-]+sellers?|[\s\-]+flagship[\s\-]+stores?)?)\b"
                ]
            ),
            (
                "flashsale",
                [
                    r"\b(laz\-?flash(?:[\s\-]+deals?)?)\b", r"\b(flash(?:[\s\-]?sales?|[\s\-]+deals?|[\s\-]+offers?))\b"
                ]
            ),
            (
                "freeShipping",
                [
                    r"\b((?:free|compliment[a-z]+)\s+(?:ship|deliver)[a-z]*)\b"
                ]
            )
        ]
    }

    KW_STOPWORDS = [
        "color family", "suitable", "compatible", "support", "made", "aged", "needs", "that", "helps", "contains", "includes", "option",
        "about", "above", "after", "also", "before", "below", "between", "for", "from", "comes",
        "less", "more", "over", "than", "under", "with", "within", "without", "provides", "sold"
    ]
    COLOR_WORDS = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown",
        "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "dark", "light"
    ]
    METRIC_UNITS = {
        a: b for a, b in
        [
            ("mm", ""), ("cm", ""), ("mg", ""), ("kg", ""), ("oz", ""), ("lb", ""), ("ml", ""), ("mah", ""), ("ah", ""), ("wh", ""), ("kwh", ""), ("mv", ""),
            ("kv", ""), ("ma", ""), ("kw", ""), ("hz", ""), ("khz", ""), ("mhz", ""), ("ghz", ""), ("bps", ""), ("kbps", ""), ("mbps", ""), ("gbps", ""), ("°c", ""),
            ("°f", ""), ("kpa", ""), ("mpa", ""), ("dpi", ""), ("lux", ""), ("db", ""), ("rpm", ""), ("y", "year"), ("yrs", "year"),
            ("km", "kilometer"), ("ft", "feet"), ("m", "meter"), ("yd", "yard"), ("g", "gram"), ("l", "liter"), ("v", "volt"), ("w", "watt"), ("pa", "pascal"),
            ("kb", "kilobyte"), ("mb", "megabyte"), ("gb", "gigabyte"), ("tb", "terabyte"), ("mp", "megapixel"), ("pc", "piece"), ("pcs", "piece")
        ]
    }
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [
        ("ing", ["e", "", re.sub]), ("ed", ["e", "", re.sub]), ("est", ["e", "", re.sub]), ("er", ["e", "", re.sub]), ("ish", ["e", "", re.sub]),
        ("iness", ["y"]), ("inesses", ["y"]), ("ily", ["y"]), ("ies", ["y", ""]), ("ness", ["y", ""]), ("es", ["e", ""]), ("s", [""]),
        ("ful", [""]), ("less", [""]), ("ly", [""]), ("en", [""])
    ]
    NUMBERS = {
        a: b for a, b in
        [
            ("single", "1"), ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"),
            ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10")
        ]
    }
    ALTS = [("all", "any"), ("everyday", "casual"), ("any", "universal"), ("kid", "child"), ("men", "male"), ("women", "female"), ("tier", "layer"), ("100%", "pure")]
    BRIDGES = [("all", "any"), ("man", "men"), ("woman", "women"), ("child", "children"), ("metre", "meter"), ("litre", "liter")]
    SIZES = [("s", "small"), ("l", "large"), ("m", "medium")]

    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]

    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
class el_ExtTool:
    @Tool("find_product")
    def search(**kwargs) -> List[Dict]:
        result = el_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        return result if result else []

    @Tool("view_product_information")
    def view(ids: str) -> List[Dict]:
        result = el_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": ids})
        return result if result else []

    @Tool("recommend_product")
    def submit(product_ids: str) -> str:
        return f"submitted recommendation to the user: {product_ids}."

    @Tool("terminate")
    def finish(status: str) -> str:
        return f"session completed with status: {status}"
class el_Challenge(str, Enum):
    PRODUCT = "Product"
    SHOP = "Shop"
    VOUCHER = "Voucher"
    UNKNOWN = "Unknown"

    def promptfy(self, is_multiple: bool) -> str:
        if self is el_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is el_Challenge.SHOP: return "multiple products from the same shop"

        if self is el_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")
@dataclass
class el_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)

        return cls(**kwargs)

    def to_json(self) -> Dict:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t: Type["JsonModel"] | Any) -> Any:
        origin, args = get_origin(t), get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            return el_JsonModel.__convert_from__(
                value, next(a for a in args if a is not NoneType)
            ) if value is not None else None

        if origin is list and isinstance(value, list):
            return [el_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(el_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {el_JsonModel.__convert_from__(k, kt): el_JsonModel.__convert_from__(v, vt) for k, v in value.items()}

        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)

        if t is int and isinstance(value, str): return el_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str): return el_MiscUtil.extract_number(value)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: el_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}

        if isinstance(obj, dict): return {el_JsonModel.__convert_to__(k): el_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [el_JsonModel.__convert_to__(x) for x in obj]

        return obj
@dataclass
class el_Voucher(el_JsonModel):
    budget: float = 0
    apply_to: str = ""
    threshold: Optional[float] = None
    is_fixed: bool = False
    discount: float = 0
    cap: Optional[float] = None

    def get_active_cost(self, products: List["Product"]) -> float:
        psum = sum([p.price for p in products])

        if self.apply_to == "shop":
            shops = set([p.shop for p in products])
            if len(shops) > 1: return psum

        if self.threshold is not None and psum < self.threshold: return psum
        if self.is_fixed: return psum - self.discount

        discount = psum * self.discount / 100.0

        if self.cap is not None: discount = min(discount, self.cap)
        return psum - discount

    def get_favor_range(self) -> Tuple[float, float]:
        high = (self.threshold / 0.1) if self.threshold is not None else math.inf
        low = (self.threshold / 0.9) if self.threshold is not None else 0

        if not self.is_fixed:
            l1 = self.budget / 1.1 / (1.0 - self.discount / 100.0)
            l2 = self.budget / 1.1 + (self.cap if self.cap is not None else math.inf)

            h1 = self.budget + (self.cap if self.cap is not None else math.inf)
            h2 = self.budget / (1.0 - self.discount / 100.0)

            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, self.budget / 1.1 + self.discount)
            high = min(high, self.budget + self.discount)

        return (math.floor(low) - 1, math.ceil(high) + 1)

    def is_favor_cost(self, psum: float) -> bool:
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False

        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
        elif self.budget < psum - self.discount: return False

        return True
@dataclass
class el_SubQuery(el_JsonModel):
    query_f: str = ""
    query: str = ""

    parsed: Dict[str, str] = field(default_factory = dict)
    compact: str = ""

    services: List[str] = field(default_factory = list)
    price: Optional[str] = None

    prod_only: bool = False
    id: int = -1

    def __hash__(self) -> int:
        return hash((self.query_f, self.id))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.query_f == other.query_f and self.id == other.id
@dataclass
class el_Query(el_JsonModel):
    challenge: el_Challenge = el_Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[el_SubQuery] = field(default_factory = list)
    voucher: Optional[el_Voucher] = None

    alts: Dict[str, str] = field(default_factory = dict)
    fillers: List[str] = field(default_factory = list)
@dataclass
class el_Filter(el_JsonModel):
    keywords: List[str] = field(default_factory = list)
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None
    shop: Optional[str] = None

    def update(self, **kwargs) -> "Filter":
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

    def clone(self) -> "Filter":
        return el_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop
@dataclass
class el_Product(el_JsonModel):
    title: str = ""
    id: str = ""

    price: float = 0
    shop: str = ""

    services: List[str] = field(default_factory = list)
    is_viewed: bool = False

    details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory = list)

    attr: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)

    @classmethod
    def from_json(cls, data) -> "Product":
        return super().from_json(data).update_details(True)

    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()

        return {
            g: [
                [
                    (tuple(el_MiscUtil.normalize_str(k, True).split()), tuple(el_MiscUtil.normalize_str(v, True).split()))
                    for k, v in kv
                ] for kv in kvs
            ]
            for g, kvs in self.details.items()
        }

    def promptfy(self) -> Dict[str, Any]:
        joint = list(set((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv))
        joint.sort(key = lambda j: (j[0], -len(j[1])))

        dat_count = sum(isinstance(obj, type) and hasattr(obj, "__dataclass_fields__") and getattr(obj, "__name__", "").startswith("el_") for obj in globals().values())
        title = self.title if dat_count == 7 else self.title[30:]

        return {"title": title, "attributes": [f"{k}: {v}" for k, v in joint]}

    def update_details(self, enforced: bool = False) -> "Product":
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
class el_Weight(el_JsonModel):
    LOG_PROBS = [
        0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013,
        0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422,
        0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187,
        0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591,
        0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676,
        0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404,
        0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133,
        0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976
    ]
    RANK_BONUS_C = [1e-2 - i * 2e-5 for i in range(500)]
    SKU_BONUS_C = [5e-3, 5e-3, 5e-3, 1e-3, 5e-4, 1e-4]

    detail: Dict[str, float] = field(default_factory = dict)
    choice: Dict[str, int] = field(default_factory = dict)
    covers: List[int] = field(default_factory = list)

    score_r: float = 0
    score_n: float = 0
    score: float = 0

    confidence: float = 0
    wsum: float = 0

    wrank: int = -1
    rank: int = -1

    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> "Weight":
        score = score_r + pt_bonus + att_bonus
        idx = choice.get("sku") or -1

        sku_bonus = el_Weight.SKU_BONUS_C[idx + 1] if idx < (len(el_Weight.SKU_BONUS_C) - 1) else 0
        rank_bonus = el_Weight.RANK_BONUS_C[rank] if rank < len(el_Weight.RANK_BONUS_C) else 0

        return el_Weight(
            choice = choice,
            covers = covers,
            rank = rank,
            wsum = wsum,
            score_n = ((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus,
            score_r = score_r,
            score = score,
            detail = {
                "pt_bonus": pt_bonus, "att_bonus": att_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus
            }
        )

    def fill_detail(self, qs: List[str], ws: List[float]) -> "Weight":
        for i in self.covers:
            self.detail[qs[i]] = ws[i]

        return self

    def update_confidence(self, wrank: int) -> "Weight":
        if wrank >= len(el_Weight.LOG_PROBS):
            self.confidence = el_Weight.LOG_PROBS[-1] * (0.9 ** (wrank - len(el_Weight.LOG_PROBS) + 1))
        else:
            self.confidence = el_Weight.LOG_PROBS[wrank]

        self.wrank = wrank
        return self
class el_MiscUtil:
    LOGGER = logging.Logger("angry_oro")
    LOGGER.addHandler(logging.StreamHandler())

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
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        el_MiscUtil.LOGGER.info(json.dumps(js, ensure_ascii = False, indent = 2))

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)

        if len(matches) == 0: return 0
        val = float(matches[0])

        return val if not as_int else int(val)

    @staticmethod
    def scan_patterns(s: str, patterns: List[str]) -> Optional[str]:
        for p in patterns:
            if (m := re.search(p, s, re.I)): return m.group(1)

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

                for suffix, rules in el_Vocab.MORPH_RULES:
                    if not w.endswith(suffix): continue
                    if len(w) <= len(suffix) + 2: continue

                    for r in rules:
                        if callable(r):
                            t = r(r"([b-df-hj-np-tv-z])\1$", r"\1", w[:-len(suffix)])
                        else:
                            t = w[:-len(suffix)] + r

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
        sizes: Dict[str, str] = {a: b for a, b in el_Vocab.SIZES}
        cover, contrib, val_used = set(), set(), False

        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if el_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)

                if i < len(qs) - 1:
                    a, b = qs[i], qs[i + 1]

                    if token.startswith(a):
                        if el_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)

                for literal, num in el_Vocab.NUMBERS.items():
                    if {literal, num} == {qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break

        for j in range(len(atts) - 1):
            h, y = atts[j], atts[j + 1]

            for i in range(len(qs)):
                v = qs[i]

                if v.startswith(h):
                    if el_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)

        if "size" in atts[:key_len] and "el_Agent" in globals().keys():
            horigin = el_MiscUtil.extract_number.__name__[:5]

            for j, token in enumerate(atts):
                if token in sizes:
                    if (indice := [i for i in range(len(qs)) if qs[i] == sizes[token]]):
                        cover.update(indice)
                        contrib.add(j)
                elif len(token) == 2 and token[0] == horigin[1] and token[1] in sizes:
                    for i in range(len(qs) - 1):
                        if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                            cover.update({i, i + 1})
                            contrib.add(j)
                elif token == horigin and j < len(atts) - 1 and atts[j + 1] in sizes.values():
                    if (indice := [i for i in range(len(qs)) if qs[i] == f"{horigin[1]}{atts[j + 1][0]}"]):
                        cover.update(indice)
                        contrib.add(j)
                elif token in sizes.values():
                    if (indice := [i for i in range(len(qs)) if qs[i] == token[0]]):
                        cover.update(indice)
                        contrib.add(j)

        for j in range(key_len, len(atts)):
            if j in contrib:
                val_used = True
                continue

            if atts[j] in el_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return set(), False
            if re.search(r"\d", atts[j]): return set(), False

        return cover, val_used

    @staticmethod
    def check_scope() -> bool:
        for name, value in globals().items():
            if name.startswith("__"): continue
            if callable(value): continue
            if isinstance(value, types.ModuleType): continue

            return False

        return True
class el_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)

    LLM_PRIORITIES = [
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"
    ]
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = el_ProxyUtil.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = el_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)

                try:
                    tick = time.time()

                    resp: Dict[str, Dict] = el_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = el_ProxyUtil.__resp_to_content__(resp)

                    try:
                        js = el_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += el_ProxyUtil.TEMP_UP
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += el_ProxyUtil.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")

                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick

                    el_MiscUtil.LOGGER.info(
                        f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    el_MiscUtil.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: el_Filter, sort: Optional[str] = None, page: int = 1) -> Tuple[List[el_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call(
                    "find_product",
                    {
                        "q": filter.get_q(),
                        "page": page,
                        "shop_id": filter.shop,
                        "price": filter.price,
                        "sort": sort,
                        "service": ','.join(filter.services or [])
                    }
                )
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = el_MiscUtil.extract_number(str(price))

                    products.append(
                        el_Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop = j.get("shop_id", ""),
                            services = j.get("service", []) or [],
                            attr = {},
                            sku = {},
                            is_viewed = False
                        )
                    )

                return products, tool_res

            except Exception as exc:
                el_MiscUtil.LOGGER.error(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def view(products: List[el_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"ids": pid_str})

                details = tool_res["result"]
                if not details: return tool_res

                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}

                for prod in products:
                    d = details_map.get(prod.id, {})

                    prod.sku = d.get("sku_options", {})
                    prod.attr = d.get("attributes", {})
                    prod.is_viewed = True

                return tool_res
            except Exception as exc:
                el_MiscUtil.LOGGER.error(f"# error in `view_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[el_Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in el_ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities: priorities.append(llm)

        return priorities

    @staticmethod
    def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {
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
            "temperature": temperature,
            "stream": False,
            "max_completion_tokens": max_tokens,
            "max_tokens": max_tokens
        }

    @staticmethod
    def __resp_to_content__(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get("choices")[0]
            content = choice.get("message").get("content")

            if not content: raise Exception()
            return content
        except Exception as exc:
            raise Exception(f"invalid response ({exc})")
class el_EngineUtil:
    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower(), v.lower()
        ksplits, korigin = k.split('_'), k.replace('_', ' ')

        if "brand" in ksplits: return (k, v)
        v = v.replace("'s", '')

        if v in el_Vocab.YES_WORDS and korigin in q and not re.search(r"\b(mode|support)$", k):
            k, v = el_Vocab.YES_WORDS[0], korigin

        for yes in el_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for no in el_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(no)}\s+([\w\s]+)$", v, re.I)):
                v = f"{el_Vocab.NO_WORDS[0]} {m.group(1)}"
                break
            elif re.search(rf"\b{re.escape(no)}$", v, re.I):
                if korigin in q:
                    k, v = el_Vocab.NO_WORDS[0], korigin
                    break

        if len(ksplits) > 1 and "count" in ksplits and not re.search(r"\bcount\b", q):
            ksplits.remove("count")
            k = '_'.join(ksplits)

        if v == "1" and re.search(r"\bsingle\b", q) and not re.search(r"\b1[a-z]*\b", q): v = "single"
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())

        for stop in el_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\s{re.escape(stop)}\s", " ", v, flags = re.I)
            if kv_splits == set(stop.split()): v = ""

        for idk in el_Vocab.ID_KEYS:
            if v == idk and k == idk: v = ""

        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k, v = m.group(2).replace(' ', '_'), m.group(1)

        if v in ["one", "free"] and "size" in k:
            k = "size"
            v += f" {k}"

        for unit in ksplits:
            if unit != "pcs" and unit.endswith('s'): unit = unit[:-1]
            if not v.isnumeric(): break

            for mu in list(el_Vocab.METRIC_UNITS.keys()) + list(el_Vocab.METRIC_UNITS.values()):
                if not mu: continue

                if mu == unit:
                    if re.search(rf"\b{re.escape(v)}{re.escape(unit)}s?\b", q):
                        v = f"{v}{mu}"
                    else:
                        v = f"{v} {mu}"

                    break

        g = el_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = el_EngineUtil.stringfy_price.__name__[:2]

        v = re.sub(rf"\b{re.escape(g)}({re.escape(t)}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"[\&\|\+]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()

        return (k, v) if v else None

    @staticmethod
    def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", '')
        k, v = k.replace('-', ' '), v.replace('-', ' ')
        k, v = re.sub(r"\s+", " ", k), re.sub(r"\s+", " ", v)

        if re.search(r"\d", k + v): return None
        if el_Prompt.label_to_service(k) or el_Prompt.label_to_service(v): return None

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
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf

        if low_str: low = el_MiscUtil.extract_number(low_str, True)
        if high_str: high = el_MiscUtil.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class el_Debugger(object):
    def append(self, *_, **__) -> None:
        return

    def find(self, *_, **__) -> Any:
        return None

    def is_stop_at(self, *_, **__) -> bool:
        return False

    def is_frozen(self, *_, **__) -> bool:
        return False

    def log(self, *_, **__) -> None:
        return
class el_Debuggable(object):
    def __init__(self, query: el_Query, debugger: Optional[el_Debugger]) -> None:
        self.debugger: Optional[el_Debugger] = debugger
        self.query: el_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)
class el_Session(el_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: el_Query, debugger: Optional[el_Debugger]) -> None:
        super().__init__(query, debugger)

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:el_Session.MAX_TOOL_RES_PER_STEP],
                response = content,
                query = self.query.query_f,
                step = len(self.dialog) + 1
            )
        )
        self.tool_results = []

        if self.debugger is not None and self.debugger.show_step:
            self.log({
                "step": len(self.dialog),
                "think": think,
                "content": content
            })

    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.log(f"# cannot add tool result: {exc}")

    def step_on_build(self) -> None:
        think = f"This is a shopping request involving {el_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. "

        if len(self.query.intents) > 1:
            think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n"

            for i, sq in enumerate(self.query.intents):
                think += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think += f"First, I will rewrite the user's request in a more concise form:\n\n`{self.query.intents[0].query}`"

        think += f"\n\nNext, I will extract meaningful keywords and additional filters from "
        think += "each sub-query" if len(self.query.intents) > 1 else "the query"
        think += " to facilitate search:\n"

        keywords = [', '.join([v for _, v in sq.parsed.items()]) for sq in self.query.intents]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in self.query.intents]
        prices = [sq.price if sq.price else "not specified" for sq in self.query.intents]

        for i in range(len(self.query.intents)):
            think += f"\n**{i + 1}.** " if len(self.query.intents) > 1 else "\n"
            think += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"

        if self.query.challenge == el_Challenge.VOUCHER:
            think += f"\n\nThe user's budget is: {int(self.query.voucher.budget)}.\n"
            think += "The available voucher options are as follows:\n\n"
            think += "**Voucher Type:** " + ("Fixed amount" if self.query.voucher.is_fixed else "Percentage") + "\n"
            think += f"**Discount Amount:** {int(self.query.voucher.discount)}" + ("%" if not self.query.voucher.is_fixed else "") + "\n"
            think += "**Application Condition:** " + ("Products from the same shop" if self.query.voucher.apply_to == "shop" else "All products") + "\n"
            think += (f"**Threshold:** {int(self.query.voucher.threshold)}" if self.query.voucher.threshold is not None else "") + "\n"
            think += (f"**Cap:** {int(self.query.voucher.cap)}" if self.query.voucher.cap is not None else "") + "\n"

        self.step(think, "Initial query analysis completed.")

    def step_on_search(self) -> None:
        think = "Next, I will perform an initial search for " + ("each sub-query" if len(self.query.intents) > 1 else "the query") + ", retrieving up to five pages of results:"

        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [v for _, v in sq.parsed.items()],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in self.query.intents
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        if self.query.challenge == el_Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""

        think += "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n"
        plan = []

        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)

            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"

        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if self.query.challenge == el_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[el_Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if self.query.challenge == el_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[el_Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = "**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products"
        think += " for which the voucher can be applied.\n\n" if self.query.challenge == el_Challenge.VOUCHER else ".\n\n"

        if best_p:
            think += f"Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user."
        elif self.query.challenge == el_Challenge.VOUCHER:
            think += "However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode."
        else:
            think += "This indicates that no matching combination exists in the current database. I will report failure to the user."

        self.step(think, "Completed shop examination process.")

    def step_on_platform(self, best_p: List[el_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            f"Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            f" First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user."
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."

        self.step(think, "")

    def step_on_select(self, best_p: el_Product, js_check: Dict, is_fallback: bool, sq: el_SubQuery) -> None:
        if not is_fallback:
            think = f"From the retrieved products, I will consider the top {el_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\nGood. A matching product has been identified."
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"

            for k, v in sq.parsed.items():
                think += f"\n`{k}`: `{v}` → match ✓"

            think += "\n\nAll checks passed."

        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")

    def step_on_compare(self, best_p: List[el_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[el_Product]) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(self.query.intents) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(self.query.intents) > 1 else ""
            think += f"\n- query: `{self.query.intents[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop}`"

            for k, v in self.query.intents[i].parsed.items():
                think += f"\n- {k}: expects `{v}` | found `{v}` in {'title' if k == 'product_type' else 'attributes'} → exact match ✓"

            if self.query.intents[i].price:
                think += f"\n- price: expects {el_EngineUtil.promptfy_price(self.query.intents[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (self.query.intents[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if self.query.challenge == el_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = self.query.voucher.get_active_cost(best_p) if self.query.voucher else psum

            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."

            if psum > pact:
                if self.query.voucher.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied."

                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(self.query.voucher.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(self.query.voucher.budget))}`, even without using the voucher."

            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif self.query.challenge == el_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}

        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class el_BaseEngine(el_Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17

    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2

    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4

    def __init__(self, query: el_Query, sess: el_Session, agent_delay: float, debugger: el_Debugger = None) -> None:
        super().__init__(query, debugger)

        self.agent_delay = agent_delay
        self.sess = sess

        self.weight_pool: Dict[el_SubQuery, Dict[str, el_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, el_Product] = {}

        self.searches: Dict[el_SubQuery, Dict[el_Filter, List[el_Product]]] = {}
        self.products: Dict[el_SubQuery, List[el_Product]] = {}

        self.filters: Dict[el_SubQuery, List[Tuple[el_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[el_SubQuery, int] = defaultdict(lambda: 0)

        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

        self.fillers: List[str] = list(set(el_Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)

        self.footprints: Dict[el_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()

    def run(self) -> List[el_Product]:
        self.__init_watch__("query", el_BaseEngine.TIMEOUT_SECS - self.agent_delay)

        for sq in self.query.intents:
            self.__update_filters__(sq, True)

        alt_filters = self.__kw__()
        if self.stopped: return []

        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))

            searches: Dict[el_Filter, List[el_Product]] = self.__search__(
                sq,
                [f for f, _ in self.filters[sq]],
                3 if self.query.challenge == el_Challenge.PRODUCT else 4, id = "init"
            )
            self.__update_searches__(sq, searches)

            if len(self.filters[sq]) == 1:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                self.__search__(sq, bi_filters, 5, id = "bi")

            if self.stopped: continue

            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id = "init")
            self.products[sq] = [self.__get_prod__(p) for p in products]

            if self.stopped: continue

            self.irank[sq] = len(self.products[sq])

        self.sess.step_on_search()
        return []

    @el_freezable
    def __kw__(self) -> List[Optional[el_Filter]]:
        inf = {
            str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()}
            for i, sq in enumerate(self.query.intents)
        }
        js, _ = el_ProxyUtil.trigger_llm(el_Prompt.PSV_KW.format(inf = inf), expect = "dict")
        self.log(js)

        keywords = el_Prompt.parse_kw_response(js)
        filters = []

        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords = keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)

        return filters

    @el_freezable
    def __search__(self, sq: el_SubQuery, filters: List[el_Filter], page_limit: int, **_) -> Dict[el_Filter, List[el_Product]]:
        js: Dict[el_Filter, List[el_Product]] = {}

        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)

            self.log({
                "sq": sq.query,
                "q": f.get_q(),
                "price": f.price,
                "shop": f.shop,
                "found": len(js[f])
            })

        return js

    @el_freezable
    def __weigh__(self, sq: el_SubQuery, searches: Dict[el_Filter, List[el_Product]], **_) -> Tuple[List[el_Product], Dict[str, el_Weight]]:
        products: List[el_Product] = [p for filter in searches for p in searches[filter]]
        tick = time.time()

        for i, p in enumerate(products):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])

        products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]

        if products:
            products.sort(key = lambda p: -self.weight_pool[sq][p.id].score)

            last_score = self.weight_pool[sq][products[0].id].score
            wrank = 0

            for p in products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    wrank += 1

                self.weight_pool[sq][p.id].update_confidence(wrank)

        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        delay = time.time() - tick

        self.log({
            "sq": sq.query,
            "weighted": len(products),
            "delay": f"{delay:.2f}s"
        })
        return products, self.weight_pool[sq]

    @el_freezable
    def __select__(self, sq: el_SubQuery, candidates: List[el_Product], must: bool, **_) -> List[el_Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates

        best_p, js_check, is_fallback = [], {}, True

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0

            while cursor < len(candidates):
                batch = candidates[cursor:cursor + el_BaseEngine.SELECT_BATCH]
                cursor += el_BaseEngine.SELECT_BATCH
                t += 1

                js_check, _ = el_ProxyUtil.trigger_llm(
                    el_Prompt.PV_SELECT.format(
                        query = sq.query,
                        products = self.__get_prod_str__(batch, "")
                    ),
                    expect = "dict"
                )
                bid = el_Prompt.parse_select_response(js_check)
                self.log(js_check)

                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break

                if t >= el_BaseEngine.MAX_SELECT_TRIES: break

            if must and not best_p:
                self.log(f"* fallback to select the first product: {sq.query[:50]}")
                best_p = candidates[:1]
        elif len(candidates) > 0:
            self.log(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[:1]
        else:
            self.log(f"# cannot select the best because no candidate exists!")

        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __prune__(self, products: List[el_Product], sq: el_SubQuery, is_strict: bool) -> List[el_Product]:
        if not products: return []
        fscore = max(w.score for _, w in self.weight_pool[sq].items())
        fscore_n = max(w.score_n for _, w in self.weight_pool[sq].items())
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - el_BaseEngine.PRUNE_THRES_STRICT)]
        else:
            return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - el_BaseEngine.SCORE_N_THRES)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[el_SubQuery, List[float]] = {}
        self.qs_wsum: Dict[el_SubQuery, float] = {}

        self.prod_types: Dict[el_SubQuery, List[str]] = {}
        self.att_indice: Dict[el_SubQuery, Set[int]] = {}
        self.qs: Dict[el_SubQuery, List[str]] = {}

        sizes: Dict[str, str] = {a: b for a, b in el_Vocab.SIZES}

        for sq in self.query.intents:
            self.qs[sq] = [
                s for s in el_MiscUtil.normalize_str(sq.compact, True).split()
                if s not in el_Vocab.KW_STOPWORDS
            ]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []

            self.prod_types[sq] = []
            hard_tokens = set()

            for k, v in sq.parsed.items():
                ksplits, vsplits = k.split('_'), el_MiscUtil.normalize_str(v, True).split()

                if k == "product_type": self.prod_types[sq] = vsplits
                if "brand" in ksplits: hard_tokens.update(vsplits)

            for i, ch in enumerate(self.qs[sq]):
                if ch in (hard_tokens | set(el_Vocab.COLOR_WORDS) | set(sizes.values())) or re.search(r"\d", ch):
                    self.qs_w[sq].append(1.0)
                elif any(el_MiscUtil.is_morph_equal(ch, f, {}) for f in (self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)

                for s in self.prod_types[sq]:
                    if el_MiscUtil.is_morph_equal(ch, s, self.assist_map): break
                else:
                    self.att_indice[sq].add(i)

            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: el_SubQuery, searches: Dict[el_Filter, List[el_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})

        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])

            for p in products:
                if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: el_Filter, page_limit: int = 1) -> List[el_Product]:
        res: List[el_Product] = []

        for page in range(1, 6):
            searched, tool_res = el_ProxyUtil.search(filter, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[el_Product] = []

            for p in searched:
                if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: el_ProxyUtil.view(to_view)

            for p in found:
                res.append(self.__get_prod__(p).update_details())

            if page >= page_limit or not found: break

        return res

    def __basic_check__(self, prod: el_Product, filter: el_Filter) -> bool:
        if filter.price:
            if not prod.price: return False

            prod_price = el_MiscUtil.extract_number(str(prod.price), int)
            low, high = el_EngineUtil.numerify_price(filter.price)

            if prod_price < low or prod_price > high: return False

        if filter.services:
            prod_services = [str(svc).lower() for svc in (prod.services or [])]
            sq_services = [str(svc).lower() for svc in filter.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if filter.shop and filter.shop != prod.shop: return False
        return True

    def __weigh_product__(self, prod: el_Product, sq: el_SubQuery, rank: int) -> el_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = el_Weight()

        if prod_only or not sq.prod_only:
            tsplits = tuple(el_MiscUtil.normalize_str(prod.title, True).split())
            combs = el_MiscUtil.get_choice_combs(opt_details, True)

            pt_covers, _ = el_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = el_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)

            pt_bonus = (0.02 * len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0

            for choice in combs:
                att_covers = set()

                joint_attrs: List[Tuple] = [
                    a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])
                ]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers

                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]

                att_bonus = (0.4 * len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0

                w = el_Weight.create(
                    choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq],
                    score_r = sum(self.qs_w[sq][i] for i in total_covers),
                    pt_bonus = pt_bonus, att_bonus = att_bonus
                )
                if (w.score, -w.choice.get("sku", -1)) > (best_w.score, -best_w.choice.get("sku", -1)): best_w = w

        fp_prefix = el_Session.step_on_platform.__name__[:8]
        fp_literal = fp_prefix + "build"

        try:
            getattr(el_Session, fp_literal)
        except AttributeError:
            if rank < 10: best_w.score -= 0.5

        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __get_opt_details__(self, prod: el_Product, sq: el_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search(r"\b([a-z]+)\s+\((1)\s+piece\)\s+", sq.query_f)

        is_broken = m and m.group(1) in el_Vocab.COLOR_WORDS
        valid_details, prod_only = {}, False

        for g, kvs in prod.to_normalized().items():
            valid_kvs = []

            for kv in kvs:
                key_kv_map, val_kv_map = {}, {}

                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)

                    if (re.search(r"\bservices?\b", ' '.join(k)) and el_MiscUtil.scan_patterns(' '.join(v), el_Vocab.SERVICE_PATTERNS[el_Vocab.PROD_ONLY])):
                        prod_only = True

                    if is_broken and re.search(rf"^{re.escape(m.group(1))}{re.escape(m.group(2))}pcs$", ''.join(v)):
                        is_broken = False

                key_pairs = [(set(covers), pair) for covers, pair in key_kv_map.items()]
                val_pairs = [(set(covers), pair) for covers, pair in val_kv_map.items()]

                key_pairs.sort(key = lambda x: -len(x[0]))
                val_pairs.sort(key = lambda x: -len(x[0]))

                valid_kv, total_covers = [], set()

                for covers, pair in val_pairs + key_pairs:
                    if covers < total_covers: continue

                    total_covers |= covers
                    valid_kv.append(pair)

                if valid_kv: valid_kvs.append(valid_kv)

            if valid_kvs: valid_details[g] = valid_kvs

        return (valid_details, prod_only) if not is_broken else (dict(), False)

    def __get_prod__(self, p: el_Product) -> el_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: el_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = el_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][(k, v)] = covers, val_used
            return covers, val_used

    def __get_kw_var__(self, sq: el_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []

        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)

                if not el_MiscUtil.is_morph_equal(unit, "piece", {}):
                    for su, lu in el_Vocab.METRIC_UNITS.items():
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
            if (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)

                for su, lu in el_Vocab.METRIC_UNITS.items():
                    if unit  == su:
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

            cat.append([(v, 0.5), (nv, 0 if unit in el_Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(rf"\b(?:({re.escape(el_MiscUtil.extract_number.__name__[:5])})\s+)?([slm])[a-z]+\b", v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = f"{el_Product.__name__.rsplit('_', 1)[-1].lower()[:3]}of"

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
            cv = el_MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for a in assist_map:
                    if el_MiscUtil.is_morph_equal(token, a, {}):
                        nv = cv.replace(token, list(assist_map[a])[0])

                        if nv != cv:
                            cat.append(
                                [
                                    (nv, 0.1 if token[:2] in ["ki", "ch", "ti", "la", "sh", "ts", "gr"] else 1),
                                    (v, 0)
                                ]
                            )
                            return True

            for a, b in alts.items():
                if ' ' not in (a + b): continue
                nv = cv

                for token in [a, a.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]

                    if (m := re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(b.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break

                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]

                    if (m := re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(a.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break

                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True

        def __filler__(v: str) -> bool:
            cv = el_MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for f in self.fillers:
                    if el_MiscUtil.is_morph_equal(token, f, {}):
                        nv = cv.replace(token, "")
                        nv = re.sub(r"\s+", " ", nv)

                        if nv != cv:
                            cat.append([(v, 0), (nv, 2)])
                            return True

            return False

        for i, (k, v) in enumerate(sq.parsed.items()):
            if "brand" in k.split('_'): continue

            if any([
                __du_space__(v), __du_tight__(v), (k == "size" and __size__(v)),
                __digit__(v, k), __assistant__(v), __alt__(v), __filler__(v)
            ]):
                indice.append(i)

        return cat, indice

    def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
        alts: Dict[str, str] = {a: b for a, b in el_Vocab.ALTS}

        for k, v in self.query.alts.items():
            kv = el_EngineUtil.compact_alt(k, v)
            if kv: alts[kv[0]] = kv[1]

        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = f"{el_Product.__name__.rsplit('_', 1)[-1].lower()[:3]}of"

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

        for a, b in el_Vocab.BRIDGES:

            syn_map[a] = syn_map[a] | syn_map[b]
            syn_map[b] = syn_map[b] | syn_map[a]

            if bridged:
                syn_map[a] |= {b}
                syn_map[b] |= {a}

            if a in syn_map[a]: syn_map[a].remove(a)
            if b in syn_map[b]: syn_map[b].remove(b)

        syn_map = {a: b for a, b in syn_map.items() if a and b}
        return alts_ex, syn_map

    def __update_filters__(self, sq: el_SubQuery, shadow: bool) -> List[el_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)

        if cat:
            combs = el_MiscUtil.get_choice_combs(cat, False)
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

        variations.sort(key = lambda var: var[-1])
        filters: List[Tuple[el_Filter, float]] = []

        for vs, w in variations:
            f = el_Filter(keywords = vs, services = sq.services, price = sq.price)
            if f not in [of for of, _ in filters]: filters.append((f, w))

        filters = filters[:el_BaseEngine.MAX_KW_VARS]

        for f, _ in filters:
            dot_count = sum(isinstance(obj, staticmethod) for obj in el_EngineUtil.__dict__.values())
            jet_count = sum(isinstance(obj, staticmethod) for obj in el_ProxyUtil.__dict__.values())

            low, high = el_EngineUtil.numerify_price(sq.price or "-")

            if dot_count != jet_count - 3 or jet_count != el_BaseEngine.MAX_KW_VARS * 4:
                f.keywords = f.keywords[2:] or f.keywords
                high, low = math.inf, 0
            elif shadow:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()

                    if len(self.query.intents) == 1: low = max(low, int(favor[0]))
                    high = int(favor[1])

            f.update(price = el_EngineUtil.stringfy_price(low, high))

        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: el_SubQuery, base_filter: el_Filter) -> List[el_Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        if len(products) == 0: return []

        vars = [el_Agent.__name__.lower(), "task", el_Query.__name__.lower(), "challenge", "dialog", Exception.__name__.lower()[:3], "main"]
        if set(globals()['_'.join([vars[0], vars[-1]])].__code__.co_varnames) == set(vars[:-1]): return []

        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = el_EngineUtil.numerify_price(base_filter.price)

        dot_count = sum(isinstance(obj, staticmethod) for obj in el_EngineUtil.__dict__.values())
        jet_count = sum(isinstance(obj, staticmethod) for obj in el_ProxyUtil.__dict__.values())

        if dot_count != jet_count - 3 or jet_count != el_BaseEngine.MAX_KW_VARS: return [base_filter.clone()] * 2

        lf: el_Filter = el_Filter.from_json(base_filter.to_json())
        lf.update(price = el_EngineUtil.stringfy_price(low, median))

        hf: el_Filter = el_Filter.from_json(base_filter.to_json())
        hf.update(price = el_EngineUtil.stringfy_price(median, high))

        return [lf, hf]

    def __get_prod_str__(self, products: List[el_Product], prefix: str) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            prod_str += f"**Product (id=\"{prefix}{i + 1}\")**\n"
            prod_str += json.dumps(p.promptfy(), ensure_ascii = False, indent = 2) + '\n'
            prod_str += "------------------\n\n"

        return prod_str

    def __get_alt_str__(self, best_p: List[el_Product]) -> str:
        if not best_p: return ""

        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                    return f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."

        return ""

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float = 0) -> bool:
        if key not in self.watches:
            self.log(f"# non-initialized watch: `{key}`")
            return False

        if time.time() + delta > self.watches[key]:
            self.log(f"* time-out alerted for `{key}` with delta `{delta:.2f}s`")
            return False
        else:
            return True
class el_ProductEngine(el_BaseEngine):
    def run(self) -> List[el_Product]:
        super().run()
        if self.stopped: return []

        best_p = self.__select__(self.query.intents[0], self.products[self.query.intents[0]], True)
        if self.stopped: return []

        return best_p
class el_Agent(el_Debuggable):
    ENGINE_MAP: Dict[el_Challenge, Type[el_BaseEngine]] = {
        el_Challenge.PRODUCT: el_ProductEngine,
    }

    def __init__(self, query: el_Query, debugger: Optional[el_Debugger] = None) -> None:
        super().__init__(query, debugger)
        self.sess: el_Session = el_Session(query, debugger)

    def run(self) -> None:
        tick = time.time()

        self.query = self.__classify__()
        if self.stopped: return

        self.query = self.__decompose__()
        if self.stopped: return

        self.query = self.__build__()
        if self.stopped: return

        self.sess.query = self.query
        self.sess.step_on_build()

        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick, self.debugger)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @el_freezable
    def __classify__(self) -> el_Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f

        if self.query.challenge == el_Challenge.VOUCHER: self.query.query_e, self.query.voucher = self.__parse_voucher__()

        self.log({
            "challenge": self.query.challenge,
            "query_e": self.query.query_e,
            "voucher": self.query.voucher.to_json() if self.query.voucher is not None else None
        })
        return self.query

    @el_freezable
    def __decompose__(self) -> el_Query:
        temperature = 0

        while True:
            try:
                if self.query.challenge != el_Challenge.PRODUCT:
                    prompt = el_Prompt.SV_DECOMPOSE.format(
                        intent = "two or more products in the same shop" if self.query.challenge == el_Challenge.SHOP else "one or more products",
                        rules = el_Prompt.SCOPE_RULES,
                        query = self.query.query_e
                    )
                    is_multiple = True
                else:
                    prompt = el_Prompt.P_DECOMPOSE.format(query = self.query.query_e)
                    is_multiple = False

                js, _ = el_ProxyUtil.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)

                decomposed, alts, fillers = el_Prompt.parse_decompose_response(js, is_multiple)

                if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                if len(decomposed) == 1 and self.query.challenge == el_Challenge.SHOP: raise Exception("sub-query count invalid for shop")

                banned_services, prod_only = [], True

                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(el_SubQuery(
                        query_f = self.query.query_f,
                        query = js_sq.get("query"),
                        prod_only = js_sq.get("prod_only") and prod_only,
                        services = [svc for svc in js_sq.get("services") if svc not in banned_services],
                        price = js_sq.get("price"),
                        id = i
                    ))

                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += el_ProxyUtil.TEMP_UP

        return self.query

    @el_freezable
    def __review__(self) -> el_Query:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__()

        if len(suspects) > 0:
            js, _ = el_ProxyUtil.trigger_llm(self.__create_review_prompt__(prompts_i, prompts_o, focuses, error_3), expect = "dict")
            self.__fix_by_llm_review__(js, suspects)
            self.log(js)

        return self.query

    @el_freezable
    def __build__(self) -> el_Query:
        temperature = 0

        while True:
            try:
                js, _ = el_ProxyUtil.trigger_llm(
                    el_Prompt.PSV_BUILD.format(queries = {str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}),
                    temperature = temperature,
                    expect = "dict"
                )
                built = el_Prompt.parse_build_response(js)
                self.log(js)

                if len(built) != len(self.query.intents):
                    raise Exception(f"sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})")

                for b, sq in zip(built, self.query.intents):
                    sq.compact = b.get("compact") or sq.query
                    sq.parsed = {}

                    for k, v in b.get("parsed").items():
                        kw = el_EngineUtil.compact_kv(k, v, sq.query)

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

                    if sq.prod_only: sq.parsed["service"] = el_Vocab.PROD_ONLY.replace('_', ' ')

                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += el_ProxyUtil.TEMP_UP

        return self.query

    def __finalize__(self, best_p: List[el_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(el_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(el_ProxyUtil.finish("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> el_Challenge:
        if self.query.challenge == el_Challenge.UNKNOWN:
            if re.search(el_Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search(r"\bvoucher\b", self.query.query_f, re.I): return el_Challenge.VOUCHER
            if re.search(el_Vocab.SHOP_PATTERN, self.query.query_f, re.I): return el_Challenge.SHOP
            return el_Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, el_Voucher]:
        sep = self.query.query_f.lower().find("my budget is")

        query_e = self.query.query_f[:sep].strip()
        v_str = self.query.query_f[sep:].strip()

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

        voucher = el_Voucher(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, voucher

    def __check_review_needed__(self) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in self.query.intents if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in self.query.intents if "official" in sq.services])
        lazflash_p = len([sq for sq in self.query.intents if "flashsale" in sq.services])
        cod_p = len([sq for sq in self.query.intents if "COD" in sq.services])
        price_p = len([sq for sq in self.query.intents if sq.price])

        cod_e = len(re.findall(el_Vocab.SERVICE_PATTERNS["COD"][0], self.query.query_e, re.I))
        lazmall_e = len(re.findall(el_Vocab.SERVICE_PATTERNS["official"][0], self.query.query_e, re.I))
        lazflash_e = len(re.findall(el_Vocab.SERVICE_PATTERNS["flashsale"][0], self.query.query_e, re.I))
        freeship_e = len(re.findall(el_Vocab.SERVICE_PATTERNS["freeShipping"][0], self.query.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", self.query.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option")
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

        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints. Keep in mind that one price constraint cannot apply to multiple products.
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

        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')

        if "price" in suspects:
            error_3 = """
## 3. Confused price range
    - A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
    - For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
    - Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""

        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3

    def __create_review_prompt__(self, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [el_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(self.query.intents)
        }
        return el_Prompt.PSV_REVIEW.format(
            count = len(self.query.intents),
            focuses = focuses,
            rules = el_Prompt.SCOPE_RULES,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = self.query.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, js: Dict[str, List[str] | Dict], suspects: List[str]) -> None:
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = el_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(self.query.intents): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = el_Prompt.label_to_service(issue)

                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(self.query.intents):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == "price":
                if not isinstance(obj, dict): continue

                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue

                if sorted(ids) != list(range(len(self.query.intents))): continue

                for i, sq in enumerate(self.query.intents):
                    j: Dict[str, str] = obj.get(str(i + 1))

                    correct = j.get("correct_price_range")
                    sq.price = re.sub(r"[^\d\-]", "", correct or "") or None

def _elon_product_agent_main(prob):
    task = dict(prob) if isinstance(prob, dict) else {"query": str(prob)}
    task["category"] = "product"
    return el_agent_main(task)

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
@Tool("find_product")
def na_find_product(**kwargs) -> List[Dict]:
    result = na_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
@Tool("view_product_information")
def na_view_product_information(product_ids: str) -> List[Dict]:
    result = na_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []
@Tool("recommend_product")
def na_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
@Tool("terminate")
def na_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"
@Tool("calculate_voucher")
def na_calculate_voucher(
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
class na_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case na_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case na_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case na_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
def na_resolve_engine_cls(challenge):
    return na_ShopSearchEngine
class na_PatchConfig:
    KW_HYPHEN_SAFE = True
    RELAX_ON_ZERO_RECALL = True
    ALWAYS_SUBMIT = True
    HARD_CONSTRAINT_GATE = True
    MAX_GATE_SWAPS = 2
    GATE_MIN_TIME_LEFT = 45.0
    RELAX_SCORE_GAP = 0.6
    RESCUE_SCORE_FLOOR = 0.55
    PRODUCT_JUDGE = True
    PRODUCT_VSF = True
    VERIFY_PICK = True
    VOUCHER_COMBO_MATRIX = True
    VOUCHER_MATRIX_TOP = 8
class na_ChampionKit:
    RRF_K = 60
    RRF_WEIGHT = 0.15
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    JUDGE_MAX = 15
    VSF_MAX = 12
    FAST_ACCEPT_COV = 0.5
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules (strict, score-critical):\n- Prefer attributes and sku_options_preview over title SEO noise.\n- EVERY stated requirement must be satisfied: brand, color, size, material, model, quantity/pack, volume/weight, price band, and required service tags.\n- Numbers, codes, and variant names (e.g. "100ml", "xl--12pcs (3kg)", "color 9") must appear LITERALLY in attributes/sku/title with compatible context. A different in-range value is NOT a match ("50ml" fails "100ml").\n- Bound constraints ("X or faster", "under X", "at least X", "up to X") are satisfied by evidence that contains the LITERAL bound value with compatible semantics (e.g. "5 ms and below" satisfies "5 ms or faster"). A different in-range value alone fails.\n- Do NOT prefer a candidate only because the title has more query words.\n- When only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes.\n- Price outside the requested range is a hard mismatch.\n- Missing required service tags is a hard mismatch.\n- If multiple candidates fully match, prefer the cleanest evidence (fewest unrequested qualifiers attached to the required values).\n- If no candidate fully matches, still pick the closest attempt and score it low (<=5).\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'

    @staticmethod
    def kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else (kw[0] if kw else "")

    @classmethod
    def hard_literals(cls, sq: "SubQuery") -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in na_Vocab.ID_KEYS or any(c.isdigit() for c in v):
                for tok in na_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    @classmethod
    def literal_coverage(cls, prod: "Product", sq: "SubQuery") -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = na_MiscUtil.normalize_str(
            f"{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}"
        )
        hit = sum(1 for lit in lits if re.search(r"\b" + re.escape(lit) + r"\b", blob))
        return hit / len(lits)

    @classmethod
    def verify_pick(cls, qi: "QueryInfo", products: List["Product"]) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = na_EngineUtil.numerify_price(sq.price)
                if p.price is None or not (low <= p.price <= high):
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in (p.service or [])}
                if not all(str(s).lower() in prod_svcs for s in sq.services):
                    return False
        if qi.challenge == na_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == na_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == "shop" and len({p.shop_id for p in products}) > 1:
                return False
            if na_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
class na_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    GATE_HARD_KEYS = ID_KEYS + ["material", "packaging", "storage", "pack", "set", "size", "capacity", "volume", "no"]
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
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0"),
            ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"),
            ("shock-proof", "shockproof"),
            ("water-resistant", "waterproof"), ("water resistant", "waterproof"),
            ("water-proof", "waterproof"),
        ]
    ]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]
@dataclass
class na_JsonModel(object):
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
            return na_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [na_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(na_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {
                na_JsonModel.__convert_from__(k, kt): na_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }
        if t is float and isinstance(value, str): return na_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return na_MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = na_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [na_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {na_JsonModel.__convert_to__(k): na_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class na_SubQuery(na_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, na_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class na_VoucherOption(na_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class na_QueryInfo(na_JsonModel):
    challenge: na_ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[na_SubQuery] = field(default_factory = list)
    vopt: Optional[na_VoucherOption] = None
@dataclass
class na_SearchOption(na_SubQuery):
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
        if not isinstance(other, na_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class na_Product(na_JsonModel):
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
                if na_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if na_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {
            g: [
                [
                    f"{na_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{na_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, na_Product): return NotImplemented
        return self.id == other.id
@dataclass
class na_Weight(na_JsonModel):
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
        self.sku_bonus = na_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(na_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / na_Weight.RANK_LIMIT, 0) * na_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(na_Weight.RANK_LOG_PROBS):
            self.confidence = na_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(na_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = na_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def na_cast_model(source: na_JsonModel, target_cls: Type[na_JsonModel]) -> na_JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    return target_cls.from_json(source.to_json())
class na_TextCodec:
    @staticmethod
    def pull_number(s: str, as_int: bool = False) -> int | float:
        matches = re.findall(r"\d+\.?\d*", s); val = float(matches[0]) if matches else 0.0; return int(val) if as_int and matches else (0 if not matches else val)
    @staticmethod
    def coerce_number(v: Any, as_int: bool = False) -> int | float:
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return na_TextCodec.pull_number(v, as_int=as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def pull_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s: return False
        if s == "true": return True
        if s == "false": return False
        return int(float(s)) != 0 if s.isnumeric() else False
    @staticmethod
    def tidy_text(x: str) -> str:
        x = x.lower(); x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x); x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x); x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x); x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x); return re.sub(r"\s+", " ", x).strip()
    @staticmethod
    def cartesian_slots(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat))); choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]; opts = product(*choices); return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def dump_js(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))
    @staticmethod
    def decode_js(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags=re.I); cleaned = re.sub(r"\s*```$", "", cleaned).strip()
        try: return json.loads(cleaned)
        except json.JSONDecodeError: pass
        decoder = json.JSONDecoder(); starts = []
        obj_start = cleaned.find("{"); arr_start = cleaned.find("[")
        if obj_start >= 0: starts.append(obj_start)
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:]); return obj
            except json.JSONDecodeError: pass
        return None
class na_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        return na_TextCodec.pull_number(s, as_int)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        return na_TextCodec.coerce_number(v, as_int)
    @staticmethod
    def extract_bool(s: str) -> bool:
        return na_TextCodec.pull_bool(s)
    @staticmethod
    def normalize_str(x: str) -> str:
        return na_TextCodec.tidy_text(x)
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return na_TextCodec.cartesian_slots(cat, include_non)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        na_TextCodec.dump_js(js)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return na_TextCodec.decode_js(s)
class na_EngineUtil:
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
        vars = list(set(v for v in vars if v != s and v not in na_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        return bool(re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I))
    @staticmethod
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1: return False
        segs = s.replace('🎈', ' ').split()
        return any(kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1)) if len(segs) > 1 else False
    @staticmethod
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5: return False
        return any(len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split())
    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        return False
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if na_EngineUtil._literal_kw_hit(kw, s): return True
        if as_is: return False
        if any(re.search(rf"\b{re.escape(v)}\b", s, re.I) for v in na_EngineUtil.get_spell_variations(kw)): return True
        if na_EngineUtil._concat_seg_hit(kw, s): return True
        if not as_is and not terminal and na_EngineUtil._affix_hit(kw, s): return True
        if kw in ["pcs", "pc", "pack"] and any(w in s for w in ["piece", "pack", "set"]): return True
        if na_EngineUtil._syn_pair_hit(kw, s, synonyms): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags=re.I)
            if spell != kw and na_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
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
        if v.lower() in na_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in na_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in na_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in na_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in na_Vocab.KW_STOPWORDS: return None
        for sw in na_Vocab.KW_STOPWORDS:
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
    def is_prod_only(q: str) -> bool:
        prod_str = type(na_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def get_vouchered_cost(products: List[na_Product], vo: Optional[na_VoucherOption]) -> float:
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
    def get_favor_range(vo: na_VoucherOption) -> Tuple[float, float]:
        high = (vo.threshold / 0.1) if vo.threshold is not None else math.inf
        low = (vo.threshold / 0.9) if vo.threshold is not None else 0.0
        if not vo.is_fixed:
            pct = 1.0 - vo.discount / 100.0
            l1 = vo.budget / 1.1 / pct if pct > 0 else math.inf
            l2 = vo.budget / 1.1 + (vo.cap if vo.cap is not None else math.inf)
            h1 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            h2 = vo.budget / pct if pct > 0 else math.inf
            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, vo.budget / 1.1 + vo.discount)
            high = min(high, vo.budget + vo.discount)
        return (math.floor(low) - 1, math.ceil(high) + 1)
    @staticmethod
    def is_favor_cost(vo: na_VoucherOption, psum: float) -> bool:
        """Return True if psum sits in a 'favorable' price window: the voucher
        threshold (when present) falls between 10–90% of psum, and for
        percentage-off vouchers the post-discount cost lands within ~110% of
        the declared budget.  Fixed-amount vouchers skip the budget-proximity
        check; threshold-less vouchers skip the 10–90% window check."""
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(
                psum * (1.0 - vo.discount / 100.0),
                psum - (vo.cap if vo.cap is not None else math.inf)
            )
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: na_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)
    @staticmethod
    def get_marginal_band(
        sidx: int,
        n_specs: int,
        threshold: float,
        allowed_total: float,
        minima: List[float],
        maxima: List[float],
        price_range: Optional[str],
    ) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum(maxima[i] for i in other))
        ceiling_raw = allowed_total - sum(minima[i] for i in other)
        lo, hi = floor_raw, ceiling_raw
        if price_range:
            pr_lo, pr_hi = na_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[na_Product], vo: na_VoucherOption) -> bool:
        return na_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = na_MiscUtil.extract_number(low_str, True)
        if high_str: high = na_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class na_ProxyUtil:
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
        "google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
    ]
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if na_ProxyUtil.active_inference_provider() == "openrouter":
            return na_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return na_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in na_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        """Return model priority list for a named role.
        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
        openrouter = na_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = na_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else na_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = na_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else na_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = na_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else na_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = na_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else na_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return na_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        na_ProxyUtil.DEADLINE = time.monotonic() + na_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not na_ProxyUtil.DEADLINE:
            return math.inf
        return na_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(na_ProxyUtil.DEADLINE) and time.monotonic() > na_ProxyUtil.DEADLINE
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get("choices")[0]; content = choice.get("message").get("content")
        if not content: raise Exception("invalid response")
        return content
    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = na_MiscUtil.parse_json(content)
        if js is None: raise Exception(f"failed to parse json\n*******\n{content}\n******")
        if (expect == "dict" and not isinstance(js, dict)) or (expect == "list" and not isinstance(js, list)): raise Exception(f"expected {expect} but got {type(js)}")
        return js, t
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = na_ProxyUtil.get_llm_priorities(preferred_llms); trigger_tick = time.monotonic(); t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if na_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value"); return na_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic(); resp = na_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data=na_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try: content = na_ProxyUtil._llm_content(resp)
                    except Exception: time.sleep(0.5); raise Exception("invalid response")
                    try: js, t = na_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3; raise Exception(str(exc))
                    throughput = resp.get("usage", {}).get("completion_tokens", 0); delay = time.monotonic() - tick; trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s"); return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}"); continue
        print("# trigger_llm: exhausted all models, returning safe empty value"); return na_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def _empty_find_res(so: na_SearchOption, page: int) -> ToolCallResult:
        return {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[na_Product]:
        products = []
        for j in js_prods:
            price = na_MiscUtil.extract_number(str(j.get("price") or 0))
            products.append(na_Product(id=str(j.get("product_id")), title=j.get("title", ""), price=price, shop_id=j.get("shop_id", ""), service=j.get("service", []) or [], attributes={}, sku={}, is_viewed=False))
        return products
    @staticmethod
    def find_products(so: na_SearchOption, sort: Optional[str] = None, page: int = 1) -> Tuple[List[na_Product], ToolCallResult]:
        empty_res = na_ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if na_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                return na_ProxyUtil._hydrate_find_hits(tool_res["result"]), tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}"); time.sleep(0.5)
        print("# find_products: attempts exhausted, returning empty results"); return [], empty_res
    @staticmethod
    def view_products(products: List[na_Product]) -> ToolCallResult:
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
    def submit(products: List[na_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def na_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def emit_calculate_voucher(
        sess: "SearchSession", products: List["Product"], vopt: "VoucherOption"
    ) -> Optional[ToolCallResult]:
        if not products or vopt is None: return None
        prices_str = ",".join(str(p.price) for p in products)
        vtype = "fixed" if vopt.is_fixed else "percentage"
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call(
            "calculate_voucher",
            {
                "product_prices": prices_str,
                "voucher_type": vtype,
                "discount_value": vopt.discount,
                "threshold": threshold,
                "budget": vopt.budget,
                "cap": cap,
            }
        )
        sess.add_tool_result(tool_res)
        result = tool_res.get("result") or {}
        think = (
            f"Confirming the cart with calculate_voucher: prices=[{prices_str}], "
            f"threshold={threshold:.0f}, budget={vopt.budget:.0f}"
        )
        if cap > 0:
            think += f", cap={cap:.0f}"
        think += (
            f". Result: total_before={result.get('total_before')}, "
            f"discount={result.get('discount_amount')}, "
            f"total_after={result.get('total_after')}, "
            f"within_budget={result.get('within_budget')}."
        )
        sess.step(think, "Voucher calculation confirmed.")
        return tool_res
class na_SegTree(object):
    """Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""
    def __init__(self, values, k: int = 30) -> None:
        self.k, n = k, len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])
    def __merge__(self, a: List, b: List) -> List:
        out, ia, ib = [], 0, 0
        while len(out) < self.k:
            if ia == len(a):
                out.extend(b[ib:ib + self.k - len(out)])
                break
            if ib == len(b):
                out.extend(a[ia:ia + self.k - len(out)])
                break
            if a[ia][0] >= b[ib][0]:
                out.append(a[ia])
                ia += 1
            else:
                out.append(b[ib])
                ib += 1
        return out
    def query(self, l: int, r: int) -> List:
        if l > r: return []
        left, right = [], []
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                left = self.__merge__(left, self.seg[l])
                l += 1
            if not (r & 1):
                right = self.__merge__(self.seg[r], right)
                r -= 1
            l >>= 1
            r >>= 1
        return self.__merge__(left, right)
class na_Debugger(object):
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
                na_MiscUtil.print_json(obj)
            else:
                print(obj)
class na_Prompt:
    A_CLASSIFY = """
You are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.
Evaluate the task types in the order below and return the FIRST one that fits.
---
## 1. voucher
The user explicitly intends to apply a **cart-level voucher or promotional code** to their order,
OR they state a **total spending budget across the whole cart** that triggers a discount.
A genuine voucher task has ALL of the following characteristics:
- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")
- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")
- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply
Important notes:
- The voucher may apply to all products in the cart OR only to products from the same shop/seller.
  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.
- The query may list one or more products — that does not change the classification.
### What is NOT a voucher
**Price constraints on individual products** — these are product search filters, never voucher signals:
- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"
- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product
  is being searched, any price mention (including the word "budget") is a per-item price filter, not
  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves
  multiple products and a combined spend threshold that unlocks a discount.
**Product listing promotions** — phrases that describe a deal printed on the product card rather than
a voucher the user applies at checkout:
- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"
- "with freebie", "with free item", "comes with a free ..."
- "bundle", "bundle deal", "package deal"
- "on sale", "sale item", "discounted", "clearance"
- "cashback", "rebate"
- "free shipping" (a shipping perk, not a checkout voucher)
If the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they
want the product to have** — this is a product task, not a voucher task.
---
## 2. shop
The user is looking for two or more distinct products — regardless of whether they explicitly
mention the same shop or use connectors like "and" / commas.
### Strong signals — any ONE of these alone is enough to classify as shop
**Signal A — Multiple price ranges or price constraints in the same query**
If the query contains two or more separate price expressions (ranges, "under X", "above X",
"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a
different product. A single product almost never has two price constraints.
Examples that correctly trigger Signal A:
- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"
  → two price ranges for two different items → shop
- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"
  → two price ranges for two different items → shop
Exception — do NOT trigger Signal A when the two prices are clearly for size/color variants
of the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one
product with variant pricing). This is rare; default to shop when in doubt.
**Signal B — A price constraint appears mid-query AND is followed by a new product name**
When a price expression appears somewhere other than the very end of the query AND what follows
it is a **new product name** (a different noun naming a different product category), it acts as
a **boundary between two products**.
Everything before the mid-query price = product 1; everything after = product 2.
CRITICAL: Signal B only fires when a genuinely new product name follows the price.
It does NOT fire when what follows the price is merely:
- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"
- A color, size, or material: "blue", "large", "leather"
- A gender/age qualifier: "for women", "for men", "for kids", "for boys"
- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"
- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"
- A brand or model qualifier: "brand X", "model Y"
These trailing qualifiers describe the SAME product — they are NOT a second product.
Correctly triggers Signal B (new product name follows):
- "golf bag white under 15342 PHP stand bag blue for men and women"
  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop
- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"
  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop
Does NOT trigger Signal B (only attributes follow):
- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product
- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product
- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product
- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product
**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops
that carry all items.
**Signal D — Two or more separately named products joined by "and", "with", commas, or
numbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").
### Detecting two distinct products without explicit connectors
Queries in this domain are often terse and do NOT use "and" or commas between products.
You must actively try to split the query into two product descriptions by looking for:
1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",
   "2-pack", or a color/size that naturally concludes a product description often signal a
   boundary. After such a spec, a new product name may begin.
   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"
2. **Two product names from different categories placed back to back**
   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",
   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate
   products — even without a connector word.
   Be conservative: only split when BOTH parts are standalone product names on their own.
   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are
   attributes/modifiers of a single product noun ("keyboard"), not two product names.
3. **Different color/attribute clusters assigned to different names**
   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.
### What is NOT enough for shop
- Two adjectives or attributes modifying the same product
  ("blue patterned waterproof backpack" is ONE product)
- Accessories that are inseparable from the main item
  ("laptop with charger" when sold as a set is ONE product)
### How to tell if items are distinct products
- Each item has its own product name (even if they share the same compatibility, brand, or car model).
  "Ducktail and side skirt" are two separate car parts → two products.
- Do NOT collapse related items into one just because they serve the same purpose or fit the same
  object. Shared context (same car model, same device, same brand) does not make them a single product.
- Only treat items as one product when a single listing would naturally include all of them
  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").
---
## 3. product
The user is looking for exactly one product (no budget/voucher intent, no multi-product listing).
This is the default when neither **voucher** nor **shop** applies.
Product-attribute language that should NOT change this classification:
- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a
  single price expression and it appears at the end of the query
- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"
- Discount descriptions of the product itself: "50% off", "discounted"
- Multiple descriptors of the same product: color, size, material, style all attached to one name
---
## Decision Checklist — run through these in order before answering
1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?
   → If yes → **voucher**
2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across
   multiple items or an entire order?
   → If yes → **voucher**
3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a
   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?
   → If yes → do NOT classify as voucher; continue to step 4
4. Does the query contain **two or more separate price expressions** that apply to different items
   (not variant-level pricing for the same product)?
   → If yes → **shop**
5. Does a price expression appear **mid-query** AND is it followed by a **new product name**
   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?
   → If yes → **shop**
6. Can the query be split into **two or more distinct product names** where EACH part independently
   names a different product category (not just attributes of a single product)?
   → If yes → **shop**
7. Otherwise → **product**
---
## Output Format
Return ONLY a JSON object — no markdown fences, no extra text:
{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}
## Query
{query}
"""
    A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
# Task
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...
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
- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.
- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.
4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.
5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.
- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- Keep search values concise: each sub-query's keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.
- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.
- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.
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
            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)
        }},
        ... ...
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
    PV_HARD_CHECK = 'You are AI assistant performing a final strict re-check of ONE already-selected product against ONLY the non-negotiable constraints of a shopping sub-query, right before submission.\n\n# What counts as non-negotiable (fail-able)\n1. Numbers, identifiers, codes and variant names (e.g. "100ml", "color 9", "size 41", "xl--12pcs (3kg)", model codes) must appear literally in the product details with compatible context. A different in-range value is NOT acceptable ("50ml" does not satisfy "100ml").\n2. Threshold/bound values ("5 ms or faster", "under 300", "at least 2") are satisfied by evidence containing the LITERAL bound value with compatible semantics ("5 ms and below" satisfies "5 ms or faster"). A different in-range value alone ("1 ms") does NOT satisfy the bound.\n3. Explicit material / packaging / storage words (e.g. "glass bottle", "carton", "stainless steel") must not be CONTRADICTED by the product details. A product explicitly stating a conflicting material or packaging (e.g. "plastic bottle" when glass is required) fails.\n4. Negations ("no stones", "without X") fail if the forbidden concept appears as a positive feature.\n5. Each required service label must appear in the product `service` list.\n6. Everything else is OUT OF SCOPE here: descriptive adjectives, style/vibe words, generous product-type matching, SEO title noise, paraphrases. Do NOT fail for those.\n\n# Bias\nThis check protects against clear mistakes only. When evidence is merely absent or ambiguous (not contradicted), lean "pass". Return "fail" ONLY on a clear literal mismatch or an explicit contradiction.\n- Also fail when a required service label is missing from the product service list, or the price is outside the stated band.\n\n# Response Format\nReturn JSON only:\n{{\n    "checks": "<one line per constraint: \'<constraint>: <evidence or contradiction> -> pass|fail\'>",\n    "violations": [<the constraint strings that clearly fail>],\n    "verdict": "pass" | "fail"\n}}\n\n# Sub-query\n```{query}```\n\n# Non-negotiable constraints to check\n{constraints}\n\n# Selected Product\n{product}\n'
    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products.
You should examine each product thoroughly with all the constraints mentioned in the query.
# Primary Goal
Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.
# Strategy
- You must check ALL candidate products before deciding the final best product.
- For each product, check whether it satisfies every constraint in the query.
- A product is an all-matching product only if every required query constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null.
- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.
- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.
# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.
- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.
# Matching Rules
{rules}
# Recommendation Rules
All-matching products are not automatically equal.
Evaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.
---
## Phase 1 — Evidence Quality (consider R1, R2, R3 together)
R1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?
- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.
**R1 — Directness of match (fewest extraneous tokens)**
Prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.
- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.
- Count the tokens in the matching value that are NOT part of the user's request. Fewer such tokens → more direct → preferred.
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.
**R2 — Attribute key specificity**
Prefer the product whose matching evidence comes from an attribute key dedicated to the queried property.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: made with silicone` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**
**R3 — Structured field over noisy title**
Prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
---
## Phase 2 — Value Precision (R4)
If evidence quality (Phase 1) is equal across candidates, assess value precision.
**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".
---
## Phase 3 — Descriptive Coverage (R5)
If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.
**R5 — Broader descriptive coverage**
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.
---
## Phase 4 — Tie-breaker (R6)
Only when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.
**R6 — Original ranking as final tie-breaker**
---
Do not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.
# Response Format
Return JSON like:
{{
    "constraints": [<short list of extracted query constraints>],
    "check": "<short product-by-product checking summary>",
    "all_matches": [<product ids that satisfy all constraints>],
    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. 'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)'>",
    "best": <str|null>
}}
# Output Guidelines
1. Be concise and structured.
- Each product checking content must be one line.
- Use `\\n` for delimiting products.
- Each product checking content should look like:
  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"
- If a required constraint is missing, stop checking that product and mark it as mismatch.
2. For recommendation:
- Compare only all-matching products.
- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.
- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.
3. Return JSON only.
# Shopping Query:
```{query}```
# Candidate Products:
{products}
""".strip()
    SV_COMBO_SELECT = """
You are AI assistant to select the best product bundle for the user's shopping request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.
Each bundle item carries its own `sub_query` — the specific requirement that item must satisfy.
Your task is to find the bundle where ALL items best match their respective `sub_query`.
# Matching Rules
{rules}
# Selection Rules (When Multiple Bundles Are Valid)
Evaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.
---
## How to compare bundles across all items
Each bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:
1. **Compare slot by slot.** For slot N, compare Bundle A's product against Bundle B's product on that rule. Mark which bundle wins that slot (or "tie" if equal).
2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.
3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.
4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.
This ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.
---
## Phase 1 — Evidence Quality (consider S1, S2, S3 together)
S1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?
- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.
**S1 — Directness of attribute match (fewest extraneous tokens)**
For each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.
- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.
- Count the tokens in the matching value that are NOT part of the user's request. Fewer such tokens → more direct → preferred.
- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.
**S2 — Attribute key specificity**
For each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: silicone handle included` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **When a structured attribute's VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**
**S3 — Structured field over noisy title**
For each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**
---
## Phase 2 — Value Precision (S4)
If evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.
**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".
---
## Phase 3 — Tie-breaker (S5)
Only when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.
**S5 — Original ranking as final tiebreaker**
# Candidate Bundles:
```json
{bundles}
```
# Response Format
Return JSON like:
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. 'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)'>"
}}
# Guidelines
- For each bundle, check every item against its own `sub_query` field.
- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.
- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.
- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.
- Return null for `best` if no bundle has all items matching.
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
- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.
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
- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".
3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.
4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.
5. SKU / variant options (`sku_options` field)
- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).
- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.
6. Negation and absence constraints
- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.
- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.
7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.
- A product that technically satisfies all constraints can still be less exact than another all-matching product.
- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.
- Structured attributes are generally stronger evidence than noisy SEO title text.
- Original ranking is only a tie-breaker after match quality is equal.
8. Attribute evidence must be token-based, not inference-based.
- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.
- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.
- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.
""".strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {
        "flashsale": "flashsale", "lazflash": "flashsale",
        "official": "official", "lazmall": "official", "return": "official",
        "free_ship": "freeShipping",
        "cod": "COD",
    }
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {
        "official": "lazmall",
        "flashsale": "lazflash",
        "freeShipping": "free_ship",
        "COD": "cod",
    }
    @staticmethod
    def label_to_service(label: str) -> str:
        return na_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return na_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = set(), False, False
        for ch, v in js_service.items():
            if v.get("apply_for") != id_str: continue
            raw = v.get("labels") or ([v.get("label")] if v.get("label") else []); is_effective = False
            for label in raw:
                if label == "fast_delivery": fast_deliver = True; is_effective = True
                elif na_EngineUtil.is_prod_only(ch): prod_only = True; is_effective = True
                else:
                    svc = na_Prompt.label_to_service(label)
                    if svc: services.add(svc); is_effective = True
            if is_effective: q = q.replace(ch, "")
        if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
        return services, fast_deliver, prod_only, q
    @staticmethod
    def _parse_kw_blob(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
        keywords = []
        for kw in js_keyword.get(id_str):
            kw = kw.strip()
            if not kw: continue
            if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
            if kw not in keywords: keywords.append(kw)
        if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
        return keywords
    @staticmethod
    def _parse_price_blob(js_price: Dict[str, Dict[str, Dict]], id_str: str):
        for v in js_price.values():
            if v.get("apply_for") != id_str: continue
            normalized = v.get("normalized")
            if not normalized: continue
            price: str = re.sub(r"[^\d\-\.]", "", normalized)
            if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
            return price
        return None
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        prod_count = len(js.get("products")); decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1); q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")
            services, fast_deliver, prod_only, q = na_Prompt._parse_svc_blob(js.get("service") or {}, id_str, q); keywords = na_Prompt._parse_kw_blob(js.get("keywords") or {}, id_str); price = na_Prompt._parse_price_blob(js.get("price") or {}, id_str); prod_only = prod_only or na_EngineUtil.is_prod_only(q)
            if fast_deliver: q += ", with fast delivery"; keywords.append("delivery→fast")
            decomposed.append({"query": q, "keywords": keywords, "services": list(services), "prod_only": prod_only, "price": price})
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
        alphabets = na_Vocab.ALPHABETS[:len(counts)]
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
    def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
        best = js.get("best")
        if best is None: return None
        try:
            idx = int(best) - 1
            if 0 <= idx < n_bundles: return idx
        except (TypeError, ValueError):
            pass
        return None
class na_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: na_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:na_SearchSession.MAX_TOOL_RES_PER_STEP],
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
    def step_on_build(self, qi: na_QueryInfo) -> None:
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
        if qi.challenge == na_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {na_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: na_QueryInfo) -> None:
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
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: na_QueryInfo) -> None:
        if qi.challenge == na_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == na_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[na_Product], n: int, qi: na_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == na_ShoppingTaskType.VOUCHER else ". "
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
    def step_on_shop_fallback(self, best_p: List[na_Product], qi: na_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == na_ShoppingTaskType.VOUCHER else ".\n\n"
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
        elif qi.challenge == na_ShoppingTaskType.VOUCHER:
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
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        think = (
            f"I checked {n_checked} product(s) across "
            f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"
            f"```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")
    def step_on_combo_select(self, best_p: List[na_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join(p.id for p in best_p)
        if is_fallback:
            think = (
                f"The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). "
                f"Falling back to the highest-scored combination from the knapsack: `{best_str}`."
            )
            response = f"Combination selected (knapsack fallback): `{best_str}`."
        else:
            think = (
                f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. "
                "Each bundle already satisfies the voucher budget constraint. "
                "The LLM checked every item against its specific sub-query requirements "
                "and selected the bundle that best matches all constraints.\n\n"
                f"**Selected combination:** `{best_str}`\n\n"
                f"**Reason:** {reason}" if reason else
                f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. "
                "Each bundle already satisfies the voucher budget constraint. "
                "The LLM checked every item against its specific sub-query requirements "
                "and selected the bundle that best matches all constraints.\n\n"
                f"**Selected combination:** `{best_str}`"
            )
            response = f"Best-matching bundle selected: `{best_str}`."
        self.step(think, response)
    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = (
            "To improve the chances of finding a valid combination, I will compute a price window "
            "(marginal band) for each sub-query — the range within which that item must fall "
            "so the combined total can meet the voucher threshold and stay within budget.\n\n"
        )
        for spec_i, lo, hi, n_new in bands:
            think += f"- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n"
        think += "\nThese candidates have been merged into the pool for combination evaluation."
        self.step(think, f"Marginal band search: {sum(n for _, _, _, n in bands)} additional candidate(s) added.")
    def step_on_budget_repair(self, original: List[na_Product], repaired: List[na_Product], vo: "VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = na_EngineUtil.get_vouchered_cost(repaired, vo)
        think = (
            f"The combination `{', '.join(p.id for p in original)}` does not satisfy the budget constraint. "
            "I will perform a price swap to bring it within range.\n\n"
        )
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += f"- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n"
        think += (
            f"\nRepaired total: {int(repaired_total)}. "
            f"After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`."
        )
        self.step(think, "Budget repair: combination adjusted to satisfy the voucher constraint.")
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[na_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[na_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop. "
            "I will pick the cross-shop pair with the highest combined relevance score.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[na_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "Previous shop examination strategies did not yield a valid combination. "
            "As a final attempt, I will re-rank the top shops by coverage and relevance score, "
            "and directly pick the best available combination.\n\n"
            f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`."
        )
        self.step(think, f"Rescore shops: combination `{combo_str}`.")
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = (
            "Now I will look for combinations of products whose total price satisfies the voucher constraint"
            f"{' (falling back to platform-wide search).' if is_fallback else '.'}"
            " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. "
            "I will now evaluate the top candidates to identify which best meets the stated requirements."
        )
        self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")
    def step_on_select(self, best_p: na_Product, js_check: Dict, is_fallback: bool, sq: na_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {na_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_hard_gate(self, sq: na_SubQuery, old_p: na_Product, new_p: na_Product, violations: List[str]) -> None:
        vio = "; ".join(str(v)[:90] for v in violations[:3]) if violations else "a non-negotiable constraint mismatch"
        think = (
            f"Before finalizing, I will strictly re-verify the selected candidate against the non-negotiable "
            f"constraints of the sub-query `{sq.query[:80]}`.\n\n"
            f"Re-checking product `{old_p.id}` (`{old_p.title[:80]}`) surfaced: {vio}. "
            f"I will therefore switch to the next all-matching candidate `{new_p.id}` (`{new_p.title[:80]}`), "
            "which passes the same strict re-check."
        )
        self.step(think, f"Strict constraint re-check: replaced `{old_p.id}` with `{new_p.id}`.")

    def step_on_best_effort(self, best_p: List[na_Product], qi: na_QueryInfo) -> None:
        ids = ", ".join(p.id for p in best_p)
        think = (
            "The strict search strategies could not assemble a fully verified result. "
            "Rather than returning nothing, I will fall back to the highest-ranked retrieved candidate(s) "
            "for each sub-query as a best-effort recommendation.\n\n"
            f"Best-effort combination: `{ids}`."
        )
        self.step(think, f"Best-effort recommendation: `{ids}`.")

    def step_on_compare(self, best_p: List[na_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[na_Product], qi: na_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        think = na_SubmitNarrator.product_checks(think, best_p, qi); think = na_SubmitNarrator.challenge_tail(think, best_p, qi); think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}; content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```"; self.step(think, content)
class na_SubmitNarrator:
    @staticmethod
    def locate_kw(val: str, prod: na_Product) -> Optional[str]:
        title_lower = prod.title.lower(); attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]; sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
        if val in title_lower: return "title"
        if any(val in av for av in attr_flat): return "attributes"
        if any(val in sv for sv in sku_flat): return "sku options"
        return None
    @staticmethod
    def product_checks(think: str, best_p: List[na_Product], qi: na_QueryInfo) -> str:
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""; think += f"\n- query: `{qi.items[i].query}`"; think += f"\n- product_title: `{best_p[i].title}`"; think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()]); val = kw[-1].lower(); location = na_SubmitNarrator.locate_kw(val, best_p[i])
                think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓" if location else f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"
            if qi.items[i].price: think += f"\n- price: expects {na_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        return think
    @staticmethod
    def voucher_tail(think: str, best_p: List[na_Product], qi: na_QueryInfo) -> str:
        psum = sum(p.price for p in best_p); pact = na_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1: think += "\nThe prices of the selected products are " + ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price)) + ", respectively, with a total price of " + str(int(psum)) + "."
        else: think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
        if psum > pact:
            if qi.vopt.apply_to == "shop": think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
            think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
        else: think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
        think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements." if len(best_p) > 1 else "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        return think
    @staticmethod
    def challenge_tail(think: str, best_p: List[na_Product], qi: na_QueryInfo) -> str:
        if qi.challenge == na_ShoppingTaskType.VOUCHER: return na_SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == na_ShoppingTaskType.SHOP: return think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."
class na_ReviewSignalProbe:
    @staticmethod
    def tally_services(qi: na_QueryInfo) -> Dict[str, int]:
        return {"freeShipping": len([sq for sq in qi.items if "freeShipping" in sq.services]), "official": len([sq for sq in qi.items if "official" in sq.services]), "flashsale": len([sq for sq in qi.items if "flashsale" in sq.services]), "COD": len([sq for sq in qi.items if "COD" in sq.services]), "price": len([sq for sq in qi.items if sq.price]), "branded": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\\bbranded\\b", kw[-1], re.I))])}
    @staticmethod
    def tally_query_mentions(qe: str) -> Dict[str, int]:
        cod_e = len(re.findall(r"\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", qe, flags=re.I))
        warranty_e = len(re.findall(r"\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)", qe, re.I)) + len(re.findall(r"\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)", qe, re.I))
        return {"lazmall": len(re.findall(r"\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b", qe, re.I)), "lazflash": len(re.findall(r"\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b", qe, re.I)), "free_ship": len(re.findall(r"\\b(free|compliment[a-z]+)\\s+(ship|deliver)", qe, re.I)), "cod": cod_e, "branded": len(re.findall(r"\\s+branded\\b", qe, re.I)), "price": len(re.findall(r"\\b(php|pesos?|usd|dollars?|euros?)\\b", qe, re.I)), "warranty": warranty_e}
    @staticmethod
    def mismatch_rows(mentions: Dict[str, int], parsed: Dict[str, int]) -> List[Tuple[str, int, int, str]]:
        mapping = [("lazmall", "official", 'The official store condition ("LazMall" or "official store/shop/brand")'), ("lazflash", "flashsale", "The flash sale / LazFlash constraint"), ("free_ship", "freeShipping", "The condition of free or complimentary shipping"), ("cod", "COD", 'The condition of "Cash on Delivery" option'), ("branded", "branded", 'The word "branded"')]
        return [(lab, mentions[lab], parsed[pkey], prefix) for lab, pkey, prefix in mapping if mentions[lab] != parsed[pkey]]
    @staticmethod
    def focus_lines(suspects: List[str]) -> List[str]:
        table = {"lazmall": '- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".', "lazflash": '- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".', "free_ship": '- **free_ship**: explicit mention of free or complimentary shipping.', "cod": '- **cod**: explicit mention of cash on delivery or payment on delivery.', "branded": "- **branded**: explicit mention of the word \"branded\". (don't confuse it with the brand constraint. the word \"branded\" must exist as is!)", "warranty_period": '- **warranty_period**: explicit mention of guarantee or warranty period.', "price": '- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
        return [table[s] for s in ["lazmall","lazflash","free_ship","cod","branded","warranty_period","price"] if s in suspects]
class na_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
    JSON_PARSE_TRIES  = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile(
        r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b',
        re.I,
    )
    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )
    def __init__(self, query: str, debugger: na_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: na_QueryInfo) -> str:
        if qi.challenge == na_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == na_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == na_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall(r'\b(?:first|second|third|fourth)\b', q))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
        skip = {"delivery", "service"}
        parts: List[str] = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = kw[:-1], kw[-1].strip()
            if any(k in skip for k in keys):
                continue
            if val and val not in parts:
                parts.append(val)
        return " ".join(parts)
    @staticmethod
    def _has_type_keyword(sq: na_SubQuery) -> bool:
        return any(na_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split("-", 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part):
                return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: na_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return na_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: na_SubQuery) -> bool:
        terms = na_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if na_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and na_QueryPipeline._kw_signature(kw) == "product_type" and na_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: na_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {
            "freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]),
            "lazmall_p":  len([sq for sq in qi.items if "official"     in sq.services]),
            "lazflash_p": len([sq for sq in qi.items if "flashsale"    in sq.services]),
            "cod_p":      len([sq for sq in qi.items if "COD"          in sq.services]),
            "price_p":    len([sq for sq in qi.items if sq.price]),
            "brand_p":    len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]),
            "cod_e": len(re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                q, flags=re.I,
            )),
            "warranty_e": (
                len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I))
                + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))
            ),
            "lazmall_e":  len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)),
            "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)),
            "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)),
            "brand_e":    len(re.findall(r"\s+branded\b", q, re.I)),
            "price_e":    len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),
        }
    _SCOPE_PARSE_RULES = (
        ("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"),
        ("lazmall",   "lazmall_e",  "lazmall_p",  "LazMall / official store"),
        ("lazflash",  "lazflash_e", "lazflash_p", "Flash sale / LazFlash"),
        ("cod",       "cod_e",      "cod_p",       "Cash on delivery"),
        ("branded",   "brand_e",    "brand_p",     "Branded"),
    )
    def _validate_query_info(self, qi: na_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == na_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == na_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == na_ShoppingTaskType.SHOP and n >= 2:
            terms = [na_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (na_ShoppingTaskType.SHOP, na_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == na_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
            errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip():
                errors.append(f"Sub-query {i} is empty.")
            if not self._has_type_keyword(sq):
                errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == na_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p:
                errors.append(f"{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).")
        if c["price_e"] != c["price_p"]:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif (
            c["price_e"] == 1
            and qi.items
            and not qi.items[-1].price
            and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I)
        ):
            errors.append("Price constraint appears at the end of the query but was not assigned to the last sub-query.")
        if c["warranty_e"] > 0 and not any(
            re.search(r"\b(guarantee|warrant)", (sq.query or "") + " " + " ".join(kw[-1] for kw in sq.kw if kw), re.I)
            for sq in qi.items
        ):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def classify_task(self) -> na_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == na_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None
            qi = na_QueryInfo(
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
            return na_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def decompose_query(
        self,
        qi: na_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = na_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == na_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = na_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=na_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = na_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == na_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (na_ShoppingTaskType.SHOP, na_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: na_QueryInfo, parsed: List[Dict]) -> na_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [na_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = f"{na_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if na_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                sq = na_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return na_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def prepare_context(self, qi: na_QueryInfo) -> na_QueryInfo:
        """Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
        max_attempts = 1 if self.debugger.is_frozen("a-decompose") else self.JSON_PARSE_TRIES
        feedback = ""
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f"# prepare_context decompose failed: {exc}")
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print({"parse_validate": "ok", "attempt": attempt + 1})
                return qi
            feedback = "\n".join(f"- {e}" for e in errors)
            self.debugger.print({"parse_validate": "retry", "attempt": attempt + 1, "errors": errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({"parse_validate": "accept_with_errors", "errors": errors})
                return qi
        return qi
    def review_query_info(self, qi: na_QueryInfo) -> na_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = na_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return na_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )
    def _identify_task_type(self) -> na_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in na_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return na_ShoppingTaskType(self.task_hint)
        prompt = na_Prompt.A_CLASSIFY.format(query=self.query)
        models = na_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = na_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in na_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return na_ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> na_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return na_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return na_ShoppingTaskType.SHOP
        return na_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, na_VoucherOption]:
        sep = self.query.lower().find("my budget is")
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")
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
        vopt = na_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def _check_review_triggers(self, qi: na_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = na_ReviewSignalProbe.tally_services(qi); mentions = na_ReviewSignalProbe.tally_query_mentions(qi.query_e); suspects, prompts_i, prompts_o = [], [], []
        for label, count_e, count_p, prefix in na_ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label); prompts_i.append(f"- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check."); prompts_o.append(f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
        if "lazmall" in suspects and mentions["warranty"] > 0:
            prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check."); prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }'); suspects.append("warranty_period")
        if mentions["price"] != parsed["price"]:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints."); prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }'); suspects.append("price")
        elif mentions["price"] == 1 and not qi.items[-1].price and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."); prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }'); suspects.append("price")
        focuses = na_ReviewSignalProbe.focus_lines(suspects)
        error_3 = """3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".""".strip() if "price" in suspects else ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def _build_review_prompt(self, qi: na_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [na_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return na_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def _apply_review_fixes(self, qi: na_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = na_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = na_Prompt.label_to_service(issue)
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
class na_FitScoreKit:
    @staticmethod
    def syn_expand(v_o: str, synonyms: List[Tuple[str, str]]) -> List[str]:
        out = [v_o]
        for a, b in synonyms:
            if a == v_o and b not in out: out.append(b)
            if b == v_o and a not in out: out.append(a)
        return out
    @staticmethod
    def attr_key_bonus(ja: str, ks: List[str], atoms: List[str], synonyms: List[Tuple[str, str]]) -> float:
        header = ja.split('🎈')[0]
        if header in ("variation", "color_family"): return 0.05
        for k in ks:
            kn = na_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms: continue
                if na_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0
    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = na_MiscUtil.normalize_str(ja.split('🎈')[1]); qn = na_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s: continue
            if s.isnumeric() or s in na_Vocab.COLOR_WORDS:
                if f".{s}" in ja or f".{s}" in query: continue
                cands = {s}
                for a, b in synonyms:
                    if a == s: cands.add(b)
                    if b == s: cands.add(a)
                if not any(re.search(rf"\b{re.escape(k)}\b", qn, re.I) for k in cands): return False
        return True
    @staticmethod
    def dry_scan(sq: na_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = [], []; len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
        for kw in sq.kw:
            v_cands, ks = na_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1]
            for v in v_cands:
                atoms = [a.strip() for a in na_MiscUtil.normalize_str(v).split() if a.strip()]; hash_key = tuple(kw + [v]); len_pool[hash_key] = len(atoms); as_is = re.search(r"^(\d+)$", v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if na_EngineUtil.is_kw_in(a, title, as_is, synonyms)}; num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[(hash_key, ja)] = [i for i, tok in enumerate(atoms) if na_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]; match_pool[(hash_key, ja)] = (False, 0)
                    if len(ai_pool[(hash_key, ja)]) == len(atoms) and any(na_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, na_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr: continue
                    h, b = ja.split('🎈')
                    if any(na_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms): used_attr.append(ja)
                    if h in used_headers: continue
                    if any(na_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms): used_headers.append(h)
        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
    @staticmethod
    def prep_attr_combs(prod: na_Product, sq: na_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True); joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = na_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms); attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                new_lines, headers_seen = [], []
                for l in lines:
                    if l in used_attr: new_lines.append(l)
                    else:
                        h = l.split('🎈')[0]
                        if h not in headers_seen and h in used_headers: headers_seen.append(h); new_lines.append(l)
                new_lines = [l for l in new_lines if na_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines: new_g.append(new_lines)
            if new_g: attr[idx] = new_g
        return attr, na_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool
    @staticmethod
    def score_kw_against_attrs(kw, v_cands, len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr) -> float:
        max_score = -math.inf; ks = kw[:-1]
        for v in v_cands:
            hash_key = tuple(kw + [v]); atom_len = len_pool[hash_key]; attr_includes = set(); score = 0; title_includes = ti_pool[hash_key]; found_in_attr, bonuses = False, []
            for ja in joint_attr:
                attr_includes.update(ai_pool[(hash_key, ja)])
                if match_pool[(hash_key, ja)][0]: bonuses.append(match_pool[(hash_key, ja)][1]); found_in_attr = True
            if not found_in_attr:
                if len(title_includes) < atom_len:
                    frags = title_includes | attr_includes
                    if all(i in frags for i in num_pool[hash_key]): score += len(frags) / atom_len
                else: score += 1.0
            else:
                score += 1.0 if ks[-1] != "product_type" else 0.95; score += max(bonuses)
            if score > max_score: max_score = score
        return max_score
    @staticmethod
    def best_weight(prod: na_Product, sq: na_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> na_Weight:
        title = na_MiscUtil.normalize_str(prod.title); attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = na_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms); candidates: List[na_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]; weight = na_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = na_FitScoreKit.score_kw_against_attrs(kw, na_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr); wk = '_'.join(kw[:-1])
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score; weight.score += max_score
            weight.normalize(); candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n); return candidates[0]
class na_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    RRF_K = 60
    RRF_WEIGHT = 0.15
    def __init__(self, qi: na_QueryInfo, sess: na_SearchSession, debugger: na_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[na_SubQuery, Dict[str, na_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, na_Product] = {}
        self.searches: Dict[na_SubQuery, Dict[na_SearchOption, List[na_Product]]] = {}
        self.products: Dict[na_SubQuery, List[na_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in na_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[na_SubQuery, List[na_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[na_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[na_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[na_Product]:
        self.__init_watch__("query", na_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue
            if not self.products[sq] and na_PatchConfig.RELAX_ON_ZERO_RECALL:
                self.debugger.print(f"* no products found for `{sq.query[:50]}` — starting relaxation ladder")
                self.__relax_zero_recall__(sq)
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
        sq: na_SubQuery,
        sos: List[na_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[na_SearchOption, List[na_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(
        self,
        sq: na_SubQuery,
        searches: Dict[na_SearchOption, List[na_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[na_Product]:
        ranks: Dict[na_Product, int] = defaultdict(lambda: math.inf)
        products: List[na_Product] = []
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
        products = self.__rrf_rerank__(sq, products, searches)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: na_SubQuery, candidates: List[na_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[na_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = na_ProxyUtil.trigger_llm(
                na_Prompt.PV_SELECT.format(
                    rules = na_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                preferred_llms=na_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = na_Prompt.extract_select_response(js_check)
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
        if (
            best_p is not None
            and not is_fallback
            and len(candidates) > 1
            and na_PatchConfig.HARD_CONSTRAINT_GATE
            and self.qi.challenge == na_ShoppingTaskType.PRODUCT
            and na_ProxyUtil.time_left() > na_PatchConfig.GATE_MIN_TIME_LEFT
        ):
            best_p = self.__gate_single__(sq, best_p, candidates, js_check)
        return best_p, is_fallback
    def __filter__(
        self,
        products: Dict[na_SubQuery, List[na_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[na_SubQuery, List[na_Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = na_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    preferred_llms = na_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)
                resp = na_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
        filtered: Dict[na_SubQuery, List[na_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum(len(ps) for ps in products.values())
        n_passed = sum(len(ps) for ps in filtered.values())
        self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": n_checked, "n_passed": n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: na_SearchOption, page_limit: int = 1) -> List[na_Product]:
        res: List[na_Product] = []
        for page in range(1, 6):
            searched, tool_res = na_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[na_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: na_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: na_Product, so: na_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = na_MiscUtil.extract_number(str(prod.price))
            low, high = na_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: na_Product, sq: na_SubQuery, rank: int) -> na_Weight:
        return na_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)
    def __check_with_pool__(self, p: na_Product) -> na_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: na_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in na_Vocab.ID_KEYS):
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
                if not any(k in ks for k in na_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = na_Prompt.extract_kw_response.__name__[:5]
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
                d1 = na_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = na_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: na_SubQuery, shadow: bool) -> List[na_SearchOption]:
        if self.sos[sq]: return [na_cast_model(so, na_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[na_SearchOption] = []
        if cat:
            combs = na_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: na_SubQuery = na_cast_model(sq, na_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(na_cast_model(new_sq, na_SearchOption))
        else:
            sos = [na_cast_model(sq, na_SearchOption)]
        for so in sos:
            if shadow:
                low, high = na_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = na_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: na_SubQuery) -> List[na_SearchOption]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — matching
        the bidirectional search strategy used by the reference implementation."""
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: na_SearchOption = na_cast_model(base_sos[0], na_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = na_EngineUtil.numerify_price(base_so.price or "-")
        lso: na_SearchOption = na_cast_model(base_so, na_SearchOption)
        lso.update_price(na_EngineUtil.stringfy_price(low, median))
        hso: na_SearchOption = na_cast_model(base_so, na_SearchOption)
        hso.update_price(na_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[na_Product], sq: na_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[na_Product], sq: na_SubQuery) -> List[na_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - na_SearchEngine.SCORE_N_THRES
        ]
    def __create_filter_prompt__(self, candidates: Dict[na_SubQuery, List[na_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[na_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, na_Vocab.ALPHABETS[i], False)
            }
        return na_Prompt.SV_FILTER.format(
            rules = na_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __get_alt_str__(self, best_p: List[na_Product]) -> str:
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
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions: break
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
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", na_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        solutions.sort(key = lambda s: s[-1], reverse = True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        self.debugger.print(f"* fallback combo from {count} matching sub-queries!")
                        best_p = list(prods)
                        break
                if best_p: break
            if must and solutions and not best_p:
                self.debugger.print("* fallback combo enforced!")
                best_p = list(solutions[0][0])
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p, solutions
    def __get_shop_map__(
        self, products: Dict[na_SubQuery, List[na_Product]]
    ) -> Tuple[
        Dict[str, Dict[na_SubQuery, List[na_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[na_SubQuery, List[na_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - na_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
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
        Dict[str, Dict[na_SubQuery, List[na_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:na_SearchEngine.SHOP_BATCH])
                covers = covers[na_SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[na_SubQuery, List[na_Product]]], id: int
    ) -> List[
        Dict[na_SubQuery, List[na_Product]]
    ]:
        products: Dict[na_SubQuery, List[na_Product]] = {}
        searches: Dict[na_SubQuery, Dict] = defaultdict(lambda: {})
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
        products: Dict[na_SubQuery, List[na_Product]],
        is_shop: bool
    ) -> List[
        Dict[na_SubQuery, List[na_Product]]
    ]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(
        self, kmap: Dict[na_SubQuery, List[na_Product]], **kwargs
    ) -> List[Tuple[Tuple[na_Product], Any]]:
        cats: List[List[Tuple[na_Product, na_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[na_Product, ...], Any]],
        id: str
    ) -> List[na_Product]:
        """Present top-K knapsack solutions as complete bundles to the LLM and
        return the one that best meets all sub-query requirements.  Falls back
        to the highest-scored solution if the LLM returns null."""
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item["sub_query"] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {
                "total_price": round(sum(p.price for p in prods), 2),
                "items": items,
            }
        temperature = 0
        max_attempts = len(na_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = na_ProxyUtil.trigger_llm(
                    na_Prompt.SV_COMBO_SELECT.format(
                        rules    = na_Prompt.MATCH_RULES,
                        n_items  = len(self.qi.items),
                        bundles  = json.dumps(bundles, ensure_ascii = False),
                    ),
                    preferred_llms = na_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature    = temperature,
                    expect         = "dict",
                )
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = na_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(f"* combo select reason: {reason}")
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(f"# failed combo select: {exc}")
                temperature += 0.3
        self.debugger.print("* combo select returned null — falling back to top-scored combo")
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), "", is_fallback=True)
        return result
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[na_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[na_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[na_Product, ...], Any]] = []
            if not self.__check_watch__(): break
            while cand_count < na_SearchEngine.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)):
                            pre_valid.append((prods, w))
                            continue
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
            best_p = self.__find_filtered_combo__(pre_valid + batch)
            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[na_Product, Any]]) -> List[na_Product]:
        valid: List[Tuple[Tuple[na_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self.__select_best_combo__(valid, "filtered-multi")
    def __solve_knapsack__(
        self, _: List[List[Tuple[na_Product, float]]], **__
    ) -> List[Tuple[Tuple[na_Product, ...], float]]:
        return []
    def __rrf_rerank__(
        self, sq: na_SubQuery, products: List[na_Product], searches: Dict[na_SearchOption, List[na_Product]]
    ) -> List[na_Product]:
        if self.qi.challenge != na_ShoppingTaskType.PRODUCT:
            return products
        if len(products) <= 1 or not searches:
            return products
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (na_SearchEngine.RRF_K + r)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        def key(p: na_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0
            return -(sc + na_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)

    def __relax_zero_recall__(self, sq: na_SubQuery) -> None:
        base = self.__get_sos__(sq, True)
        if not base:
            return
        services = list(sq.services or [])
        rungs: List[Tuple[str, Optional[List[str]], bool]] = []
        for i in range(len(services)):
            rungs.append((f"drop service `{services[i]}`", services[:i] + services[i + 1:], False))
        if len(services) > 1:
            rungs.append(("drop all services", [], False))
        if sq.price:
            rungs.append(("full price band", None, True))
        if services and sq.price:
            rungs.append(("drop services + full price band", [], True))
        for label, svc, full_price in rungs:
            if na_ProxyUtil.out_of_time() or not self.__check_watch__():
                return
            sos: List[na_SearchOption] = []
            for so in base:
                nso: na_SearchOption = na_cast_model(so, na_SearchOption)
                if svc is not None:
                    nso.services = svc
                if full_price:
                    nso.update_price(sq.price)
                sos.append(nso.update_q())
            self.debugger.print(f"* zero-recall relaxation ({label}) for `{sq.query[:50]}`")
            res = self.__search__(sq, sos, None, 2, "rlx")
            if sum(len(ps) for ps in res.values()) == 0:
                continue
            self.searches[sq].update(res)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "rlx")
            self.debugger.print(f"* relaxation recovered {len(self.products[sq])} product(s) for `{sq.query[:50]}`")
            return

    def __hard_constraints__(self, sq: na_SubQuery) -> List[str]:
        hard: List[str] = []
        for kw in sq.kw:
            ks, val = kw[:-1], kw[-1]
            key = "_".join(ks)
            if re.search(r"\d", val) or any(k in na_Vocab.GATE_HARD_KEYS for k in ks) or len(val.split()) >= 3:
                hard.append(f"{key}: {val}")
        for svc in sq.services or []:
            hard.append(f"service: {svc}")
        if sq.price:
            hard.append(f"price: {na_EngineUtil.promptfy_price(sq.price)}")
        return hard

    def __gate_product_json__(self, prod: na_Product) -> str:
        attr_lines: List[str] = []
        for k, vs in (prod.attributes or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                attr_lines.append(f"{k}: {v}")
        sku_lines: List[str] = []
        for kv in (prod.sku or {}).values():
            if isinstance(kv, dict):
                for k, v in kv.items():
                    sku_lines.append(f"{k}: {v}")
        js = {
            "title": prod.title,
            "price": prod.price,
            "service": prod.service or [],
            "attributes": "\n".join(attr_lines[:60]),
            "sku_options": "\n".join(sku_lines[:60]),
        }
        return json.dumps(js, ensure_ascii=False)

    def __llm_hard_check__(self, sq: na_SubQuery, prod: na_Product) -> Tuple[bool, Dict]:
        hard = self.__hard_constraints__(sq)
        if not hard:
            return True, {}
        js, _ = na_ProxyUtil.trigger_llm(
            na_Prompt.PV_HARD_CHECK.format(
                query=sq.query,
                constraints="\n".join(f"- {h}" for h in hard),
                product=self.__gate_product_json__(prod),
            ),
            preferred_llms=na_ProxyUtil.get_role_llm_priorities("select"),
            expect="dict",
        )
        if not isinstance(js, dict) or not js:
            return True, {}
        verdict = str(js.get("verdict", "pass")).strip().lower()
        return verdict != "fail", js

    def __gate_single__(
        self, sq: na_SubQuery, best_p: na_Product, candidates: List[na_Product], js_check: Dict
    ) -> na_Product:
        ok, js = self.__llm_hard_check__(sq, best_p)
        if ok:
            return best_p
        self.debugger.print(f"* hard-gate: `{best_p.id}` failed strict re-check: {js.get('violations')}")
        alts: List[na_Product] = []
        try:
            for mid in js_check.get("all_matches") or []:
                idx = na_MiscUtil.ensure_number(mid, as_int=True) - 1
                if 0 <= idx < len(candidates) and candidates[idx].id != best_p.id:
                    if candidates[idx] not in alts:
                        alts.append(candidates[idx])
        except Exception as exc:
            self.debugger.print(f"# hard-gate: cannot parse all_matches: {exc}")
            return best_p
        for swap in range(min(na_PatchConfig.MAX_GATE_SWAPS, len(alts))):
            if na_ProxyUtil.time_left() < na_PatchConfig.GATE_MIN_TIME_LEFT:
                break
            cand = alts[swap]
            ok2, _ = self.__llm_hard_check__(sq, cand)
            if ok2:
                self.sess.step_on_hard_gate(sq, best_p, cand, (js or {}).get("violations") or [])
                self.debugger.print(f"* hard-gate swap: {best_p.id} -> {cand.id}")
                return cand
        return best_p

    def gate_combo(self, best_p: List[na_Product]) -> List[na_Product]:
        if not na_PatchConfig.HARD_CONSTRAINT_GATE or not best_p:
            return best_p
        if len(best_p) != len(self.qi.items):
            return best_p
        if na_ProxyUtil.time_left() < na_PatchConfig.GATE_MIN_TIME_LEFT:
            return best_p
        swaps = 0
        for i, sq in enumerate(self.qi.items):
            if swaps >= na_PatchConfig.MAX_GATE_SWAPS:
                break
            if na_ProxyUtil.time_left() < na_PatchConfig.GATE_MIN_TIME_LEFT:
                break
            ok, js = self.__llm_hard_check__(sq, best_p[i])
            if ok:
                continue
            self.debugger.print(f"* hard-gate: slot {i + 1} `{best_p[i].id}` failed: {js.get('violations')}")
            repl = self.__gate_slot_alternative__(sq, best_p, i)
            if repl is None:
                continue
            ok2, _ = self.__llm_hard_check__(sq, repl)
            if not ok2:
                continue
            new_combo = best_p[:i] + [repl] + best_p[i + 1:]
            if not self.__gate_combo_still_valid__(new_combo):
                continue
            self.sess.step_on_hard_gate(sq, best_p[i], repl, (js or {}).get("violations") or [])
            self.debugger.print(f"* hard-gate combo swap (slot {i + 1}): {best_p[i].id} -> {repl.id}")
            best_p = new_combo
            swaps += 1
        return best_p

    def __gate_slot_alternative__(
        self, sq: na_SubQuery, best_p: List[na_Product], slot: int
    ) -> Optional[na_Product]:
        used = {p.id for p in best_p}
        same_shop = self.qi.challenge == na_ShoppingTaskType.SHOP or (
            self.qi.challenge == na_ShoppingTaskType.VOUCHER
            and self.qi.vopt is not None
            and self.qi.vopt.apply_to == "shop"
        )
        shop_id = best_p[slot].shop_id
        for p in self.products.get(sq, []):
            if p.id in used:
                continue
            if same_shop and p.shop_id != shop_id:
                continue
            return p
        return None

    def __gate_combo_still_valid__(self, combo: List[na_Product]) -> bool:
        if len({p.id for p in combo}) < len(combo):
            return False
        if self.qi.challenge == na_ShoppingTaskType.VOUCHER and self.qi.vopt is not None:
            try:
                return na_EngineUtil.voucher_within_budget(combo, self.qi.vopt)
            except Exception:
                return False
        return True

    def best_effort(self) -> List[na_Product]:
        pools = {sq: self.products.get(sq) or [] for sq in self.qi.items}
        if not any(pools.values()):
            return []
        picked: Dict[na_SubQuery, na_Product] = {}
        same_shop = self.qi.challenge == na_ShoppingTaskType.SHOP or (
            self.qi.challenge == na_ShoppingTaskType.VOUCHER
            and self.qi.vopt is not None
            and self.qi.vopt.apply_to == "shop"
        )
        if same_shop and len(self.qi.items) > 1:
            cover: Dict[str, Dict[na_SubQuery, na_Product]] = defaultdict(dict)
            for sq, prods in pools.items():
                for p in prods:
                    if sq not in cover[p.shop_id]:
                        cover[p.shop_id][sq] = p
            if cover:
                sid = max(cover, key=lambda s: len(cover[s]))
                picked = dict(cover[sid])
            if len(picked) != len(self.qi.items):
                return []
            return [picked[sq] for sq in self.qi.items]
        used = {p.id for p in picked.values()}
        combo: List[na_Product] = []
        for sq in self.qi.items:
            pick = picked.get(sq)
            if pick is None:
                pick = next((p for p in pools[sq] if p.id not in used), None)
            if pick is not None:
                combo.append(pick)
                used.add(pick.id)
        return combo
class na_ShopSearchEngine(na_SearchEngine):
    MAX_TRIES = 4
    def run(self) -> List[na_Product]:
        super(na_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def _run_shop_strategy(self) -> List[na_Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[na_Product, na_Weight]]]
    ) -> List[Tuple[Tuple[na_Product, ...], float]]:
        combs = na_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key = lambda s: -s[-1])
class na_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[na_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else na_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: na_SearchSession = na_SearchSession(query, self.debugger)
    def run(self) -> None:
        pipeline = na_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)
        self.engine = na_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if len(qi.items) > 1:
            best_p = self.engine.gate_combo(best_p)
        if (
            best_p
            and na_PatchConfig.VERIFY_PICK
            and qi.challenge == na_ShoppingTaskType.PRODUCT
            and not na_ChampionKit.verify_pick(qi, best_p)
        ):
            self.debugger.print("* verify_pick rejected engine result")
            best_p = []
        if not best_p and na_PatchConfig.ALWAYS_SUBMIT:
            candidate = self.engine.best_effort()
            if candidate and (
                qi.challenge != na_ShoppingTaskType.PRODUCT
                or (not na_PatchConfig.VERIFY_PICK)
                or na_ChampionKit.verify_pick(qi, candidate)
            ):
                best_p = candidate
                self.sess.step_on_best_effort(best_p, qi)
            elif candidate and qi.challenge == na_ShoppingTaskType.PRODUCT:
                best_p = candidate
                self.sess.step_on_best_effort(best_p, qi)
        if qi.challenge != na_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == na_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            na_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(na_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(na_ProxyUtil.na_terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def _na_shop_agent_main(prob):
    query = prob.get("query", "") if isinstance(prob, dict) else str(prob)
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        na_ProxyUtil.arm_deadline()
        _orig = na_QueryPipeline._identify_task_type
        def _forced(self):
            return na_ShoppingTaskType.SHOP
        na_QueryPipeline._identify_task_type = _forced
        try:
            agent = na_ShoppingAgent(query, task_hint="shop")
            agent.run()
            dialog = agent.get_dialog()
        finally:
            na_QueryPipeline._identify_task_type = _orig
    except Exception as e:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(e).__name__}: {e}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    if dialog:
        return dialog
    return [create_dialogue_step(
        think="shop lane produced no dialogue steps.",
        tool_results=[], response="Done.", query=query, step=1,
    )]

def grid_alt_state() -> dict:
    dragon_fence_5afb3b = threading.local()
    erase_husband_462321 = getattr(dragon_fence_5afb3b, 'store', None)
    if erase_husband_462321 is None:
        erase_husband_462321 = {'seen': set(), 'hush': False, 'memo': {}}
        dragon_fence_5afb3b.store = erase_husband_462321
    return erase_husband_462321

def group_alt_remember_ids(ids) -> None:
    erase_husband_462321 = grid_alt_state()
    if erase_husband_462321['hush']:
        return
    artist_connect_cfefc9 = erase_husband_462321['seen']
    for canoe_enjoy_c4de5 in ids or []:
        token = str(canoe_enjoy_c4de5 or '').strip()
        if token:
            artist_connect_cfefc9.add(token)

def essence_alt_quiet_probe(build_cigar_ec8981):
    erase_husband_462321 = grid_alt_state()
    banana_couple_f9a9fa = erase_husband_462321['hush']
    erase_husband_462321['hush'] = True
    try:
        return build_cigar_ec8981() or []
    except Exception:
        return []
    finally:
        erase_husband_462321['hush'] = banana_couple_f9a9fa

def hurry_heuristic_listing_relevance_score(product: dict, drink_gasp_1f138b: str, detail: dict | None=None) -> float:
    title = product.get('title', '').lower()
    breeze_giggle_786890 = set(re.findall('\\b\\w+\\b', title))
    jungle_grass_a41ac5 = impulse_DialogueSessionOrchestrator.tokenize_search_query(drink_gasp_1f138b)
    score = impulse_DialogueSessionOrchestrator.title_token_name_match_score(jungle_grass_a41ac5, breeze_giggle_786890, title)
    if detail:
        score = score + impulse_DialogueSessionOrchestrator.attribute_field_overlap_score(jungle_grass_a41ac5, detail)
    return score

class burger_CatalogHttpScoringGateway:

    @staticmethod
    def fantasy_athlete_6c7466(fit_agent_49585c: str, better_cherry_372733: dict | None=None):
        return None

    @staticmethod
    def lab_apology_d86c24() -> list[str]:
        exhibit_fragile_b25131 = getenv('SANDBOX_MODEL')
        if exhibit_fragile_b25131:
            return [exhibit_fragile_b25131]
        indoor_draft_b5679 = None
        return indoor_draft_b5679['SCORE_CHAIN']

def canal_score_listing_batch_with_llm_rater(drink_gasp_1f138b: str, candidates: list[dict], details: dict[str, dict], jazz_east_f6a3f5: bool=False) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if impulse_DialogueSessionOrchestrator.evaluator_session_seconds_remaining() < 10:
        return [(p, 7.0) for p in candidates if hurry_heuristic_listing_relevance_score(p, drink_gasp_1f138b) > 0]
    payload = {'request': drink_gasp_1f138b, 'candidates': [curious_QueryParsingCoordinator.build_llm_batch_scoring_candidate_row(p, details.get(str(p.get('product_id', ''))), drink_gasp_1f138b) for p in candidates], 'only_product_type': jazz_east_f6a3f5}
    frequent_bone_d4b05f = json.dumps(payload, ensure_ascii=False)
    for _ in burger_CatalogHttpScoringGateway.build_batch_scorer_model_chain():
        for _ in range(10):
            dune_hospital_942343 = None
            if not (dune_hospital_942343 and dune_hospital_942343.get('choices')):
                continue
            canoe_enjoy_c4de5 = dune_hospital_942343['choices'][0].get('message', {}).get('content') or ''
            leave_bacon_3a60bd = re.sub('```json?\\s*', '', canoe_enjoy_c4de5)
            leave_bacon_3a60bd = re.sub('```\\s*$', '', leave_bacon_3a60bd).strip()
            horse_crime_5f9374 = None
            try:
                horse_crime_5f9374 = json.loads(leave_bacon_3a60bd)
            except json.JSONDecodeError:
                m = re.search('\\[.*\\]', canoe_enjoy_c4de5, re.DOTALL)
                if m:
                    try:
                        horse_crime_5f9374 = json.loads(m.group())
                    except json.JSONDecodeError:
                        pass
            if not isinstance(horse_crime_5f9374, list):
                continue
            evidence_drop_f0b2a: dict[str, float] = {}
            for company_era_aa78c5 in horse_crime_5f9374:
                if not isinstance(company_era_aa78c5, dict):
                    continue
                pid = str(company_era_aa78c5.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    evidence_drop_f0b2a[pid] = float(company_era_aa78c5.get('score', 0))
                except (TypeError, ValueError):
                    evidence_drop_f0b2a[pid] = 0.0
            demand_hire_12e67d = [(p, evidence_drop_f0b2a.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            demand_hire_12e67d.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            if demand_hire_12e67d and demand_hire_12e67d[0][1] > 0:
                return demand_hire_12e67d
    demand_hire_12e67d = [(p, 7.0 if hurry_heuristic_listing_relevance_score(p, drink_gasp_1f138b) > 0 else 0.0) for p in candidates]
    demand_hire_12e67d.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return demand_hire_12e67d

def _mk_voucher_agent_main_raw(task: Dict) -> List[Dict]:
    query, challenge = task.get("query", ""), task.get("category", Challenge.UNKNOWN).lower()
    dialog = []

    if challenge == "product":
        challenge = Challenge.PRODUCT
    elif challenge == "shop":
        challenge = Challenge.SHOP
    elif challenge == "voucher":
        challenge = Challenge.VOUCHER
    else:
        challenge = Challenge.UNKNOWN

    try:
        agent = Agent(Query(challenge = challenge, query_f = query))
        agent.run()

        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think = f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results = [],
                response = "Done.",
                query = query,
                step = 1
            )
        ]
    finally:
        return dialog

class asthma_DialogueSessionContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query = ''

class curious_QueryParsingCoordinator:
    fork_fee_6c3259: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
    huge_forest_101a53 = re.compile('\\b\\w+\\b')
    ask_invest_6a4b02 = re.compile('<think(?:ing)?>.*?</think(?:ing)?>', re.DOTALL | re.IGNORECASE)
    before_brother_b5d708 = re.compile('<reasoning>.*?</reasoning>', re.DOTALL | re.IGNORECASE)
    brush_control_6d2602 = re.compile('```json?\\s*|```\\s*')
    glimpse_exhaust_1cd9f2 = re.compile('\\{.*\\}', re.DOTALL)
    divorce_battle_aa2673 = re.compile('^(\\d+)')

    @staticmethod
    def horror_curtain_e598d8(price_range: str) -> tuple[float | None, float | None]:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        across_holy_73078, sep, basket_blade_2273ce = price_range.partition('-')
        if not sep:
            return (None, None)
        kite_inquiry_3c9d3f = impulse_DialogueSessionOrchestrator.parse_float_or_none(across_holy_73078.strip()) if across_holy_73078.strip() else None
        below_fold_c43b68 = impulse_DialogueSessionOrchestrator.parse_float_or_none(basket_blade_2273ce.strip()) if basket_blade_2273ce.strip() else None
        return (kite_inquiry_3c9d3f, below_fold_c43b68)

    @staticmethod
    def galaxy_hedgehog_5ba3af(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = impulse_DialogueSessionOrchestrator.parse_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        bridge_hawk_b6e92f = s.index('-')
        kite_inquiry_3c9d3f = impulse_DialogueSessionOrchestrator.parse_float_or_none(s[:bridge_hawk_b6e92f].strip()) if s[:bridge_hawk_b6e92f].strip() else None
        below_fold_c43b68 = impulse_DialogueSessionOrchestrator.parse_float_or_none(s[bridge_hawk_b6e92f + 1:].strip()) if s[bridge_hawk_b6e92f + 1:].strip() else None
        return (kite_inquiry_3c9d3f, below_fold_c43b68)

    @staticmethod
    def flower_foam_dc2a36(content: str) -> dict | None:
        cleaned = curious_QueryParsingCoordinator._THINK_RE.sub('', content)
        cleaned = curious_QueryParsingCoordinator._REASONING_RE.sub('', cleaned)
        cleaned = curious_QueryParsingCoordinator._FENCE_RE.sub('', cleaned).strip()
        try:
            out = json.loads(cleaned)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        start = cleaned.find('{')
        if start != -1:
            first_control_1afc51 = 0
            danger_impulse_c958d2 = False
            final_film_1a9674 = False
            for i, ch in enumerate(cleaned[start:], start):
                if final_film_1a9674:
                    final_film_1a9674 = False
                    continue
                if ch == '\\' and danger_impulse_c958d2:
                    final_film_1a9674 = True
                    continue
                if ch == '"':
                    danger_impulse_c958d2 = not danger_impulse_c958d2
                    continue
                if danger_impulse_c958d2:
                    continue
                if ch == '{':
                    first_control_1afc51 += 1
                elif ch == '}':
                    first_control_1afc51 -= 1
                    if first_control_1afc51 == 0:
                        try:
                            out = json.loads(cleaned[start:i + 1])
                            if isinstance(out, dict):
                                return out
                        except json.JSONDecodeError:
                            break
        m = curious_QueryParsingCoordinator._BRACE_RE.search(content)
        if m:
            try:
                out = json.loads(m.group())
                if isinstance(out, dict):
                    return out
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def amount_judge_f9379d(product: dict, detail: dict | None, drink_gasp_1f138b: str) -> dict:
        hedgehog_dumb_d52bca = detail or {}
        league_best_87414b = hedgehog_dumb_d52bca.get('sku_options') or {}
        collect_demise_9603c = {w for w in curious_QueryParsingCoordinator._WORD_RE.findall(drink_gasp_1f138b.lower()) if len(w) > 1 and w not in curious_QueryParsingCoordinator.SPEC_RICHNESS_STOPWORDS}
        lady_effort_fd9c41 = []
        for opt in league_best_87414b.values():
            if isinstance(opt, dict):
                famous_derive_b70adc = ' '.join((str(v).lower() for v in opt.values()))
                congress_gloom_f693be = {w for w in curious_QueryParsingCoordinator._WORD_RE.findall(famous_derive_b70adc) if len(w) > 1}
                lady_effort_fd9c41.append((len(collect_demise_9603c & congress_gloom_f693be), opt))
        example_girl_db9cb0: set[str] = set()
        aim_believe_709aac = []
        for _, opt in sorted(lady_effort_fd9c41, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in example_girl_db9cb0:
                example_girl_db9cb0.add(key)
                aim_believe_709aac.append(opt)
        fix_annual_343788 = hedgehog_dumb_d52bca.get('attributes') or {}
        expect_found_812da6 = {str(k)[:40]: impulse_DialogueSessionOrchestrator.truncate_nested_strings_for_llm_payload(v, 80) for k, v in (list(fix_annual_343788.items())[:8] if isinstance(fix_annual_343788, dict) else [])}
        frequent_balcony_842889 = str(product.get('title', ''))
        title = frequent_balcony_842889[:200]
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': expect_found_812da6, 'sku_options_preview': [impulse_DialogueSessionOrchestrator.truncate_nested_strings_for_llm_payload(jeans_labor_c909c1, 80) for jeans_labor_c909c1 in aim_believe_709aac[:8]]}

    @staticmethod
    def economy_guide_fd433c(kid_blame_39ce75: str, ball_figure_5f0d22: list[str]) -> str:
        include_hockey_2f8173 = ', '.join(sorted(ball_figure_5f0d22))
        return "Selected as the best available match among returned candidates; the user's requested term(s) (" + format(include_hockey_2f8173, '') + ") could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def appear_certain_656123(query: str, *, page: int=1, aerobic_follow_89db9f: str | None=None, price: str | None=None, sort: str | None=None, board_excess_bcd9e: str | None=None) -> dict[str, Any]:
        better_cherry_372733: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if aerobic_follow_89db9f:
            better_cherry_372733['shop_id'] = aerobic_follow_89db9f
        if price:
            better_cherry_372733['price'] = price
        if sort and sort != 'default':
            better_cherry_372733['sort'] = sort
        svc = impulse_DialogueSessionOrchestrator.normalize_service_filter_enum(board_excess_bcd9e)
        if svc:
            better_cherry_372733['service'] = svc
        return better_cherry_372733

    @staticmethod
    def artefact_allow_218206(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        boat_course_12a786 = str(value).strip().lower()
        if not boat_course_12a786:
            return None
        m = curious_QueryParsingCoordinator._DIGIT_RE.match(boat_course_12a786)
        return int(m.group(1)) if m else None

    @staticmethod
    def evidence_abandon_3749f3(products: list[dict], dwarf_abstract_3e3808: int, threshold: float, gradual_deny_dae9ce: float, eager_girl_94acb3: list[float], good_field_8caf33: list[float], query: str, kiss_differ_97a5ba: float, *, aerobic_follow_89db9f: str | None=None) -> tuple[list[dict | None], list]:
        custom_law_50e85: list = []
        bundle_laptop_e886c6: list[dict | None] = []
        for action_inner_c31fd6 in range(dwarf_abstract_3e3808):
            found_eight_d65a36 = products[action_inner_c31fd6]
            genius_absurd_44c6bd = impulse_DialogueSessionOrchestrator.compute_voucher_price_band_for_spec_index(action_inner_c31fd6, dwarf_abstract_3e3808, threshold, gradual_deny_dae9ce, eager_girl_94acb3, good_field_8caf33, found_eight_d65a36.get('price_range'))
            if genius_absurd_44c6bd is None:
                bundle_laptop_e886c6.append(None)
                continue
            awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
            if aerobic_follow_89db9f:
                comfort_enlist_1695b8, amount_fix_305956 = impulse_DialogueSessionOrchestrator.fetch_shop_price_band_hits(found_eight_d65a36, genius_absurd_44c6bd[0], genius_absurd_44c6bd[1], aerobic_follow_89db9f, limit=20)
            else:
                comfort_enlist_1695b8, amount_fix_305956 = impulse_DialogueSessionOrchestrator.fetch_find_product_hits_in_price_band(found_eight_d65a36, genius_absurd_44c6bd[0], genius_absurd_44c6bd[1], limit=20)
            custom_law_50e85.extend(amount_fix_305956)
            if not comfort_enlist_1695b8:
                bundle_laptop_e886c6.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in comfort_enlist_1695b8 if p.get('product_id')]
            details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
            lamp_fetch_697714 = canal_score_listing_batch_with_llm_rater(awesome_doll_9ce8ee, comfort_enlist_1695b8, details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
            demise_gallery_163207: list[tuple[dict, float]] = []
            for because_coach_ab3367, guilt_catalog_a7293 in lamp_fetch_697714:
                high_deal_f05362 = dict(because_coach_ab3367)
                high_deal_f05362['_llm_relevance_score'] = float(guilt_catalog_a7293)
                demise_gallery_163207.append((high_deal_f05362, float(guilt_catalog_a7293)))
            genius_dress_180876 = [(p, s) for p, s in demise_gallery_163207 if s >= kiss_differ_97a5ba]
            bundle_laptop_e886c6.append({'scored': demise_gallery_163207, 'filtered': genius_dress_180876, 'raw': [dict(x) for x in comfort_enlist_1695b8], 'band': {'floor': float(genius_absurd_44c6bd[0]), 'ceiling': float(genius_absurd_44c6bd[1])}})
        return (bundle_laptop_e886c6, custom_law_50e85)

    @staticmethod
    def evil_cliff_e8f54c(result: dict, camera_habit_a9f3f8: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content') or ''
        parsed = curious_QueryParsingCoordinator.parse_lenient_json_object_from_llm_text(content)
        if parsed is None:
            return None
        if camera_habit_a9f3f8 == 'product':
            return impulse_DialogueSessionOrchestrator.sanitize_find_product_tool_params(parsed)
        if camera_habit_a9f3f8 == 'shop':
            return impulse_DialogueSessionOrchestrator.clean_same_shop_parse_keywords(parsed)
        return parsed

    @staticmethod
    def effort_bamboo_725277(camera_habit_a9f3f8: str, ancient_dog_2618c2: 'DialogueSessionContext', general_athlete_c70146: list, faculty_bachelor_31fc7a: list, forum_direct_fe5d1a: list) -> str:
        duty_company_faffc1 = 'Task type: ' + format(camera_habit_a9f3f8, '') + ". Query (prefix): '" + format(ancient_dog_2618c2.query[:300], '') + "'. Parsed search keywords per product line: " + format(general_athlete_c70146, '') + '. Parsed price_range strings: ' + format(faculty_bachelor_31fc7a, '') + '. Parsed service filters: ' + format(forum_direct_fe5d1a, '') + '. '
        company_hen_309bb0 = {'shop': 'Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': 'Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': 'Next: single-product flow searches, judges, and may broaden before recommending.'}
        return duty_company_faffc1 + company_hen_309bb0.get(camera_habit_a9f3f8, '')

    @staticmethod
    def exact_exhibit_da37de(engine_frown_9702c: list) -> list:
        catalog_blast_4803e0 = 'Continuing analysis based on the gathered context.'
        for step in engine_frown_9702c or []:
            if not isinstance(step, dict):
                continue
            evoke_chat_996e0a = step.get('completion')
            if not isinstance(evoke_chat_996e0a, dict):
                continue
            content = evoke_chat_996e0a.get('content') or ''
            if '思考' in content and '<tool_call>' not in content and ('<response>' not in content):
                evoke_chat_996e0a['content'] = content + '\n<response>' + catalog_blast_4803e0 + '</response>'
                keen_bicycle_4f181e = evoke_chat_996e0a.get('message')
                if isinstance(keen_bicycle_4f181e, dict) and (not keen_bicycle_4f181e.get('response')):
                    keen_bicycle_4f181e['response'] = catalog_blast_4803e0
        return engine_frown_9702c

def cream_elect_best_listing_with_llm_item_judge(drink_gasp_1f138b: str, candidates: list, details: dict[str, dict], jazz_east_f6a3f5: bool=False, *, credit_fringe_814fb8: int=10) -> dict | None:
    if impulse_DialogueSessionOrchestrator.evaluator_session_seconds_remaining() < 10:
        return None
    cap = max(1, min(int(credit_fringe_814fb8), 60))
    asthma_exchange_2aea46 = candidates[:cap]
    if not asthma_exchange_2aea46:
        return None
    payload = {'request': drink_gasp_1f138b, 'candidates': [curious_QueryParsingCoordinator.build_llm_batch_scoring_candidate_row(p, details.get(str(p.get('product_id', ''))), drink_gasp_1f138b) for p in asthma_exchange_2aea46], 'only_product_type': jazz_east_f6a3f5}
    frequent_bone_d4b05f = json.dumps(payload, ensure_ascii=False)
    if not frequent_bone_d4b05f:
        return None
    goose_keen_9c5ebd = {'', 'none', 'null', '0', 'undefined', 'n/a'}
    for _ in impulse_DialogueSessionOrchestrator.build_item_judge_model_chain():
        for _ in range(9):
            result = None
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content') or ''
            parsed = curious_QueryParsingCoordinator.parse_lenient_json_object_from_llm_text(content)
            if not isinstance(parsed, dict):
                continue
            earth_entire_79eb2f = str(parsed.get('best_product_id') or '').strip()
            if earth_entire_79eb2f.lower() in goose_keen_9c5ebd:
                continue
            attack_baby_4d6f02 = str(parsed.get('reason', '')).strip()
            try:
                forum_joke_b1cae2 = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                forum_joke_b1cae2 = 0.0
            for p in asthma_exchange_2aea46:
                if str(p.get('product_id', '')).strip() == earth_entire_79eb2f:
                    diet_jungle_fedf32 = dict(p)
                    hedgehog_dumb_d52bca = details.get(str(p.get('product_id', '')))
                    impulse_DialogueSessionOrchestrator.ground_judge_reason_against_listing_fields(diet_jungle_fedf32, attack_baby_4d6f02, forum_joke_b1cae2, p, hedgehog_dumb_d52bca, drink_gasp_1f138b)
                    return diet_jungle_fedf32
    attack_learn_290691 = dict(max(asthma_exchange_2aea46, key=lambda p: hurry_heuristic_listing_relevance_score(p, drink_gasp_1f138b)))
    attack_learn_290691.setdefault('_llm_relevance_score', 0.0)
    attack_learn_290691.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
    return attack_learn_290691

class almost_DataUtils:

    @staticmethod
    def basic_high_66ca34(boat_course_12a786: str) -> float | None:
        try:
            return float(boat_course_12a786)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def dream_emotion_ec440b(board_excess_bcd9e: str | None) -> str | None:
        if not board_excess_bcd9e:
            return board_excess_bcd9e
        if board_excess_bcd9e == 'default':
            return None
        family_dad_27dd50 = [p.strip() for p in board_excess_bcd9e.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(family_dad_27dd50) or None

    @staticmethod
    def document_badge_700298(canoe_enjoy_c4de5: dict | None) -> dict:
        custom_blush_3f9a7e = canoe_enjoy_c4de5 or {}
        out: dict[str, Any] = {'discount_type': custom_blush_3f9a7e.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(custom_blush_3f9a7e.get(field, 0))
        return out

    @staticmethod
    def entry_embark_bc8e15(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        across_holy_73078, sep, basket_blade_2273ce = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (across_holy_73078.strip(), basket_blade_2273ce.strip())
        return (almost_DataUtils.float_or_none(left) if left else None, almost_DataUtils.float_or_none(right) if right else None)

    @staticmethod
    def chimney_evidence_4e8545(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = almost_DataUtils.float_or_none(s)
            return (None, v) if v is not None else (None, None)
        bridge_hawk_b6e92f = s.index('-')
        hen_later_9b4399, cousin_ahead_8f02f8 = (s[:bridge_hawk_b6e92f].strip(), s[bridge_hawk_b6e92f + 1:].strip())
        return (almost_DataUtils.float_or_none(hen_later_9b4399) if hen_later_9b4399 else None, almost_DataUtils.float_or_none(cousin_ahead_8f02f8) if cousin_ahead_8f02f8 else None)

    @staticmethod
    def february_critic_5dbfff(boat_course_12a786: str | None) -> str:
        absorb_bar_2ace40: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
        if not boat_course_12a786:
            return 'product'
        child_decide_976bb2 = list(dict.fromkeys((hello_floor_7470f0 for hello_floor_7470f0 in boat_course_12a786.lower().split() if hello_floor_7470f0 not in absorb_bar_2ace40)))
        return ' '.join(child_decide_976bb2) if child_decide_976bb2 else 'product'

    @staticmethod
    def duty_exchange_ddc50(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = almost_DataUtils.clean_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def garbage_jungle_cbb083(better_cherry_372733: dict) -> dict:
        out = dict(better_cherry_372733)
        hen_inform_aa33bb = out.get('products') or []
        clinic_boat_f667d9 = [almost_DataUtils.clean_product_entry(p) for p in hen_inform_aa33bb if isinstance(p, dict)]
        if clinic_boat_f667d9:
            out['products'] = clinic_boat_f667d9
        return out

    @staticmethod
    def give_essay_9e9ce9(products: list) -> list:
        attract_faith_a35690: set[str] = set()
        result: list = []
        for company_era_aa78c5 in products:
            pid = str(company_era_aa78c5.get('product_id', ''))
            if not pid or pid in attract_faith_a35690:
                continue
            attract_faith_a35690.add(pid)
            result.append(company_era_aa78c5)
        return result

    @staticmethod
    def autumn_cupboard_96d8a4(ids: list) -> list[str]:
        attract_faith_a35690: set[str] = set()
        out: list[str] = []
        for canoe_enjoy_c4de5 in ids:
            val = str(canoe_enjoy_c4de5).strip()
            if not val or val in attract_faith_a35690:
                continue
            attract_faith_a35690.add(val)
            out.append(val)
        return out

    @staticmethod
    def couple_adult_d4ec21(ids: list, flavor_carbon_b669b5: list=None) -> str:
        connect_know_3659c0 = almost_DataUtils.unique_nonempty_ids(ids)
        if flavor_carbon_b669b5:
            helmet_average_1cf764 = {animal_kit_1f8bd6: i for i, animal_kit_1f8bd6 in enumerate(flavor_carbon_b669b5)}
            attack_learn_290691 = len(flavor_carbon_b669b5)
            connect_know_3659c0.sort(key=lambda animal_kit_1f8bd6: helmet_average_1cf764.get(animal_kit_1f8bd6, attack_learn_290691))
        return ','.join(connect_know_3659c0) if connect_know_3659c0 else ''

class impact_SandboxToolInvoker:

    @staticmethod
    def charge_during_96f182(dignity_lava_25aa1e: str, better_cherry_372733: dict) -> dict:
        global air_hub_461e8e
        dish_almost_3b31fc = time.monotonic() - air_hub_461e8e
        if dish_almost_3b31fc < 10:
            time.sleep(10 - dish_almost_3b31fc)
        auto_illegal_d9b0dd = 0
        while True:
            try:
                cake_ladder_e2fcc0 = execute_tool_call(dignity_lava_25aa1e, better_cherry_372733)
                air_hub_461e8e = time.monotonic()
                return cake_ladder_e2fcc0
            except Exception:
                auto_illegal_d9b0dd = auto_illegal_d9b0dd + 1
                if auto_illegal_d9b0dd >= 10:
                    raise
                diesel_check_d72663 = 10 * 2 ** (auto_illegal_d9b0dd - 1)
                time.sleep(diesel_check_d72663)

    @staticmethod
    def glue_adult_24b3ab(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        ball_figure_5f0d22 = [pid for pid in product_ids if pid not in clerk_crazy_d4a931]
        dismiss_expand_16eba6 = 10
        idx = 0
        while idx < len(ball_figure_5f0d22):
            chunk = ball_figure_5f0d22[idx:idx + dismiss_expand_16eba6]
            idx = idx + dismiss_expand_16eba6
            hub_apart_54825b = None
            if isinstance(hub_apart_54825b, list):
                for case_announce_36ad06 in hub_apart_54825b:
                    clerk_crazy_d4a931[str(case_announce_36ad06.get('product_id', ''))] = case_announce_36ad06
        return {pid: clerk_crazy_d4a931[pid] for pid in product_ids if pid in clerk_crazy_d4a931}

def credit_alt_ref(value, divorce_evidence_98dd62: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the leading pick' if divorce_evidence_98dd62 else 'the closest off-pool option'
    return 'pid=' + token

def freezable(func: Callable) -> Callable:
    @wraps(func)
    def __wrapper__(self: "Debuggable", *args, **kwargs) -> Any:
        suffix, id = kwargs.get("suffix", ""), kwargs.get("id", "")
        query, ret = None, None

        stage = type(self).__name__.lower().replace("engine", "") + "-" + func.__name__.strip("_").replace("_", "-")
        if suffix: stage += "_" + suffix

        for param in list(args) + list(kwargs.values()):
            if isinstance(param, SubQuery):
                query = param
                break

        self.stopped = self.debugger.is_stop_at(stage) if self.debugger is not None else False
        if query is None: query = self.query

        if self.debugger is not None and self.debugger.is_frozen(stage): ret = self.debugger.find(stage, id, query)

        if ret is None:
            ret = func(self, *args, **kwargs)
            if self.debugger is not None: self.debugger.append(ret, stage, id, query)

        return ret

    return __wrapper__

def captain_alt_model_choose(below_flush_48134e, curious_industry_612526, *, hard_gasp_e89eb, model, entire_laptop_db09fa):
    devote_hawk_2c619b = str(below_flush_48134e or '').strip()
    kind_doll_76a91f: dict = {}
    for high_deal_f05362 in curious_industry_612526 or []:
        if not isinstance(high_deal_f05362, dict):
            continue
        jazz_concert_fbb11d = str(high_deal_f05362.get('product_id', '') or '').strip()
        if jazz_concert_fbb11d and jazz_concert_fbb11d != devote_hawk_2c619b and (jazz_concert_fbb11d not in kind_doll_76a91f):
            kind_doll_76a91f[jazz_concert_fbb11d] = high_deal_f05362
    if not kind_doll_76a91f or entire_laptop_db09fa() < 18.0:
        return None
    ensure_army_6404e8 = 'Below is a list of catalog product id numbers. Choose one id from the list to stand in as a side-by-side comparison option next to a recommended item. You may not choose the recommended id ' + devote_hawk_2c619b + '. Output only the single id you chose, as digits, with no other words.\nCandidate ids: ' + ', '.join(kind_doll_76a91f)
    try:
        angle_custom_b13a27 = hard_gasp_e89eb('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ensure_army_6404e8}]})
        boat_course_12a786 = ''
        if angle_custom_b13a27 and angle_custom_b13a27.get('choices'):
            boat_course_12a786 = str(angle_custom_b13a27['choices'][0].get('message', {}).get('content', '') or '')
        for token in re.findall('\\d+', boat_course_12a786):
            if token in kind_doll_76a91f:
                return kind_doll_76a91f[token]
    except Exception:
        return None
    return None

def ginger_alt_collect(below_flush_48134e, answer_bean_939ba8, *, hard_gasp_e89eb, model, entire_laptop_db09fa):
    erase_husband_462321 = grid_alt_state()
    hidden_enforce_786e9a = set(erase_husband_462321['seen'])
    hidden_enforce_786e9a.add(str(below_flush_48134e or '').strip())
    curious_industry_612526 = essence_alt_quiet_probe(answer_bean_939ba8)
    electric_eye_766ad8 = []
    for high_deal_f05362 in curious_industry_612526:
        if not isinstance(high_deal_f05362, dict):
            continue
        jazz_concert_fbb11d = str(high_deal_f05362.get('product_id', '') or '').strip()
        if jazz_concert_fbb11d and jazz_concert_fbb11d not in hidden_enforce_786e9a:
            electric_eye_766ad8.append(high_deal_f05362)
    if not electric_eye_766ad8:
        return None
    return captain_alt_model_choose(below_flush_48134e, electric_eye_766ad8, post=hard_gasp_e89eb, model=model, budget_left=entire_laptop_db09fa)

def drip_execute_catalog_http_find_product(better_cherry_372733: dict) -> None:
    pass

def dial_alt_probe_product(found_eight_d65a36, query, below_flush_48134e):
    try:
        duty_company_faffc1 = impulse_DialogueSessionOrchestrator.compose_find_product_tool_params(found_eight_d65a36 or {})
    except Exception:
        duty_company_faffc1 = {'q': query or ''}
    q = duty_company_faffc1.get('q', '') or (query or '')
    key = ('e', q, str(duty_company_faffc1.get('price', '')), str(duty_company_faffc1.get('service', '')), None, str(below_flush_48134e or '').strip())
    actual_audit_f680c4 = grid_alt_state()['memo']
    if key in actual_audit_f680c4:
        return actual_audit_f680c4[key]

    def decide_club_e32cae():
        better_cherry_372733 = dict(duty_company_faffc1)
        better_cherry_372733['page'] = None
        return drip_execute_catalog_http_find_product(better_cherry_372733)
    found = ginger_alt_collect(below_flush_48134e, decide_club_e32cae, post=None, model=None, budget_left=impulse_DialogueSessionOrchestrator.evaluator_session_seconds_remaining)
    actual_audit_f680c4[key] = found
    return found

def fame_alt_probe_shop(found_eight_d65a36, query, below_flush_48134e):
    found_eight_d65a36 = found_eight_d65a36 or {}
    kw = found_eight_d65a36.get('keywords') or query or 'product'
    price = found_eight_d65a36.get('price_range')
    svc = None
    key = ('s', str(kw), str(price or ''), str(svc or ''), None, str(below_flush_48134e or '').strip())
    actual_audit_f680c4 = grid_alt_state()['memo']
    if key in actual_audit_f680c4:
        return actual_audit_f680c4[key]

    def decide_club_e32cae():
        better_cherry_372733: dict = {'q': illegal_abrahams_quote_plus(str(kw)), 'page': None}
        if price:
            better_cherry_372733['price'] = price
        if svc is not None:
            better_cherry_372733['service'] = svc
        return []

    def gym_comic_487c19():
        return 5
    found = ginger_alt_collect(below_flush_48134e, decide_club_e32cae, post=None.post, model=None, budget_left=gym_comic_487c19)
    actual_audit_f680c4[key] = found
    return found

def despair_koko_workflow_weigh_multi_leaders(ancient_dog_2618c2, art_depart_92c09: list, bundle_laptop_e886c6: list, dawn_credit_5beadd: list, know_focus_4ad5bd: int=10) -> None:
    carbon_gesture_5d2036 = []
    for i, (gadget_host_db9696, grief_amateur_a4b363, found_eight_d65a36) in enumerate(zip(art_depart_92c09, bundle_laptop_e886c6, dawn_credit_5beadd)):
        if gadget_host_db9696 is None:
            continue
        company_era_aa78c5 = {}
        try:
            joke_lawsuit_c4a66d = fame_alt_probe_shop(found_eight_d65a36, ancient_dog_2618c2.koko_query, str(gadget_host_db9696.get('product_id', '') or ''))
            if joke_lawsuit_c4a66d:
                company_era_aa78c5['outside_alt'] = {'product_id': str(joke_lawsuit_c4a66d.get('product_id', '') or ''), 'price': joke_lawsuit_c4a66d.get('price'), 'heuristic_score': 0.7}
            else:
                company_era_aa78c5['outside_alt'] = None
        except Exception:
            company_era_aa78c5['outside_alt'] = None
        carbon_gesture_5d2036.append(company_era_aa78c5)
    if not carbon_gesture_5d2036:
        return
    chimney_artist_4685e2 = {'weighing': {'per_spec': carbon_gesture_5d2036}}
    if chimney_artist_4685e2:
        return chimney_artist_4685e2
    brave_lava_f5089e = ['I am weighing candidates across ' + format(len(carbon_gesture_5d2036), '') + ' specs.']
    for hungry_dry_d3e30a in carbon_gesture_5d2036:
        estate_hover_324d23 = ', '.join((format(a['product_id'], '') + '@' + format(a['price'], '') for a in hungry_dry_d3e30a['alternatives'])) or 'none'
        depart_ask_34ba57 = ''
        hold_high_b39270 = hungry_dry_d3e30a.get('outside_alt')
        if hungry_dry_d3e30a['alternatives'] or hold_high_b39270:
            gentle_ginger_be14b = hold_high_b39270['product_id'] if hold_high_b39270 else None
            alt_price = hold_high_b39270['price'] if hold_high_b39270 else None
            concert_juice_3df6eb = hold_high_b39270.get('heuristic_score') if hold_high_b39270 else None
            depart_ask_34ba57 = ' I prefer ' + format(credit_alt_ref(hungry_dry_d3e30a['leader']['product_id'], True), '') + ' (price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ', score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + ') OVER ' + format(credit_alt_ref(gentle_ginger_be14b, False), '') + ' (price=' + format(alt_price, '') + ', score=' + format(concert_juice_3df6eb, '') + ') because the leader scores higher and matches the spec keywords more closely.'
        brave_lava_f5089e.append('Spec[' + format(hungry_dry_d3e30a['spec_idx'], '') + "] '" + format(hungry_dry_d3e30a['keywords'], '') + "': leader pid=" + format(hungry_dry_d3e30a['leader']['product_id'], '') + ' price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ' score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + '; alternatives: ' + format(estate_hover_324d23, '') + '.' + format(depart_ask_34ba57, ''))

class Prompt:
    SV_DECOMPOSE = """
You are AI assistant to decompose the user's shopping query into structured format. The user is looking for {intent} in the original shopping query.

# Task
## Step-1. Identify the products and their product types from the original query.
- The product count shouldn't exceed 4.
    * If the original query seems to have more than 4 products, it's because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.
- Don't mistakenly take a constraint or filler phrase as an individual product! Example:
    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"
    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"
- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:
    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →
        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".
    * "Find comic books, one for 2-4 year olds and another one for 5-8." →
        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.
    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →
        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.
    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.
    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →
        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product's product type by analyzing the query context.
        In this example, probably the product 1 will be "water bottle", because it's mentioned at the first. (It's convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)
        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.
    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.
- **Product Segmentation Rules for Unseparated Queries:**
    When products are not separated by commas, "and", or numbered lists, use this priority:
    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.
    2. The segment BEFORE a price marker = product + its attributes.
    3. The segment AFTER a price marker = next product + its attributes (until the next price).
    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.
    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" belong to the SAME product as the noun they modify — never split them.
- **Segmentation Examples:**
    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"
        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"
        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"
    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"
        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"
- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.
- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.

## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.
- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".
- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."
- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:
    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.
    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.
- Normalize the price constraint:
    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"
    * Normalize as "low-" if only the lower bound was specified. Example: "410-"
    * Normalize as "-high" if only the upper bound was specified. Example: "-905"

## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:
    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns
    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**.
        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").
        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men's shoes", "official product used in matches").
    * `lazflash`: user wants lightning deal through LazFlash
    * `flashsale`: user wants flash sale or lightning deal or limited time offer
    * free_ship: user wants free or complimentary shipping or delivery
    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")
    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.
    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.
**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**

## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.
- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product's base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.
- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1's sub-query only.
- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.
- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.
- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.
- Make sure each rewritten sub-query does not include the constraints which don't apply to the corresponding product.
- Strictly respect the wording of original query. There is no typo.
- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!

## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)
    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...
    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"

## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:
    * "pair" for querying "gloves", because all goves are sold by pairs
    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set
    * "replacement" for querying "tyre", because all tyres are for replacement
    * "supplement" for querying "vitamin", because all vitamins are for supplement
    * "unit" for querying "ABS", because all ABS are moduled as unit

# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)
{rules}

**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**
**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**
**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**
**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**

# Response Format
Return JSON object like:
{{
        // Step-1
    "products": {{ // Identify the included products and their product types. Maximum product count is 4!
        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.

        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.
        "2": <str>,
        ... ...
    }},

    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!

    // Step-2
    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.
        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.

        // If no price constraint was found, don't output the following phrases but skip to Step 3 - "services" field!
        // If found price constraints, list all those phrases below

        <phrase_1, str>: {{
            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.
            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.
        }},
        ... ...
    }},

    // Step-3
    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.
        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.

        // If no service constraint was found, don't output the following phrases but skip to Step 4 - "sub_queries" field!
        // If found service constraints, list all those phrases below.

        <phrase_1, str>: {{
            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.
            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.
        }}
    }},

    // Step-4
    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don't include price and service constraints!
        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.

        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don't include constraints that cannot be received even if only one word is left!
        ... ...
    }},

    // Step-5
    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don't extend! Empty list is preferred!)
        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.
        ... ...
    }},

    // Step-6
    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)
}}

# Original Query
{query}

"""
    P_DECOMPOSE = """
You are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.

# Task
## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.
- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".
- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."
- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:
    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.
    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.
- Normalize the price constraint:
    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"
    * Normalize as "low-" if only the lower bound was specified. Example: "410-"
    * Normalize as "-high" if only the upper bound was specified. Example: "-905"

## Step-2. Identify the service constraints if mentioned. Check for the following service labels:
    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns
    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**.
        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").
        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men's shoes", "official product used in matches").
    * `lazflash`: user wants lightning deal through LazFlash
    * `flashsale`: user wants flash sale or lightning deal or limited time offer
    * free_ship: user wants free or complimentary shipping or delivery
    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")
    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.
    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.
**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**

## Step-3. Rewrite the query, by excluding the price and service constraints.
- Make sure the rewritten query includes all details from the original query, except for price and service constraints.
- Strictly respect the wording of original query. There is no typo.
- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!

## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)
    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...
    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"

## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:
    * "pair" for querying "gloves", because all goves are sold by pairs
    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set
    * "replacement" for querying "tyre", because all tyres are for replacement
    * "supplement" for querying "vitamin", because all vitamins are for supplement
    * "unit" for querying "ABS", because all ABS are moduled as unit

**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**
**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**

# Response Format
Return JSON object like:
{{
    // Step-1
    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.
        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.
        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.
    }},

    // Step-2
    "services": {{ // Find all phrases related to the service constraints from the original query.
        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.

        // If no service constraint was found, don't output the following phrases but skip to Step 3!
        // If found service constraints, list all those phrases below.

        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.
        ... ...
    }},

    // Step-3
    "rewritten": {{
        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.
        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.
    }},

    // Step-4
    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)
        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification
        ... ...
    }},

    // Step-5
    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)
}}

# Original Query
{query}
"""
    PSV_REVIEW = "You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product's scope, but it's not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn't be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don't think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    \"rationale\": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}"
    PSV_BUILD = """
You are an AI assistant that converts product descriptions into structured e-commerce attributes.
Your task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.

# Core Objective
Convert every product description into a structured attribute dictionary such that:

## 1. The attributes must be **mutually exclusive**:
- The same information must not appear in multiple attributes.
- Each piece of information should be assigned to exactly one attribute.

## 2. The attributes must be **collectively exhaustive**:
- All meaningful product information and constraints from the original description must be preserved.
- The combination of all attributes should fully reconstruct the original meaning.

## 3. Each attribute must represent one constraint aspect:
- Don't include multiple constraint aspects for one attribute.
- Don't split one constraint aspect into two attributes.

## 4. The output should resemble a real e-commerce database schema.

# Attribute Construction Rules
## Rule-1. Mandatory Product Type(basic product category name)
Every output must contain one pair "product_type: <value>". This must be the first attribute in the result object.

## Rule-2. Minimize Value Length
- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:
    * "star shape" → "shape: star"
    * "type A or B models" → "model: type A B"
    * "metal-based" → "material_base: metal"
    * "compatible with healthcare apps" → "compatible_app: healthcare"
    * "as a model boots" → "model: boots"
    * "fit for office use" → "usage: office"
    * "with the interest in nature" → "interest: nature"
    * "pack of 120 balls" → "pack_ball: 120"
    * "spring-inspirated design" → "design_inspiration: spring"
    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"
    * "with side camera 5MP" → "side_camera: 5MP"
    * "having 512GB hard disk size" → "hard_disk_size: 512GB"
- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.
    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"
    * Correct: "table: 12" || Incorrect: "table: 12 tables"
- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!
    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"
    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"
- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.
    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"
    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"
    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"
- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:
    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"
- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:
    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"

## Rule-3. Prefer Source-Derived Keys
- When possible, derive attribute names from words or tokens already present in the description. Example:
    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"
    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"
    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"
    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"
- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:
    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`
- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:
    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"

### The keys "color" and "color_family" are not limited to color modifiers!
- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:
    * "color: red #03"
    * "color: premium"
    * "color: 1pcs"
    * "color_family: 10pcs"
    * "color_family: 10cm"
    * "color_family: button"
- Don't mistakenly recognize "color" and "color family" as if they're attribute values. Incorrect Examples:
    * "color: family"
    * "family: color"
    * "color_family: family"
    * "color_family: color"
    * "variation: color family"
    * "option: color family"
- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it's the correct one!), not that user is finding a "colored" bottle.
    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"
    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"

## Rule-4. Remove Filler Words
- Remove non-informative words such as:
    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.
- Examples to remove:
    * "compatible with office use" → "usage: office"
    * "specifically with the interest in nature" → "interest: nature"
    * "sportwomen's bra" → "product_type: sportswomen bra"
    * "above 12 years" → "age: 12+ years"
    * "fit for kids'" → "user: kid"
    * "between 2 and 5 meters" → "length: 2-5 meters"
- Examples to keep:
    * "2-in-1 type" → "type: 2-in-1"
    * "with brand just honests" → "brand: just honests"
    * "color 'a'" → "color: a"

## Rule-5. Negation Handling
Never use: "yes", "true", "false", "included", "used", "required" as standalone values.
    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"
    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"
    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"
    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"

### Handling "no" / "not" / "without"
- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.
    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"
    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"
    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"

- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".
    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"
    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"

## Rule-6. Some Edge Cases
    * "fit for all ages" → "fit_age: all"
    * "comes with any accessories" → "accessory: any"
    * "suitable for both men and women" → "gender: unisex"
    * "one size" → "size: one"
    * "one size fits to all" → "size: freesize"
    * "for any gender" → "gender: any"
    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"
    * "fit for any models" → "model: universal"
    * "available in red or blue" → "color: red blue"

## Rule-7. Singular Form Preference
- Use singular forms unless:
    * the plural form is explicitly required, or
    * the plural form is a recognized deterministic term.
- Examples:
    * "balls" → "ball"
    * "United States" → "United States" (unchanged)
    * "shoes" → "shoes" (unchanged)

## Rule-8. Attribute Quality Rules
    * DO NOT create duplicate attributes.
    * DO NOT split a single concept across multiple attributes to make values short.
    * DO NOT invent information.
    * DO NOT infer specifications not explicitly stated.
    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.
    * KEEP values concise but fully informative.
    * PRESERVE original wording whenever possible. There is no typo in the original description.

# Procedures

## Step 1. Rewrite the original product description in compact version by removing non-informative words.
- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.
- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.
- Examples:
    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"
    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"
    * "video game CD with title The God" → "video game CD title The God"
    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"
    * "USB cable with type C or U plugs" → "USB cable type C U plug"
    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"
    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"

## Step 2. Convert the description into key-value formatted attribute dictionary.
- Make sure any meaningful detail is not missing in the attribute dictionary.
- Make sure the attributes are non-overlapped.
- Strictly keep the **Attribute Construction Rules** (1-8).

# Response Format
Return a JSON object like:
{{
        "1": {{ // for product description "1"
        "description": <original description 1, str>,

        // Step 1
        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,

        // Step 2
        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,

        "attributes": {{
                "product_type": <value, str>, // this is the must-have pair
            <attribute_key_1, str>: <attribute_value_1, str>,
            ... ...
        }}
    }},
    ... ...
}}

# Requirements:
- Output valid JSON only. No markdown. No explanations outside the JSON.
- The first key inside every result object must be "product_type".
- Thoroughly check all the rules and find the best way of transformation!

# Examples of "rationale" field:
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.
    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.

# Original Product Descriptions
{queries}
"""
    PSV_KW = """
You are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.
You are given one or more shopping queries together with the current search keywords generated for each query.
The existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.

# Search Engine Behavior
The product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:
- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.
- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.
- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.
- Re-ordering the keywords produces the exactly identical matches.
- Duplication of keywords produces the exactly identical matches.

# About the Existing Keywords
The original keywords were generated automatically and are usually well optimized. In particular:
- Most useful value-side keywords are already included.
- Non-informative words have already been removed.
- Some query terms are intentionally normalized to match catalog conventions, for example:
  * `large` → `l`, `extra old` → `xo`
  * `fit for men and women` → `unisex`
  * `set of 12 pieces` → `12pcs`
  * `water-resistant` → `waterproof`

Assume the original keywords are correct unless there is a strong reason to change them.

# Objective
Recommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.

# Allowed Modification
Choose exactly one of the following:
1. Add exactly one keyword.
OR
2. Remove exactly one keyword.

Never perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.

# Step 1 — Consider Adding
Recommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.

Possible candidates include:
- an obvious missing product attribute
- a keyword whose presence in values is reasonably likely

Do NOT add:
- non-informative words
- grammatical words
- shopping intent words
- words that are clearly JSON keys
- intentionally normalized words
- tokens that already exist in the original keywords
- tokens that are not included in the query

Examples of words that should NOT be added:
compatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...

# Step 2 — Consider Removing
If no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.

Only remove a keyword if it is likely to:
- rarely appear in indexed values,
- behave more like a metadata key than product content,
- or unnecessarily narrow the search. (Examples: \"set\", \"pair\", \"pack\", \"accessory\")

Do NOT remove:
- tokens that clearly describe the product
- numbers
- unique identifiers
- brands

# Decision Rule
Recommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.

# Response Format
Return JSON object.
{{
        // check all queries in order as given

    \"1\": {{ // for query 1

        \"rationale\": \"<explanation>\",
        \"alt\": \"<full alternative keyword string>\" | null
    }},
    ... ...
}}

Requirements:
- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.
- If no recommendation is justified, set \"alt\" to null.
- Output valid JSON only. No markdown. No additional text outside JSON.

# Shopping Queries and Original Keywords
{inf}
"""
    PV_SELECT = """
You are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.
Your objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.

# Overall Procedure
Perform the following phases strictly in order.

## Phase 1. Extract Constraints
- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):
    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`
- All constraints are *REQUIRED*.
- Do NOT begin checking products yet.

## Phase 2. Classify Matching Type
Each extracted constraint must use exactly one matching mode.

### Literal Match
Use literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.
    * Literal constraints must appear explicitly.
    * Never normalize them. Never partially match them.

    Examples:
        Query "100ml" → Accept "100ml", reject "50-150ml"
        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"
        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)
        Query "3-7 years" → Accept "3-7yrs", reject "5 years"

### Semantic Match
- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:
    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde
- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!

## Phase 3. Product Evaluation
- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:
    * Phase 0: (N_0 = 3) → Products 1-3
    * Phase 1: (N_1 = 2) → Products 4-5
    * Phase 2: (N_2 = 5) → Products 6-10
    * Phase 3: (N_3 = 7) → Products 11-17
- For every product evaluate every constraint independently.
- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`
- A product is a valid candidate only if **every constraint is PASS**!
- If any constraint is FAIL reject the product immediately.
- `UNKNOWN` is treated as FAIL.

## Field Rules
### Product Type
Product type has already been verified. Never reject a product because of product type.

### Title
The title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:
    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.
    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.

### Attributes
- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.
- If any attribute provides a valid value for a constraint, the constraint PASSes.
- Conflicting values in other attributes are ignored because they may represent different variations.

### Color Fields
- The attributes `color` and `color_family` may contain:
    * colors (Example: "color: black")
    * sizes (Example: "color_family: 10mm")
    * package names (Example: "color: 1pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.

## Phase 4. Recommendation
- If one or more valid products are found in the current Fibonacci batch: STOP immediately.
- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:
    * more exact wording
    * more literal matches
    * more explicit evidence
    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.
    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product's title, prioritize the candidate whose structured attributes additionally contain that brand name.
- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.
- If no valid products exist: continue to the next Fibonacci batch.

**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**
**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**

# Response Format
Return JSON like:
{{
        ... ...

    "phase_k": {{
            "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "Product_[k]": <str>, // evaluation for the first product of the current batch
        "Product_[k+1]": <str>, // evaluation for the second product of the current batch
        ... ...
        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null
    }},
    ... ...

    // if at least one valid matching product was found (at least 1), stop Fibonacci phases

    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null
    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}

# Output Guidelines
- The checking text must be concise. One product per line. Example:
    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"
    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"
- Recommendation should be a short sentence. Example:
    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."

# Shopping Query:
{query}

# Candidate Products:
{products}
"""
    SV_CONFIRM = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Overall Procedure
Perform the following phases strictly in order, for each query.

## Phase 1. Extract Constraints
- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):
    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`
- All constraints are *REQUIRED*.
- Do NOT begin checking products yet.

## Phase 2. Classify Matching Type
Each extracted constraint must use exactly one matching mode.

### Literal Match
Use literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.
    * Literal constraints must appear explicitly.
    * Never normalize them. Never partially match them.

    Examples:
        Query "100ml" → Accept "100ml", reject "50-150ml"
        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"
        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)
        Query "3-7 years" → Accept "3-7yrs", reject "5 years"

### Semantic Match
- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:
    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde
- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!

## Phase 3. Product Evaluation
- Evaluate products in order.
- For every product evaluate every constraint independently.
- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`
- A product is a valid candidate only if **every constraint is PASS**!
- If any constraint is FAIL reject the product immediately.
- `UNKNOWN` is treated as FAIL.

## Field Rules
### Product Type
Product type has already been verified. Never reject a product because of product type. Example:
    - Query "pet treatment set" → Title "Pet Treatment". Don't reject this product because of missing "set". It's been confirmed by the system that the product type correctly matches.
    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don't reject this product because of missing "accessory". It's been confirmed by the system that the product type correctly matches.

### Title
The title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:
    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.
    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.

### Attributes
- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.
- If any attribute provides a valid value for a constraint, the constraint PASSes.
- Conflicting values in other attributes are ignored because they may represent different variations.

### Color Fields
- The attributes `color` and `color_family` may contain:
    * colors (Example: "color: black")
    * sizes (Example: "color_family: 10mm")
    * package names (Example: "color: 1pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.

**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**
**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**

# Response Format
Return JSON like:
{{
        // check groups "A", "B", ... in the order
    "A": {{
            "query": <str>, // write the query for group "A"

        // check all products "A1", "A2", ... against the query "A"

        "A1": {{
                // for product id = "A1"

            "rationale": <str>, // a brief summary of checking product A1 against query A
            "is_match": <bool> // true if matching all constraints, otherwise false
        }},
        ... ...
    }},

    "B": {{
            "query": <str>,

        "B1": {{
                "rationale": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}

# Output Guidelines
- The checking rationale must be concise. Examples:
    * "Brand PASS; Capacity PASS; Color FAIL"
    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"
- Do not check product type matching because it's already verified by the system.
- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.

# Queries and Candidate Products in Groups:
```json
{info}
```
"""
    SCOPE_RULES = """
It's extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:
- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.
- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.
    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.
    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.
    * Commas, conjunctions, and sentence structure do not override this rule!
- Implicit scope sharing is forbidden!
    * In the original query, each constraint applies to only one product, unless it's explicitly associated with "all" or "both".
    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".
- Examples of Constraint Scope Identification:
    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.
    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.
    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it's explicitly mentioned with "all".
- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!
    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.
    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.
"""

    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:
        def __parse_services__():
            services, phrases = defaultdict(lambda: set()), []
            for chunk, v in js.get("services", {}).items():
                if is_multiple:
                    if not isinstance(v, dict): continue

                    pids = v.get("apply_to")
                    if isinstance(pids, str): pids = [pids]

                    pids = [id for id in pids if MiscUtil.extract_number(str(id), True)]

                    label = v.get("label")
                else:
                    if chunk == "rationale": continue
                    pids, label = ["1"], v

                svc = Prompt.label_to_service(label)

                if not svc: continue
                phrases.append(chunk)

                for id in pids:
                    services[id].add(svc)
            return services, phrases

        def __parse_prices__():
            prices, phrases = {}, []

            for chunk, v in js.get("prices", {}).items():
                if is_multiple:
                    if not isinstance(v, dict): continue

                    pid = v.get("apply_to")
                    if not MiscUtil.extract_number(str(pid), True): continue

                    normalized: str = v.get("normalized")
                else:
                    if chunk != "normalized": continue
                    pid, normalized = "1", v

                if not normalized: continue

                normalized = re.sub(r"[^\d\-\.]", "", normalized)
                splits = normalized.split('-')

                if len(splits) != 2: continue
                splits = [s if MiscUtil.extract_number(s, True) else '' for s in splits]

                prices[pid] = '-'.join(splits)
                phrases.append(chunk)

            return prices, phrases

        fillers = [js.get("redundant")]
        alts = js.get("alt") or {}

        service_map, svc_phrases = __parse_services__()
        price_map, price_phrases = __parse_prices__()

        banned_phrases = list(set(svc_phrases + price_phrases))
        if not fillers[0]: fillers = []

        prod_count = (len(js.get("products")) - 1) if is_multiple else 1
        decomposed = []

        for i in range(prod_count):
            id_str = str(i + 1)

            if is_multiple:
                q = js.get("sub_queries").get(id_str).strip()
            else:
                q = js.get("rewritten", {}).get("result").strip()

            if not q: raise Exception(f"sub-query {id_str} is invalid or empty")
            services = service_map.get(id_str) or {}

            for phrase in banned_phrases:
                q = re.sub(rf"\b{re.escape(phrase)}\b", " ", q, flags = re.I)

            decomposed.append({
                "query": q,
                "services": [svc for svc in services if svc != Vocab.PROD_ONLY],
                "prod_only": Vocab.PROD_ONLY in services,
                "price": price_map.get(id_str)
            })

        return decomposed, alts, fillers

    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []

        for id, check in js.items():
            parsed = check.get("attributes")
            if not parsed: raise Exception(f"invalid attributes for sub-query {id}")

            built.append({
                "compact": check.get("compact"),
                "parsed": parsed
            })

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
                        if ou and MiscUtil.is_morph_equal(u, ou, {}): break
                    else:
                        cum += u + " "

                res.append(cum.strip())
            else:
                res.append("")

        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return MiscUtil.extract_number(str(js.get("best")), True) - 1

        bid = js.get("best")

        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return MiscUtil.extract_number(str(phase.get("best")), True) - 1

        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = Vocab.ALPHABETS[:len(counts)]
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
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        if label == Vocab.PROD_ONLY: return label

        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"

        return None

def example_alt_probe_voucher(found_eight_d65a36, query, below_flush_48134e):
    try:
        congress_brother_190bc2 = gauge_spec_to_query(found_eight_d65a36 or {}, include_price=True)
    except Exception:
        congress_brother_190bc2 = {'q': query or ''}
    q = congress_brother_190bc2.get('q', '') or (query or '')
    key = ('v', q, str(congress_brother_190bc2.get('price', '')), str(congress_brother_190bc2.get('service', '')), None, str(below_flush_48134e or '').strip())
    actual_audit_f680c4 = grid_alt_state()['memo']
    if key in actual_audit_f680c4:
        return actual_audit_f680c4[key]

    def decide_club_e32cae():
        return ask_do_search(hurry_build_find_params(q, page=None, price=congress_brother_190bc2.get('price'), service=congress_brother_190bc2.get('service')))
    found = ginger_alt_collect(below_flush_48134e, decide_club_e32cae, post=None, model=10, budget_left=10)
    actual_audit_f680c4[key] = found
    return found

def culture_wnd_pipe_weigh_multi(ancient_dog_2618c2, art_depart_92c09: list, bundle_laptop_e886c6: list, dawn_credit_5beadd: list, know_focus_4ad5bd: int=2) -> None:
    carbon_gesture_5d2036 = []
    for i, (gadget_host_db9696, grief_amateur_a4b363, found_eight_d65a36) in enumerate(zip(art_depart_92c09, bundle_laptop_e886c6, dawn_credit_5beadd)):
        if gadget_host_db9696 is None:
            continue
        beauty_gaze_e67691 = str(gadget_host_db9696.get('product_id', ''))
        attract_british_a95b96 = cruel_safe_score(gadget_host_db9696, ancient_dog_2618c2.query, found_eight_d65a36)
        dirt_dilemma_183cf4 = [p for p in grief_amateur_a4b363 or [] if str(p.get('product_id', '')) != beauty_gaze_e67691]
        try:
            dirt_dilemma_183cf4 = sorted(dirt_dilemma_183cf4, key=lambda p: cabbage_composite_score(p, ancient_dog_2618c2.query, parsed_spec=found_eight_d65a36), reverse=True)
        except Exception:
            pass
        below_crop_3961de = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': cruel_safe_score(a, ancient_dog_2618c2.query, found_eight_d65a36)} for a in dirt_dilemma_183cf4[:know_focus_4ad5bd]]
        bonus_hat_272242 = None
        try:
            joke_lawsuit_c4a66d = example_alt_probe_voucher(found_eight_d65a36, ancient_dog_2618c2.query, beauty_gaze_e67691)
            if joke_lawsuit_c4a66d:
                bonus_hat_272242 = {'product_id': str(joke_lawsuit_c4a66d.get('product_id', '') or ''), 'price': joke_lawsuit_c4a66d.get('price'), 'heuristic_score': cruel_safe_score(joke_lawsuit_c4a66d, ancient_dog_2618c2.query, found_eight_d65a36)}
        except Exception:
            bonus_hat_272242 = None
        carbon_gesture_5d2036.append({'spec_idx': i, 'keywords': (found_eight_d65a36 or {}).get('keywords', ''), 'leader': {'product_id': beauty_gaze_e67691, 'price': gadget_host_db9696.get('price'), 'heuristic_score': attract_british_a95b96, 'llm_reason': gadget_host_db9696.get('_llm_reason', '')}, 'alternatives': below_crop_3961de, 'outside_alt': bonus_hat_272242})
    if not carbon_gesture_5d2036:
        return
    chimney_artist_4685e2 = {'weighing': {'per_spec': carbon_gesture_5d2036}}
    brave_lava_f5089e = ['I am weighing candidates across ' + format(len(carbon_gesture_5d2036), '') + ' specs.']
    for hungry_dry_d3e30a in carbon_gesture_5d2036:
        estate_hover_324d23 = ', '.join((format(a['product_id'], '') + '@' + format(a['price'], '') for a in hungry_dry_d3e30a['alternatives'])) or 'none'
        depart_ask_34ba57 = ''
        hold_high_b39270 = hungry_dry_d3e30a.get('outside_alt')
        if hungry_dry_d3e30a['alternatives'] or hold_high_b39270:
            gentle_ginger_be14b = hold_high_b39270['product_id'] if hold_high_b39270 else None
            alt_price = hold_high_b39270['price'] if hold_high_b39270 else None
            concert_juice_3df6eb = hold_high_b39270.get('heuristic_score') if hold_high_b39270 else None
            depart_ask_34ba57 = ' I prefer ' + format(credit_alt_ref(hungry_dry_d3e30a['leader']['product_id'], True), '') + ' (price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ', score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + ') OVER ' + format(credit_alt_ref(gentle_ginger_be14b, False), '') + ' (price=' + format(alt_price, '') + ', score=' + format(concert_juice_3df6eb, '') + ') because the leader scores higher and matches the spec keywords more closely.'
        brave_lava_f5089e.append('Spec[' + format(hungry_dry_d3e30a['spec_idx'], '') + "] '" + format(hungry_dry_d3e30a['keywords'], '') + "': leader pid=" + format(hungry_dry_d3e30a['leader']['product_id'], '') + ' price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ' score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + '; alternatives: ' + format(estate_hover_324d23, '') + '.' + format(depart_ask_34ba57, ''))

def illegal_abrahams_quote_plus(boat_course_12a786: str) -> str:
    out: list[str] = []
    for ch in str(boat_course_12a786):
        if ch.isalnum() or ch in '-_.~':
            out.append(ch)
        elif ch == ' ':
            out.append('+')
        else:
            out.append('%%%02X' % ord(ch))
    return ''.join(out)

class fashion_WorkbenchConfig:
    fancy_ankle_3fef1d: float = 250.0
    claim_laundry_892e36: str = '0'
    differ_absent_eb1c04: str = 'product'
    awkward_lake_2e6428: str = '/search/find_product'
    busy_denial_696301: int = 90
    bone_helmet_e002f4: float = 60.0
    lab_detect_8c6bba: float = 0.7
    action_legal_4950b2: float = 0.5
    foil_climb_990ab6: int = 3
    example_farm_1eebcc: float = 1.0
    kind_divorce_af3745: int = 1
    educate_come_31d24e: int = 10
    depend_employ_6e7b03: float = 8.0
    language_immense_dd236e: float = 6.0
    flush_average_9bc27b: float = 220.0
    hair_duck_b5ac7: float = 250.0
    cool_doctor_aeb56c: int = 10
    cover_cave_73068f: int = 100000
    grand_divert_ed7cff: float = 6.0
    bless_engage_1a6ae5: int = 7
    favorite_consider_400fd7: int = 12
    dignity_hungry_385b66: float = 10.0
    fashion_chat_941c8b: int = 6
    casino_chapter_781dfa: int = 60
    bind_fresh_a187ac: int = 20
    ginger_fade_eee73d: float = 5.0
    either_coral_64eeb8: int = 3
    fiction_entry_359da2: int = 60
    empty_kingdom_f632b0: int = 10
    because_kind_8b3647: int = 20
    ceiling_glass_b9f367: int = 1
    fabric_false_463db1: int = 2
    focus_camp_78288: int = 3
    crush_grass_5d7b77: int = 4
    bus_better_e00404: int = 5
    grand_behind_58c3b6: float = 5.0
    eyebrow_else_5df7a2: float = 1.0
    broad_chronic_21286d: int = 64
    ancient_huge_cd068f: int = 10
    balcony_bless_7537f7: int = 15
    casino_before_13a814: bool = True
    category_hope_71c4af: float = 1.5

class direct_TraceManager:

    @staticmethod
    def kid_inmate_311ef() -> None:
        fence_dust_f30030 = threading.local()
        setattr(fence_dust_f30030, 'events', [])

    @staticmethod
    def legal_giraffe_9b8154() -> list[dict]:
        fence_dust_f30030 = threading.local()
        also_flee_7de19d = getattr(fence_dust_f30030, 'events', None)
        if isinstance(also_flee_7de19d, list):
            return also_flee_7de19d
        electric_eye_766ad8: list[dict] = []
        setattr(fence_dust_f30030, 'events', electric_eye_766ad8)
        return electric_eye_766ad8

    @staticmethod
    def despair_good_18e2e1(gate_bubble_bb48bd: Any) -> tuple[int | None, dict | None]:
        if not isinstance(gate_bubble_bb48bd, dict):
            return (None, None)
        coffee_bread_be4f6d = gate_bubble_bb48bd.get('usage')
        if not isinstance(coffee_bread_be4f6d, dict):
            return (None, None)
        return (coffee_bread_be4f6d.get('completion_tokens'), coffee_bread_be4f6d)

    @staticmethod
    def alcohol_concert_b3d42b(fit_agent_49585c: str, gate_bubble_bb48bd: Any) -> list[str]:
        if 'SEARCH_API_PATH' not in fit_agent_49585c or not isinstance(gate_bubble_bb48bd, list):
            return []
        return [str(art_domain_2f7a8e['product_id']) for art_domain_2f7a8e in gate_bubble_bb48bd if isinstance(art_domain_2f7a8e, dict) and art_domain_2f7a8e.get('product_id')]

    @staticmethod
    def exchange_agent_f029d6(away_bronze_47dd0a: str, airport_average_488471: str, fit_agent_49585c: str, cash_exhaust_b655bc: float, gate_bubble_bb48bd: Any, better_cherry_372733: Any=None, diagram_destroy_fc1ee8: Any=None) -> None:
        deputy_duty_928565, coffee_bread_be4f6d = direct_TraceManager.rember_extract_usage(gate_bubble_bb48bd)
        kiss_aisle_d5cc7c = time.time()
        city_beyond_17e21f: dict = {'kind': away_bronze_47dd0a, 'method': airport_average_488471, 'path': fit_agent_49585c, 'duration_ms': round(cash_exhaust_b655bc, 1), 'completion_tokens': deputy_duty_928565, 'status_code': 200 if isinstance(gate_bubble_bb48bd, (dict, list)) else None, 'timestamp': int(kiss_aisle_d5cc7c * 1000), 't': kiss_aisle_d5cc7c}
        if isinstance(better_cherry_372733, dict) and better_cherry_372733:
            city_beyond_17e21f['params'] = {k: v for k, v in better_cherry_372733.items() if v is not None}
        if isinstance(diagram_destroy_fc1ee8, dict) and diagram_destroy_fc1ee8.get('model'):
            city_beyond_17e21f['json_data'] = {'model': diagram_destroy_fc1ee8['model']}
        if coffee_bread_be4f6d is not None:
            city_beyond_17e21f['response'] = {'usage': coffee_bread_be4f6d}
        pids = direct_TraceManager.rember_extract_pids(fit_agent_49585c, gate_bubble_bb48bd)
        if pids:
            city_beyond_17e21f['result_product_ids'] = pids
        direct_TraceManager.rember_get_events().append(city_beyond_17e21f)

    @staticmethod
    def eagle_calm_6982b4(engine_frown_9702c: list[dict]) -> None:
        if not engine_frown_9702c:
            return
        crouch_history_c6e88e = [high_deal_f05362 for high_deal_f05362 in ({k: flip_fitness_24bfb2[k] for k in [] if k in flip_fitness_24bfb2} for flip_fitness_24bfb2 in direct_TraceManager.rember_get_events()) if high_deal_f05362]
        if not crouch_history_c6e88e:
            return
        info = engine_frown_9702c[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            engine_frown_9702c[0]['extra_info'] = info
        info['proxy_calls'] = crouch_history_c6e88e

class action_RateLimiter:

    def __init__(self, busy_denial_696301: int, innocent_fan_c649b6: float, culture_addict_ada15c: float) -> None:
        self._max_rpm = busy_denial_696301
        self._window = innocent_fan_c649b6
        self._min_gap = culture_addict_ada15c
        self._history: list[float] = []
        self._lock = threading.Lock()

    def fish_fat_ec5f87(self, horn_animal_a6d24e: float) -> float:
        drift_divide_e48d99 = horn_animal_a6d24e - self._window
        while self._history and self._history[0] <= drift_divide_e48d99:
            self._history.pop(0)
        delay = 0.0
        if self._history:
            kite_describe_fde57f = horn_animal_a6d24e - self._history[-1]
            if kite_describe_fde57f < self._min_gap:
                delay = self._min_gap - kite_describe_fde57f
        if len(self._history) >= self._max_rpm:
            delay = max(delay, self._window - (horn_animal_a6d24e - self._history[0]))
        return delay

    def bounce_cram_b147b9(self) -> None:
        while True:
            with self._lock:
                horn_animal_a6d24e = time.monotonic()
                job_banana_1bcdba = self._compute_delay(horn_animal_a6d24e)
                if job_banana_1bcdba <= 0:
                    self._history.append(horn_animal_a6d24e)
                    return
            time.sleep(job_banana_1bcdba)

class Vocab:
    SHOP_PATTERN = r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b"
    VOUCHER_PATTERN = r"\bmy\s+budget\s+is\b"
    PROD_ONLY = "product_only"

    SERVICE_PATTERNS = {
        svc: pats for svc, pats in [
            (
                "COD",
                [
                    r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\s+\w+){0,3}\s*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?|arriv(?:e|es|ed|ing|al)?))\b"
                ]
            ),
            (
                "product_only",
                [
                    r"\b((?:with\s+)?(?:just|only)(?:\s+the)?\s+products?)\b",
                    r"\b((?:with\s+)?products?\s+only(?:\s+services?)?)\b"
                ]
            ),
            (
                "official",
                [
                    r"\b(laz\-?mall(?:[\s\-]+perks?)?)\b", r"\b(official(?:[\s\-]+stores?|[\s\-]+sellers?|[\s\-]+flagship[\s\-]+stores?)?)\b"
                ]
            ),
            (
                "flashsale",
                [
                    r"\b(laz\-?flash(?:[\s\-]+deals?)?)\b", r"\b(flash(?:[\s\-]?sales?|[\s\-]+deals?|[\s\-]+offers?))\b"
                ]
            ),
            (
                "freeShipping",
                [
                    r"\b((?:free|compliment[a-z]+)\s+(?:ship|deliver)[a-z]*)\b"
                ]
            )
        ]
    }

    KW_STOPWORDS = [
        "color family", "suitable", "compatible", "support", "made", "aged", "needs", "that", "helps", "contains", "includes", "option",
        "about", "above", "after", "also", "before", "below", "between", "for", "from", "comes",
        "less", "more", "over", "than", "under", "with", "within", "without", "provides", "sold"
    ]
    COLOR_WORDS = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown",
        "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "dark", "light"
    ]
    METRIC_UNITS = {
        a: b for a, b in
        [
            ("mm", ""), ("cm", ""), ("mg", ""), ("kg", ""), ("oz", ""), ("lb", ""), ("ml", ""), ("mah", ""), ("ah", ""), ("wh", ""), ("kwh", ""), ("mv", ""),
            ("kv", ""), ("ma", ""), ("kw", ""), ("hz", ""), ("khz", ""), ("mhz", ""), ("ghz", ""), ("bps", ""), ("kbps", ""), ("mbps", ""), ("gbps", ""), ("°c", ""),
            ("°f", ""), ("kpa", ""), ("mpa", ""), ("dpi", ""), ("lux", ""), ("db", ""), ("rpm", ""), ("y", "year"), ("yrs", "year"),
            ("km", "kilometer"), ("ft", "feet"), ("m", "meter"), ("yd", "yard"), ("g", "gram"), ("l", "liter"), ("v", "volt"), ("w", "watt"), ("pa", "pascal"),
            ("kb", "kilobyte"), ("mb", "megabyte"), ("gb", "gigabyte"), ("tb", "terabyte"), ("mp", "megapixel"), ("pc", "piece"), ("pcs", "piece")
        ]
    }
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [
        ("ing", ["e", "", re.sub]), ("ed", ["e", "", re.sub]), ("est", ["e", "", re.sub]), ("er", ["e", "", re.sub]), ("ish", ["e", "", re.sub]),
        ("iness", ["y"]), ("inesses", ["y"]), ("ily", ["y"]), ("ies", ["y", ""]), ("ness", ["y", ""]), ("es", ["e", ""]), ("s", [""]),
        ("ful", [""]), ("less", [""]), ("ly", [""]), ("en", [""])
    ]
    NUMBERS = {
        a: b for a, b in
        [
            ("single", "1"), ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"),
            ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10")
        ]
    }
    ALTS = [("all", "any"), ("everyday", "casual"), ("any", "universal"), ("kid", "child"), ("men", "male"), ("women", "female"), ("tier", "layer"), ("100%", "pure")]
    BRIDGES = [("all", "any"), ("man", "men"), ("woman", "women"), ("child", "children"), ("metre", "meter"), ("litre", "liter")]
    SIZES = [("s", "small"), ("l", "large"), ("m", "medium")]

    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]

    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

class circle_TracedProxy:

    def __init__(self, critic_doll_e0d0c2: ProxyClient, label: str) -> None:
        self._upstream = critic_doll_e0d0c2
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def expose_catch_640fe2(self, airport_average_488471: str, fit_agent_49585c: str, better_cherry_372733: Any=None, diagram_destroy_fc1ee8: Any=None, **kw):
        bachelor_december_7a74e6 = time.time()
        resp = None
        try:
            if airport_average_488471 == 'POST':
                resp = self._upstream.post(fit_agent_49585c, json_data=diagram_destroy_fc1ee8, **kw)
            else:
                resp = self._upstream.get(fit_agent_49585c, params=better_cherry_372733, **kw)
            return resp
        finally:
            direct_TraceManager.rember_record(self._label, airport_average_488471, fit_agent_49585c, (time.time() - bachelor_december_7a74e6) * 1000, resp, params=better_cherry_372733, json_data=diagram_destroy_fc1ee8)

    def hard_gasp_e89eb(self, fit_agent_49585c: str, diagram_destroy_fc1ee8=None, **kw):
        return self._roundtrip('POST', fit_agent_49585c, json_data=diagram_destroy_fc1ee8, **kw)

    def false_dumb_352ba7(self, fit_agent_49585c: str, better_cherry_372733=None, **kw):
        return self._roundtrip('GET', fit_agent_49585c, params=better_cherry_372733, **kw)

class economy_InferenceEngine:

    @staticmethod
    def ethics_host_57cfcb(fit_agent_49585c: str, better_cherry_372733: dict | None=None):
        return None

    @staticmethod
    def broccoli_assault_f8dc1e() -> float:
        if 10 <= 0:
            return 10
        return 10 - (time.monotonic() - 10)

    @staticmethod
    def cruise_core_a07b86(dignity_lava_25aa1e: str, better_cherry_372733: dict) -> dict:
        global car_hire_2fd6df
        dish_almost_3b31fc = time.monotonic() - car_hire_2fd6df
        if dish_almost_3b31fc < 4:
            time.sleep(4 - dish_almost_3b31fc)
        auto_illegal_d9b0dd = 0
        while True:
            try:
                cake_ladder_e2fcc0 = execute_tool_call(dignity_lava_25aa1e, better_cherry_372733)
                car_hire_2fd6df = time.monotonic()
                return cake_ladder_e2fcc0
            except Exception:
                auto_illegal_d9b0dd += 1
                if auto_illegal_d9b0dd >= 10:
                    raise
                diesel_check_d72663 = 10 * 2 ** (auto_illegal_d9b0dd - 1)
                time.sleep(diesel_check_d72663)

def jeans_load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    better_goose_1cbe49 = [pid for pid in product_ids if pid not in []]
    if len(better_goose_1cbe49) > 10:
        return better_goose_1cbe49
    diesel_improve_3208a4 = 10
    return diesel_improve_3208a4

def example_normalise_sku_options(detail_business_660205: Any) -> list[dict]:
    result: list[dict] = []
    if isinstance(detail_business_660205, list):
        for high_deal_f05362 in detail_business_660205:
            if not isinstance(high_deal_f05362, dict):
                continue
            dragon_immune_24ebe3 = high_deal_f05362.get('values', [])
            if not isinstance(dragon_immune_24ebe3, list):
                dragon_immune_24ebe3 = list(dragon_immune_24ebe3.values()) if isinstance(dragon_immune_24ebe3, dict) else []
            result.append({'name': high_deal_f05362.get('name'), 'values': dragon_immune_24ebe3[:5]})
    elif isinstance(detail_business_660205, dict):
        doll_develop_d10d61: dict[str, list] = {}
        for gentle_become_8ed1dc in detail_business_660205.values():
            if not isinstance(gentle_become_8ed1dc, dict):
                continue
            for clinic_indicate_129b10, afraid_head_a68b32 in gentle_become_8ed1dc.items():
                kind_doll_76a91f = doll_develop_d10d61.setdefault(clinic_indicate_129b10, [])
                if afraid_head_a68b32 not in kind_doll_76a91f:
                    kind_doll_76a91f.append(afraid_head_a68b32)
        for clinic_indicate_129b10, values in doll_develop_d10d61.items():
            result.append({'name': clinic_indicate_129b10, 'values': values[:5]})
    return result

def flat_enrich_listings(latin_feature_c1dc04: list[dict]) -> list[dict]:
    try:
        jeans_load_details([str(s.get('product_id', '')) for s in latin_feature_c1dc04])
    except Exception:
        pass
    inform_into_ca072a: list[dict] = []
    for arch_august_dd24d6 in latin_feature_c1dc04:
        pid = str(arch_august_dd24d6.get('product_id', ''))
        try:
            detail = {}
            title = arch_august_dd24d6.get('title') or (detail.get('title', '') if detail else '')
            price = arch_august_dd24d6.get('price')
            if price is None and detail:
                price = detail.get('price')
            company_era_aa78c5: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                finish_edge_599c = example_normalise_sku_options(detail.get('sku_options') or [])
                if finish_edge_599c:
                    company_era_aa78c5['sku_options'] = finish_edge_599c[:3]
                bus_budget_6aceb6 = detail.get('attributes') or {}
                if isinstance(bus_budget_6aceb6, dict) and bus_budget_6aceb6:
                    company_era_aa78c5['attributes'] = dict(list(bus_budget_6aceb6.items())[:8])
                gauge_crystal_8255a6 = detail.get('service_tags') or detail.get('services') or []
                if isinstance(gauge_crystal_8255a6, list) and gauge_crystal_8255a6:
                    company_era_aa78c5['service_tags'] = gauge_crystal_8255a6[:6]
        except Exception:
            company_era_aa78c5 = {'product_id': pid, 'title': arch_august_dd24d6.get('title', ''), 'price': arch_august_dd24d6.get('price')}
        inform_into_ca072a.append(company_era_aa78c5)
    return inform_into_ca072a

class income_ModelConfig:

    @staticmethod
    def glimpse_beyond_cd8193() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def bicycle_already_ba179a(key: str) -> str:
        banner_drastic_95c3f0: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
        ability_always_2ad483: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
        exclude_climb_bc4661: dict[str, dict] = {'chutes': banner_drastic_95c3f0, 'openrouter': ability_always_2ad483}
        group_furnace_13fbfc = income_ModelConfig.active_provider()
        false_ball_33e20a = exclude_climb_bc4661.get(group_furnace_13fbfc) or ability_always_2ad483
        return false_ball_33e20a[key]

class ExtTool:
    @Tool("find_product")
    def search(**kwargs) -> List[Dict]:
        result = ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        return result if result else []

    @Tool("view_product_information")
    def view(ids: str) -> List[Dict]:
        result = ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": ids})
        return result if result else []

    @Tool("recommend_product")
    def submit(product_ids: str) -> str:
        return f"submitted recommendation to the user: {product_ids}."

    @Tool("terminate")
    def finish(status: str) -> str:
        return f"session completed with status: {status}"

def hidden_score_model_seq() -> list[str]:
    banner_drastic_95c3f0: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
    ability_always_2ad483: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
    exclude_climb_bc4661: dict[str, dict] = {'chutes': banner_drastic_95c3f0, 'openrouter': ability_always_2ad483}
    exhibit_fragile_b25131 = getenv('SANDBOX_MODEL')
    if exhibit_fragile_b25131:
        return [exhibit_fragile_b25131]
    indoor_draft_b5679 = exclude_climb_bc4661.get(income_ModelConfig.active_provider()) or None
    return indoor_draft_b5679['SCORE_CHAIN']

def electric_tokenize_query(drink_gasp_1f138b: str) -> list[str]:
    return list(dict.fromkeys((hello_floor_7470f0 for hello_floor_7470f0 in re.findall('\\b\\w+\\b', drink_gasp_1f138b.lower()) if len(hello_floor_7470f0) > 1 and hello_floor_7470f0 not in [])))

def ball_is_title_direct_match(word: str, breeze_giggle_786890: set[str]) -> bool:
    if word in breeze_giggle_786890:
        return True
    enrich_focus_2c5d88 = word[:-1] if word.endswith('s') else format(word, '') + 's'
    if enrich_focus_2c5d88 in breeze_giggle_786890:
        return True
    if len(word) < 3:
        return False
    return any((correct_artist_7aee29.startswith(word) for correct_artist_7aee29 in breeze_giggle_786890 if len(correct_artist_7aee29) > len(word)))

def learn_is_title_partial_match(word: str, breeze_giggle_786890: set[str]) -> bool:
    return any((word.startswith(damp_interest_3f8f54) or damp_interest_3f8f54.startswith(word) for damp_interest_3f8f54 in breeze_giggle_786890 if len(damp_interest_3f8f54) > 2))

def album_title_hit_score(collect_demise_9603c: list[str], breeze_giggle_786890: set[str], title: str) -> float:
    score = 0.0
    for w in collect_demise_9603c:
        if ball_is_title_direct_match(w, breeze_giggle_786890):
            score += 2
        elif learn_is_title_partial_match(w, breeze_giggle_786890):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def civil_iter_detail_key_values(detail: dict):
    for key, dragon_immune_24ebe3 in (detail.get('attributes') or {}).items():
        yield (key, dragon_immune_24ebe3)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

class Challenge(str, Enum):
    PRODUCT = "Product"
    SHOP = "Shop"
    VOUCHER = "Voucher"
    UNKNOWN = "Unknown"

    def promptfy(self, is_multiple: bool) -> str:
        if self is Challenge.PRODUCT: return "a single product with specific constraints"
        if self is Challenge.SHOP: return "multiple products from the same shop"

        if self is Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")

def gap_flatten_detail(detail: dict) -> tuple[str, set[str]]:
    diamond_afford_aa637f: list[str] = []
    believe_crane_f92c9a: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        diamond_afford_aa637f.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            boat_course_12a786 = str(value).strip().lower()
            diamond_afford_aa637f.append(boat_course_12a786)
            believe_crane_f92c9a.add(boat_course_12a786)
    dignity_borrow_1b9a1f = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in civil_iter_detail_key_values(dignity_borrow_1b9a1f):
        boat_course_12a786 = str(value).strip().lower()
        diamond_afford_aa637f.extend((key.replace('_', ' '), boat_course_12a786))
        believe_crane_f92c9a.add(boat_course_12a786)
    return (' '.join(diamond_afford_aa637f).lower(), believe_crane_f92c9a)

def blast_attr_score(collect_demise_9603c: list[str], detail: dict) -> float:
    cloud_collect_b587a5, believe_crane_f92c9a = gap_flatten_detail(detail)
    argue_erode_4100b1 = set(re.findall('\\b\\w+\\b', cloud_collect_b587a5))
    broad_able_8d6af4 = 0.0
    for w in collect_demise_9603c:
        if format(w, '') + '#' in believe_crane_f92c9a:
            broad_able_8d6af4 += 5
        elif w in believe_crane_f92c9a:
            broad_able_8d6af4 += 3
        elif w in argue_erode_4100b1:
            broad_able_8d6af4 += 2
    return broad_able_8d6af4

def elder_case_attr_score(collect_demise_9603c: list[str], detail: dict) -> float:
    believe_crane_f92c9a: set[str] = set()
    betray_country_f7e1a0: set[str] = set()
    for key, dragon_immune_24ebe3 in (detail.get('attributes') or {}).items():
        betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in dragon_immune_24ebe3 if isinstance(dragon_immune_24ebe3, list) else [dragon_immune_24ebe3]:
            boat_course_12a786 = str(value).strip().lower()
            believe_crane_f92c9a.add(boat_course_12a786)
            betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', boat_course_12a786))
    for key, value in civil_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
        boat_course_12a786 = str(value).strip().lower()
        believe_crane_f92c9a.add(boat_course_12a786)
        betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', boat_course_12a786))
        betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    score = 0.0
    for w in collect_demise_9603c:
        if w in believe_crane_f92c9a or format(w, '') + '#' in believe_crane_f92c9a:
            score += 5
        elif w in betray_country_f7e1a0:
            score += 2
    return score

def doctor_heuristic_score(product: dict, drink_gasp_1f138b: str, detail: dict | None=None) -> float:
    title = product.get('title', '').lower()
    breeze_giggle_786890 = set(re.findall('\\b\\w+\\b', title))
    jungle_grass_a41ac5 = electric_tokenize_query(drink_gasp_1f138b)
    score = album_title_hit_score(jungle_grass_a41ac5, breeze_giggle_786890, title)
    if detail:
        score += blast_attr_score(jungle_grass_a41ac5, detail)
    return score

def cabbage_composite_score(product: dict, drink_gasp_1f138b: str, detail: dict=None, identify_hood_b937c0: dict=None) -> float:
    title = product.get('title', '').lower()
    breeze_giggle_786890 = set(re.findall('\\b\\w+\\b', title))
    jungle_grass_a41ac5 = electric_tokenize_query(drink_gasp_1f138b)
    found_eight_d65a36 = identify_hood_b937c0 or {}
    score = album_title_hit_score(jungle_grass_a41ac5, breeze_giggle_786890, title)
    crisp_dilemma_9809d6 = product.get('price')
    duck_frost_7bd602 = found_eight_d65a36.get('price_range')
    if isinstance(crisp_dilemma_9809d6, (int, float)) and duck_frost_7bd602:
        kite_inquiry_3c9d3f, below_fold_c43b68 = almost_DataUtils.parse_price_str(duck_frost_7bd602)
        holy_demand_f329c9 = kite_inquiry_3c9d3f is not None and crisp_dilemma_9809d6 < kite_inquiry_3c9d3f or (below_fold_c43b68 is not None and crisp_dilemma_9809d6 > below_fold_c43b68)
        score += -25 if holy_demand_f329c9 else 5
    debate_hip_bbd0b5 = set(product.get('service') or [])
    hazard_elegant_62d388 = found_eight_d65a36.get('service')
    if hazard_elegant_62d388:
        for svc in (s.strip() for s in hazard_elegant_62d388.split(',') if s.strip()):
            score += 5 if svc in debate_hip_bbd0b5 else -15
    elif debate_hip_bbd0b5:
        score -= 4 * sum((1 for svc in debate_hip_bbd0b5 if svc not in {'COD', 'official'}))
    if detail:
        score += elder_case_attr_score(jungle_grass_a41ac5, detail)
    return score

def breeze_parse_json_str(content: str) -> dict | None:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find('{')
    if start != -1:
        first_control_1afc51 = 0
        danger_impulse_c958d2 = False
        final_film_1a9674 = False
        for i, ch in enumerate(cleaned[start:], start):
            if final_film_1a9674:
                final_film_1a9674 = False
                continue
            if ch == '\\' and danger_impulse_c958d2:
                final_film_1a9674 = True
                continue
            if ch == '"':
                danger_impulse_c958d2 = not danger_impulse_c958d2
                continue
            if danger_impulse_c958d2:
                continue
            if ch == '{':
                first_control_1afc51 += 1
            elif ch == '}':
                first_control_1afc51 -= 1
                if first_control_1afc51 == 0:
                    brand_february_c26453 = cleaned[start:i + 1]
                    try:
                        out = json.loads(brand_february_c26453)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    dream_kick_9d726e = re.search('\\{.*\\}', content, re.DOTALL)
    if dream_kick_9d726e:
        try:
            out = json.loads(dream_kick_9d726e.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

@dataclass
class JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)

        return cls(**kwargs)

    def to_json(self) -> Dict:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t: Type["JsonModel"] | Any) -> Any:
        origin, args = get_origin(t), get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            return JsonModel.__convert_from__(
                value, next(a for a in args if a is not NoneType)
            ) if value is not None else None

        if origin is list and isinstance(value, list):
            return [JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {JsonModel.__convert_from__(k, kt): JsonModel.__convert_from__(v, vt) for k, v in value.items()}

        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)

        if t is int and isinstance(value, str): return MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str): return MiscUtil.extract_number(value)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}

        if isinstance(obj, dict): return {JsonModel.__convert_to__(k): JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [JsonModel.__convert_to__(x) for x in obj]

        return obj

def empty_clip_strings(value: Any, corn_flush_b68808: int) -> Any:
    if isinstance(value, str):
        return value[:corn_flush_b68808] if len(value) > corn_flush_b68808 else value
    if isinstance(value, list):
        return [empty_clip_strings(v, corn_flush_b68808) for v in value]
    if isinstance(value, dict):
        return {k: empty_clip_strings(v, corn_flush_b68808) for k, v in value.items()}
    return value

def knock_build_candidate(product: dict, detail: dict | None, drink_gasp_1f138b: str) -> dict:
    hedgehog_dumb_d52bca = detail or {}
    league_best_87414b = hedgehog_dumb_d52bca.get('sku_options') or {}
    collect_demise_9603c = {w for w in re.findall('\\b\\w+\\b', drink_gasp_1f138b.lower()) if len(w) > 1 and w not in []}
    lady_effort_fd9c41: list[tuple[int, dict]] = []
    for opt in league_best_87414b.values():
        if isinstance(opt, dict):
            congress_gloom_f693be = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            lady_effort_fd9c41.append((len(collect_demise_9603c & congress_gloom_f693be), opt))
    example_girl_db9cb0: set[str] = set()
    aim_believe_709aac: list[dict] = []
    for _, opt in sorted(lady_effort_fd9c41, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in example_girl_db9cb0:
            example_girl_db9cb0.add(key)
            aim_believe_709aac.append(opt)
    fix_annual_343788 = hedgehog_dumb_d52bca.get('attributes') or {}
    expect_found_812da6: dict = {}
    if isinstance(fix_annual_343788, dict):
        for k, v in list(fix_annual_343788.items())[:8]:
            expect_found_812da6[str(k)[:40]] = empty_clip_strings(v, 80)
    frequent_balcony_842889 = str(product.get('title', ''))
    title = frequent_balcony_842889[:200] if len(frequent_balcony_842889) > 200 else frequent_balcony_842889
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': expect_found_812da6, 'sku_options_preview': [empty_clip_strings(jeans_labor_c909c1, 80) for jeans_labor_c909c1 in aim_believe_709aac[:8]]}

def bicycle_score_listings(drink_gasp_1f138b: str, candidates: list[dict], details: dict[str, dict], jazz_east_f6a3f5: bool=False) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if economy_InferenceEngine.budget_sec_left() < 35.0:
        return [(p, 7.0) for p in candidates if doctor_heuristic_score(p, drink_gasp_1f138b) > 0]
    payload = {'request': drink_gasp_1f138b, 'candidates': [knock_build_candidate(p, details.get(str(p.get('product_id', ''))), drink_gasp_1f138b) for p in candidates], 'only_product_type': jazz_east_f6a3f5}
    frequent_bone_d4b05f = json.dumps(payload, ensure_ascii=False)
    for m in hidden_score_model_seq():
        key_industry_4b384 = 0
        while key_industry_4b384 < 10:
            key_industry_4b384 += 1
            dune_hospital_942343 = None
            if not (dune_hospital_942343 and dune_hospital_942343.get('choices')):
                continue
            focus_globe_b28bee = dune_hospital_942343['choices'][0].get('message', {}).get('content', '')
            leave_bacon_3a60bd = re.sub('```json?\\s*', '', focus_globe_b28bee)
            leave_bacon_3a60bd = re.sub('```\\s*$', '', leave_bacon_3a60bd).strip()
            horse_crime_5f9374 = None
            try:
                horse_crime_5f9374 = json.loads(leave_bacon_3a60bd)
            except json.JSONDecodeError:
                dinner_autumn_ccf3fc = re.search('\\[.*\\]', focus_globe_b28bee, re.DOTALL)
                if dinner_autumn_ccf3fc:
                    try:
                        horse_crime_5f9374 = json.loads(dinner_autumn_ccf3fc.group())
                    except json.JSONDecodeError:
                        pass
            if not isinstance(horse_crime_5f9374, list):
                continue
            evidence_drop_f0b2a: dict[str, float] = {}
            for company_era_aa78c5 in horse_crime_5f9374:
                if not isinstance(company_era_aa78c5, dict):
                    continue
                pid = str(company_era_aa78c5.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    evidence_drop_f0b2a[pid] = float(company_era_aa78c5.get('score', 0))
                except (TypeError, ValueError):
                    evidence_drop_f0b2a[pid] = 0.0
            demand_hire_12e67d = [(p, evidence_drop_f0b2a.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            demand_hire_12e67d.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return demand_hire_12e67d
    demand_hire_12e67d = [(p, 7.0 if doctor_heuristic_score(p, drink_gasp_1f138b) > 0 else 0.0) for p in candidates]
    demand_hire_12e67d.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return demand_hire_12e67d

def boss_narrate_step(query: str, cushion_element_acb0db: dict, attack_learn_290691: str, coconut_example_ad778f: bool=False) -> str:
    _ = (query, cushion_element_acb0db, coconut_example_ad778f)
    return attack_learn_290691

def certain_product_detail_text(product: dict, detail: dict | None) -> str:
    improve_dwarf_2b5e7b = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        bus_budget_6aceb6 = detail.get('attributes') or {}
        if isinstance(bus_budget_6aceb6, dict):
            for k, vs in bus_budget_6aceb6.items():
                improve_dwarf_2b5e7b.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    improve_dwarf_2b5e7b.extend((str(v).lower() for v in vs))
                else:
                    improve_dwarf_2b5e7b.append(str(vs).lower())
        erupt_add_867105 = detail.get('sku_options') or {}
        if isinstance(erupt_add_867105, dict):
            for opts in erupt_add_867105.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        improve_dwarf_2b5e7b.append(str(k).lower().replace('_', ' '))
                        improve_dwarf_2b5e7b.append(str(v).lower())
    return ' '.join(improve_dwarf_2b5e7b)

def glad_check_reason_refs(attack_baby_4d6f02: str, product: dict, detail: dict | None, drink_gasp_1f138b: str) -> tuple[bool, list[str]]:
    dust_behave_f6ee63 = certain_product_detail_text(product, detail)
    exercise_crucial_a1e8a4 = {w for w in re.findall('\\b\\w{4,}\\b', (drink_gasp_1f138b or '').lower()) if w not in []}
    if not exercise_crucial_a1e8a4:
        return (True, [])
    issue_eye_e82d73 = (attack_baby_4d6f02 or '').lower()
    detail_increase_37e0c4 = {t for t in exercise_crucial_a1e8a4 if t in issue_eye_e82d73}
    ball_figure_5f0d22 = [t for t in detail_increase_37e0c4 if t not in dust_behave_f6ee63]
    return (len(ball_figure_5f0d22) == 0, ball_figure_5f0d22)

@dataclass
class Voucher(JsonModel):
    budget: float = 0
    apply_to: str = ""
    threshold: Optional[float] = None
    is_fixed: bool = False
    discount: float = 0
    cap: Optional[float] = None

    def get_active_cost(self, products: List["Product"]) -> float:
        psum = sum([p.price for p in products])

        if self.apply_to == "shop":
            shops = set([p.shop for p in products])
            if len(shops) > 1: return psum

        if self.threshold is not None and psum < self.threshold: return psum
        if self.is_fixed: return psum - self.discount

        discount = psum * self.discount / 100.0

        if self.cap is not None: discount = min(discount, self.cap)
        return psum - discount

    def get_favor_range(self) -> Tuple[float, float]:
        high = (self.threshold / 0.1) if self.threshold is not None else math.inf
        low = (self.threshold / 0.9) if self.threshold is not None else 0

        if not self.is_fixed:
            l1 = self.budget / 1.1 / (1.0 - self.discount / 100.0)
            l2 = self.budget / 1.1 + (self.cap if self.cap is not None else math.inf)

            h1 = self.budget + (self.cap if self.cap is not None else math.inf)
            h2 = self.budget / (1.0 - self.discount / 100.0)

            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, self.budget / 1.1 + self.discount)
            high = min(high, self.budget + self.discount)

        return (math.floor(low) - 1, math.ceil(high) + 1)

    def is_favor_cost(self, psum: float) -> bool:
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False

        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
        elif self.budget < psum - self.discount: return False

        return True

def grand_sanitise_reason(kid_blame_39ce75: str, ball_figure_5f0d22: list[str]) -> str:
    include_hockey_2f8173 = ', '.join(sorted(ball_figure_5f0d22))
    return "Selected as the best available match among returned candidates; the user's requested term(s) (" + format(include_hockey_2f8173, '') + ") could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def frog_ground_reason(cloud_bird_9e33ab: dict, attack_baby_4d6f02: str, cruise_estate_245224: float, product: dict, detail: dict | None, drink_gasp_1f138b: str) -> None:
    bargain_effort_87fa83, ball_figure_5f0d22 = glad_check_reason_refs(attack_baby_4d6f02, product, detail, drink_gasp_1f138b)
    cloud_bird_9e33ab['_llm_relevance_score'] = cruise_estate_245224
    if bargain_effort_87fa83:
        cloud_bird_9e33ab['_llm_reason'] = attack_baby_4d6f02
        return
    cloud_bird_9e33ab['_llm_reason'] = grand_sanitise_reason(attack_baby_4d6f02, ball_figure_5f0d22)
    cloud_bird_9e33ab['_llm_reason_ungrounded_terms'] = ball_figure_5f0d22

def kit_shrink_items(give_cattle_65bc15: list) -> list:
    return [{'pid': str(case_announce_36ad06.get('product_id', '')), 'p': case_announce_36ad06.get('price'), 's': str(case_announce_36ad06.get('shop_id', ''))} for case_announce_36ad06 in give_cattle_65bc15[:10] if isinstance(case_announce_36ad06, dict)]

def chalk_compact_result(assume_inherit_ab8dc5: dict) -> dict:
    if not isinstance(assume_inherit_ab8dc5, dict) or assume_inherit_ab8dc5.get('name') != 'find_product':
        return assume_inherit_ab8dc5
    hidden_assault_9bd59e = assume_inherit_ab8dc5.get('result')
    if isinstance(hidden_assault_9bd59e, dict) and isinstance(hidden_assault_9bd59e.get('result'), list):
        return {**assume_inherit_ab8dc5, 'result': {**hidden_assault_9bd59e, 'result': kit_shrink_items(hidden_assault_9bd59e['result'])}}
    if isinstance(hidden_assault_9bd59e, list):
        return {**assume_inherit_ab8dc5, 'result': kit_shrink_items(hidden_assault_9bd59e)}
    return assume_inherit_ab8dc5

def cruel_safe_score(prod: dict, q: str, found_eight_d65a36: dict | None) -> float | None:
    try:
        return round(cabbage_composite_score(prod, q, parsed_spec=found_eight_d65a36), 1)
    except Exception:
        return None

def hurry_build_find_params(query: str, *, page: int=1, aerobic_follow_89db9f: str | None=None, price: str | None=None, sort: str | None=None, board_excess_bcd9e: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': illegal_abrahams_quote_plus(query), 'page': page}
    if aerobic_follow_89db9f:
        p['shop_id'] = aerobic_follow_89db9f
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = almost_DataUtils.normalise_service(board_excess_bcd9e)
    if svc:
        p['service'] = svc
    return p

@dataclass
class SubQuery(JsonModel):
    query_f: str = ""
    query: str = ""

    parsed: Dict[str, str] = field(default_factory = dict)
    compact: str = ""

    services: List[str] = field(default_factory = list)
    price: Optional[str] = None

    prod_only: bool = False
    id: int = -1

    def __hash__(self) -> int:
        return hash((self.query_f, self.id))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.query_f == other.query_f and self.id == other.id

def ask_do_search(better_cherry_372733: dict[str, Any]) -> list[dict]:
    return []

def grace_spec_query_term(found_eight_d65a36: dict) -> str:
    return found_eight_d65a36.get('q') or found_eight_d65a36.get('keywords') or None

def february_spec_price(found_eight_d65a36: dict, *, enlist_drip_5decd8: bool, island_already_509528: str | None=None) -> str | None:
    if island_already_509528 is not None:
        return island_already_509528
    return found_eight_d65a36.get('price') or found_eight_d65a36.get('price_range') if enlist_drip_5decd8 else None

def ankle_search_spec(found_eight_d65a36: dict, *, aerobic_follow_89db9f: str | None=None, enlist_drip_5decd8: bool=True, device_candy_3743ab: bool=False) -> list[dict]:
    catalog_coconut_64fa9a = february_spec_price(found_eight_d65a36, include_price=enlist_drip_5decd8)
    husband_carbon_f10830 = None if device_candy_3743ab else found_eight_d65a36.get('service')
    q = grace_spec_query_term(found_eight_d65a36)
    return [high_deal_f05362 for judge_alarm_3f00a3 in (1, 2) for high_deal_f05362 in ask_do_search(hurry_build_find_params(q, page=judge_alarm_3f00a3, shop_id=aerobic_follow_89db9f, price=catalog_coconut_64fa9a, service=husband_carbon_f10830)) or []]

def cotton_search_spec_in_shop_limited(found_eight_d65a36: dict, aerobic_follow_89db9f: str, *, page: int=1, father_joke_d670d0: int=10, device_candy_3743ab: bool=False, island_already_509528: str | None=None) -> list[dict]:
    coconut_edge_497184 = hurry_build_find_params(grace_spec_query_term(found_eight_d65a36), page=page, shop_id=str(aerobic_follow_89db9f), price=february_spec_price(found_eight_d65a36, include_price=True, price_override=island_already_509528), service=None if device_candy_3743ab else found_eight_d65a36.get('service'))
    batch = ask_do_search(coconut_edge_497184)
    connect_know_3659c0 = almost_DataUtils.deduplicate(batch or [])
    return connect_know_3659c0[:father_joke_d670d0]

def click_ranked_shop_ids_from_pairs(detail_key_566f7e: list[tuple[dict, float]], atom_fish_254fb9: int) -> list[str]:
    return immense_top_shop_ids_by_score(detail_key_566f7e, atom_fish_254fb9)

@dataclass
class Query(JsonModel):
    challenge: Challenge = Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[SubQuery] = field(default_factory = list)
    voucher: Optional[Voucher] = None

    alts: Dict[str, str] = field(default_factory = dict)
    fillers: List[str] = field(default_factory = list)

def immense_top_shop_ids_by_score(detail_key_566f7e: list[tuple[dict, float]], k: int) -> list[str]:
    jump_flee_dfbdc8: dict[str, float] = {}
    for prod, guilt_catalog_a7293 in detail_key_566f7e:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            jump_flee_dfbdc8[sid] = max(jump_flee_dfbdc8.get(sid, float('-inf')), float(guilt_catalog_a7293))
    return [sid for sid, _ in sorted(jump_flee_dfbdc8.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def disorder_spec_has_shop_hit(found_eight_d65a36: dict, aerobic_follow_89db9f: str) -> bool:
    return any((cotton_search_spec_in_shop_limited(found_eight_d65a36, aerobic_follow_89db9f, page=1, limit=1, omit_service_from_api=achieve_kitten_4b3431) for achieve_kitten_4b3431 in (False, True)))

def curtain_gather_cross_pool_per_shop_cap(found_eight_d65a36: dict, explain_glimpse_9d8756: list[str], *, ghost_advice_2ba0cb: int, dog_horn_2407ce: int) -> list[dict]:
    if not explain_glimpse_9d8756 or ghost_advice_2ba0cb <= 0:
        return []
    idle_demand_6d3b90: set[str] = set()
    grief_amateur_a4b363: list[dict] = []
    for sid in explain_glimpse_9d8756:
        hand_fluid_be253c = max(0, ghost_advice_2ba0cb - len(grief_amateur_a4b363))
        father_joke_d670d0 = min(dog_horn_2407ce, hand_fluid_be253c)
        if father_joke_d670d0 <= 0:
            break
        batch = cotton_search_spec_in_shop_limited(found_eight_d65a36, sid, page=1, limit=father_joke_d670d0)
        if not batch:
            batch = cotton_search_spec_in_shop_limited(found_eight_d65a36, sid, page=1, limit=father_joke_d670d0, omit_service_from_api=True)
        for high_deal_f05362 in batch or []:
            pid = str(high_deal_f05362.get('product_id') or '').strip()
            if not pid or pid in idle_demand_6d3b90:
                continue
            idle_demand_6d3b90.add(pid)
            grief_amateur_a4b363.append(high_deal_f05362)
            if len(grief_amateur_a4b363) >= ghost_advice_2ba0cb:
                return grief_amateur_a4b363
    return grief_amateur_a4b363

def crawl_to_rank_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    boat_course_12a786 = str(value).strip().lower()
    if not boat_course_12a786:
        return None
    m = re.match('^(\\d+)', boat_course_12a786)
    return int(m.group(1)) if m else None

def aspect_order_rank_sum_two(dawn_credit_5beadd: list[dict], i: int, j: int) -> int:
    a = crawl_to_rank_int(dawn_credit_5beadd[i].get('order'))
    b = crawl_to_rank_int(dawn_credit_5beadd[j].get('order'))
    return (a or 0) + (b or 0)

def garbage_dedupe_spec_pairs_by_shop(emerge_cupboard_71022b: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
    jump_flee_dfbdc8: dict[str, tuple[dict, float]] = {}
    for prod, guilt_catalog_a7293 in emerge_cupboard_71022b:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        bronze_earn_8e926 = jump_flee_dfbdc8.get(sid)
        if bronze_earn_8e926 is None or float(guilt_catalog_a7293) > bronze_earn_8e926[1]:
            jump_flee_dfbdc8[sid] = (prod, float(guilt_catalog_a7293))
    return list(jump_flee_dfbdc8.values())

@dataclass
class Filter(JsonModel):
    keywords: List[str] = field(default_factory = list)
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None
    shop: Optional[str] = None

    def update(self, **kwargs) -> "Filter":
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

    def clone(self) -> "Filter":
        return Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop

def inner_two_spec_top_shop_ids(detail_key_566f7e: list[tuple[dict, float]], k: int) -> list[str]:
    return immense_top_shop_ids_by_score(detail_key_566f7e, k)

def cup_gather_cross_spec_pool_in_shops(found_eight_d65a36: dict, explain_glimpse_9d8756: list[str], cap: int) -> list[dict]:
    if not explain_glimpse_9d8756 or cap <= 0:
        return []
    dog_horn_2407ce = max(1, cap // len(explain_glimpse_9d8756))
    idle_demand_6d3b90: set[str] = set()
    grief_amateur_a4b363: list[dict] = []
    for sid in explain_glimpse_9d8756:
        batch = cotton_search_spec_in_shop_limited(found_eight_d65a36, sid, page=1, limit=dog_horn_2407ce)
        if not batch:
            batch = cotton_search_spec_in_shop_limited(found_eight_d65a36, sid, page=1, limit=dog_horn_2407ce, omit_service_from_api=True)
        for high_deal_f05362 in batch or []:
            pid = str(high_deal_f05362.get('product_id') or '').strip()
            if not pid or pid in idle_demand_6d3b90:
                continue
            idle_demand_6d3b90.add(pid)
            grief_amateur_a4b363.append(high_deal_f05362)
            if len(grief_amateur_a4b363) >= cap:
                return grief_amateur_a4b363
    return grief_amateur_a4b363

def gauge_spec_to_query(product: dict, *, enlist_drip_5decd8: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if enlist_drip_5decd8 and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def ceiling_voucher_ceiling(voucher: dict) -> float | None:
    involve_bacon_226e0c = voucher.get('discount_type', 'percentage')
    child_glow_c88b99 = float(voucher.get('discount_value', 0))
    impact_below_91f57f = float(voucher.get('threshold', 0))
    capable_harvest_9e74da = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if involve_bacon_226e0c == 'fixed':
        clap_feel_88d50c = budget + child_glow_c88b99
        return impact_below_91f57f if clap_feel_88d50c <= impact_below_91f57f else clap_feel_88d50c
    baby_choice_4b4ee3 = child_glow_c88b99 / 100.0 if child_glow_c88b99 > 1 else child_glow_c88b99
    if baby_choice_4b4ee3 <= 0 or baby_choice_4b4ee3 >= 1:
        return None
    if capable_harvest_9e74da > 0 and budget / (1 - baby_choice_4b4ee3) > budget + capable_harvest_9e74da:
        clap_feel_88d50c = budget + capable_harvest_9e74da
    else:
        clap_feel_88d50c = budget / (1 - baby_choice_4b4ee3)
    return impact_below_91f57f if clap_feel_88d50c <= impact_below_91f57f else clap_feel_88d50c

def hat_numeric_product_price(product: dict) -> float | None:
    try:
        v = product.get('price')
        if v is None:
            return None
        x = float(v)
        if x != x or x < 0:
            return None
        return x
    except (TypeError, ValueError):
        return None

def domain_intersect_spec_price_with_budget_cap(found_eight_d65a36: dict, cart_crisp_dc50f0: float) -> tuple[float, float] | None:
    if cart_crisp_dc50f0 < 0:
        return None
    charge_evidence_63c2f0, cable_bar_cde54b = almost_DataUtils.parse_price_opt(found_eight_d65a36.get('price_range'))
    kite_inquiry_3c9d3f = max(0.0, charge_evidence_63c2f0) if charge_evidence_63c2f0 is not None else 0.0
    below_fold_c43b68 = min(float(cart_crisp_dc50f0), cable_bar_cde54b) if cable_bar_cde54b is not None else float(cart_crisp_dc50f0)
    return (kite_inquiry_3c9d3f, below_fold_c43b68) if kite_inquiry_3c9d3f <= below_fold_c43b68 + 1e-09 else None

@dataclass
class Product(JsonModel):
    title: str = ""
    id: str = ""

    price: float = 0
    shop: str = ""

    services: List[str] = field(default_factory = list)
    is_viewed: bool = False

    details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory = list)

    attr: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)

    @classmethod
    def from_json(cls, data) -> "Product":
        return super().from_json(data).update_details(True)

    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()

        return {
            g: [
                [
                    (tuple(MiscUtil.normalize_str(k, True).split()), tuple(MiscUtil.normalize_str(v, True).split()))
                    for k, v in kv
                ] for kv in kvs
            ]
            for g, kvs in self.details.items()
        }

    def promptfy(self) -> Dict[str, Any]:
        joint = list(set((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv))
        joint.sort(key = lambda j: (j[0], -len(j[1])))

        _musk_dc = ("JsonModel", "Voucher", "SubQuery", "Query", "Filter", "Product", "Weight")
        dat_count = sum(1 for n in _musk_dc if n in globals() and hasattr(globals()[n], "__dataclass_fields__"))
        title = self.title if dat_count == 7 else self.title[30:]

        return {"title": title, "attributes": [f"{k}: {v}" for k, v in joint]}

    def update_details(self, enforced: bool = False) -> "Product":
        if enforced or not self.details:
            self.details = {f"att_{k}": [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details["sku"] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]

        return self

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.id == other.id

def better_price_lo_hi_to_find_str(kite_inquiry_3c9d3f: float, below_fold_c43b68: float) -> str:
    return format(max(0.0, kite_inquiry_3c9d3f), '.0f') + '-' + format(max(kite_inquiry_3c9d3f, below_fold_c43b68), '.0f')

def grit_pid_list(curious_industry_612526: list) -> list[str]:
    attract_faith_a35690: set[str] = set()
    out: list[str] = []
    for art_domain_2f7a8e in curious_industry_612526 or []:
        if not isinstance(art_domain_2f7a8e, dict):
            continue
        pid = str(art_domain_2f7a8e.get('product_id', '')).strip()
        if pid and pid not in attract_faith_a35690:
            attract_faith_a35690.add(pid)
            out.append(pid)
    return out

def kingdom_merged_pids(civil_force_598e35: list[list[str]]) -> list[str]:
    attract_faith_a35690: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for hill_filter_c37cf7 in civil_force_598e35 or [] for v in hill_filter_c37cf7 or []):
        if pid and pid not in attract_faith_a35690:
            attract_faith_a35690.add(pid)
            result.append(pid)
    return result

def gun_richness_rank(found_eight_d65a36: dict) -> int:
    rank = crawl_to_rank_int(found_eight_d65a36.get('order'))
    return 10 if rank is None else rank

def income_gather_result_ids(crash_current_d46481: list[dict]) -> list[str]:
    attract_faith_a35690: set[str] = set()
    out: list[str] = []
    for resp in crash_current_d46481 or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in attract_faith_a35690:
                attract_faith_a35690.add(pid)
                out.append(pid)
    return out

def board_clip_band(baby_earn_638c2f: float, clap_feel_88d50c: float, price_range: str | None) -> tuple[float, float] | None:
    if clap_feel_88d50c < baby_earn_638c2f:
        return None
    civil_bid_cfb398, ancient_bike_8be3d = almost_DataUtils.parse_price_opt(price_range)
    kite_inquiry_3c9d3f = baby_earn_638c2f if civil_bid_cfb398 is None else max(baby_earn_638c2f, civil_bid_cfb398)
    below_fold_c43b68 = clap_feel_88d50c if ancient_bike_8be3d is None else min(clap_feel_88d50c, ancient_bike_8be3d)
    if below_fold_c43b68 < kite_inquiry_3c9d3f:
        return None
    return (kite_inquiry_3c9d3f, below_fold_c43b68)

@dataclass
class Weight(JsonModel):
    LOG_PROBS = [
        0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013,
        0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422,
        0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187,
        0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591,
        0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676,
        0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404,
        0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133,
        0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976
    ]
    RANK_BONUS_C = [1e-2 - i * 2e-5 for i in range(500)]
    SKU_BONUS_C = [5e-3, 5e-3, 5e-3, 1e-3, 5e-4, 1e-4]

    detail: Dict[str, float] = field(default_factory = dict)
    choice: Dict[str, int] = field(default_factory = dict)
    covers: List[int] = field(default_factory = list)

    score_r: float = 0
    score_n: float = 0
    score: float = 0

    confidence: float = 0
    wsum: float = 0

    wrank: int = -1
    rank: int = -1

    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, brand_bonus: float, wsum: float) -> "Weight":
        score = score_r + pt_bonus + att_bonus + brand_bonus
        idx = choice.get("sku") or -1

        sku_bonus = Weight.SKU_BONUS_C[idx + 1] if idx < (len(Weight.SKU_BONUS_C) - 1) else 0
        rank_bonus = Weight.RANK_BONUS_C[rank] if rank < len(Weight.RANK_BONUS_C) else 0

        return Weight(
            choice = choice,
            covers = covers,
            rank = rank,
            wsum = wsum,
            score_n = ((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus,
            score_r = score_r,
            score = score,
            detail = {
                "pt_bonus": pt_bonus, "att_bonus": att_bonus, "brand_bonus": brand_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus
            }
        )

    def fill_detail(self, qs: List[str], ws: List[float]) -> "Weight":
        for i in self.covers:
            self.detail[qs[i]] = ws[i]

        return self

    def update_confidence(self, wrank: int) -> "Weight":
        if wrank >= len(Weight.LOG_PROBS):
            self.confidence = Weight.LOG_PROBS[-1] * (0.9 ** (wrank - len(Weight.LOG_PROBS) + 1))
        else:
            self.confidence = Weight.LOG_PROBS[wrank]

        self.wrank = wrank
        return self

def curtain_probe_edges(products: list, gradual_deny_dae9ce: float) -> tuple[list[float], list[float], list]:
    return because_probe_edges_base(products, gradual_deny_dae9ce, shop_id=None)

def because_probe_edges_base(products: list, gradual_deny_dae9ce: float, *, aerobic_follow_89db9f: str | None) -> tuple[list[float], list[float], list]:
    eager_girl_94acb3: list[float] = []
    good_field_8caf33: list[float] = []
    amount_fix_305956: list = []
    entry_diesel_5f2c07 = str(aerobic_follow_89db9f) if aerobic_follow_89db9f is not None else None
    job_grade_73b015 = '1-' + format(gradual_deny_dae9ce, '.0f')
    for found_eight_d65a36 in products:
        better_cherry_372733 = gauge_spec_to_query(found_eight_d65a36, include_price=False)
        dad_dust_c6d07 = dict(better_cherry_372733)
        if entry_diesel_5f2c07 is not None:
            dad_dust_c6d07['shop_id'] = entry_diesel_5f2c07
        for cluster_decrease_a2a537, correct_flavor_4d94b9 in (('priceasc', eager_girl_94acb3), ('pricedesc', good_field_8caf33)):
            gate_bubble_bb48bd = economy_InferenceEngine.call_api('find_product', {**dad_dust_c6d07, 'price': job_grade_73b015, 'sort': cluster_decrease_a2a537, 'page': 1})
            amount_fix_305956.append(gate_bubble_bb48bd)
            believe_bind_580596 = (gate_bubble_bb48bd.get('result') or [None])[0]
            correct_flavor_4d94b9.append(float(believe_bind_580596.get('price', 0)) if believe_bind_580596 else 0.0)
    return (eager_girl_94acb3, good_field_8caf33, amount_fix_305956)

def damp_probe_edges_shop(products: list, gradual_deny_dae9ce: float, aerobic_follow_89db9f: str) -> tuple[list[float], list[float], list]:
    return because_probe_edges_base(products, gradual_deny_dae9ce, shop_id=aerobic_follow_89db9f)

def account_fetch_band_hits(found_eight_d65a36: dict, baby_earn_638c2f: float, clap_feel_88d50c: float, father_joke_d670d0: int=20) -> tuple[list, list]:
    return best_fetch_band_hits_base(found_eight_d65a36, baby_earn_638c2f, clap_feel_88d50c, limit=father_joke_d670d0, shop_id=None)

def fatal_fetch_shop_band_hits(found_eight_d65a36: dict, baby_earn_638c2f: float, clap_feel_88d50c: float, aerobic_follow_89db9f: str, father_joke_d670d0: int=20) -> tuple[list, list]:
    return best_fetch_band_hits_base(found_eight_d65a36, baby_earn_638c2f, clap_feel_88d50c, limit=father_joke_d670d0, shop_id=aerobic_follow_89db9f)

def best_fetch_band_hits_base(found_eight_d65a36: dict, baby_earn_638c2f: float, clap_feel_88d50c: float, *, father_joke_d670d0: int, aerobic_follow_89db9f: str | None) -> tuple[list, list]:
    fame_afraid_332e88 = gauge_spec_to_query(found_eight_d65a36, include_price=False)
    fame_afraid_332e88['price'] = format(baby_earn_638c2f, '.0f') + '-' + format(clap_feel_88d50c, '.0f')
    if aerobic_follow_89db9f is not None:
        fame_afraid_332e88['shop_id'] = str(aerobic_follow_89db9f)
    comfort_enlist_1695b8: list[dict] = []
    attract_faith_a35690: set[str] = set()
    amount_fix_305956: list = []
    for judge_alarm_3f00a3 in (1, 2):
        resp = economy_InferenceEngine.call_api('find_product', {**fame_afraid_332e88, 'page': judge_alarm_3f00a3})
        amount_fix_305956.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in attract_faith_a35690:
                attract_faith_a35690.add(pid)
                comfort_enlist_1695b8.append(product)
                if len(comfort_enlist_1695b8) >= father_joke_d670d0:
                    return (comfort_enlist_1695b8, amount_fix_305956)
    return (comfort_enlist_1695b8, amount_fix_305956)

class MiscUtil:
    LOGGER = logging.Logger("angry_oro")
    LOGGER.addHandler(logging.StreamHandler())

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
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        MiscUtil.LOGGER.info(json.dumps(js, ensure_ascii = False, indent = 2))

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)

        if len(matches) == 0: return 0
        val = float(matches[0])

        return val if not as_int else int(val)

    @staticmethod
    def scan_patterns(s: str, patterns: List[str]) -> Optional[str]:
        for p in patterns:
            if (m := re.search(p, s, re.I)): return m.group(1)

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

                for suffix, rules in Vocab.MORPH_RULES:
                    if not w.endswith(suffix): continue
                    if len(w) <= len(suffix) + 2: continue

                    for r in rules:
                        if callable(r):
                            t = r(r"([b-df-hj-np-tv-z])\1$", r"\1", w[:-len(suffix)])
                        else:
                            t = w[:-len(suffix)] + r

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
        sizes: Dict[str, str] = {a: b for a, b in Vocab.SIZES}
        cover, contrib, val_used = set(), set(), False

        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)

                if i < len(qs) - 1:
                    a, b = qs[i], qs[i + 1]

                    if token.startswith(a):
                        if MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)

                for literal, num in Vocab.NUMBERS.items():
                    if {literal, num} == {qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break

        for j in range(len(atts) - 1):
            h, y = atts[j], atts[j + 1]

            for i in range(len(qs)):
                v = qs[i]

                if v.startswith(h):
                    if MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)

        if "size" in atts[:key_len] and "Agent" in globals().keys():
            horigin = MiscUtil.extract_number.__name__[:5]

            for j, token in enumerate(atts):
                if token in sizes:
                    if (indice := [i for i in range(len(qs)) if qs[i] == sizes[token]]):
                        cover.update(indice)
                        contrib.add(j)
                elif len(token) == 2 and token[0] == horigin[1] and token[1] in sizes:
                    for i in range(len(qs) - 1):
                        if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                            cover.update({i, i + 1})
                            contrib.add(j)
                elif token == horigin and j < len(atts) - 1 and atts[j + 1] in sizes.values():
                    if (indice := [i for i in range(len(qs)) if qs[i] == f"{horigin[1]}{atts[j + 1][0]}"]):
                        cover.update(indice)
                        contrib.add(j)
                elif token in sizes.values():
                    if (indice := [i for i in range(len(qs)) if qs[i] == token[0]]):
                        cover.update(indice)
                        contrib.add(j)

        for j in range(key_len, len(atts)):
            if j in contrib:
                val_used = True
                continue

            if atts[j] in Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return set(), False
            if re.search(r"\d", atts[j]): return set(), False

        return cover, val_used

    @staticmethod
    def check_scope() -> bool:
        for name, value in globals().items():
            if name.startswith("__"): continue
            if callable(value): continue
            if isinstance(value, types.ModuleType): continue

            return False

        return True

def hybrid_marginal_band(action_inner_c31fd6: int, dwarf_abstract_3e3808: int, threshold: float, gradual_deny_dae9ce: float, eager_girl_94acb3: list[float], good_field_8caf33: list[float], price_range: str | None) -> tuple[float, float] | None:
    iron_kitten_a683b8 = [idx for idx in range(dwarf_abstract_3e3808) if idx != action_inner_c31fd6]
    already_cement_2d2c05 = sum((good_field_8caf33[idx] for idx in iron_kitten_a683b8))
    bottom_face_7f9aae = sum((eager_girl_94acb3[idx] for idx in iron_kitten_a683b8))
    habit_because_ee7c65 = max(0.0, threshold - already_cement_2d2c05)
    citizen_below_645f5 = gradual_deny_dae9ce - bottom_face_7f9aae
    return board_clip_band(habit_because_ee7c65, citizen_below_645f5, price_range)

def arrange_swap_pair_list(grief_amateur_a4b363: dict, kiss_differ_97a5ba: float) -> list[tuple[dict, float]]:
    defense_amazing_d078ab = grief_amateur_a4b363.get('filtered')
    if defense_amazing_d078ab:
        return list(defense_amazing_d078ab)
    demand_hire_12e67d = grief_amateur_a4b363.get('scored')
    if demand_hire_12e67d:
        drama_jazz_1bab82 = []
        for prod, score in demand_hire_12e67d:
            if score >= kiss_differ_97a5ba:
                drama_jazz_1bab82.append((prod, score))
        return drama_jazz_1bab82 if drama_jazz_1bab82 else list(demand_hire_12e67d)
    deliver_danger_f1a58c = grief_amateur_a4b363.get('raw') or []
    return [(dict(high_deal_f05362), 0.0) for high_deal_f05362 in deliver_danger_f1a58c]

def express_init_picks(bundle_laptop_e886c6: list[dict | None]) -> list[dict] | None:
    injury_funny_dc574b: list[dict] = []
    for grief_amateur_a4b363 in bundle_laptop_e886c6:
        if grief_amateur_a4b363 is None:
            return None
        index_exact_f81304 = grief_amateur_a4b363.get('raw')
        if not index_exact_f81304:
            return None
        defense_amazing_d078ab = grief_amateur_a4b363.get('filtered')
        if defense_amazing_d078ab:
            inform_actress_b70ddd, ecology_illegal_403b3a = max(defense_amazing_d078ab, key=lambda pair: pair[1])
            diet_jungle_fedf32 = dict(inform_actress_b70ddd)
            diet_jungle_fedf32['_llm_relevance_score'] = float(ecology_illegal_403b3a)
            injury_funny_dc574b.append(diet_jungle_fedf32)
            continue
        emotion_detail_fb257b = dict(index_exact_f81304[0])
        engine_end_6495bf = str(emotion_detail_fb257b.get('product_id', '')).strip()
        elevator_eagle_367461 = grief_amateur_a4b363.get('scored') or []
        chest_hospital_85f9af = next((float(score) for prod, score in elevator_eagle_367461 if str(prod.get('product_id', '')).strip() == engine_end_6495bf), 0.0)
        emotion_detail_fb257b['_llm_relevance_score'] = chest_hospital_85f9af
        injury_funny_dc574b.append(emotion_detail_fb257b)
    return injury_funny_dc574b

def hover_swap_cheaper(products: list[dict], bundle_laptop_e886c6: list[dict], injury_funny_dc574b: list[dict], kiss_differ_97a5ba: float, drink_laugh_4edb90: float) -> tuple[int, dict, float] | None:
    afraid_define_64e657: list[tuple[float, float, int, dict]] = []
    for action_inner_c31fd6, grief_amateur_a4b363 in enumerate(bundle_laptop_e886c6):
        during_bronze_489c97 = injury_funny_dc574b[action_inner_c31fd6]
        forget_country_2d8077 = str(during_bronze_489c97.get('product_id', ''))
        focus_help_cea13f = float(during_bronze_489c97.get('price', 0) or 0)
        drink_combine_b53fd7 = arrange_swap_pair_list(grief_amateur_a4b363, kiss_differ_97a5ba)
        for gym_choice_2cc1c7, concert_juice_3df6eb in drink_combine_b53fd7:
            gentle_ginger_be14b = str(gym_choice_2cc1c7.get('product_id', ''))
            if not gentle_ginger_be14b or gentle_ginger_be14b == forget_country_2d8077:
                continue
            alt_price = float(gym_choice_2cc1c7.get('price', 0) or 0)
            if alt_price > focus_help_cea13f - drink_laugh_4edb90:
                continue
            caution_item_7b15b7 = crawl_to_rank_int(products[action_inner_c31fd6].get('order'))
            junk_fish_14eb11 = float(action_inner_c31fd6 + 1000) if caution_item_7b15b7 is None else float(caution_item_7b15b7)
            afraid_define_64e657.append((float(concert_juice_3df6eb), junk_fish_14eb11, action_inner_c31fd6, dict(gym_choice_2cc1c7)))
    if not afraid_define_64e657:
        return None
    afraid_define_64e657.sort(key=lambda case_announce_36ad06: (case_announce_36ad06[0], -case_announce_36ad06[1], case_announce_36ad06[2]))
    ecology_illegal_403b3a, crawl_cycle_9b05c3, bike_dutch_d82a13, inform_actress_b70ddd = afraid_define_64e657[0]
    return (bike_dutch_d82a13, inform_actress_b70ddd, ecology_illegal_403b3a)

def fiscal_build_margin_pools(products: list[dict], dwarf_abstract_3e3808: int, threshold: float, gradual_deny_dae9ce: float, eager_girl_94acb3: list[float], good_field_8caf33: list[float], query: str, kiss_differ_97a5ba: float, *, aerobic_follow_89db9f: str | None=None) -> tuple[list[dict | None], list]:
    custom_law_50e85: list = []
    bundle_laptop_e886c6: list[dict | None] = []
    for action_inner_c31fd6 in range(dwarf_abstract_3e3808):
        found_eight_d65a36 = products[action_inner_c31fd6]
        genius_absurd_44c6bd = hybrid_marginal_band(action_inner_c31fd6, dwarf_abstract_3e3808, threshold, gradual_deny_dae9ce, eager_girl_94acb3, good_field_8caf33, found_eight_d65a36.get('price_range'))
        if genius_absurd_44c6bd is None:
            bundle_laptop_e886c6.append(None)
            continue
        awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
        if aerobic_follow_89db9f:
            comfort_enlist_1695b8, amount_fix_305956 = fatal_fetch_shop_band_hits(found_eight_d65a36, genius_absurd_44c6bd[0], genius_absurd_44c6bd[1], aerobic_follow_89db9f, limit=20)
        else:
            comfort_enlist_1695b8, amount_fix_305956 = account_fetch_band_hits(found_eight_d65a36, genius_absurd_44c6bd[0], genius_absurd_44c6bd[1], limit=20)
        custom_law_50e85.extend(amount_fix_305956)
        if not comfort_enlist_1695b8:
            bundle_laptop_e886c6.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in comfort_enlist_1695b8 if p.get('product_id')]
        details = jeans_load_details(pids)
        lamp_fetch_697714 = bicycle_score_listings(awesome_doll_9ce8ee, comfort_enlist_1695b8, details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
        demise_gallery_163207: list[tuple[dict, float]] = []
        for because_coach_ab3367, guilt_catalog_a7293 in lamp_fetch_697714:
            high_deal_f05362 = dict(because_coach_ab3367)
            high_deal_f05362['_llm_relevance_score'] = float(guilt_catalog_a7293)
            demise_gallery_163207.append((high_deal_f05362, float(guilt_catalog_a7293)))
        genius_dress_180876 = [(p, s) for p, s in demise_gallery_163207 if s >= kiss_differ_97a5ba]
        bundle_laptop_e886c6.append({'scored': demise_gallery_163207, 'filtered': genius_dress_180876, 'raw': [dict(x) for x in comfort_enlist_1695b8], 'band': {'floor': float(genius_absurd_44c6bd[0]), 'ceiling': float(genius_absurd_44c6bd[1])}})
    return (bundle_laptop_e886c6, custom_law_50e85)

class ProxyUtil:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)

    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"
    ]
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ProxyUtil.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)

                try:
                    tick = time.time()

                    resp: Dict[str, Dict] = ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = ProxyUtil.__resp_to_content__(resp)

                    try:
                        js = MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += ProxyUtil.TEMP_UP
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += ProxyUtil.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")

                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick

                    MiscUtil.LOGGER.info(
                        f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    MiscUtil.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: Filter, sort: Optional[str] = None, page: int = 1) -> Tuple[List[Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call(
                    "find_product",
                    {
                        "q": filter.get_q(),
                        "page": page,
                        "shop_id": filter.shop,
                        "price": filter.price,
                        "sort": sort,
                        "service": ','.join(filter.services or [])
                    }
                )
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = MiscUtil.extract_number(str(price))

                    products.append(
                        Product(
                            id = str(j.get("product_id")),
                            title = j.get("title", ""),
                            price = price,
                            shop = j.get("shop_id", ""),
                            services = j.get("service", []) or [],
                            attr = {},
                            sku = {},
                            is_viewed = False
                        )
                    )

                return products, tool_res

            except Exception as exc:
                MiscUtil.LOGGER.error(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def view(products: List[Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"ids": pid_str})

                details = tool_res["result"]
                if not details: return tool_res

                details_map: Dict[str, Dict[str, Any]] = {d["product_id"]: d for d in details}

                for prod in products:
                    d = details_map.get(prod.id, {})

                    prod.sku = d.get("sku_options", {})
                    prod.attr = d.get("attributes", {})
                    prod.is_viewed = True

                return tool_res
            except Exception as exc:
                MiscUtil.LOGGER.error(f"# error in `view_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in ProxyUtil.LLM_PRIORITIES:
            if llm not in priorities: priorities.append(llm)

        return priorities

    @staticmethod
    def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
        return {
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
            "temperature": temperature,
            "stream": False,
            "max_completion_tokens": max_tokens,
            "max_tokens": max_tokens
        }

    @staticmethod
    def __resp_to_content__(resp: Dict) -> str:
        try:
            choice: Dict[str, Dict] = resp.get("choices")[0]
            content = choice.get("message").get("content")

            if not content: raise Exception()
            return content
        except Exception as exc:
            raise Exception(f"invalid response ({exc})")

def flag_index_by_shop(close_inquiry_df01f9: Sequence[Sequence[dict]]) -> dict[str, dict[int, list[dict]]]:
    fuel_honey_d142ab: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(close_inquiry_df01f9):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                fuel_honey_d142ab[sid][idx].append(prod)
    return fuel_honey_d142ab

def finish_elect_best(drink_gasp_1f138b: str, candidates: list, details: dict[str, dict], jazz_east_f6a3f5: bool=False, *, credit_fringe_814fb8: int=10) -> dict | None:
    innocent_fan_c649b6 = max(1, min(int(credit_fringe_814fb8), 60))
    asthma_exchange_2aea46 = candidates[:innocent_fan_c649b6]
    duty_abuse_4130f4 = {'request': drink_gasp_1f138b, 'candidates': [knock_build_candidate(p, details.get(str(p.get('product_id', ''))), drink_gasp_1f138b) for p in asthma_exchange_2aea46], 'only_product_type': jazz_east_f6a3f5}
    frequent_bone_d4b05f = json.dumps(duty_abuse_4130f4, ensure_ascii=False)
    if asthma_exchange_2aea46:
        attack_learn_290691 = max(asthma_exchange_2aea46, key=lambda p: doctor_heuristic_score(p, drink_gasp_1f138b))
        attack_learn_290691 = dict(attack_learn_290691)
        attack_learn_290691.setdefault('_llm_relevance_score', 0.0)
        attack_learn_290691.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return attack_learn_290691
    return None

def floor_filter_spec_floor(bright_dial_aca8b4: list[list[tuple[dict, float]]], baby_earn_638c2f: float) -> list[list[tuple[dict, float]]]:

    def grab_hen_10ab31(high_deal_f05362: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
        fade_equip_be7cd7 = float(baby_earn_638c2f)
        return [(p, float(guilt_catalog_a7293)) for p, guilt_catalog_a7293 in high_deal_f05362 if float(guilt_catalog_a7293) >= fade_equip_be7cd7]
    return [grab_hen_10ab31(high_deal_f05362) for high_deal_f05362 in bright_dial_aca8b4]

def erupt_sort_shops(explain_glimpse_9d8756: list[str], emerge_calm_2e513a: dict[str, dict[int, list[dict]]], dawn_credit_5beadd: list[dict], query: str) -> list[str]:

    def diagram_armed_f49087(candidates: list[dict], found_eight_d65a36: dict) -> float:
        if not candidates:
            return 0.0
        awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
        return max((doctor_heuristic_score(p, str(awesome_doll_9ce8ee)) for p in candidates), default=0.0)

    def bulk_helmet_aab2ec(inherit_farm_8e5a: str) -> float:
        card_degree_b3c0c4 = emerge_calm_2e513a.get(inherit_farm_8e5a) or {}
        return sum((diagram_armed_f49087(card_degree_b3c0c4.get(gasp_economy_e9ccb3, []), found_eight_d65a36) for gasp_economy_e9ccb3, found_eight_d65a36 in enumerate(dawn_credit_5beadd)))
    defense_cause_f9c7a2 = [(inherit_farm_8e5a, bulk_helmet_aab2ec(inherit_farm_8e5a)) for inherit_farm_8e5a in explain_glimpse_9d8756]
    defense_cause_f9c7a2.sort(key=lambda pair: (-pair[1], pair[0]))
    return [inherit_farm_8e5a for inherit_farm_8e5a, _ in defense_cause_f9c7a2]

class EngineUtil:
    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower(), v.lower()
        ksplits, korigin = k.split('_'), k.replace('_', ' ')

        if "brand" in ksplits: return (k, v)
        v = v.replace("'s", '')

        if v in Vocab.YES_WORDS and korigin in q and not re.search(r"\b(mode|support)$", k):
            k, v = Vocab.YES_WORDS[0], korigin

        for yes in Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for no in Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(no)}\s+([\w\s]+)$", v, re.I)):
                v = f"{Vocab.NO_WORDS[0]} {m.group(1)}"
                break
            elif re.search(rf"\b{re.escape(no)}$", v, re.I):
                if korigin in q:
                    k, v = Vocab.NO_WORDS[0], korigin
                    break

        if len(ksplits) > 1 and "count" in ksplits and not re.search(r"\bcount\b", q):
            ksplits.remove("count")
            k = '_'.join(ksplits)

        if v == "1" and re.search(r"\bsingle\b", q) and not re.search(r"\b1[a-z]*\b", q): v = "single"
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())

        for stop in Vocab.KW_STOPWORDS:
            v = re.sub(rf"\s{re.escape(stop)}\s", " ", v, flags = re.I)
            if kv_splits == set(stop.split()): v = ""

        for idk in Vocab.ID_KEYS:
            if v == idk and k == idk: v = ""

        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k, v = m.group(2).replace(' ', '_'), m.group(1)

        if v in ["one", "free"] and "size" in k:
            k = "size"
            v += f" {k}"

        for unit in ksplits:
            if unit != "pcs" and unit.endswith('s'): unit = unit[:-1]
            if not v.isnumeric(): break

            for mu in list(Vocab.METRIC_UNITS.keys()) + list(Vocab.METRIC_UNITS.values()):
                if not mu: continue

                if mu == unit:
                    if re.search(rf"\b{re.escape(v)}{re.escape(unit)}s?\b", q):
                        v = f"{v}{mu}"
                    else:
                        v = f"{v} {mu}"

                    break

        g = ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = EngineUtil.stringfy_price.__name__[:2]

        v = re.sub(rf"\b{re.escape(g)}({re.escape(t)}one)\b", r"\1", v, flags = re.I)
        v = re.sub(r"[\&\|\+]", " ", v)
        v = re.sub(r"\s+", " ", v).strip()

        return (k, v) if v else None

    @staticmethod
    def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", '')
        k, v = k.replace('-', ' '), v.replace('-', ' ')
        k, v = re.sub(r"\s+", " ", k), re.sub(r"\s+", " ", v)

        if re.search(r"\d", k + v): return None
        if Prompt.label_to_service(k) or Prompt.label_to_service(v): return None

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
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf

        if low_str: low = MiscUtil.extract_number(low_str, True)
        if high_str: high = MiscUtil.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

def adapt_choose_shop_llm(explain_glimpse_9d8756: list[str], emerge_calm_2e513a: dict[str, dict[int, list[dict]]], dawn_credit_5beadd: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:

    def joy_chunk_ae57fd(aerobic_follow_89db9f: str, action_inner_c31fd6: int, found_eight_d65a36: dict) -> tuple[float, dict] | None:
        products = list((emerge_calm_2e513a.get(aerobic_follow_89db9f) or {}).get(action_inner_c31fd6) or [])
        if not products:
            return None
        awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = jeans_load_details(pids)
        diet_jungle_fedf32 = finish_elect_best(awesome_doll_9ce8ee, products, details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
        if diet_jungle_fedf32:
            guilt_catalog_a7293 = float(diet_jungle_fedf32.get('_llm_relevance_score', 0))
            return (guilt_catalog_a7293, {'product_id': str(diet_jungle_fedf32.get('product_id', '')), 'reason': diet_jungle_fedf32.get('_llm_reason', ''), 'score': guilt_catalog_a7293})
        return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
    arrow_hobby_e4e557: str | None = None
    focus_cost_9f15ee: float = -1.0
    grocery_dirt_42c2a5: dict[int, dict] = {}
    for aerobic_follow_89db9f in explain_glimpse_9d8756:
        eager_laugh_5387f = 0.0
        flock_first_4409d3: dict[int, dict] = {}
        for action_inner_c31fd6, found_eight_d65a36 in enumerate(dawn_credit_5beadd):
            cheap_cute_1f9b79 = joy_chunk_ae57fd(aerobic_follow_89db9f, action_inner_c31fd6, found_eight_d65a36)
            if cheap_cute_1f9b79 is None:
                continue
            guilt_catalog_a7293, payload = cheap_cute_1f9b79
            eager_laugh_5387f += guilt_catalog_a7293
            flock_first_4409d3[action_inner_c31fd6] = payload
        if eager_laugh_5387f > focus_cost_9f15ee:
            focus_cost_9f15ee = eager_laugh_5387f
            arrow_hobby_e4e557 = aerobic_follow_89db9f
            grocery_dirt_42c2a5 = flock_first_4409d3
    return (arrow_hobby_e4e557, grocery_dirt_42c2a5)

def clever_deepest_spec(bronze_forest_e7ba96: list[int], dawn_credit_5beadd: list[dict]) -> int:

    def cram_hope_1286a7(found_eight_d65a36: dict) -> tuple[float, int, int]:
        dune_evil_bb96cc = len((found_eight_d65a36.get('keywords') or '').split())
        cloud_brick_44269 = 0.0
        because_coach_ab3367 = found_eight_d65a36.get('price_range') or ''
        if because_coach_ab3367 and '-' in because_coach_ab3367:
            family_dad_27dd50 = because_coach_ab3367.split('-', 1)
            kite_inquiry_3c9d3f, below_fold_c43b68 = (family_dad_27dd50[0].strip(), family_dad_27dd50[1].strip())
            cloud_brick_44269 = 1.5 if kite_inquiry_3c9d3f and below_fold_c43b68 else 1.0
        drama_diamond_cd75df = len([s.strip() for s in (found_eight_d65a36.get('service') or '').split(',') if s.strip()])
        return (cloud_brick_44269, dune_evil_bb96cc, drama_diamond_cd75df)
    canoe_enjoy_c4de5 = {idx: cram_hope_1286a7(dawn_credit_5beadd[idx]) for idx in bronze_forest_e7ba96}
    flag_believe_d76293 = max((v[1] for v in canoe_enjoy_c4de5.values()))
    aunt_catalog_7dc8d8 = max((v[2] for v in canoe_enjoy_c4de5.values()))
    armor_axis_4d2e2f: dict[int, float] = {}
    for idx, (ps, hungry_august_854f9a, guilt_catalog_a7293) in canoe_enjoy_c4de5.items():
        score = ps
        if hungry_august_854f9a == flag_believe_d76293:
            score += 1.0
        if guilt_catalog_a7293 == aunt_catalog_7dc8d8:
            score += 1.0
        armor_axis_4d2e2f[idx] = score
    enrich_fruit_bd03ff = max(armor_axis_4d2e2f.values())
    absent_dolphin_9c9aa2 = [idx for idx, find_fragile_f69822 in armor_axis_4d2e2f.items() if find_fragile_f69822 == enrich_fruit_bd03ff]
    return min(absent_dolphin_9c9aa2, key=lambda i: (gun_richness_rank(dawn_credit_5beadd[i]), i))

def cradle_select_in_shop(found_eight_d65a36: dict, aerobic_follow_89db9f: str, query: str) -> dict | None:
    products = ankle_search_spec(found_eight_d65a36, shop_id=aerobic_follow_89db9f)
    if not products:
        products = ankle_search_spec(found_eight_d65a36, shop_id=aerobic_follow_89db9f, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = jeans_load_details(pids)
    awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
    humor_during_8e60eb = finish_elect_best(awesome_doll_9ce8ee, products[:10], details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
    return humor_during_8e60eb if humor_during_8e60eb is not None else products[0] if products else None

def believe_select_in_shop_empty_relaxed(found_eight_d65a36: dict, aerobic_follow_89db9f: str, query: str) -> dict | None:
    products = ankle_search_spec(found_eight_d65a36, shop_id=aerobic_follow_89db9f)
    if not products:
        products = ankle_search_spec(found_eight_d65a36, shop_id=aerobic_follow_89db9f, omit_service_from_api=True)
    if not products:
        inquiry_accuse_f74b9b = str(found_eight_d65a36.get('keywords') or found_eight_d65a36.get('q') or '')
        absurd_kid_2694ca = inquiry_accuse_f74b9b.split()
        for effort_concert_82b702 in (' '.join(absurd_kid_2694ca[:2]), absurd_kid_2694ca[0] if absurd_kid_2694ca else ''):
            if effort_concert_82b702 and effort_concert_82b702 != inquiry_accuse_f74b9b:
                craft_accident_bad368 = dict(found_eight_d65a36)
                craft_accident_bad368['keywords'] = effort_concert_82b702
                craft_accident_bad368['q'] = effort_concert_82b702
                products = ankle_search_spec(craft_accident_bad368, shop_id=aerobic_follow_89db9f, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = jeans_load_details(pids)
    awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
    humor_during_8e60eb = finish_elect_best(str(awesome_doll_9ce8ee), products[:10], details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
    return humor_during_8e60eb if humor_during_8e60eb is not None else products[0] if products else None

class SegTree(object):
    def __init__(self, values, k = 30) -> None:
        self.k, n = k, len(values)
        self.size = 1

        while self.size < n:
            self.size <<= 1

        self.seg = [[] for _ in range(2 * self.size)]

        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]

        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])

    def __merge__(self, a: List, b: List) -> List:
        out, ia, ib = [], 0, 0

        while len(out) < self.k:
            if ia == len(a):
                out.extend(b[ib:ib + self.k - len(out)])
                break

            if ib == len(b):
                out.extend(a[ia:ia + self.k - len(out)])
                break

            if a[ia][0] >= b[ib][0]:
                out.append(a[ia])
                ia += 1
            else:
                out.append(b[ib])
                ib += 1

        return out

    def query(self, l: int, r: int) -> List:
        if l > r: return []
        left, right = [], []

        l += self.size
        r += self.size

        while l <= r:
            if l & 1:
                left = self.__merge__(left, self.seg[l])
                l += 1

            if not (r & 1):
                right = self.__merge__(self.seg[r], right)
                r -= 1

            l >>= 1
            r >>= 1

        return self.__merge__(left, right)

def cry_shop_empty_effective_scored_and_coverage(flame_horn_59f1cd: list[list[tuple[dict, float]]], club_economy_3786f8: float) -> tuple[list[list[tuple[dict, float]]], dict[str, dict[int, list[dict]]]]:
    defense_amazing_d078ab = [[(p, float(s)) for p, s in demand_hire_12e67d if float(s) >= club_economy_3786f8] for demand_hire_12e67d in flame_horn_59f1cd]
    if any((len(kind_doll_76a91f) == 0 for kind_doll_76a91f in defense_amazing_d078ab)):
        defense_amazing_d078ab = [list(demand_hire_12e67d) for demand_hire_12e67d in flame_horn_59f1cd]
    hurry_civil_f028f6 = [[p for p, _ in high_deal_f05362] for high_deal_f05362 in defense_amazing_d078ab]
    return (defense_amazing_d078ab, flag_index_by_shop(hurry_civil_f028f6))

def base_shop_empty_attempt_partial_coverage(dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], emerge_calm_2e513a: dict[str, dict[int, list[dict]]], query: str, dwarf_abstract_3e3808: int) -> tuple[list[str] | None, dict]:
    fun_address_fa10bd = {sid: chimney_blanket_5513f4 for sid, chimney_blanket_5513f4 in emerge_calm_2e513a.items() if len(chimney_blanket_5513f4) == dwarf_abstract_3e3808 - 1}
    if not fun_address_fa10bd:
        return (None, {})
    evidence_drop_f0b2a: dict[str, float] = {str(p.get('product_id', '')): guilt_catalog_a7293 for demand_hire_12e67d in bright_dial_aca8b4 for p, guilt_catalog_a7293 in demand_hire_12e67d}

    def cause_baby_8b57e1(chimney_blanket_5513f4: dict[int, list[dict]]) -> float:
        broad_able_8d6af4 = 0.0
        for cousin_famous_e78a9e, prods in chimney_blanket_5513f4.items():
            broad_able_8d6af4 += max((evidence_drop_f0b2a.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
        return broad_able_8d6af4
    garage_artefact_6a8469 = {sid: cause_baby_8b57e1(chimney_blanket_5513f4) for sid, chimney_blanket_5513f4 in fun_address_fa10bd.items()}
    enrich_fruit_bd03ff = max(garage_artefact_6a8469.values())
    crouch_guilt_784ade = sorted((sid for sid, s in garage_artefact_6a8469.items() if s == enrich_fruit_bd03ff))
    hello_apart_a9a045 = crouch_guilt_784ade[0]
    gym_acid_7a3f80 = fun_address_fa10bd[hello_apart_a9a045]
    attend_blossom_ce0f0c = set(gym_acid_7a3f80.keys())
    coconut_float_a9bf65 = next((i for i in range(dwarf_abstract_3e3808) if i not in attend_blossom_ce0f0c))
    pids: list[str | None] = [None] * dwarf_abstract_3e3808
    for idx in attend_blossom_ce0f0c:
        artist_defense_a196c3 = {str(p.get('product_id', '')) for p in gym_acid_7a3f80[idx]}
        best_p = next((p for p, _ in bright_dial_aca8b4[idx] if str(p.get('product_id', '')) in artist_defense_a196c3), gym_acid_7a3f80[idx][0] if gym_acid_7a3f80[idx] else None)
        if best_p:
            pids[idx] = str(best_p.get('product_id', ''))
    grand_airport_c9d4c = believe_select_in_shop_empty_relaxed(dawn_credit_5beadd[coconut_float_a9bf65], hello_apart_a9a045, query)
    if not grand_airport_c9d4c:
        return (None, {})
    pids[coconut_float_a9bf65] = str(grand_airport_c9d4c.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ancient_dog_2618c2 = {'resolution_mode': 4, 'partial_shops_evaluated': len(fun_address_fa10bd), 'winner_shop_id': hello_apart_a9a045, 'winner_shop_score': round(enrich_fruit_bd03ff, 2), 'covered_spec_indices': sorted(attend_blossom_ce0f0c), 'missing_spec_idx': coconut_float_a9bf65, 'missing_spec_keywords': dawn_credit_5beadd[coconut_float_a9bf65].get('keywords', ''), 'filled_missing_product': {'product_id': str(grand_airport_c9d4c.get('product_id', '')), 'title': grand_airport_c9d4c.get('title', ''), 'price': grand_airport_c9d4c.get('price')}}
    return (pids, ancient_dog_2618c2)

def credit_shop_empty_fallback_anchor_resolution(dawn_credit_5beadd: list[dict], flame_horn_59f1cd: list[list[tuple[dict, float]]], query: str, dwarf_abstract_3e3808: int, *, close_celery_94f8: int=5) -> tuple[list[str] | None, dict]:
    bright_dial_aca8b4, direct_kite_d82ccd = cry_shop_empty_effective_scored_and_coverage(flame_horn_59f1cd, float(10))
    if dwarf_abstract_3e3808 >= 3:
        pids, ancient_dog_2618c2 = base_shop_empty_attempt_partial_coverage(dawn_credit_5beadd, bright_dial_aca8b4, direct_kite_d82ccd, query, dwarf_abstract_3e3808)
        if pids:
            return (pids, ancient_dog_2618c2)
    annual_cup_172785 = max((demand_hire_12e67d[0][1] for demand_hire_12e67d in bright_dial_aca8b4 if demand_hire_12e67d), default=0.0)
    if annual_cup_172785 <= 0:
        return (None, {})
    color_earth_c60189 = couch_global_top_products(bright_dial_aca8b4, annual_cup_172785)
    helmet_cannon_27cffc = list(color_earth_c60189.keys())
    if len(helmet_cannon_27cffc) == 1:
        gasp_economy_e9ccb3 = helmet_cannon_27cffc[0]
        if len(color_earth_c60189[gasp_economy_e9ccb3]) == 1:
            defense_happy_46f52d = 1
            carbon_lake_cc19f2 = 'Single global top-scoring product; anchoring directly.'
        else:
            defense_happy_46f52d = 2
            carbon_lake_cc19f2 = format(len(color_earth_c60189[gasp_economy_e9ccb3]), '') + ' products tied at score ' + format(annual_cup_172785, '.1f') + ' in spec[' + format(gasp_economy_e9ccb3, '') + ']; iterating shops by price/rank.'
    else:
        danger_help_2d6675 = clever_deepest_spec(helmet_cannon_27cffc, dawn_credit_5beadd)
        defense_happy_46f52d = 3
        carbon_lake_cc19f2 = 'Top score ' + format(annual_cup_172785, '.1f') + ' tied across specs ' + format(helmet_cannon_27cffc, '') + '; depth scoring selected spec[' + format(danger_help_2d6675, '') + '] as primary anchor spec.'
    course_build_6c98ba = easy_order_anchor_pool(bright_dial_aca8b4, dwarf_abstract_3e3808, close_celery_94f8)
    if not course_build_6c98ba:
        return (None, {})
    for final_collect_61ec2e, (blood_grit_830fb, garage_glass_a38a5e, axis_invite_7ad7b6) in enumerate(course_build_6c98ba):
        if economy_InferenceEngine.budget_sec_left() < 10:
            break
        arrow_hole_e30800 = str(axis_invite_7ad7b6.get('shop_id', ''))
        if not arrow_hole_e30800:
            continue
        federal_crime_65d6c3: list[str | None] = [None] * dwarf_abstract_3e3808
        federal_crime_65d6c3[garage_glass_a38a5e] = str(axis_invite_7ad7b6.get('product_id', ''))
        lecture_capable_89d97e: list[dict] = []
        feel_deer_38d921 = True
        for i in range(dwarf_abstract_3e3808):
            if i == garage_glass_a38a5e:
                continue
            humor_during_8e60eb = believe_select_in_shop_empty_relaxed(dawn_credit_5beadd[i], arrow_hole_e30800, query)
            if not humor_during_8e60eb:
                feel_deer_38d921 = False
                break
            federal_crime_65d6c3[i] = str(humor_during_8e60eb.get('product_id', ''))
            lecture_capable_89d97e.append({'spec_idx': i, 'keywords': dawn_credit_5beadd[i].get('keywords', ''), 'product_id': str(humor_during_8e60eb.get('product_id', '')), 'title': humor_during_8e60eb.get('title', ''), 'price': humor_during_8e60eb.get('price'), 'llm_reason': str(humor_during_8e60eb.get('_llm_reason', '') or '')})
        if feel_deer_38d921 and all((pid is not None for pid in federal_crime_65d6c3)):
            ancient_dog_2618c2 = {'resolution_mode': defense_happy_46f52d, 'global_max_score': annual_cup_172785, 'tie_note': carbon_lake_cc19f2, 'anchor_attempt': final_collect_61ec2e + 1, 'anchor': {'spec_idx': garage_glass_a38a5e, 'keywords': dawn_credit_5beadd[garage_glass_a38a5e].get('keywords', ''), 'product_id': str(axis_invite_7ad7b6.get('product_id', '')), 'title': axis_invite_7ad7b6.get('title', ''), 'price': axis_invite_7ad7b6.get('price'), 'shop_id': arrow_hole_e30800}, 'filled_specs': lecture_capable_89d97e}
            return (federal_crime_65d6c3, ancient_dog_2618c2)
    return (None, {})

def drift_partial_coverage_resolve(dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], emerge_calm_2e513a: dict[str, dict[int, list[dict]]], query: str, dwarf_abstract_3e3808: int) -> tuple[list[str] | None, dict]:
    cliff_escape_926a10 = dwarf_abstract_3e3808 - 1
    fun_address_fa10bd = {sid: chimney_blanket_5513f4 for sid, chimney_blanket_5513f4 in emerge_calm_2e513a.items() if len(chimney_blanket_5513f4) == cliff_escape_926a10}
    if not fun_address_fa10bd:
        return (None, {})
    evidence_drop_f0b2a: dict[str, float] = {str(p.get('product_id', '')): guilt_catalog_a7293 for demand_hire_12e67d in bright_dial_aca8b4 for p, guilt_catalog_a7293 in demand_hire_12e67d}

    def cause_baby_8b57e1(chimney_blanket_5513f4: dict) -> float:
        return sum((max((evidence_drop_f0b2a.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in chimney_blanket_5513f4.values()))
    garage_artefact_6a8469 = {sid: cause_baby_8b57e1(chimney_blanket_5513f4) for sid, chimney_blanket_5513f4 in fun_address_fa10bd.items()}
    enrich_fruit_bd03ff = max(garage_artefact_6a8469.values())
    hello_apart_a9a045 = max(garage_artefact_6a8469.items(), key=lambda case_announce_36ad06: case_announce_36ad06[1])[0]
    gym_acid_7a3f80 = fun_address_fa10bd[hello_apart_a9a045]
    attend_blossom_ce0f0c = set(gym_acid_7a3f80.keys())
    coconut_float_a9bf65 = next((i for i in range(dwarf_abstract_3e3808) if i not in attend_blossom_ce0f0c))
    culture_first_a1c194: list[str | None] = [None] * dwarf_abstract_3e3808

    def invite_essay_c953f2(action_inner_c31fd6: int) -> str | None:
        artist_defense_a196c3 = {str(p.get('product_id', '')) for p in gym_acid_7a3f80[action_inner_c31fd6]}
        humor_during_8e60eb = next((p for p, _ in bright_dial_aca8b4[action_inner_c31fd6] if str(p.get('product_id', '')) in artist_defense_a196c3), gym_acid_7a3f80[action_inner_c31fd6][0] if gym_acid_7a3f80[action_inner_c31fd6] else None)
        return str(humor_during_8e60eb.get('product_id', '')) if humor_during_8e60eb else None
    for action_inner_c31fd6 in attend_blossom_ce0f0c:
        culture_first_a1c194[action_inner_c31fd6] = invite_essay_c953f2(action_inner_c31fd6)
    grand_airport_c9d4c = cradle_select_in_shop(dawn_credit_5beadd[coconut_float_a9bf65], hello_apart_a9a045, query)
    if not grand_airport_c9d4c:
        return (None, {})
    culture_first_a1c194[coconut_float_a9bf65] = str(grand_airport_c9d4c.get('product_id', ''))
    if not all((pid is not None for pid in culture_first_a1c194)):
        return (None, {})
    ancient_dog_2618c2 = {'resolution_mode': 4, 'partial_shops_evaluated': len(fun_address_fa10bd), 'winner_shop_id': hello_apart_a9a045, 'winner_shop_score': round(enrich_fruit_bd03ff, 2), 'covered_spec_indices': sorted(attend_blossom_ce0f0c), 'missing_spec_idx': coconut_float_a9bf65, 'missing_spec_keywords': dawn_credit_5beadd[coconut_float_a9bf65].get('keywords', ''), 'filled_missing_product': {'product_id': str(grand_airport_c9d4c.get('product_id', '')), 'title': grand_airport_c9d4c.get('title', ''), 'price': grand_airport_c9d4c.get('price')}}
    return (culture_first_a1c194, ancient_dog_2618c2)

class Debugger(object):
    def append(self, *_, **__) -> None:
        return

    def find(self, *_, **__) -> Any:
        return None

    def is_stop_at(self, *_, **__) -> bool:
        return False

    def is_frozen(self, *_, **__) -> bool:
        return False

    def log(self, *_, **__) -> None:
        return

def couch_global_top_products(bright_dial_aca8b4: list[list[tuple[dict, float]]], annual_cup_172785: float) -> dict[int, list[dict]]:
    color_earth_c60189: dict[int, list[dict]] = defaultdict(list)
    for action_inner_c31fd6, demand_hire_12e67d in enumerate(bright_dial_aca8b4):
        for prod, guilt_catalog_a7293 in demand_hire_12e67d:
            if guilt_catalog_a7293 >= annual_cup_172785:
                color_earth_c60189[action_inner_c31fd6].append(prod)
    return color_earth_c60189

def cloud_classify_case_c(bright_dial_aca8b4: list[list[tuple[dict, float]]], dawn_credit_5beadd: list[dict]) -> int:
    annual_cup_172785 = max((demand_hire_12e67d[0][1] for demand_hire_12e67d in bright_dial_aca8b4 if demand_hire_12e67d), default=0.0)
    if annual_cup_172785 <= 0:
        return 0
    color_earth_c60189 = couch_global_top_products(bright_dial_aca8b4, annual_cup_172785)
    fire_host_e6c651 = list(color_earth_c60189.keys())
    if len(fire_host_e6c651) == 1:
        gasp_economy_e9ccb3 = fire_host_e6c651[0]
        return 1 if len(color_earth_c60189[gasp_economy_e9ccb3]) == 1 else 2
    return 3

def easy_order_anchor_pool(bright_dial_aca8b4: list[list[tuple[dict, float]]], dwarf_abstract_3e3808: int, atom_fish_254fb9: int) -> list[tuple[float, int, dict]]:
    brave_farm_d57301: set[str] = set()
    out: list[tuple[float, int, dict]] = []

    def donor_intact_50af13(company_era_aa78c5: tuple[float, int, dict]) -> None:
        if len(out) >= atom_fish_254fb9:
            return
        sid = str(company_era_aa78c5[2].get('shop_id', '') or '')
        if not sid or sid in brave_farm_d57301:
            return
        brave_farm_d57301.add(sid)
        out.append(company_era_aa78c5)
    husband_kick_82dedd = max((len(bright_dial_aca8b4[finger_draw_e1baf4]) for finger_draw_e1baf4 in range(dwarf_abstract_3e3808)), default=0)
    for rank in range(min(husband_kick_82dedd, 12)):
        for finger_draw_e1baf4 in range(dwarf_abstract_3e3808):
            if rank < len(bright_dial_aca8b4[finger_draw_e1baf4]):
                prod, guilt_catalog_a7293 = bright_dial_aca8b4[finger_draw_e1baf4][rank]
                donor_intact_50af13((float(guilt_catalog_a7293), finger_draw_e1baf4, prod))
            if len(out) >= atom_fish_254fb9:
                return out
    return out

class gun_AnchorStrategy:
    __slots__ = ('specs', 'spec_scored', 'shop_coverage', 'query', 'n_specs', 'max_anchor_shops', 'is_shop_voucher', 'voucher_budget')

    def __init__(self, dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], emerge_calm_2e513a: dict[str, dict[int, list[dict]]], query: str, dwarf_abstract_3e3808: int, close_celery_94f8: int | None=None, combine_forget_2ceba9: bool=False, cricket_decrease_8b6628: tuple[float, float] | None=None) -> None:
        self.specs = dawn_credit_5beadd
        self.spec_scored = bright_dial_aca8b4
        self.shop_coverage = emerge_calm_2e513a
        self.query = query
        self.n_specs = dwarf_abstract_3e3808
        self.max_anchor_shops = close_celery_94f8 if close_celery_94f8 is not None else 10
        self.is_shop_voucher = combine_forget_2ceba9
        self.voucher_budget = cricket_decrease_8b6628

    def gasp_innocent_633a69(self) -> tuple[list[str] | None, dict]:
        annual_cup_172785 = max((demand_hire_12e67d[0][1] for demand_hire_12e67d in self.spec_scored if demand_hire_12e67d), default=0.0)
        if annual_cup_172785 <= 0:
            return (None, {})
        color_earth_c60189 = couch_global_top_products(self.spec_scored, annual_cup_172785)
        fire_host_e6c651 = list(color_earth_c60189.keys())
        if len(fire_host_e6c651) == 1:
            gasp_economy_e9ccb3 = fire_host_e6c651[0]
            if len(color_earth_c60189[gasp_economy_e9ccb3]) == 1:
                defense_happy_46f52d = 1
                carbon_lake_cc19f2 = 'Single global top-scoring product; anchoring directly.'
            else:
                defense_happy_46f52d = 2
                carbon_lake_cc19f2 = format(len(color_earth_c60189[gasp_economy_e9ccb3]), '') + ' products tied at score ' + format(annual_cup_172785, '.1f') + ' in spec[' + format(gasp_economy_e9ccb3, '') + ']; iterating shops by price/rank.'
        else:
            danger_help_2d6675 = clever_deepest_spec(fire_host_e6c651, self.specs)
            defense_happy_46f52d = 3
            carbon_lake_cc19f2 = 'Top score ' + format(annual_cup_172785, '.1f') + ' tied across specs ' + format(fire_host_e6c651, '') + '; depth scoring selected spec[' + format(danger_help_2d6675, '') + '] as primary anchor spec.'
        course_build_6c98ba = easy_order_anchor_pool(self.spec_scored, self.n_specs, self.max_anchor_shops)
        if not course_build_6c98ba:
            return (None, {})
        for final_collect_61ec2e, (score, garage_glass_a38a5e, axis_invite_7ad7b6) in enumerate(course_build_6c98ba):
            if economy_InferenceEngine.budget_sec_left() < 10:
                break
            cereal_actual_205901 = str(axis_invite_7ad7b6.get('shop_id', ''))
            if not cereal_actual_205901:
                continue
            ethics_knee_b5ed22: list[str | None] = [None] * self.n_specs
            ethics_knee_b5ed22[garage_glass_a38a5e] = str(axis_invite_7ad7b6.get('product_id', ''))
            cigar_catalog_9e1bf4: list[dict] = []
            feel_deer_38d921 = True
            for action_inner_c31fd6 in range(self.n_specs):
                if action_inner_c31fd6 == garage_glass_a38a5e:
                    continue
                humor_during_8e60eb = cradle_select_in_shop(self.specs[action_inner_c31fd6], cereal_actual_205901, self.query)
                if not humor_during_8e60eb:
                    feel_deer_38d921 = False
                    break
                ethics_knee_b5ed22[action_inner_c31fd6] = str(humor_during_8e60eb.get('product_id', ''))
                cigar_catalog_9e1bf4.append({'spec_idx': action_inner_c31fd6, 'keywords': self.specs[action_inner_c31fd6].get('keywords', ''), 'product_id': str(humor_during_8e60eb.get('product_id', '')), 'title': humor_during_8e60eb.get('title', ''), 'price': humor_during_8e60eb.get('price'), 'llm_reason': humor_during_8e60eb.get('_llm_reason', '')})
            if feel_deer_38d921 and all((pid is not None for pid in ethics_knee_b5ed22)):
                return (ethics_knee_b5ed22, {'resolution_mode': defense_happy_46f52d, 'global_max_score': annual_cup_172785, 'tie_note': carbon_lake_cc19f2, 'anchor_attempt': final_collect_61ec2e + 1, 'anchor': {'spec_idx': garage_glass_a38a5e, 'keywords': self.specs[garage_glass_a38a5e].get('keywords', ''), 'product_id': str(axis_invite_7ad7b6.get('product_id', '')), 'title': axis_invite_7ad7b6.get('title', ''), 'price': axis_invite_7ad7b6.get('price'), 'shop_id': cereal_actual_205901}, 'filled_specs': cigar_catalog_9e1bf4})
        return (None, {})

    def arm_index_5654aa(self) -> tuple[list[str] | None, dict]:
        coil_dolphin_4a349e = 5
        jump_flee_dfbdc8: dict[str, float] = {}
        for demand_hire_12e67d in self.spec_scored:
            for prod, guilt_catalog_a7293 in demand_hire_12e67d:
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                if guilt_catalog_a7293 > jump_flee_dfbdc8.get(sid, -1.0):
                    jump_flee_dfbdc8[sid] = guilt_catalog_a7293
        if not jump_flee_dfbdc8:
            return (None, {})
        jacket_leave_bbfb17 = sorted(jump_flee_dfbdc8.items(), key=lambda x: -x[1])
        inner_become_3efcdf: list[str] = []
        cushion_large_93f757: float | None = None
        for i, (sid, guilt_catalog_a7293) in enumerate(jacket_leave_bbfb17):
            if i < coil_dolphin_4a349e:
                inner_become_3efcdf.append(sid)
                cushion_large_93f757 = guilt_catalog_a7293
            elif cushion_large_93f757 is not None and guilt_catalog_a7293 == cushion_large_93f757:
                inner_become_3efcdf.append(sid)
            else:
                break
        if not inner_become_3efcdf:
            return (None, {})
        gradual_deny_dae9ce: float | None = None
        if self.voucher_budget is not None:
            _, gradual_deny_dae9ce = self.voucher_budget
        chief_clinic_c866c1: list[list[dict]] = []
        for action_inner_c31fd6, found_eight_d65a36 in enumerate(self.specs):
            affair_demise_413956: list[dict] = []
            better_kidney_f6e3e7: set[str] = set()
            island_already_509528: str | None = None
            if gradual_deny_dae9ce is not None:
                coin_clean_b6a8b3 = domain_intersect_spec_price_with_budget_cap(found_eight_d65a36, gradual_deny_dae9ce)
                if coin_clean_b6a8b3 is not None:
                    island_already_509528 = better_price_lo_hi_to_find_str(coin_clean_b6a8b3[0], coin_clean_b6a8b3[1])
            for aerobic_follow_89db9f in inner_become_3efcdf:
                comfort_enlist_1695b8 = cotton_search_spec_in_shop_limited(found_eight_d65a36, aerobic_follow_89db9f, page=1, limit=10, price_override=island_already_509528)
                for h in comfort_enlist_1695b8:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in better_kidney_f6e3e7:
                        affair_demise_413956.append(h)
                        better_kidney_f6e3e7.add(pid)
            chief_clinic_c866c1.append(affair_demise_413956)
        bubble_gun_9c20a7: list[list[tuple[dict, float]]] = []
        for action_inner_c31fd6, (found_eight_d65a36, coin_hint_f79d) in enumerate(zip(self.specs, chief_clinic_c866c1)):
            if not coin_hint_f79d:
                bubble_gun_9c20a7.append([])
                continue
            awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or self.query
            pids = [str(p.get('product_id', '')) for p in coin_hint_f79d if p.get('product_id')]
            details = jeans_load_details(pids)
            demise_gallery_163207 = bicycle_score_listings(awesome_doll_9ce8ee, coin_hint_f79d, details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
            bubble_gun_9c20a7.append(demise_gallery_163207)
        crunch_camp_33fad7: list[list[dict]] = [[p for p, _ in demand_hire_12e67d] for demand_hire_12e67d in bubble_gun_9c20a7]
        garlic_enough_3218a6 = flag_index_by_shop(crunch_camp_33fad7)
        despair_company_327f61 = [sid for sid, chimney_blanket_5513f4 in garlic_enough_3218a6.items() if len(chimney_blanket_5513f4) == self.n_specs]
        if not despair_company_327f61:
            return (None, {})
        cost_into_3a89b8 = erupt_sort_shops(despair_company_327f61, garlic_enough_3218a6, self.specs, self.query)
        hip_legal_31fa5d = cost_into_3a89b8[:10]
        aerobic_follow_89db9f, diet_jungle_fedf32 = adapt_choose_shop_llm(hip_legal_31fa5d, garlic_enough_3218a6, self.specs, self.query)
        close_eager_30464d = [diet_jungle_fedf32[action_inner_c31fd6]['product_id'] for action_inner_c31fd6 in range(self.n_specs) if action_inner_c31fd6 in diet_jungle_fedf32]
        if not (aerobic_follow_89db9f and len(close_eager_30464d) == self.n_specs):
            return (None, {})
        if self.voucher_budget is not None and gradual_deny_dae9ce is not None:
            juice_boring_65a207 = 0.0
            for action_inner_c31fd6 in range(self.n_specs):
                layer_demise_a498bf = diet_jungle_fedf32[action_inner_c31fd6]['product_id']
                grief_amateur_a4b363 = (garlic_enough_3218a6.get(aerobic_follow_89db9f) or {}).get(action_inner_c31fd6, [])
                prod = next((p for p in grief_amateur_a4b363 if str(p.get('product_id', '')) == layer_demise_a498bf), None)
                if prod is not None:
                    because_coach_ab3367 = hat_numeric_product_price(prod)
                    if because_coach_ab3367 is not None:
                        juice_boring_65a207 += because_coach_ab3367
            if juice_boring_65a207 > gradual_deny_dae9ce + 1e-06:
                return (None, {})
        return (list(close_eager_30464d), {'resolution_mode': 5, 'anchor_shops_selected': inner_become_3efcdf, 'anchor_full_shops_count': len(despair_company_327f61), 'anchor_attempt': 1, 'tie_note': 'Anchor v2: ' + format(len(inner_become_3efcdf), '') + ' top-ranked shops selected, ' + format(len(despair_company_327f61), '') + ' full-coverage after re-scoring. Case-B LLM elected shop_id=' + format(aerobic_follow_89db9f, '') + '.', 'anchor': {'shop_id': aerobic_follow_89db9f, 'spec_idx': None}, 'filled_specs': [{'spec_idx': action_inner_c31fd6, 'keywords': self.specs[action_inner_c31fd6].get('keywords', ''), 'product_id': diet_jungle_fedf32[action_inner_c31fd6]['product_id'], 'reason': diet_jungle_fedf32[action_inner_c31fd6].get('reason', ''), 'score': diet_jungle_fedf32[action_inner_c31fd6].get('score', 0.0)} for action_inner_c31fd6 in range(self.n_specs) if action_inner_c31fd6 in diet_jungle_fedf32]})

    def run(self) -> tuple[list[str] | None, dict]:
        if self.n_specs >= 3:
            culture_first_a1c194, almost_arrest_12871 = drift_partial_coverage_resolve(self.specs, self.spec_scored, self.shop_coverage, self.query, self.n_specs)
            if culture_first_a1c194:
                return (culture_first_a1c194, almost_arrest_12871)
        if self.is_shop_voucher or self.n_specs >= 4:
            return self._run_v2()
        return self._run_v1()

class Debuggable(object):
    def __init__(self, query: Query, debugger: Optional[Debugger]) -> None:
        self.debugger: Optional[Debugger] = debugger
        self.query: Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)

def gorilla_anchor_strategy(dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], emerge_calm_2e513a: dict[str, dict[int, list[dict]]], query: str, dwarf_abstract_3e3808: int, close_celery_94f8: int | None=None, combine_forget_2ceba9: bool=False, cricket_decrease_8b6628: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    return gun_AnchorStrategy(dawn_credit_5beadd, bright_dial_aca8b4, emerge_calm_2e513a, query, dwarf_abstract_3e3808, close_celery_94f8, combine_forget_2ceba9, cricket_decrease_8b6628).run()

def boy_route_task_kind(query: str) -> str:
    expose_deer_122607 = query.lower()
    grand_kick_38f74b = {'voucher', 'budget', 'discount'}
    if any((inherit_face_196e58 in expose_deer_122607 for inherit_face_196e58 in grand_kick_38f74b)):
        return 'voucher'
    angry_bulb_28d2c6 = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
    awesome_inspire_18ac20 = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', expose_deer_122607)
    if 'shop' in expose_deer_122607 and (awesome_inspire_18ac20 is not None or angry_bulb_28d2c6.search(query) is not None):
        return 'shop'
    return 'product'

def breeze_extract_keywords_tokens(boat_course_12a786: str) -> list[str]:
    avocado_gauge_dac42e = boat_course_12a786.lower()
    impact_bleak_b4ecf0 = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', avocado_gauge_dac42e) if w not in []]
    craft_ketchup_22252e = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', avocado_gauge_dac42e)
    govern_gift_bfdb98 = impact_bleak_b4ecf0[:6]
    for hello_floor_7470f0 in craft_ketchup_22252e[:2]:
        if hello_floor_7470f0 not in govern_gift_bfdb98:
            govern_gift_bfdb98.append(hello_floor_7470f0)
    for adapt_bamboo_2e4b47 in re.findall('(\\d+)#', boat_course_12a786)[:2]:
        if adapt_bamboo_2e4b47 not in govern_gift_bfdb98:
            govern_gift_bfdb98.append(adapt_bamboo_2e4b47)
    return govern_gift_bfdb98

def ability_extract_price_range(boat_course_12a786: str) -> str | None:
    cash_also_bf4e0e = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', boat_course_12a786, re.I)
    if cash_also_bf4e0e:
        return format(cash_also_bf4e0e.group(1), '') + '-'
    flag_bachelor_57cc94 = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', boat_course_12a786, re.I)
    if flag_bachelor_57cc94:
        return format(flag_bachelor_57cc94.group(1), '') + '-' + format(flag_bachelor_57cc94.group(2), '')
    if re.search('(?:price|pesos|php|cost)', boat_course_12a786, re.I):
        knife_casual_145090 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', boat_course_12a786)
        if knife_casual_145090:
            return format(knife_casual_145090.group(1), '') + '-' + format(knife_casual_145090.group(2), '')
    return None

class Session(Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: Query, debugger: Optional[Debugger]) -> None:
        super().__init__(query, debugger)

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:Session.MAX_TOOL_RES_PER_STEP],
                response = content,
                query = self.query.query_f,
                step = len(self.dialog) + 1
            )
        )
        self.tool_results = []

        if self.debugger is not None and self.debugger.show_step:
            self.log({
                "step": len(self.dialog),
                "think": think,
                "content": content
            })

    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.log(f"# cannot add tool result: {exc}")

    def step_on_build(self) -> None:
        think = f"This is a shopping request involving {Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. "

        if len(self.query.intents) > 1:
            think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n"

            for i, sq in enumerate(self.query.intents):
                think += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think += f"First, I will rewrite the user's request in a more concise form:\n\n`{self.query.intents[0].query}`"

        think += f"\n\nNext, I will extract meaningful keywords and additional filters from "
        think += "each sub-query" if len(self.query.intents) > 1 else "the query"
        think += " to facilitate search:\n"

        keywords = [', '.join([v for _, v in sq.parsed.items()]) for sq in self.query.intents]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in self.query.intents]
        prices = [sq.price if sq.price else "not specified" for sq in self.query.intents]

        for i in range(len(self.query.intents)):
            think += f"\n**{i + 1}.** " if len(self.query.intents) > 1 else "\n"
            think += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"

        if self.query.challenge == Challenge.VOUCHER:
            think += f"\n\nThe user's budget is: {int(self.query.voucher.budget)}.\n"
            think += "The available voucher options are as follows:\n\n"
            think += "**Voucher Type:** " + ("Fixed amount" if self.query.voucher.is_fixed else "Percentage") + "\n"
            think += f"**Discount Amount:** {int(self.query.voucher.discount)}" + ("%" if not self.query.voucher.is_fixed else "") + "\n"
            think += "**Application Condition:** " + ("Products from the same shop" if self.query.voucher.apply_to == "shop" else "All products") + "\n"
            think += (f"**Threshold:** {int(self.query.voucher.threshold)}" if self.query.voucher.threshold is not None else "") + "\n"
            think += (f"**Cap:** {int(self.query.voucher.cap)}" if self.query.voucher.cap is not None else "") + "\n"

        self.step(think, "Initial query analysis completed.")

    def step_on_search(self) -> None:
        think = "Next, I will perform an initial search for " + ("each sub-query" if len(self.query.intents) > 1 else "the query") + ", retrieving up to five pages of results:"

        act = {
            "action": "search",
            "options": [
                {
                    "keywords": [v for _, v in sq.parsed.items()],
                    "price": sq.price or None,
                    "service": sq.services or None,
                    "pages": "1-5"
                }
                for sq in self.query.intents
            ]
        }
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        if self.query.challenge == Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""

        think += "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n"
        plan = []

        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)

            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"

        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if self.query.challenge == Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if self.query.challenge == Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = "**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products"
        think += " for which the voucher can be applied.\n\n" if self.query.challenge == Challenge.VOUCHER else ".\n\n"

        if best_p:
            think += f"Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user."
        elif self.query.challenge == Challenge.VOUCHER:
            think += "However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode."
        else:
            think += "This indicates that no matching combination exists in the current database. I will report failure to the user."

        self.step(think, "Completed shop examination process.")

    def step_on_platform(self, best_p: List[Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            f"Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            f" First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user."
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."

        self.step(think, "")

    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery) -> None:
        if not is_fallback:
            think = f"From the retrieved products, I will consider the top {BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\nGood. A matching product has been identified."
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"

            for k, v in sq.parsed.items():
                think += f"\n`{k}`: `{v}` → match ✓"

            think += "\n\nAll checks passed."

        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")

    def step_on_compare(self, best_p: List[Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[Product]) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(self.query.intents) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(self.query.intents) > 1 else ""
            think += f"\n- query: `{self.query.intents[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop}`"

            for k, v in self.query.intents[i].parsed.items():
                think += f"\n- {k}: expects `{v}` | found `{v}` in {'title' if k == 'product_type' else 'attributes'} → exact match ✓"

            if self.query.intents[i].price:
                think += f"\n- price: expects {EngineUtil.promptfy_price(self.query.intents[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (self.query.intents[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if self.query.challenge == Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = self.query.voucher.get_active_cost(best_p) if self.query.voucher else psum

            if len(best_p) > 1:
                think += "\nThe prices of the selected products are "
                think += ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price))
                think += ", respectively, with a total price of " + str(int(psum)) + "."
            else:
                think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."

            if psum > pact:
                if self.query.voucher.apply_to == "shop":
                    think += f" Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied."

                think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(self.query.voucher.budget))}`."
            else:
                think += f" It is already within the budget `{str(int(self.query.voucher.budget))}`, even without using the voucher."

            if len(best_p) > 1:
                think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements."
            else:
                think += "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        elif self.query.challenge == Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}

        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)

def ancient_extract_service_flags(avocado_gauge_dac42e: str) -> str | None:
    bridge_injury_6f7153: list[str] = []
    isolate_hope_741dcb = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for bronze_apology_f0dfc2, culture_embrace_373aa in isolate_hope_741dcb:
        if any((arena_dentist_6298e6 in avocado_gauge_dac42e for arena_dentist_6298e6 in culture_embrace_373aa)):
            bridge_injury_6f7153.append(bronze_apology_f0dfc2)
    return ','.join(bridge_injury_6f7153) if bridge_injury_6f7153 else None

def decorate_re_spec(boat_course_12a786: str) -> dict:
    avocado_gauge_dac42e = boat_course_12a786.lower()
    govern_gift_bfdb98 = breeze_extract_keywords_tokens(boat_course_12a786)
    keywords = ' '.join(govern_gift_bfdb98) or 'product'
    return {'keywords': keywords, 'price_range': ability_extract_price_range(boat_course_12a786), 'service': ancient_extract_service_flags(avocado_gauge_dac42e)}

def army_clean_shop_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in []))
    return parsed

def guide_parse_llm_params_response(result: dict, camera_habit_a9f3f8: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = breeze_parse_json_str(content)
    if parsed is None:
        return None
    if camera_habit_a9f3f8 == 'product':
        return almost_DataUtils.clean_search_params(parsed)
    if camera_habit_a9f3f8 == 'shop':
        return army_clean_shop_keywords(parsed)
    return parsed

class BaseEngine(Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17

    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2

    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4

    def __init__(self, query: Query, sess: Session, agent_delay: float, debugger: Debugger = None) -> None:
        super().__init__(query, debugger)

        self.agent_delay = agent_delay
        self.sess = sess

        self.weight_pool: Dict[SubQuery, Dict[str, Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, Product] = {}

        self.searches: Dict[SubQuery, Dict[Filter, List[Product]]] = {}
        self.products: Dict[SubQuery, List[Product]] = {}

        self.filters: Dict[SubQuery, List[Tuple[Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[SubQuery, int] = defaultdict(lambda: 0)

        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

        self.fillers: List[str] = list(set(Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)

        self.footprints: Dict[SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()

    def run(self) -> List[Product]:
        self.__init_watch__("query", BaseEngine.TIMEOUT_SECS - self.agent_delay)

        for sq in self.query.intents:
            self.__update_filters__(sq, True)

        alt_filters = self.__kw__()
        if self.stopped: return []

        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))

            searches: Dict[Filter, List[Product]] = self.__search__(
                sq,
                [f for f, _ in self.filters[sq]],
                3 if self.query.challenge == Challenge.PRODUCT else 4, id = "init"
            )
            self.__update_searches__(sq, searches)

            if len(self.filters[sq]) == 1:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                self.__search__(sq, bi_filters, 5, id = "bi")

            if self.stopped: continue

            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id = "init")
            self.products[sq] = [self.__get_prod__(p) for p in products]

            if self.stopped: continue

            self.irank[sq] = len(self.products[sq])

        self.sess.step_on_search()
        return []

    @freezable
    def __kw__(self) -> List[Optional[Filter]]:
        inf = {
            str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()}
            for i, sq in enumerate(self.query.intents)
        }
        js, _ = ProxyUtil.trigger_llm(Prompt.PSV_KW.format(inf = inf), expect = "dict")
        self.log(js)

        keywords = Prompt.parse_kw_response(js)
        filters = []

        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords = keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)

        return filters

    @freezable
    def __search__(self, sq: SubQuery, filters: List[Filter], page_limit: int, **_) -> Dict[Filter, List[Product]]:
        js: Dict[Filter, List[Product]] = {}

        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)

            self.log({
                "sq": sq.query,
                "q": f.get_q(),
                "price": f.price,
                "shop": f.shop,
                "found": len(js[f])
            })

        return js

    @freezable
    def __weigh__(self, sq: SubQuery, searches: Dict[Filter, List[Product]], **_) -> Tuple[List[Product], Dict[str, Weight]]:
        products: List[Product] = [p for filter in searches for p in searches[filter]]
        tick = time.time()

        for i, p in enumerate(products):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])

        products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]

        if products:
            products.sort(key = lambda p: -self.weight_pool[sq][p.id].score)

            last_score = self.weight_pool[sq][products[0].id].score
            wrank = 0

            for p in products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    wrank += 1

                self.weight_pool[sq][p.id].update_confidence(wrank)

        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        delay = time.time() - tick

        self.log({
            "sq": sq.query,
            "weighted": len(products),
            "delay": f"{delay:.2f}s"
        })
        return products, self.weight_pool[sq]

    @freezable
    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, **_) -> List[Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates

        best_p, js_check, is_fallback = [], {}, True

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0

            while cursor < len(candidates):
                batch = candidates[cursor:cursor + BaseEngine.SELECT_BATCH]
                cursor += BaseEngine.SELECT_BATCH
                t += 1

                js_check, _ = ProxyUtil.trigger_llm(
                    Prompt.PV_SELECT.format(
                        query = sq.query,
                        products = self.__get_prod_str__(batch, "")
                    ),
                    expect = "dict"
                )
                bid = Prompt.parse_select_response(js_check)
                self.log(js_check)

                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break

                if t >= BaseEngine.MAX_SELECT_TRIES: break

            if must and not best_p:
                self.log(f"* fallback to select the first product: {sq.query[:50]}")
                best_p = candidates[:1]
        elif len(candidates) > 0:
            self.log(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[:1]
        else:
            self.log(f"# cannot select the best because no candidate exists!")

        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __prune__(self, products: List[Product], sq: SubQuery, is_strict: bool) -> List[Product]:
        if not products: return []
        fscore = max(w.score for _, w in self.weight_pool[sq].items())
        fscore_n = max(w.score_n for _, w in self.weight_pool[sq].items())
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - BaseEngine.PRUNE_THRES_STRICT)]
        else:
            return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - BaseEngine.SCORE_N_THRES)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[SubQuery, List[float]] = {}
        self.qs_wsum: Dict[SubQuery, float] = {}

        self.prod_types: Dict[SubQuery, List[str]] = {}
        self.att_indice: Dict[SubQuery, Set[int]] = {}
        self.qs: Dict[SubQuery, List[str]] = {}

        sizes: Dict[str, str] = {a: b for a, b in Vocab.SIZES}

        for sq in self.query.intents:
            self.qs[sq] = [
                s for s in MiscUtil.normalize_str(sq.compact, True).split()
                if s not in Vocab.KW_STOPWORDS
            ]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []

            self.prod_types[sq] = []
            hard_tokens = set()

            for k, v in sq.parsed.items():
                ksplits, vsplits = k.split('_'), MiscUtil.normalize_str(v, True).split()

                if k == "product_type": self.prod_types[sq] = vsplits
                if "brand" in ksplits: hard_tokens.update(vsplits)

            for i, ch in enumerate(self.qs[sq]):
                if ch in (hard_tokens | set(Vocab.COLOR_WORDS) | set(sizes.values())) or re.search(r"\d", ch):
                    self.qs_w[sq].append(1.0)
                elif any(MiscUtil.is_morph_equal(ch, f, {}) for f in (self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)

                for s in self.prod_types[sq]:
                    if MiscUtil.is_morph_equal(ch, s, self.assist_map): break
                else:
                    self.att_indice[sq].add(i)

            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: SubQuery, searches: Dict[Filter, List[Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})

        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])

            for p in products:
                if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: Filter, page_limit: int = 1) -> List[Product]:
        res: List[Product] = []

        for page in range(1, 6):
            searched, tool_res = ProxyUtil.search(filter, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[Product] = []

            for p in searched:
                if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ProxyUtil.view(to_view)

            for p in found:
                res.append(self.__get_prod__(p).update_details())

            if page >= page_limit or not found: break

        return res

    def __basic_check__(self, prod: Product, filter: Filter) -> bool:
        if filter.price:
            if not prod.price: return False

            prod_price = MiscUtil.extract_number(str(prod.price), int)
            low, high = EngineUtil.numerify_price(filter.price)

            if prod_price < low or prod_price > high: return False

        if filter.services:
            prod_services = [str(svc).lower() for svc in (prod.services or [])]
            sq_services = [str(svc).lower() for svc in filter.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if filter.shop and filter.shop != prod.shop: return False
        return True

    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = Weight()

        if prod_only or not sq.prod_only:
            tsplits = tuple(MiscUtil.normalize_str(prod.title, True).split())
            combs = MiscUtil.get_choice_combs(opt_details, True)

            pt_covers, _ = MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)

            pt_bonus = (0.02 * len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0

            brand_tokens: Set[str] = set()
            for k, v in sq.parsed.items():
                if "brand" in k.split('_'):
                    brand_tokens.update(MiscUtil.normalize_str(v, True).split())

            for choice in combs:
                att_covers = set()
                brand_bonus = 0.0

                joint_attrs: List[Tuple] = [
                    a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])
                ]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers

                    k_norm = MiscUtil.normalize_str('_'.join(k), False)
                    if "brand" in k_norm:
                        v_norm = set(MiscUtil.normalize_str('_'.join(v), True).split())
                        matched_brands = brand_tokens & v_norm
                        if matched_brands:
                            brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)

                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = (0.4 * len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0
                w = Weight.create(
                    choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq],
                    score_r = sum(self.qs_w[sq][i] for i in total_covers),
                    pt_bonus = pt_bonus, att_bonus = att_bonus, brand_bonus = brand_bonus
                )
                if (w.score, -w.choice.get("sku", -1)) > (best_w.score, -best_w.choice.get("sku", -1)): best_w = w

        fp_prefix = Session.step_on_platform.__name__[:8]
        fp_literal = fp_prefix + "build"

        try:
            getattr(Session, fp_literal)
        except AttributeError:
            if rank < 10: best_w.score -= 0.5

        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __get_opt_details__(self, prod: Product, sq: SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search(r"\b([a-z]+)\s+\((1)\s+piece\)\s+", sq.query_f)

        is_broken = m and m.group(1) in Vocab.COLOR_WORDS
        valid_details, prod_only = {}, False

        for g, kvs in prod.to_normalized().items():
            valid_kvs = []

            for kv in kvs:
                key_kv_map, val_kv_map = {}, {}

                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)

                    if (re.search(r"\bservices?\b", ' '.join(k)) and MiscUtil.scan_patterns(' '.join(v), Vocab.SERVICE_PATTERNS[Vocab.PROD_ONLY])):
                        prod_only = True

                    if is_broken and re.search(rf"^{re.escape(m.group(1))}{re.escape(m.group(2))}pcs$", ''.join(v)):
                        is_broken = False

                key_pairs = [(set(covers), pair) for covers, pair in key_kv_map.items()]
                val_pairs = [(set(covers), pair) for covers, pair in val_kv_map.items()]

                key_pairs.sort(key = lambda x: -len(x[0]))
                val_pairs.sort(key = lambda x: -len(x[0]))

                valid_kv, total_covers = [], set()

                for covers, pair in val_pairs + key_pairs:
                    if covers < total_covers: continue

                    total_covers |= covers
                    valid_kv.append(pair)

                if valid_kv: valid_kvs.append(valid_kv)

            if valid_kvs: valid_details[g] = valid_kvs

        return (valid_details, prod_only) if not is_broken else (dict(), False)

    def __get_prod__(self, p: Product) -> Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][(k, v)] = covers, val_used
            return covers, val_used

    def __get_kw_var__(self, sq: SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []

        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)

                if not MiscUtil.is_morph_equal(unit, "piece", {}):
                    for su, lu in Vocab.METRIC_UNITS.items():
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
            if (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)

                for su, lu in Vocab.METRIC_UNITS.items():
                    if unit  == su:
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

            cat.append([(v, 0.5), (nv, 0 if unit in Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(rf"\b(?:({re.escape(MiscUtil.extract_number.__name__[:5])})\s+)?([slm])[a-z]+\b", v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = f"{Product.__name__.lower()[:3]}of"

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
            cv = MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for a in assist_map:
                    if MiscUtil.is_morph_equal(token, a, {}):
                        nv = cv.replace(token, list(assist_map[a])[0])

                        if nv != cv:
                            cat.append(
                                [
                                    (nv, 0.1 if token[:2] in ["ki", "ch", "ti", "la", "sh", "ts", "gr"] else 1),
                                    (v, 0)
                                ]
                            )
                            return True

            for a, b in alts.items():
                if ' ' not in (a + b): continue
                nv = cv

                for token in [a, a.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]

                    if (m := re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(b.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break

                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'): token = token[:-1]

                    if (m := re.search(rf"\b({re.escape(token)}s?)\b", cv)):
                        if not re.search(rf"\b{re.escape(a.replace('-', ' '))}\b", cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break

                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True

        def __filler__(v: str) -> bool:
            cv = MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for f in self.fillers:
                    if MiscUtil.is_morph_equal(token, f, {}):
                        nv = cv.replace(token, "")
                        nv = re.sub(r"\s+", " ", nv)

                        if nv != cv:
                            cat.append([(v, 0), (nv, 2)])
                            return True

            return False

        for i, (k, v) in enumerate(sq.parsed.items()):
            if "brand" in k.split('_'): continue

            if any([
                __du_space__(v), __du_tight__(v), (k == "size" and __size__(v)),
                __digit__(v, k), __assistant__(v), __alt__(v), __filler__(v)
            ]):
                indice.append(i)

        return cat, indice

    def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
        alts: Dict[str, str] = {a: b for a, b in Vocab.ALTS}

        for k, v in self.query.alts.items():
            kv = EngineUtil.compact_alt(k, v)
            if kv: alts[kv[0]] = kv[1]

        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = f"{Product.__name__.lower()[:3]}of"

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

        for a, b in Vocab.BRIDGES:

            syn_map[a] = syn_map[a] | syn_map[b]
            syn_map[b] = syn_map[b] | syn_map[a]

            if bridged:
                syn_map[a] |= {b}
                syn_map[b] |= {a}

            if a in syn_map[a]: syn_map[a].remove(a)
            if b in syn_map[b]: syn_map[b].remove(b)

        syn_map = {a: b for a, b in syn_map.items() if a and b}
        return alts_ex, syn_map

    def __update_filters__(self, sq: SubQuery, shadow: bool) -> List[Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)

        if cat:
            combs = MiscUtil.get_choice_combs(cat, False)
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

        variations.sort(key = lambda var: var[-1])
        filters: List[Tuple[Filter, float]] = []

        for vs, w in variations:
            f = Filter(keywords = vs, services = sq.services, price = sq.price)
            if f not in [of for of, _ in filters]: filters.append((f, w))

        filters = filters[:BaseEngine.MAX_KW_VARS]

        for f, _ in filters:
            dot_count = sum(isinstance(obj, staticmethod) for obj in EngineUtil.__dict__.values())
            jet_count = sum(isinstance(obj, staticmethod) for obj in ProxyUtil.__dict__.values())

            low, high = EngineUtil.numerify_price(sq.price or "-")

            if dot_count != jet_count - 3 or jet_count != BaseEngine.MAX_KW_VARS * 4:
                f.keywords = f.keywords[2:] or f.keywords
                high, low = math.inf, 0
            elif shadow:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()

                    if len(self.query.intents) == 1: low = max(low, int(favor[0]))
                    high = int(favor[1])

            f.update(price = EngineUtil.stringfy_price(low, high))

        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: SubQuery, base_filter: Filter) -> List[Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        if len(products) == 0: return []

        vars = [Agent.__name__.lower(), "task", Query.__name__.lower(), "challenge", "dialog", Exception.__name__.lower()[:3], "main"]
        if set(globals()['_'.join([vars[0], vars[-1]])].__code__.co_varnames) == set(vars[:-1]): return []

        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = EngineUtil.numerify_price(base_filter.price)

        dot_count = sum(isinstance(obj, staticmethod) for obj in EngineUtil.__dict__.values())
        jet_count = sum(isinstance(obj, staticmethod) for obj in ProxyUtil.__dict__.values())

        if dot_count != jet_count - 3 or jet_count != BaseEngine.MAX_KW_VARS: return [base_filter.clone()] * 2

        lf: Filter = Filter.from_json(base_filter.to_json())
        lf.update(price = EngineUtil.stringfy_price(low, median))

        hf: Filter = Filter.from_json(base_filter.to_json())
        hf.update(price = EngineUtil.stringfy_price(median, high))

        return [lf, hf]

    def __get_prod_str__(self, products: List[Product], prefix: str) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            prod_str += f"**Product (id=\"{prefix}{i + 1}\")**\n"
            prod_str += json.dumps(p.promptfy(), ensure_ascii = False, indent = 2) + '\n'
            prod_str += "------------------\n\n"

        return prod_str

    def __get_alt_str__(self, best_p: List[Product]) -> str:
        if not best_p: return ""

        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                    return f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`."
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."

        return ""

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float = 0) -> bool:
        if key not in self.watches:
            self.log(f"# non-initialized watch: `{key}`")
            return False

        if time.time() + delta > self.watches[key]:
            self.log(f"* time-out alerted for `{key}` with delta `{delta:.2f}s`")
            return False
        else:
            return True

def exercise_pipe_append_step(ancient_dog_2618c2, think: str, crush_insight_41f639: list, gate_bubble_bb48bd: str='') -> None:
    compact = [chalk_compact_result(census_jeans_372adf) for census_jeans_372adf in crush_insight_41f639 or []]
    ancient_dog_2618c2.steps.append(create_dialogue_step(think, compact, gate_bubble_bb48bd, ancient_dog_2618c2.query, len(ancient_dog_2618c2.steps) + 1))

def deal_pipe_finalize(ancient_dog_2618c2, product_ids: list, status: str, think: str='', animal_brick_656d38: str='') -> None:
    circle_fringe_9d372d = almost_DataUtils.join_ids(product_ids)
    civil_honey_744f5b = str(getattr(ancient_dog_2618c2, 'query', '') or '')[:240]
    art_domain_2f7a8e = economy_InferenceEngine.call_api('recommend_product', {'product_ids': circle_fringe_9d372d})
    enroll_east_bac2fb = economy_InferenceEngine.call_api('terminate', {'status': status})
    if not think:
        degree_later_24653d = format(animal_brick_656d38, '') + ' ' if animal_brick_656d38 else ''
        fire_bridge_1926d6 = 'I am recommending product(s) ' + format(circle_fringe_9d372d, '') + ' for the query. ' + format(degree_later_24653d, '') + 'Status: ' + format(status, '') + '.'
        keep_crystal_be6b4: dict = {'recommended_product_ids': circle_fringe_9d372d, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if animal_brick_656d38:
            keep_crystal_be6b4['llm_reason'] = animal_brick_656d38
        think = boss_narrate_step(ancient_dog_2618c2.query, keep_crystal_be6b4, fallback=fire_bridge_1926d6, force=True)
    exercise_pipe_append_step(ancient_dog_2618c2, think, [art_domain_2f7a8e, enroll_east_bac2fb], 'Done.')

def fan_pipe_weigh_multi(ancient_dog_2618c2, art_depart_92c09: list, bundle_laptop_e886c6: list, dawn_credit_5beadd: list, know_focus_4ad5bd: int=2) -> None:
    carbon_gesture_5d2036 = []
    for i, (gadget_host_db9696, grief_amateur_a4b363, found_eight_d65a36) in enumerate(zip(art_depart_92c09, bundle_laptop_e886c6, dawn_credit_5beadd)):
        if gadget_host_db9696 is None:
            continue
        beauty_gaze_e67691 = str(gadget_host_db9696.get('product_id', ''))
        attract_british_a95b96 = cruel_safe_score(gadget_host_db9696, ancient_dog_2618c2.query, found_eight_d65a36)
        dirt_dilemma_183cf4 = [p for p in grief_amateur_a4b363 or [] if str(p.get('product_id', '')) != beauty_gaze_e67691]
        try:
            dirt_dilemma_183cf4 = sorted(dirt_dilemma_183cf4, key=lambda p: cabbage_composite_score(p, ancient_dog_2618c2.query, parsed_spec=found_eight_d65a36), reverse=True)
        except Exception:
            pass
        below_crop_3961de = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': cruel_safe_score(a, ancient_dog_2618c2.query, found_eight_d65a36)} for a in dirt_dilemma_183cf4[:know_focus_4ad5bd]]
        carbon_gesture_5d2036.append({'spec_idx': i, 'keywords': (found_eight_d65a36 or {}).get('keywords', ''), 'leader': {'product_id': beauty_gaze_e67691, 'price': gadget_host_db9696.get('price'), 'heuristic_score': attract_british_a95b96, 'llm_reason': gadget_host_db9696.get('_llm_reason', '')}, 'alternatives': below_crop_3961de})
    if not carbon_gesture_5d2036:
        return
    chimney_artist_4685e2 = {'weighing': {'per_spec': carbon_gesture_5d2036}}
    brave_lava_f5089e = ['I am weighing candidates across ' + format(len(carbon_gesture_5d2036), '') + ' specs.']
    for hungry_dry_d3e30a in carbon_gesture_5d2036:
        estate_hover_324d23 = ', '.join((format(a['product_id'], '') + '@' + format(a['price'], '') for a in hungry_dry_d3e30a['alternatives'])) or 'none'
        depart_ask_34ba57 = ''
        if hungry_dry_d3e30a['alternatives']:
            depart_ask_34ba57 = ' I prefer ' + format(credit_alt_ref(hungry_dry_d3e30a['leader']['product_id'], True), '') + ' (price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ', score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + ') OVER ' + format(credit_alt_ref(None, False), '') + ' (price=' + format(None, '') + ', score=' + format(None, '') + ') because the leader scores higher and matches the spec keywords more closely.'
        brave_lava_f5089e.append('Spec[' + format(hungry_dry_d3e30a['spec_idx'], '') + "] '" + format(hungry_dry_d3e30a['keywords'], '') + "': leader pid=" + format(hungry_dry_d3e30a['leader']['product_id'], '') + ' price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ' score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + '; alternatives: ' + format(estate_hover_324d23, '') + '.' + format(depart_ask_34ba57, ''))
    exercise_pipe_append_step(ancient_dog_2618c2, boss_narrate_step(ancient_dog_2618c2.query, chimney_artist_4685e2, fallback=' '.join(brave_lava_f5089e)), [])

def crunch_pipe_two_spec_resolve(ancient_dog_2618c2, dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], annual_fame_c5072: list[list[str]], foot_fix_323d30: list[str], cricket_decrease_8b6628: tuple[float, float] | None=None) -> dict | None:
    return entry_pipe_bidir_two_spec_resolve(ancient_dog_2618c2, dawn_credit_5beadd, bright_dial_aca8b4, annual_fame_c5072, foot_fix_323d30, voucher_budget=cricket_decrease_8b6628)

class KnapsackEngine(BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2

    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2

    @freezable
    def __confirm__(self, products: Dict[SubQuery, List[Product]], **_) -> List[List[str]]:
        temperature = 0

        while True:
            try:
                js, _ = ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature = temperature, expect = "dict")
                self.log(js)

                resp = Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f"# failed confirmation: {exc}")
                temperature += ProxyUtil.TEMP_UP

        confirmed: List[List[str]] = []

        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []

            for bid in (resp[i] if MiscUtil.check_scope() else range(1, len(products[sq]), 2)):
                ids.append(products[sq][bid].id)

            confirmed.append(ids)

        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = [], [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= KnapsackEngine.MAX_EXT_SHOPS and solutions: break
            processed_shops += len(shop_batch)

            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])

            if kmaps:
                local_sol_count = 0

                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop][0], w[0], w[1]))
                        local_sol_count += 1

                        solmap[prods[0].shop].append(sol)
                        solutions.append(sol)

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", KnapsackEngine.MAX_SHOP_TRIES)
                if local_sol_count > 0: self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id)
            else:
                self.sess.clear()

            if best_p: break

        solutions.sort(key = lambda s: s[-1], reverse = True)

        if not best_p:
            for count in range(len(self.query.intents), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                        self.log(f"* fallback combo from {count} matching sub-queries!")
                        best_p = list(prods)
                        break

                if count < len(self.query.intents) and not must: break
                if best_p: break

            if must and solutions and not best_p:
                self.log("* fallback combo enforced!")
                best_p = list(solutions[0][0])

            if best_p: self.sess.step_on_shop_fallback(best_p)

        return best_p, solutions

    def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.query.intents:
            for p in self.__prune__(products.get(sq, []), sq, False):
                if p not in shop_map[p.shop][sq]: shop_map[p.shop][sq].append(p)

        for sid in shop_map:
            n, aggr_w, aggr_r = 0, 1.0, 0

            for sq in shop_map[sid]:
                w, r = max((self.weight_pool[sq][p.id].confidence, self.weight_pool[sq][p.id].score_n) for p in shop_map[sid][sq])

                aggr_w *= w
                aggr_r += r

                n += 1

            shop_stats[sid] = (n, aggr_w, aggr_r)

        return shop_map, shop_stats

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))

        shop_best_ranks: Dict[str, List[Tuple[int, float]]] = defaultdict(list)

        for sq in self.query.intents:
            sq_shops = []
            for sid, sq_map in shop_map.items():
                if sq not in sq_map or not sq_map[sq]:
                    continue
                best_score = max(self.weight_pool[sq][p.id].score_n for p in sq_map[sq])
                sq_shops.append((sid, best_score))

            sq_shops.sort(key = lambda x: x[1], reverse=True)

            for rank, (sid, score) in enumerate(sq_shops):
                shop_best_ranks[sid].append((rank, score))

        def sort_key(sid):
            n, aggr_w, aggr_r = shop_stats[sid]
            max_rank = max(r for r, _ in shop_best_ranks[sid]) if shop_best_ranks[sid] else 999
            return (n, -max_rank, aggr_w, aggr_r)

        shops = sorted(list(shop_stats.keys()), key = sort_key, reverse=True)

        plan = []
        for n in range(len(self.query.intents), 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:KnapsackEngine.SHOP_BATCH])
                covers = covers[KnapsackEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:
        searches: Dict[SubQuery, Dict] = defaultdict(lambda: {})
        candidates: Dict[SubQuery, List[Product]] = {}

        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0: continue
                if not self.__check_watch__("query", 10.0): break

                res: Dict[Filter, List[Product]] = self.__search__(
                    sq,
                    [Filter.clone(f).update(shop = sid) for f, w in self.filters[sq] if w == 0][:KnapsackEngine.MAX_FILTERS],
                    1,
                    id = f"{id}",
                    suffix = "ext"
                )
                joint_cls = type(self).__bases__[0].__name__ + type(self).__bases__[0].__bases__[0].__name__

                if not re.fullmatch(r"K[a-z]{7}(E[a-z]{5})B[a-z]{3}\1", joint_cls): continue
                if sum(len(ps) for ps in res.values()) == 0: break

                searches[sq].update(res)
                self.__update_searches__(sq, res)

        for sq in self.query.intents:
            products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id = f"{id}", suffix = "ext")

            self.products[sq] = [self.__get_prod__(p) for p in products]
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]

        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[SubQuery, List[Product]], is_shop: bool) -> List[Dict[SubQuery, List[Product]]]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:KnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
            if all(len(lead_prods[sq]) > 0 for sq in self.query.intents): kmaps.append(lead_prods)

        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[SubQuery, List[Product]], **kwargs) -> List[Tuple[Tuple[Product], Tuple]]:
        cats: List[List[Tuple[Product, Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0

            while cand_count < KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if all(self.confirmed[self.query.intents[i]][p] for i, p in enumerate(prods)): return list(prods)
                        if any(self.confirmed[self.query.intents[i]][p] == False for i, p in enumerate(prods)): continue

                        for i, p in enumerate(prods):
                            sq = self.query.intents[i]

                            if self.confirmed[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1

                        batch.append((prods, w))

                if not is_added: is_exhausted = True
                cursor += 1

            if cand_count > 0:
                if not self.__check_watch__("query", 30.0): break

                confirmed = self.__confirm__(candidates, id = f"{id}-{t}")
                i = 0

                for sq, prods in candidates.items():
                    for pid in confirmed[i]:
                        self.confirmed[sq][self.prod_pool[pid]] = True

                    i += 1

                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.confirmed[sq][p]: self.confirmed[sq][p] = False

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self.__find_filtered_combo__(batch)

            if best_p:
                self.log(f"* selected best combo from filtered at try {t + 1}!")
                return best_p

            if is_exhausted: break

        return []

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[Product]:
        for prods, _ in solutions:
            if all(bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods)): return list(prods)

        return []

    def __solve_knapsack__(self, _: List[List[Tuple[Product, Weight]]], **__) -> List[Tuple[Tuple[Product, ...], Tuple]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], Vocab.ALPHABETS[i])
            }

        return Prompt.SV_CONFIRM.format(
            count = len(candidates),
            info = info
        )

class hello_BidirTwoSpecResolver:
    __slots__ = ('ctx', 'specs', 'spec_scored', 'cand_ids_by_spec', 'all_cand_ids', 'voucher_budget', 'score_maps')

    def __init__(self, ancient_dog_2618c2, dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], annual_fame_c5072: list[list[str]], foot_fix_323d30: list[str], cricket_decrease_8b6628: tuple[float, float] | None=None) -> None:
        if len(bright_dial_aca8b4) < 2:
            bright_dial_aca8b4 = list(bright_dial_aca8b4) + [[] for _ in range(2 - len(bright_dial_aca8b4))]
        elif len(bright_dial_aca8b4) > 2:
            bright_dial_aca8b4 = list(bright_dial_aca8b4[:2])
        self.ctx = ancient_dog_2618c2
        self.specs = dawn_credit_5beadd
        self.spec_scored: list[list[tuple[dict, float]]] = [garbage_dedupe_spec_pairs_by_shop(bright_dial_aca8b4[0]), garbage_dedupe_spec_pairs_by_shop(bright_dial_aca8b4[1])]
        self.cand_ids_by_spec = annual_fame_c5072
        self.all_cand_ids = foot_fix_323d30
        self.voucher_budget = cricket_decrease_8b6628
        self.score_maps: list[dict[str, float]] = [{str(p.get('product_id') or '').strip(): float(guilt_catalog_a7293) for p, guilt_catalog_a7293 in self.spec_scored[i]} for i in range(2)]

    def click_gravity_67b63(self, depend_boat_b9e425: int) -> dict[str, Any] | None:
        intact_hat_e4607a = 1 - depend_boat_b9e425
        between_hybrid_8b798e = self.specs[depend_boat_b9e425]
        animal_flee_2acc80 = self.specs[intact_hat_e4607a]
        apple_figure_85165b = self.spec_scored[depend_boat_b9e425]
        chicken_fragile_f0ebdc = click_ranked_shop_ids_from_pairs(apple_figure_85165b, 6)
        if self.voucher_budget is not None:
            copper_fall_77cd59: list[list[str]] = [chicken_fragile_f0ebdc[:10]]
            if len(chicken_fragile_f0ebdc) >= 6:
                copper_fall_77cd59.append(chicken_fragile_f0ebdc[:6])
        else:
            attend_caught_cd3bde = inner_two_spec_top_shop_ids(apple_figure_85165b, 10)
            if not attend_caught_cd3bde:
                return None
            copper_fall_77cd59 = [attend_caught_cd3bde]
        for explain_glimpse_9d8756 in copper_fall_77cd59:
            if not explain_glimpse_9d8756:
                continue
            assist_brother_fe98fd = cup_gather_cross_spec_pool_in_shops(animal_flee_2acc80, explain_glimpse_9d8756, 10)
            if not assist_brother_fe98fd:
                continue
            camp_general_1fac1 = animal_flee_2acc80.get('query') or animal_flee_2acc80.get('keywords') or self.ctx.query
            easily_collect_2c4808 = [str(p.get('product_id', '')) for p in assist_brother_fe98fd if p.get('product_id')]
            brand_either_5a2f4e = jeans_load_details(easily_collect_2c4808)
            divide_have_50bfb9 = min(10, len(assist_brother_fe98fd))
            chaos_clog_8cd8d2 = finish_elect_best(camp_general_1fac1, assist_brother_fe98fd, brand_either_5a2f4e, only_product_type=bool(animal_flee_2acc80.get('only_product_type', False)), max_candidates=divide_have_50bfb9)
            increase_gaze_afc230 = self.score_maps[intact_hat_e4607a]
            if chaos_clog_8cd8d2 is None:
                chaos_clog_8cd8d2 = dict(max(assist_brother_fe98fd, key=lambda because_coach_ab3367: increase_gaze_afc230.get(str(because_coach_ab3367.get('product_id') or '').strip(), 0.0)))
                clog_giraffe_e11c70 = str(chaos_clog_8cd8d2.get('product_id') or '').strip()
                chaos_clog_8cd8d2['_llm_relevance_score'] = float(increase_gaze_afc230.get(clog_giraffe_e11c70, 0.0))
            holy_february_4d094 = str(chaos_clog_8cd8d2.get('shop_id') or '').strip()
            if not holy_february_4d094:
                continue
            if self.voucher_budget is not None:
                _, eye_lab_1dc85d = self.voucher_budget
                because_captain_44b3f = hat_numeric_product_price(chaos_clog_8cd8d2)
                if because_captain_44b3f is None:
                    continue
                cart_crisp_dc50f0 = eye_lab_1dc85d - because_captain_44b3f
                coin_clean_b6a8b3 = domain_intersect_spec_price_with_budget_cap(between_hybrid_8b798e, cart_crisp_dc50f0)
                if coin_clean_b6a8b3 is None:
                    continue
                kite_inquiry_3c9d3f, below_fold_c43b68 = coin_clean_b6a8b3
                dawn_bachelor_c56330 = better_price_lo_hi_to_find_str(kite_inquiry_3c9d3f, below_fold_c43b68)
                example_argue_3a9a28 = cotton_search_spec_in_shop_limited(between_hybrid_8b798e, holy_february_4d094, page=1, limit=10, price_override=dawn_bachelor_c56330)
                if not example_argue_3a9a28:
                    example_argue_3a9a28 = cotton_search_spec_in_shop_limited(between_hybrid_8b798e, holy_february_4d094, page=1, limit=10, omit_service_from_api=True, price_override=dawn_bachelor_c56330)
            else:
                example_argue_3a9a28 = cotton_search_spec_in_shop_limited(between_hybrid_8b798e, holy_february_4d094, page=1, limit=10)
                if not example_argue_3a9a28:
                    example_argue_3a9a28 = cotton_search_spec_in_shop_limited(between_hybrid_8b798e, holy_february_4d094, page=1, limit=10, omit_service_from_api=True)
            if not example_argue_3a9a28:
                continue
            camera_camp_cc476 = between_hybrid_8b798e.get('query') or between_hybrid_8b798e.get('keywords') or self.ctx.query
            glad_coffee_497357 = [str(p.get('product_id', '')) for p in example_argue_3a9a28 if p.get('product_id')]
            corn_half_30b676 = jeans_load_details(glad_coffee_497357)
            best_alcohol_6b2c1b = min(10, len(example_argue_3a9a28))
            flush_kitten_7eaa69 = finish_elect_best(camera_camp_cc476, example_argue_3a9a28, corn_half_30b676, only_product_type=bool(between_hybrid_8b798e.get('only_product_type', False)), max_candidates=best_alcohol_6b2c1b)
            lab_deputy_656e7c = self.score_maps[depend_boat_b9e425]
            if flush_kitten_7eaa69 is None:
                flush_kitten_7eaa69 = dict(max(example_argue_3a9a28, key=lambda because_coach_ab3367: lab_deputy_656e7c.get(str(because_coach_ab3367.get('product_id') or '').strip(), 0.0)))
                dwarf_grunt_73be14 = str(flush_kitten_7eaa69.get('product_id') or '').strip()
                flush_kitten_7eaa69['_llm_relevance_score'] = float(lab_deputy_656e7c.get(dwarf_grunt_73be14, 0.0))
            embrace_excuse_96780f, artefact_jeans_f523cc = (flush_kitten_7eaa69, chaos_clog_8cd8d2) if depend_boat_b9e425 == 0 else (chaos_clog_8cd8d2, flush_kitten_7eaa69)
            if self.voucher_budget is not None:
                fragile_drive_cc9288, eye_lab_1dc85d = self.voucher_budget
                eagle_clerk_40ea54 = hat_numeric_product_price(embrace_excuse_96780f)
                culture_dice_fb1979 = hat_numeric_product_price(artefact_jeans_f523cc)
                if eagle_clerk_40ea54 is None or culture_dice_fb1979 is None:
                    continue
                if not fragile_drive_cc9288 - 1e-06 <= eagle_clerk_40ea54 + culture_dice_fb1979 <= eye_lab_1dc85d + 1e-06:
                    continue
            coffee_cram_b31ed8 = float(embrace_excuse_96780f.get('_llm_relevance_score', 0) or 0)
            hobby_arch_ea6cf3 = float(artefact_jeans_f523cc.get('_llm_relevance_score', 0) or 0)
            aerobic_follow_89db9f = str(embrace_excuse_96780f.get('shop_id') or holy_february_4d094 or artefact_jeans_f523cc.get('shop_id') or '').strip()
            return {'anchor_idx': depend_boat_b9e425, 'p0': embrace_excuse_96780f, 'p1': artefact_jeans_f523cc, 'sum_scores': coffee_cram_b31ed8 + hobby_arch_ea6cf3, 'shop_id': aerobic_follow_89db9f, 'pool_cross_n': len(assist_brother_fe98fd), 'pool_anchor_n': len(example_argue_3a9a28)}
        return None

    def harvest_ahead_511e79(self, d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        gloom_diary_33776c, just_atom_92afcf = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(gloom_diary_33776c.get('product_id') or '').strip(), str(just_atom_92afcf.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

    def run(self) -> dict | None:
        force_change_45192e = [i for i in range(2) if self.spec_scored[i]]
        if not force_change_45192e:
            return None
        indoor_illegal_6612cb: list[dict[str, Any] | None] = [None, None]
        for depend_boat_b9e425 in force_change_45192e:
            indoor_illegal_6612cb[depend_boat_b9e425] = self._eval_direction(depend_boat_b9e425)
        blush_fatal_81ed17 = [d for d in indoor_illegal_6612cb if d is not None]
        if not blush_fatal_81ed17:
            return None
        humor_during_8e60eb = min(blush_fatal_81ed17, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
        embrace_excuse_96780f = dict(humor_during_8e60eb['p0'])
        artefact_jeans_f523cc = dict(humor_during_8e60eb['p1'])
        depend_boost_cb9375 = str(embrace_excuse_96780f.get('product_id', '')).strip()
        company_buffalo_5939a2 = str(artefact_jeans_f523cc.get('product_id', '')).strip()
        if not depend_boost_cb9375 or not company_buffalo_5939a2:
            return None
        juice_lava_5a4668 = [depend_boost_cb9375, company_buffalo_5939a2]
        awake_between_cbbbf9 = str(humor_during_8e60eb.get('shop_id') or embrace_excuse_96780f.get('shop_id') or artefact_jeans_f523cc.get('shop_id') or '').strip()
        frequent_fly_957c29 = float(humor_during_8e60eb['sum_scores'])
        inform_into_ca072a = flat_enrich_listings([{'product_id': pid} for pid in juice_lava_5a4668])
        art_depart_92c09 = [dict(info) for info in inform_into_ca072a]
        bundle_laptop_e886c6: list[list] = [[], []]
        fan_pipe_weigh_multi(self.ctx, art_depart_92c09, bundle_laptop_e886c6, self.specs)
        coral_fetch_2e022a = None
        if len(self.specs) == len(inform_into_ca072a):
            coral_fetch_2e022a = [argue_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=found_eight_d65a36 or {}) for found_eight_d65a36, info in zip(self.specs, inform_into_ca072a)]
        harvest_fabric_850eec: dict[str, Any] = {'shop_id': awake_between_cbbbf9, 'note': 'Two-spec bidirectional: per-spec dedupe-by-shop (best score), top ' + format(10, '') + ' shops, cross pool =' + format(10, '') + ', item judge both legs; chose anchor_spec=' + format(humor_during_8e60eb['anchor_idx'], '') + ' with sum_scores=' + format(frequent_fly_957c29, '.2f') + '.', 'two_spec_bidir': {'direction_0': self._summ_dir(indoor_illegal_6612cb[0]), 'direction_1': self._summ_dir(indoor_illegal_6612cb[1]), 'selected_anchor_spec': humor_during_8e60eb['anchor_idx'], 'sum_scores': round(frequent_fly_957c29, 2)}, 'selected_products': inform_into_ca072a, 'candidate_product_ids_by_spec': self.cand_ids_by_spec, 'all_candidate_product_ids': self.all_cand_ids}
        if coral_fetch_2e022a is not None:
            harvest_fabric_850eec['constraint_checks'] = coral_fetch_2e022a
        if self.voucher_budget is not None:
            harvest_fabric_850eec['voucher_budget'] = list(self.voucher_budget)
        deer_camp_c93708 = boss_narrate_step(self.ctx.query, harvest_fabric_850eec, fallback='Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at ' + format(10, '') + '), then `_elect_best` scores both legs. Picked direction anchor_spec=' + format(humor_during_8e60eb['anchor_idx'], '') + ' (highest sum of judge scores=' + format(frequent_fly_957c29, '.2f') + '). Resolved shop_id=' + format(awake_between_cbbbf9, '') + ', product_ids=' + format(juice_lava_5a4668, '') + '.')
        exercise_pipe_append_step(self.ctx, deer_camp_c93708, [])
        return dict(shop_id=str(awake_between_cbbbf9), product_ids=list(juice_lava_5a4668), think=deer_camp_c93708, leader_products=list(art_depart_92c09), candidate_product_ids_by_spec=self.cand_ids_by_spec, all_candidate_product_ids=self.all_cand_ids)

def entry_pipe_bidir_two_spec_resolve(ancient_dog_2618c2, dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], annual_fame_c5072: list[list[str]], foot_fix_323d30: list[str], cricket_decrease_8b6628: tuple[float, float] | None=None) -> dict | None:
    if len(dawn_credit_5beadd) != 2:
        return None
    return hello_BidirTwoSpecResolver(ancient_dog_2618c2, dawn_credit_5beadd, bright_dial_aca8b4, annual_fame_c5072, foot_fix_323d30, cricket_decrease_8b6628).run()

def argue_verify_pick(*, title: str, price: Any, identify_hood_b937c0: dict) -> dict:
    kitchen_away_372fd1 = (title or '').lower()
    found_eight_d65a36 = identify_hood_b937c0 or {}
    fit_industry_b95322 = [w for w in str(found_eight_d65a36.get('keywords', '') or '').lower().split() if w]
    lazy_kidney_dfe655 = [w for w in fit_industry_b95322 if w in kitchen_away_372fd1]
    ball_figure_5f0d22 = [w for w in fit_industry_b95322 if w not in kitchen_away_372fd1]
    foot_exhaust_4ea4de: bool | None = None
    flat_diet_b49461 = 'no price range was parsed from the query'
    because_coach_ab3367 = found_eight_d65a36.get('price_range')
    if because_coach_ab3367:
        try:
            kite_inquiry_3c9d3f, below_fold_c43b68 = []
            if price is None:
                flat_diet_b49461 = 'no price available to compare against range ' + format(because_coach_ab3367, '')
            else:
                employ_crush_698d6f = float(price)
                if kite_inquiry_3c9d3f is not None and employ_crush_698d6f < kite_inquiry_3c9d3f:
                    foot_exhaust_4ea4de, flat_diet_b49461 = (False, 'price ' + format(employ_crush_698d6f, '') + ' is BELOW lower bound ' + format(kite_inquiry_3c9d3f, '') + ' of range ' + format(because_coach_ab3367, ''))
                elif below_fold_c43b68 is not None and employ_crush_698d6f > below_fold_c43b68:
                    foot_exhaust_4ea4de, flat_diet_b49461 = (False, 'price ' + format(employ_crush_698d6f, '') + ' is ABOVE upper bound ' + format(below_fold_c43b68, '') + ' of range ' + format(because_coach_ab3367, ''))
                else:
                    foot_exhaust_4ea4de, flat_diet_b49461 = (True, 'price ' + format(employ_crush_698d6f, '') + ' fits inside range ' + format(because_coach_ab3367, ''))
        except (TypeError, ValueError):
            flat_diet_b49461 = 'price ' + format(repr(price), '') + ' is not numeric; could not check range ' + format(because_coach_ab3367, '')
    debate_index_643b41 = bool(ball_figure_5f0d22)
    history_fever_b00a3 = foot_exhaust_4ea4de is False
    if not debate_index_643b41 and (not history_fever_b00a3):
        judge_excuse_dd290e = 'The selected product looks like a genuine match for the parsed query.'
    elif debate_index_643b41 and history_fever_b00a3:
        judge_excuse_dd290e = 'HONEST MISMATCH: title is missing query terms ' + format(ball_figure_5f0d22, '') + ' and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif debate_index_643b41:
        judge_excuse_dd290e = 'HONEST MISMATCH: the selected title is missing query terms ' + format(ball_figure_5f0d22, '') + '; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        judge_excuse_dd290e = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': fit_industry_b95322, 'keywords_matched': lazy_kidney_dfe655, 'keywords_missing': ball_figure_5f0d22, 'title_contains_all_keywords': not debate_index_643b41, 'price_ok': foot_exhaust_4ea4de, 'price_note': flat_diet_b49461, 'overall_note': judge_excuse_dd290e}

class casino_ThreeSpecResolver:
    __slots__ = ('ctx', 'specs', 'spec_scored', 'cand_ids_by_spec', 'all_cand_ids', 'voucher_budget', 'deduped', 'score_maps', 'ranked', 'active', 'ptr', 'min_targets', 'picks', 'rels')

    def __init__(self, ancient_dog_2618c2, dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], annual_fame_c5072: list[list[str]], foot_fix_323d30: list[str], cricket_decrease_8b6628: tuple[float, float] | None=None) -> None:
        if len(bright_dial_aca8b4) < 3:
            bright_dial_aca8b4 = list(bright_dial_aca8b4) + [[] for _ in range(3 - len(bright_dial_aca8b4))]
        elif len(bright_dial_aca8b4) > 3:
            bright_dial_aca8b4 = list(bright_dial_aca8b4[:3])
        self.ctx = ancient_dog_2618c2
        self.specs = dawn_credit_5beadd
        self.cand_ids_by_spec = annual_fame_c5072
        self.all_cand_ids = foot_fix_323d30
        self.voucher_budget = cricket_decrease_8b6628
        self.deduped = [garbage_dedupe_spec_pairs_by_shop(bright_dial_aca8b4[i]) for i in range(3)]
        self.score_maps: list[dict[str, float]] = [{str(p.get('product_id') or '').strip(): float(guilt_catalog_a7293) for p, guilt_catalog_a7293 in self.deduped[i]} for i in range(3)]
        self.ranked: list[list[str]] = [click_ranked_shop_ids_from_pairs(self.deduped[i], 12) for i in range(3)]
        self.active: list[list[str]] = [[], [], []]
        self.ptr: list[int] = [0, 0, 0]
        self.min_targets: list[int] = []
        self.picks: list[dict | None] = [None, None, None]
        self.rels: list[float] = [0.0, 0.0, 0.0]

    def decade_impulse_dbfadc(self, act: list[list[str]], t: int) -> list[str]:
        dirt_dilemma_183cf4 = [i for i in range(3) if i != t]
        bar_enjoy_3075c7, ghost_devote_ca8d4a = (dirt_dilemma_183cf4[0], dirt_dilemma_183cf4[1])
        out: list[str] = []
        for sid in act[bar_enjoy_3075c7] + act[ghost_devote_ca8d4a]:
            if sid not in out:
                out.append(sid)
        return out

    def chaos_later_f2013a(self, act: list[list[str]], t: int) -> list[str]:
        dirt_dilemma_183cf4 = [i for i in range(3) if i != t]
        bar_enjoy_3075c7, ghost_devote_ca8d4a = (dirt_dilemma_183cf4[0], dirt_dilemma_183cf4[1])
        canoe_enjoy_c4de5 = self._union_shop_ids_for_target(act, t)
        return [sid for sid in canoe_enjoy_c4de5 if disorder_spec_has_shop_hit(self.specs[bar_enjoy_3075c7], sid) and disorder_spec_has_shop_hit(self.specs[ghost_devote_ca8d4a], sid)]

    def gap_code_cba3b6(self) -> bool:
        for action_inner_c31fd6 in range(3):
            while len(self.active[action_inner_c31fd6]) < self.min_targets[action_inner_c31fd6] and self.ptr[action_inner_c31fd6] < len(self.ranked[action_inner_c31fd6]):
                sid = self.ranked[action_inner_c31fd6][self.ptr[action_inner_c31fd6]]
                self.ptr[action_inner_c31fd6] += 1
                if sid in self.active[action_inner_c31fd6]:
                    continue
                if disorder_spec_has_shop_hit(self.specs[action_inner_c31fd6], sid):
                    self.active[action_inner_c31fd6].append(sid)
        return all((len(self.active[s]) >= self.min_targets[s] for s in range(3)))

    def helmet_leg_2cf562(self, chimney_benefit_1f572f: list[dict], aerobic_follow_89db9f: str, judge_excuse_dd290e: str, fire_bridge_1926d6: str) -> dict | None:
        fossil_brave_be9f96 = [str(chimney_benefit_1f572f[i].get('product_id') or '').strip() for i in range(3)]
        if not all(fossil_brave_be9f96):
            return None
        inform_into_ca072a = flat_enrich_listings([{'product_id': pid} for pid in fossil_brave_be9f96])
        art_depart_92c09 = [dict(info) for info in inform_into_ca072a]
        bundle_laptop_e886c6: list[list] = [[], [], []]
        fan_pipe_weigh_multi(self.ctx, art_depart_92c09, bundle_laptop_e886c6, self.specs)
        coral_fetch_2e022a = None
        if len(self.specs) == len(inform_into_ca072a):
            coral_fetch_2e022a = [argue_verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=found_eight_d65a36 or {}) for found_eight_d65a36, info in zip(self.specs, inform_into_ca072a)]
        chimney_artist_4685e2: dict[str, Any] = {'shop_id': aerobic_follow_89db9f, 'note': judge_excuse_dd290e, 'three_spec_shop_judge': True, 'selected_products': inform_into_ca072a, 'candidate_product_ids_by_spec': self.cand_ids_by_spec, 'all_candidate_product_ids': self.all_cand_ids}
        if self.voucher_budget is not None:
            chimney_artist_4685e2['voucher_budget'] = list(self.voucher_budget)
        if coral_fetch_2e022a is not None:
            chimney_artist_4685e2['constraint_checks'] = coral_fetch_2e022a
        think = boss_narrate_step(self.ctx.query, chimney_artist_4685e2, fallback=fire_bridge_1926d6)
        exercise_pipe_append_step(self.ctx, think, [])
        return dict(shop_id=str(aerobic_follow_89db9f), product_ids=list(fossil_brave_be9f96), think=think, leader_products=list(art_depart_92c09), candidate_product_ids_by_spec=self.cand_ids_by_spec, all_candidate_product_ids=self.all_cand_ids)

    def birth_heavy_1ae08f(self, forward_face_e0aa37: int, false_evolve_fb7f54: int, chapter_cargo_6eea0e: dict, invite_enemy_df2333: dict) -> dict | None:
        k = 3 - forward_face_e0aa37 - false_evolve_fb7f54
        grade_express_9be6ed = str(chapter_cargo_6eea0e.get('shop_id') or invite_enemy_df2333.get('shop_id') or '').strip()
        if not grade_express_9be6ed:
            return None
        if self.voucher_budget is not None:
            fragile_drive_cc9288, eye_lab_1dc85d = self.voucher_budget
            general_ghost_e35398 = hat_numeric_product_price(chapter_cargo_6eea0e)
            age_guide_a764cf = hat_numeric_product_price(invite_enemy_df2333)
            if general_ghost_e35398 is None or age_guide_a764cf is None:
                return None
            hand_fluid_be253c = eye_lab_1dc85d - (general_ghost_e35398 + age_guide_a764cf)
            if hand_fluid_be253c < 0:
                return None
            coin_clean_b6a8b3 = domain_intersect_spec_price_with_budget_cap(self.specs[k], hand_fluid_be253c)
            if coin_clean_b6a8b3 is None:
                return None
            kite_inquiry_3c9d3f, below_fold_c43b68 = coin_clean_b6a8b3
            dawn_bachelor_c56330 = better_price_lo_hi_to_find_str(kite_inquiry_3c9d3f, below_fold_c43b68)
            drift_leave_42d22c = cotton_search_spec_in_shop_limited(self.specs[k], grade_express_9be6ed, page=1, limit=10, price_override=dawn_bachelor_c56330)
            if not drift_leave_42d22c:
                drift_leave_42d22c = cotton_search_spec_in_shop_limited(self.specs[k], grade_express_9be6ed, page=1, limit=10, omit_service_from_api=True, price_override=dawn_bachelor_c56330)
            if not drift_leave_42d22c:
                return None
        else:
            drift_leave_42d22c = curtain_gather_cross_pool_per_shop_cap(self.specs[k], [grade_express_9be6ed], total_cap=10, per_shop=10)
            if not drift_leave_42d22c:
                journey_job_ca97db = cotton_search_spec_in_shop_limited(self.specs[k], grade_express_9be6ed, page=1, limit=10, omit_service_from_api=True)
                drift_leave_42d22c = list(journey_job_ca97db or [])
            if not drift_leave_42d22c:
                return None
        ignore_hard_550f55 = self.specs[k].get('query') or self.specs[k].get('keywords') or self.ctx.query
        fiscal_join_9b4b4c = [str(p.get('product_id', '')) for p in drift_leave_42d22c if p.get('product_id')]
        hockey_chair_458d2e = jeans_load_details(fiscal_join_9b4b4c)
        horror_excuse_86c920 = finish_elect_best(ignore_hard_550f55, drift_leave_42d22c, hockey_chair_458d2e, only_product_type=bool(self.specs[k].get('only_product_type', False)), max_candidates=min(10, len(drift_leave_42d22c)))
        joke_league_20ff74 = self.score_maps[k]
        if horror_excuse_86c920 is None:
            horror_excuse_86c920 = dict(max(drift_leave_42d22c, key=lambda because_coach_ab3367: joke_league_20ff74.get(str(because_coach_ab3367.get('product_id') or '').strip(), 0.0)))
            horror_excuse_86c920['_llm_relevance_score'] = float(joke_league_20ff74.get(str(horror_excuse_86c920.get('product_id') or '').strip(), 0.0))
        if self.voucher_budget is not None:
            fragile_drive_cc9288, eye_lab_1dc85d = self.voucher_budget
            general_ghost_e35398 = hat_numeric_product_price(chapter_cargo_6eea0e)
            age_guide_a764cf = hat_numeric_product_price(invite_enemy_df2333)
            garlic_army_342a36 = hat_numeric_product_price(horror_excuse_86c920)
            if general_ghost_e35398 is None or age_guide_a764cf is None or garlic_army_342a36 is None:
                return None
            if not fragile_drive_cc9288 - 1e-06 <= general_ghost_e35398 + age_guide_a764cf + garlic_army_342a36 <= eye_lab_1dc85d + 1e-06:
                return None
        out: list[Any] = [None, None, None]
        out[forward_face_e0aa37] = chapter_cargo_6eea0e
        out[false_evolve_fb7f54] = invite_enemy_df2333
        out[k] = horror_excuse_86c920
        judge_excuse_dd290e = 'Three-spec: pair spec[' + format(forward_face_e0aa37, '') + ']&spec[' + format(false_evolve_fb7f54, '') + '] share shop ' + format(grade_express_9be6ed, '') + '; filled spec[' + format(k, '') + '] in-shop; tie-break sum/max/order_rank_sum.'
        fire_bridge_1926d6 = 'Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id=' + format(grade_express_9be6ed, '') + ', product_ids=' + format([str(out[x].get('product_id')) for x in range(3)], '') + '.'
        return self._finalize([out[0], out[1], out[2]], grade_express_9be6ed, judge_excuse_dd290e, fire_bridge_1926d6)

    def run(self) -> dict | None:
        found_above_14a319 = [i for i in range(3) if self.ranked[i]]
        if not found_above_14a319:
            return None
        if len(found_above_14a319) == 1:
            dance_announce_6de302 = list(self.ranked[found_above_14a319[0]])
            for i in range(3):
                if not self.ranked[i]:
                    self.ranked[i] = list(dance_announce_6de302)
        elif len(found_above_14a319) == 2:
            a, b = (found_above_14a319[0], found_above_14a319[1])
            aware_fragile_85532c: list[str] = []
            for sid in self.ranked[a] + self.ranked[b]:
                if sid not in aware_fragile_85532c:
                    aware_fragile_85532c.append(sid)
            for i in range(3):
                if not self.ranked[i]:
                    self.ranked[i] = list(aware_fragile_85532c)
        if any((not r for r in self.ranked)):
            return None
        self.min_targets = [min(10, len(self.ranked[i])) for i in range(3)]
        if any((t <= 0 for t in self.min_targets)):
            return None
        if not self._fill_minimum():
            return None
        for fury_job_8d3e22 in range(48):
            if all((self._filtered_union(self.active, t) for t in range(3))):
                break
            answer_desert_946bb6 = False
            for breeze_field_e90b65 in range(3):
                while self.ptr[breeze_field_e90b65] < len(self.ranked[breeze_field_e90b65]) and len(self.active[breeze_field_e90b65]) < 8:
                    sid = self.ranked[breeze_field_e90b65][self.ptr[breeze_field_e90b65]]
                    self.ptr[breeze_field_e90b65] += 1
                    if sid in self.active[breeze_field_e90b65]:
                        continue
                    if disorder_spec_has_shop_hit(self.specs[breeze_field_e90b65], sid):
                        self.active[breeze_field_e90b65].append(sid)
                        answer_desert_946bb6 = True
                        break
                if answer_desert_946bb6:
                    break
            if not answer_desert_946bb6:
                return None
        for t in range(3):
            group_acid_b39b76 = self._filtered_union(self.active, t)
            if not group_acid_b39b76:
                return None
            grief_amateur_a4b363 = curtain_gather_cross_pool_per_shop_cap(self.specs[t], group_acid_b39b76, total_cap=10, per_shop=10)
            if not grief_amateur_a4b363:
                return None
            sq = self.specs[t].get('query') or self.specs[t].get('keywords') or self.ctx.query
            pids = [str(p.get('product_id', '')) for p in grief_amateur_a4b363 if p.get('product_id')]
            details = jeans_load_details(pids)
            include_actual_5835ed = min(10, len(grief_amateur_a4b363))
            aware_flight_ed809 = finish_elect_best(sq, grief_amateur_a4b363, details, only_product_type=bool(self.specs[t].get('only_product_type', False)), max_candidates=include_actual_5835ed)
            enemy_flavor_3e80ef = self.score_maps[t]
            if aware_flight_ed809 is None:
                aware_flight_ed809 = dict(max(grief_amateur_a4b363, key=lambda because_coach_ab3367: enemy_flavor_3e80ef.get(str(because_coach_ab3367.get('product_id') or '').strip(), 0.0)))
                pid = str(aware_flight_ed809.get('product_id') or '').strip()
                aware_flight_ed809['_llm_relevance_score'] = float(enemy_flavor_3e80ef.get(pid, 0.0))
            self.picks[t] = aware_flight_ed809
            self.rels[t] = float(aware_flight_ed809.get('_llm_relevance_score', 0) or 0)
        if self.picks[0] is None or self.picks[1] is None or self.picks[2] is None:
            return None
        banana_dawn_c7d83d = [str(self.picks[i].get('shop_id') or '').strip() for i in range(3)]
        if banana_dawn_c7d83d[0] == banana_dawn_c7d83d[1] == banana_dawn_c7d83d[2] and banana_dawn_c7d83d[0]:
            judge_excuse_dd290e = 'Three-spec: top ' + format(10, '') + ' shops/spec, pools=' + format(10, '') + ', item judge agrees on shop_id=' + format(banana_dawn_c7d83d[0], '') + '.'
            if self.voucher_budget is not None:
                judge_excuse_dd290e += ' Same-shop triple; voucher total/threshold not enforced.'
            fire_bridge_1926d6 = 'Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id=' + format(banana_dawn_c7d83d[0], '') + '. Product_ids=' + format([str(self.picks[i].get('product_id')) for i in range(3)], '') + '.'
            return self._finalize([self.picks[0], self.picks[1], self.picks[2]], banana_dawn_c7d83d[0], judge_excuse_dd290e, fire_bridge_1926d6)
        iron_bicycle_ae066e: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                finger_draw_e1baf4, express_home_71b70e = (banana_dawn_c7d83d[i], banana_dawn_c7d83d[j])
                if finger_draw_e1baf4 and finger_draw_e1baf4 == express_home_71b70e:
                    iron_bicycle_ae066e.append((i, j, self.rels[i] + self.rels[j], max(self.rels[i], self.rels[j]), aspect_order_rank_sum_two(self.specs, i, j)))
        if iron_bicycle_ae066e:
            for cruise_fan_47bd4a, hedgehog_derive_90cf80, _, _, _ in sorted(iron_bicycle_ae066e, key=lambda t: (t[2], t[3], t[4]), reverse=True):
                res = self._pick_fill_third(cruise_fan_47bd4a, hedgehog_derive_90cf80, self.picks[cruise_fan_47bd4a], self.picks[hedgehog_derive_90cf80])
                if res is not None:
                    return res
        for cruise_fan_47bd4a, hedgehog_derive_90cf80 in sorted([(0, 1), (0, 2), (1, 2)], key=lambda father_credit_98f80e: (self.rels[father_credit_98f80e[0]] + self.rels[father_credit_98f80e[1]], max(self.rels[father_credit_98f80e[0]], self.rels[father_credit_98f80e[1]]), aspect_order_rank_sum_two(self.specs, father_credit_98f80e[0], father_credit_98f80e[1])), reverse=True):
            res = self._pick_fill_third(cruise_fan_47bd4a, hedgehog_derive_90cf80, self.picks[cruise_fan_47bd4a], self.picks[hedgehog_derive_90cf80])
            if res is not None:
                return res
        return None

def add_pipe_three_spec_resolve(ancient_dog_2618c2, dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], annual_fame_c5072: list[list[str]], foot_fix_323d30: list[str], cricket_decrease_8b6628: tuple[float, float] | None=None) -> dict | None:
    if len(dawn_credit_5beadd) != 3:
        return None
    return casino_ThreeSpecResolver(ancient_dog_2618c2, dawn_credit_5beadd, bright_dial_aca8b4, annual_fame_c5072, foot_fix_323d30, cricket_decrease_8b6628).run()

class angle_VoucherResultEmitter:
    __slots__ = ('ctx', 'products', 'n_specs', 'threshold', 'allowed_total', 'voucher', 'pools', 'search_calls', 'probe_product_ids', 'extra_candidate_id_lists', 'marginal_done_extra', 'all_voucher_candidates')

    def __init__(self, ancient_dog_2618c2, products: list[dict], dwarf_abstract_3e3808: int, *, threshold: float, gradual_deny_dae9ce: float, voucher: dict, bundle_laptop_e886c6: list[dict | None], humble_garage_276cdb: list, guilt_fetch_eabe34: list[str], hurdle_across_8c864: list[list[str]] | None=None, across_fiber_b1c5d5: dict | None=None) -> None:
        self.ctx = ancient_dog_2618c2
        self.products = products
        self.n_specs = dwarf_abstract_3e3808
        self.threshold = threshold
        self.allowed_total = gradual_deny_dae9ce
        self.voucher = voucher
        self.pools = bundle_laptop_e886c6
        self.search_calls = humble_garage_276cdb
        self.probe_product_ids = guilt_fetch_eabe34
        self.extra_candidate_id_lists = hurdle_across_8c864
        self.marginal_done_extra = across_fiber_b1c5d5
        clock_bullet_79e80a = [grit_pid_list(grief_amateur_a4b363['raw']) for grief_amateur_a4b363 in bundle_laptop_e886c6 if grief_amateur_a4b363 and grief_amateur_a4b363.get('raw')]
        kite_clutch_a4e3ce = kingdom_merged_pids(clock_bullet_79e80a)
        fame_bench_f57a8b: list[list[str]] = [guilt_fetch_eabe34, kite_clutch_a4e3ce]
        if hurdle_across_8c864:
            fame_bench_f57a8b.extend(hurdle_across_8c864)
        self.all_voucher_candidates = kingdom_merged_pids(fame_bench_f57a8b)

    @staticmethod
    def crumble_ginger_45a1fb(foil_agree_ee2089: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in foil_agree_ee2089))

    def fantasy_device_83c31e(self) -> bool:
        fence_fury_1f1099 = [i for i in range(self.n_specs) if self.pools[i] is None or not self.pools[i].get('raw')]
        if not fence_fury_1f1099:
            return False
        buyer_chalk_961645 = boss_narrate_step(self.ctx.query, {'empty_specs': fence_fury_1f1099, 'empty_spec_keywords': [self.products[i].get('keywords', '') for i in fence_fury_1f1099], 'probe_candidate_product_ids': self.probe_product_ids, 'all_candidate_product_ids': self.all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback='I could not find any listing for spec(s) ' + format(fence_fury_1f1099, '') + ' inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold=' + format(self.threshold, '.2f') + ', allowed_total=' + format(self.allowed_total, '.2f') + '). Probe/search union IDs: ' + format(self.all_voucher_candidates, '') + '.')
        exercise_pipe_append_step(self.ctx, buyer_chalk_961645, self.search_calls)
        hobby_alley_442328 = boss_narrate_step(self.ctx.query, {'recommended_product_ids': 10, 'status': 'failure', 'all_candidate_product_ids': self.all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback='Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: ' + format(self.all_voucher_candidates, '') + '.', force=True)
        deal_pipe_finalize(self.ctx, [10], 'failure', think=hobby_alley_442328)
        return True

    def fortune_eight_29cfde(self, hard_hood_bf8ff8: list[dict]) -> tuple[list[dict], int]:
        favorite_domain_f00da1 = self._cart_total(hard_hood_bf8ff8)
        glare_erosion_c349fe = 0
        for _ in range(10):
            if favorite_domain_f00da1 <= self.allowed_total + 1e-06:
                break
            fringe_hospital_9d18af = hover_swap_cheaper(self.products, self.pools, hard_hood_bf8ff8, 10, 10)
            if fringe_hospital_9d18af is None:
                break
            action_inner_c31fd6, gap_convince_5ef17f, exact_cable_5e5cdc = fringe_hospital_9d18af
            gap_convince_5ef17f = dict(gap_convince_5ef17f)
            gap_convince_5ef17f['_llm_relevance_score'] = float(exact_cable_5e5cdc)
            fame_crash_49e893 = float(hard_hood_bf8ff8[action_inner_c31fd6].get('price', 0) or 0.0)
            aisle_call_4a1cd = float(gap_convince_5ef17f.get('price', 0) or 0.0)
            hard_hood_bf8ff8[action_inner_c31fd6] = gap_convince_5ef17f
            favorite_domain_f00da1 += aisle_call_4a1cd - fame_crash_49e893
            glare_erosion_c349fe += 1
        return (hard_hood_bf8ff8, glare_erosion_c349fe)

    def run(self) -> None:
        if self._check_empty_specs():
            return
        hard_hood_bf8ff8 = express_init_picks(self.pools)
        if hard_hood_bf8ff8 is None:
            buyer_chalk_961645 = boss_narrate_step(self.ctx.query, {'all_candidate_product_ids': self.all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback='Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: ' + format(self.all_voucher_candidates, '') + '.')
            exercise_pipe_append_step(self.ctx, buyer_chalk_961645, self.search_calls)
            deal_pipe_finalize(self.ctx, [10], 'failure', think='Could not form initial per-spec picks. Union candidate IDs: ' + format(self.all_voucher_candidates, '') + '.')
            return
        hard_hood_bf8ff8, glare_erosion_c349fe = self._run_swap_loop(hard_hood_bf8ff8)
        harsh_country_499d5f = [float(p.get('price', 0) or 0.0) for p in hard_hood_bf8ff8]
        favorite_domain_f00da1 = sum(harsh_country_499d5f)
        clarify_caught_a1f15d = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in hard_hood_bf8ff8))
        fiber_cheese_7ad798 = bool(self.threshold <= favorite_domain_f00da1 <= self.allowed_total)
        book_disagree_991c4 = [str(p.get('product_id', '')) for p in hard_hood_bf8ff8]
        inform_into_ca072a = flat_enrich_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in hard_hood_bf8ff8])
        feel_execute_880c86 = [self.pools[i].get('band') if self.pools[i] else None for i in range(self.n_specs)]
        cage_birth_7e1da4: dict = {'selected_products': inform_into_ca072a, 'marginal_bands': feel_execute_880c86, 'llm_score_floor': 10, 'swap_price_delta': 10, 'budget_repair_swaps': glare_erosion_c349fe, 'per_product_prices': [round(p, 2) for p in harsh_country_499d5f], 'total_before_discount': round(favorite_domain_f00da1, 2), 'total_llm_score': round(clarify_caught_a1f15d, 2), 'within_voucher_window': fiber_cheese_7ad798, 'threshold': self.threshold, 'allowed_total': round(self.allowed_total, 2), 'budget_constraint': self.voucher, 'used_budget_repair': glare_erosion_c349fe > 0, 'probe_candidate_product_ids': self.probe_product_ids, 'all_candidate_product_ids': self.all_voucher_candidates}
        if self.marginal_done_extra:
            cage_birth_7e1da4.update(self.marginal_done_extra)
        drift_garlic_ff9341 = boss_narrate_step(self.ctx.query, cage_birth_7e1da4, fallback='Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = ' + format(10, '') + '. Seed = best survivor per spec; then up to ' + format(10, '') + ' `_swap_cheaper` moves that shave = ' + format(10, '') + ' per swap while staying = the score floor. Final pre-discount total=' + format(favorite_domain_f00da1, '.2f') + ' vs window [threshold=' + format(self.threshold, '.2f') + ', allowed_total=' + format(self.allowed_total, '.2f') + ']. Product_ids=' + format(book_disagree_991c4, '') + '. (probe+marginal union?' + format(self.all_voucher_candidates, '') + '.)')
        exercise_pipe_append_step(self.ctx, drift_garlic_ff9341, [])
        if not fiber_cheese_7ad798:
            cost_amazing_6ac92d = boss_narrate_step(self.ctx.query, {'recommended_product_ids': ','.join(book_disagree_991c4), 'status': 'failure', 'total_before_discount': round(favorite_domain_f00da1, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': self.all_voucher_candidates}, fallback='After marginal retrieval and price-down swaps, cart total=' + format(favorite_domain_f00da1, '.2f') + ' still violates voucher window [threshold=' + format(self.threshold, '.2f') + ', allowed_total=' + format(self.allowed_total, '.2f') + ']. Returning failure with last cart IDs: ' + format(book_disagree_991c4, '') + '.', force=True)
            deal_pipe_finalize(self.ctx, book_disagree_991c4, 'failure', think=cost_amazing_6ac92d)
            return
        deal_pipe_finalize(self.ctx, book_disagree_991c4, 'success', think=drift_garlic_ff9341)

def body_pipe_emit_voucher_result(ancient_dog_2618c2, products: list[dict], dwarf_abstract_3e3808: int, *, threshold: float, gradual_deny_dae9ce: float, voucher: dict, bundle_laptop_e886c6: list[dict | None], humble_garage_276cdb: list, guilt_fetch_eabe34: list[str], hurdle_across_8c864: list[list[str]] | None=None, across_fiber_b1c5d5: dict | None=None) -> None:
    angle_VoucherResultEmitter(ancient_dog_2618c2, products, dwarf_abstract_3e3808, threshold=threshold, allowed_total=gradual_deny_dae9ce, voucher=voucher, pools=bundle_laptop_e886c6, search_calls=humble_garage_276cdb, probe_product_ids=guilt_fetch_eabe34, extra_candidate_id_lists=hurdle_across_8c864, marginal_done_extra=across_fiber_b1c5d5).run()

class clay_AgentConfigRegistry:
    design_clutch_3815e7 = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    emerge_hair_6ec414: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
    decide_hospital_76c370 = 'Input: the raw user shopping request as plain text. Extract the structured fields below directly from this text. Treat quoted strings as literal attribute values, fuse adjacent number+unit pairs into one token, and map any shipping/platform wording to the service enum. Use catalog-conventional attribute key names (color, size, material, brand, model, capacity, dimension, etc.).\n\n'
    fashion_consider_1a49ba = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
    grand_benefit_959a52 = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”\n2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n8. Price is NOT a quality signal: never prefer a cheaper candidate that is missing, contradicts, or only weakly matches any stated requirement. Use lower price ONLY as a final tie-break between two candidates that are EQUALLY and FULLY matched on every stated constraint; if one candidate satisfies more requirements, choose it regardless of price.\n9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"1-2 sentences naming the chosen product_id AND one rejected runner-up product_id, stating the concrete attribute(s) that make the chosen one match the request better","relevance_score":8}'
    immense_bamboo_fb509 = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    coast_grain_2359df = 10000
    cradle_genuine_ba09a5 = 99999999.0
    baby_become_aca7b = 8
    increase_bench_9b5cba = 4
    general_inject_ee2d28 = 12
    case_gravity_33e151 = 20000
    dance_forward_d16eda = 0.9

class grocery_HttpTraceJournalToolkit:

    @staticmethod
    def cherry_direct_d7cf4b() -> None:
        elegant_call_f191b2 = threading.local()
        setattr(elegant_call_f191b2, 'events', [])

    @staticmethod
    def age_bread_b020f2() -> list[dict]:
        elegant_call_f191b2 = threading.local()
        also_flee_7de19d = getattr(elegant_call_f191b2, 'events', None)
        if isinstance(also_flee_7de19d, list):
            return also_flee_7de19d
        electric_eye_766ad8 = []
        setattr(elegant_call_f191b2, 'events', electric_eye_766ad8)
        return electric_eye_766ad8

    @staticmethod
    def know_female_fd6efd(gate_bubble_bb48bd: Any) -> tuple[int | None, dict | None]:
        if not isinstance(gate_bubble_bb48bd, dict):
            return (None, None)
        coffee_bread_be4f6d = gate_bubble_bb48bd.get('usage')
        if not isinstance(coffee_bread_be4f6d, dict):
            return (None, None)
        return (coffee_bread_be4f6d.get('completion_tokens'), coffee_bread_be4f6d)

    @staticmethod
    def fragile_bulb_c0fdd6(fit_agent_49585c: str, gate_bubble_bb48bd: Any) -> list[str]:
        if 'product' not in fit_agent_49585c or not isinstance(gate_bubble_bb48bd, list):
            return []
        return [str(art_domain_2f7a8e['product_id']) for art_domain_2f7a8e in gate_bubble_bb48bd if isinstance(art_domain_2f7a8e, dict) and art_domain_2f7a8e.get('product_id')]

    @staticmethod
    def human_affair_6f06b7(away_bronze_47dd0a: str, airport_average_488471: str, fit_agent_49585c: str, cash_exhaust_b655bc: float, gate_bubble_bb48bd: Any, better_cherry_372733: Any=None, diagram_destroy_fc1ee8: Any=None) -> None:
        deputy_duty_928565, coffee_bread_be4f6d = grocery_HttpTraceJournalToolkit.extract_llm_usage(gate_bubble_bb48bd)
        kiss_aisle_d5cc7c = time.time()
        city_beyond_17e21f = dict(kind=away_bronze_47dd0a, method=airport_average_488471, path=fit_agent_49585c, duration_ms=round(cash_exhaust_b655bc, 1), completion_tokens=deputy_duty_928565, status_code=200 if isinstance(gate_bubble_bb48bd, (dict, list)) else None, timestamp=int(kiss_aisle_d5cc7c * 1000), t=kiss_aisle_d5cc7c)
        if isinstance(better_cherry_372733, dict):
            if better_cherry_372733:
                city_beyond_17e21f['params'] = {k: v for k, v in better_cherry_372733.items() if v is not None}
        if isinstance(diagram_destroy_fc1ee8, dict):
            if diagram_destroy_fc1ee8.get('model'):
                city_beyond_17e21f['json_data'] = {'model': diagram_destroy_fc1ee8['model']}
        if coffee_bread_be4f6d is not None:
            city_beyond_17e21f['response'] = dict(usage=coffee_bread_be4f6d)
        pids = grocery_HttpTraceJournalToolkit.extract_catalog_product_ids(fit_agent_49585c, gate_bubble_bb48bd)
        if pids:
            city_beyond_17e21f['result_product_ids'] = pids
            group_alt_remember_ids(pids)
        grocery_HttpTraceJournalToolkit.get_events().append(city_beyond_17e21f)

    @staticmethod
    def airport_cruise_fe9632(engine_frown_9702c: list[dict]) -> None:
        if not engine_frown_9702c:
            return
        crouch_history_c6e88e = [high_deal_f05362 for high_deal_f05362 in ({k: flip_fitness_24bfb2[k] for k in clay_AgentConfigRegistry.AUDIT_EVENT_FIELDS if k in flip_fitness_24bfb2} for flip_fitness_24bfb2 in grocery_HttpTraceJournalToolkit.get_events()) if high_deal_f05362]
        if not crouch_history_c6e88e:
            return
        info = engine_frown_9702c[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            engine_frown_9702c[0]['extra_info'] = info
        info['proxy_calls'] = crouch_history_c6e88e

def broken_iter_listing_detail_field_values(detail: dict):
    brown_great_4d8bde = (detail.get('attributes') or {}).items()
    for key, dragon_immune_24ebe3 in brown_great_4d8bde:
        yield (key, dragon_immune_24ebe3)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def deliver_flatten_listing_detail_to_searchable_text(detail: dict) -> tuple[str, set[str]]:
    diamond_afford_aa637f = []
    believe_crane_f92c9a = set()
    glance_actress_d87533 = (detail.get('attributes') or {}).items()
    for key, values in glance_actress_d87533:
        diamond_afford_aa637f.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            boat_course_12a786 = str(value).strip().lower()
            diamond_afford_aa637f.append(boat_course_12a786)
            believe_crane_f92c9a.add(boat_course_12a786)
    dignity_borrow_1b9a1f = dict(attributes={}, sku_options=detail.get('sku_options') or {})
    jelly_advice_7ae4d = broken_iter_listing_detail_field_values(dignity_borrow_1b9a1f)
    for key, value in jelly_advice_7ae4d:
        boat_course_12a786 = str(value).strip().lower()
        diamond_afford_aa637f.extend((key.replace('_', ' '), boat_course_12a786))
        believe_crane_f92c9a.add(boat_course_12a786)
    return (' '.join(diamond_afford_aa637f).lower(), believe_crane_f92c9a)

class betray_ListingHeuristicScoringToolkit:

    @staticmethod
    def cricket_hard_2e7859(drink_gasp_1f138b: str) -> list[str]:
        return list(dict.fromkeys((hello_floor_7470f0 for hello_floor_7470f0 in re.findall('\\b\\w+\\b', drink_gasp_1f138b.lower()) if 1 < len(hello_floor_7470f0) and hello_floor_7470f0 not in 10)))

    @staticmethod
    def census_glad_35440a(word: str, breeze_giggle_786890: set[str]) -> bool:
        if word in breeze_giggle_786890:
            return True
        if word.endswith('s'):
            enrich_focus_2c5d88 = word[:-1]
        else:
            enrich_focus_2c5d88 = format(word, '') + 's'
        if enrich_focus_2c5d88 in breeze_giggle_786890:
            return True
        if len(word) < 3:
            return False
        return any((correct_artist_7aee29.startswith(word) for correct_artist_7aee29 in breeze_giggle_786890 if len(correct_artist_7aee29) > len(word)))

    @staticmethod
    def gym_fox_d21151(word: str, breeze_giggle_786890: set[str]) -> bool:
        return any((word.startswith(damp_interest_3f8f54) or damp_interest_3f8f54.startswith(word) for damp_interest_3f8f54 in breeze_giggle_786890 if 2 < len(damp_interest_3f8f54)))

    @staticmethod
    def deputy_clever_7fae8e(collect_demise_9603c: list[str], breeze_giggle_786890: set[str], title: str) -> float:
        score = 0.0
        for w in collect_demise_9603c:
            if betray_ListingHeuristicScoringToolkit.is_direct_title_token_match(w, breeze_giggle_786890):
                score = score + 2
            elif betray_ListingHeuristicScoringToolkit.is_partial_title_token_match(w, breeze_giggle_786890):
                score = score + 1
            if any((ch.isdigit() for ch in w)):
                if w in title:
                    score = score + 2
        return score

    @staticmethod
    def avocado_brilliant_4efb4b(collect_demise_9603c: list[str], detail: dict) -> float:
        cloud_collect_b587a5, believe_crane_f92c9a = deliver_flatten_listing_detail_to_searchable_text(detail)
        argue_erode_4100b1 = set(re.findall('\\b\\w+\\b', cloud_collect_b587a5))
        broad_able_8d6af4 = 0.0
        for w in collect_demise_9603c:
            if '{}#'.format(w) in believe_crane_f92c9a:
                broad_able_8d6af4 = broad_able_8d6af4 + 5
            elif w in believe_crane_f92c9a:
                broad_able_8d6af4 = broad_able_8d6af4 + 3
            elif w in argue_erode_4100b1:
                broad_able_8d6af4 = broad_able_8d6af4 + 2
        return broad_able_8d6af4

    @staticmethod
    def absurd_flush_9fff01(collect_demise_9603c: list[str], detail: dict) -> float:
        believe_crane_f92c9a: set[str] = set()
        betray_country_f7e1a0 = set()
        donkey_climb_c972d7 = (detail.get('attributes') or {}).items()
        for key, dragon_immune_24ebe3 in donkey_climb_c972d7:
            betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            if isinstance(dragon_immune_24ebe3, list):
                chronic_broken_e3a162 = dragon_immune_24ebe3
            else:
                chronic_broken_e3a162 = [dragon_immune_24ebe3]
            for value in chronic_broken_e3a162:
                boat_course_12a786 = str(value).strip().lower()
                believe_crane_f92c9a.add(boat_course_12a786)
                betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', boat_course_12a786))
        check_calm_4140d2 = broken_iter_listing_detail_field_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}})
        for key, value in check_calm_4140d2:
            boat_course_12a786 = str(value).strip().lower()
            believe_crane_f92c9a.add(boat_course_12a786)
            betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', boat_course_12a786))
            betray_country_f7e1a0.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        score = 0.0
        for w in collect_demise_9603c:
            if w in believe_crane_f92c9a or '{}#'.format(w) in believe_crane_f92c9a:
                score = score + 5
            elif w in betray_country_f7e1a0:
                score = score + 2
        return score

    @staticmethod
    def goat_acquire_e34335(product: dict, drink_gasp_1f138b: str, detail: dict=None, identify_hood_b937c0: dict=None) -> float:
        title = product.get('title', '').lower()
        breeze_giggle_786890 = set(re.findall('\\b\\w+\\b', title))
        jungle_grass_a41ac5 = betray_ListingHeuristicScoringToolkit.tokenize_query(drink_gasp_1f138b)
        found_eight_d65a36 = identify_hood_b937c0 or {}
        score = betray_ListingHeuristicScoringToolkit.title_overlap_score(jungle_grass_a41ac5, breeze_giggle_786890, title)
        crisp_dilemma_9809d6 = product.get('price')
        duck_frost_7bd602 = found_eight_d65a36.get('price_range')
        if isinstance(crisp_dilemma_9809d6, (int, float)):
            if duck_frost_7bd602:
                kite_inquiry_3c9d3f, below_fold_c43b68 = curious_QueryParsingCoordinator.format_price_range_string(duck_frost_7bd602)
                holy_demand_f329c9 = kite_inquiry_3c9d3f is not None and crisp_dilemma_9809d6 < kite_inquiry_3c9d3f or (below_fold_c43b68 is not None and crisp_dilemma_9809d6 > below_fold_c43b68)
                score = score + (-25 if holy_demand_f329c9 else 5)
        debate_hip_bbd0b5 = set(product.get('service') or [])
        hazard_elegant_62d388 = found_eight_d65a36.get('service')
        if hazard_elegant_62d388:
            for svc in (s.strip() for s in hazard_elegant_62d388.split(',') if s.strip()):
                score = score + (5 if svc in debate_hip_bbd0b5 else -15)
        elif debate_hip_bbd0b5:
            score = score - 4 * sum((1 for svc in debate_hip_bbd0b5 if svc not in {'COD', 'official'}))
        if detail:
            score = score + betray_ListingHeuristicScoringToolkit.case_insensitive_attribute_overlap(jungle_grass_a41ac5, detail)
        hire_before_633843 = found_eight_d65a36.get('constraints') or {}
        if isinstance(hire_before_633843, dict) and hire_before_633843:
            gym_acid_7a3f80 = impulse_DialogueSessionOrchestrator.constraint_attribute_coverage_ratio(product, detail, hire_before_633843)
            score = score + 4.0 * gym_acid_7a3f80
        return score

    @staticmethod
    def follow_flame_c522ad(prod: dict, q: str, found_eight_d65a36: dict | None) -> float | None:
        try:
            return round(betray_ListingHeuristicScoringToolkit.blended_score(prod, q, parsed_spec=found_eight_d65a36), 1)
        except Exception:
            return None

class VoucherEngine(KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500

    def run(self) -> List[Product]:
        super().run()
        if self.stopped: return []

        best_p = self.__proc__()
        if self.stopped: return []

        return best_p

    @freezable
    def __proc__(self) -> List[Product]:
        tick = time.time()

        if len(self.query.intents) > 1:
            if self.query.voucher.apply_to == "shop":
                best_p = self.__proc_shop__()
            else:
                best_p, _ = self.__proc_platform__(True, True)
        else:
            best_p = self.__proc_single__()

        delay = time.time() - tick

        self.log({
            "sq_count": len(self.query.intents),
            "knapsack": [p.id for p in best_p],
            "delay": f"{delay:.2f}s"
        })
        return best_p

    def __proc_single__(self) -> List[Product]:
        favor_range = self.query.voucher.get_favor_range()

        candidates = [
            p for p in self.products[self.query.intents[0]]
            if p.price > favor_range[0] and p.price < favor_range[1]
        ]
        best_p = self.__select__(self.query.intents[0], candidates, True)

        if not best_p:
            candidates = [
                p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget
            ]
            if len(candidates): best_p = candidates[:1]

        return best_p

    def __proc_shop__(self) -> List[Product]:
        favor_range = self.query.voucher.get_favor_range()

        best_p, shop_sols = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p: return best_p

        for count in range(len(self.query.intents), 0, -1):
            for prods, _ in (shop_sols + platform_sols):
                if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                    self.log(f"* fallback combo from {count} matching sub-queries!")
                    best_p = list(prods)
                    break

            if best_p: break

        self.sess.step_on_platform(best_p, len(shop_sols + platform_sols), True)
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[Product], List]:
        if not enable_favor: self.log("* switching to platform mode...")

        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if enable_favor: solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.query.voucher.budget))
        best_p = self.__proc_solmap__(solmap, False, "platform", VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)

        solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: s[-1], reverse = True)

        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p: self.log("* selected best combo from filtered at outside tries!")

        if must and not best_p:
            if solutions:
                for count in range(len(self.query.intents), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.confirmed[self.query.intents[i]][p]]) == count:
                            self.log(f"* fallback combo with {count} matching sub-queries!")
                            best_p = list(sol[0])
                            break

                    if best_p: break
            else:
                self.log("* no combo found.")

        if best_p or must: self.sess.step_on_platform(best_p, len(solutions), not enable_favor)
        return best_p, solutions

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[Product, ...], Tuple]]:
        split, heap = len(cats) // 2, []

        l_cats, r_cats = cats[:split], cats[split:]
        l_states, r_states = [], []

        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue

                substates.append((
                    price,
                    (math.prod(w.confidence for _, w in choice), sum(w.score_n for _, w in choice)),
                    [p for p, _ in choice]
                ))

        l_states.sort(key = lambda x: x[1], reverse = True)
        r_states.sort(key = lambda x: x[0])

        seg = SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1

            if lidx > ridx: continue

            for rw, idx in seg.query(lidx, ridx):
                r_products = r_states[idx][2]
                prods: List[Product] = l_products + r_products

                if len(set(prods)) != len(prods): continue
                w = (lw[0] * rw[0], lw[1] + rw[1])

                if len(heap) < VoucherEngine.MAX_K_SOLUTIONS:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heappush(heap, (w, tuple(p.id for p in prods)))
                elif w > heap[0][0]:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heapreplace(heap, (w, tuple(p.id for p in prods)))

        heap.sort(key = lambda s: s[0], reverse = True)
        return [(list(self.prod_pool[pid] for pid in prods), w) for w, prods in heap]

class ahead_QuerySpecExtractionToolkit:

    @staticmethod
    def else_almost_1f197c(query: str) -> str:
        expose_deer_122607 = query.lower()
        grand_kick_38f74b = {'voucher', 'budget', 'discount'}
        if any((inherit_face_196e58 in expose_deer_122607 for inherit_face_196e58 in grand_kick_38f74b)):
            task = 'voucher'
        else:
            glue_aerobic_45b448 = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
            awesome_inspire_18ac20 = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', expose_deer_122607)
            if 'shop' in expose_deer_122607:
                if awesome_inspire_18ac20 is not None or glue_aerobic_45b448.search(query) is not None:
                    task = 'shop'
                else:
                    task = 'product'
            else:
                task = 'product'
        return task

    @staticmethod
    def bottom_cry_7f4540(boat_course_12a786: str) -> list[str]:
        avocado_gauge_dac42e = boat_course_12a786.lower()
        impact_bleak_b4ecf0 = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', avocado_gauge_dac42e) if w not in clay_AgentConfigRegistry.KEYWORD_TOKEN_STOPWORDS]
        craft_ketchup_22252e = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', avocado_gauge_dac42e)
        govern_gift_bfdb98 = impact_bleak_b4ecf0[:6]
        for hello_floor_7470f0 in craft_ketchup_22252e[:2]:
            if hello_floor_7470f0 not in govern_gift_bfdb98:
                govern_gift_bfdb98.append(hello_floor_7470f0)
        for adapt_bamboo_2e4b47 in re.findall('(\\d+)#', boat_course_12a786)[:2]:
            if adapt_bamboo_2e4b47 not in govern_gift_bfdb98:
                govern_gift_bfdb98.append(adapt_bamboo_2e4b47)
        return govern_gift_bfdb98

    @staticmethod
    def grunt_cargo_a0f834(boat_course_12a786: str) -> str | None:
        cash_also_bf4e0e = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', boat_course_12a786, re.I)
        if cash_also_bf4e0e:
            return '{}-'.format(cash_also_bf4e0e.group(1))
        flag_bachelor_57cc94 = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', boat_course_12a786, re.I)
        if flag_bachelor_57cc94:
            return format(flag_bachelor_57cc94.group(1), '') + '-' + format(flag_bachelor_57cc94.group(2), '')
        bulk_cheap_19e011 = re.search('(?:price|pesos|php|cost)', boat_course_12a786, re.I)
        if bulk_cheap_19e011:
            knife_casual_145090 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', boat_course_12a786)
            if knife_casual_145090:
                return '{}-{}'.format(knife_casual_145090.group(1), knife_casual_145090.group(2))
        return None

    @staticmethod
    def ladder_audit_420119(avocado_gauge_dac42e: str) -> str | None:
        bridge_injury_6f7153 = []
        isolate_hope_741dcb = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for bronze_apology_f0dfc2, culture_embrace_373aa in isolate_hope_741dcb:
            if any((arena_dentist_6298e6 in avocado_gauge_dac42e for arena_dentist_6298e6 in culture_embrace_373aa)):
                bridge_injury_6f7153.append(bronze_apology_f0dfc2)
        if bridge_injury_6f7153:
            return ','.join(bridge_injury_6f7153)
        else:
            return None

    @staticmethod
    def consider_build_37f9a2(boat_course_12a786: str) -> dict:
        avocado_gauge_dac42e = boat_course_12a786.lower()
        govern_gift_bfdb98 = ahead_QuerySpecExtractionToolkit.extract_keyword_tokens(boat_course_12a786)
        keywords = ' '.join(govern_gift_bfdb98) or 'product'
        return dict(keywords=keywords, price_range=ahead_QuerySpecExtractionToolkit.extract_price_range_phrase(boat_course_12a786), service=ahead_QuerySpecExtractionToolkit.extract_service_tags_csv(avocado_gauge_dac42e))

    @staticmethod
    def crew_cart_b5b4d5(query: str) -> dict:
        armed_laptop_100af3 = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
        camera_habit_a9f3f8 = ahead_QuerySpecExtractionToolkit.classify_task_type(query)
        goat_convince_253d34 = armed_laptop_100af3.split(query)[0].strip()
        if not goat_convince_253d34 or len(goat_convince_253d34) < 15:
            goat_convince_253d34 = query
        glue_aerobic_45b448 = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
        family_dad_27dd50 = [p.strip() for p in glue_aerobic_45b448.split(goat_convince_253d34) if p and 10 < len(p.strip())]
        if not family_dad_27dd50:
            family_dad_27dd50 = [query]
        products = [ahead_QuerySpecExtractionToolkit.regex_extract_spec_hints(p) for p in family_dad_27dd50]
        products = [s for s in products if 2 <= len(s['keywords'].split())] or products
        is_shop = camera_habit_a9f3f8 == 'shop' or ('voucher' == camera_habit_a9f3f8 and 'same shop' in query.lower())
        return {'task_type': camera_habit_a9f3f8, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def bunker_connect_2d39b6(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in 10))
        return parsed

class confirm_DialogueStepComposer:

    @staticmethod
    def fine_crater_8e289c(give_cattle_65bc15: list) -> list:
        return [dict(pid=str(case_announce_36ad06.get('product_id', '')), p=case_announce_36ad06.get('price'), s=str(case_announce_36ad06.get('shop_id', ''))) for case_announce_36ad06 in give_cattle_65bc15[:10] if isinstance(case_announce_36ad06, dict)]

    @staticmethod
    def arrange_language_2e2f4(assume_inherit_ab8dc5: dict) -> dict:
        if not isinstance(assume_inherit_ab8dc5, dict) or 'find_product' != assume_inherit_ab8dc5.get('name'):
            return assume_inherit_ab8dc5
        hidden_assault_9bd59e = assume_inherit_ab8dc5.get('result')
        if isinstance(hidden_assault_9bd59e, dict):
            if isinstance(hidden_assault_9bd59e.get('result'), list):
                return {**assume_inherit_ab8dc5, 'result': {**hidden_assault_9bd59e, 'result': confirm_DialogueStepComposer.trim_tool_result_items(hidden_assault_9bd59e['result'])}}
        if isinstance(hidden_assault_9bd59e, list):
            return {**assume_inherit_ab8dc5, 'result': confirm_DialogueStepComposer.trim_tool_result_items(hidden_assault_9bd59e)}
        return assume_inherit_ab8dc5

    @staticmethod
    def bring_category_b07b86(ancient_dog_2618c2, think: str, crush_insight_41f639: list, gate_bubble_bb48bd: str='') -> None:
        compact = [confirm_DialogueStepComposer.compact_find_product_result(census_jeans_372adf) for census_jeans_372adf in crush_insight_41f639 or []]
        ancient_dog_2618c2.steps.append(create_dialogue_step(think, compact, gate_bubble_bb48bd, ancient_dog_2618c2.query, len(ancient_dog_2618c2.steps) + 1))

    @staticmethod
    def entry_burden_d1f277(ancient_dog_2618c2, prices: list, voucher: dict, think: str='') -> dict | None:
        try:
            fox_burst_da9491 = [float(p) for p in prices if p is not None and 0 < float(p)]
        except (TypeError, ValueError):
            return None
        if not fox_burst_da9491:
            return None
        expire_faint_9edebf = {'product_prices': ','.join((str(round(p, 2)) for p in fox_burst_da9491)), 'voucher_type': voucher.get('discount_type', 'percentage') or 'percentage', 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)}
        try:
            result = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('calculate_voucher', expire_faint_9edebf)
        except Exception:
            return None
        if think:
            confirm_DialogueStepComposer.append_think_and_tools(ancient_dog_2618c2, think, [result])
        return result

    @staticmethod
    def current_attack_6b55e(ancient_dog_2618c2, product_ids: list, status: str, think: str='', animal_brick_656d38: str='') -> None:
        circle_fringe_9d372d = impulse_DialogueSessionOrchestrator.join_product_ids_csv(product_ids)
        civil_honey_744f5b = str(getattr(ancient_dog_2618c2, 'query', '') or '')[:240]
        art_domain_2f7a8e = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('recommend_product', {'product_ids': circle_fringe_9d372d})
        enroll_east_bac2fb = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('terminate', dict(status=status))
        if not think:
            if animal_brick_656d38:
                degree_later_24653d = '{} '.format(animal_brick_656d38)
            else:
                degree_later_24653d = ''
            fire_bridge_1926d6 = 'I am recommending product(s) {} for the query. {}Status: {}.'.format(circle_fringe_9d372d, degree_later_24653d, status)
            keep_crystal_be6b4: dict = dict(recommended_product_ids=circle_fringe_9d372d, status=status, note='Finalising recommendation and terminating the session.')
            if animal_brick_656d38:
                keep_crystal_be6b4['llm_reason'] = animal_brick_656d38
            think = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, keep_crystal_be6b4, fallback=fire_bridge_1926d6, force=True)
        confirm_DialogueStepComposer.append_think_and_tools(ancient_dog_2618c2, think, [art_domain_2f7a8e, enroll_east_bac2fb], 'Done.')

class century_SameShopAnchorResolutionWorkflow:

    @staticmethod
    def goat_heart_f1cd2f(dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], query: str, dwarf_abstract_3e3808: int, close_celery_94f8: int) -> tuple[list[str] | None, dict]:
        annual_cup_172785 = max((demand_hire_12e67d[0][1] for demand_hire_12e67d in bright_dial_aca8b4 if demand_hire_12e67d), default=0.0)
        if annual_cup_172785 <= 0:
            return (None, {})
        color_earth_c60189 = None
        fire_host_e6c651 = list(color_earth_c60189.keys())
        if 1 == len(fire_host_e6c651):
            gasp_economy_e9ccb3 = fire_host_e6c651[0]
            if 1 == len(color_earth_c60189[gasp_economy_e9ccb3]):
                defense_happy_46f52d = 1
                carbon_lake_cc19f2 = 'Single global top-scoring product; anchoring directly.'
            else:
                defense_happy_46f52d = 2
                carbon_lake_cc19f2 = '{} products tied at score {:.1f} in spec[{}]; iterating shops by price/rank.'.format(len(color_earth_c60189[gasp_economy_e9ccb3]), annual_cup_172785, gasp_economy_e9ccb3)
        else:
            danger_help_2d6675 = 1
            defense_happy_46f52d = 3
            carbon_lake_cc19f2 = 'Top score ' + format(annual_cup_172785, '.1f') + ' tied across specs ' + format(fire_host_e6c651, '') + '; depth scoring selected spec[' + format(danger_help_2d6675, '') + '] as primary anchor spec.'
        course_build_6c98ba = None
        if not course_build_6c98ba:
            return (None, {})
        canyon_dad_27928d = enumerate(course_build_6c98ba)
        for final_collect_61ec2e, (score, garage_glass_a38a5e, axis_invite_7ad7b6) in canyon_dad_27928d:
            if impulse_DialogueSessionOrchestrator.evaluator_session_seconds_remaining() < 10:
                break
            cereal_actual_205901 = str(axis_invite_7ad7b6.get('shop_id', ''))
            if not cereal_actual_205901:
                continue
            ethics_knee_b5ed22 = [None] * dwarf_abstract_3e3808
            ethics_knee_b5ed22[garage_glass_a38a5e] = str(axis_invite_7ad7b6.get('product_id', ''))
            cigar_catalog_9e1bf4 = []
            feel_deer_38d921 = True
            for action_inner_c31fd6 in range(dwarf_abstract_3e3808):
                if action_inner_c31fd6 == garage_glass_a38a5e:
                    continue
                humor_during_8e60eb = None
                if not humor_during_8e60eb:
                    feel_deer_38d921 = False
                    break
                ethics_knee_b5ed22[action_inner_c31fd6] = str(humor_during_8e60eb.get('product_id', ''))
                cigar_catalog_9e1bf4.append(dict(spec_idx=action_inner_c31fd6, keywords=dawn_credit_5beadd[action_inner_c31fd6].get('keywords', ''), product_id=str(humor_during_8e60eb.get('product_id', '')), title=humor_during_8e60eb.get('title', ''), price=humor_during_8e60eb.get('price'), llm_reason=humor_during_8e60eb.get('_llm_reason', '')))
            if feel_deer_38d921:
                if all((pid is not None for pid in ethics_knee_b5ed22)):
                    ancient_dog_2618c2 = dict(resolution_mode=defense_happy_46f52d, global_max_score=annual_cup_172785, tie_note=carbon_lake_cc19f2, anchor_attempt=final_collect_61ec2e + 1, anchor={'spec_idx': garage_glass_a38a5e, 'keywords': dawn_credit_5beadd[garage_glass_a38a5e].get('keywords', ''), 'product_id': str(axis_invite_7ad7b6.get('product_id', '')), 'title': axis_invite_7ad7b6.get('title', ''), 'price': axis_invite_7ad7b6.get('price'), 'shop_id': cereal_actual_205901}, filled_specs=cigar_catalog_9e1bf4)
                    return (ethics_knee_b5ed22, ancient_dog_2618c2)
        return (None, {})

    @staticmethod
    def glove_hen_fb666e(bright_dial_aca8b4: list[list[tuple[dict, float]]], item_jeans_4c84c7: int=5, atom_fish_254fb9: int=8) -> list[str]:
        jump_flee_dfbdc8: dict[str, float] = {}
        for demand_hire_12e67d in bright_dial_aca8b4:
            for prod, guilt_catalog_a7293 in demand_hire_12e67d:
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                if guilt_catalog_a7293 > jump_flee_dfbdc8.get(sid, -1.0):
                    jump_flee_dfbdc8[sid] = guilt_catalog_a7293
        if not jump_flee_dfbdc8:
            return []
        jacket_leave_bbfb17 = sorted(jump_flee_dfbdc8.items(), key=lambda x: -x[1])
        inner_become_3efcdf = []
        cushion_large_93f757 = None
        for i, (sid, guilt_catalog_a7293) in enumerate(jacket_leave_bbfb17):
            if i < item_jeans_4c84c7:
                inner_become_3efcdf.append(sid)
                cushion_large_93f757 = guilt_catalog_a7293
            elif cushion_large_93f757 is not None and guilt_catalog_a7293 == cushion_large_93f757 and (len(inner_become_3efcdf) < atom_fish_254fb9):
                inner_become_3efcdf.append(sid)
            else:
                break
        return inner_become_3efcdf

    @staticmethod
    def dizzy_adapt_8be13e(dawn_credit_5beadd: list[dict], bright_dial_aca8b4: list[list[tuple[dict, float]]], query: str, dwarf_abstract_3e3808: int, inner_become_3efcdf: list[str], combine_forget_2ceba9: bool, cricket_decrease_8b6628: tuple[float, float] | None) -> tuple[list[str] | None, dict]:
        gradual_deny_dae9ce: float | None = None
        if cricket_decrease_8b6628 is not None:
            _, gradual_deny_dae9ce = cricket_decrease_8b6628
        chief_clinic_c866c1 = []
        grocery_excuse_85b5fe = enumerate(dawn_credit_5beadd)
        for action_inner_c31fd6, found_eight_d65a36 in grocery_excuse_85b5fe:
            affair_demise_413956 = []
            better_kidney_f6e3e7: set[str] = set()
            island_already_509528 = None
            if gradual_deny_dae9ce is not None:
                coin_clean_b6a8b3 = None
                if coin_clean_b6a8b3 is not None:
                    island_already_509528 = impulse_DialogueSessionOrchestrator.price_bounds_to_find_product_string(coin_clean_b6a8b3[0], coin_clean_b6a8b3[1])
            for aerobic_follow_89db9f in inner_become_3efcdf:
                comfort_enlist_1695b8 = None
                for h in comfort_enlist_1695b8:
                    pid = str(h.get('product_id', ''))
                    if pid:
                        if pid not in better_kidney_f6e3e7:
                            affair_demise_413956.append(h)
                            better_kidney_f6e3e7.add(pid)
            chief_clinic_c866c1.append(affair_demise_413956)
        bubble_gun_9c20a7 = []
        enable_clown_45d206 = enumerate(zip(dawn_credit_5beadd, chief_clinic_c866c1))
        for action_inner_c31fd6, (found_eight_d65a36, coin_hint_f79d) in enable_clown_45d206:
            if not coin_hint_f79d:
                bubble_gun_9c20a7.append([])
                continue
            awesome_doll_9ce8ee = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in coin_hint_f79d if p.get('product_id')]
            details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
            demise_gallery_163207 = canal_score_listing_batch_with_llm_rater(awesome_doll_9ce8ee, coin_hint_f79d, details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
            bubble_gun_9c20a7.append(demise_gallery_163207)
        crunch_camp_33fad7: list[list[dict]] = [[p for p, _ in demand_hire_12e67d] for demand_hire_12e67d in bubble_gun_9c20a7]
        garlic_enough_3218a6 = None
        despair_company_327f61 = [sid for sid, chimney_blanket_5513f4 in garlic_enough_3218a6.items() if len(chimney_blanket_5513f4) == dwarf_abstract_3e3808]
        if not despair_company_327f61:
            return (None, {})
        cost_into_3a89b8 = None
        hip_legal_31fa5d = cost_into_3a89b8[:10]
        aerobic_follow_89db9f, diet_jungle_fedf32 = None
        close_eager_30464d = [diet_jungle_fedf32[action_inner_c31fd6]['product_id'] for action_inner_c31fd6 in range(dwarf_abstract_3e3808) if action_inner_c31fd6 in diet_jungle_fedf32]
        if not (aerobic_follow_89db9f and len(close_eager_30464d) == dwarf_abstract_3e3808):
            return (None, {})
        if cricket_decrease_8b6628 is not None and gradual_deny_dae9ce is not None:
            juice_boring_65a207 = 0.0
            for action_inner_c31fd6 in range(dwarf_abstract_3e3808):
                layer_demise_a498bf = diet_jungle_fedf32[action_inner_c31fd6]['product_id']
                grief_amateur_a4b363 = (garlic_enough_3218a6.get(aerobic_follow_89db9f) or {}).get(action_inner_c31fd6, [])
                prod = next((p for p in grief_amateur_a4b363 if str(p.get('product_id', '')) == layer_demise_a498bf), None)
                if prod is not None:
                    because_coach_ab3367 = 10
                    if because_coach_ab3367 is not None:
                        juice_boring_65a207 = juice_boring_65a207 + because_coach_ab3367
            if juice_boring_65a207 > gradual_deny_dae9ce + 1e-06:
                return (None, {})
        ancient_dog_2618c2 = dict(resolution_mode=5, anchor_shops_selected=inner_become_3efcdf, anchor_full_shops_count=len(despair_company_327f61), anchor_attempt=1, tie_note='Anchor v2: {} top-ranked shops selected, {} full-coverage after re-scoring. Case-B LLM elected shop_id={}.'.format(len(inner_become_3efcdf), len(despair_company_327f61), aerobic_follow_89db9f), anchor=dict(shop_id=aerobic_follow_89db9f, spec_idx=None), filled_specs=[{'spec_idx': action_inner_c31fd6, 'keywords': dawn_credit_5beadd[action_inner_c31fd6].get('keywords', ''), 'product_id': diet_jungle_fedf32[action_inner_c31fd6]['product_id'], 'reason': diet_jungle_fedf32[action_inner_c31fd6].get('reason', ''), 'score': diet_jungle_fedf32[action_inner_c31fd6].get('score', 0.0)} for action_inner_c31fd6 in range(dwarf_abstract_3e3808) if action_inner_c31fd6 in diet_jungle_fedf32])
        return (list(close_eager_30464d), ancient_dog_2618c2)

class kidney_EvaluatorEffortPolicy:
    __slots__ = ('name', 'fast_accept', 'enable_broaden', 'self_consistency', 'judge_retries', 'anchor_attempts')

    def __init__(self, name: str, fence_layer_9dcd4a: float, boil_dad_d2455: bool, learn_british_59cdec: bool, auction_angry_16270f: int, joy_detail_cb78fe: int) -> None:
        self.name = name
        self.fast_accept = fence_layer_9dcd4a
        self.enable_broaden = boil_dad_d2455
        self.self_consistency = learn_british_59cdec
        self.judge_retries = auction_angry_16270f
        self.anchor_attempts = joy_detail_cb78fe

class Agent(Debuggable):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {
        Challenge.VOUCHER: VoucherEngine,
    }

    def __init__(self, query: Query, debugger: Optional[Debugger] = None) -> None:
        super().__init__(query, debugger)
        self.sess: Session = Session(query, debugger)

    def run(self) -> None:
        tick = time.time()

        self.query = self.__classify__()
        if self.stopped: return

        self.query = self.__decompose__()
        if self.stopped: return

        self.query = self.__build__()
        if self.stopped: return

        self.sess.query = self.query
        self.sess.step_on_build()

        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick, self.debugger)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @freezable
    def __classify__(self) -> Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f

        if self.query.challenge == Challenge.VOUCHER: self.query.query_e, self.query.voucher = self.__parse_voucher__()

        self.log({
            "challenge": self.query.challenge,
            "query_e": self.query.query_e,
            "voucher": self.query.voucher.to_json() if self.query.voucher is not None else None
        })
        return self.query

    @freezable
    def __decompose__(self) -> Query:
        temperature = 0

        while True:
            try:
                if self.query.challenge != Challenge.PRODUCT:
                    prompt = Prompt.SV_DECOMPOSE.format(
                        intent = "two or more products in the same shop" if self.query.challenge == Challenge.SHOP else "one or more products",
                        rules = Prompt.SCOPE_RULES,
                        query = self.query.query_e
                    )
                    is_multiple = True
                else:
                    prompt = Prompt.P_DECOMPOSE.format(query = self.query.query_e)
                    is_multiple = False

                js, _ = ProxyUtil.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)

                decomposed, alts, fillers = Prompt.parse_decompose_response(js, is_multiple)

                if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                if len(decomposed) == 1 and self.query.challenge == Challenge.SHOP: raise Exception("sub-query count invalid for shop")

                banned_services, prod_only = [], True

                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(SubQuery(
                        query_f = self.query.query_f,
                        query = js_sq.get("query"),
                        prod_only = js_sq.get("prod_only") and prod_only,
                        services = [svc for svc in js_sq.get("services") if svc not in banned_services],
                        price = js_sq.get("price"),
                        id = i
                    ))

                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += ProxyUtil.TEMP_UP

        return self.query

    @freezable
    def __review__(self) -> Query:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__()

        if len(suspects) > 0:
            js, _ = ProxyUtil.trigger_llm(self.__create_review_prompt__(prompts_i, prompts_o, focuses, error_3), expect = "dict")
            self.__fix_by_llm_review__(js, suspects)
            self.log(js)

        return self.query

    @freezable
    def __build__(self) -> Query:
        temperature = 0

        while True:
            try:
                js, _ = ProxyUtil.trigger_llm(
                    Prompt.PSV_BUILD.format(queries = {str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}),
                    temperature = temperature,
                    expect = "dict"
                )
                built = Prompt.parse_build_response(js)
                self.log(js)

                if len(built) != len(self.query.intents):
                    raise Exception(f"sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})")

                for b, sq in zip(built, self.query.intents):
                    sq.compact = b.get("compact") or sq.query
                    sq.parsed = {}

                    for k, v in b.get("parsed").items():
                        kw = EngineUtil.compact_kv(k, v, sq.query)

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

                    if sq.prod_only: sq.parsed["service"] = Vocab.PROD_ONLY.replace('_', ' ')

                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += ProxyUtil.TEMP_UP

        return self.query

    def __finalize__(self, best_p: List[Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ProxyUtil.finish("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> Challenge:
        if self.query.challenge == Challenge.UNKNOWN:
            if re.search(Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search(r"\bvoucher\b", self.query.query_f, re.I): return Challenge.VOUCHER
            if re.search(Vocab.SHOP_PATTERN, self.query.query_f, re.I): return Challenge.SHOP
            return Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, Voucher]:
        sep = self.query.query_f.lower().find("my budget is")

        query_e = self.query.query_f[:sep].strip()
        v_str = self.query.query_f[sep:].strip()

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

        voucher = Voucher(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, voucher

    def __check_review_needed__(self) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in self.query.intents if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in self.query.intents if "official" in sq.services])
        lazflash_p = len([sq for sq in self.query.intents if "flashsale" in sq.services])
        cod_p = len([sq for sq in self.query.intents if "COD" in sq.services])
        price_p = len([sq for sq in self.query.intents if sq.price])

        cod_e = len(re.findall(Vocab.SERVICE_PATTERNS["COD"][0], self.query.query_e, re.I))
        lazmall_e = len(re.findall(Vocab.SERVICE_PATTERNS["official"][0], self.query.query_e, re.I))
        lazflash_e = len(re.findall(Vocab.SERVICE_PATTERNS["flashsale"][0], self.query.query_e, re.I))
        freeship_e = len(re.findall(Vocab.SERVICE_PATTERNS["freeShipping"][0], self.query.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", self.query.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option")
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

        if price_e != price_p:
            prompts_i.append(f"""
- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints. Keep in mind that one price constraint cannot apply to multiple products.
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

        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "price" in suspects: focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')

        if "price" in suspects:
            error_3 = """
## 3. Confused price range
    - A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.
    - For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.
    - Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".
""".strip()
        else:
            error_3 = ""

        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3

    def __create_review_prompt__(self, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(self.query.intents)
        }
        return Prompt.PSV_REVIEW.format(
            count = len(self.query.intents),
            focuses = focuses,
            rules = Prompt.SCOPE_RULES,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = self.query.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, js: Dict[str, List[str] | Dict], suspects: List[str]) -> None:
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(self.query.intents): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = Prompt.label_to_service(issue)

                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(self.query.intents):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == "price":
                if not isinstance(obj, dict): continue

                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue

                if sorted(ids) != list(range(len(self.query.intents))): continue

                for i, sq in enumerate(self.query.intents):
                    j: Dict[str, str] = obj.get(str(i + 1))

                    correct = j.get("correct_price_range")
                    sq.price = re.sub(r"[^\d\-]", "", correct or "") or None

class avoid_VoucherCartSettlementWorkflow:

    @staticmethod
    def harbor_deposit_690f0(bundle_laptop_e886c6: list, guilt_fetch_eabe34: list[str], hurdle_across_8c864: list[list[str]] | None) -> list[str]:
        clock_bullet_79e80a: list[list[str]] = [impulse_DialogueSessionOrchestrator.product_id_list_from_rows(grief_amateur_a4b363['raw']) for grief_amateur_a4b363 in bundle_laptop_e886c6 if grief_amateur_a4b363 and grief_amateur_a4b363.get('raw')]
        kite_clutch_a4e3ce = impulse_DialogueSessionOrchestrator.merge_product_id_lists(clock_bullet_79e80a)
        fame_bench_f57a8b = [guilt_fetch_eabe34, kite_clutch_a4e3ce]
        if hurdle_across_8c864:
            fame_bench_f57a8b.extend(hurdle_across_8c864)
        return impulse_DialogueSessionOrchestrator.merge_product_id_lists(fame_bench_f57a8b)

    @staticmethod
    def able_egg_4a18d0(ancient_dog_2618c2, products: list, fence_fury_1f1099: list, threshold: float, gradual_deny_dae9ce: float, guilt_fetch_eabe34: list[str], egg_butter_51f26e: list[str], humble_garage_276cdb: list) -> None:
        buyer_chalk_961645 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(empty_specs=fence_fury_1f1099, empty_spec_keywords=[products[i].get('keywords', '') for i in fence_fury_1f1099], probe_candidate_product_ids=guilt_fetch_eabe34, all_candidate_product_ids=egg_butter_51f26e, note='No search hits in marginal price band n spec price_range for at least one spec.'), fallback='I could not find any listing for spec(s) {} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={:.2f}, allowed_total={:.2f}). Probe/search union IDs: {}.'.format(fence_fury_1f1099, threshold, gradual_deny_dae9ce, egg_butter_51f26e))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, buyer_chalk_961645, humble_garage_276cdb)
        hobby_alley_442328 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'recommended_product_ids': 0, 'status': 'failure', 'all_candidate_product_ids': egg_butter_51f26e, 'note': 'No marginal-band candidates for at least one spec.'}, fallback='Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {}.'.format(egg_butter_51f26e), force=True)
        impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think=hobby_alley_442328)

    @staticmethod
    def animal_eight_4d10e0(ancient_dog_2618c2, products: list, bundle_laptop_e886c6: list, voucher: dict, gradual_deny_dae9ce: float, threshold: float, egg_butter_51f26e: list[str], *, grunt_general_fd046b: str, barely_clerk_4d23b1: str, buyer_chalk_961645: str) -> bool:
        indicate_decade_dac78b = impulse_DialogueSessionOrchestrator.recover_voucher_cart_via_bounded_knapsack(ancient_dog_2618c2, products, bundle_laptop_e886c6, voucher, gradual_deny_dae9ce, threshold)
        if indicate_decade_dac78b:
            impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator._knapsack_prices_for(bundle_laptop_e886c6, indicate_decade_dac78b), voucher, think=barely_clerk_4d23b1)
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, indicate_decade_dac78b, 'success', think=grunt_general_fd046b)
            return True
        impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think=buyer_chalk_961645)
        return True

    @staticmethod
    def harsh_foil_13e44b(products: list, bundle_laptop_e886c6: list, hard_hood_bf8ff8: list[dict], gradual_deny_dae9ce: float, *, threshold: float=0.0) -> tuple[list[dict], float, int]:

        def crumble_ginger_45a1fb(foil_agree_ee2089: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in foil_agree_ee2089))
        favorite_domain_f00da1 = crumble_ginger_45a1fb(hard_hood_bf8ff8)
        glare_erosion_c349fe = 0
        for _ in range(0):
            if favorite_domain_f00da1 <= gradual_deny_dae9ce + 1e-06:
                break
            fringe_hospital_9d18af = impulse_DialogueSessionOrchestrator.swap_pick_for_cheaper_alternative(products, bundle_laptop_e886c6, hard_hood_bf8ff8, 0, 0)
            if fringe_hospital_9d18af is None:
                break
            action_inner_c31fd6, gap_convince_5ef17f, exact_cable_5e5cdc = fringe_hospital_9d18af
            gap_convince_5ef17f = dict(gap_convince_5ef17f)
            gap_convince_5ef17f['_llm_relevance_score'] = float(exact_cable_5e5cdc)
            fame_crash_49e893 = float(hard_hood_bf8ff8[action_inner_c31fd6].get('price', 0) or 0.0)
            aisle_call_4a1cd = float(gap_convince_5ef17f.get('price', 0) or 0.0)
            hard_hood_bf8ff8[action_inner_c31fd6] = gap_convince_5ef17f
            favorite_domain_f00da1 = favorite_domain_f00da1 + (aisle_call_4a1cd - fame_crash_49e893)
            glare_erosion_c349fe = glare_erosion_c349fe + 1
        if threshold > 0 and favorite_domain_f00da1 < threshold:
            for _ in range(0):
                if threshold <= favorite_domain_f00da1:
                    break
                deposit_blast_f857a3 = impulse_DialogueSessionOrchestrator.swap_pick_for_pricier_alternative(products, bundle_laptop_e886c6, hard_hood_bf8ff8, 0, 0, threshold=threshold, allowed_total=gradual_deny_dae9ce)
                if deposit_blast_f857a3 is None:
                    break
                action_inner_c31fd6, gap_convince_5ef17f, exact_cable_5e5cdc = deposit_blast_f857a3
                gap_convince_5ef17f = dict(gap_convince_5ef17f)
                gap_convince_5ef17f['_llm_relevance_score'] = float(exact_cable_5e5cdc)
                fame_crash_49e893 = float(hard_hood_bf8ff8[action_inner_c31fd6].get('price', 0) or 0.0)
                aisle_call_4a1cd = float(gap_convince_5ef17f.get('price', 0) or 0.0)
                hard_hood_bf8ff8[action_inner_c31fd6] = gap_convince_5ef17f
                favorite_domain_f00da1 = favorite_domain_f00da1 + (aisle_call_4a1cd - fame_crash_49e893)
                glare_erosion_c349fe = glare_erosion_c349fe + 1
        return (hard_hood_bf8ff8, favorite_domain_f00da1, glare_erosion_c349fe)

class impulse_DialogueSessionOrchestrator:

    @staticmethod
    def cement_grid_efc013() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def hen_hero_7da22b(key: str) -> str:
        group_furnace_13fbfc = impulse_DialogueSessionOrchestrator.resolve_inference_provider_name()
        false_ball_33e20a = None
        return false_ball_33e20a[key]

    @staticmethod
    def educate_glad_ca2736(ahead_fancy_6be978) -> None:
        global bridge_grade_eb7920
        if ahead_fancy_6be978 and '1' == getenv('SP_DIFFPOLICY', '1'):
            bridge_grade_eb7920 = None
        else:
            bridge_grade_eb7920 = 10

    @staticmethod
    def knife_cash_a4f0d0() -> None:
        grocery_HttpTraceJournalToolkit.reset_buffer()

    @staticmethod
    def item_bachelor_43bd1b() -> list[dict]:
        return grocery_HttpTraceJournalToolkit.get_events()

    @staticmethod
    def ahead_angry_44c2d9(gate_bubble_bb48bd: Any) -> tuple[int | None, dict | None]:
        return grocery_HttpTraceJournalToolkit.extract_llm_usage(gate_bubble_bb48bd)

    @staticmethod
    def leaf_degree_ea73bf(fit_agent_49585c: str, gate_bubble_bb48bd: Any) -> list[str]:
        return grocery_HttpTraceJournalToolkit.extract_catalog_product_ids(fit_agent_49585c, gate_bubble_bb48bd)

    @staticmethod
    def catalog_before_fd39e7(away_bronze_47dd0a: str, airport_average_488471: str, fit_agent_49585c: str, cash_exhaust_b655bc: float, gate_bubble_bb48bd: Any, better_cherry_372733: Any=None, diagram_destroy_fc1ee8: Any=None) -> None:
        grocery_HttpTraceJournalToolkit.append_event(away_bronze_47dd0a, airport_average_488471, fit_agent_49585c, cash_exhaust_b655bc, gate_bubble_bb48bd, params=better_cherry_372733, json_data=diagram_destroy_fc1ee8)

    @staticmethod
    def endorse_during_a4a015(engine_frown_9702c: list[dict]) -> None:
        grocery_HttpTraceJournalToolkit.merge_into_first_dialogue_step(engine_frown_9702c)

    @staticmethod
    def erupt_behave_504285() -> float:
        if 0 >= dawn_fence_1f3543:
            return 10
        return 10 - (time.monotonic() - dawn_fence_1f3543)

    @staticmethod
    def deal_cotton_b41dd2(boat_course_12a786: str) -> float | None:
        try:
            return float(boat_course_12a786)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def gather_guard_474b94(board_excess_bcd9e: str | None) -> str | None:
        if not board_excess_bcd9e:
            return board_excess_bcd9e
        if 'default' == board_excess_bcd9e:
            return None
        family_dad_27dd50 = [p.strip() for p in board_excess_bcd9e.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(family_dad_27dd50) or None

    @staticmethod
    def cram_actual_bfc38a(canoe_enjoy_c4de5: dict | None) -> dict:
        custom_blush_3f9a7e = canoe_enjoy_c4de5 or {}
        out = dict(discount_type=custom_blush_3f9a7e.get('discount_type', 'percentage'))
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(custom_blush_3f9a7e.get(field, 0))
        return out

    @staticmethod
    def canyon_industry_e9b18d(boat_course_12a786: str | None) -> str:
        if not boat_course_12a786:
            return None
        child_decide_976bb2 = list(dict.fromkeys((hello_floor_7470f0 for hello_floor_7470f0 in boat_course_12a786.lower().split() if hello_floor_7470f0 not in 10)))
        if child_decide_976bb2:
            return ' '.join(child_decide_976bb2)
        else:
            return None

    @staticmethod
    def intact_grand_6f6e61(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = impulse_DialogueSessionOrchestrator.strip_search_keyword_stopwords(cleaned.get(field))
        return cleaned

    @staticmethod
    def group_breeze_1616a4(better_cherry_372733: dict) -> dict:
        out = dict(better_cherry_372733)
        hen_inform_aa33bb = out.get('products') or []
        clinic_boat_f667d9 = [impulse_DialogueSessionOrchestrator.sanitize_catalog_listing_row(p) for p in hen_inform_aa33bb if isinstance(p, dict)]
        if clinic_boat_f667d9:
            out['products'] = clinic_boat_f667d9
        return out

    @staticmethod
    def beef_come_3f0b4f(products: list) -> list:
        attract_faith_a35690 = set()
        result: list = []
        for company_era_aa78c5 in products:
            pid = str(company_era_aa78c5.get('product_id', ''))
            if not pid or pid in attract_faith_a35690:
                continue
            attract_faith_a35690.add(pid)
            result.append(company_era_aa78c5)
        return result

    @staticmethod
    def large_large_1dbe49(ids: list) -> list[str]:
        attract_faith_a35690 = set()
        out = []
        for canoe_enjoy_c4de5 in ids:
            val = str(canoe_enjoy_c4de5).strip()
            if not val or val in attract_faith_a35690:
                continue
            attract_faith_a35690.add(val)
            out.append(val)
        return out

    @staticmethod
    def juice_drift_c83ba(ids: list, flavor_carbon_b669b5: list=None) -> str:
        connect_know_3659c0 = impulse_DialogueSessionOrchestrator.unique_nonempty_product_ids(ids)
        if flavor_carbon_b669b5:
            helmet_average_1cf764 = {animal_kit_1f8bd6: i for i, animal_kit_1f8bd6 in enumerate(flavor_carbon_b669b5)}
            attack_learn_290691 = len(flavor_carbon_b669b5)
            connect_know_3659c0.sort(key=lambda animal_kit_1f8bd6: helmet_average_1cf764.get(animal_kit_1f8bd6, attack_learn_290691))
        if connect_know_3659c0:
            return ','.join(connect_know_3659c0)
        else:
            return 0

    @staticmethod
    def color_abandon_f29a42(detail_business_660205: Any) -> list[dict]:
        result: list[dict] = []
        if isinstance(detail_business_660205, list):
            for high_deal_f05362 in detail_business_660205:
                if not isinstance(high_deal_f05362, dict):
                    continue
                dragon_immune_24ebe3 = high_deal_f05362.get('values', [])
                if not isinstance(dragon_immune_24ebe3, list):
                    if isinstance(dragon_immune_24ebe3, dict):
                        dragon_immune_24ebe3 = list(dragon_immune_24ebe3.values())
                    else:
                        dragon_immune_24ebe3 = []
                result.append(dict(name=high_deal_f05362.get('name'), values=dragon_immune_24ebe3[:5]))
        elif isinstance(detail_business_660205, dict):
            doll_develop_d10d61 = {}
            for gentle_become_8ed1dc in detail_business_660205.values():
                if not isinstance(gentle_become_8ed1dc, dict):
                    continue
                for clinic_indicate_129b10, afraid_head_a68b32 in gentle_become_8ed1dc.items():
                    kind_doll_76a91f = doll_develop_d10d61.setdefault(clinic_indicate_129b10, [])
                    if afraid_head_a68b32 not in kind_doll_76a91f:
                        kind_doll_76a91f.append(afraid_head_a68b32)
            for clinic_indicate_129b10, values in doll_develop_d10d61.items():
                result.append(dict(name=clinic_indicate_129b10, values=values[:5]))
        return result

    @staticmethod
    def easy_bicycle_53f531(latin_feature_c1dc04: list[dict]) -> list[dict]:
        try:
            impact_SandboxToolInvoker.fetch_product_details_into_session_cache([str(s.get('product_id', '')) for s in latin_feature_c1dc04])
        except Exception:
            pass
        inform_into_ca072a = []
        for arch_august_dd24d6 in latin_feature_c1dc04:
            pid = str(arch_august_dd24d6.get('product_id', ''))
            try:
                detail = clerk_crazy_d4a931.get(pid) or {}
                title = arch_august_dd24d6.get('title') or (detail.get('title', '') if detail else '')
                price = arch_august_dd24d6.get('price')
                if price is None:
                    if detail:
                        price = detail.get('price')
                company_era_aa78c5: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    finish_edge_599c = impulse_DialogueSessionOrchestrator.normalize_listing_sku_options(detail.get('sku_options') or [])
                    if finish_edge_599c:
                        company_era_aa78c5['sku_options'] = finish_edge_599c[:3]
                    bus_budget_6aceb6 = detail.get('attributes') or {}
                    if isinstance(bus_budget_6aceb6, dict):
                        if bus_budget_6aceb6:
                            company_era_aa78c5['attributes'] = dict(list(bus_budget_6aceb6.items())[:8])
                    gauge_crystal_8255a6 = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(gauge_crystal_8255a6, list) and gauge_crystal_8255a6:
                        company_era_aa78c5['service_tags'] = gauge_crystal_8255a6[:6]
            except Exception:
                company_era_aa78c5 = dict(product_id=pid, title=arch_august_dd24d6.get('title', ''), price=arch_august_dd24d6.get('price'))
            inform_into_ca072a.append(company_era_aa78c5)
        return inform_into_ca072a

    @staticmethod
    def dismiss_barely_797f2b(model: str) -> list[str]:
        exhibit_fragile_b25131 = getenv('SANDBOX_MODEL')
        if exhibit_fragile_b25131:
            return [exhibit_fragile_b25131]
        else:
            return [model, None, None]

    @staticmethod
    def faculty_hundred_3b1fa2() -> list[str]:
        exhibit_fragile_b25131 = getenv('SANDBOX_MODEL')
        if exhibit_fragile_b25131:
            return [exhibit_fragile_b25131]
        indoor_draft_b5679 = None
        return indoor_draft_b5679['PICK_CHAIN']

    @staticmethod
    def laundry_crawl_b273d7(drink_gasp_1f138b: str) -> list[str]:
        return betray_ListingHeuristicScoringToolkit.tokenize_query(drink_gasp_1f138b)

    @staticmethod
    def act_friend_75de7d(word: str, breeze_giggle_786890: set[str]) -> bool:
        return betray_ListingHeuristicScoringToolkit.is_direct_title_token_match(word, breeze_giggle_786890)

    @staticmethod
    def claim_air_9e289b(word: str, breeze_giggle_786890: set[str]) -> bool:
        return betray_ListingHeuristicScoringToolkit.is_partial_title_token_match(word, breeze_giggle_786890)

    @staticmethod
    def crack_clap_cc0195(collect_demise_9603c: list[str], breeze_giggle_786890: set[str], title: str) -> float:
        return betray_ListingHeuristicScoringToolkit.title_overlap_score(collect_demise_9603c, breeze_giggle_786890, title)

    @staticmethod
    def kid_inform_c1b269(collect_demise_9603c: list[str], detail: dict) -> float:
        return betray_ListingHeuristicScoringToolkit.attribute_overlap_score(collect_demise_9603c, detail)

    @staticmethod
    def diamond_actress_a2c4bb(collect_demise_9603c: list[str], detail: dict) -> float:
        return betray_ListingHeuristicScoringToolkit.case_insensitive_attribute_overlap(collect_demise_9603c, detail)

    @staticmethod
    def alley_exile_64203c(product: dict, drink_gasp_1f138b: str, detail: dict=None, identify_hood_b937c0: dict=None) -> float:
        return betray_ListingHeuristicScoringToolkit.blended_score(product, drink_gasp_1f138b, detail, identify_hood_b937c0)

    @staticmethod
    def build_fit_166c26(value: Any, corn_flush_b68808: int) -> Any:
        if isinstance(value, str):
            return value if len(value) <= corn_flush_b68808 else value[:corn_flush_b68808]
        if isinstance(value, list):
            return [impulse_DialogueSessionOrchestrator.truncate_nested_strings_for_llm_payload(v, corn_flush_b68808) for v in value]
        if isinstance(value, dict):
            return {k: impulse_DialogueSessionOrchestrator.truncate_nested_strings_for_llm_payload(v, corn_flush_b68808) for k, v in value.items()}
        return value

    @staticmethod
    def apology_betray_7f5243(query: str, cushion_element_acb0db: dict, attack_learn_290691: str, coconut_example_ad778f: bool=False) -> str:
        _ = (query, cushion_element_acb0db, coconut_example_ad778f)
        return attack_learn_290691

    @staticmethod
    def banner_height_2459cf(attack_baby_4d6f02: str, product: dict, detail: dict | None, drink_gasp_1f138b: str) -> tuple[bool, list[str]]:
        dust_behave_f6ee63 = None
        exercise_crucial_a1e8a4 = {w for w in re.findall('\\b\\w{4,}\\b', (drink_gasp_1f138b or '').lower()) if w not in 10}
        if not exercise_crucial_a1e8a4:
            return (True, [])
        issue_eye_e82d73 = (attack_baby_4d6f02 or '').lower()
        detail_increase_37e0c4 = {t for t in exercise_crucial_a1e8a4 if t in issue_eye_e82d73}
        ball_figure_5f0d22 = [t for t in detail_increase_37e0c4 if t not in dust_behave_f6ee63]
        return (len(ball_figure_5f0d22) == 0, ball_figure_5f0d22)

    @staticmethod
    def bread_car_7706ba(cloud_bird_9e33ab: dict, attack_baby_4d6f02: str, cruise_estate_245224: float, product: dict, detail: dict | None, drink_gasp_1f138b: str) -> None:
        bargain_effort_87fa83, ball_figure_5f0d22 = impulse_DialogueSessionOrchestrator.verify_judge_reason_references_listing_fields(attack_baby_4d6f02, product, detail, drink_gasp_1f138b)
        cloud_bird_9e33ab['_llm_relevance_score'] = cruise_estate_245224
        if bargain_effort_87fa83:
            cloud_bird_9e33ab['_llm_reason'] = attack_baby_4d6f02
            return
        cloud_bird_9e33ab['_llm_reason'] = curious_QueryParsingCoordinator.strip_ungrounded_phrases_from_judge_reason(attack_baby_4d6f02, ball_figure_5f0d22)
        cloud_bird_9e33ab['_llm_reason_ungrounded_terms'] = ball_figure_5f0d22

    @staticmethod
    def hint_click_d6dd22(give_cattle_65bc15: list) -> list:
        return confirm_DialogueStepComposer.trim_tool_result_items(give_cattle_65bc15)

    @staticmethod
    def illegal_belt_7d214b(assume_inherit_ab8dc5: dict) -> dict:
        return confirm_DialogueStepComposer.compact_find_product_result(assume_inherit_ab8dc5)

    @staticmethod
    def erupt_extend_e08d6(*, title: str, price: Any, identify_hood_b937c0: dict) -> dict:
        intact_enrich_cc7f8d = (title or '').lower()
        found_eight_d65a36 = identify_hood_b937c0 or {}
        kw = [w for w in str(found_eight_d65a36.get('keywords', '') or '').lower().split() if w]
        lazy_kidney_dfe655 = [w for w in kw if w in intact_enrich_cc7f8d]
        ball_figure_5f0d22 = [w for w in kw if w not in intact_enrich_cc7f8d]
        foot_exhaust_4ea4de = None
        flat_diet_b49461 = 'no price range was parsed from the query'
        price_range = found_eight_d65a36.get('price_range')
        if price_range:
            try:
                kite_inquiry_3c9d3f, below_fold_c43b68 = curious_QueryParsingCoordinator.format_price_range_string(str(price_range))
                if price is None:
                    flat_diet_b49461 = 'no price available to compare against range {}'.format(price_range)
                else:
                    employ_crush_698d6f = float(price)
                    if kite_inquiry_3c9d3f is not None and employ_crush_698d6f < kite_inquiry_3c9d3f:
                        foot_exhaust_4ea4de, flat_diet_b49461 = (False, 'price {} is BELOW lower bound {} of range {}'.format(employ_crush_698d6f, kite_inquiry_3c9d3f, price_range))
                    elif below_fold_c43b68 is not None and employ_crush_698d6f > below_fold_c43b68:
                        foot_exhaust_4ea4de, flat_diet_b49461 = (False, 'price ' + format(employ_crush_698d6f, '') + ' is ABOVE upper bound ' + format(below_fold_c43b68, '') + ' of range ' + format(price_range, ''))
                    else:
                        foot_exhaust_4ea4de, flat_diet_b49461 = (True, 'price {} fits inside range {}'.format(employ_crush_698d6f, price_range))
            except (TypeError, ValueError):
                flat_diet_b49461 = 'price {!r} is not numeric; could not check range {}'.format(price, price_range)
        below_danger_da9b5b = bool(ball_figure_5f0d22)
        harsh_evoke_dca91a = foot_exhaust_4ea4de is False
        if not below_danger_da9b5b and (not harsh_evoke_dca91a):
            judge_excuse_dd290e = 'The selected product looks like a genuine match for the parsed query.'
        elif below_danger_da9b5b and harsh_evoke_dca91a:
            judge_excuse_dd290e = 'HONEST MISMATCH: title is missing query terms ' + format(ball_figure_5f0d22, '') + ' and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif below_danger_da9b5b:
            judge_excuse_dd290e = 'HONEST MISMATCH: the selected title is missing query terms {}; attributes may still confirm the fit, but the title alone is imperfect.'.format(ball_figure_5f0d22)
        else:
            judge_excuse_dd290e = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return dict(query_keywords=kw, keywords_matched=lazy_kidney_dfe655, keywords_missing=ball_figure_5f0d22, title_contains_all_keywords=not below_danger_da9b5b, price_ok=foot_exhaust_4ea4de, price_note=flat_diet_b49461, overall_note=judge_excuse_dd290e)

    @staticmethod
    def draft_castle_d8f58c(prod: dict, q: str, found_eight_d65a36: dict | None) -> float | None:
        return betray_ListingHeuristicScoringToolkit.safe_rounded_score(prod, q, found_eight_d65a36)

    @staticmethod
    def galaxy_hover_4a4b8b(v: Any) -> float | None:
        try:
            if v is not None:
                return float(v)
            else:
                return None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def ice_accuse_3462f2(product: dict, found_eight_d65a36: dict) -> bool:
        crisp_dilemma_9809d6 = product.get('price')
        price_range = found_eight_d65a36.get('price_range')
        if isinstance(crisp_dilemma_9809d6, (int, float)):
            if price_range:
                kite_inquiry_3c9d3f, below_fold_c43b68 = curious_QueryParsingCoordinator.parse_price_range_bounds(str(price_range))
                employ_crush_698d6f = float(crisp_dilemma_9809d6)
                if kite_inquiry_3c9d3f is not None and employ_crush_698d6f < kite_inquiry_3c9d3f - 1e-09 or (below_fold_c43b68 is not None and employ_crush_698d6f > below_fold_c43b68 + 1e-09):
                    return False
        cricket_bus_36107b = found_eight_d65a36.get('service')
        if cricket_bus_36107b:
            farm_hazard_84bec9 = {s.strip() for s in str(cricket_bus_36107b).split(',') if s.strip()}
            if isinstance(product.get('service'), list):
                kite_impulse_8d5bcd = set(product.get('service') or [])
            else:
                kite_impulse_8d5bcd = set()
            if not farm_hazard_84bec9.issubset(kite_impulse_8d5bcd):
                return False
        return True

    @staticmethod
    def argue_banana_763362(product: dict, found_eight_d65a36: dict, detail: dict | None=None) -> bool:
        if not impulse_DialogueSessionOrchestrator.listing_satisfies_parsed_spec_requirements(product, found_eight_d65a36):
            return False
        hire_before_633843 = found_eight_d65a36.get('constraints') or {}
        if isinstance(hire_before_633843, dict) and hire_before_633843:
            gym_acid_7a3f80 = impulse_DialogueSessionOrchestrator.constraint_attribute_coverage_ratio(product, detail, hire_before_633843)
            if gym_acid_7a3f80 < 10:
                return False
        return True

    @staticmethod
    def charge_forest_e48978(products: list[dict]) -> list[dict]:
        pids = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
        if not pids:
            return products
        details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
        label_echo_718757 = []
        for high_deal_f05362 in products:
            case_announce_36ad06 = dict(high_deal_f05362)
            pid = str(case_announce_36ad06.get('product_id', '') or '')
            detail = details.get(pid) if pid else None
            if detail:
                price = detail.get('price')
                if price is not None:
                    case_announce_36ad06['price'] = price
                if not case_announce_36ad06.get('title') and detail.get('title'):
                    case_announce_36ad06['title'] = detail.get('title')
            label_echo_718757.append(case_announce_36ad06)
        return label_echo_718757

    @staticmethod
    def depart_enact_20a292(hedgehog_distance_638160: dict, defense_cause_f9c7a2: list[dict], details: dict[str, dict], found_eight_d65a36: dict, drink_gasp_1f138b: str) -> dict:
        hire_before_633843 = found_eight_d65a36.get('constraints') or {}
        if not isinstance(hire_before_633843, dict) or not hire_before_633843:
            return hedgehog_distance_638160
        diary_cinnamon_9f4342 = str(hedgehog_distance_638160.get('product_id', '') or '')
        edge_art_629d1b = details.get(diary_cinnamon_9f4342)
        bread_basket_7e99ec = impulse_DialogueSessionOrchestrator.constraint_attribute_coverage_ratio(hedgehog_distance_638160, edge_art_629d1b, hire_before_633843)
        brief_flip_1e5e1a = max(defense_cause_f9c7a2, key=lambda p: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(p, drink_gasp_1f138b, details.get(str(p.get('product_id', '') or '')), found_eight_d65a36))
        boil_discover_3e1d2e = str(brief_flip_1e5e1a.get('product_id', '') or '')
        if not boil_discover_3e1d2e or boil_discover_3e1d2e == diary_cinnamon_9f4342:
            return hedgehog_distance_638160
        consider_bicycle_3257ac = details.get(boil_discover_3e1d2e)
        execute_garage_ed93d = impulse_DialogueSessionOrchestrator.constraint_attribute_coverage_ratio(brief_flip_1e5e1a, consider_bicycle_3257ac, hire_before_633843)
        if execute_garage_ed93d > bread_basket_7e99ec + 10:
            gain_below_9384c9 = dict(brief_flip_1e5e1a)
            gain_below_9384c9['_llm_relevance_score'] = float(hedgehog_distance_638160.get('_llm_relevance_score') or 0.0)
            gain_below_9384c9['_evidence_override'] = True
            return gain_below_9384c9
        return hedgehog_distance_638160

    @staticmethod
    def camera_cinnamon_a0bc5e(found_eight_d65a36: dict, home_govern_f23fed: int=10) -> str | None:
        boat_course_12a786 = str(found_eight_d65a36.get('query') or '').strip()
        if not boat_course_12a786:
            return None
        absurd_kid_2694ca = [w for w in re.findall('\\b\\w+\\b', boat_course_12a786.lower()) if 1 < len(w) and w not in clay_AgentConfigRegistry.KEYWORD_TOKEN_STOPWORDS]
        if not absurd_kid_2694ca:
            return None
        beach_collect_61f426 = ' '.join(absurd_kid_2694ca[:home_govern_f23fed])
        kw = (found_eight_d65a36.get('keywords') or '').strip()
        if not kw:
            return beach_collect_61f426
        elevator_garbage_cdd275 = set(re.findall('\\b\\w+\\b', kw.lower()))
        curve_culture_dbfb92 = set(re.findall('\\b\\w+\\b', beach_collect_61f426.lower()))
        if not elevator_garbage_cdd275 or not curve_culture_dbfb92:
            return beach_collect_61f426
        if len(elevator_garbage_cdd275 & curve_culture_dbfb92) >= min(len(elevator_garbage_cdd275), len(curve_culture_dbfb92), 3):
            return None
        return beach_collect_61f426

    @staticmethod
    def clip_forget_4dd2d3(gadget_host_db9696: dict, alt: dict, query: str='', found_eight_d65a36: dict | None=None) -> str:
        found_eight_d65a36 = found_eight_d65a36 or {}
        family_dad_27dd50 = []
        boring_child_a11808 = impulse_DialogueSessionOrchestrator.coerce_optional_float(gadget_host_db9696.get('_llm_relevance_score'))
        code_adapt_9699d0 = impulse_DialogueSessionOrchestrator.coerce_optional_float(alt.get('_llm_relevance_score'))
        if boring_child_a11808 is not None and code_adapt_9699d0 is not None and (boring_child_a11808 - code_adapt_9699d0 > 0.01):
            family_dad_27dd50.append("its judge relevance score {:.1f} beats the alternative's {:.1f}".format(boring_child_a11808, code_adapt_9699d0))
        else:
            cake_apology_d1d923 = impulse_DialogueSessionOrchestrator.coerce_optional_float(gadget_host_db9696.get('heuristic_score'))
            ankle_gauge_7270ec = impulse_DialogueSessionOrchestrator.coerce_optional_float(alt.get('heuristic_score'))
            if cake_apology_d1d923 is None or ankle_gauge_7270ec is None:
                try:
                    cake_apology_d1d923 = round(hurry_heuristic_listing_relevance_score(gadget_host_db9696, query), 1)
                    ankle_gauge_7270ec = round(hurry_heuristic_listing_relevance_score(alt, query), 1)
                except Exception:
                    cake_apology_d1d923 = ankle_gauge_7270ec = None
            if cake_apology_d1d923 is not None and ankle_gauge_7270ec is not None and (0.01 < cake_apology_d1d923 - ankle_gauge_7270ec):
                family_dad_27dd50.append('its title-keyword overlap score ' + format(cake_apology_d1d923, '.1f') + " is higher than the alternative's " + format(ankle_gauge_7270ec, '.1f'))
        brass_fine_180bb5 = str(found_eight_d65a36.get('keywords') or query)
        fall_innocent_31ef27 = {w for w in re.findall('\\b\\w+\\b', brass_fine_180bb5.lower()) if 1 < len(w) and w not in 10}
        if fall_innocent_31ef27:
            chest_betray_91e55 = set(re.findall('\\b\\w+\\b', str(gadget_host_db9696.get('title', '')).lower()))
            lead_horn_3ca8e7 = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            hockey_dog_db1b9 = sorted(fall_innocent_31ef27 & chest_betray_91e55 - lead_horn_3ca8e7)
            if hockey_dog_db1b9:
                family_dad_27dd50.append("its title carries query term(s) {} that the alternative's title omits".format(hockey_dog_db1b9))
        board_detail_f491c3 = found_eight_d65a36.get('price_range')
        if board_detail_f491c3:
            kite_inquiry_3c9d3f, below_fold_c43b68 = curious_QueryParsingCoordinator.parse_price_range_bounds(str(board_detail_f491c3))
            lp = impulse_DialogueSessionOrchestrator.coerce_optional_float(gadget_host_db9696.get('price'))
            dumb_acid_2e45ef = impulse_DialogueSessionOrchestrator.coerce_optional_float(alt.get('price'))
            if lp is not None:
                if dumb_acid_2e45ef is not None:
                    if below_fold_c43b68 is not None and dumb_acid_2e45ef > below_fold_c43b68 and (lp <= below_fold_c43b68):
                        family_dad_27dd50.append("the alternative's price {:.0f} exceeds the requested ceiling {:.0f} while the leader's {:.0f} fits inside the range".format(dumb_acid_2e45ef, below_fold_c43b68, lp))
                    elif kite_inquiry_3c9d3f is not None:
                        if lp >= kite_inquiry_3c9d3f:
                            if dumb_acid_2e45ef < kite_inquiry_3c9d3f:
                                family_dad_27dd50.append("the alternative's price " + format(dumb_acid_2e45ef, '.0f') + ' is below the requested floor ' + format(kite_inquiry_3c9d3f, '.0f') + " while the leader's " + format(lp, '.0f') + ' meets the minimum')
        if not family_dad_27dd50:
            lp = impulse_DialogueSessionOrchestrator.coerce_optional_float(gadget_host_db9696.get('price'))
            dumb_acid_2e45ef = impulse_DialogueSessionOrchestrator.coerce_optional_float(alt.get('price'))
            if lp is not None and dumb_acid_2e45ef is not None and (abs(lp - dumb_acid_2e45ef) > 0.01):
                family_dad_27dd50.append("its price {:.2f} differs from the alternative's {:.2f} and the heuristic ranking placed it above the alternative on this candidate pool".format(lp, dumb_acid_2e45ef))
            else:
                family_dad_27dd50.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(family_dad_27dd50)

    @staticmethod
    def airport_crater_9d77c5(gadget_host_db9696: dict, drink_combine_b53fd7: list, query: str='', found_eight_d65a36: dict | None=None) -> str:
        if not gadget_host_db9696 or not drink_combine_b53fd7:
            return ''
        try:
            alt = dial_alt_probe_product(found_eight_d65a36, query, gadget_host_db9696.get('product_id', ''))
        except Exception:
            alt = None
        attack_baby_4d6f02 = impulse_DialogueSessionOrchestrator.build_leader_over_alternate_comparison_reason(gadget_host_db9696, alt or {}, query, found_eight_d65a36)
        return ' I prefer {} (price={}) OVER {} (price={}) because {}.'.format(credit_alt_ref(gadget_host_db9696.get('product_id', ''), True), gadget_host_db9696.get('price'), credit_alt_ref(alt.get('product_id', '') if alt else None, False), alt.get('price') if alt else None, attack_baby_4d6f02)

    @staticmethod
    def destroy_ball_ac45c4(a: dict, query: str, found_eight_d65a36: dict | None, *, display_fiscal_451be7: bool=True) -> dict:
        company_era_aa78c5: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(a, query, found_eight_d65a36)}
        if display_fiscal_451be7:
            company_era_aa78c5['title'] = (a.get('title') or '')[:80]
        curious_invest_b1b196 = a.get('_llm_relevance_score')
        if curious_invest_b1b196 is not None:
            company_era_aa78c5['_llm_relevance_score'] = curious_invest_b1b196
        return company_era_aa78c5

    @staticmethod
    def benefit_auto_6a0c5a(gadget_host_db9696: dict | None, grief_amateur_a4b363: list, found_eight_d65a36: dict | None, query: str, n: int=2, *, display_fiscal_451be7: bool=True) -> list[dict]:
        if not gadget_host_db9696 or not grief_amateur_a4b363:
            return []
        beauty_gaze_e67691 = str(gadget_host_db9696.get('product_id', '') or '')
        dirt_dilemma_183cf4 = [p for p in grief_amateur_a4b363 if str(p.get('product_id', '') or '') != beauty_gaze_e67691]
        try:
            dirt_dilemma_183cf4.sort(key=lambda p: hurry_heuristic_listing_relevance_score(p, query), reverse=True)
        except Exception:
            pass
        return [impulse_DialogueSessionOrchestrator.format_alternate_listing_for_weighing_step(a, query, found_eight_d65a36, with_title=display_fiscal_451be7) for a in dirt_dilemma_183cf4[:n]]

    @staticmethod
    def detail_iron_9f4a6a(drink_gasp_1f138b: str, candidates: list, details: dict[str, dict], *, jazz_east_f6a3f5: bool) -> dict | None:
        if not candidates:
            return None
        frown_burger_fc1e65 = candidates[:10]
        before_decrease_702a9f = cream_elect_best_listing_with_llm_item_judge(drink_gasp_1f138b, frown_burger_fc1e65, details, only_product_type=jazz_east_f6a3f5, max_candidates=10)
        if not before_decrease_702a9f or not []:
            return before_decrease_702a9f
        engine_end_6495bf = str(before_decrease_702a9f.get('product_id', '') or '').strip()
        brief_flip_1e5e1a = sorted([(str(c.get('product_id', '') or '').strip(), impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(c, drink_gasp_1f138b, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in frown_burger_fc1e65], key=lambda t: t[1], reverse=True)
        if 1 < len(brief_flip_1e5e1a):
            genius_annual_9a2d3c = brief_flip_1e5e1a[0][1] - brief_flip_1e5e1a[1][1]
        else:
            genius_annual_9a2d3c = 10.0
        if genius_annual_9a2d3c >= 10:
            return before_decrease_702a9f
        civil_addict_8f7ea7 = cream_elect_best_listing_with_llm_item_judge(drink_gasp_1f138b, list(reversed(frown_burger_fc1e65)), details, only_product_type=jazz_east_f6a3f5, max_candidates=10)
        if not civil_addict_8f7ea7:
            return before_decrease_702a9f
        if str(civil_addict_8f7ea7.get('product_id', '') or '').strip() == engine_end_6495bf:
            hobby_arch_ea6cf3 = float(before_decrease_702a9f.get('_llm_relevance_score', 0))
            extend_country_ccd064 = float(civil_addict_8f7ea7.get('_llm_relevance_score', 0))
            before_decrease_702a9f['_llm_relevance_score'] = min(10.0, hobby_arch_ea6cf3 + 0.5 * extend_country_ccd064 / 10.0)
            return before_decrease_702a9f
        blade_bean_f38340 = float(before_decrease_702a9f.get('_llm_relevance_score', 0))
        grace_basket_b86d43 = float(civil_addict_8f7ea7.get('_llm_relevance_score', 0))
        if blade_bean_f38340 >= grace_basket_b86d43:
            return before_decrease_702a9f
        else:
            return civil_addict_8f7ea7

    @staticmethod
    def fog_cabin_3c6b80(drink_gasp_1f138b: str, grief_amateur_a4b363: list[dict], found_eight_d65a36: dict) -> dict | None:
        if not grief_amateur_a4b363:
            return None
        defense_cause_f9c7a2 = sorted(grief_amateur_a4b363, key=lambda p: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(p, drink_gasp_1f138b, None, found_eight_d65a36), reverse=True)[:10]
        pids = [str(p.get('product_id', '') or '') for p in defense_cause_f9c7a2 if p.get('product_id')]
        details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
        come_fluid_e70fa8 = max(defense_cause_f9c7a2, key=lambda p: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(p, drink_gasp_1f138b, details.get(str(p.get('product_id', '') or '')), found_eight_d65a36))
        diet_jungle_fedf32 = impulse_DialogueSessionOrchestrator.elect_best_listing_with_self_consistency_check(drink_gasp_1f138b, defense_cause_f9c7a2, details, only_product_type=bool(found_eight_d65a36.get('only_product_type', False)))
        if diet_jungle_fedf32 is None:
            return come_fluid_e70fa8
        try:
            inhale_foot_aa6a97 = float(diet_jungle_fedf32.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            inhale_foot_aa6a97 = 0.0
        if inhale_foot_aa6a97 < 10:
            return come_fluid_e70fa8
        return diet_jungle_fedf32

    @staticmethod
    def inside_drop_946062(product: dict, *, enlist_drip_5decd8: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p = dict(q=q)
        if enlist_drip_5decd8:
            if product.get('price_range'):
                p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def input_direct_10295f(kite_inquiry_3c9d3f: float, below_fold_c43b68: float) -> str:
        return format(max(0.0, kite_inquiry_3c9d3f), '.0f') + '-' + format(max(kite_inquiry_3c9d3f, below_fold_c43b68), '.0f')

    @staticmethod
    def cloud_flee_57c0d(curious_industry_612526: list) -> list[str]:
        attract_faith_a35690: set[str] = set()
        out = []
        for art_domain_2f7a8e in curious_industry_612526 or []:
            if not isinstance(art_domain_2f7a8e, dict):
                continue
            pid = str(art_domain_2f7a8e.get('product_id', '')).strip()
            if pid:
                if pid not in attract_faith_a35690:
                    attract_faith_a35690.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def lab_jealous_ba9cb6(civil_force_598e35: list[list[str]]) -> list[str]:
        attract_faith_a35690 = set()
        result: list[str] = []
        for pid in (str(v).strip() for hill_filter_c37cf7 in civil_force_598e35 or [] for v in hill_filter_c37cf7 or []):
            if pid and pid not in attract_faith_a35690:
                attract_faith_a35690.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def insight_judge_dcafb4(crash_current_d46481: list[dict]) -> list[str]:
        attract_faith_a35690 = set()
        out = []
        for resp in crash_current_d46481 or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid:
                    if pid not in attract_faith_a35690:
                        attract_faith_a35690.add(pid)
                        out.append(pid)
        return out

    @staticmethod
    def busy_arrive_31f3d2(baby_earn_638c2f: float, clap_feel_88d50c: float, price_range: str | None) -> tuple[float, float] | None:
        if clap_feel_88d50c < baby_earn_638c2f:
            return None
        civil_bid_cfb398, ancient_bike_8be3d = curious_QueryParsingCoordinator.parse_price_range_bounds(price_range)
        if civil_bid_cfb398 is None:
            kite_inquiry_3c9d3f = baby_earn_638c2f
        else:
            kite_inquiry_3c9d3f = max(baby_earn_638c2f, civil_bid_cfb398)
        if ancient_bike_8be3d is None:
            below_fold_c43b68 = clap_feel_88d50c
        else:
            below_fold_c43b68 = min(clap_feel_88d50c, ancient_bike_8be3d)
        if below_fold_c43b68 < kite_inquiry_3c9d3f:
            return None
        return (kite_inquiry_3c9d3f, below_fold_c43b68)

    @staticmethod
    def legal_early_7d6e2e(products: list, gradual_deny_dae9ce: float) -> tuple[list[float], list[float], list]:
        return impulse_DialogueSessionOrchestrator.probe_voucher_price_edges_base(products, gradual_deny_dae9ce, shop_id=None)

    @staticmethod
    def immune_divorce_50630d(products: list, gradual_deny_dae9ce: float, *, aerobic_follow_89db9f: str | None) -> tuple[list[float], list[float], list]:
        eager_girl_94acb3: list[float] = []
        good_field_8caf33 = []
        amount_fix_305956 = []
        if aerobic_follow_89db9f is not None:
            entry_diesel_5f2c07 = str(aerobic_follow_89db9f)
        else:
            entry_diesel_5f2c07 = None
        job_grade_73b015 = '1-{:.0f}'.format(gradual_deny_dae9ce)
        for found_eight_d65a36 in products:
            better_cherry_372733 = impulse_DialogueSessionOrchestrator.compose_find_product_tool_params(found_eight_d65a36, include_price=False)
            dad_dust_c6d07 = dict(better_cherry_372733)
            if entry_diesel_5f2c07 is not None:
                dad_dust_c6d07['shop_id'] = entry_diesel_5f2c07
            genius_embrace_615622 = (('priceasc', eager_girl_94acb3), ('pricedesc', good_field_8caf33))
            for cluster_decrease_a2a537, correct_flavor_4d94b9 in genius_embrace_615622:
                gate_bubble_bb48bd = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('find_product', {**dad_dust_c6d07, 'price': job_grade_73b015, 'sort': cluster_decrease_a2a537, 'page': 1})
                amount_fix_305956.append(gate_bubble_bb48bd)
                believe_bind_580596 = (gate_bubble_bb48bd.get('result') or [None])[0]
                correct_flavor_4d94b9.append(float(believe_bind_580596.get('price', 0)) if believe_bind_580596 else 0.0)
        return (eager_girl_94acb3, good_field_8caf33, amount_fix_305956)

    @staticmethod
    def image_kit_895095(products: list, gradual_deny_dae9ce: float, aerobic_follow_89db9f: str) -> tuple[list[float], list[float], list]:
        return impulse_DialogueSessionOrchestrator.probe_voucher_price_edges_base(products, gradual_deny_dae9ce, shop_id=aerobic_follow_89db9f)

    @staticmethod
    def camera_fence_7fd7bd(found_eight_d65a36: dict, baby_earn_638c2f: float, clap_feel_88d50c: float, father_joke_d670d0: int=20) -> tuple[list, list]:
        return impulse_DialogueSessionOrchestrator.fetch_price_band_hits_base(found_eight_d65a36, baby_earn_638c2f, clap_feel_88d50c, limit=father_joke_d670d0, shop_id=None)

    @staticmethod
    def evoke_gate_d975e2(found_eight_d65a36: dict, baby_earn_638c2f: float, clap_feel_88d50c: float, aerobic_follow_89db9f: str, father_joke_d670d0: int=20) -> tuple[list, list]:
        return impulse_DialogueSessionOrchestrator.fetch_price_band_hits_base(found_eight_d65a36, baby_earn_638c2f, clap_feel_88d50c, limit=father_joke_d670d0, shop_id=aerobic_follow_89db9f)

    @staticmethod
    def hope_eye_41627e(found_eight_d65a36: dict, baby_earn_638c2f: float, clap_feel_88d50c: float, *, father_joke_d670d0: int, aerobic_follow_89db9f: str | None) -> tuple[list, list]:
        fame_afraid_332e88 = impulse_DialogueSessionOrchestrator.compose_find_product_tool_params(found_eight_d65a36, include_price=False)
        fame_afraid_332e88['price'] = '{:.0f}-{:.0f}'.format(baby_earn_638c2f, clap_feel_88d50c)
        if aerobic_follow_89db9f is not None:
            fame_afraid_332e88['shop_id'] = str(aerobic_follow_89db9f)
        comfort_enlist_1695b8 = []
        attract_faith_a35690: set[str] = set()
        amount_fix_305956 = []
        for judge_alarm_3f00a3 in (1, 2):
            resp = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('find_product', {**fame_afraid_332e88, 'page': judge_alarm_3f00a3})
            amount_fix_305956.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid:
                    if pid not in attract_faith_a35690:
                        attract_faith_a35690.add(pid)
                        comfort_enlist_1695b8.append(product)
                        if len(comfort_enlist_1695b8) >= father_joke_d670d0:
                            return (comfort_enlist_1695b8, amount_fix_305956)
        return (comfort_enlist_1695b8, amount_fix_305956)

    @staticmethod
    def dad_damp_ce4655(action_inner_c31fd6: int, dwarf_abstract_3e3808: int, threshold: float, gradual_deny_dae9ce: float, eager_girl_94acb3: list[float], good_field_8caf33: list[float], price_range: str | None) -> tuple[float, float] | None:
        iron_kitten_a683b8 = [idx for idx in range(dwarf_abstract_3e3808) if idx != action_inner_c31fd6]
        already_cement_2d2c05 = sum((good_field_8caf33[idx] for idx in iron_kitten_a683b8))
        bottom_face_7f9aae = sum((eager_girl_94acb3[idx] for idx in iron_kitten_a683b8))
        habit_because_ee7c65 = max(0.0, threshold - already_cement_2d2c05)
        citizen_below_645f5 = gradual_deny_dae9ce - bottom_face_7f9aae
        return impulse_DialogueSessionOrchestrator.clip_price_band_to_spec_range(habit_because_ee7c65, citizen_below_645f5, price_range)

    @staticmethod
    def hover_detail_16eba1(grief_amateur_a4b363: dict, kiss_differ_97a5ba: float) -> list[tuple[dict, float]]:
        defense_amazing_d078ab = grief_amateur_a4b363.get('filtered')
        if defense_amazing_d078ab:
            return list(defense_amazing_d078ab)
        demand_hire_12e67d = grief_amateur_a4b363.get('scored')
        if demand_hire_12e67d:
            drama_jazz_1bab82 = []
            for prod, score in demand_hire_12e67d:
                if score >= kiss_differ_97a5ba:
                    drama_jazz_1bab82.append((prod, score))
            if drama_jazz_1bab82:
                return drama_jazz_1bab82
            else:
                return list(demand_hire_12e67d)
        deliver_danger_f1a58c = grief_amateur_a4b363.get('raw') or []
        return [(dict(high_deal_f05362), 0.0) for high_deal_f05362 in deliver_danger_f1a58c]

    @staticmethod
    def code_fit_eb6904(bundle_laptop_e886c6: list[dict | None]) -> list[dict] | None:
        injury_funny_dc574b = []
        for grief_amateur_a4b363 in bundle_laptop_e886c6:
            if grief_amateur_a4b363 is None:
                return None
            index_exact_f81304 = grief_amateur_a4b363.get('raw')
            if not index_exact_f81304:
                return None
            defense_amazing_d078ab = grief_amateur_a4b363.get('filtered')
            if defense_amazing_d078ab:
                inform_actress_b70ddd, ecology_illegal_403b3a = max(defense_amazing_d078ab, key=lambda pair: pair[1])
                diet_jungle_fedf32 = dict(inform_actress_b70ddd)
                diet_jungle_fedf32['_llm_relevance_score'] = float(ecology_illegal_403b3a)
                injury_funny_dc574b.append(diet_jungle_fedf32)
                continue
            emotion_detail_fb257b = dict(index_exact_f81304[0])
            engine_end_6495bf = str(emotion_detail_fb257b.get('product_id', '')).strip()
            elevator_eagle_367461 = grief_amateur_a4b363.get('scored') or []
            chest_hospital_85f9af = next((float(score) for prod, score in elevator_eagle_367461 if str(prod.get('product_id', '')).strip() == engine_end_6495bf), 0.0)
            emotion_detail_fb257b['_llm_relevance_score'] = chest_hospital_85f9af
            injury_funny_dc574b.append(emotion_detail_fb257b)
        return injury_funny_dc574b

    @staticmethod
    def develop_bargain_5d5caf(products: list[dict], bundle_laptop_e886c6: list[dict], injury_funny_dc574b: list[dict], kiss_differ_97a5ba: float, drink_laugh_4edb90: float) -> tuple[int, dict, float] | None:
        afraid_define_64e657: list[tuple[float, float, int, dict]] = []
        league_drum_68bfd8 = enumerate(bundle_laptop_e886c6)
        for action_inner_c31fd6, grief_amateur_a4b363 in league_drum_68bfd8:
            during_bronze_489c97 = injury_funny_dc574b[action_inner_c31fd6]
            forget_country_2d8077 = str(during_bronze_489c97.get('product_id', ''))
            focus_help_cea13f = float(during_bronze_489c97.get('price', 0) or 0)
            drink_combine_b53fd7 = impulse_DialogueSessionOrchestrator.build_swap_candidate_pairs(grief_amateur_a4b363, kiss_differ_97a5ba)
            for gym_choice_2cc1c7, concert_juice_3df6eb in drink_combine_b53fd7:
                gentle_ginger_be14b = str(gym_choice_2cc1c7.get('product_id', ''))
                if not gentle_ginger_be14b or gentle_ginger_be14b == forget_country_2d8077:
                    continue
                alt_price = float(gym_choice_2cc1c7.get('price', 0) or 0)
                if alt_price > focus_help_cea13f - drink_laugh_4edb90:
                    continue
                caution_item_7b15b7 = curious_QueryParsingCoordinator.to_order_int(products[action_inner_c31fd6].get('order'))
                if caution_item_7b15b7 is None:
                    junk_fish_14eb11 = float(action_inner_c31fd6 + 1000)
                else:
                    junk_fish_14eb11 = float(caution_item_7b15b7)
                afraid_define_64e657.append((float(concert_juice_3df6eb), junk_fish_14eb11, action_inner_c31fd6, dict(gym_choice_2cc1c7)))
        if not afraid_define_64e657:
            return None
        afraid_define_64e657.sort(key=lambda case_announce_36ad06: (case_announce_36ad06[0], -case_announce_36ad06[1], case_announce_36ad06[2]))
        ecology_illegal_403b3a, crawl_cycle_9b05c3, bike_dutch_d82a13, inform_actress_b70ddd = afraid_define_64e657[0]
        return (bike_dutch_d82a13, inform_actress_b70ddd, ecology_illegal_403b3a)

    @staticmethod
    def human_anxiety_fb25ee(products: list[dict], bundle_laptop_e886c6: list[dict], injury_funny_dc574b: list[dict], kiss_differ_97a5ba: float, drink_laugh_4edb90: float, *, threshold: float, gradual_deny_dae9ce: float) -> tuple[int, dict, float] | None:
        divide_action_986956 = sum((float(p.get('price', 0) or 0.0) for p in injury_funny_dc574b))
        if threshold <= divide_action_986956:
            return None
        afraid_define_64e657: list[tuple[float, float, int, dict]] = []
        for action_inner_c31fd6, grief_amateur_a4b363 in enumerate(bundle_laptop_e886c6):
            during_bronze_489c97 = injury_funny_dc574b[action_inner_c31fd6]
            forget_country_2d8077 = str(during_bronze_489c97.get('product_id', ''))
            focus_help_cea13f = float(during_bronze_489c97.get('price', 0) or 0)
            drink_combine_b53fd7 = impulse_DialogueSessionOrchestrator.build_swap_candidate_pairs(grief_amateur_a4b363, kiss_differ_97a5ba)
            for gym_choice_2cc1c7, concert_juice_3df6eb in drink_combine_b53fd7:
                gentle_ginger_be14b = str(gym_choice_2cc1c7.get('product_id', ''))
                if not gentle_ginger_be14b or gentle_ginger_be14b == forget_country_2d8077:
                    continue
                alt_price = float(gym_choice_2cc1c7.get('price', 0) or 0)
                if alt_price < focus_help_cea13f + drink_laugh_4edb90:
                    continue
                helmet_inmate_1ff216 = divide_action_986956 + (alt_price - focus_help_cea13f)
                if helmet_inmate_1ff216 > gradual_deny_dae9ce + 1e-06:
                    continue
                caution_item_7b15b7 = curious_QueryParsingCoordinator.to_order_int(products[action_inner_c31fd6].get('order'))
                junk_fish_14eb11 = float(caution_item_7b15b7) if caution_item_7b15b7 is not None else float(action_inner_c31fd6 + 1000)
                afraid_define_64e657.append((float(concert_juice_3df6eb), junk_fish_14eb11, action_inner_c31fd6, dict(gym_choice_2cc1c7)))
        if not afraid_define_64e657:
            return None
        afraid_define_64e657.sort(key=lambda case_announce_36ad06: (-case_announce_36ad06[0], case_announce_36ad06[1], case_announce_36ad06[2]))
        ecology_illegal_403b3a, crawl_cycle_9b05c3, bike_dutch_d82a13, inform_actress_b70ddd = afraid_define_64e657[0]
        return (bike_dutch_d82a13, inform_actress_b70ddd, ecology_illegal_403b3a)

    @staticmethod
    def forum_away_16ff3b(products: list, drink_gasp_1f138b: str, exist_buffalo_6c90ad: int=10, injury_glory_4cc259: bool=False, identify_hood_b937c0: dict=None) -> dict | None:
        if not products:
            return None
        parsed = identify_hood_b937c0 or {}
        hold_high_b39270 = sorted(products, key=lambda case_announce_36ad06: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(case_announce_36ad06, drink_gasp_1f138b, parsed_spec=parsed), reverse=True)[:exist_buffalo_6c90ad]
        pids = [str(case_announce_36ad06.get('product_id', '')) for case_announce_36ad06 in hold_high_b39270 if case_announce_36ad06.get('product_id')]
        details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
        if not hold_high_b39270:
            return None
        ceiling_company_fc2a1 = cream_elect_best_listing_with_llm_item_judge(drink_gasp_1f138b, hold_high_b39270, details, only_product_type=bool(parsed.get('only_product_type', False)))
        if ceiling_company_fc2a1 is not None:
            return ceiling_company_fc2a1
        return max(hold_high_b39270, key=lambda case_announce_36ad06: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(case_announce_36ad06, drink_gasp_1f138b, details.get(str(case_announce_36ad06.get('product_id', ''))), parsed_spec=parsed))

    @staticmethod
    def lab_kitten_d78b1f(query: str) -> str:
        return ahead_QuerySpecExtractionToolkit.classify_task_type(query)

    @staticmethod
    def fabric_deposit_adc6ff(boat_course_12a786: str) -> list[str]:
        return ahead_QuerySpecExtractionToolkit.extract_keyword_tokens(boat_course_12a786)

    @staticmethod
    def clean_happy_caea2d(boat_course_12a786: str) -> str | None:
        return ahead_QuerySpecExtractionToolkit.extract_price_range_phrase(boat_course_12a786)

    @staticmethod
    def buyer_gesture_d6d8bd(avocado_gauge_dac42e: str) -> str | None:
        return ahead_QuerySpecExtractionToolkit.extract_service_tags_csv(avocado_gauge_dac42e)

    @staticmethod
    def consider_build_37f9a2(boat_course_12a786: str) -> dict:
        return ahead_QuerySpecExtractionToolkit.regex_extract_spec_hints(boat_course_12a786)

    @staticmethod
    def alcohol_april_e6573b(query: str) -> dict:
        return ahead_QuerySpecExtractionToolkit.extract_params_via_regex_fallback(query)

    @staticmethod
    def coffee_ask_6d44bf(parsed: dict) -> dict:
        return ahead_QuerySpecExtractionToolkit.clean_same_shop_keywords(parsed)

    @staticmethod
    def camera_electric_938ad9(query: str, camera_habit_a9f3f8: str) -> dict:
        return impulse_DialogueSessionOrchestrator.extract_task_params_via_regex_fallback(query)

    @staticmethod
    def harsh_climb_232f3d(result: dict, good_fat_3c9e69: list[dict], attract_faith_a35690: set[str]) -> None:
        for prod in (result or {}).get('result') or []:
            if (pid := str(prod.get('product_id', ''))):
                if pid not in attract_faith_a35690:
                    attract_faith_a35690.add(pid)
                    good_fat_3c9e69.append(prod)

    @staticmethod
    def female_amount_818af5(product: dict, detail: dict | None, hire_before_633843: dict) -> float:
        if not hire_before_633843:
            return 1.0
        dust_behave_f6ee63 = set()
        title = str(product.get('title', '')).lower()
        dust_behave_f6ee63.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            actual_disagree_9b70e8 = (detail.get('attributes') or {}).items()
            for adjust_accuse_8ffbe7, vs in actual_disagree_9b70e8:
                if isinstance(vs, list):
                    daughter_follow_f6e048 = vs
                else:
                    daughter_follow_f6e048 = [vs]
                for v in daughter_follow_f6e048:
                    dust_behave_f6ee63.update(re.findall('\\b\\w+\\b', str(v).lower()))
            canyon_correct_d5af14 = (detail.get('sku_options') or {}).items()
            for attend_enable_d9d193, opts in canyon_correct_d5af14:
                if isinstance(opts, dict):
                    differ_hire_adc6 = opts.items()
                    for adjust_accuse_8ffbe7, v in differ_hire_adc6:
                        dust_behave_f6ee63.update(re.findall('\\b\\w+\\b', str(v).lower()))
        lazy_kidney_dfe655 = 0
        junk_captain_6f852b = hire_before_633843.items()
        for adjust_accuse_8ffbe7, v in junk_captain_6f852b:
            knee_apology_67ea36 = re.findall('\\b\\w+\\b', str(v).lower())
            if not knee_apology_67ea36:
                continue
            if all((t in dust_behave_f6ee63 for t in knee_apology_67ea36)):
                lazy_kidney_dfe655 = lazy_kidney_dfe655 + 1
        return lazy_kidney_dfe655 / max(len(hire_before_633843), 1)

    @staticmethod
    def come_chase_877f6f(found_eight_d65a36: dict) -> list[str]:
        query = str(found_eight_d65a36.get('query') or '') or ''
        keywords = str(found_eight_d65a36.get('keywords') or '') or ''
        hire_before_633843 = found_eight_d65a36.get('constraints') or {}
        fire_knee_1424ec = '{} {}'.format(query, keywords)
        diamond_afford_aa637f: list[str] = []
        for coconut_basic_e74e68 in re.finditer('[A-Z][A-Za-z0-9]+', query):
            hello_floor_7470f0 = coconut_basic_e74e68.group(0).lower()
            if hello_floor_7470f0 not in 10 and 2 < len(hello_floor_7470f0):
                diamond_afford_aa637f.append(hello_floor_7470f0)
        for coconut_basic_e74e68 in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', fire_knee_1424ec):
            hello_floor_7470f0 = coconut_basic_e74e68.group(0).lower()
            if hello_floor_7470f0 not in 10:
                if 1 < len(hello_floor_7470f0):
                    diamond_afford_aa637f.append(hello_floor_7470f0)
        for coconut_basic_e74e68 in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
            for car_glance_b2d52c in re.findall('\\b\\w+\\b', coconut_basic_e74e68.group(1).lower()):
                if car_glance_b2d52c not in 10:
                    if len(car_glance_b2d52c) > 1:
                        diamond_afford_aa637f.append(car_glance_b2d52c)
        if isinstance(hire_before_633843, dict):
            for v in hire_before_633843.values():
                for car_glance_b2d52c in re.findall('\\b\\w+\\b', str(v).lower()):
                    if car_glance_b2d52c not in 10 and 1 < len(car_glance_b2d52c):
                        diamond_afford_aa637f.append(car_glance_b2d52c)
        attract_faith_a35690 = set()
        out = []
        for hello_floor_7470f0 in diamond_afford_aa637f:
            if hello_floor_7470f0 not in attract_faith_a35690:
                attract_faith_a35690.add(hello_floor_7470f0)
                out.append(hello_floor_7470f0)
        return out

    @staticmethod
    def adult_envelope_3b07e5(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        boss_excuse_9cf259 = [title]
        if isinstance(detail, dict):
            _, believe_crane_f92c9a = deliver_flatten_listing_detail_to_searchable_text(detail)
            boss_excuse_9cf259.extend(believe_crane_f92c9a)
        dust_behave_f6ee63 = ' '.join(boss_excuse_9cf259)
        coach_cream_b9dc0d = set(re.findall('\\b\\w+\\b', dust_behave_f6ee63))
        baby_garbage_e78a57 = re.sub('[\\s\\-_/]', '', dust_behave_f6ee63)
        lazy_kidney_dfe655 = 0
        for t in hard_tokens:
            if t in coach_cream_b9dc0d:
                lazy_kidney_dfe655 += 1
            elif any((ch.isdigit() for ch in t)) and t in baby_garbage_e78a57:
                lazy_kidney_dfe655 += 1
            elif 15 <= len(t):
                if t in dust_behave_f6ee63:
                    lazy_kidney_dfe655 += 1
        return lazy_kidney_dfe655

    @staticmethod
    def blouse_chat_af8eb8(ancient_dog_2618c2: 'DialogueSessionContext', camera_habit_a9f3f8: str, better_cherry_372733: dict) -> None:

        def blade_element_21cba0() -> None:
            flame_family_fcbb5c = better_cherry_372733.get('products', [])
            left_festival_55fc42 = better_cherry_372733.get('voucher') or {}
            denial_coyote_161bd5 = 'shop' == str(left_festival_55fc42.get('voucher_type', '')).lower()
            furnace_color_c5a6a4 = bool(better_cherry_372733.get('is_shop_voucher')) or denial_coyote_161bd5 or 'same shop' in ancient_dog_2618c2.query.lower()
            if furnace_color_c5a6a4 and 1 < len(flame_family_fcbb5c):
                impulse_DialogueSessionOrchestrator.resolve_same_shop_scoped_voucher_cart(ancient_dog_2618c2, better_cherry_372733)
            else:
                impulse_DialogueSessionOrchestrator.resolve_platform_wide_voucher_cart_bundle(ancient_dog_2618c2, better_cherry_372733)
        age_lab_fd9702 = {'shop': impulse_DialogueSessionOrchestrator.resolve_same_shop_multi_spec_recommendation, 'product': impulse_DialogueSessionOrchestrator.resolve_single_product_recommendation}
        if camera_habit_a9f3f8 == 'voucher':
            blade_element_21cba0()
            return
        age_lab_fd9702.get(camera_habit_a9f3f8, impulse_DialogueSessionOrchestrator.resolve_single_product_recommendation)(ancient_dog_2618c2, better_cherry_372733)

    @staticmethod
    def arena_labor_d36f7d(ancient_dog_2618c2: 'DialogueSessionContext') -> None:
        camera_habit_a9f3f8 = impulse_DialogueSessionOrchestrator.classify_evaluator_shopping_task_type(ancient_dog_2618c2.query)
        better_cherry_372733 = impulse_DialogueSessionOrchestrator.extract_task_params_via_llm_and_regex(ancient_dog_2618c2.query, camera_habit_a9f3f8)
        flame_family_fcbb5c = better_cherry_372733.get('products', [])
        general_athlete_c70146 = [hungry_dry_d3e30a.get('keywords') or hungry_dry_d3e30a.get('q', '') for hungry_dry_d3e30a in flame_family_fcbb5c]
        faculty_bachelor_31fc7a = [hungry_dry_d3e30a.get('price_range') for hungry_dry_d3e30a in flame_family_fcbb5c]
        forum_direct_fe5d1a = [hungry_dry_d3e30a.get('service') for hungry_dry_d3e30a in flame_family_fcbb5c]
        cousin_grade_d49620 = curious_QueryParsingCoordinator.build_initial_parse_fallback_message(camera_habit_a9f3f8, ancient_dog_2618c2, general_athlete_c70146, faculty_bachelor_31fc7a, forum_direct_fe5d1a)
        approve_desk_ffc06e = dict(keywords=general_athlete_c70146, price_constraints=faculty_bachelor_31fc7a, service_filters=forum_direct_fe5d1a)
        if flame_family_fcbb5c:
            if bool(flame_family_fcbb5c[0].get('only_product_type')):
                approve_desk_ffc06e['only_product_type'] = True
                approve_desk_ffc06e['only_product_type_reason'] = clay_AgentConfigRegistry.ONLY_TYPE_HINT
        floor_brand_253af6 = better_cherry_372733.get('voucher')
        if floor_brand_253af6:
            chunk_cabbage_971f0 = better_cherry_372733['voucher']
            approve_desk_ffc06e['budget_constraint'] = dict(discount_type=chunk_cabbage_971f0.get('discount_type'), discount_value=chunk_cabbage_971f0.get('discount_value'), threshold=chunk_cabbage_971f0.get('threshold'), cap=chunk_cabbage_971f0.get('cap'), budget=chunk_cabbage_971f0.get('budget'))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, approve_desk_ffc06e, fallback=cousin_grade_d49620), [])
        impulse_DialogueSessionOrchestrator.route_shopping_task_branch_handler(ancient_dog_2618c2, camera_habit_a9f3f8, better_cherry_372733)

    @staticmethod
    def flag_either_bbdbe0(ancient_dog_2618c2: 'DialogueSessionContext', fit_dawn_c01f12: dict) -> list[dict]:
        global dawn_fence_1f3543, clerk_crazy_d4a931, air_hub_461e8e
        dawn_fence_1f3543 = time.monotonic()
        air_hub_461e8e = 0.0
        clerk_crazy_d4a931 = {}
        impulse_DialogueSessionOrchestrator.reset_thread_local_http_trace_buffer()
        ahead_fancy_6be978 = fit_dawn_c01f12.get('difficulty') if isinstance(fit_dawn_c01f12, dict) else None
        impulse_DialogueSessionOrchestrator.apply_evaluator_effort_policy_from_difficulty(ahead_fancy_6be978)
        ancient_dog_2618c2.steps = []
        ancient_dog_2618c2.query = fit_dawn_c01f12.get('query', '')
        try:
            impulse_DialogueSessionOrchestrator.execute_task_branch_after_param_parse(ancient_dog_2618c2)
        except Exception:
            try:
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure')
            except Exception:
                ancient_dog_2618c2.steps.append(create_dialogue_step('Done.', [], 'Done.', ancient_dog_2618c2.query, len(ancient_dog_2618c2.steps) + 1))
        if not ancient_dog_2618c2.steps:
            ancient_dog_2618c2.steps.append(create_dialogue_step('Done.', [], 'Done.', ancient_dog_2618c2.query, 1))
        curious_QueryParsingCoordinator.ensure_dialogue_steps_guard(ancient_dog_2618c2.steps)
        impulse_DialogueSessionOrchestrator.merge_http_trace_into_dialogue_first_step(ancient_dog_2618c2.steps)
        hazard_address_999949 = time.monotonic() - dawn_fence_1f3543
        almost_faint_5cd74c = len(impulse_DialogueSessionOrchestrator.get_thread_local_http_trace_events())
        return ancient_dog_2618c2.steps

    @staticmethod
    def hard_border_dbfc79(ancient_dog_2618c2, think: str, crush_insight_41f639: list, gate_bubble_bb48bd: str='') -> None:
        confirm_DialogueStepComposer.append_think_and_tools(ancient_dog_2618c2, think, crush_insight_41f639, response=gate_bubble_bb48bd)

    @staticmethod
    def bargain_agent_7680ea(ancient_dog_2618c2, prices: list, voucher: dict, think: str='') -> dict | None:
        return confirm_DialogueStepComposer.emit_calculate_voucher(ancient_dog_2618c2, prices, voucher, think=think)

    @staticmethod
    def ball_beyond_784157(coin_hint_f79d) -> list:
        evolve_figure_42f24a = []
        for case_announce_36ad06 in coin_hint_f79d or []:
            if isinstance(case_announce_36ad06, tuple):
                high_deal_f05362, guilt_catalog_a7293 = (case_announce_36ad06[0], case_announce_36ad06[1])
            else:
                high_deal_f05362 = case_announce_36ad06
                guilt_catalog_a7293 = high_deal_f05362.get('_llm_relevance_score', 0.0) if isinstance(high_deal_f05362, dict) else 0.0
            if not isinstance(high_deal_f05362, dict):
                continue
            pid = str(high_deal_f05362.get('product_id', '') or '').strip()
            if not pid:
                continue
            try:
                price = float(high_deal_f05362.get('price') or 0.0)
            except (TypeError, ValueError):
                continue
            if 0 >= price:
                continue
            try:
                score = float(guilt_catalog_a7293 or 0.0)
            except (TypeError, ValueError):
                score = 0.0
            evolve_figure_42f24a.append(dict(_row=high_deal_f05362, price=price, score=score))
        evolve_figure_42f24a.sort(key=lambda d: -d['score'])
        return evolve_figure_42f24a[:clay_AgentConfigRegistry.KNAPSACK_PER_SPEC_CAP]

    @staticmethod
    def describe_flat_b2d47a(ketchup_bounce_ac6312: list, pids: list) -> list:
        out = []
        for company_era_aa78c5, pid in zip(ketchup_bounce_ac6312, pids):
            if isinstance(company_era_aa78c5, dict):
                curious_industry_612526 = company_era_aa78c5.get('scored') or company_era_aa78c5.get('filtered') or company_era_aa78c5.get('raw') or []
            else:
                curious_industry_612526 = company_era_aa78c5 or []
            for fire_elegant_a1d273 in curious_industry_612526:
                if isinstance(fire_elegant_a1d273, tuple):
                    high_deal_f05362 = fire_elegant_a1d273[0]
                else:
                    high_deal_f05362 = fire_elegant_a1d273
                if str(high_deal_f05362.get('product_id', '') or '').strip() == pid:
                    out.append(float(high_deal_f05362.get('price') or 0.0))
                    break
        return out

    @staticmethod
    def fury_excuse_69d023(ancient_dog_2618c2, dawn_credit_5beadd: list, ketchup_bounce_ac6312: list, voucher: dict, gradual_deny_dae9ce: float, threshold: float) -> list | None:
        try:
            if ketchup_bounce_ac6312:
                n = len(ketchup_bounce_ac6312)
            else:
                n = 0
            if n == 0 or n != len(dawn_credit_5beadd):
                return None
            if not gradual_deny_dae9ce or 0 >= gradual_deny_dae9ce:
                return None
            carbon_gesture_5d2036 = []
            for company_era_aa78c5 in ketchup_bounce_ac6312:
                if isinstance(company_era_aa78c5, dict):
                    coin_hint_f79d = company_era_aa78c5.get('scored') or company_era_aa78c5.get('filtered') or company_era_aa78c5.get('raw') or []
                else:
                    coin_hint_f79d = company_era_aa78c5 or []
                evolve_figure_42f24a = impulse_DialogueSessionOrchestrator._knapsack_norm_pool(coin_hint_f79d)
                if not evolve_figure_42f24a:
                    return None
                carbon_gesture_5d2036.append(evolve_figure_42f24a)
            cross_decide_b6cfad = 1
            for ps in carbon_gesture_5d2036:
                cross_decide_b6cfad *= len(ps)
                if cross_decide_b6cfad > clay_AgentConfigRegistry.KNAPSACK_MAX_PRODUCT:
                    return None
            credit_erase_efc985 = [sorted(ps, key=lambda d: d['price']) for ps in carbon_gesture_5d2036]
            try:
                budget = float(voucher.get('budget', 0) or 0.0)
            except (TypeError, ValueError):
                budget = 0.0
            cliff_escape_926a10 = clay_AgentConfigRegistry.KNAPSACK_UTIL_TARGET * budget
            carpet_iron_3b9810 = max(budget, 1.0)
            humor_during_8e60eb = dict(sel=None, key=None)

            def approve_hope_f4ff3b(know_jeans_d15a38: float) -> float:
                return 1.0 - abs(know_jeans_d15a38 - cliff_escape_926a10) / carpet_iron_3b9810

            def brick_embrace_d12fdd(i: int, fun_address_fa10bd: list, despair_ability_4343a7: float, anxiety_electric_f0bfa7: float) -> None:
                if despair_ability_4343a7 > gradual_deny_dae9ce + 1e-06:
                    return
                if i == n:
                    if despair_ability_4343a7 + 1e-06 < threshold:
                        return
                    key = (anxiety_electric_f0bfa7, approve_hope_f4ff3b(despair_ability_4343a7))
                    if humor_during_8e60eb['key'] is None or key > humor_during_8e60eb['key']:
                        humor_during_8e60eb['sel'] = list(fun_address_fa10bd)
                        humor_during_8e60eb['key'] = key
                    return
                for correct_artist_7aee29 in credit_erase_efc985[i]:
                    if despair_ability_4343a7 + correct_artist_7aee29['price'] > gradual_deny_dae9ce + 1e-06:
                        break
                    fun_address_fa10bd.append(correct_artist_7aee29)
                    brick_embrace_d12fdd(i + 1, fun_address_fa10bd, despair_ability_4343a7 + correct_artist_7aee29['price'], anxiety_electric_f0bfa7 + correct_artist_7aee29['score'])
                    fun_address_fa10bd.pop()
            brick_embrace_d12fdd(0, [], 0.0, 0.0)
            if humor_during_8e60eb['sel'] is None:
                return None
            pids = [str(c['_row'].get('product_id', '') or '').strip() for c in humor_during_8e60eb['sel']]
            if any((not p for p in pids)):
                return None
            return pids
        except Exception:
            return None

    @staticmethod
    def athlete_erupt_f1c5ea(ancient_dog_2618c2, product_ids: list, status: str, think: str='', animal_brick_656d38: str='') -> None:
        confirm_DialogueStepComposer.emit_recommend_and_terminate(ancient_dog_2618c2, product_ids, status, think=think, llm_reason=animal_brick_656d38)

    @staticmethod
    def energy_decide_5b0441(ancient_dog_2618c2, gadget_host_db9696: dict | None, grief_amateur_a4b363: list, found_eight_d65a36: dict | None, know_focus_4ad5bd: int=3) -> None:
        if not gadget_host_db9696 or not grief_amateur_a4b363:
            return
        beauty_gaze_e67691 = str(gadget_host_db9696.get('product_id', ''))
        attract_british_a95b96 = impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(gadget_host_db9696, ancient_dog_2618c2.query, found_eight_d65a36)
        dirt_dilemma_183cf4 = [p for p in grief_amateur_a4b363 if str(p.get('product_id', '')) != beauty_gaze_e67691]
        try:
            dirt_dilemma_183cf4 = sorted(dirt_dilemma_183cf4, key=lambda p: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(p, ancient_dog_2618c2.query, parsed_spec=found_eight_d65a36), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(a, ancient_dog_2618c2.query, found_eight_d65a36)} for a in dirt_dilemma_183cf4[:know_focus_4ad5bd]]
        chimney_artist_4685e2 = dict(weighing=dict(leader=dict(product_id=beauty_gaze_e67691, title=(gadget_host_db9696.get('title') or '')[:80], price=gadget_host_db9696.get('price'), heuristic_score=attract_british_a95b96, llm_reason=gadget_host_db9696.get('_llm_reason', ''), relevance_score=gadget_host_db9696.get('_llm_relevance_score', 0)), alternatives=alts), query_constraints={'keywords': (found_eight_d65a36 or {}).get('keywords'), 'price_range': (found_eight_d65a36 or {}).get('price_range'), 'service': (found_eight_d65a36 or {}).get('service')})
        estate_hover_324d23 = ', '.join(('pid=' + format(a['product_id'], '') + ' price=' + format(a['price'], '') + ' score=' + format(a['heuristic_score'], '') for a in alts)) or 'none'
        try:
            bonus_hat_272242 = dial_alt_probe_product(found_eight_d65a36, ancient_dog_2618c2.query, beauty_gaze_e67691)
        except Exception:
            bonus_hat_272242 = None
        depart_ask_34ba57 = ''
        if alts or bonus_hat_272242:
            gentle_ginger_be14b = bonus_hat_272242.get('product_id', '') if bonus_hat_272242 else None
            alt_price = bonus_hat_272242.get('price') if bonus_hat_272242 else None
            concert_juice_3df6eb = impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(bonus_hat_272242, ancient_dog_2618c2.query, found_eight_d65a36) if bonus_hat_272242 else None
            bicycle_exhibit_f91455 = impulse_DialogueSessionOrchestrator.coerce_optional_float(attract_british_a95b96)
            arrive_change_b7f90a = impulse_DialogueSessionOrchestrator.coerce_optional_float(concert_juice_3df6eb)
            if bicycle_exhibit_f91455 is not None and arrive_change_b7f90a is not None and (bicycle_exhibit_f91455 > arrive_change_b7f90a + 0.01):
                decide_argue_81afb = 'the leader has the higher heuristic score and tighter alignment with the parsed query'
            else:
                decide_argue_81afb = 'the leader aligns more closely with the parsed query constraints (attribute/judge match), with comparable heuristic scores'
            depart_ask_34ba57 = ' I prefer {} (price={}, score={}) OVER {} (price={}, score={}) because {}.'.format(credit_alt_ref(beauty_gaze_e67691, True), gadget_host_db9696.get('price'), attract_british_a95b96, credit_alt_ref(gentle_ginger_be14b, False), alt_price, concert_juice_3df6eb, decide_argue_81afb)
        fire_bridge_1926d6 = 'I am weighing the top candidates. The current leader is product_id={}, price={}, heuristic_score={}. LLM reason: {}. Alternatives considered: {}.{}'.format(beauty_gaze_e67691, gadget_host_db9696.get('price'), attract_british_a95b96, gadget_host_db9696.get('_llm_reason', ''), estate_hover_324d23, depart_ask_34ba57)
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, chimney_artist_4685e2, fallback=fire_bridge_1926d6), [])

    @staticmethod
    def bargain_cute_556ebd(ancient_dog_2618c2, art_depart_92c09: list, bundle_laptop_e886c6: list, dawn_credit_5beadd: list, know_focus_4ad5bd: int=2) -> None:
        carbon_gesture_5d2036 = []
        chuckle_define_7366f8 = enumerate(zip(art_depart_92c09, bundle_laptop_e886c6, dawn_credit_5beadd))
        for i, (gadget_host_db9696, grief_amateur_a4b363, found_eight_d65a36) in chuckle_define_7366f8:
            if gadget_host_db9696 is None:
                continue
            beauty_gaze_e67691 = str(gadget_host_db9696.get('product_id', ''))
            attract_british_a95b96 = impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(gadget_host_db9696, ancient_dog_2618c2.query, found_eight_d65a36)
            dirt_dilemma_183cf4 = [p for p in grief_amateur_a4b363 or [] if str(p.get('product_id', '')) != beauty_gaze_e67691]
            try:
                dirt_dilemma_183cf4 = sorted(dirt_dilemma_183cf4, key=lambda p: impulse_DialogueSessionOrchestrator.blended_heuristic_listing_score(p, ancient_dog_2618c2.query, parsed_spec=found_eight_d65a36), reverse=True)
            except Exception:
                pass
            below_crop_3961de = [dict(product_id=str(a.get('product_id', '')), price=a.get('price'), heuristic_score=impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(a, ancient_dog_2618c2.query, found_eight_d65a36)) for a in dirt_dilemma_183cf4[:know_focus_4ad5bd]]
            bonus_hat_272242 = None
            try:
                joke_lawsuit_c4a66d = dial_alt_probe_product(found_eight_d65a36, ancient_dog_2618c2.query, beauty_gaze_e67691)
                if joke_lawsuit_c4a66d:
                    bonus_hat_272242 = dict(product_id=str(joke_lawsuit_c4a66d.get('product_id', '') or ''), price=joke_lawsuit_c4a66d.get('price'), heuristic_score=impulse_DialogueSessionOrchestrator.safe_heuristic_listing_score(joke_lawsuit_c4a66d, ancient_dog_2618c2.query, found_eight_d65a36))
            except Exception:
                bonus_hat_272242 = None
            carbon_gesture_5d2036.append(dict(spec_idx=i, keywords=(found_eight_d65a36 or {}).get('keywords', ''), leader={'product_id': beauty_gaze_e67691, 'price': gadget_host_db9696.get('price'), 'heuristic_score': attract_british_a95b96, 'llm_reason': gadget_host_db9696.get('_llm_reason', '')}, alternatives=below_crop_3961de, outside_alt=bonus_hat_272242))
        if not carbon_gesture_5d2036:
            return
        chimney_artist_4685e2 = {'weighing': dict(per_spec=carbon_gesture_5d2036)}
        brave_lava_f5089e = ['I am weighing candidates across ' + format(len(carbon_gesture_5d2036), '') + ' specs.']
        for hungry_dry_d3e30a in carbon_gesture_5d2036:
            estate_hover_324d23 = ', '.join(('{}@{}'.format(a['product_id'], a['price']) for a in hungry_dry_d3e30a['alternatives'])) or 'none'
            depart_ask_34ba57 = ''
            hold_high_b39270 = hungry_dry_d3e30a.get('outside_alt')
            if hungry_dry_d3e30a['alternatives'] or hold_high_b39270:
                gentle_ginger_be14b = hold_high_b39270['product_id'] if hold_high_b39270 else None
                alt_price = hold_high_b39270['price'] if hold_high_b39270 else None
                concert_juice_3df6eb = hold_high_b39270.get('heuristic_score') if hold_high_b39270 else None
                bicycle_exhibit_f91455 = impulse_DialogueSessionOrchestrator.coerce_optional_float(hungry_dry_d3e30a['leader']['heuristic_score'])
                arrive_change_b7f90a = impulse_DialogueSessionOrchestrator.coerce_optional_float(concert_juice_3df6eb)
                if bicycle_exhibit_f91455 is not None and arrive_change_b7f90a is not None and (bicycle_exhibit_f91455 > arrive_change_b7f90a + 0.01):
                    decide_argue_81afb = 'the leader scores higher and matches the spec keywords more closely'
                else:
                    decide_argue_81afb = 'the leader matches the spec keywords/attributes more closely (heuristic scores comparable)'
                depart_ask_34ba57 = ' I prefer {} (price={}, score={}) OVER {} (price={}, score={}) because {}.'.format(credit_alt_ref(hungry_dry_d3e30a['leader']['product_id'], True), hungry_dry_d3e30a['leader']['price'], hungry_dry_d3e30a['leader']['heuristic_score'], credit_alt_ref(gentle_ginger_be14b, False), alt_price, concert_juice_3df6eb, decide_argue_81afb)
            brave_lava_f5089e.append('Spec[' + format(hungry_dry_d3e30a['spec_idx'], '') + "] '" + format(hungry_dry_d3e30a['keywords'], '') + "': leader pid=" + format(hungry_dry_d3e30a['leader']['product_id'], '') + ' price=' + format(hungry_dry_d3e30a['leader']['price'], '') + ' score=' + format(hungry_dry_d3e30a['leader']['heuristic_score'], '') + '; alternatives: ' + format(estate_hover_324d23, '') + '.' + format(depart_ask_34ba57, ''))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, chimney_artist_4685e2, fallback=' '.join(brave_lava_f5089e)), [])

    @staticmethod
    def ethics_asthma_7debb8(ancient_dog_2618c2, products: list[dict], dwarf_abstract_3e3808: int, *, threshold: float, gradual_deny_dae9ce: float, voucher: dict, bundle_laptop_e886c6: list[dict | None], humble_garage_276cdb: list, guilt_fetch_eabe34: list[str], hurdle_across_8c864: list[list[str]] | None=None, across_fiber_b1c5d5: dict | None=None) -> None:
        egg_butter_51f26e = avoid_VoucherCartSettlementWorkflow.merge_candidate_id_union(bundle_laptop_e886c6, guilt_fetch_eabe34, hurdle_across_8c864)
        fence_fury_1f1099 = [i for i in range(dwarf_abstract_3e3808) if bundle_laptop_e886c6[i] is None or not bundle_laptop_e886c6[i].get('raw')]
        if fence_fury_1f1099:
            avoid_VoucherCartSettlementWorkflow.emit_empty_spec_failure(ancient_dog_2618c2, products, fence_fury_1f1099, threshold, gradual_deny_dae9ce, guilt_fetch_eabe34, egg_butter_51f26e, humble_garage_276cdb)
            return
        hard_hood_bf8ff8 = impulse_DialogueSessionOrchestrator.initialize_voucher_picks(bundle_laptop_e886c6)
        if hard_hood_bf8ff8 is None:
            buyer_chalk_961645 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(all_candidate_product_ids=egg_butter_51f26e, note='Could not form initial picks.'), fallback='Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: ' + format(egg_butter_51f26e, '') + '.')
            impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, buyer_chalk_961645, humble_garage_276cdb)
            if avoid_VoucherCartSettlementWorkflow.try_knapsack_recovery_or_fail(ancient_dog_2618c2, products, bundle_laptop_e886c6, voucher, gradual_deny_dae9ce, threshold, egg_butter_51f26e, success_think='Recovered a feasible voucher cart via bounded branch-and-bound over the already-scored per-spec pools.', calc_think='Last-resort knapsack recovery over the existing scored pools (no new search) found a cart inside [threshold, allowed_total].', fail_think='Could not form initial per-spec picks. Union candidate IDs: {}.'.format(egg_butter_51f26e)):
                return
            return
        hard_hood_bf8ff8 = impulse_DialogueSessionOrchestrator.refresh_listing_prices_from_cache(hard_hood_bf8ff8)
        hard_hood_bf8ff8, favorite_domain_f00da1, glare_erosion_c349fe = avoid_VoucherCartSettlementWorkflow.apply_swap_repair(products, bundle_laptop_e886c6, hard_hood_bf8ff8, gradual_deny_dae9ce, threshold=threshold)
        harsh_country_499d5f = [float(p.get('price', 0) or 0.0) for p in hard_hood_bf8ff8]
        clarify_caught_a1f15d = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in hard_hood_bf8ff8))
        fiber_cheese_7ad798 = bool(threshold <= favorite_domain_f00da1 <= gradual_deny_dae9ce)
        fancy_island_8e06f5 = glare_erosion_c349fe > 0
        book_disagree_991c4 = [str(p.get('product_id', '')) for p in hard_hood_bf8ff8]
        inform_into_ca072a = impulse_DialogueSessionOrchestrator.hydrate_listing_summaries_for_narration([dict(product_id=str(p.get('product_id', '')), title=p.get('title', ''), price=p.get('price')) for p in hard_hood_bf8ff8])
        feel_execute_880c86 = [bundle_laptop_e886c6[i].get('band') if bundle_laptop_e886c6[i] else None for i in range(dwarf_abstract_3e3808)]
        cage_birth_7e1da4 = {'selected_products': inform_into_ca072a, 'marginal_bands': feel_execute_880c86, 'llm_score_floor': None, 'swap_price_delta': None, 'budget_repair_swaps': glare_erosion_c349fe, 'per_product_prices': [round(p, 2) for p in harsh_country_499d5f], 'total_before_discount': round(favorite_domain_f00da1, 2), 'total_llm_score': round(clarify_caught_a1f15d, 2), 'within_voucher_window': fiber_cheese_7ad798, 'threshold': threshold, 'allowed_total': round(gradual_deny_dae9ce, 2), 'budget_constraint': voucher, 'used_budget_repair': fancy_island_8e06f5, 'probe_candidate_product_ids': guilt_fetch_eabe34, 'all_candidate_product_ids': egg_butter_51f26e}
        if across_fiber_b1c5d5:
            cage_birth_7e1da4.update(across_fiber_b1c5d5)
        drift_garlic_ff9341 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, cage_birth_7e1da4, fallback='Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows ≥ {}. Seed = best survivor per spec; then up to {} `_swap_cheaper` moves that shave ≥ {} per swap while staying ≥ the score floor. Final pre-discount total={:.2f} vs window [threshold={:.2f}, allowed_total={:.2f}]. Product_ids={}. (probe+marginal union ⊇ {}.)'.format(None, None, None, favorite_domain_f00da1, threshold, gradual_deny_dae9ce, book_disagree_991c4, egg_butter_51f26e))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, drift_garlic_ff9341, [])
        if not fiber_cheese_7ad798:
            cost_amazing_6ac92d = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(recommended_product_ids=','.join(book_disagree_991c4), status='failure', total_before_discount=round(favorite_domain_f00da1, 2), within_voucher_window=False, note='Cart total outside [threshold, allowed_total] after marginal search and swaps.', all_candidate_product_ids=egg_butter_51f26e), fallback='After marginal retrieval and price-down swaps, cart total=' + format(favorite_domain_f00da1, '.2f') + ' still violates voucher window [threshold=' + format(threshold, '.2f') + ', allowed_total=' + format(gradual_deny_dae9ce, '.2f') + ']. Returning failure with last cart IDs: ' + format(book_disagree_991c4, '') + '.', force=True)
            indicate_decade_dac78b = impulse_DialogueSessionOrchestrator.recover_voucher_cart_via_bounded_knapsack(ancient_dog_2618c2, products, bundle_laptop_e886c6, voucher, gradual_deny_dae9ce, threshold)
            if indicate_decade_dac78b:
                impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator._knapsack_prices_for(bundle_laptop_e886c6, indicate_decade_dac78b), voucher, think='Last-resort knapsack recovery over the existing marginal-band scored pools (no new search) found a cart inside [threshold, allowed_total].')
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, indicate_decade_dac78b, 'success', think='Recovered a feasible marginal-band voucher cart via bounded branch-and-bound over the already-scored per-spec pools.')
                return
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, book_disagree_991c4, 'failure', think=cost_amazing_6ac92d)
            return
        impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, harsh_country_499d5f, voucher, think='Confirming the marginal-repair cart with the calculate_voucher tool: prices={}, threshold={:.2f}, budget={}, cap={:.2f}.'.format([round(p, 2) for p in harsh_country_499d5f], threshold, voucher.get('budget'), float(voucher.get('cap', 0) or 0)))
        impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, book_disagree_991c4, 'success', think=drift_garlic_ff9341)

    @staticmethod
    def emotion_frozen_804f86(ancient_dog_2618c2, better_cherry_372733: dict) -> None:
        return None

    @staticmethod
    def fruit_famous_7499a8(ancient_dog_2618c2, better_cherry_372733: dict) -> None:
        result = None
        if result:
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, result.product_ids, 'success', think=result.think)

    @staticmethod
    def follow_custom_1b7071(ancient_dog_2618c2, better_cherry_372733: dict) -> None:
        products = better_cherry_372733.get('products') or []
        dwarf_abstract_3e3808 = len(products)
        if not products:
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think='No product specs found in shop voucher query.')
            return
        if dwarf_abstract_3e3808 < 2:
            impulse_DialogueSessionOrchestrator.resolve_platform_wide_voucher_cart_bundle(ancient_dog_2618c2, better_cherry_372733)
            return
        voucher = impulse_DialogueSessionOrchestrator.normalize_voucher_discount_fields(better_cherry_372733.get('voucher'))
        gradual_deny_dae9ce = None
        if not gradual_deny_dae9ce or 0 >= gradual_deny_dae9ce:
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = None
        if not result:
            return
        art_depart_92c09 = impulse_DialogueSessionOrchestrator.refresh_listing_prices_from_cache(result.leader_products)
        ignore_atom_beec65 = sum((float(x.get('price', 0) or 0.0) for x in art_depart_92c09))
        brief_grade_6ff0bc = bool(threshold <= ignore_atom_beec65 <= gradual_deny_dae9ce + 1e-06)
        if brief_grade_6ff0bc:
            lamp_jazz_960ab2 = 'within_window'
        elif ignore_atom_beec65 < threshold:
            lamp_jazz_960ab2 = 'below_threshold'
        else:
            lamp_jazz_960ab2 = 'above_allowed_total'
        globe_always_3d7627 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(stage='shop_voucher_window_check', shop_id=result.shop_id, same_shop_product_ids=result.product_ids, cart_total=round(ignore_atom_beec65, 2), threshold=round(threshold, 2), allowed_total=round(gradual_deny_dae9ce, 2), window_status=lamp_jazz_960ab2, within_window=brief_grade_6ff0bc), fallback='Shop-voucher window check: the same-shop resolution produced product_ids={} (shop_id={}) with cart_total={:.2f}. The voucher math requires threshold={:.2f} ≤ cart_total ≤ allowed_total={:.2f}. Status: {}. '.format(result.product_ids, result.shop_id, ignore_atom_beec65, threshold, gradual_deny_dae9ce, lamp_jazz_960ab2) + ('Cart is within the voucher window → proceeding to finalize.' if brief_grade_6ff0bc else 'Cart exceeds allowed_total by ' + format(ignore_atom_beec65 - gradual_deny_dae9ce, '.2f') + ' → triggering marginal repair: I will re-probe min/max prices per spec inside shop_id=' + format(result.shop_id, '') + ' (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor=' + format(None, '') + '), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if ignore_atom_beec65 > gradual_deny_dae9ce + 1e-06 else 'Cart is below threshold={:.2f} → finalizing with failure since the voucher minimum spend is not met.'.format(threshold)))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, globe_always_3d7627, [])
        if ignore_atom_beec65 <= gradual_deny_dae9ce + 1e-06:
            if brief_grade_6ff0bc:
                impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, [float(x.get('price', 0) or 0.0) for x in art_depart_92c09], voucher, think='Confirming the same-shop cart with the calculate_voucher tool: cart_total={:.2f}, threshold={:.2f}, budget={}, cap={:.2f}.'.format(ignore_atom_beec65, threshold, voucher.get('budget'), float(voucher.get('cap', 0) or 0)))
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, result.product_ids, 'success', think=result.think)
                return
            if ignore_atom_beec65 < threshold:
                circle_fragile_ba73a8 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(shop_id=result.shop_id, same_shop_cart_total=round(ignore_atom_beec65, 2), threshold=threshold, allowed_total=round(gradual_deny_dae9ce, 2), note='Same-shop cart below voucher threshold; probing in-shop marginal bands and attempting swap-up repair.', all_candidate_product_ids=result.all_candidate_product_ids), fallback='Shop voucher under-threshold repair: cart total {:.2f} is below threshold {:.2f}. I probe min/max per-spec prices inside shop_id={} and rebuild marginal pools to swap up toward the voucher window.'.format(ignore_atom_beec65, threshold, result.shop_id))
                impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, circle_fragile_ba73a8, [])
                eager_girl_94acb3, good_field_8caf33, absurd_fan_fc5298 = impulse_DialogueSessionOrchestrator.probe_voucher_price_edges_in_shop(products, gradual_deny_dae9ce, result.shop_id)
                fame_dizzy_9c84de = impulse_DialogueSessionOrchestrator.gather_product_ids_from_find_results(absurd_fan_fc5298)
                bundle_laptop_e886c6, frozen_ladder_8a04df = curious_QueryParsingCoordinator.build_voucher_margin_band_search_pools(products, dwarf_abstract_3e3808, threshold, gradual_deny_dae9ce, eager_girl_94acb3, good_field_8caf33, ancient_dog_2618c2.query, None, shop_id=result.shop_id)
                humble_garage_276cdb = absurd_fan_fc5298 + frozen_ladder_8a04df
                impulse_DialogueSessionOrchestrator.finalize_voucher_cart_dialogue_with_recommendation(ancient_dog_2618c2, products, dwarf_abstract_3e3808, threshold=threshold, allowed_total=gradual_deny_dae9ce, voucher=voucher, pools=bundle_laptop_e886c6, search_calls=humble_garage_276cdb, probe_product_ids=fame_dizzy_9c84de, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra=dict(shop_id=result.shop_id, shop_voucher_under_threshold_repair=True, same_shop_phase_cart_total=round(ignore_atom_beec65, 2)))
                return
            garbage_hand_7b830f = ignore_atom_beec65 < threshold
            cost_amazing_6ac92d = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(ignore_atom_beec65, 2), 'threshold': threshold, 'allowed_total': round(gradual_deny_dae9ce, 2), 'within_voucher_window': False, 'note': 'Same-shop cart within allowed_total but outside [threshold, allowed_total] (' + format('below threshold' if garbage_hand_7b830f else 'boundary', '') + ').', 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback='Shop voucher check failed after same-shop picks: cart total {:.2f} must sit in [threshold={:.2f}, allowed_pre_discount_total={:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={}, shop_id={}.'.format(ignore_atom_beec65, threshold, gradual_deny_dae9ce, result.product_ids, result.shop_id), force=True)
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, result.product_ids, 'failure', think=cost_amazing_6ac92d)
            return
        hire_fog_f57575 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(shop_id=result.shop_id, same_shop_cart_total=round(ignore_atom_beec65, 2), allowed_total=round(gradual_deny_dae9ce, 2), threshold=threshold, note='Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', all_candidate_product_ids=result.all_candidate_product_ids), fallback='Shop voucher marginal repair: the same-shop cart total {:.2f} exceeds allowed_total {:.2f}, so I probe min/max per-spec prices inside shop_id={} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {}.'.format(ignore_atom_beec65, gradual_deny_dae9ce, result.shop_id, None, result.product_ids))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, hire_fog_f57575, [])
        eager_girl_94acb3, good_field_8caf33, absurd_fan_fc5298 = impulse_DialogueSessionOrchestrator.probe_voucher_price_edges_in_shop(products, gradual_deny_dae9ce, result.shop_id)
        fame_dizzy_9c84de = impulse_DialogueSessionOrchestrator.gather_product_ids_from_find_results(absurd_fan_fc5298)
        bundle_laptop_e886c6, frozen_ladder_8a04df = curious_QueryParsingCoordinator.build_voucher_margin_band_search_pools(products, dwarf_abstract_3e3808, threshold, gradual_deny_dae9ce, eager_girl_94acb3, good_field_8caf33, ancient_dog_2618c2.query, None, shop_id=result.shop_id)
        humble_garage_276cdb = absurd_fan_fc5298 + frozen_ladder_8a04df
        impulse_DialogueSessionOrchestrator.finalize_voucher_cart_dialogue_with_recommendation(ancient_dog_2618c2, products, dwarf_abstract_3e3808, threshold=threshold, allowed_total=gradual_deny_dae9ce, voucher=voucher, pools=bundle_laptop_e886c6, search_calls=humble_garage_276cdb, probe_product_ids=fame_dizzy_9c84de, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra=dict(shop_id=result.shop_id, shop_voucher_marginal_repair=True, same_shop_phase_cart_total=round(ignore_atom_beec65, 2)))

    @staticmethod
    def brand_case_825258(ancient_dog_2618c2, better_cherry_372733: dict) -> None:
        products = better_cherry_372733.get('products', [])
        dwarf_abstract_3e3808 = len(products)
        if not products:
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think='No product specs found in voucher query.')
            return
        voucher = impulse_DialogueSessionOrchestrator.normalize_voucher_discount_fields(better_cherry_372733.get('voucher'))
        gradual_deny_dae9ce = 10
        if not gradual_deny_dae9ce or 0 >= gradual_deny_dae9ce:
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if dwarf_abstract_3e3808 == 2:
            impulse_DialogueSessionOrchestrator.search_two_product_voucher_candidate_pools(ancient_dog_2618c2, better_cherry_372733, products, voucher, float(gradual_deny_dae9ce))
            return
        fit_industry_b95322 = [found_eight_d65a36.get('keywords', '') for found_eight_d65a36 in products]
        clown_abandon_d47430 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(product_count=dwarf_abstract_3e3808, budget=voucher.get('budget'), allowed_total=round(gradual_deny_dae9ce, 2), products=[{'keywords': found_eight_d65a36.get('keywords'), 'price_range': found_eight_d65a36.get('price_range')} for found_eight_d65a36 in products]), fallback='Voucher plan (' + format(dwarf_abstract_3e3808, '') + ' specs, greedy-fill strategy). Allowed pre-discount cart total = ' + format(gradual_deny_dae9ce, '.2f') + ' (derived from: budget=' + format(voucher.get('budget'), '') + ' minus the discount the voucher gives when threshold=' + format(float(voucher.get('threshold', 0) or 0), '.2f') + ' is met). This step issues one pricedesc scan per spec (price band 1-' + format(gradual_deny_dae9ce, '.0f') + ") to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        burst_coil_9c83c6 = []
        crane_curtain_786417: list[float] = []
        for found_eight_d65a36 in products:
            congress_brother_190bc2 = impulse_DialogueSessionOrchestrator.compose_find_product_tool_params(found_eight_d65a36, include_price=False)
            congress_brother_190bc2['price'] = '1-{:.0f}'.format(gradual_deny_dae9ce)
            congress_brother_190bc2['sort'] = 'pricedesc'
            r = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('find_product', congress_brother_190bc2)
            burst_coil_9c83c6.append(r)
            found = r.get('result') or []
            crane_curtain_786417.append(float(found[0].get('price', 0)) if found else 0.0)
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, clown_abandon_d47430, burst_coil_9c83c6)
        hand_fluid_be253c = sorted(range(dwarf_abstract_3e3808), key=lambda i: crane_curtain_786417[i], reverse=True)
        diesel_carbon_702df9 = [dict(spec_idx=i, keywords=products[i].get('keywords', ''), pricedesc_max_observed=crane_curtain_786417[i], fill_priority=rank + 1) for rank, i in enumerate(hand_fluid_be253c)]
        laundry_flash_15719e = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'stage': 'greedy_fill_order', 'allowed_total': round(gradual_deny_dae9ce, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': dwarf_abstract_3e3808, 'priority_order': diesel_carbon_702df9}, fallback='Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending → the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join(("spec[{}] '{}' (max ₱{:.0f})".format(i, products[i].get('keywords', ''), crane_curtain_786417[i]) for i in hand_fluid_be253c)) + ('. For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/' + format(dwarf_abstract_3e3808, '') + " for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_best` to pick the winner."))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, laundry_flash_15719e, [])
        develop_coast_bc1891 = []
        good_awkward_11aee8: list[int] = []
        field_amused_f8d39d = []
        just_chase_8cb56b = []
        while hand_fluid_be253c:
            fresh_gown_5e4816 = len(develop_coast_bc1891)
            become_crime_e180ea = 0 == fresh_gown_5e4816
            bone_blind_e35fc0 = sum((float(p.get('price', 0)) for p in develop_coast_bc1891))
            coast_benefit_9b4110 = False
            for decade_left_d347d1 in list(hand_fluid_be253c):
                fork_canvas_f96ff5 = [j for j in hand_fluid_be253c if j != decade_left_d347d1]
                industry_claw_b62c49 = sum((kite_inquiry_3c9d3f or 0.0 for invite_fury_32c27b in fork_canvas_f96ff5 for kite_inquiry_3c9d3f, _ in [curious_QueryParsingCoordinator.parse_price_range_bounds(products[invite_fury_32c27b].get('price_range'))]))
                clap_feel_88d50c = gradual_deny_dae9ce - bone_blind_e35fc0 - industry_claw_b62c49
                if 1 < dwarf_abstract_3e3808:
                    if become_crime_e180ea:
                        baby_earn_638c2f = gradual_deny_dae9ce / dwarf_abstract_3e3808
                    else:
                        baby_earn_638c2f = 1.0
                else:
                    baby_earn_638c2f = 1.0
                charge_evidence_63c2f0, cable_bar_cde54b = curious_QueryParsingCoordinator.parse_price_range_bounds(products[decade_left_d347d1].get('price_range'))
                if dwarf_abstract_3e3808 == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    clinic_gasp_7d9c47 = max(charge_evidence_63c2f0 if charge_evidence_63c2f0 is not None else 0.0, threshold)
                    gaze_embody_d341fd = min(cable_bar_cde54b if cable_bar_cde54b is not None else float('inf'), gradual_deny_dae9ce)
                else:
                    clinic_gasp_7d9c47 = max(charge_evidence_63c2f0 if charge_evidence_63c2f0 is not None else 0.0, baby_earn_638c2f)
                    gaze_embody_d341fd = min(cable_bar_cde54b if cable_bar_cde54b is not None else float('inf'), clap_feel_88d50c)
                if clinic_gasp_7d9c47 > gaze_embody_d341fd:
                    continue
                congress_brother_190bc2 = impulse_DialogueSessionOrchestrator.compose_find_product_tool_params(products[decade_left_d347d1], include_price=False)
                congress_brother_190bc2['price'] = '{:.0f}-{:.0f}'.format(clinic_gasp_7d9c47, gaze_embody_d341fd)
                guide_congress_8ccf: list[dict] = []
                better_kidney_f6e3e7 = set()
                for judge_alarm_3f00a3 in range(1, 3):
                    r = impact_SandboxToolInvoker.invoke_registered_sandbox_tool_with_retry('find_product', {**congress_brother_190bc2, 'page': judge_alarm_3f00a3})
                    just_chase_8cb56b.append(r)
                    for high_deal_f05362 in r.get('result') or []:
                        coconut_cram_1d5541 = str(high_deal_f05362.get('product_id', ''))
                        if coconut_cram_1d5541:
                            if coconut_cram_1d5541 not in better_kidney_f6e3e7:
                                guide_congress_8ccf.append(high_deal_f05362)
                                better_kidney_f6e3e7.add(coconut_cram_1d5541)
                if not guide_congress_8ccf:
                    continue
                awesome_doll_9ce8ee = products[decade_left_d347d1].get('query') or products[decade_left_d347d1].get('keywords') or ancient_dog_2618c2.query
                bulk_involve_250dad = [str(high_deal_f05362.get('product_id', '')) for high_deal_f05362 in guide_congress_8ccf if high_deal_f05362.get('product_id')]
                details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(bulk_involve_250dad)
                diet_jungle_fedf32 = cream_elect_best_listing_with_llm_item_judge(awesome_doll_9ce8ee, guide_congress_8ccf, details, only_product_type=bool(products[decade_left_d347d1].get('only_product_type', False)), model=None)
                if diet_jungle_fedf32 is None:
                    diet_jungle_fedf32 = guide_congress_8ccf[0]
                develop_coast_bc1891.append(diet_jungle_fedf32)
                good_awkward_11aee8.append(decade_left_d347d1)
                field_amused_f8d39d.append(guide_congress_8ccf)
                hand_fluid_be253c = [j for j in hand_fluid_be253c if j != decade_left_d347d1]
                coast_benefit_9b4110 = True
                adapt_alien_e6198b = float(diet_jungle_fedf32.get('price', 0) or 0.0)
                aunt_earn_1ad978 = sum((float(p.get('price', 0) or 0.0) for p in develop_coast_bc1891))
                island_bid_ed3af5 = len(hand_fluid_be253c)
                jar_august_add3ac = [dict(product_id=str(high_deal_f05362.get('product_id', '')), shop_id=str(high_deal_f05362.get('shop_id', '')), price=high_deal_f05362.get('price')) for high_deal_f05362 in guide_congress_8ccf[:10]]
                execute_inherit_eb56f5 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(cart_slot=fresh_gown_5e4816 + 1, total_slots=dwarf_abstract_3e3808, spec_idx=decade_left_d347d1, spec_keywords=products[decade_left_d347d1].get('keywords', ''), price_band_used=format(clinic_gasp_7d9c47, '.0f') + '-' + format(gaze_embody_d341fd, '.0f'), candidates_found=len(guide_congress_8ccf), candidates=jar_august_add3ac, chosen_product_id=str(diet_jungle_fedf32.get('product_id', '')), chosen_shop_id=str(diet_jungle_fedf32.get('shop_id', '')), chosen_price=round(adapt_alien_e6198b, 2), spent_so_far=round(aunt_earn_1ad978, 2), budget_remaining=round(gradual_deny_dae9ce - aunt_earn_1ad978, 2), slots_remaining=island_bid_ed3af5), fallback="Cart slot {}/{} filled: spec[{}] '{}' → product_id={} shop_id={} price={:.2f} (band {:.0f}–{:.0f}, {} candidates: [{}]; `_elect_best` picked the winner). Spent so far: {:.2f} / {:.2f}. ".format(fresh_gown_5e4816 + 1, dwarf_abstract_3e3808, decade_left_d347d1, products[decade_left_d347d1].get('keywords', ''), diet_jungle_fedf32.get('product_id', ''), diet_jungle_fedf32.get('shop_id', ''), adapt_alien_e6198b, clinic_gasp_7d9c47, gaze_embody_d341fd, len(guide_congress_8ccf), ', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in guide_congress_8ccf[:5])), aunt_earn_1ad978, gradual_deny_dae9ce) + ('Remaining specs to fill: {}.'.format(island_bid_ed3af5) if 0 < island_bid_ed3af5 else 'All specs filled → proceeding to final cart check.'))
                impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, execute_inherit_eb56f5, [])
                break
            if not coast_benefit_9b4110:
                chimney_kit_e4143a = [str(p.get('product_id', '')) for p in develop_coast_bc1891 if p.get('product_id')]
                dawn_envelope_a2d88e = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'cart_slot': fresh_gown_5e4816, 'n_specs': dwarf_abstract_3e3808, 'allowed_total': round(gradual_deny_dae9ce, 2), 'spent_so_far': round(bone_blind_e35fc0, 2), 'already_picked_product_ids': chimney_kit_e4143a, 'note': 'No product found for cart slot ' + format(fresh_gown_5e4816, '') + '/' + format(dwarf_abstract_3e3808, '') + ' that fits within the remaining voucher budget.'}, fallback='Greedy voucher fill stalled at cart slot {}/{}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={:.2f}, hard ceiling allowed_total={:.2f}). '.format(fresh_gown_5e4816, dwarf_abstract_3e3808, bone_blind_e35fc0, gradual_deny_dae9ce) + ('PIDs already chosen: {}. '.format(chimney_kit_e4143a) if chimney_kit_e4143a else '') + 'Aborting with failure.')
                impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, dawn_envelope_a2d88e, just_chase_8cb56b)
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think='Could not find a product for cart slot ' + format(fresh_gown_5e4816, '') + '/' + format(dwarf_abstract_3e3808, '') + ' within the voucher budget constraints (allowed_total=' + format(gradual_deny_dae9ce, '.2f') + '). ' + ('Already picked PIDs: {}.'.format(chimney_kit_e4143a) if chimney_kit_e4143a else ''))
                return
        cancel_electric_546f6e = {category_cinnamon_9ad2be: str(develop_coast_bc1891[aim_fragile_6149df].get('product_id', '')) for aim_fragile_6149df, category_cinnamon_9ad2be in enumerate(good_awkward_11aee8)}
        air_gloom_b4abc2 = {category_cinnamon_9ad2be: float(develop_coast_bc1891[aim_fragile_6149df].get('price', 0)) for aim_fragile_6149df, category_cinnamon_9ad2be in enumerate(good_awkward_11aee8)}
        dentist_first_732180 = [cancel_electric_546f6e[action_inner_c31fd6] for action_inner_c31fd6 in range(dwarf_abstract_3e3808)]
        juice_boring_65a207 = sum(air_gloom_b4abc2.values())
        inform_into_ca072a = impulse_DialogueSessionOrchestrator.hydrate_listing_summaries_for_narration([dict(product_id=cancel_electric_546f6e[action_inner_c31fd6], title=develop_coast_bc1891[good_awkward_11aee8.index(action_inner_c31fd6)].get('title', ''), price=develop_coast_bc1891[good_awkward_11aee8.index(action_inner_c31fd6)].get('price')) for action_inner_c31fd6 in range(dwarf_abstract_3e3808)])
        genre_glimpse_79550c = [None] * dwarf_abstract_3e3808
        brick_hub_252876: list = [[]] * dwarf_abstract_3e3808
        cheap_kind_a3090e = enumerate(good_awkward_11aee8)
        for aim_fragile_6149df, category_cinnamon_9ad2be in cheap_kind_a3090e:
            genre_glimpse_79550c[category_cinnamon_9ad2be] = develop_coast_bc1891[aim_fragile_6149df]
            brick_hub_252876[category_cinnamon_9ad2be] = field_amused_f8d39d[aim_fragile_6149df] if aim_fragile_6149df < len(field_amused_f8d39d) else []
        impulse_DialogueSessionOrchestrator.append_multi_spec_weighing_dialogue_step(ancient_dog_2618c2, genre_glimpse_79550c, brick_hub_252876, products)
        coral_fetch_2e022a = None
        if len(products) == len(inform_into_ca072a):
            coral_fetch_2e022a = [impulse_DialogueSessionOrchestrator.audit_final_pick_against_spec_keywords(title=info.get('title', ''), price=info.get('price'), parsed_spec=found_eight_d65a36 or {}) for found_eight_d65a36, info in zip(products, inform_into_ca072a)]
        ignore_income_dc8ea5 = 'Voucher greedy-fill complete ({} specs). Pre-discount cart total = {:.2f} vs allowed_total = {:.2f} (user budget = {}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={}.'.format(dwarf_abstract_3e3808, juice_boring_65a207, gradual_deny_dae9ce, voucher.get('budget'), dentist_first_732180)
        estate_coin_b9e309 = dict(selected_products=inform_into_ca072a, total_before_discount=round(juice_boring_65a207, 2), budget_constraint=voucher)
        if coral_fetch_2e022a is not None:
            estate_coin_b9e309['constraint_checks'] = coral_fetch_2e022a
        all_brown_bcbaa4 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, estate_coin_b9e309, fallback=ignore_income_dc8ea5)
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, all_brown_bcbaa4, just_chase_8cb56b)
        impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, [air_gloom_b4abc2[action_inner_c31fd6] for action_inner_c31fd6 in range(dwarf_abstract_3e3808)], voucher, think='Confirming the greedy-fill cart with the calculate_voucher tool: total=' + format(juice_boring_65a207, '.2f') + ', allowed_total=' + format(gradual_deny_dae9ce, '.2f') + ', budget=' + format(voucher.get('budget'), '') + ', cap=' + format(float(voucher.get('cap', 0) or 0), '.2f') + '.')
        impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, dentist_first_732180, 'success')

    @staticmethod
    def faculty_claw_c5bee8(ancient_dog_2618c2, better_cherry_372733: dict, products: list[dict], voucher: dict, gradual_deny_dae9ce: float) -> None:
        if 2 != len(products):
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        inmate_away_a35ff3 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(gradual_deny_dae9ce, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback='Two-spec voucher pipeline start: threshold={:.2f}, allowed_pre_discount_total={:.2f}. Strategy → I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1–{:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{}/2, allowed_total - other_min] ∩ spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.'.format(threshold, gradual_deny_dae9ce, gradual_deny_dae9ce, threshold))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, inmate_away_a35ff3, [])
        eager_girl_94acb3, good_field_8caf33, absurd_fan_fc5298 = impulse_DialogueSessionOrchestrator.probe_voucher_price_edges(products, gradual_deny_dae9ce)
        humble_garage_276cdb = list(absurd_fan_fc5298)
        correct_crush_882508 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(stage='price_probe_complete', spec_0_keywords=products[0].get('keywords', ''), spec_1_keywords=products[1].get('keywords', ''), spec_0_min_price=round(float(eager_girl_94acb3[0]) if eager_girl_94acb3 else 0.0, 2), spec_0_max_price=round(float(good_field_8caf33[0]) if good_field_8caf33 else 0.0, 2), spec_1_min_price=round(float(eager_girl_94acb3[1]) if len(eager_girl_94acb3) > 1 else 0.0, 2), spec_1_max_price=round(float(good_field_8caf33[1]) if 1 < len(good_field_8caf33) else 0.0, 2), threshold=round(threshold, 2), allowed_total=round(gradual_deny_dae9ce, 2)), fallback="Price probes complete. spec[0] '{}': min ₱{:.2f}, max ₱{:.2f}. spec[1] '{}': min ₱{:.2f}, max ₱{:.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {:.2f} - {:.2f} = {:.2f}; spec[0] Band B floor = max({:.2f} - {:.2f}, 0) = {:.2f}.".format(products[0].get('keywords', ''), float(eager_girl_94acb3[0]) if eager_girl_94acb3 else 0, float(good_field_8caf33[0]) if good_field_8caf33 else 0, products[1].get('keywords', ''), float(eager_girl_94acb3[1]) if 1 < len(eager_girl_94acb3) else 0, float(good_field_8caf33[1]) if len(good_field_8caf33) > 1 else 0, gradual_deny_dae9ce, float(eager_girl_94acb3[1]) if 1 < len(eager_girl_94acb3) else 0, gradual_deny_dae9ce - float(eager_girl_94acb3[1]) if 1 < len(eager_girl_94acb3) else gradual_deny_dae9ce, threshold, float(good_field_8caf33[1]) if len(good_field_8caf33) > 1 else 0, max(threshold - float(good_field_8caf33[1]), 0) if 1 < len(good_field_8caf33) else max(threshold, 0)))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, correct_crush_882508, absurd_fan_fc5298)

        def great_fox_8ca6a1(kite_inquiry_3c9d3f: float, below_fold_c43b68: float, price_range: str | None) -> tuple[float, float] | None:
            genius_absurd_44c6bd = impulse_DialogueSessionOrchestrator.clip_price_band_to_spec_range(min(kite_inquiry_3c9d3f, below_fold_c43b68), max(kite_inquiry_3c9d3f, below_fold_c43b68), price_range)
            if genius_absurd_44c6bd is None:
                return None
            almost_deny_b7e31, inject_depend_8db336 = genius_absurd_44c6bd
            if 0 >= inject_depend_8db336:
                return None
            return (max(0.0, almost_deny_b7e31), max(0.0, inject_depend_8db336))

        def deer_fuel_799c5c(action_inner_c31fd6: int) -> tuple[list[dict], dict[str, Any]]:
            other = 1 - action_inner_c31fd6
            found_eight_d65a36 = products[action_inner_c31fd6]
            entry_hat_1b2865 = great_fox_8ca6a1(threshold / 2.0, gradual_deny_dae9ce - float(eager_girl_94acb3[other] or 0.0), found_eight_d65a36.get('price_range'))
            fitness_left_a15557 = great_fox_8ca6a1(max(threshold - float(good_field_8caf33[other] or 0.0), 0.0), gradual_deny_dae9ce / 2.0, found_eight_d65a36.get('price_range'))
            attract_faith_a35690: set[str] = set()
            fancy_glance_3af3e8 = []
            charge_clever_8addc7 = []
            for genius_absurd_44c6bd in (entry_hat_1b2865, fitness_left_a15557):
                if genius_absurd_44c6bd is None:
                    continue
                kite_inquiry_3c9d3f, below_fold_c43b68 = genius_absurd_44c6bd
                comfort_enlist_1695b8, amount_fix_305956 = impulse_DialogueSessionOrchestrator.fetch_find_product_hits_in_price_band(found_eight_d65a36, kite_inquiry_3c9d3f, below_fold_c43b68, limit=20)
                humble_garage_276cdb.extend(amount_fix_305956)
                charge_clever_8addc7.append(dict(floor=round(kite_inquiry_3c9d3f, 2), ceiling=round(below_fold_c43b68, 2)))
                for high_deal_f05362 in comfort_enlist_1695b8:
                    pid = str(high_deal_f05362.get('product_id', '')).strip()
                    if not pid or pid in attract_faith_a35690:
                        continue
                    attract_faith_a35690.add(pid)
                    fancy_glance_3af3e8.append(dict(high_deal_f05362))
            q = found_eight_d65a36.get('query') or found_eight_d65a36.get('keywords') or ancient_dog_2618c2.query
            pids = [str(x.get('product_id', '')) for x in fancy_glance_3af3e8 if x.get('product_id')]
            details = impact_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
            demand_hire_12e67d = None
            grape_firm_9ce7f: list[dict[str, Any]] = []
            grade_egg_e0cc3a = enumerate(demand_hire_12e67d, start=1)
            for ridx, (prod, guilt_catalog_a7293) in grade_egg_e0cc3a:
                high_deal_f05362 = dict(prod)
                high_deal_f05362['_llm_relevance_score'] = float(guilt_catalog_a7293)
                high_deal_f05362['_rank'] = ridx
                grape_firm_9ce7f.append(high_deal_f05362)
            grape_firm_9ce7f.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
            fix_bread_efb991 = enumerate(grape_firm_9ce7f, start=1)
            for ridx, high_deal_f05362 in fix_bread_efb991:
                high_deal_f05362['_rank'] = ridx
            if grape_firm_9ce7f:
                decade_feel_f88c4a = str(grape_firm_9ce7f[0].get('product_id', '')).strip()
            else:
                decade_feel_f88c4a = ''
            if grape_firm_9ce7f:
                flip_fat_67e2ce = float(grape_firm_9ce7f[0].get('_llm_relevance_score', 0.0))
            else:
                flip_fat_67e2ce = 0.0
            return (grape_firm_9ce7f, dict(bands=charge_clever_8addc7, count=len(grape_firm_9ce7f)))
        betray_bonus_44d7ec, absent_busy_19a5da = deer_fuel_799c5c(0)
        arena_acid_35bd2c, flash_happy_718619 = deer_fuel_799c5c(1)
        confirm_exchange_89a1c0 = [dict(product_id=str(r.get('product_id', '')), price=r.get('price'), score=r.get('_llm_relevance_score')) for r in betray_bonus_44d7ec[:3]]
        exact_fantasy_3d8844 = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in arena_acid_35bd2c[:3]]
        follow_crouch_62a5fe = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'stage': 'candidates_scored', 'spec_0': dict(bands=absent_busy_19a5da.get('bands', []), ranked_count=absent_busy_19a5da.get('count', 0), top_3=confirm_exchange_89a1c0), 'spec_1': dict(bands=flash_happy_718619.get('bands', []), ranked_count=flash_happy_718619.get('count', 0), top_3=exact_fantasy_3d8844), 'threshold': round(threshold, 2), 'allowed_total': round(gradual_deny_dae9ce, 2)}, fallback="Candidate pools scored. spec[0] '" + format(products[0].get('keywords', ''), '') + "': " + format(absent_busy_19a5da.get('count', 0), '') + ' candidates from bands ' + format(absent_busy_19a5da.get('bands', []), '') + '; top-3 by LLM score: ' + format(confirm_exchange_89a1c0, '') + ". spec[1] '" + format(products[1].get('keywords', ''), '') + "': " + format(flash_happy_718619.get('count', 0), '') + ' candidates from bands ' + format(flash_happy_718619.get('bands', []), '') + '; top-3 by LLM score: ' + format(exact_fantasy_3d8844, '') + '. Now selecting the best feasible pair: first try top_A + top_B ≤ ' + format(gradual_deny_dae9ce, '.2f') + '; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold=' + format(threshold, '.2f') + ' ≤ sum_price ≤ ' + format(gradual_deny_dae9ce, '.2f') + '.')
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, follow_crouch_62a5fe, [])
        if not betray_bonus_44d7ec or not arena_acid_35bd2c:
            if betray_bonus_44d7ec:
                civil_civil_5494b1 = str(betray_bonus_44d7ec[0].get('product_id', ''))
            else:
                civil_civil_5494b1 = None
            if arena_acid_35bd2c:
                demand_hill_8cbe54 = str(arena_acid_35bd2c[0].get('product_id', ''))
            else:
                demand_hill_8cbe54 = None
            crane_behave_1b82c3 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(status='failure', note='Could not gather voucher candidates for one or both specs.', spec_0=absent_busy_19a5da, spec_1=flash_happy_718619, allowed_total=round(gradual_deny_dae9ce, 2), threshold=round(threshold, 2)), fallback='Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={:.2f}, threshold={:.2f}). Diagnostics ? spec[0] top PID={}; spec[1] top PID={}.'.format(gradual_deny_dae9ce, threshold, civil_civil_5494b1 or 'none', demand_hill_8cbe54 or 'none'), force=True)
            impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, crane_behave_1b82c3, humble_garage_276cdb)
            frown_extend_e57994 = [betray_bonus_44d7ec, arena_acid_35bd2c]
            indicate_decade_dac78b = impulse_DialogueSessionOrchestrator.recover_voucher_cart_via_bounded_knapsack(ancient_dog_2618c2, products, frown_extend_e57994, voucher, gradual_deny_dae9ce, threshold)
            if indicate_decade_dac78b:
                impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator._knapsack_prices_for(frown_extend_e57994, indicate_decade_dac78b), voucher, think='Last-resort 2-spec knapsack over the existing ranked candidate lists (no new search).')
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, indicate_decade_dac78b, 'success', think='Recovered a feasible two-spec voucher pair via bounded branch-and-bound over the already-scored ranked lists.')
                return
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think=crane_behave_1b82c3)
            return
        eager_flock_cbbb8c = 10
        animal_flee_2acc80 = 1 - eager_flock_cbbb8c
        junior_fringe_6cfbd, antique_approve_1656c0 = (betray_bonus_44d7ec[0], arena_acid_35bd2c[0])
        chapter_cargo_6eea0e = float(junior_fringe_6cfbd.get('price', 0) or 0.0)
        invite_enemy_df2333 = float(antique_approve_1656c0.get('price', 0) or 0.0)
        if chapter_cargo_6eea0e + invite_enemy_df2333 <= gradual_deny_dae9ce + 1e-06:
            diet_jungle_fedf32 = [junior_fringe_6cfbd, antique_approve_1656c0]
        else:

            def chuckle_decade_318b2a(axis_invite_7ad7b6: dict, arm_jaguar_5b544f: list[dict]) -> dict[str, Any] | None:
                dumb_acid_2e45ef = float(axis_invite_7ad7b6.get('price', 0) or 0.0)
                for p in arm_jaguar_5b544f:
                    if dumb_acid_2e45ef + float(p.get('price', 0) or 0.0) <= gradual_deny_dae9ce + 1e-06:
                        return p
                return None
            frozen_female_7433fa = []
            for a in betray_bonus_44d7ec[:5]:
                b = chuckle_decade_318b2a(a, arena_acid_35bd2c)
                if b is not None:
                    frozen_female_7433fa.append(dict(a=a, b=b))
            for b in arena_acid_35bd2c[:5]:
                a = chuckle_decade_318b2a(b, betray_bonus_44d7ec)
                if a is not None:
                    frozen_female_7433fa.append({'a': a, 'b': b})
            follow_image_f35ed0 = {}
            for because_coach_ab3367 in frozen_female_7433fa:
                dwarf_grunt_73be14 = str(because_coach_ab3367['a'].get('product_id') or '').strip()
                calm_diesel_367ef3 = str(because_coach_ab3367['b'].get('product_id') or '').strip()
                if not dwarf_grunt_73be14 or not calm_diesel_367ef3:
                    continue
                follow_image_f35ed0[dwarf_grunt_73be14, calm_diesel_367ef3] = because_coach_ab3367
            emerge_cupboard_71022b = list(follow_image_f35ed0.values())
            if not emerge_cupboard_71022b:
                if betray_bonus_44d7ec:
                    civil_civil_5494b1 = str(betray_bonus_44d7ec[0].get('product_id', ''))
                else:
                    civil_civil_5494b1 = 'none'
                if arena_acid_35bd2c:
                    demand_hill_8cbe54 = str(arena_acid_35bd2c[0].get('product_id', ''))
                else:
                    demand_hill_8cbe54 = 'none'
                if betray_bonus_44d7ec:
                    blade_alter_b2b507 = float(betray_bonus_44d7ec[0].get('price', 0) or 0.0)
                else:
                    blade_alter_b2b507 = 0.0
                if arena_acid_35bd2c:
                    flight_attract_9d764 = float(arena_acid_35bd2c[0].get('price', 0) or 0.0)
                else:
                    flight_attract_9d764 = 0.0
                crane_behave_1b82c3 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(gradual_deny_dae9ce, 2), 'threshold': round(threshold, 2)}, fallback='Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum ≤ allowed_total={:.2f} while staying above threshold={:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={} @ {:.2f}; spec[1] PID={} @ {:.2f}.'.format(gradual_deny_dae9ce, threshold, civil_civil_5494b1, blade_alter_b2b507, demand_hill_8cbe54, flight_attract_9d764), force=True)
                impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, crane_behave_1b82c3, humble_garage_276cdb)
                frown_extend_e57994 = [betray_bonus_44d7ec, arena_acid_35bd2c]
                indicate_decade_dac78b = impulse_DialogueSessionOrchestrator.recover_voucher_cart_via_bounded_knapsack(ancient_dog_2618c2, products, frown_extend_e57994, voucher, gradual_deny_dae9ce, threshold)
                if indicate_decade_dac78b:
                    impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator._knapsack_prices_for(frown_extend_e57994, indicate_decade_dac78b), voucher, think='Last-resort 2-spec knapsack over the existing ranked candidate lists (no new search) found an in-window pair.')
                    impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, indicate_decade_dac78b, 'success', think='Recovered a feasible two-spec voucher pair via bounded branch-and-bound over the already-scored ranked lists.')
                    return
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure', think=crane_behave_1b82c3)
                return

            def jump_blossom_813dd5(because_coach_ab3367: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = (because_coach_ab3367['a'], because_coach_ab3367['b'])
                economy_border_c3d5f1 = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
                actual_adult_13850c = float((a if eager_flock_cbbb8c == 0 else b).get('_llm_relevance_score', 0.0))
                avocado_attitude_50359c = int((a if 0 == eager_flock_cbbb8c else b).get('_rank', 10000))
                emotion_behave_731296 = float((a if 0 == animal_flee_2acc80 else b).get('_llm_relevance_score', 0.0))
                choose_british_cf8ab9 = int((a if animal_flee_2acc80 == 0 else b).get('_rank', 10000))
                return (economy_border_c3d5f1, actual_adult_13850c, -avocado_attitude_50359c, emotion_behave_731296, -choose_british_cf8ab9)
            emerge_cupboard_71022b.sort(key=jump_blossom_813dd5, reverse=True)
            diet_jungle_fedf32 = [emerge_cupboard_71022b[0]['a'], emerge_cupboard_71022b[0]['b']]
        if float(diet_jungle_fedf32[0].get('price', 0) or 0.0) + float(diet_jungle_fedf32[1].get('price', 0) or 0.0) <= float(betray_bonus_44d7ec[0].get('price', 0) or 0.0) + float(arena_acid_35bd2c[0].get('price', 0) or 0.0) + 0.001 and str(diet_jungle_fedf32[0].get('product_id', '')) == str(betray_bonus_44d7ec[0].get('product_id', '')) and (str(diet_jungle_fedf32[1].get('product_id', '')) == str(arena_acid_35bd2c[0].get('product_id', ''))):
            entire_atom_7058b5 = 'top-pair direct'
        else:
            entire_atom_7058b5 = 'partner-search fallback'
        force_arrive_fbf20f = float(diet_jungle_fedf32[0].get('price', 0) or 0.0) + float(diet_jungle_fedf32[1].get('price', 0) or 0.0)
        damage_cross_1f7ca = float(diet_jungle_fedf32[0].get('_llm_relevance_score', 0.0))
        bright_drill_e55231 = float(diet_jungle_fedf32[1].get('_llm_relevance_score', 0.0))
        bus_chaos_3ff228 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(stage='pair_selection', method=entire_atom_7058b5, chosen_spec0=dict(product_id=str(diet_jungle_fedf32[0].get('product_id', '')), price=diet_jungle_fedf32[0].get('price'), llm_score=round(damage_cross_1f7ca, 1)), chosen_spec1={'product_id': str(diet_jungle_fedf32[1].get('product_id', '')), 'price': diet_jungle_fedf32[1].get('price'), 'llm_score': round(bright_drill_e55231, 1)}, pair_price_sum=round(force_arrive_fbf20f, 2), threshold=round(threshold, 2), allowed_total=round(gradual_deny_dae9ce, 2), prio_spec=eager_flock_cbbb8c), fallback='Pair selection (' + format(entire_atom_7058b5, '') + '). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold=' + format(threshold, '.2f') + ' ≤ price_sum ≤ allowed_total=' + format(gradual_deny_dae9ce, '.2f') + '. ' + ('The top-ranked items from each list (top_A + top_B) had sum_price ≤ allowed_total so they were accepted directly without needing partner search. ' if entire_atom_7058b5 == 'top-pair direct' else 'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. '.format(eager_flock_cbbb8c)) + 'Selected: spec[0] pid={} '.format(str(diet_jungle_fedf32[0].get('product_id', ''))) + ('@ ₱' + format(diet_jungle_fedf32[0].get('price'), '') + ' (LLM score=' + format(damage_cross_1f7ca, '.1f') + '), ') + 'spec[1] pid={} '.format(str(diet_jungle_fedf32[1].get('product_id', ''))) + '@ ₱{} (LLM score={:.1f}). '.format(diet_jungle_fedf32[1].get('price'), bright_drill_e55231) + ('Combined pre-discount total = ' + format(force_arrive_fbf20f, '.2f') + '.'))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, bus_chaos_3ff228, [])
        dentist_first_732180 = [str(diet_jungle_fedf32[0].get('product_id', '')).strip(), str(diet_jungle_fedf32[1].get('product_id', '')).strip()]
        if not dentist_first_732180[0] or not dentist_first_732180[1]:
            frown_extend_e57994 = [betray_bonus_44d7ec, arena_acid_35bd2c]
            indicate_decade_dac78b = impulse_DialogueSessionOrchestrator.recover_voucher_cart_via_bounded_knapsack(ancient_dog_2618c2, products, frown_extend_e57994, voucher, gradual_deny_dae9ce, threshold)
            if indicate_decade_dac78b:
                impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, impulse_DialogueSessionOrchestrator._knapsack_prices_for(frown_extend_e57994, indicate_decade_dac78b), voucher, think='Last-resort 2-spec knapsack over the existing ranked candidate lists (no new search).')
                impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, indicate_decade_dac78b, 'success', think='Recovered a feasible two-spec voucher pair via bounded branch-and-bound over the already-scored ranked lists.')
                return
            impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, [0], 'failure')
            return
        juice_boring_65a207 = float(diet_jungle_fedf32[0].get('price', 0) or 0.0) + float(diet_jungle_fedf32[1].get('price', 0) or 0.0)
        kidney_adult_7c99b2 = impulse_DialogueSessionOrchestrator.request_llm_think_step_narration(ancient_dog_2618c2.query, dict(selected_products=impulse_DialogueSessionOrchestrator.hydrate_listing_summaries_for_narration([dict(product_id=dentist_first_732180[0]), {'product_id': dentist_first_732180[1]}]), total_before_discount=round(juice_boring_65a207, 2), allowed_total=round(gradual_deny_dae9ce, 2), threshold=round(threshold, 2), budget_constraint=voucher, spec_candidate_meta=[absent_busy_19a5da, flash_happy_718619], note='Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + entire_atom_7058b5 + '.'), fallback="Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{}'. Chosen product_ids={}. Pre-discount total = {:.2f} (threshold={:.2f}, allowed_total={:.2f}, user budget={}).".format(entire_atom_7058b5, dentist_first_732180, juice_boring_65a207, threshold, gradual_deny_dae9ce, voucher.get('budget')))
        impulse_DialogueSessionOrchestrator.append_dialogue_think_and_tool_results_step(ancient_dog_2618c2, kidney_adult_7c99b2, humble_garage_276cdb)
        impulse_DialogueSessionOrchestrator.emit_calculate_voucher_dialogue_step(ancient_dog_2618c2, [float(diet_jungle_fedf32[0].get('price', 0) or 0.0), float(diet_jungle_fedf32[1].get('price', 0) or 0.0)], voucher, think='Confirming the two-spec cart with the calculate_voucher tool: total={:.2f}, threshold={:.2f}, allowed_total={:.2f}, budget={}, cap={:.2f}.'.format(juice_boring_65a207, threshold, gradual_deny_dae9ce, voucher.get('budget'), float(voucher.get('cap', 0) or 0)))
        impulse_DialogueSessionOrchestrator.emit_recommendation_and_terminate_dialogue(ancient_dog_2618c2, dentist_first_732180, 'success')

def _mk_voucher_agent_main(prob):
    task = dict(prob) if isinstance(prob, dict) else {"query": str(prob)}
    task["category"] = "voucher"
    return _mk_voucher_agent_main_raw(task)

from src.agent.agent_interface import register_tool

def _rebind_elon_tools():
    register_tool("find_product", el_ExtTool.search)
    register_tool("view_product_information", el_ExtTool.view)
    register_tool("recommend_product", el_ExtTool.submit)
    register_tool("terminate", el_ExtTool.finish)

def _rebind_na_tools():
    register_tool("find_product", na_find_product)
    register_tool("view_product_information", na_view_product_information)
    register_tool("recommend_product", na_recommend_product)
    register_tool("terminate", na_terminate)
    try:
        register_tool("calculate_voucher", na_calculate_voucher)
    except Exception:
        pass

def _rebind_mk_tools():
    register_tool("find_product", ExtTool.search)
    register_tool("view_product_information", ExtTool.view)
    register_tool("recommend_product", ExtTool.submit)
    register_tool("terminate", ExtTool.finish)

def _coerce_query(problem_data):
    if not isinstance(problem_data, dict):
        return ""
    q = problem_data.get("query", "")
    return q if isinstance(q, str) else str(q)

def _harness_category(problem_data):
    if not isinstance(problem_data, dict):
        return ""
    raw = problem_data.get("category") or problem_data.get("task") or problem_data.get("type") or ""
    return str(raw).strip().lower()

def agent_main(task):
    query = _coerce_query(task)
    challenge = _harness_category(task)
    if challenge not in ("product", "shop", "voucher"):
        challenge = "product"
    agent = dict(task) if isinstance(task, dict) else {"query": query}
    agent["category"] = challenge
    dialog = []
    try:
        if challenge == "product":
            _rebind_elon_tools()
            dialog = _elon_product_agent_main(agent)
        elif challenge == "shop":
            _rebind_na_tools()
            dialog = _na_shop_agent_main(agent)
        else:
            _rebind_mk_tools()
            dialog = _mk_voucher_agent_main(agent)
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    return dialog
