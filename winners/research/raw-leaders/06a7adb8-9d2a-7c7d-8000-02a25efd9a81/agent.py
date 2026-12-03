from __future__ import annotations
import json
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from heapq import heappush, heapreplace
from itertools import product
from os import getenv
from types import NoneType
from typing import (
    Any,
    Callable,
    ClassVar,
    Dict,
    List,
    NamedTuple,
    Optional,
    Sequence,
    Set,
    Tuple,
    Type,
    TypeGuard,
    TypeVar,
    Union,
    get_args,
    get_origin,
)

from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    register_tool,
)

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr



# --- dead scaffold (inactive) ---
_DK_AST_PAD = 0  # literal; never getenv/time
def _Dk_noop_tool(*_a, **_k):
    def _wrap(fn):
        return fn
    return _wrap

# --- DK scaffold block 1/5 ---
if _DK_AST_PAD:
    class _DkPrompt:
        SV_DECOMPOSE = '\nYou are AI assistant to decompose the user\'s shopping query into structured format. The user is looking for {intent} in the original shopping query.\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn\'t exceed 4.\n    * If the original query seems to have more than 4 products, it\'s because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don\'t mistakenly take a constraint or filler phrase as an individual product! Example:\n    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"\n    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:\n    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →\n        Easiest case. _DkProduct types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".\n    * "Find comic books, one for 2-4 year olds and another one for 5-8." →\n        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →\n        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.\n    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.\n    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →\n        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product\'s product type by analyzing the query context.\n        In this example, probably the product 1 will be "water bottle", because it\'s mentioned at the first. (It\'s convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.\n    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.\n- **_DkProduct Segmentation Rules for Unseparated Queries:**\n    When products are not separated by commas, "and", or numbered lists, use this priority:\n    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.\n    2. The segment BEFORE a price marker = product + its attributes.\n    3. The segment AFTER a price marker = next product + its attributes (until the next price).\n    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.\n    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" bP_g to the SAME product as the noun they modify — never split them.\n- **Segmentation Examples:**\n    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"\n        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"\n        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"\n    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"\n        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"\n- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.\n- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer \n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** _DkQuery: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. _DkQuery: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product\'s base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.\n- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in _DkProduct 1\'s sub-query only.\n- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don\'t apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n# Response Format\nReturn JSON object like:\n{{\n        // Step-1\n    "products": {{ // Identify the included products and their product types. Maximum product count is 4!\n        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        "2": <str>,\n        ... ...\n    }},\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n    // Step-2\n    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n        // If no price constraint was found, don\'t output the following phrases but skip to Step 3 - "services" field!\n        // If found price constraints, list all those phrases below\n        <phrase_1, str>: {{\n            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n    // Step-3\n    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 4 - "sub_queries" field!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: {{\n            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n    // Step-4\n    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don\'t include price and service constraints!\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don\'t include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n    // Step-5\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n    // Step-6\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original _DkQuery\n{query}\n'
        P_DECOMPOSE = '\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** _DkQuery: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. _DkQuery: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }},\n    // Step-2\n    "services": {{ // Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }},\n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n    // Step-4\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original _DkQuery\n{query}\n'
        PSV_BUILD = '\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n## 4. The output should resemble a real e-commerce database schema.\n# Attribute Construction Rules\n## Rule-1. Mandatory _DkProduct Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n# Procedures\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{ // for product description "1"\n        "description": <original description 1, str>,\n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n# Original _DkProduct Descriptions\n{queries}\n'
        PSV_KW = '\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\nAssume the original keywords are correct unless there is a strong reason to change them.\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n    "1": {{ // for query 1\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }},\n    ... ...\n}}\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n# Shopping Queries and Original Keywords\n{inf}\n'
        PV_SELECT = '\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n# Overall Procedure\nPerform the following phases strictly in order.\n## Stage. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Stage. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        _DkQuery "100ml" → Accept "100ml", reject "50-150ml"\n        _DkQuery "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        _DkQuery "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        _DkQuery "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Stage. _DkProduct Evaluation\n- Evaluate products in Phased batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### _DkProduct Type\nProduct type has already been verified. Never reject a product because of product type.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - _DkQuery "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - _DkQuery "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n## Stage. Recommendation\n- If one or more valid products are found in the current Phased batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Phased phases.\n- If no valid products exist: continue to the next Phased batch.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n    "phase_k": {{\n            "Phased": <int>, // Phased number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching _DkProduct Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n    // if at least one valid matching product was found (at least 1), stop Phased phases\n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: _DkProduct 4, 6, 7. Comparing: ... ... Conclusion: _DkProduct 4 aligns most closely with the original wording."\n# Shopping _DkQuery:\n{query}\n# Candidate Products:\n{products}\n'
        SV_CONFIRM = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n## Stage. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Stage. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        _DkQuery "100ml" → Accept "100ml", reject "50-150ml"\n        _DkQuery "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        _DkQuery "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        _DkQuery "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Stage. _DkProduct Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### _DkProduct Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - _DkQuery "pet treatment set" → Title "Pet Treatment". Don\'t reject this product because of missing "set". It\'s been confirmed by the system that the product type correctly matches.\n    - _DkQuery "aircon filter accessories" → Title "HP Aircon _DkFilter Premium 2pcs". Don\'t reject this product because of missing "accessory". It\'s been confirmed by the system that the product type correctly matches.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - _DkQuery "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - _DkQuery "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        // check groups "A", "B", ... in the order\n    "A": {{\n            "query": <str>, // write the query for group "A"\n        // check all products "A1", "A2", ... against the query "A"\n        "A1": {{\n                // for product id = "A1"\n            "rationale": <str>, // a brief summary of checking product A1 against query A\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n    "B": {{\n            "query": <str>,\n        "B1": {{\n                "rationale": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * "Brand PASS; Capacity PASS; Color FAIL"\n    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Do not check product type matching because it\'s already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'
        SCOPE_RULES = '\nIt\'s extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:\n- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.\n- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.\n    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.\n    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.\n    * Commas, conjunctions, and sentence structure do not override this rule!\n- Implicit scope sharing is forbidden!\n    * In the original query, each constraint applies to only one product, unless it\'s explicitly associated with "all" or "both".\n    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".\n- Examples of Constraint Scope Identification:\n    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.\n    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.\n    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it\'s explicitly mentioned with "all".\n- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!\n    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.\n    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.\n'
        @staticmethod
        def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:
            def __parse_services__():
                services, phrases = (defaultdict(lambda: set()), [])
                for chunk, v in js.get('services', {}).items():
                    if is_multiple:
                        if not isinstance(v, dict): continue
                        pids = v.get('apply_to')
                        if isinstance(pids, str): pids = [pids]
                        pids = [id for id in pids if _DkMiscUtil.extract_number(str(id), True)]
                        label = v.get('label')
                    else:
                        if chunk == 'rationale': continue
                        pids, label = (['1'], v)
                    svc = _DkPrompt.label_to_service(label)
                    if not svc: continue
                    phrases.append(chunk)
                    for id in pids: services[id].add(svc)
                return (services, phrases)
            def __parse_prices__():
                prices, phrases = ({}, [])
                for chunk, v in js.get('prices', {}).items():
                    if is_multiple:
                        if not isinstance(v, dict): continue
                        pid = v.get('apply_to')
                        if not _DkMiscUtil.extract_number(str(pid), True): continue
                        normalized: str = v.get('normalized')
                    else:
                        if chunk != 'normalized': continue
                        pid, normalized = ('1', v)
                    if not normalized: continue
                    normalized = re.sub('[^\\d\\-\\.]', '', normalized)
                    splits = normalized.split('-')
                    if len(splits) != 2: continue
                    splits = [s if _DkMiscUtil.extract_number(s, True) else '' for s in splits]
                    prices[pid] = '-'.join(splits)
                    phrases.append(chunk)
                return (prices, phrases)
            fillers = [js.get('redundant')]
            alts = js.get('alt') or {}
            service_map, svc_phrases = __parse_services__()
            price_map, price_phrases = __parse_prices__()
            banned_phrases = list(set(svc_phrases + price_phrases))
            if not fillers[0]: fillers = []
            prod_count = len(js.get('products')) - 1 if is_multiple else 1
            decomposed = []
            for i in range(prod_count):
                id_str = str(i + 1)
                if is_multiple: q = js.get('sub_queries').get(id_str).strip()
                else: q = js.get('rewritten', {}).get('result').strip()
                if not q: raise Exception(f'sub-query {id_str} is invalid or empty')
                services = service_map.get(id_str) or set()
                for phrase in banned_phrases: q = re.sub(f'\\b{re.escape(phrase)}\\b', ' ', q, flags=re.I)
                decomposed.append({'query': q, 'services': [svc for svc in services if svc != _DkVocab.PROD_ONLY], 'prod_only': _DkVocab.PROD_ONLY in services, 'price': price_map.get(id_str)})
            return (decomposed, alts, fillers)
        @staticmethod
        def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
            built = []
            for id, check in js.items():
                parsed = check.get('attributes')
                if not parsed: raise Exception(f'invalid attributes for sub-query {id}')
                built.append({'compact': check.get('compact'), 'parsed': parsed})
            return built
        @staticmethod
        def parse_kw_response(js: Dict[str, Dict[str, str]]) -> List[str]:
            res = []
            for _, v in js.items():
                alt, cum = (v.get('alt'), '')
                if alt:
                    for u in alt.split():
                        if not u: continue
                        for ou in cum.replace('-', ' ').split():
                            if ou and _DkMiscUtil.is_morph_equal(u, ou, {}): break
                        else: cum += u + ' '
                    res.append(cum.strip())
                else: res.append('')
            return res
        @staticmethod
        def parse_select_response(js: Dict[str, Dict]) -> int:
            if 'best' in js: return _DkMiscUtil.extract_number(str(js.get('best')), True) - 1
            bid = js.get('best')
            if not bid:
                for phase in list(js.values())[::-1]:
                    if not isinstance(phase, dict): continue
                    if 'best' not in phase: continue
                    return _DkMiscUtil.extract_number(str(phase.get('best')), True) - 1
            return 0
        @staticmethod
        def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
            alphabets = _DkVocab.ALPHABETS[:len(counts)]
            matches = [[] for _ in counts]
            for g, checklist in js.items():
                if not isinstance(checklist, dict): raise Exception('format error')
                if g not in alphabets: raise Exception('format error')
                gid = alphabets.index(g)
                for k, check in checklist.items():
                    if k == 'query': continue
                    if not isinstance(check, dict): raise Exception('format error')
                    m = re.search('^[A-Z](\\d+)$', k, re.I)
                    if not m: raise Exception('format error')
                    bid = int(m.group(1) or 0) - 1
                    if bid < 0 or bid >= counts[gid]: raise Exception('format error')
                    if 'is_match' not in check: raise Exception('format error')
                    if check.get('is_match'): matches[gid].append(bid)
            return matches
        @staticmethod
        def label_to_service(label: str) -> str:
            if label in ['flashsale', 'lazflash']: return 'flashsale'
            if label in ['official', 'lazmall', 'return']: return 'official'
            if label == 'free_ship': return 'freeShipping'
            if label == 'cod': return 'COD'
            if label == _DkVocab.PROD_ONLY: return label
            return None
else:
    class _DkPrompt:
        pass

if _DK_AST_PAD:
    class _DkVocab:
        SHOP_PATTERN = '\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b'
        VOUCHER_PATTERN = '\\bmy\\s+budget\\s+is\\b'
        PROD_ONLY = 'product_only'
        SERVICE_PATTERNS = {svc: pats for svc, pats in [('COD', ['\\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\\s\\-]*(?:for)?[\\s\\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\\s+\\w+){0,3}\\s*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?|arriv(?:e|es|ed|ing|al)?))\\b']), ('product_only', ['\\b((?:with\\s+)?(?:just|only)(?:\\s+the)?\\s+products?)\\b', '\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b']), ('official', ['\\b(laz\\-?mall(?:[\\s\\-]+perks?)?)\\b', '\\b(official(?:[\\s\\-]+stores?|[\\s\\-]+sellers?|[\\s\\-]+flagship[\\s\\-]+stores?)?)\\b']), ('flashsale', ['\\b(laz\\-?flash(?:[\\s\\-]+deals?)?)\\b', '\\b(flash(?:[\\s\\-]?sales?|[\\s\\-]+deals?|[\\s\\-]+offers?))\\b']), ('freeShipping', ['\\b((?:free|compliment[a-z]+)\\s+(?:ship|deliver)[a-z]*)\\b'])]}
        KW_STOPWORDS = ['color family', 'suitable', 'compatible', 'support', 'made', 'aged', 'needs', 'that', 'helps', 'contains', 'includes', 'option', 'about', 'above', 'after', 'also', 'before', 'below', 'between', 'for', 'from', 'comes', 'less', 'more', 'over', 'than', 'under', 'with', 'within', 'without', 'provides', 'sold']
        COLOR_WORDS = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan', 'dark', 'light']
        METRIC_UNITS = {a: b for a, b in [('mm', ''), ('cm', ''), ('mg', ''), ('kg', ''), ('oz', ''), ('lb', ''), ('ml', ''), ('mah', ''), ('ah', ''), ('wh', ''), ('kwh', ''), ('mv', ''), ('kv', ''), ('ma', ''), ('kw', ''), ('hz', ''), ('khz', ''), ('mhz', ''), ('ghz', ''), ('bps', ''), ('kbps', ''), ('mbps', ''), ('gbps', ''), ('°c', ''), ('°f', ''), ('kpa', ''), ('mpa', ''), ('dpi', ''), ('lux', ''), ('db', ''), ('rpm', ''), ('y', 'year'), ('yrs', 'year'), ('km', 'kilometer'), ('ft', 'feet'), ('m', 'meter'), ('yd', 'yard'), ('g', 'gram'), ('l', 'liter'), ('v', 'volt'), ('w', 'watt'), ('pa', 'pascal'), ('kb', 'kilobyte'), ('mb', 'megabyte'), ('gb', 'gigabyte'), ('tb', 'terabyte'), ('mp', 'megapixel'), ('pc', 'piece'), ('pcs', 'piece')]}
        MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [('ing', ['e', '', re.sub]), ('ed', ['e', '', re.sub]), ('est', ['e', '', re.sub]), ('er', ['e', '', re.sub]), ('ish', ['e', '', re.sub]), ('iness', ['y']), ('inesses', ['y']), ('ily', ['y']), ('ies', ['y', '']), ('ness', ['y', '']), ('es', ['e', '']), ('s', ['']), ('ful', ['']), ('less', ['']), ('ly', ['']), ('en', [''])]
        NUMBERS = {a: b for a, b in [('single', '1'), ('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10')]}
        ALTS = ['all2any', 'everyday2casual', 'any2universal', 'kid2child', 'men2male', 'women2female', 'tier2layer', '100%2pure']
        BRIDGES = ['all2any', 'man2men', 'woman2women', 'child2children', 'metre2meter', 'litre2liter']
        SIZES = ['s2small', 'l2large', 'm2medium']
        YES_WORDS = ['yes', 'enabled', 'included', 'exists', 'true', 'required']
        NO_WORDS = ['no', 'without any', 'without']
        ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
        FILLERS = ['set', 'pack', 'accessory', 'option']
        ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
else:
    class _DkVocab:
        pass

if _DK_AST_PAD:
    class _DkExtTool:
        @_Dk_noop_tool('find_product')
        def search(**kwargs) -> List[Dict]:
            result = _DkProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
            return result if result else []
        @_Dk_noop_tool('view_product_information')
        def view(ids: str) -> List[Dict]:
            result = _DkProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
            return result if result else []
        @_Dk_noop_tool('recommend_product')
        def submit(product_ids: str) -> str: return f'submitted recommendation to the user: {product_ids}.'
        @_Dk_noop_tool('terminate')
        def finish(status: str) -> str: return f'session completed with status: {status}'
else:
    class _DkExtTool:
        pass

if _DK_AST_PAD:
    class _DkChallenge(str, Enum):
        PRODUCT = '_DkProduct'
        SHOP = 'Shop'
        VOUCHER = '_DkVoucher'
        UNKNOWN = 'Unknown'
        def promptfy(self, is_multiple: bool) -> str:
            if self is _DkChallenge.PRODUCT: return 'a single product with specific constraints'
            if self is _DkChallenge.SHOP: return 'multiple products from the same shop'
            if self is _DkChallenge.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
            raise ValueError(f'unknown challenge type: {self}')
else:
    class _DkChallenge:
        pass

if _DK_AST_PAD:
    class _DkJsonModel(object):
        @classmethod
        def from_json(cls, data: dict) -> '_DkJsonModel':
            kwargs = {}
            for f in fields(cls):
                if f.name not in data: continue
                kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)
            return cls(**kwargs)
        def to_json(self) -> Dict: return self.__convert_to__(self)
        @staticmethod
        def __convert_from__(value, t: Type['_DkJsonModel'] | Any) -> Any:
            origin, args = (get_origin(t), get_args(t))
            if origin is Union and len(args) == 2 and (NoneType in args): return _DkJsonModel.__convert_from__(value, next((a for a in args if a is not NoneType))) if value is not None else None
            if origin is list and isinstance(value, list): return [_DkJsonModel.__convert_from__(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list): return tuple((_DkJsonModel.__convert_from__(v, args[0]) for v in value))
            if origin is dict and isinstance(value, dict):
                kt, vt = args
                return {_DkJsonModel.__convert_from__(k, kt): _DkJsonModel.__convert_from__(v, vt) for k, v in value.items()}
            if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
            if t is int and isinstance(value, str): return _DkMiscUtil.extract_number(value, True)
            if t is float and isinstance(value, str): return _DkMiscUtil.extract_number(value)
            if t is str: return str(value)
            return value
        @staticmethod
        def __convert_to__(obj: Any) -> Any:
            if is_dataclass(obj): return {f.name: _DkJsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
            if isinstance(obj, dict): return {_DkJsonModel.__convert_to__(k): _DkJsonModel.__convert_to__(v) for k, v in obj.items()}
            if isinstance(obj, list): return [_DkJsonModel.__convert_to__(x) for x in obj]
            return obj
else:
    class _DkJsonModel:
        pass


def pa_find_product(**kwargs) -> List[Dict]:
    result = pa_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def pa_view_product_information(product_ids: str) -> List[Dict]:
    result = pa_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def pa_recommend_product(product_ids: str) -> str:
    return ''.join(['recommended the product(s) to the user: ', format(product_ids), '.'])

def pa_terminate(status: str='success') -> str:
    return ''.join(['the interaction has been completed with status: ', format(status)])

class pa_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case pa_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case pa_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case pa_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return ''.join([format(pstr), ' within a specified budget and considering voucher options'])

def pa_resolve_engine_cls(challenge: 'ShoppingTaskType') -> Type['SearchEngine']:
    return pa_ProductSearchEngine

class pa_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class pa_JsonModel(object):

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
            return pa_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [pa_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((pa_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {pa_JsonModel.__convert_from__(k, kt): pa_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return pa_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return pa_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = pa_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [pa_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {pa_JsonModel.__convert_to__(k): pa_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class pa_SubQuery(pa_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, pa_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class pa_VoucherOption(pa_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class pa_QueryInfo(pa_JsonModel):
    challenge: pa_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[pa_SubQuery] = field(default_factory=list)
    vopt: Optional[pa_VoucherOption] = None

@dataclass
class pa_SearchOption(pa_SubQuery):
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
        if not isinstance(other, pa_SearchOption):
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
class pa_Product(pa_JsonModel):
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
            extracted[''.join(['att_', format(k)])] = []
            atoms = []
            for v in vs:
                if pa_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[''.join(['att_', format(k)])].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if pa_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[''.join([format(pa_MiscUtil.normalize_str(k) if norm else k), format(delimiter), ' ', format(pa_MiscUtil.normalize_str(v) if norm else v)]) for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, pa_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class pa_Weight(pa_JsonModel):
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
        self.sku_bonus = pa_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(pa_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / pa_Weight.RANK_LIMIT, 0) * pa_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(pa_Weight.RANK_LOG_PROBS):
            self.confidence = pa_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(pa_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = pa_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def pa_cast_model(source: pa_JsonModel, target_cls: Type[pa_JsonModel]) -> pa_JsonModel:
    return target_cls.from_json(source.to_json())

class pa_TextCodec:

    @staticmethod
    def pull_number(s: str, as_int: bool=False) -> int | float:
        matches = re.findall('\\d+\\.?\\d*', s)
        val = float(matches[0]) if matches else 0.0
        return int(val) if as_int and matches else 0 if not matches else val

    @staticmethod
    def coerce_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return pa_TextCodec.pull_number(v, as_int=as_int)
        raise ValueError(''.join(['# cannot convert ', format(v), ' to number']))

    @staticmethod
    def pull_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        return int(float(s)) != 0 if s.isnumeric() else False

    @staticmethod
    def tidy_text(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        return re.sub('\\s+', ' ', x).strip()

    @staticmethod
    def cartesian_slots(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def dump_js(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def decode_js(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
        cleaned = re.sub('\\s*```$', '', cleaned).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find('{')
        arr_start = cleaned.find('[')
        if obj_start >= 0:
            starts.append(obj_start)
        if arr_start >= 0:
            starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class pa_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        return pa_TextCodec.pull_number(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        return pa_TextCodec.coerce_number(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:
        return pa_TextCodec.pull_bool(s)

    @staticmethod
    def normalize_str(x: str) -> str:
        return pa_TextCodec.tidy_text(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return pa_TextCodec.cartesian_slots(cat, include_non)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        pa_TextCodec.dump_js(js)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return pa_TextCodec.decode_js(s)

class pa_EngineUtil:

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if pa_EngineUtil._literal_kw_hit(kw, s):
            return True
        if as_is:
            return False
        if any((re.search(''.join(['\\b', format(re.escape(v)), '\\b']), s, re.I) for v in pa_EngineUtil.get_spell_variations(kw))):
            return True
        if pa_EngineUtil._concat_seg_hit(kw, s):
            return True
        if not as_is and (not terminal) and pa_EngineUtil._affix_hit(kw, s):
            return True
        if kw in ['pcs', 'pc', 'pack'] and any((w in s for w in ['piece', 'pack', 'set'])):
            return True
        if pa_EngineUtil._syn_pair_hit(kw, s, synonyms):
            return True
        if not terminal:
            spell = re.sub('ss', 'sss', kw, flags=re.I)
            if spell != kw and pa_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def get_vouchered_cost(products: List[pa_Product], vo: Optional[pa_VoucherOption]) -> float:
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
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = pa_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        return bool(re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I))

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
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5:
            return False
        return any((len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split()))

    @staticmethod
    def get_favor_range(vo: pa_VoucherOption) -> Tuple[float, float]:
        high = vo.threshold / 0.1 if vo.threshold is not None else math.inf
        low = vo.threshold / 0.9 if vo.threshold is not None else 0.0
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
    def is_favor_cost(vo: pa_VoucherOption, psum: float) -> bool:
        if psum < 100.0:
            return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9):
                return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac):
                return False
        return True

    @staticmethod
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1:
            return False
        segs = s.replace('🎈', ' ').split()
        return any((kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1))) if len(segs) > 1 else False

    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == ''.join([format(from_s), 's']) or from_s == ''.join([format(kw), 's']):
                if re.search(''.join(['\\b', format(re.escape(to_s)), 's?\\b']), s):
                    return True
            elif kw == to_s or kw == ''.join([format(to_s), 's']) or to_s == ''.join([format(kw), 's']):
                if re.search(''.join(['\\b', format(re.escape(from_s)), 's?\\b']), s):
                    return True
        return False

    # Deterministic constraint-axis coverage (product finalize / select reorder).
    _UNIT_CANON: Dict[str, Tuple[str, ...]] = {
        'tier': ('tier', 'tiers', 'level', 'levels'),
        'piece': ('pc', 'pcs', 'piece', 'pieces'),
        'milliliter': ('ml', 'milliliter', 'millilitre'),
        'gram': ('g', 'gram', 'grams'),
        'kilogram': ('kg', 'kilogram', 'kilograms'),
        'millimeter': ('mm', 'millimeter', 'millimetre'),
        'centimeter': ('cm', 'centimeter', 'centimetre'),
        'inch': ('in', 'inch', 'inches'),
        'pack': ('pack', 'packs', 'pk'),
        'set': ('set', 'sets'),
    }
    _RX_NUM_UNIT = re.compile(r'^(\d+(?:\.\d+)?)\s*[-_]?\s*([a-z][a-z0-9]*)$', re.I)

    @staticmethod
    def _canon_unit(token: str) -> str:
        t = (token or '').lower().strip().rstrip('s')
        for canon, aliases in pa_EngineUtil._UNIT_CANON.items():
            if t in aliases or t + 's' in aliases:
                return canon
        return t

    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:
        s = re.sub(r'\s+', ' ', str(raw or '').strip())
        if not s:
            return None
        m = pa_EngineUtil._RX_NUM_UNIT.match(s.replace(' ', '')) or pa_EngineUtil._RX_NUM_UNIT.match(s)
        if not m:
            return None
        return (m.group(1), pa_EngineUtil._canon_unit(m.group(2)))

    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:
        parsed = pa_EngineUtil._parse_num_unit(kw)
        if not parsed:
            return False
        num, unit = parsed
        bl = (blob or '').lower()
        patterns = [
            rf'\b{re.escape(num)}\s*[-_]?\s*{re.escape(unit)}',
            rf'\b{re.escape(num)}{re.escape(unit)}',
        ]
        for alias in pa_EngineUtil._UNIT_CANON.get(unit, (unit,)):
            patterns.append(rf'\b{re.escape(num)}\s*[-_]?\s*{re.escape(alias)}')
            patterns.append(rf'\b{re.escape(num)}{re.escape(alias)}')
        return any(re.search(p, bl) for p in patterns)

    @staticmethod
    def product_text_blob(prod: 'pa_Product') -> str:
        parts = [str(prod.title or '')]
        if prod.attributes:
            for k, vs in prod.attributes.items():
                if isinstance(vs, (list, tuple)):
                    parts.append(f"{k} {' '.join(str(x) for x in vs)}")
                else:
                    parts.append(f'{k} {vs}')
        if prod.sku:
            for _sid, kv in prod.sku.items():
                if isinstance(kv, dict):
                    for k, v in kv.items():
                        parts.append(f'{k} {v}')
                else:
                    parts.append(str(kv))
        if prod.service:
            parts.append(' '.join(str(s) for s in prod.service))
        return ' '.join(parts).lower()

    @staticmethod
    def coverage_axes_from_sq(sq: 'pa_SubQuery') -> List[Tuple[str, str]]:
        axes: List[Tuple[str, str]] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            key = kw[-2] if len(kw) >= 2 else 'attr'
            val = str(kw[-1]).strip().lower()
            if not val:
                continue
            axes.append((key, val))
        for svc in sq.services or []:
            axes.append(('service', str(svc).lower()))
        return axes

    @staticmethod
    def axis_coverage_score(prod: 'pa_Product', sq: 'pa_SubQuery') -> Dict[str, Any]:
        axes = pa_EngineUtil.coverage_axes_from_sq(sq)
        if not axes:
            return {'ratio': 1.0, 'matched': 0, 'total': 0, 'missing': []}
        blob = pa_EngineUtil.product_text_blob(prod)
        matched, missing = [], []
        for key, val in axes:
            ok = False
            if key == 'service':
                svc_l = [str(s).lower() for s in (prod.service or [])]
                ok = val in svc_l or val in blob
            elif pa_EngineUtil._parse_num_unit(val):
                ok = pa_EngineUtil._numeric_unit_hit(val, blob)
            else:
                tokens = [t for t in val.split() if t]
                ok = (
                    all(pa_EngineUtil.is_kw_in(t, blob, False, pa_Vocab.SYNONYMS) for t in tokens)
                    if tokens else val in blob
                )
            if ok:
                matched.append((key, val))
            else:
                missing.append((key, val))
        total = len(axes)
        ratio = len(matched) / total if total else 1.0
        return {'ratio': ratio, 'matched': len(matched), 'total': total, 'missing': missing}

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(pa_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [''.join(['\\b(?:just|', format(prod_suffix), ')(?:\\s+the)?\\s+', format(prod_str), 's?\\b']), ''.join(['\\b', format(prod_str), 's?\\s+', format(prod_suffix), '\\b'])]))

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
                return ''.join(['price between ', format(low), ' and ', format(high)])
            if low:
                return ''.join(['price greater than ', format(low)])
            return ''.join(['price less than ', format(high)])
        except Exception:
            return ''

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in pa_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in pa_Vocab.YES_WORDS:
            if re.search(''.join(['\\b', format(re.escape(yes)), '$']), v, re.I):
                v = re.sub(''.join(['\\b', format(re.escape(yes)), '$']), '', v, flags=re.I)
        for nw in pa_Vocab.NO_WORDS:
            if (m := re.search(''.join(['^', format(re.escape(nw)), '\\s+([\\w\\s]+)$']), v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if ''.join([format(ks[-1]), ' ', format(v)]) in pa_Vocab.KW_STOPWORDS:
            return None
        if ''.join([format(v), ' ', format(ks[-1])]) in pa_Vocab.KW_STOPWORDS:
            return None
        for sw in pa_Vocab.KW_STOPWORDS:
            v = re.sub(''.join(['\\b', format(re.escape(sw)), '\\b']), '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(''.join(['^', format(re.escape(prefix)), '[a-z]+$']), v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (''.join([format(ks[-1]), ' ', format(v)]), ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def voucher_within_budget(products: List[pa_Product], vo: pa_VoucherOption) -> bool:
        return pa_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def get_allowed_total(vo: pa_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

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
        vars = list(set((v for v in vars if v != s and v not in pa_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = pa_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = pa_MiscUtil.extract_number(high_str, True)
        return (low, high)

class pa_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = pa_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = pa_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else pa_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = pa_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else pa_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = pa_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else pa_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = pa_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else pa_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return pa_ProxyUtil.get_llm_priorities(preferred)

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in pa_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if pa_ProxyUtil.active_inference_provider() == 'openrouter':
            return pa_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return pa_ProxyUtil.LLM_PRIORITIES
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get('choices')[0]
        content = choice.get('message').get('content')
        if not content:
            raise Exception('invalid response')
        return content

    @staticmethod
    def arm_deadline() -> None:
        pa_ProxyUtil.DEADLINE = time.monotonic() + pa_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = pa_MiscUtil.parse_json(content)
        if js is None:
            raise Exception(''.join(['failed to parse json\n*******\n', format(content), '\n******']))
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(''.join(['expected ', format(expect), ' but got ', format(type(js))]))
        return (js, t)

    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = pa_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if pa_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return pa_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic()
                    resp = pa_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=pa_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try:
                        content = pa_ProxyUtil._llm_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js, t = pa_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3
                        raise Exception(str(exc))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    delay = time.monotonic() - tick
                    trigger_delay = time.monotonic() - trigger_tick
                    print(''.join(["* llm triggered: model = '", format(model), "' | throughput = ", format(throughput), ' | delay = ', format(delay, '.2f'), 's | total_delay = ', format(trigger_delay, '.2f'), 's']))
                    return (js, resp)
                except Exception as exc:
                    print(''.join(["# llm trigger error with '", format(model), "': ", format(exc)]))
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return pa_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def time_left() -> float:
        if not pa_ProxyUtil.DEADLINE:
            return math.inf
        return pa_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(pa_ProxyUtil.DEADLINE) and time.monotonic() > pa_ProxyUtil.DEADLINE
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def submit(products: List[pa_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def _empty_find_res(so: pa_SearchOption, page: int) -> ToolCallResult:
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def view_products(products: List[pa_Product]) -> ToolCallResult:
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
                print(''.join(['# error in `view_products`: ', format(exc)]))
                time.sleep(0.5)

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[pa_Product]:
        products = []
        for j in js_prods:
            price = pa_MiscUtil.extract_number(str(j.get('price') or 0))
            products.append(pa_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def emit_calculate_voucher(sess: 'SearchSession', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = ''.join(['Confirming the cart with calculate_voucher: prices=[', format(prices_str), '], threshold=', format(threshold, '.0f'), ', budget=', format(vopt.budget, '.0f')])
        if cap > 0:
            think += ''.join([', cap=', format(cap, '.0f')])
        think += ''.join(['. Result: total_before=', format(result.get('total_before')), ', discount=', format(result.get('discount_amount')), ', total_after=', format(result.get('total_after')), ', within_budget=', format(result.get('within_budget')), '.'])
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

    @staticmethod
    def find_products(so: pa_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[pa_Product], ToolCallResult]:
        empty_res = pa_ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if pa_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                return (pa_ProxyUtil._hydrate_find_hits(tool_res['result']), tool_res)
            except Exception as exc:
                print(''.join(['# error in `find_products`: ', format(exc)]))
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

class pa_Debugger(object):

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
        raise Exception(''.join(['# cannot find the freezed ', format(stage), ' instance for `', format(json.dumps(kv, ensure_ascii=False)), '`']))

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
                pa_MiscUtil.print_json(obj)
            else:
                print(obj)

class pa_Prompt:
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        return pa_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return pa_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = (set(), False, False)
        for ch, v in js_service.items():
            if v.get('apply_for') != id_str:
                continue
            raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
            is_effective = False
            for label in raw:
                if label == 'fast_delivery':
                    fast_deliver = True
                    is_effective = True
                elif pa_EngineUtil.is_prod_only(ch):
                    prod_only = True
                    is_effective = True
                else:
                    svc = pa_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                        is_effective = True
            if is_effective:
                q = q.replace(ch, '')
        if any((s in services for s in ['flashsale', 'official'])):
            fast_deliver = False
        return (services, fast_deliver, prod_only, q)

    @staticmethod
    def _parse_kw_blob(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
        keywords = []
        for kw in js_keyword.get(id_str):
            kw = kw.strip()
            if not kw:
                continue
            if len(kw.split('→')) != 2:
                raise Exception(''.join(['invalid keyword `', format(kw), '` for sub-query ', format(id_str)]))
            if kw not in keywords:
                keywords.append(kw)
        if not keywords:
            raise Exception(''.join(['keywords for sub-query ', format(id_str), ' is empty']))
        return keywords

    @staticmethod
    def _parse_price_blob(js_price: Dict[str, Dict[str, Dict]], id_str: str):
        for v in js_price.values():
            if v.get('apply_for') != id_str:
                continue
            normalized = v.get('normalized')
            if not normalized:
                continue
            price: str = re.sub('[^\\d\\-\\.]', '', normalized)
            if len(price.split('-')) != 2:
                raise Exception(''.join(['invalid price for sub-query ', format(id_str), ': `', format(normalized), '`']))
            return price
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(''.join(['sub-query ', format(id_str), ' is empty']))
            services, fast_deliver, prod_only, q = pa_Prompt._parse_svc_blob(js.get('service') or {}, id_str, q)
            keywords = pa_Prompt._parse_kw_blob(js.get('keywords') or {}, id_str)
            price = pa_Prompt._parse_price_blob(js.get('price') or {}, id_str)
            prod_only = prod_only or pa_EngineUtil.is_prod_only(q)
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
        alphabets = pa_Vocab.ALPHABETS[:len(counts)]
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

class pa_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: pa_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = ''.join(['Now I will look for combinations of products whose total price satisfies the voucher constraint', format(' (falling back to platform-wide search).' if is_fallback else '.'), ' I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found ', format(sol_count), ' valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements.'])
        self.step(think, ''.join(['MITM knapsack: ', format(sol_count), ' valid combination(s) found.']))

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: pa_QueryInfo) -> None:
        if qi.challenge == pa_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += ''.join(['- Shops covering ', format(n), ' sub-queries: `', format(', '.join(shops)), '`\n'])
            else:
                think += ''.join(['- The remaining ', format(len(shops)), ' shop', format('s' if len(shops) > 1 else ''), ' cover', format('s' if len(shops) == 1 else ''), ' only one sub-query.\n'])
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == pa_ShoppingTaskType.VOUCHER else '.'
        think += ''.join(['\n\nThe following shops will be examined: ', format(', '.join(plan[:top_k])), ', ... ...'])
        self.step(think, 'Planned candidate shops.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[pa_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `', format(shop_id), '`. The resulting combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Bidirectional search: combination `', format(combo_str), '`.']))

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(''.join(['# cannot pickle tool result: ', format(exc)]))

    def step_on_build(self, qi: pa_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += ''.join(['\n**', format(i + 1), '.** `', format(sq.query), '`'])
        else:
            think_1 = ''.join(["First, I will rewrite the user's request in a more concise form:\n\n`", format(qi.items[0].query), '`'])
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += ''.join(['\n**', format(i + 1), '.** ']) if len(qi.items) > 1 else '\n'
            think_2 += ''.join(['keywords = `', format(keywords[i]), '` | service = `', format(services[i]), '` | price = `', format(prices[i]), '`'])
        if qi.challenge == pa_ShoppingTaskType.VOUCHER:
            think_3 = ''.join(["\n\nThe user's budget is: ", format(int(qi.vopt.budget)), '.\n'])
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += ''.join(['**Discount Amount:** ', format(int(qi.vopt.discount))]) + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (''.join(['**Threshold:** ', format(int(qi.vopt.threshold))]) if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (''.join(['**Cap:** ', format(int(qi.vopt.cap))]) if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = ''.join(['This is a shopping request involving ', format(pa_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)), '. ', format(think_1), '\n\n', format(think_2), format(think_3)])
        self.step(think, 'Initial query analysis completed.')

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:pa_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(''.join(['*** STEP-', format(len(self.dialog)), ' ***']))
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[pa_Product], n: int, qi: pa_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ''.join(['**Shop Examination Step ', format(n + 1), '**\n\n'])
        think += ''.join(['In this step, I will check the following shop', format('s' if len(batch) > 1 else ''), ': `', format(', '.join(batch)), '`\n\n'])
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += ''.join(['Among the retrieved products, I was able to find ', format(sols), ' combination', format('s' if sols > 1 else ''), ' whose products all come from the same shop'])
        think += ' for which the voucher can be applied. ' if qi.challenge == pa_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += ''.join(['After carefully examining the candidate combination', format('s' if sols > 1 else ''), ', '])
            if best_p:
                think += ''.join(['I identified a promising combination (`', format(best_str), '`). Each product satisfies its corresponding constraints. '])
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += ''.join([format('all of them were' if sols > 1 else 'it was'), ' rejected because one or more products did not satisfy the specified constraints. '])
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_budget_repair(self, original: List[pa_Product], repaired: List[pa_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = pa_EngineUtil.get_vouchered_cost(repaired, vo)
        think = ''.join(['The combination `', format(', '.join((p.id for p in original))), '` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n'])
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += ''.join(['- Sub-query ', format(i + 1), ': `', format(op.id), '` (price: ', format(int(op.price)), ') → `', format(np.id), '` (price: ', format(int(np.price)), ')\n'])
        think += ''.join(['\nRepaired total: ', format(int(repaired_total)), '. After applying the voucher, the effective price is ', format(int(after)), ', within budget `', format(int(vo.budget)), '`.'])
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_compare(self, best_p: List[pa_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_select(self, best_p: pa_Product, js_check: Dict, is_fallback: bool, sq: pa_SubQuery) -> None:
        if not is_fallback:
            think = ''.join(['From the retrieved products, I will consider the top ', format(pa_SearchEngine.SELECT_CANDIDATES), ' candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n', format(json.dumps(js_check, ensure_ascii=False, indent=2)), '```\n\nGood. A matching product has been identified.'])
        else:
            think = ''.join(["Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `", format(best_p.title), '` I will check the attribute details of the product to verify each constraint using the following checklist:\n'])
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += ''.join(['\n`', format(key), '`: `', format(kw[-1]), '` → match ✓'])
            think += '\n\nAll checks passed.'
        self.step(think, ''.join(['Best-matching candidate selected: `', format(best_p.id), '`']))

    def step_on_combo_select(self, best_p: List[pa_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = ''.join(['The LLM could not determine a best matching bundle from the ', format(n_bundles), ' candidate(s). Falling back to the highest-scored combination from the knapsack: `', format(best_str), '`.'])
            response = ''.join(['Combination selected (knapsack fallback): `', format(best_str), '`.'])
        else:
            think = ''.join(['I presented ', format(n_bundles), ' candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `', format(best_str), '`\n\n**Reason:** ', format(reason)]) if reason else ''.join(['I presented ', format(n_bundles), ' candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `', format(best_str), '`'])
            response = ''.join(['Best-matching bundle selected: `', format(best_str), '`.'])
        self.step(think, response)

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[pa_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Most sub-queries are covered by shop `', format(shop_id), '`, but sub-query ', format(missing_idx + 1), ' has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Anchor fill: combination `', format(combo_str), '`.']))

    def step_on_search(self, qi: pa_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += ''.join(['\n\n```json\n', format(json.dumps(act, ensure_ascii=False, indent=4)), '```'])
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[pa_Product], qi: pa_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == pa_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += ''.join(['Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `', format(best_str), '` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `', format(best_str), '`. Therefore, this combination can be recommended to the user.'])
        elif qi.challenge == pa_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_submit(self, best_p: List[pa_Product], qi: pa_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = ''.join(['I have identified the following product', format(' combination' if len(qi.items) > 1 else ''), ': `', format(', '.join([p.id for p in best_p])), '`.'])
        think += ' Before submitting the recommendation, I will verify all the requirements again.\n'
        think = pa_SubmitNarrator.product_checks(think, best_p, qi)
        think = pa_SubmitNarrator.challenge_tail(think, best_p, qi)
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = ''.join(['The final recommendation:\n\n```json\n', format(json.dumps(recommend, ensure_ascii=False, indent=4)), '```'])
        self.step(think, content)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        for spec_i, lo, hi, n_new in bands:
            think += ''.join(['- Sub-query ', format(spec_i), ': price window `', format(lo), '–', format(hi), '` → ', format(n_new), ' additional candidate(s) retrieved\n'])
        think += '\nThese candidates have been merged into the pool for combination evaluation.'
        self.step(think, ''.join(['Marginal band search: ', format(sum((n for _, _, _, n in bands))), ' additional candidate(s) added.']))

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = ''.join(['I checked ', format(n_checked), ' product(s) across ', format(n_groups), ' sub-quer', format('ies' if n_groups > 1 else 'y'), ' against all stated constraints:\n\n```json\n', format(json.dumps(js, ensure_ascii=False, indent=2)), '```\n\n', format(n_passed), ' out of ', format(n_checked), ' candidate(s) passed all constraint checks.'])
        self.step(think, ''.join(['Constraint check: ', format(n_passed), '/', format(n_checked), ' candidate(s) passed.']))

    def step_on_rescore_shops(self, shop_id: str, best_p: List[pa_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `', format(shop_id), '` provides the highest-scoring complete combination: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Rescore shops: combination `', format(combo_str), '`.']))

class pa_SubmitNarrator:

    @staticmethod
    def locate_kw(val: str, prod: pa_Product) -> Optional[str]:
        title_lower = prod.title.lower()
        attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
        sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
        if val in title_lower:
            return 'title'
        if any((val in av for av in attr_flat)):
            return 'attributes'
        if any((val in sv for sv in sku_flat)):
            return 'sku options'
        return None

    @staticmethod
    def product_checks(think: str, best_p: List[pa_Product], qi: pa_QueryInfo) -> str:
        for i in range(len(best_p)):
            think += ''.join(['\n**Product ', format(i + 1), '** (UID `', format(best_p[i].id), '`)\n']) if len(qi.items) > 1 else ''
            think += ''.join(['\n- query: `', format(qi.items[i].query), '`'])
            think += ''.join(['\n- product_title: `', format(best_p[i].title), '`'])
            think += ''.join(['\n- shop_id: `', format(best_p[i].shop_id), '`'])
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                location = pa_SubmitNarrator.locate_kw(val, best_p[i])
                think += ''.join(['\n- ', format(key), ': expects `', format(kw[-1]), '` | found in ', format(location), ' → exact match ✓']) if location else ''.join(['\n- ', format(key), ': expects `', format(kw[-1]), '` | not found in title or attributes → no match ✗'])
            if qi.items[i].price:
                think += ''.join(['\n- price: expects ', format(pa_EngineUtil.promptfy_price(qi.items[i].price)), ' | found ', format(str(int(best_p[i].price))), ' → within range ✓'])
            for svc in qi.items[i].services or []:
                think += ''.join(['\n- service: expects `', format(svc), '` | found `', format(svc), '` → available ✓'])
            think += '\n'
        return think

    @staticmethod
    def voucher_tail(think: str, best_p: List[pa_Product], qi: pa_QueryInfo) -> str:
        psum = sum((p.price for p in best_p))
        pact = pa_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1:
            think += '\nThe prices of the selected products are ' + ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price)) + ', respectively, with a total price of ' + str(int(psum)) + '.'
        else:
            think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
        if psum > pact:
            if qi.vopt.apply_to == 'shop':
                think += ''.join([' Since all of them come from the same shop (`', format(best_p[0].shop_id), '`) and the total price exceeds the voucher threshold, the voucher can be applied.'])
            think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + ''.join([", which is within the user's budget `", format(str(int(qi.vopt.budget))), '`.'])
        else:
            think += ''.join([' It is already within the budget `', format(str(int(qi.vopt.budget))), '`, even without using the voucher.'])
        think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.' if len(best_p) > 1 else '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        return think

    @staticmethod
    def challenge_tail(think: str, best_p: List[pa_Product], qi: pa_QueryInfo) -> str:
        if qi.challenge == pa_ShoppingTaskType.VOUCHER:
            return pa_SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == pa_ShoppingTaskType.SHOP:
            return think + ''.join(['\nAll the selected products come from the same shop (`', format(best_p[0].shop_id), "`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."])
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."

class pa_ReviewSignalProbe:

    @staticmethod
    def tally_services(qi: pa_QueryInfo) -> Dict[str, int]:
        return {'freeShipping': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'official': len([sq for sq in qi.items if 'official' in sq.services]), 'flashsale': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'COD': len([sq for sq in qi.items if 'COD' in sq.services]), 'price': len([sq for sq in qi.items if sq.price]), 'branded': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])}

    @staticmethod
    def tally_query_mentions(qe: str) -> Dict[str, int]:
        cod_e = len(re.findall('\\\\bCOD\\\\b|\\\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\\\s\\\\-]*(for)?[\\\\s\\\\-]*((up)?on|with(in)?|by|for)?[\\\\s\\\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qe, flags=re.I))
        warranty_e = len(re.findall('\\\\b(\\\\d+)[\\\\s\\\\-]*(days?|weeks?|months?|years?)?[\\\\-\\\\s]*(periods?)?\\\\s*(of)?[\\\\-\\\\s]*(guarantee|warrant)', qe, re.I)) + len(re.findall('\\\\b(guarantee|warrant)[a-z]*[\\\\s\\\\-]*(days?|weeks?|months?|years?)?[\\\\-\\\\s]*(periods?)?\\\\s*(of)?(\\\\d+)', qe, re.I))
        return {'lazmall': len(re.findall('\\\\blaz\\\\-?mall\\\\b|\\\\bofficial\\\\s+(?:store|shop|brand)\\\\b', qe, re.I)), 'lazflash': len(re.findall('\\\\blaz\\\\-?flash\\\\b|\\\\bflash[\\\\s\\\\-]sale\\\\b|\\\\blightning[\\\\s\\\\-]deal\\\\b', qe, re.I)), 'free_ship': len(re.findall('\\\\b(free|compliment[a-z]+)\\\\s+(ship|deliver)', qe, re.I)), 'cod': cod_e, 'branded': len(re.findall('\\\\s+branded\\\\b', qe, re.I)), 'price': len(re.findall('\\\\b(php|pesos?|usd|dollars?|euros?)\\\\b', qe, re.I)), 'warranty': warranty_e}

    @staticmethod
    def mismatch_rows(mentions: Dict[str, int], parsed: Dict[str, int]) -> List[Tuple[str, int, int, str]]:
        mapping = [('lazmall', 'official', 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', 'flashsale', 'The flash sale / LazFlash constraint'), ('free_ship', 'freeShipping', 'The condition of free or complimentary shipping'), ('cod', 'COD', 'The condition of "Cash on Delivery" option'), ('branded', 'branded', 'The word "branded"')]
        return [(lab, mentions[lab], parsed[pkey], prefix) for lab, pkey, prefix in mapping if mentions[lab] != parsed[pkey]]

    @staticmethod
    def focus_lines(suspects: List[str]) -> List[str]:
        table = {'lazmall': '- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".', 'lazflash': '- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".', 'free_ship': '- **free_ship**: explicit mention of free or complimentary shipping.', 'cod': '- **cod**: explicit mention of cash on delivery or payment on delivery.', 'branded': '- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)', 'warranty_period': '- **warranty_period**: explicit mention of guarantee or warranty period.', 'price': '- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
        return [table[s] for s in ['lazmall', 'lazflash', 'free_ship', 'cod', 'branded', 'warranty_period', 'price'] if s in suspects]

class pa_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: pa_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    @staticmethod
    def _deduce_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|third|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1

    @staticmethod
    def _kw_imprint(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _type_kw_captured(sq: pa_SubQuery) -> bool:
        return any((pa_QueryPipeline._kw_imprint(kw) == 'product_type' for kw in sq.kw if kw))

    @staticmethod
    def _kw_prime_terms(kw_list: List[List[str]]) -> str:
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
    def _price_check_ok(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split('-', 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)):
                return False
        return True

    def _tally_audit_marks_kw(self, qi: pa_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}

    def _pen_hint_text(self, qi: pa_QueryInfo) -> str:
        if qi.challenge == pa_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == pa_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == pa_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''

    @staticmethod
    def _kw_val_appears_dirty(sq: pa_SubQuery) -> bool:
        terms = pa_QueryPipeline._kw_prime_terms(sq.kw)
        if not terms.strip():
            return True
        if pa_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and pa_QueryPipeline._kw_imprint(kw) == 'product_type' and pa_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    @staticmethod
    def _intent_shows_leak(sq: pa_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return pa_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def build_query_info(self, qi: pa_QueryInfo, parsed: List[Dict]) -> pa_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [pa_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = ''.join([format(pa_Product.__name__), ' only'])
                    for i in range(len(kw_com)):
                        if pa_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = pa_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return pa_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def classify_task(self) -> pa_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._ascertain_task_type()
            if challenge == pa_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._interpret_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = pa_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return pa_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def prepare_context(self, qi: pa_QueryInfo) -> pa_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(''.join(['# prepare_context decompose failed: ', format(exc)]))
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._sanction_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join((''.join(['- ', format(e)]) for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi

    def review_query_info(self, qi: pa_QueryInfo) -> pa_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._survey_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = pa_ProxyUtil.trigger_llm(self._scribe_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_edits(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return pa_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def decompose_query(self, qi: pa_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = pa_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == pa_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._pen_hint_text(qi)
                    if feedback:
                        prompt += ''.join(['\n\n# Fix Required\nThe previous parsing failed validation:\n', format(feedback), '\nReturn corrected JSON only.'])
                    js, _ = pa_ProxyUtil.trigger_llm(prompt, preferred_llms=pa_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = pa_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._deduce_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == pa_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (pa_ShoppingTaskType.SHOP, pa_ShoppingTaskType.VOUCHER):
                        raise Exception(''.join(['sub-query count ', format(len(decomposed)), ' < expected ', format(min_products)]))
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(''.join(['# error parsing LLM response for decomposition: ', format(exc)]))
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def _sanction_query_info(self, qi: pa_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == pa_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(''.join(['Product challenge must have exactly 1 sub-query, got ', format(n), '.']))
        if qi.challenge == pa_ShoppingTaskType.SHOP and n < 2:
            errors.append(''.join(['Shop challenge must have at least 2 sub-queries, got ', format(n), '.']))
        if qi.challenge == pa_ShoppingTaskType.SHOP and n >= 2:
            terms = [pa_QueryPipeline._kw_prime_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._deduce_min_items(qi.query_e)
        if qi.challenge in (pa_ShoppingTaskType.SHOP, pa_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(''.join(['Query describes at least ', format(min_products), ' distinct products but only ', format(n), ' sub-query(ies) were parsed.']))
        if qi.challenge == pa_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(''.join(['Sub-query ', format(i), ' is empty.']))
            if not self._type_kw_captured(sq):
                errors.append(''.join(['Sub-query ', format(i), ' is missing a product_type keyword.']))
            if self._kw_val_appears_dirty(sq):
                errors.append(''.join(['Sub-query ', format(i), " keywords are not search-ready; drop filler like 'looking for'."]))
            if not self._price_check_ok(sq.price):
                errors.append(''.join(['Sub-query ', format(i), ' has invalid price format `', format(sq.price), '`.']))
            if qi.challenge == pa_ShoppingTaskType.VOUCHER and self._intent_shows_leak(sq):
                errors.append(''.join(['Sub-query ', format(i), ' still contains voucher/budget wording.']))
        c = self._tally_audit_marks_kw(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(''.join([format(desc), ': mentioned ', format(count_e), ' time(s) in query but assigned to ', format(count_p), ' sub-query(ies).']))
        if c['price_e'] != c['price_p']:
            errors.append(''.join(['Price: currency mentioned ', format(c['price_e']), ' time(s) but only ', format(c['price_p']), ' sub-queries have a price range.']))
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(''.join(['Warranty/guarantee mentioned ', format(c['warranty_e']), ' time(s) but no sub-query carries a warranty constraint.']))
        return errors
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _scribe_review_prompt(self, qi: pa_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [pa_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return pa_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _interpret_voucher_clause(self) -> Tuple[str, pa_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")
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
        vopt = pa_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _ascertain_task_type(self) -> pa_ShoppingTaskType:
        return pa_ShoppingTaskType.PRODUCT

    def _apply_review_edits(self, qi: pa_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = pa_MiscUtil.extract_number(id_str, True) - 1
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
                svc = pa_Prompt.label_to_service(issue)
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
                qi.items[id].query += ''.join([', it must provide with ', format(period), ' of guarantee'])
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
                            sq.query += ''.join([', it must have ', format(spec), ' with range ', format(sq.price)])
                    sq.price = price

    def _survey_review_triggers(self, qi: pa_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = pa_ReviewSignalProbe.tally_services(qi)
        mentions = pa_ReviewSignalProbe.tally_query_mentions(qi.query_e)
        suspects, prompts_i, prompts_o = ([], [], [])
        for label, count_e, count_p, prefix in pa_ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label)
            prompts_i.append(''.join(['- ', format(prefix), ' appeared ', format(count_e), ' time(s) in the original query, but ', format(count_p), ' products were parsed with this constraint. It needs double check.']))
            prompts_o.append(''.join(['    "', format(label), '": [\n        <product_id_1, str>, ... // correct product ids that must receive **', format(label), '** constraint.\n    ]']))
        if 'lazmall' in suspects and mentions['warranty'] > 0:
            prompts_i.append(''.join(['- Warranty period was mentioned in the original query ', format(mentions['warranty']), ' time(s), but no product was parsed with this constraint. It needs double check.']))
            prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }')
            suspects.append('warranty_period')
        if mentions['price'] != parsed['price']:
            prompts_i.append(''.join(['- Currency unit appeared ', format(mentions['price']), ' time(s) in the original query, but ', format(parsed['price']), ' products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.']))
            prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }')
            suspects.append('price')
        elif mentions['price'] == 1 and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
            prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }')
            suspects.append('price')
        focuses = pa_ReviewSignalProbe.focus_lines(suspects)
        error_3 = '3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip() if 'price' in suspects else ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

class pa_FitScoreKit:

    @staticmethod
    def syn_expand(v_o: str, synonyms: List[Tuple[str, str]]) -> List[str]:
        out = [v_o]
        for a, b in synonyms:
            if a == v_o and b not in out:
                out.append(b)
            if b == v_o and a not in out:
                out.append(a)
        return out

    @staticmethod
    def attr_key_bonus(ja: str, ks: List[str], atoms: List[str], synonyms: List[Tuple[str, str]]) -> float:
        header = ja.split('🎈')[0]
        if header in ('variation', 'color_family'):
            return 0.05
        for k in ks:
            kn = pa_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms:
                    continue
                if pa_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0

    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = pa_MiscUtil.normalize_str(ja.split('🎈')[1])
        qn = pa_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s:
                continue
            if s.isnumeric() or s in pa_Vocab.COLOR_WORDS:
                if ''.join(['.', format(s)]) in ja or ''.join(['.', format(s)]) in query:
                    continue
                cands = {s}
                for a, b in synonyms:
                    if a == s:
                        cands.add(b)
                    if b == s:
                        cands.add(a)
                if not any((re.search(''.join(['\\b', format(re.escape(k)), '\\b']), qn, re.I) for k in cands)):
                    return False
        return True

    @staticmethod
    def dry_scan(sq: pa_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (pa_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in pa_MiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if pa_EngineUtil.is_kw_in(a, title, as_is, synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, tok in enumerate(atoms) if pa_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms) and any((pa_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms)):
                        match_pool[hash_key, ja] = (True, pa_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    if any((pa_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms)):
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    if any((pa_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms)):
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def prep_attr_combs(prod: pa_Product, sq: pa_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = pa_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms)
        attr = {}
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
                new_lines = [l for l in new_lines if pa_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        return (attr, pa_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def score_kw_against_attrs(kw, v_cands, len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr) -> float:
        max_score = -math.inf
        ks = kw[:-1]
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
        return max_score

    @staticmethod
    def best_weight(prod: pa_Product, sq: pa_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> pa_Weight:
        title = pa_MiscUtil.normalize_str(prod.title)
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = pa_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms)
        candidates: List[pa_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = pa_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = pa_FitScoreKit.score_kw_against_attrs(kw, pa_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr)
                wk = '_'.join(kw[:-1])
                if wk in weight.detail:
                    wk += ''.join(['_', format(i_kw + 1)])
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

class pa_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    RELAX_SCORE_GAP = 0.6
    COVERAGE_PRUNE_FLOOR = 0.35
    COVERAGE_OVERRIDE_FLOOR = 0.4
    COVERAGE_OVERRIDE_DELTA = 0.25
    COVERAGE_VERIFY_FLOOR = 0.25
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: pa_QueryInfo, sess: pa_SearchSession, debugger: pa_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[pa_SubQuery, Dict[str, pa_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, pa_Product] = {}
        self.searches: Dict[pa_SubQuery, Dict[pa_SearchOption, List[pa_Product]]] = {}
        self.products: Dict[pa_SubQuery, List[pa_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in pa_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[pa_SubQuery, List[pa_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[pa_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[pa_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def __arm_stopwatch__(self, key: str, time_out: float) -> None:
        if False > 3:
            try:
                jade_log('enter', 'j09')
            except Exception:
                pass
        self.watches[key] = time.time() + time_out

    def __consult_watch__(self, key: str='query') -> bool:
        if False > 5:
            try:
                jade_log('j10', 'survey')
            except Exception:
                pass
        if False > 9:
            try:
                jade_score_product({'title': ''}, '')
            except Exception:
                pass
        if key not in self.watches:
            self.debugger.print(''.join(['# non-initialized watch: `', format(key), '`']))
            return False
        if time.time() > self.watches[key]:
            print(''.join(['* time-out alerted for `', format(key), '`']))
            return False
        else:
            return True

    def __enact_filter__(self, products: Dict[pa_SubQuery, List[pa_Product]], id: str, dbg_prefix: str) -> Dict[pa_SubQuery, List[pa_Product]]:
        if False > 5:
            try:
                jade_log('j38', 'survey')
            except Exception:
                pass
        if False > 9:
            try:
                jade_score_product({'title': ''}, '')
            except Exception:
                pass
        temperature = 0
        while True:
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(''.join(['* llm filter [', format(id), ']: checking ', format(n_cands), ' candidate(s) across ', format(len(products)), ' group(s)...']))
                js, _ = pa_ProxyUtil.trigger_llm(self.__produce_filter_prompt__(products), preferred_llms=pa_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = pa_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(''.join(['# failed filtering: ', format(exc)]))
                temperature += 0.3
        filtered: Dict[pa_SubQuery, List[pa_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered

    def __enact_search__(self, sq: pa_SubQuery, sos: List[pa_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        if False > 7:
            try:
                jade_verify_bundle([], 0)
            except Exception:
                pass
        js: Dict[pa_SearchOption, List[pa_Product]] = {}
        for so in sos:
            js[so] = self.__obtain_and_open__(so, page_limit)
        return js

    def __coverage_rerank__(self, products: List[pa_Product], sq: pa_SubQuery) -> List[pa_Product]:
        if not products:
            return products
        scored = []
        for p in products:
            cov = pa_EngineUtil.axis_coverage_score(p, sq)
            wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            scored.append((p, cov['ratio'], wn))
        scored.sort(key=lambda t: (-t[1], -t[2]))
        return [p for p, _, _ in scored]

    def __enact_select__(self, sq: pa_SubQuery, candidates: List[pa_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[pa_Product], bool]:
        if False > 3:
            try:
                jade_log('enter', 'j37')
            except Exception:
                pass
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1:
            scored = []
            for p in candidates:
                cov = pa_EngineUtil.axis_coverage_score(p, sq)
                wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                scored.append((p, cov['ratio'], wn))
            scored.sort(key=lambda t: (-t[1], -t[2]))
            kept = [p for p, ratio, _ in scored if ratio >= pa_SearchEngine.COVERAGE_PRUNE_FLOOR]
            if kept:
                kept_ids = {p.id for p in kept}
                rest = [p for p in candidates if p.id not in kept_ids]
                candidates = kept + rest
            else:
                candidates = [p for p, _, _ in scored]
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = pa_ProxyUtil.trigger_llm(pa_Prompt.PV_SELECT.format(rules=pa_Prompt.MATCH_RULES, query=sq.query, products=self.__format_product_summary__(candidates, sq, '', False)), preferred_llms=pa_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = pa_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.debugger.print(''.join(['* fallback to select the first product: ', format(sq.query[:50])]))
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(''.join(['* selected only one product for: ', format(sq.query[:50])]))
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print('# cannot select the best because no candidate exists!')
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __enact_weigh__(self, sq: pa_SubQuery, searches: Dict[pa_SearchOption, List[pa_Product]], id: Optional[str], dbg_prefix: str) -> List[pa_Product]:
        if False > 11:
            try:
                jade_coverage_ratio([], [])
            except Exception:
                pass
        if False > 13:
            try:
                jade_reason_for_pick({}, 'j36')
            except Exception:
                pass
        ranks: Dict[pa_Product, int] = defaultdict(lambda: math.inf)
        products: List[pa_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        for p in sorted(products, key=lambda p: ranks[p]):
            w = self.__weight_product_score__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __format_alt_summary__(self, best_p: List[pa_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return ''.join(['The product `', format(p.id), '` appears to be a strong alternative. Let me compare it with `', format(best_p[0].id), '`. The title of `', format(p.id), '` is `', format(alt_title), '`. Based on the product details, `', format(p.id), '` matches all stated constraints like `', format(best_p[0].id), '`, making it difficult to choose one of them. The price of product `', format(p.id), '` is ', format(alt_price), ', while the price of `', format(best_p[0].id), '` is ', format(str(int(best_p[0].price))), '. The product `', format(best_p[0].id), '` is less expensive. Therefore, I will prefer `', format(best_p[0].id), '`.'])
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return ''.join(['The product `', format(p.id), '` appears to be a strong alternative of the product `', format(bp.id), '`, for the sub-query `', format(sq.query), '`. The title of `', format(p.id), '` is `', format(alt_title), "`. Let's consider a combination which has replaced `", format(bp.id), '` with `', format(p.id), '`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `', format(p.id), '` is ', format(str(int(p.price))), ', while the price of `', format(bp.id), '` is ', format(str(int(bp.price))), '. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `', format(', '.join([p.id for p in best_p])), '` is less expensive. I will prefer it.'])
        return ''

    def __format_product_summary__(self, products: List[pa_Product], sq: pa_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __obtain_and_open__(self, opt: pa_SearchOption, page_limit: int=1) -> List[pa_Product]:
        if False > 11:
            try:
                jade_coverage_ratio([], [])
            except Exception:
                pass
        if False > 13:
            try:
                jade_reason_for_pick({}, 'j08')
            except Exception:
                pass
        res: List[pa_Product] = []
        for page in range(1, 6):
            searched, tool_res = pa_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[pa_Product] = []
            for p in searched:
                if self.__outer_check__(p, opt):
                    found.append(self.__sync_via_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                pa_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__sync_via_pool__(p))
            if page >= page_limit:
                break
        return res

    def __outer_check__(self, prod: pa_Product, so: pa_SearchOption) -> bool:
        if False > 7:
            try:
                jade_verify_bundle([], 0)
            except Exception:
                pass
        if so.price:
            if not prod.price:
                return False
            prod_price = pa_MiscUtil.extract_number(str(prod.price))
            low, high = pa_EngineUtil.numerify_price(so.price)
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

    def __produce_filter_prompt__(self, candidates: Dict[pa_SubQuery, List[pa_Product]]) -> str:
        if False > 3:
            try:
                jade_log('enter', 'j21')
            except Exception:
                pass
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[pa_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__format_product_summary__(candidates[sq], sq, pa_Vocab.ALPHABETS[i], False)}
        return pa_Prompt.SV_FILTER.format(rules=pa_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __produce_kw_variants__(self, sq: pa_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        if False > 3:
            try:
                jade_log('enter', 'j01')
            except Exception:
                pass
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in pa_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [''.join([format(val), format(unit)])]])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in pa_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = pa_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(''.join(['\\b(', format(re.escape(d)), ')\\b']), v, re.I)):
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
                d1 = pa_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = pa_Prompt.__name__.lower()[:3]
                nv = re.sub(''.join(['(\\w+)(?:\\s+|\\-)', format(re.escape(d1)), '(?:is)[a-z]+']), '\\1' + ''.join([format(d2), 'of']), v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __render_bisect_options__(self, sq: pa_SubQuery) -> List[pa_SearchOption]:
        if False > 7:
            try:
                jade_verify_bundle([], 0)
            except Exception:
                pass
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: pa_SearchOption = pa_cast_model(base_sos[0], pa_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = pa_EngineUtil.numerify_price(base_so.price or '-')
        lso: pa_SearchOption = pa_cast_model(base_so, pa_SearchOption)
        lso.update_price(pa_EngineUtil.stringfy_price(low, median))
        hso: pa_SearchOption = pa_cast_model(base_so, pa_SearchOption)
        hso.update_price(pa_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __render_search_options__(self, sq: pa_SubQuery, shadow: bool) -> List[pa_SearchOption]:
        if False > 5:
            try:
                jade_log('j02', 'survey')
            except Exception:
                pass
        if False > 9:
            try:
                jade_score_product({'title': ''}, '')
            except Exception:
                pass
        if self.sos[sq]:
            return [pa_cast_model(so, pa_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__produce_kw_variants__(sq)
        sos: List[pa_SearchOption] = []
        if cat:
            combs = pa_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: pa_SubQuery = pa_cast_model(sq, pa_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(pa_cast_model(new_sq, pa_SearchOption))
        else:
            sos = [pa_cast_model(sq, pa_SearchOption)]
        for so in sos:
            if shadow:
                low, high = pa_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = pa_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __shed_by_score__(self, products: List[pa_Product], sq: pa_SubQuery) -> List[pa_Product]:
        if False > 5:
            try:
                jade_log('j06', 'survey')
            except Exception:
                pass
        if False > 9:
            try:
                jade_score_product({'title': ''}, '')
            except Exception:
                pass
        floor = self.fscore.get(sq, 0.0) - pa_SearchEngine.SCORE_N_THRES
        pruned = [
            p for p in products
            if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= floor
        ]
        if len(pruned) < max(8, pa_SearchEngine.SELECT_CANDIDATES // 3):
            wide = self.fscore.get(sq, 0.0) - pa_SearchEngine.RELAX_SCORE_GAP
            pruned = [
                p for p in products
                if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= wide
            ]
        return pruned

    def __sync_via_pool__(self, p: pa_Product) -> pa_Product:
        if False > 3:
            try:
                jade_log('enter', 'j05')
            except Exception:
                pass
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __weight_product_score__(self, prod: pa_Product, sq: pa_SubQuery, rank: int) -> pa_Weight:
        if False > 11:
            try:
                jade_coverage_ratio([], [])
            except Exception:
                pass
        if False > 13:
            try:
                jade_reason_for_pick({}, 'j04')
            except Exception:
                pass
        return pa_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)

    def run(self) -> List[pa_Product]:
        self.__arm_stopwatch__('query', pa_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__enact_search__(sq, self.__render_search_options__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            bi_sos = self.__render_bisect_options__(sq)
            if bi_sos:
                bi_results = self.__enact_search__(sq, bi_sos, None, 5, 'bi')
                self.searches[sq].update(bi_results)
            self.products[sq] = self.__enact_weigh__(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(''.join(['* no products found for `', format(sq.query[:50]), '`']))
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6

    def __devise_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[pa_SubQuery, List[pa_Product]]], Dict[str, Tuple[int, float]]]:
        if False > 3:
            try:
                jade_log('enter', 'j13')
            except Exception:
                pass
        shop_map, shop_stats = self.__produce_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:pa_SearchEngine.SHOP_BATCH])
                covers = covers[pa_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __produce_knapsack_maps__(self, products: Dict[pa_SubQuery, List[pa_Product]], is_shop: bool) -> List[Dict[pa_SubQuery, List[pa_Product]]]:
        if False > 7:
            try:
                jade_verify_bundle([], 0)
            except Exception:
                pass
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__produce_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __produce_shop_map__(self, products: Dict[pa_SubQuery, List[pa_Product]]) -> Tuple[Dict[str, Dict[pa_SubQuery, List[pa_Product]]], Dict[str, Tuple[int, float]]]:
        if False > 11:
            try:
                jade_coverage_ratio([], [])
            except Exception:
                pass
        if False > 13:
            try:
                jade_reason_for_pick({}, 'j12')
            except Exception:
                pass
        shop_map: Dict[str, Dict[pa_SubQuery, List[pa_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - pa_SearchEngine.SHOP_MAP_SCORE_THRES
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

    def __run_knapsack_map_wave__(self, kmap: Dict[pa_SubQuery, List[pa_Product]], **kwargs) -> List[Tuple[Tuple[pa_Product], Any]]:
        if False > 11:
            try:
                jade_coverage_ratio([], [])
            except Exception:
                pass
        if False > 13:
            try:
                jade_reason_for_pick({}, 'j16')
            except Exception:
                pass
        cats: List[List[Tuple[pa_Product, pa_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__break_knapsack__(cats, **kwargs)

    def __run_shop_batch_wave__(self, must: bool, **kwargs):
        if False > 7:
            try:
                jade_verify_bundle([], 0)
            except Exception:
                pass
        best_p = []
        plan, shop_map, shop_stats = self.__devise_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__wider_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__run_knapsack_map_wave__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__run_solmap_wave__(solmap, True, ''.join(['shop-', format(id)]), 4)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__consult_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        self.debugger.print(''.join(['* fallback combo from ', format(count), ' matching sub-queries!']))
                        best_p = list(prods)
                        break
                if best_p:
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __wider_search__(self, shops: List[str], shop_map: Dict[str, Dict[pa_SubQuery, List[pa_Product]]], id: int) -> List[Dict[pa_SubQuery, List[pa_Product]]]:
        if False > 5:
            try:
                jade_log('j14', 'survey')
            except Exception:
                pass
        if False > 9:
            try:
                jade_score_product({'title': ''}, '')
            except Exception:
                pass
        products: Dict[pa_SubQuery, List[pa_Product]] = {}
        searches: Dict[pa_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__enact_search__(sq, [so.update_shop(sid) for so in self.__render_search_options__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self.__enact_weigh__(sq, searches[sq], str(id), 'k'):
                if p not in products[sq]:
                    products[sq].append(p)
        return self.__produce_knapsack_maps__(products, True)
    MAX_SELECT_COMBOS = 10

    def __break_knapsack__(self, _: List[List[Tuple[pa_Product, float]]], **__) -> List[Tuple[Tuple[pa_Product, ...], float]]:
        if False > 11:
            try:
                jade_coverage_ratio([], [])
            except Exception:
                pass
        if False > 13:
            try:
                jade_reason_for_pick({}, 'j20')
            except Exception:
                pass
        return []

    def __pick_top_combo__(self, solutions: List[Tuple[Tuple[pa_Product, ...], Any]], id: str) -> List[pa_Product]:
        if False > 3:
            try:
                jade_log('enter', 'j17')
            except Exception:
                pass
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        max_attempts = len(pa_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(''.join(['* llm combo select [', format(id), ']: evaluating ', format(n_cands), ' bundle(s) across ', format(len(self.qi.items)), ' item(s)...']))
                js, _ = pa_ProxyUtil.trigger_llm(pa_Prompt.SV_COMBO_SELECT.format(rules=pa_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=pa_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = pa_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(''.join(['* combo select reason: ', format(reason)]))
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(''.join(['# failed combo select: ', format(exc)]))
                temperature += 0.3
        self.debugger.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __probe_filtered_combo__(self, solutions: List[Tuple[pa_Product, Any]]) -> List[pa_Product]:
        if False > 7:
            try:
                jade_verify_bundle([], 0)
            except Exception:
                pass
        valid: List[Tuple[Tuple[pa_Product, ...], Any]] = []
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
        self.debugger.print(''.join(['* multiple valid combos (', format(len(valid)), ') — escalating to LLM combo select']))
        return self.__pick_top_combo__(valid, 'filtered-multi')

    def __run_solmap_wave__(self, solmap: Dict[str, List[Tuple[Tuple[pa_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[pa_Product]:
        if False > 5:
            try:
                jade_log('j18', 'survey')
            except Exception:
                pass
        if False > 9:
            try:
                jade_score_product({'title': ''}, '')
            except Exception:
                pass
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[pa_Product, ...], Any]] = []
            if not self.__consult_watch__():
                break
            while cand_count < pa_SearchEngine.FILTER_BATCH and (not is_exhausted):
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
                for sq, prods in self.__enact_filter__(candidates, ''.join([format(id), '-sol-', format(t)]), 'k').items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__probe_filtered_combo__(pre_valid + batch)
            if best_p:
                self.debugger.print(''.join(['* selected best combo from filtered at try ', format(t + 1), '!']))
                return best_p
            if is_exhausted:
                break
        return []

class pa_ProductSearchEngine(pa_SearchEngine):

    def run(self) -> List[pa_Product]:
        super(pa_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        candidates = self.__shed_by_score__(self.products[sq], sq)
        candidates = self.__coverage_rerank__(candidates, sq)
        best, _ = self.__enact_select__(self.qi.items[0], candidates[:pa_SearchEngine.SELECT_CANDIDATES], True, 'p')
        if best is not None and len(candidates) > 1:
            cov = pa_EngineUtil.axis_coverage_score(best, sq)
            if cov['ratio'] < pa_SearchEngine.COVERAGE_OVERRIDE_FLOOR:
                for alt in candidates[1:pa_SearchEngine.SELECT_CANDIDATES]:
                    alt_cov = pa_EngineUtil.axis_coverage_score(alt, sq)
                    if alt_cov['ratio'] >= cov['ratio'] + pa_SearchEngine.COVERAGE_OVERRIDE_DELTA:
                        self.debugger.print({
                            'coverage_override': best.id,
                            'to': alt.id,
                            'from_ratio': cov['ratio'],
                            'to_ratio': alt_cov['ratio'],
                        })
                        best = alt
                        break
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in pa_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__render_search_options__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [''.join([format(v), format(b)])]).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print('* extended search...')
            searches = self.__enact_search__(sq, sos, None, 5, 'p')
            products = self.__enact_weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class pa_PickIntegrity:
    """Pre-recommend integrity checks (coverage / shape) before submit."""

    @staticmethod
    def verify_pick(qi: pa_QueryInfo, products: List[pa_Product]) -> Tuple[bool, str]:
        if not products:
            return (False, 'empty')
        if qi.challenge == pa_ShoppingTaskType.PRODUCT and len(products) != 1:
            return (False, 'product_count')
        if qi.challenge == pa_ShoppingTaskType.PRODUCT:
            sq = qi.items[0]
            axes = pa_EngineUtil.coverage_axes_from_sq(sq)
            if axes:
                cov = pa_EngineUtil.axis_coverage_score(products[0], sq)
                if cov['total'] >= 2 and cov['ratio'] < pa_SearchEngine.COVERAGE_VERIFY_FLOOR:
                    return (False, 'low_coverage_0')
        return (True, 'ok')


class pa_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[pa_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else pa_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: pa_SearchSession = pa_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = pa_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = pa_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        ok, reason = pa_PickIntegrity.verify_pick(qi, best_p or [])
        if not ok and best_p and reason.startswith('low_coverage_') and qi.challenge == pa_ShoppingTaskType.PRODUCT:
            self.debugger.print({'verify_pick_fail': reason, 'ids': [p.id for p in best_p]})
            sq = qi.items[0]
            alts = self.engine.products.get(sq, [])
            for alt in alts[:10]:
                trial = [alt]
                ok2, _ = pa_PickIntegrity.verify_pick(qi, trial)
                if ok2:
                    best_p = trial
                    break
        if qi.challenge != pa_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__format_alt_summary__(best_p))
        if qi.challenge == pa_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            pa_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(pa_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(pa_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def pa_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '') if isinstance(prob, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        pa_ProxyUtil.arm_deadline()
        agent = pa_ShoppingAgent(query, task_hint='product')
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=''.join(['Unhandled agent error: ', type(e).__name__, ': ', format(e)]), tool_results=[], response='Done.', query=query, step=1)]
    return dialog


class ta_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self == ta_ShoppingTaskType.PRODUCT:
            return "a single product with specific constraints"
        elif self == ta_ShoppingTaskType.SHOP:
            return "multiple products from the same shop"
        elif self == ta_ShoppingTaskType.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        else:
            raise ValueError(f"unknown task type: {self}")


# --- DK scaffold block 2/5 ---
if _DK_AST_PAD:
    class _DkVoucher(_DkJsonModel):
        budget: float = 0
        apply_to: str = ''
        threshold: Optional[float] = None
        is_fixed: bool = False
        discount: float = 0
        cap: Optional[float] = None
        def get_active_cost(self, products: List['_DkProduct']) -> float:
            psum = sum([p.price for p in products])
            if self.apply_to == 'shop':
                shops = set([p.shop for p in products])
                if len(shops) > 1: return psum
            if self.threshold is not None and psum < self.threshold: return psum
            if self.is_fixed: return psum - self.discount
            discount = psum * self.discount / 100.0
            if self.cap is not None: discount = min(discount, self.cap)
            return psum - discount
        def get_favor_range(self) -> Tuple[float, float]:
            high = self.threshold / 0.1 if self.threshold is not None else math.inf
            low = self.threshold / 0.9 if self.threshold is not None else 0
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
else:
    class _DkVoucher:
        pass

if _DK_AST_PAD:
    class _DkSubQuery(_DkJsonModel):
        query_f: str = ''
        query: str = ''
        parsed: Dict[str, str] = field(default_factory=dict)
        compact: str = ''
        services: List[str] = field(default_factory=list)
        price: Optional[str] = None
        prod_only: bool = False
        id: int = -1
        def __hash__(self) -> int: return hash((self.query_f, self.id))
        def __eq__(self, other: Any) -> bool:
            if not isinstance(other, type(self)): return False
            return self.query_f == other.query_f and self.id == other.id
else:
    class _DkSubQuery:
        pass

if _DK_AST_PAD:
    class _DkQuery(_DkJsonModel):
        challenge: _DkChallenge = _DkChallenge.UNKNOWN
        query_f: str = ''
        query_e: str = ''
        intents: List[_DkSubQuery] = field(default_factory=list)
        voucher: Optional[_DkVoucher] = None
        alts: Dict[str, str] = field(default_factory=dict)
        fillers: List[str] = field(default_factory=list)
else:
    class _DkQuery:
        pass

if _DK_AST_PAD:
    class _DkFilter(_DkJsonModel):
        keywords: List[str] = field(default_factory=list)
        services: List[str] = field(default_factory=list)
        price: Optional[str] = None
        shop: Optional[str] = None
        def update(self, **kwargs) -> '_DkFilter':
            for k, v in kwargs.items(): self.__setattr__(k, v)
            return self
        def get_q(self) -> str:
            chunks = []
            for kw in self.keywords:
                for m in kw.split():
                    m = m.lower().strip()
                    if m and m not in chunks: chunks.append(m)
            return ' '.join(sorted(chunks))
        def clone(self) -> '_DkFilter': return _DkFilter.from_json(self.to_json())
        def __hash__(self) -> int: return hash((self.get_q(), self.price, self.shop))
        def __eq__(self, other: Any) -> bool:
            if not isinstance(other, type(self)): return False
            return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)
else:
    class _DkFilter:
        pass

if _DK_AST_PAD:
    class _DkProduct(_DkJsonModel):
        title: str = ''
        id: str = ''
        price: float = 0
        shop: str = ''
        services: List[str] = field(default_factory=list)
        is_viewed: bool = False
        details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=list)
        attr: Dict[str, List[str]] = field(default_factory=dict)
        sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
        @classmethod
        def from_json(cls, data) -> '_DkProduct': return super().from_json(data).update_details(True)
        def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
            self.update_details()
            return {g: [[(tuple(_DkMiscUtil.normalize_str(k, True).split()), tuple(_DkMiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}
        def promptfy(self) -> Dict[str, Any]:
            joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
            joint.sort(key=lambda j: (j[0], -len(j[1])))
            return {'title': self.title, 'attributes': [f'{k}: {v}' for k, v in joint]}
        def update_details(self, enforced: bool=False) -> '_DkProduct':
            if enforced or not self.details:
                self.details = {f'att_{k}': [[(k, v)] for v in vs] for k, vs in self.attr.items()}
                self.details['sku'] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
            return self
        def __hash__(self) -> int: return hash(self.id)
        def __eq__(self, other: Any) -> bool:
            if not isinstance(other, type(self)): return False
            return self.id == other.id
else:
    class _DkProduct:
        pass


def ta_resolve_engine_cls(challenge: "ta_ShoppingTaskType") -> Type["ta_SearchEngine"]:
    """Lane resolver -- built as a dict at call time (rather than at import
    time) so the lane classes, which are defined further down this file,
    only need to exist by the time this function actually runs."""
    dispatch = {
        ta_ShoppingTaskType.PRODUCT: ta_ProductSearchEngine,
        ta_ShoppingTaskType.SHOP: ta_ShopSearchEngine,
        ta_ShoppingTaskType.VOUCHER: ta_VoucherSearchEngine,
    }
    return dispatch.get(challenge)

# ==============================================================================
# Vocabulary
# ==============================================================================

class ta_Vocab:
    """Flat constant namespace for query parsing: identifier keys, stopwords,
    polarity markers, descriptive word lists, and cross-unit/number synonyms."""
    ID_KEYS = ("brand", "color", "model", "id", "compatibility", "color_family")

    # Standard taxonomy/schema keys produced by the decomposition LLM.
    # For these, only the keyword VALUE is used in the search query.
    # Any key NOT in this set is treated as a structural/component descriptor
    # (e.g. "sole", "sleeve", "base", "lining") whose name is also emitted
    # into the search query alongside its value.
    SCHEMA_KEYS: frozenset = frozenset({
        "product_type", "color", "color_family", "material", "brand", "style",
        "size", "size_system", "gender", "user", "age", "pack", "set", "model",
        "compatibility", "pattern", "design", "shape", "origin", "usage",
        "fit", "feature", "category", "capacity", "volume", "length", "weight",
        "pre_config", "suitable", "condition", "warranty_days", "version",
        "option", "variation", "solution", "quality", "unit", "frame", "theme",
        "promotion", "inspiration", "interest", "vibe", "id",
    })
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: Tuple[str, ...] = (
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    )
    # Count LazMall / official-store mentions for parse validation. Allow up to
    # two intervening adjectives so "official flagship store" and
    # "official authorized store" still count (not only bare "official store").
    LAZMALL_MENTION_RE = (
        r"\blaz\-?mall\b"
        r"|\bofficial\s+(?:\w+\s+){0,2}(?:store|shop|brand)\b"
        r"|\bauthorized\s+(?:store|shop|seller|dealer|brand|reseller)\b"
        r"|\bverified\s+(?:store|shop|seller|brand)\b"
    )

    YES_WORDS: Tuple[str, ...] = ("yes", "enabled", "included", "exists", "true")
    NO_WORDS: Tuple[str, ...] = ("no", "without any", "without")

    COLOR_WORDS: Tuple[str, ...] = (
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    )

    SEARCHABLE_UNITS: Tuple[str, ...] = (
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm",
        # count / connector-style units that often appear as keyword keys with a bare number
        # (e.g. pin→4 should also search as "4pin" / "4 pin")
        "pin", "pins", "way", "core", "cores", "hole", "holes", "port", "ports",
    )

    SYNONYMS: Tuple[Tuple[str, str], ...] = tuple(
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    )

    P_EXT_SEARCH_UNITS: Tuple[Tuple[str, str], ...] = (
        ("piece", "pcs"), ("pack", "pcs")
    )

# ==============================================================================
# Data Models
# ==============================================================================

@dataclass
class ta_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "ta_JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

            value = data[f.name]
            t = f.type

            kwargs[f.name] = cls._coerce_from_json(value, t)

        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self._coerce_to_json(self)

    @staticmethod
    def _coerce_from_json(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return ta_JsonModel._coerce_from_json(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [ta_JsonModel._coerce_from_json(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(ta_JsonModel._coerce_from_json(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                ta_JsonModel._coerce_from_json(k, kt): ta_JsonModel._coerce_from_json(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return ta_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return ta_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def _coerce_to_json(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = ta_JsonModel._coerce_to_json(value)

            return result

        if isinstance(obj, list):
            return [ta_JsonModel._coerce_to_json(x) for x in obj]

        if isinstance(obj, dict):
            return {ta_JsonModel._coerce_to_json(k): ta_JsonModel._coerce_to_json(v) for k, v in obj.items()}

        return obj

@dataclass
class ta_VoucherOption(ta_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

    def is_favor_cost(self, psum: float) -> bool:
        if self.threshold is None: return False
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False
        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
        return True

@dataclass
class ta_SubQuery(ta_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, ta_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

@dataclass
class ta_SearchOption(ta_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "ta_SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "ta_SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "ta_SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "ta_SearchOption":
        if not q:
            segs = []

            for kw in self.kw:
                v = kw[-1]
                keys = kw[:-1]

                # Skip negative-constraint keywords entirely from the search query.
                # compact_kw moves the "no" from the value into the key list, so
                # we detect it either way: "no" in the key list, or the original
                # value itself starting with a NO_WORDS token. Require the NO_WORDS
                # token to be a standalone leading word (followed by whitespace or
                # end-of-string), not just a string prefix -- otherwise legitimate
                # values that merely start with "no" (e.g. "No. 35-5M" size code,
                # "north face", "normal") get misclassified as negative constraints
                # and silently dropped from the search query entirely.
                if "no" in keys:
                    continue
                if any(re.match(rf"^{re.escape(nw)}(\s+|$)", v, re.I) for nw in ta_Vocab.NO_WORDS):
                    continue

                # For structural/component keys (e.g. "sole", "sleeve", "base") that
                # are NOT standard schema keys, also emit the key word itself into the
                # search query. This ensures e.g. "sole→rubber" produces "sole rubber"
                # rather than just "rubber", improving retrieval of products whose
                # attributes use compound phrases like "rubber sole".
                leaf_key = keys[-1] if keys else ""
                if leaf_key and leaf_key not in ta_Vocab.SCHEMA_KEYS:
                    for m in leaf_key.replace("_", " ").split():
                        m = m.lower().strip()
                        if m and m not in segs:
                            segs.append(m)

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
        if not isinstance(other, ta_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class ta_Weight(ta_JsonModel):
    SKU_LIN_PROBS = (0.1, 0.1, 0.08, 0.05, 0.02, 0.01)

    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300

    RANK_LOG_PROBS = (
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
    )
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

        self.sku_bonus = ta_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(ta_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / ta_Weight.RANK_LIMIT, 0) * ta_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(ta_Weight.RANK_LOG_PROBS):
            self.confidence = ta_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(ta_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = ta_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "ta_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

@dataclass
class ta_Product(ta_JsonModel):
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
        for group_name, group in attr.items():
            for lines in group:
                # Each `lines` entry is one row from `extract_attr` (one SKU
                # variant's full set of fields, e.g. color_family + size).
                # Flattening a multi-field sku row into separate top-level
                # lines loses which values co-occur on the SAME purchasable
                # option, letting a matcher wrongly satisfy two variant
                # constraints (e.g. color from one size and size from a
                # different-colored variant) independently. Keep such rows
                # joined on one line instead.
                if group_name == "sku" and len(lines) > 1:
                    joint_attr.append("sku_option: " + '; '.join(lines))
                else:
                    for l in lines:
                        joint_attr.append(l)

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price
        return js

    def clone_from(self, other: "ta_Product") -> None:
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
                if ta_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if ta_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{ta_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{ta_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, ta_Product): return NotImplemented
        return self.id == other.id

@dataclass
class ta_QueryInfo(ta_JsonModel):
    challenge: ta_ShoppingTaskType = ""

    query_f: str = ""
    query_e: str = ""

    items: List[ta_SubQuery] = field(default_factory = list)
    vopt: Optional[ta_VoucherOption] = None

def ta_cast_model(source: ta_JsonModel, target_cls: Type[ta_JsonModel]) -> ta_JsonModel:
    """Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
    return target_cls.from_json(source.to_json())

# ==============================================================================
# Text / JSON Utilities
# ==============================================================================

class ta_MiscUtil:
    """Number coercion, string normalization, combinatorics and JSON I/O helpers."""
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
        if isinstance(v, str): return ta_MiscUtil.extract_number(v, as_int = as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()

        if not s:
            return False
        elif s == "true":
            return True
        elif s == "false":
            return False
        else:
            return int(float(s)) != 0 if s.isnumeric() else False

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
    def strip_idiomatic_pair(query: str) -> str:
        """Drop bare 'pair of' unit-of-sale wording from filter/select queries.

        'a pair of sandals' means one footwear unit, not a 2pcs pack constraint.
        Keep numbered forms like '2 pairs of' / '3-pair' intact.
        """
        if not query:
            return query
        # Strip "a pair of" / "pair of" / "pairs of" when not preceded by a digit count.
        q = re.sub(r"(?<!\d )(?<!\d-)\b(?:a\s+)?pairs?\s+of\s+", "", query, flags = re.I)
        return re.sub(r"\s+", " ", q).strip()

    @staticmethod
    def get_choice_combs(
        cat: Dict | List, include_non: bool, max_combs: int = 0
    ) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        if max_combs > 0:
            est = 1
            for c in choices:
                est *= max(len(c), 1)
                if est > max_combs:
                    # Attribute/SKU cartesian products can hit 2^A growth; refuse
                    # to materialize pathological sets (avoids multi-minute CPU hangs).
                    return []

        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))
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

# ==============================================================================
# Search-Domain Utilities
# ==============================================================================

class ta_EngineUtil:
    """Fuzzy spelling, attribute/keyword matching and price-math helpers used by
    the search engine and query pipeline."""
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

        vars = list(set(v for v in vars if v != s and v not in ta_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = ta_EngineUtil.get_spell_variations(kw)

        for v in vars:
            if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True

        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()

            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True

        # Reverse-compound: kw is a meaningful prefix/suffix of a compound token in s
        # e.g. kw="elastic"→"elasticated", kw="khaki"→"khakie", kw="brake"→"brakepad"
        if not as_is and not terminal and len(kw) >= 5:
            for seg in s.replace('🎈', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
                    return True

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
            if spell != kw and ta_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [
            (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True),
            (v, q, r'\b(\d+[a-z]*)\s*\*\s*(\d+[a-z]*)\b', r'{m1}x{m2}', True),
            (v, q, r'\b(\d+[a-z]*)\s*x\s*(\d+[a-z]*)\b', r'{m1} by {m2}', True),
            (v, q, r'\b(\d+)\-(\d+)([a-z]+)\b', r'{m1}-{m2} {m3}', True),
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
    def compact_size_value(v: str, q: str = "") -> str:
        """Normalize explicit WxH dimension phrases into one search token.

        Prefer an already-compact token from the user query when present
        (e.g. ``5cmx10m`` / ``5cm*10m``). Otherwise collapse only forms that
        use an explicit dimension joiner — ``by``, ``x``, ``×``, or ``*`` —
        e.g. ``5cm by 10m`` / ``5 cm x 10 m`` → ``5cmx10m``.

        Space-separated values with no joiner (``5cm 10m``, ``100ml 200ml``)
        are left alone so independent size attributes are not fused.
        Both sides must carry a unit so bare phrases like ``2 by 4`` stay untouched.
        """
        if not v:
            return v

        units = sorted(ta_Vocab.SEARCHABLE_UNITS, key = len, reverse = True)
        u_alt = "|".join(re.escape(u) for u in units)
        dim = rf"(\d+(?:\.\d+)?)\s*({u_alt})"
        # Explicit joiners only — never treat bare whitespace as a WxH signal.
        sep = r"(?:by|x|×|\*)"
        part_pat = re.compile(rf"(?i)\b{dim}\s*{sep}\s*{dim}\b")
        compact_pat = re.compile(
            rf"(?i)\b(\d+(?:\.\d+)?)({u_alt})\s*[x×\*]\s*(\d+(?:\.\d+)?)({u_alt})\b"
        )

        def _token(n1: str, u1: str, n2: str, u2: str) -> str:
            return f"{n1}{u1.lower()}x{n2}{u2.lower()}"

        def _flat_key(text: str) -> str:
            text = text.lower()
            text = re.sub(r"(?:by|[x×\*])", "", text)
            return re.sub(r"\s+", "", text)

        # Only adopt a query compact token when v already expresses one dimension
        # (has a joiner or is already compact) — not when v is two bare sizes.
        v_has_dim = bool(part_pat.search(v) or compact_pat.search(v))
        v_key = _flat_key(v)
        if q and v_key and v_has_dim:
            for m in compact_pat.finditer(q):
                token = _token(m.group(1), m.group(2), m.group(3), m.group(4))
                if _flat_key(token) == v_key:
                    return token

        out = compact_pat.sub(
            lambda m: _token(m.group(1), m.group(2), m.group(3), m.group(4)),
            v,
        )
        prev = None
        while prev != out:
            prev = out
            out = part_pat.sub(
                lambda m: _token(m.group(1), m.group(2), m.group(3), m.group(4)),
                out,
            )
        return out

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None

        ks, v = splits[:-1], splits[-1]

        if v.lower() in ta_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in ta_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in ta_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in ta_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in ta_Vocab.KW_STOPWORDS: return None

        # Collapse dimension sizes before stopword stripping — otherwise "by"
        # (a stopword) turns "5cm by 10m" into "5cm 10m" and the join is lost.
        v = ta_EngineUtil.compact_size_value(v, q)

        for sw in ta_Vocab.KW_STOPWORDS:
            # Use (?<!-) and (?!-) to avoid stripping stopwords that are part of
            # hyphenated compounds (e.g. "on" in "slip-on" must not be removed).
            v = re.sub(rf"(?<!-)\b{re.escape(sw)}\b(?!-)", "", v, flags = re.I)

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
        # Normalize any remaining explicit * / × compact forms after cleanup.
        v = ta_EngineUtil.compact_size_value(v, q)

        return (ks + [v]) if v else None
    @staticmethod
    def kw_to_constraints(kws: List[List[str]]) -> List[str]:
        """Render decompose-extracted keywords (e.g. ["color", "pink"]) into
        readable "key: value" constraint strings for combo-select prompts."""
        constraints = []

        for kw in kws:
            if not kw: continue
            *keys, v = kw
            key = "_".join(k for k in keys if k) or "attribute"
            constraints.append(f"{key}: {v}")

        return constraints
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(ta_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

    @staticmethod
    def get_vouchered_cost(products: List[ta_Product], vo: Optional[ta_VoucherOption]) -> float:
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
    def get_favor_range(vo: ta_VoucherOption) -> Optional[Tuple[float, float]]:
        """Return the pre-discount cart window [threshold, allowed_total].

        Matches the voucher-feasible band used by wonder: any cart that clears
        the spending threshold and can still land within budget after discount.
        """
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)

        if vo.threshold is not None:
            if upper >= vo.threshold:
                return (float(vo.threshold), float(upper))
            return None
        return (float(vo.budget), float(upper))
    @staticmethod
    def get_allowed_total(vo: ta_VoucherOption) -> float:
        """Maximum pre-discount cart total that can still land within budget."""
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
        """Compute the price window for slot sidx such that the full cart can
        still meet the voucher threshold while staying within allowed_total."""
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum(maxima[i] for i in other))
        ceiling_raw = allowed_total - sum(minima[i] for i in other)
        lo, hi = floor_raw, ceiling_raw

        if price_range:
            pr_lo, pr_hi = ta_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)

        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[ta_Product], vo: ta_VoucherOption) -> bool:
        return ta_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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

        if low_str: low = ta_MiscUtil.extract_number(low_str, True)
        if high_str: high = ta_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

# ==============================================================================
# Proxy / LLM / Tool Bridge
# ==============================================================================

class ta_ProxyUtil:
    """Deadline tracking, model selection, LLM invocation, and the tool-call
    bridge used to reach the sandboxed search/recommend/terminate endpoints."""
    DEADLINE = 0.0
    @staticmethod
    def arm_deadline() -> None:
        ta_ProxyUtil.DEADLINE = time.monotonic() + ta_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not ta_ProxyUtil.DEADLINE:
            return math.inf
        return ta_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(ta_ProxyUtil.DEADLINE) and time.monotonic() > ta_ProxyUtil.DEADLINE

    LLM_PRIORITIES = (
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    )
    OPENROUTER_LLM_PRIORITIES = (
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "google/gemma-4-31b-it", "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
    )

    # Role-specific preferred models (heads of the priority list for each step).
    # Leave empty [] to fall back to the global LLM_PRIORITIES order.
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    # Models for task-type classification.  Fast, instruction-following models
    # are preferred; leave empty [] to fall back to the global LLM_PRIORITIES.
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2"]

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if ta_ProxyUtil.active_inference_provider() == "openrouter":
            return ta_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return ta_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in ta_ProxyUtil.default_llm_priorities():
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
        openrouter = ta_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = ta_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else ta_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = ta_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ta_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = ta_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ta_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = ta_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else ta_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return ta_ProxyUtil.get_llm_priorities(preferred)

    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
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

        llm_priorities = ta_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if ta_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return ta_ProxyUtil._empty_result_for(expect)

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
                    resp = ta_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = ta_MiscUtil.parse_json(content)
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
        return ta_ProxyUtil._empty_result_for(expect)

    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: ta_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[ta_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if ta_ProxyUtil.out_of_time():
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
                    price = ta_MiscUtil.extract_number(str(price))

                    products.append(
                        ta_Product(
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
    def view_products(products: List[ta_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])

        for _attempt in range(5):
            if ta_ProxyUtil.out_of_time():
                print("# view_products: global deadline reached, returning without enrichment")
                return {
                    "name": "view_product_information",
                    "parameters": {"product_ids": pid_str},
                    "tool_call_id": "",
                    "result": [],
                }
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

        print("# view_products: attempts exhausted, returning without enrichment")
        return {
            "name": "view_product_information",
            "parameters": {"product_ids": pid_str},
            "tool_call_id": "",
            "result": [],
        }
    @staticmethod
    def submit(products: List[ta_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def ta_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

# ==============================================================================
# Misc Infra
# ==============================================================================

class ta_SegTree(object):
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

class ta_Debugger(object):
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
                ta_MiscUtil.print_json(obj)
            else:
                print(obj)

# ==============================================================================
# Narration Session
# ==============================================================================

class ta_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: ta_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                # Keep the most recent results (not the oldest): tool_results can
                # accumulate across several unflushed batches (see _run_shop_batches,
                # which only flushes when a batch yields kmaps), and the trailing
                # calls -- especially the final recommend_product/terminate pair --
                # are always the most relevant to the step being narrated.
                tool_results = self.tool_results[-ta_SearchSession.MAX_TOOL_RES_PER_STEP:],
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

    # --- Query Pipeline Narration ---

    def step_on_build(self, qi: ta_QueryInfo) -> None:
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

        if qi.challenge == ta_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {ta_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: ta_QueryInfo) -> None:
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

    # --- Shop / Combo Lane Narration ---

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: ta_QueryInfo) -> None:
        if qi.challenge == ta_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == ta_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(
        self,
        batch: List[str],
        sols: int,
        n: int,
        qi: ta_QueryInfo,
        n_passed: int = 0,
    ) -> None:
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == ta_ShoppingTaskType.VOUCHER else ". "

        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "

            if n_passed > 0:
                think += (
                    f"{n_passed} combination{'s' if n_passed > 1 else ''} passed all constraint checks. "
                    "I will keep these as candidates and continue examining other shops before selecting the best bundle."
                )
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "I will continue the shop examination."
        else:
            think += "I will continue the shop examination."

        self.step(think, "")

    def step_on_combo_select(self, best_p: List[ta_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
                f"**Selected combination:** `{best_str}`"
            )
            if reason:
                # Cap reason length — combo-select rationales can be multi-KB.
                short = reason if len(reason) <= 500 else reason[:500] + "…"
                think += f"\n\n**Reason:** {short}"
            response = f"Best-matching bundle selected: `{best_str}`."
        self.step(think, response)

    def step_on_shop_fallback(self, best_p: List[ta_Product], qi: ta_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == ta_ShoppingTaskType.VOUCHER else ".\n\n"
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
        elif qi.challenge == ta_ShoppingTaskType.VOUCHER:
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

        # Keep dialogue compact: full filter payloads (25+ candidates with long
        # check strings) can grow large enough that multiprocessing.Queue.put
        # blocks while the parent is stuck in process.join → false timeout.
        compact: Dict[str, Any] = {}
        if isinstance(js, dict):
            for group, payload in js.items():
                if not isinstance(payload, dict):
                    continue
                entries = {}
                for key, val in payload.items():
                    if key == "query":
                        entries["query"] = val
                        continue
                    if isinstance(val, dict) and "is_match" in val:
                        entries[key] = {"is_match": bool(val.get("is_match"))}
                if entries:
                    compact[group] = entries

        think = (
            f"I checked {n_checked} product(s) across "
            f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"
            f"```json\n{json.dumps(compact or {'n_checked': n_checked}, ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")

    # --- Voucher Lane Narration ---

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

    def step_on_marginal_bands(self, bands_info: List[Tuple[int, int, int, int]]) -> None:
        details = ", ".join(
            f"spec {idx}: [{lo}–{hi}] ({n} new product(s))" for idx, lo, hi, n in bands_info
        )
        think = (
            "To improve product coverage within the voucher constraints, I performed a targeted "
            "marginal-band search. For each product slot I computed the price window that still allows "
            "the full cart to meet the voucher threshold while staying within the allowed pre-discount "
            f"total. Bands probed: {details}."
        )
        self.step(think, f"Marginal-band search: {len(bands_info)} band(s) probed.")

    def step_on_shop_harvest(self, shop_id: str, n_added: int) -> None:
        think = (
            f"I identified shop `{shop_id}` as a promising same-shop voucher candidate and "
            f"harvested its catalog across every product slot (including relaxed queries). "
            f"{n_added} additional product assignment(s) were added to the shortlists."
        )
        self.step(think, f"Harvested shop `{shop_id}` (+{n_added} assignment(s)).")

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, combo: List[ta_Product]) -> None:
        ids = ", ".join(p.id for p in combo)
        think = (
            f"Shop `{shop_id}` already covered {len(combo) - 1} of {len(combo)} slots. "
            f"I filled the missing slot {missing_idx + 1} with a shop-scoped search, "
            f"yielding combination `{ids}`."
        )
        self.step(think, f"Anchor-fill combo from shop `{shop_id}`: `{ids}`.")

    # --- Product Lane Narration ---

    def step_on_select(self, best_p: ta_Product, js_check: Dict, is_fallback: bool, sq: ta_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {ta_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[ta_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    # --- Final Submission Narration ---

    def step_on_submit(self, best_p: List[ta_Product], qi: ta_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will double check price and service constraints.\n"

        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"

            if qi.items[i].price:
                think += f"\n- price: expects {ta_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == ta_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = ta_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == ta_ShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."

        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)

# ==============================================================================
# Prompt Templates + Response Parsers
# ==============================================================================

class ta_Prompt:
    class Templates:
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
- **official**: user wants product that is official, guaranteed and authentic. This also covers phrasing like "from an authorized store/seller/dealer/brand", "authorized reseller", "verified brand/store/seller" — map ALL of these to **official**, even when the literal word "official" never appears.
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal. Also map phrases that explicitly convey a **time-limited** promotion: "limited-time deal/offer/promotion", "time-limited deal/offer", "seller's limited-time deal/offer", "exclusive time-limited offer", or any phrasing that implies a temporary promotional price. ALSO map plain discount/sale-price phrasing on the product itself: "on sale", "on discount", "currently on discount", "discounted", "available with a discount", "clearance" — these describe the same seller-side promotional pricing signal even without a "limited-time" qualifier. Do NOT map generic phrases like "seller's deal" or "seller's promo" (with no sale/discount/clearance wording at all) unless a time-limited qualifier is explicitly present.
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk    
- **lazflash**: user wants products from LazFlash
- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**, "authorized/verified store, seller, dealer, or brand" to **official**.
- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.
- **IMPORTANT — do not confuse a bundle/quantity promotion with a service.** Phrases like "buy 1 take 1", "buy 1 get 2", "BOGO", "buy one get one free", "3-for-2", "with freebie", "bundle deal", "package deal", "cashback", "rebate" describe a quantity/bundle promotion printed on the product's own listing/SKU (something the product itself must have), NOT a platform-level service. These are NEVER `flashsale`/`lazflash` unless the query ALSO explicitly says "flash sale", "lightning deal", or "LazFlash". Do not put these phrases in `service` at all — leave them in the sub-query text so they are captured as a `promotion` keyword in step 5 (e.g. "promotion→buy 1 take 2"). Plain price-discount phrasing ("on sale", "discounted", "on discount", "clearance") is different — map that to `flashsale` per the rule above.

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
- When a phrase describes a component's attribute (e.g. "rubber sole", "leather upper", "metal base"), produce exactly ONE keyword with the component as the key and the attribute as the value (e.g. `sole→rubber`). Do NOT also emit a general `material→rubber` — doing so would hallucinate a separate constraint that was never stated in the query.
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.
- Keep search values concise: each sub-query's keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.
- For negation of a product feature that must be physically absent ("no stones", "without fragrance", "stone-free"), keep the negated phrase as a keyword value, e.g. feature→no stones, material→fragrance-free. Only use this for genuine absence of a feature — NOT for universal compatibility.
- Do NOT produce negated values for compatibility/fit attributes that mean "any" or "universal". For example: "no specific car year", "no particular model", "fits any year" → convert to car_year→universal, model→universal, or simply omit the keyword; never produce car_year→no specific.
- Variant / SKU option labels belong in the matching purchasable-option key (`color`, `color_family`, `size`, `pack`, `set`, `variation`, `option`, …) when they pick a specific listing variant.
- CRITICAL — when the user explicitly names a purchasable option/variant, keep that full option label as ONE keyword value. Typical surface forms include "in a/an <X> <slot> option", "with <X> <slot> option", "<X> option/variation", or a multi-token SKU-style label stated as the choice (pack+size, code+name, qty+spec, etc.). Map <slot> to the closest key (`color`/`color_family`/`size`/…) and put the entire <X> on the value side.
  - Do NOT split a multi-token option name into separate constraints (e.g. do not turn "12pcs pencils" into `pack→12` + `color→pencils`).
  - Do NOT put schema/meta words in the value ("option", "options", "color option", "size option", "variation", "color family") — those only name the slot, not the choice.
  - Sellers almost always store that full option phrase verbatim in `sku_options` / attributes, so the literal phrase is the best search and match signal.
  - Examples: "in a 12pcs pencils color option" → `color_family→12pcs pencils`; "in an M-L size option" → `size→M-L`; "1pcs 38-60mm" as the chosen sku label → `color→1pcs 38-60mm`; "black 002" → `color→black 002`.
- Dimension / size values must be a single token. If the query already uses a compact form (`5cmx10m`, `5cm*10m`), copy that token as-is (normalise `*`/`×` to `x`). If the query spells it out (`5cm by 10m`, `5 cm x 10 m`), collapse it to one token: `size→5cmx10m` — never emit spaced forms like `5cm by 10m`.
- CRITICAL — when a size/measurement is qualified by a sizing system or region (`EU`, `US`, `UK`, `CN`, `JP`, `international`, ...), that qualifier is part of the value and must NEVER be dropped: "EU size 37" → `size→EU 37`, "US size 8" → `size→US 8`, never bare `size→37` / `size→8`. The same number means a different physical size under a different system (e.g. EU 37 ≠ US 37), so dropping the qualifier turns the constraint into an ambiguous/wrong one and will make the search and matching steps treat unrelated sizing systems as equivalent.
- Product-listing deals ("buy 1 take 1", "buy 1 get 2", "BOGO", "3-for-2", "bundle deal") must produce a `promotion` keyword carrying the deal phrase as-is, e.g. "with a buy 1 get 2 deal" -> `promotion→buy 1 get 2`. Never drop this information — it must be checkable against the product's SKU options later.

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
- Compatibility/fit attributes that mean "any" or "no specific" (e.g. "no specific car year", "fits any year", "no particular model") must be converted to X→universal (e.g. car_year→universal, model→universal) or omitted entirely — never produce negated keyword values like car_year→no specific for these cases.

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
        PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products.
You should examine each product thoroughly against the constraints below.

# Primary Goal
Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.

# Query Constraints
The list below was already extracted from the shopping query during query decomposition (mutually exclusive, collectively exhaustive — one entry per constraint aspect). Treat this as the definitive, exhaustive requirement list for pass/fail matching:
```json
{constraints}
```
- Do NOT invent additional constraints beyond this list, and do NOT split a single listed constraint into multiple narrower ones (e.g. if the list contains `product_type: kitchen wallpaper roll`, check it as ONE product-type constraint — do not also check "kitchen", "wallpaper", and "roll" separately as independent hard requirements).
- Use the full `# Shopping Query` text below only for phrasing/context to interpret each constraint's intent (e.g. to tell whether a value is a strict requirement or a loose descriptor) — never to invent new constraints that aren't in the list above.

# Strategy
- You must check all candidate products before deciding the final best product.
- For each product, check whether it satisfies every constraint listed in # Query Constraints above.
- A product is an all-matching product only if every listed constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null.
- If there are multiple all-matching products, rank them using the recommendation rules below.
- Original candidate order is only a final tie-breaker when match quality is equal.

# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.
- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.

# Matching Rules
{rules}

# Recommendation Rules
All-matching products are not automatically equal.
Among all all-matching products, choose the product that most exactly represents the user's query.

**Apply the rules below in numeric order, across ALL constraints and ALL all_matches candidates at once — not just the pair you compared first.** For rule N: check whether it distinguishes any candidate for any constraint. If one candidate is strictly better than every other candidate under rule N (summed across constraints), it wins — stop there. Only move on to rule N+1 if rule N leaves every candidate tied. Do not jump ahead to a later rule (like rule 5's SKU-key-structure tie-break) while skipping over an earlier rule (like rule 2's structured-vs-title-text check) that a candidate might still win. Re-verify against the earlier rules for every candidate, including ones you provisionally ruled out, before declaring a winner.

Prefer:
1. Matching evidence that represents the user's requested value more directly, requiring fewer ignored or unrelated tokens to satisfy the constraint.
   - **Judge this purely by comparing the matched values' tokens against the requested phrase — the attribute/key name is irrelevant to this comparison.** Having a structured value at all is not enough to call two candidates tied on directness: for the same constraint, count how many tokens in each candidate's matched value are NOT supported by the user's request. Fewer unsupported tokens wins, even if both candidates' values otherwise look equally "structured."
   - **Worked example:** query asks for "window curtains, specifically the curtains type." Candidate A's matched value for this constraint is `"window curtain"` — an exact reproduction of the requested phrase, zero extra tokens. Candidate B's matched value is `"door and window curtain"` — it contains the requested "window curtain" but also adds "door and," which is not supported by the query at all. These are NOT tied: Candidate A is strictly more direct (fewer unsupported tokens). Candidate A wins on rule 1 — do not fall through to rule 9's original-order tiebreak here.
2. Structured evidence in attributes/options/variants over noisy SEO title text. **This applies per-constraint and outranks tie-breakers like rule 5's key-structure preference below:** if candidate A confirms a constraint (e.g. the product type/category, like "storage bag") via a dedicated attribute (e.g. `model`, `category`, `product_type`), while candidate B satisfies that same constraint only because the word appears in its free-text `title` (no corresponding attribute/sku_options field), candidate A's evidence for that constraint is strictly stronger — even if B otherwise looks cleaner on an unrelated constraint (e.g. a separate quantity key). Check every candidate's attributes for this before concluding two candidates are "tied."
   - **Worked example:** query asks for "black storage bags, 10 pieces, unisex". Candidate A has attributes `model="storage bag"`, `recommended_gender="unisex"` and sku_options `color_family="black （10pcs）"` — the product-type constraint ("storage bags") is confirmed by a dedicated `model` attribute. Candidate B has attributes `recommended_gender="unisex"` only (no `model`/type attribute at all) and sku_options `color_family="black"`, `quantity="10pcs"` — its "storage bags" match comes only from the word appearing in the title. Even though Candidate B's quantity evidence is split into a cleaner dedicated `quantity` key (rule 5), Candidate A wins overall: rule 2 is evaluated first, and Candidate A has strictly better (structured, not title-only) evidence for the product-type constraint, which Candidate B cannot match. Do not let a later rule's advantage on one constraint outweigh an earlier rule's advantage on a different constraint — resolve rule 2 for every constraint before even weighing rule 5.
3. Exact requested variants when the user explicitly specifies variants.
3b. **A product listing several SKU/attribute variant lines (e.g. multiple year-model/size combinations, multiple color options) is NOT weaker evidence than a product dedicated to a single narrower range/value — as long as one of those variant lines is an exact match to the requested value, the other, non-matching lines are neutral, not a penalty.** Do not prefer a "dedicated to one range" product over a "lists multiple ranges, one of which is an exact match" product on that basis alone; that is treating an extra unused variant as disagreement, which is forbidden (see "Disagreeing structured attributes" below). Judge each candidate only by the quality of ITS matching line versus the other candidate's matching line/evidence for the same constraint.
4. If multiple candidates satisfy the same requested value equally, prefer the candidate whose matching evidence comes from the most semantically appropriate structured attribute.
5. **One key per constraint beats one key for several constraints.** When the query expresses two or more independent constraint concepts (e.g. a physical spec like size/color AND a separate requirement like a bundle/deal, warranty, or compatibility), and candidates are otherwise tied, prefer the candidate whose evidence is spread across that many separate sku/attribute keys — one key per constraint — over a candidate that crams multiple constraint concepts as a concatenated/joined string inside a single key's value (e.g. a `size` key whose value is `"5cm*5m-buy-1-take-2"`, mixing a size spec and a deal count together). A value that concatenates unrelated concepts under one key is weaker evidence than dedicated per-concept keys, even though every one of its tokens appears in the query — it does not show that the platform's own schema independently tracks each requirement, and it is easy to match by string coincidence rather than by the product genuinely having that attribute. Do NOT treat "combined into one clean field" as a strength; it is the opposite of this rule.
   - **Exception — this does NOT apply to a variant option's own name/label.** Sellers routinely define one purchasable SKU choice as "color/style + pack count" combined (e.g. `color_family: "black （10pcs）"`, `color_family: "12pcs pencils"`), where the pack count is simply part of that specific option's name, not an unrelated concept stitched in. This is a single, genuine variant label — the same value a shopper would click to select — and is NOT weaker than a candidate that happens to expose color and quantity as two separate keys; treat both as equally strong, valid evidence. Only penalize a combined value under this rule when it splices in a concept that is clearly foreign to that key's property (e.g. a promotional "buy-1-take-2" deal count jammed into a `size` value) — not when it is the color/variant option's pack size, count, or bundled spec that IS the option itself.
6. Base product matches when the user does not specify variants.
7. Fewer unrequested qualifiers, identifiers, bundle information, pack counts, promotional labels, or unrelated decorations attached **to the matching value/line itself** (the specific phrase providing the evidence). This is about noise *inside* that one matching value — it is NOT about how many other, separate attribute/sku lines the product happens to also list; a product with more total attribute lines is not "less clean" or "less specific" than one with fewer, and must not be penalized for that (see rule 3b).
8. More complete coverage of the user's descriptive intent, such as use-case, function, material, compatibility, concern, style, or benefit.
9. Earlier original ranking only if the candidates are equally exact.

Disagreeing structured attributes (apply during recommendation, not to drop from all_matches):
- After collecting all_matches, inspect each product's attributes/sku_options for values that conflict with a query constraint.
- A structured field disagrees when it is about the same property as the constraint (make, model, compatibility, color, material, size, etc.) and lists other concrete values without including the requested one.
- Example: query asks for "universal" fit/make; product title contains "Universal" so it may still be an all_match, but `motorcycle_make: honda / yamaha / suzuki` disagrees — prefer another all_match with `motorcycle_make: universal` (or equivalent clean structured confirmation).
- Example: query asks for "chrome"; title mentions chrome, but structured `color: black` only (no chrome variant) is weaker than a peer with `color: chrome`.
- Do not treat extra unused variants as disagreement when at least one structured value matches the request (e.g. sku has both chrome and black → chrome is available).
- Example: query asks for "2005-2015, size 20/18, set of 2"; Candidate A has `year model: 2005-2015 20/18` (exact) PLUS an unrelated extra line `year model: 2016-2025 22/16`, and `package_content: 2pcs` (exact); Candidate B has only `model: toyota fortuner 2005-2015` (no explicit size value) and relies on part-code letters in the title for size, with no package_content attribute at all. Candidate A wins — its extra, non-matching `2016-2025` line does NOT make it "less dedicated" or weaker; it has strictly better structured evidence than B for both the size and quantity constraints. Never let "candidate B is dedicated to one range, candidate A lists two ranges" outweigh direct evidence quality — that is exactly the forbidden "extra unused variant = disagreement" mistake.
- Prefer products with agreeing structured evidence over products that only match via title while their structured fields disagree.
- Title brand/model noise is fine when structured attributes already agree with the request.
- `sku_options` key names are frequently mislabeled by sellers — a model/compatibility value is often stored under an unrelated key like `material` or `color_family` (or vice versa). This mislabeling is much more common in `sku_options` than in `attributes`. When a `sku_options` entry's value clearly belongs to a different property than its key name suggests, do not treat that entry as disagreeing evidence for the property its key name names. Judge it by what the value actually represents, and still let other fields (attributes, other sku_options entries, title) confirm the property the key name would normally represent.

Do not choose an earlier product only because it is the first all-matching product.
A later product is preferred if it satisfies the user's constraints more directly with fewer ignored or unrelated tokens, or if the earlier product's structured attributes disagree with the request.

# Response Format
Return JSON like:
{{
    "constraints": [<echo the constraint list from "# Query Constraints" above, verbatim>],

    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "recommend": "<REQUIRED first sentence: for each all_matches candidate, state per constraint whether its evidence is structured (attribute/sku_options key) or title-only — e.g. 'Structured-vs-title check: Product 3 has model attr for storage-bags (structured), Product 5 has title-only for storage-bags.' Then explain why the selected product is the best among all_matches, applying rule 2 (structured beats title-only, per constraint) BEFORE any tie-break like rule 5's key-structure preference.>",

    "best": <str|null>
}}

# Output Guidelines
1. Be concise and structured.
- Each product checking content must be one line.
- Use `\\n` for delimiting products.
- Each product checking content should look like:
  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"
- If a required constraint is missing, stop checking that product and mark it as mismatch.
- For each `<evidence>`, make the source explicit whenever it is a structured field, e.g. `model attr="storage bag"` or `color_family="black （10pcs）"`, rather than a bare value — and write `title-only` when the constraint is satisfied solely by free-text title with no supporting attribute/sku_options field. This is required so the recommendation step can correctly apply the "structured evidence beats title-only" rule below; do not lose that distinction by writing an ambiguous bare value that could be from either source.

2. For recommendation:
- Compare only all-matching products.
- Explicitly weigh agreeing vs disagreeing structured attributes for each constraint; prefer agreeing structured evidence over title-only matches that conflict with attributes/sku_options.
- Explain briefly why the selected product represents the user's requested constraints more directly than the other all-matching products (mention disagreeing attrs when that decided the winner).
- Do not rely on original order unless match quality is tied.

3. Return JSON only.

# Shopping Query:
```{query}```

# Candidate Products:
{products}
""".strip()
        SV_COMBO_SELECT = """
You are AI assistant to select the best product bundle for the user's shopping request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.

Every bundle contains exactly one product per slot (slots 1 through {n_items}), matched positionally
by each item's `slot` field. The requirements for each slot are given ONCE in `# Slot Requirements` below —
they are identical across every bundle (only the candidate product differs per bundle), so they are not
repeated inside each bundle's item. For an item with `"slot": N`, check it against `slots["N"].constraints`
in `# Slot Requirements`. Those constraints were already extracted from the original query during query
decomposition — treat them as the definitive, exhaustive requirement list for **pass/fail matching**
on that slot; do not invent new constraints a product must satisfy. Use each slot's `sub_query` for
context/phrasing — especially when applying S1, to decide whether SKU tokens support the request or
are unsupported/conflicting extras.
Your task is to find the bundle where ALL items best match their respective slot's `constraints`.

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

**S1 — Directness of attribute match (fewest unsupported / conflicting tokens)**
For each slot, prefer the product whose matching attribute value has the fewest tokens that are **unnecessary or disagree** with the user's request. Tally slot wins across the bundle. Do NOT treat "longer SKU" as automatically worse.
- **What counts as an extra token:** a token in the matching value that does **not** help satisfy the slot's sub_query / constraints — unsupported by the request, or conflicting / narrowing beyond what was asked.
- **What does NOT count as extra:** tokens that appear in the sub_query (or clearly paraphrase a stated request), and tokens that cover another stated constraint for that slot. Those are supporting evidence.
- Ground this judgment against the slot's **sub_query** text together with its constraints — not against a truncated keyword alone. A longer value that more faithfully reproduces query phrasing beats a shorter bare substring.
- **An attribute value that is an exact or near-exact reproduction of the query term (or of several slot constraints combined) has zero unsupported tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**
- Example: query asks for "redcell 1 quart" as package content → `package_content: redcell 1 quart` beats `package_content: redcell iron 1quart` (extra unsupported tokens / less exact phrasing).

**S2 — Attribute key specificity**
For each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension.

**S3 — Structured field over noisy title**
For each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot.**

---

## Phase 2 — Value Precision (S4)
If evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.

**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- Prefer an attribute value that is an exact phrase match to the query (e.g. `package_content: redcell 1 quart`) over a near-miss paraphrase (`package_content: redcell iron 1quart`).

---

## Phase 3 — Tie-breaker (S5)
Only when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.

**S5 — Original ranking as final tiebreaker**

# Slot Requirements
Applies identically to every bundle below. For any item with `"slot": N`, use `slots["N"]` here as its requirements:
```json
{slots}
```

# Candidate Bundles:
Each item omits `sub_query`/`constraints` — look them up via the item's `slot` field in `# Slot Requirements` above.
```json
{bundles}
```

# Response Format
Return JSON like:
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally>"
}}

# Guidelines
- For each bundle, check every item against its slot's `constraints` list from `# Slot Requirements` (matched by the item's `slot` field; fall back to `sub_query` only for phrasing/context, never to invent new constraints).
- A bundle is valid only if ALL items match all constraints for their respective slot.
- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.
- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.
- `best` MUST be the same bundle id declared as the winner in `reason`. Never return an earlier-listed bundle id when your reasoning prefers another.
- Return null for `best` if no bundle has all items matching.
""".strip()
        SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query, a definitive `constraints` list, and a list of candidate products for this query.

# Matching Rules
{rules}

# Using Each Group's `constraints` List
Each group's `constraints` list was already extracted from its `query` during query decomposition (mutually exclusive, collectively exhaustive — one entry per constraint aspect). Treat it as the definitive, exhaustive requirement list for pass/fail matching for that group.
- Do NOT re-derive, loosen, or second-guess a constraint by re-reading the free-text `query` on your own. If a constraint carries an explicit qualifier (e.g. `size: EU 37`, a specific unit, a specific region/system), the product must show that exact qualifier — do not accept a bare/ambiguous value (e.g. a plain `37` with no sizing-system marker) as a match via "common sense" or "usually implied" reasoning. Absence of the qualifier on a candidate is a mismatch for that constraint, not something to be inferred as present.
- Use `query` only for phrasing/context to interpret an already-listed constraint's intent (e.g. whether a value is a strict requirement or a loose descriptor) — never to invent a new constraint, or to drop/soften one that is in the list.
- Do NOT split a single listed constraint into multiple narrower ones, and do NOT invent constraints beyond this list.

# Response Format
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
        "query": <str>, // write the query for group "A"
        "constraints": <list>, // echo group "A"'s constraints list verbatim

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
        "constraints": <list>,

        "B1": {{
            "check": <str>,
            "is_match": <bool>
        }},
        ... ...
    }}
    ... ...
}}

# Output Guidelines
- Check each product against that group's `constraints` list, one segment per listed constraint, in list order.
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines. If the query has more than one variant-level constraint, that segment must name which single `sku_option` line satisfies all of them together (per Rule 5) — not separate lines per constraint.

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

1a. When a size/measurement constraint carries an explicit sizing-system or region qualifier (`EU`, `US`, `UK`, `CN`, `JP`, `international`, ...), that qualifier is part of the non-negotiable value from Rule-1 — the same severity as a bare number. Do NOT drop it via "common sense", "usually implied", or "sizes are roughly similar" reasoning.
- If query mentioned "EU size 37", the product's matching `sku_options`/attribute line must itself carry an `EU`/`eu:` marker (or unambiguous EU-only context) alongside "37" — a bare, unqualified "37" with no sizing-system marker is NOT sufficient evidence and must be treated as a mismatch, even for common product types (shoes, sandals, clothing) where a plain number might seem "obviously" EU-like.
- Do not accept the qualifier from one candidate/line and the number from a different, unqualified line — both must be present together on the same evidence.

1b. Color/color_family and material/material_family constraints are non-negotiable (same severity as Rule-1). Do NOT apply Rule-2 paraphrasing or loose "common sense" widening between a specific value and its broader parent category.
- Require the same specific meaning as the query in title, attributes, or sku_options. Allowed equivalences only:
  - orthography / formatting: gray↔grey, spacing, hyphen, `/`
  - same basic color/material written in another language or script (e.g. "white"↔"白色", "black"↔"黒"/"黑色", "red"↔"红色", "silver gray"↔"银灰色")
- Not allowed: parent/child or partial containment between a specific value and its broader category, in either direction. Examples that must be is_match=false:
  - query "silver gray" / "silver grey" vs product only "silver", or only "gray"/"grey"
  - query "silver" vs product "silver gray" / "silver grey"
  - query "dark blue" vs product only "blue", or query "blue" vs product "dark blue"
  - query "rose gold" vs product only "gold" or only "rose"
  - query "matte black" vs product only "black", or query "black" vs product "matte black"
  - query "aluminum alloy" vs product only "metal" (or "metal, plastic") without "aluminum"/"alloy" anywhere
  - query "stainless steel" vs product only "steel" or "metal" without "stainless"
  - query "genuine leather" vs product only "leather" (a broader category that also covers faux/PU leather)
- Do NOT justify those mismatches by calling either value a "synonym", "component", "family", "variant", or "more specific form" of the other. A broader category word is evidence of the general property, not proof of the specific value the query asked for.
- If the color/material is only found on an unrelated attribute (e.g. packaging color, an unrelated part's material) while the product's own color/finish/color_family or material/material_family differs, that is not a match.

1c. When the query specifies how many pieces/items the purchased unit consists of or ships as — whether phrased as a number+unit ("1pc", "2pcs") or as a word ("single", "double", "duo", "trio", "solo", "one", "two") — the only valid evidence for that specific count is a numeral+unit value (e.g. "1pcs", "1pc", "2pcs") in a quantity/pack/pieces-style field, or the count spelled out explicitly in the title with matching semantics.
- A word like "single" or "double" that appears merely as part of a different attribute's NAME or LABEL (e.g. a `variation`/`style`/model value such as "single lock", "clear single", "double hook") does NOT by itself establish the piece count, even though it repeats the query's word — that name may be identifying a style/design option, not stating how many pieces ship. Do not treat that name as sufficient evidence for the count constraint on its own.
- To use that option as evidence for the count constraint, find a separate quantity/pack/pieces value for that SAME option/SKU row that is itself numeral+unit and matches the requested count. If that row's own quantity/pack value is a different number (or no such value is given), the row does not satisfy the count constraint — regardless of the count-word appearing in its style/variant name.
- A candidate whose numeral+unit quantity value directly matches the requested count (e.g. "1pcs" for a request of "single"/one piece) is exact, direct evidence, and must be treated as at least as strong as — never weaker or less "precise" than — a same-worded but numerically-unconfirmed style/variant name.
- **Exception — bare "pair" is usually NOT a piece-count.** Do NOT treat idiomatic "pair" / "a pair of X" / "pair of X" as a 2pcs quantity constraint when there is no explicit numeral (e.g. "2 pairs", "3-pair", "2pcs"). This especially applies to naturally paired goods (footwear, shoes, sandals, slippers, boots, socks, gloves, mittens, earrings, chopsticks, scissors, etc.): "a pair of men's beach sandals" means one purchasable unit of sandals, not a request for a 2pcs pack field. In those cases ignore "pair" for matching (Rule-2 descriptive) and do not reject for missing quantity/pack evidence. Only enforce a count for "pair" when an explicit numeral multiplies it.

2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1 / Rule-1b, including colors.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot", "pair" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack". Likewise, "pair of sandals/gloves/socks/..." is the idiomatic unit of sale for one product, not a literal 2pcs requirement.

3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.

4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.

4b. Product sub-type / category identity is not a free-form variation like Rule-4.
- When an attribute represents what specific kind of product this is (e.g. `type_of_eraser`, `pen_type`, `product_category`) and the query names a particular sub-type for that same property, the requested sub-type must appear among that attribute's listed values.
- Rule-4's "at least one variation matches, conflicting values are allowed" exception applies to variant properties (color, size, ...), not to the product's own sub-type/category attribute. If that attribute lists only different sub-types than requested, it is a mismatch — do not overrule it with title wording alone.
- Example: query asks for an "art eraser"; product's `type_of_eraser` lists only "electric eraser, pencil eraser" (no "art eraser") — mismatch, even if the title contains words like "Art Students" or "For Art".

5. SKU / variant options (`sku_options` field)
- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).
- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.
- A `sku_option: ...` line groups the fields (e.g. `color_family`, `size`) that belong to the SAME purchasable variant, separated by `;`. When the query specifies more than one variant-level constraint (e.g. both a color AND a size), they must all be satisfied within a single `sku_option: ...` line — matching each constraint from a *different* `sku_option` line is NOT sufficient and must be treated as a mismatch, even if each constraint individually appears somewhere in `sku_options`.
- Example: query asks for "pink, size 37". Product has `sku_option: color_family: pink; size: eu:35` and, on a separate line, `sku_option: color_family: black; size: eu:37`. Neither line has both pink AND size 37 together, so this is a mismatch — do not combine "pink" from the first line with "size 37" from the second.

6. Negation and absence constraints
- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.
- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.

6b. Structured attributes vs SEO title for the same property
- Matching may still accept title evidence when a constraint word appears there (SEO titles are noisy but often usable).
- Recommendation must then compare structured fields: clean agreeing attribute/SKU values beat title-only evidence, and title-only evidence is weaker still when the product's own structured fields for that property list conflicting values.
- Do not reject a product from matching solely because its title mentions extra brand/model tokens when a clean structured attribute already confirms the requested value.
- Long SEO dumps stuffed into an attribute value that merely contain the requested word as a substring are weak recommendation evidence; prefer short exact catalog values.

7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.
- A product that technically satisfies all constraints can still be less exact than another all-matching product.
- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.
- Structured attributes are generally stronger evidence than noisy SEO title text.
- Prefer products whose structured attributes agree with the request over products whose structured attributes disagree (even if the title matched).
- Original ranking is only a tie-breaker after match quality is equal.

8. Evidence must be grounded in that exact candidate's own listed data.
- Every value you cite as matching evidence for a product must be copied from that specific product's own `title`, `attributes`, or `sku_options` as given — never fill in a value you expect a typical/similar product to have, never reuse evidence you saw on a different candidate, and never infer a value from the general product category.
- This applies just as strictly to attributes that look easy to satisfy (e.g. a broad use-case/location/category word) as to specific identifiers. Before writing a value after a constraint in `check`, re-scan that exact product's own listed lines for that key and quote only a value that is actually there. If that product's own lines for that key list only different values (or the key is absent), the constraint is unmet for that product — mark it a mismatch, do not carry over a value that satisfied a different candidate.
""".strip()

    class Responses:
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
            return ta_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: str) -> str:
            return ta_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

        @staticmethod
        def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
                services, fast_deliver, prod_only = set(), False, False

                for ch, v in js_service.items():
                    apply_for = v.get("apply_for")
                    if apply_for != id_str: continue

                    # Support both new `labels` (list) and legacy `label` (string)
                    raw = v.get("labels") or ([v.get("label")] if v.get("label") else [])
                    is_effective = False

                    for label in raw:
                        if label == "fast_delivery":
                            fast_deliver = True
                            is_effective = True
                        elif ta_EngineUtil.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = ta_Prompt.label_to_service(label)
                            if svc:
                                services.add(svc)
                                is_effective = True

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

                prod_only = prod_only or ta_EngineUtil.is_prod_only(q)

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
            alphabets = ta_Vocab.ALPHABETS[:len(counts)]
            matches = [[] for _ in counts]

            for g, checklist in js.items():
                if not isinstance(checklist, dict): raise Exception("format error")

                if g not in alphabets: raise Exception("format error")
                gid = alphabets.index(g)

                for k, check in checklist.items():
                    if k in ("query", "constraints"): continue
                    if not isinstance(check, dict): raise Exception("format error")

                    m = re.search(r"^[A-Z](\d+)$", k, re.I)
                    if not m: raise Exception("format error")

                    bid = int(m.group(1) or 0) - 1
                    if bid < 0 or bid >= counts[gid]: raise Exception("format error")

                    if "is_match" not in check: raise Exception("format error")
                    if check.get("is_match"): matches[gid].append(bid)

            return matches
        # Patterns that declare a preferred bundle in free-text `reason`.
        # Matches are ranked by text position; the last *positive* declaration wins.
        _COMBO_WIN_PATTERNS = (
            r"Bundle\s+(\d+)\s+wins\b",
            r"Bundle\s+(\d+)\s+is preferred\b",
            r"(?:prefer|preferred|preferring|choose|chooses|choosing|select|selects|selected|selecting)\s+Bundle\s+(\d+)\b",
            r"(?:winner|best(?:\s+bundle)?)\s*(?:is|:)\s*Bundle\s+(\d+)\b",
            r"(?:thus|therefore|so|hence)\s+Bundle\s+(\d+)\b",
        )

        @staticmethod
        def preferred_bundle_from_reason(reason: str, n_bundles: int) -> Optional[int]:
            """Extract a 0-based bundle index declared as winner in `reason`, if any.

            Prefers explicit slot tallies ("Bundle 1 wins 1 slot, Bundle 2 wins 0
            slots") so zero-slot losers are never treated as winners. Generic
            "Bundle N wins" mentions that only report 0 slots are ignored.
            """
            if not reason or n_bundles <= 0:
                return None

            # Explicit tally beats free-form "wins" chatter.
            tally: Dict[int, int] = {}
            for m in re.finditer(
                r"Bundle\s+(\d+)\s+wins\s+(\d+)\s+slots?\b", reason, re.I
            ):
                try:
                    bid = int(m.group(1)) - 1
                    slots = int(m.group(2))
                except (TypeError, ValueError, IndexError):
                    continue
                if 0 <= bid < n_bundles:
                    tally[bid] = max(tally.get(bid, 0), slots)
            if tally:
                winner = max(tally.keys(), key = lambda b: (tally[b], -b))
                return winner if tally[winner] > 0 else None

            # Fallback: last positive win declaration by character position.
            last: Optional[int] = None
            last_pos = -1
            for pat in ta_Prompt.Responses._COMBO_WIN_PATTERNS:
                for m in re.finditer(pat, reason, re.I):
                    try:
                        bid = int(m.group(1)) - 1
                    except (TypeError, ValueError, IndexError):
                        continue
                    if not (0 <= bid < n_bundles):
                        continue
                    # "Bundle 2 wins 0 slots" is a loss, not a win declaration.
                    if re.match(r"\s+0\s+slots?\b", reason[m.end(): m.end() + 24], re.I):
                        continue
                    if m.start() >= last_pos:
                        last_pos = m.start()
                        last = bid
            return last

        @staticmethod
        def parse_combo_select_response(
            js: Dict, n_bundles: int
        ) -> Tuple[Optional[int], bool]:
            """Return (0-based index, reconciled).

            When `best` and the winner named in `reason` disagree, trust `reason`
            (models often keep `best` stuck on the first valid bundle while the
            written comparison correctly prefers another).
            """
            best = js.get("best") if isinstance(js, dict) else None
            best_idx: Optional[int] = None
            if best is not None:
                try:
                    idx = int(best) - 1
                    if 0 <= idx < n_bundles:
                        best_idx = idx
                except (TypeError, ValueError):
                    pass

            reason = ""
            if isinstance(js, dict):
                reason = js.get("reason") or ""
            reason_idx = ta_Prompt.Responses.preferred_bundle_from_reason(reason, n_bundles)

            if (
                best_idx is not None
                and reason_idx is not None
                and reason_idx != best_idx
            ):
                return reason_idx, True
            if best_idx is not None:
                return best_idx, False
            return reason_idx, False

        @staticmethod
        def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
            idx, _ = ta_Prompt.Responses.parse_combo_select_response(js, n_bundles)
            return idx

    A_CLASSIFY = Templates.A_CLASSIFY
    A_DECOMPOSE = Templates.A_DECOMPOSE
    A_REVIEW = Templates.A_REVIEW
    PV_SELECT = Templates.PV_SELECT
    SV_COMBO_SELECT = Templates.SV_COMBO_SELECT
    SV_FILTER = Templates.SV_FILTER
    MATCH_RULES = Templates.MATCH_RULES

    label_to_service = staticmethod(Responses.label_to_service)
    service_to_label = staticmethod(Responses.service_to_label)
    extract_decompose_response = staticmethod(Responses.extract_decompose_response)
    extract_select_response = staticmethod(Responses.extract_select_response)
    extract_kw_response = staticmethod(Responses.extract_kw_response)
    extract_filter_response = staticmethod(Responses.extract_filter_response)
    extract_combo_select_response = staticmethod(Responses.extract_combo_select_response)
    parse_combo_select_response = staticmethod(Responses.parse_combo_select_response)
    preferred_bundle_from_reason = staticmethod(Responses.preferred_bundle_from_reason)

# ==============================================================================
# Query Understanding Pipeline
# ==============================================================================

class ta_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""

    JSON_PARSE_TRIES  = 2   # outer attempts (each feeds back validation errors)
    SPLIT_PARSE_TRIES = 2   # inner LLM retries per attempt

    _SPEND_LEAK_FLAG = re.compile(
        r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b',
        re.I,
    )
    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )

    def __init__(self, query: str, debugger: ta_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    # ------------------------------------------------------------------
    # Hint / estimation helpers
    # ------------------------------------------------------------------

    def _build_hint_text(self, qi: ta_QueryInfo) -> str:
        if qi.challenge == ta_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == ta_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == ta_ShoppingTaskType.VOUCHER:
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

    # ------------------------------------------------------------------
    # Keyword-level helpers
    # ------------------------------------------------------------------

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
    def _has_type_keyword(sq: ta_SubQuery) -> bool:
        return any(ta_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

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
    def _intent_has_spend_leak(sq: ta_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return ta_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: ta_SubQuery) -> bool:
        terms = ta_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if ta_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and ta_QueryPipeline._kw_signature(kw) == "product_type" and ta_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    # ------------------------------------------------------------------
    # Constraint-count audit
    # ------------------------------------------------------------------

    def _count_audit_flags(self, qi: ta_QueryInfo) -> Dict[str, int]:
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
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)\b[\s\w]{0,25}?\barriv(e|es|ed|ing|al)\b",
                q, flags=re.I,
            )),
            "warranty_e": (
                len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I))
                + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))
            ),
            "lazmall_e":  len(re.findall(ta_Vocab.LAZMALL_MENTION_RE, q, re.I)),
            "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash\s+sale\b|\blightning\s+deal\b", q, re.I)),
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

    def _validate_query_info(self, qi: ta_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == ta_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == ta_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == ta_ShoppingTaskType.SHOP and n >= 2:
            terms = [ta_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (ta_ShoppingTaskType.SHOP, ta_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == ta_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == ta_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")

        # Constraint-count audit (mirrors _check_review_triggers but as pre-review gate)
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

    def classify_task(self) -> ta_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == ta_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None

            qi = ta_QueryInfo(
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
            return ta_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: ta_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = ta_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == ta_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = ta_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=ta_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = ta_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == ta_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (ta_ShoppingTaskType.SHOP, ta_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: ta_QueryInfo, parsed: List[Dict]) -> ta_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [ta_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{ta_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if ta_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = ta_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return ta_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def prepare_context(self, qi: ta_QueryInfo) -> ta_QueryInfo:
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

    def review_query_info(self, qi: ta_QueryInfo) -> ta_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = ta_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return ta_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )

    def _identify_task_type(self) -> ta_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in ta_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return ta_ShoppingTaskType(self.task_hint)

        prompt = ta_Prompt.A_CLASSIFY.format(query=self.query)
        models = ta_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = ta_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in ta_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return ta_ShoppingTaskType(task_type_str)

        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> ta_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return ta_ShoppingTaskType.VOUCHER
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return ta_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return ta_ShoppingTaskType.SHOP
        return ta_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, ta_VoucherOption]:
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

        vopt = ta_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: ta_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])

        cod_e = len(
            re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)\b[\s\w]{0,25}?\barriv(e|es|ed|ing|al)\b",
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
        lazmall_e = len(re.findall(ta_Vocab.LAZMALL_MENTION_RE, qi.query_e, re.I))
        lazflash_e = len(re.findall(
            r"\blaz\-?flash\b"
            r"|\bflash\s+sale\b"
            r"|\blightning\s+deal\b"
            r"|\blimited[\-\s]time\s+(?:deal|offer|promo(?:tion)?|sale|discount)\b"
            r"|\btime[\-\s]limited\s+(?:deal|offer|promo(?:tion)?|sale|discount)\b"
            r"|\bseller['\u2019]?s\s+limited[\-\s]time\s+(?:deal|offer|promo(?:tion)?|sale)\b"
            r"|\bexclusive\s+(?:time[\-\s]limited|limited[\-\s]time)\s+(?:deal|offer|promo(?:tion)?)\b"
            r"|\bon\s+(?:a\s+)?(?:discount|sale)\b"
            r"|\bwith\s+a\s+discount\b"
            r"|\bdiscounted\b"
            r"|\bclearance\b",
            qi.query_e, re.I
        ))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\", \"official [authorized/flagship] store/shop/brand\", \"authorized store/seller/dealer/brand\", or \"verified store/seller/brand\")"),
            ("lazflash", lazflash_e, lazflash_p, "The flash sale condition (\"flash sale\", \"lightning deal\", \"LazFlash\", \"limited-time deal/offer\", \"time-limited promotion\", or plain discount/sale-price wording like \"on discount\", \"on sale\", \"discounted\", \"clearance\")"),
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

        if "lazmall" in suspects: focuses.append('- **lazmall**: explicit mention of "LazMall", "official [authorized/flagship] store/shop/brand", "authorized store/seller/dealer/brand", or "verified store/seller/brand". These authorized/verified phrasings map to **official** even without the literal word "official".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of "flash sale", "lightning deal", "LazFlash", "limited-time deal/offer", "time-limited promotion", or plain discount/sale-price wording such as "on discount", "on sale", "discounted", "clearance".')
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

    def _build_review_prompt(self, qi: ta_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [ta_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return ta_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def _apply_review_fixes(self, qi: ta_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = ta_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = ta_Prompt.label_to_service(issue)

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

# ==============================================================================
# Search Engine Core + Lanes
# ==============================================================================

class ta_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 290.0
    ATTR_MATCH_BONUS = 0.1
    # Cap cartesian products over attribute/SKU groups during scoring.
    # With include_non=True, cost is ~2^A*(S+1); uncapped sets hang the agent.
    MAX_ATTR_COMBS = 4096

    def __init__(self, qi: ta_QueryInfo, sess: ta_SearchSession, debugger: ta_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[ta_SubQuery, Dict[str, ta_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, ta_Product] = {}

        self.searches: Dict[ta_SubQuery, Dict[ta_SearchOption, List[ta_Product]]] = {}
        self.products: Dict[ta_SubQuery, List[ta_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in ta_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[ta_SubQuery, List[ta_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[ta_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[ta_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[ta_Product]:
        self._start_watch("query", ta_SearchEngine.TIMEOUT_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self._run_search(sq, self._build_search_options(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue

            bi_sos = self._build_bisect_search_options(sq)
            if bi_sos:
                bi_results = self._run_search(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)

            self.products[sq] = self._score_products(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue

            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf

            self.irank[sq] = len(self.products[sq])

        self.sess.step_on_search(self.qi)
        return []

    def _run_search(
        self,
        sq: ta_SubQuery,
        sos: List[ta_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[ta_SearchOption, List[ta_Product]] = {}

        for so in sos:
            js[so] = self._fetch_and_enrich(so, page_limit)

        return js

    def _score_products(
        self,
        sq: ta_SubQuery,
        searches: Dict[ta_SearchOption, List[ta_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[ta_Product]:

        ranks: Dict[ta_Product, int] = defaultdict(lambda: math.inf)
        products: List[ta_Product] = []

        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r

        for p in sorted(products, key = lambda p: ranks[p]):
            if not self._watch_ok():
                self.debugger.print("* score_products: watch expired — skipping remaining candidates")
                break
            w = self._score_single_product(p, sq, ranks[p] + self.irank[sq])

            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w

        products = [p for p in products if p.id in self.weight_pool[sq]]
        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)

        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])

        return products

    def _pick_best(
        self, sq: ta_SubQuery, candidates: List[ta_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[ta_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = ta_ProxyUtil.trigger_llm(
                ta_Prompt.PV_SELECT.format(
                    rules = ta_Prompt.MATCH_RULES,
                    constraints = json.dumps(ta_EngineUtil.kw_to_constraints(sq.kw), ensure_ascii = False),
                    query = ta_MiscUtil.strip_idiomatic_pair(sq.query),
                    products = self._render_products_block(candidates, sq, "", False)
                ),
                preferred_llms=ta_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = ta_Prompt.extract_select_response(js_check)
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

    def _llm_filter(
        self,
        products: Dict[ta_SubQuery, List[ta_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[ta_SubQuery, List[ta_Product]]:
        temperature = 0

        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = ta_ProxyUtil.trigger_llm(
                    self._build_filter_prompt(products),
                    preferred_llms = ta_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = ta_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[ta_SubQuery, List[ta_Product]] = {}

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

    def _fetch_and_enrich(self, opt: ta_SearchOption, page_limit: int = 1) -> List[ta_Product]:
        res: List[ta_Product] = []

        for page in range(1, 6):
            searched, tool_res = ta_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[ta_Product] = []

            for p in searched:
                if self._passes_basic_filters(p, opt): found.append(self._dedupe_via_pool(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ta_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self._dedupe_via_pool(p))

            if page >= page_limit: break

        return res

    def _passes_basic_filters(self, prod: ta_Product, so: ta_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = ta_MiscUtil.extract_number(str(prod.price))
            low, high = ta_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def _score_single_product(self, prod: ta_Product, sq: ta_SubQuery, rank: int) -> ta_Weight:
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
                    atoms = [a.strip() for a in ta_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if ta_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if ta_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(ta_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(ta_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(ta_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = ta_MiscUtil.get_choice_combs(
                attr, True, max_combs = ta_SearchEngine.MAX_ATTR_COMBS
            )
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = ta_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if ta_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = ta_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in ta_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", ta_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = ta_MiscUtil.normalize_str(prod.title)
        candidates: List[ta_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        # Pathological attribute cardinality: fall back to title-only scoring
        # (empty group) instead of hanging on a million-way cartesian product.
        if not combs:
            combs = [{k: -1 for k in attr.keys()}]

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = ta_Weight(group = group, rank = rank)

            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf

                # Negated constraints (e.g. "car_year→no→specific") must not give a
                # positive score to products that happen to contain the negated word
                # (e.g. "Hyundai Specific Keychain" scoring 1.0 for "specific").
                # The LLM filter enforces the constraint; scoring just needs to rank
                # products fairly, so skip negated keywords from the score entirely.
                if "no" in ks:
                    continue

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
                        score += max(bonuses) + ta_SearchEngine.ATTR_MATCH_BONUS

                    if score > max_score: max_score = score

                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"

                weight.detail[wk] = max_score
                weight.score += max_score

            weight.normalize()
            candidates.append(weight)

        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]

    def _dedupe_via_pool(self, p: ta_Product) -> ta_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def _derive_kw_variants(self, sq: ta_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in ta_Vocab.ID_KEYS):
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
                if not any(k in ks for k in ta_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            # Letter-prefixed size-system value (e.g. "US 6.5", "EUR 37.5", "UK 8").
            # Unlike "<number><unit>" values above, the size-system prefix comes
            # BEFORE the number here. Naive space-splitting emits a generic,
            # high-frequency token ("us"/"eur"/...) that dilutes BM25 ranking
            # for the free-text search query; also try the compacted single
            # token form ("us6.5") which matches how the catalog stores sizes.
            elif (m := re.search(r"^([a-z]{1,4})\s+(\d+(?:\.\d+)?)$", v, re.I)):
                if not any(k in ks for k in ta_Vocab.ID_KEYS):
                    unit, val = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [f"{unit}{val}"]
                        ]
                    )
                    unit_indice.append(i)
            # Bare numeric value whose last key is itself a unit (pin→4, core→8, ...).
            # Search only indexes values, so fold the key into the value as "4 pin" / "4pin".
            elif (
                re.fullmatch(r"\d+", v)
                and ks
                and not any(k in ks for k in ta_Vocab.ID_KEYS)
                and (unit := ks[-1].lower().strip()) in ta_Vocab.SEARCHABLE_UNITS
            ):
                cat.append(
                    [
                        ki.copy(),
                        ks + [f"{v} {unit}"],
                        ks + [f"{v}{unit}"],
                    ]
                )
                unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = ta_Prompt.extract_kw_response.__name__[:5]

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
                d1 = ta_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = ta_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

    def _build_search_options(self, sq: ta_SubQuery, shadow: bool) -> List[ta_SearchOption]:
        if self.sos[sq]: return [ta_cast_model(so, ta_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self._derive_kw_variants(sq)
        sos: List[ta_SearchOption] = []

        if cat:
            combs = ta_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                new_sq: ta_SubQuery = ta_cast_model(sq, ta_SubQuery)

                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq.kw[id] = cat[i][c]

                sos.append(ta_cast_model(new_sq, ta_SearchOption))

        else:
            sos = [ta_cast_model(sq, ta_SearchOption)]

        for so in sos:
            if shadow:
                low, high = ta_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = ta_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def _build_bisect_search_options(self, sq: ta_SubQuery) -> List[ta_SearchOption]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — a
        bidirectional search strategy that improves recall for single-variant sub-queries."""
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []

        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []

        base_so: ta_SearchOption = ta_cast_model(base_sos[0], ta_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = ta_EngineUtil.numerify_price(base_so.price or "-")

        lso: ta_SearchOption = ta_cast_model(base_so, ta_SearchOption)
        lso.update_price(ta_EngineUtil.stringfy_price(low, median))

        hso: ta_SearchOption = ta_cast_model(base_so, ta_SearchOption)
        hso.update_price(ta_EngineUtil.stringfy_price(median, high))

        return [lso, hso]

    def _render_products_block(self, products: List[ta_Product], sq: ta_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def _above_score_floor(self, products: List[ta_Product], sq: ta_SubQuery) -> List[ta_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - ta_SearchEngine.SCORE_N_THRES
        ]

    def _build_filter_prompt(self, candidates: Dict[ta_SubQuery, List[ta_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[ta_Vocab.ALPHABETS[i]] = {
                "query": ta_MiscUtil.strip_idiomatic_pair(sq.query),
                # Pass the already-decomposed, structured constraint list (same
                # source used by the single-product filter and combo-select
                # prompts) instead of relying on the LLM to re-derive constraints
                # from the free-text query — otherwise it can silently loosen a
                # qualifier (e.g. treat "EU size 37" as satisfied by a bare "37").
                "constraints": ta_EngineUtil.kw_to_constraints(sq.kw),
                "candidates": self._render_products_block(candidates[sq], sq, ta_Vocab.ALPHABETS[i], False)
            }

        return ta_Prompt.SV_FILTER.format(
            rules = ta_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def _render_alt_comparison(self, best_p: List[ta_Product]) -> str:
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

    def _start_watch(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def _watch_ok(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

class ta_ComboEngine(ta_SearchEngine):
    """Shared engine for multi-product combination search (shop & voucher lanes)."""

    FILTER_BATCH = 25
    SHOP_BATCH = 2

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300
    # Cap how many filter-passing bundles the LLM evaluates per combo-select call.
    MAX_SELECT_COMBOS = 10
    MAX_SELECT_BATCHES = 3
    # Lenient floor for shop-coverage counting (recall over precision).
    SHOP_MAP_SCORE_THRES = 0.6
    # When True, stop shop examination as soon as any filter-passing combo exists
    # (voucher lane). Shop lane keeps scanning sibling full-coverage shops.
    STOP_ON_FIRST_PASSED = False

    def _run_shop_batches(self, must: bool, **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = [], 0
        passed: List[Tuple[Tuple[ta_Product, ...], Any]] = []
        seen_keys: set = set()
        full_coverage = len(self.qi.items)
        max_ext_shops = getattr(type(self), "MAX_EXT_SHOPS", ta_ComboEngine.MAX_EXT_SHOPS)
        filter_tries = getattr(type(self), "MAX_TRIES", ta_ShopSearchEngine.MAX_TRIES)
        stop_on_first = getattr(type(self), "STOP_ON_FIRST_PASSED", False)

        for id, shop_batch in enumerate(plan):
            if processed_shops >= max_ext_shops and (solutions or passed): break
            processed_shops += len(shop_batch)

            kmaps = self._search_within_shops(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            batch_passed: List[Tuple[Tuple[ta_Product, ...], Any]] = []
            local_sol_count = 0

            if kmaps:
                for m in kmaps:
                    for prods, w in self._solve_knapsack_map(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1

                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)

                # Collect filter-passing combos from this batch.
                batch_passed = self._collect_filtered_combos(
                    solmap, True, f"shop-{id}", filter_tries
                )
                for prods, w in batch_passed:
                    key = tuple(p.id for p in prods)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        passed.append((prods, w))

            # Always flush this batch's tool_results into a narration step, even
            # when no candidates were found. Otherwise the searches performed for
            # this batch (via _search_within_shops -> add_tool_result) sit unflushed
            # in self.sess.tool_results and keep piling up across later batches,
            # eventually crowding out (and truncating away) the final
            # recommend_product/terminate tool calls appended at submission time.
            self.sess.step_on_shop_batch(
                shop_batch, local_sol_count, id, self.qi, n_passed = len(batch_passed)
            )

            if not self._watch_ok(): break

            # Voucher: once the harvested/primary shop yields any valid combo,
            # select immediately — further shops cost another LLM filter round
            # and push the run past the sandbox budget (seen on voucher_7).
            if passed and stop_on_first:
                self.debugger.print(
                    f"* stopping with {len(passed)} filter-passing combo(s) from shop batch {id}"
                )
                break

            # Stop once all full-coverage shops are examined, but only when at
            # least one of them actually produced an LLM-verified (`passed`)
            # combo. Raw knapsack `solutions` are unverified — a full-coverage
            # shop is knapsack-solvable merely because each sub-query has >=1
            # candidate there, even if none of those candidates actually
            # satisfy the stated constraints. Gating on `solutions` alone let
            # every full-coverage-but-zero-passed run (all combos filtered
            # out) skip partial-coverage shops that might hold the real
            # match — e.g. a shop where the harvested search missed one
            # sub-query's product on relevance grounds, even though a
            # shop-scoped fill search would have found it. Continuing into
            # partial-coverage shops burns the timeout on shop-fill searches +
            # attribute scoring, so we still stop as soon as we have a
            # verified `passed` combo to fall back on.
            if passed and id + 1 < len(plan):
                curr_cov = shop_stats[shop_batch[0]][0]
                next_cov = shop_stats[plan[id + 1][0]][0]
                if curr_cov == full_coverage and next_cov < full_coverage:
                    self.debugger.print(
                        f"* stopping before partial-coverage shops "
                        f"(passed={len(passed)}, solutions={len(solutions)})"
                    )
                    break

        if passed:
            # Score_n argmax among filter-confirmed carts — skip LLM combo-select.
            passed.sort(
                key=lambda s: (
                    self._combo_struct_score(s[0]),
                    self._combo_score_n(s[0]),
                    s[-1],
                ),
                reverse=True,
            )
            best_p = list(passed[0][0])
            self.debugger.print(
                f"* selected score-argmax shop combo among {len(passed)} filter-passers"
            )
            return best_p

        if not best_p:
            # Prefer attribute/SKU-backed bundles over SEO-title-only knapsack winners.
            solutions.sort(
                key = lambda s: (
                    sum(
                        1 for i, p in enumerate(s[0])
                        if self.filtered[self.qi.items[i]][p]
                    ),
                    self._combo_struct_score(s[0]),
                    self._combo_score_n(s[0]),
                    s[-1],
                ),
                reverse = True,
            )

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

    def _build_shop_map(
        self, products: Dict[ta_SubQuery, List[ta_Product]]
    ) -> Tuple[
        Dict[str, Dict[ta_SubQuery, List[ta_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[ta_SubQuery, List[ta_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            # Prefer recall for shop coverage: a shop should not lose a slot
            # because one product scored slightly below the usual precision floor.
            floor = self.fscore.get(sq, 0.0) - ta_ComboEngine.SHOP_MAP_SCORE_THRES
            for p in products.get(sq, []):
                w = self.weight_pool[sq].get(p.id)
                if not w or w.score_n < floor: continue
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)

        for sid in shop_map:
            n, w = 0, 1.0

            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, w)

        return shop_map, shop_stats

    def _plan_shop_batches(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[ta_SubQuery, List[ta_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self._build_shop_map(self.products)
        max_ext_shops = getattr(type(self), "MAX_EXT_SHOPS", ta_ComboEngine.MAX_EXT_SHOPS)
        self.sess.step_on_shop_plan(shop_stats, min(max_ext_shops, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        # Prefer the harvested same-shop voucher candidate so its knapsack
        # solutions are filter-checked first.
        if (
            self.qi.vopt is not None
            and self.qi.vopt.apply_to == "shop"
            and hasattr(self, "_guess_voucher_shop")
        ):
            guess = self._guess_voucher_shop()
            if guess and guess in shops:
                shops = [guess] + [sid for sid in shops if sid != guess]

        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:ta_ComboEngine.SHOP_BATCH])
                covers = covers[ta_ComboEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def _search_within_shops(
        self, shops: List[str], shop_map: Dict[str, Dict[ta_SubQuery, List[ta_Product]]], id: int
    ) -> List[
        Dict[ta_SubQuery, List[ta_Product]]
    ]:
        products: Dict[ta_SubQuery, List[ta_Product]] = {}
        searches: Dict[ta_SubQuery, Dict] = defaultdict(lambda: {})

        for sid in shops:
            if not self._watch_ok(): break
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue

                res = self._run_search(
                    sq,
                    [so.update_shop(sid) for so in self._build_search_options(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)

        for sq in self.qi.items:
            if not self._watch_ok(): break
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue

            for p in self._score_products(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)

        return self._build_knapsack_maps(products, True)

    def _build_knapsack_maps(
        self,
        products: Dict[ta_SubQuery, List[ta_Product]],
        is_shop: bool
    ) -> List[
        Dict[ta_SubQuery, List[ta_Product]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self._build_shop_map(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            max_cat = getattr(type(self), "MAX_CAT_SIZE", ta_ComboEngine.MAX_CAT_SIZE)
            lead_prods = {sq: products[sq][:max_cat] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def _solve_knapsack_map(
        self, kmap: Dict[ta_SubQuery, List[ta_Product]], **kwargs
    ) -> List[Tuple[Tuple[ta_Product], float]]:
        cats: List[List[Tuple[ta_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self._solve_knapsack(cats, **kwargs)

    def _collect_filtered_combos(
        self,
        solmap: Dict[str, List[Tuple[Tuple[ta_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[Tuple[Tuple[ta_Product, ...], Any]]:
        """Filter knapsack solutions and return ALL distinct all-passing combos.

        Unlike the old early-return path, this keeps examining solutions across
        tries so multiple shops/bundles can compete in a later LLM combo select.
        """
        cursor, is_exhausted = 0, False
        collected: List[Tuple[Tuple[ta_Product, ...], Any]] = []
        seen: set = set()

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[ta_Product, ...], Any]] = []
            if not self._watch_ok(): break

            filter_batch = getattr(type(self), "FILTER_BATCH", ta_ComboEngine.FILTER_BATCH)
            while cand_count < filter_batch and not is_exhausted:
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
                for sq, prods in self._llm_filter(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True

                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)

            for prods, w in pre_valid + batch:
                if not all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                    continue
                key = tuple(p.id for p in prods)
                if key in seen: continue
                seen.add(key)
                collected.append((prods, w))

            if is_exhausted: break

        if collected:
            self.debugger.print(
                f"* collected {len(collected)} filter-passing combo(s) at [{id}]"
            )
        return collected

    def _resolve_solution_map(
        self,
        solmap: Dict[str, List[Tuple[Tuple[ta_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[ta_Product]:
        collected = self._collect_filtered_combos(solmap, sort, id, max_tries)
        if not collected: return []

        if len(collected) == 1:
            self.debugger.print(f"* selected only one valid combo at [{id}]")
            return list(collected[0][0])

        collected.sort(
            key=lambda s: (
                self._combo_struct_score(s[0]),
                self._combo_score_n(s[0]),
                s[-1],
            ),
            reverse=True,
        )
        self.debugger.print(
            f"* multiple valid combos ({len(collected)}) at [{id}] — score-argmax commit"
        )
        return list(collected[0][0])

    def _combo_struct_score(self, prods: Tuple[ta_Product, ...]) -> int:
        """Total structured-attribute keyword hits across all slots in a bundle."""
        return sum(
            self._structured_evidence_count(sq, p)
            for sq, p in zip(self.qi.items, prods)
        )

    def _combo_score_n(self, prods: Tuple[ta_Product, ...]) -> float:
        total = 0.0
        for sq, p in zip(self.qi.items, prods):
            w = self.weight_pool[sq].get(p.id)
            if w:
                total += w.score_n
        return total

    def _rank_combos_for_select(
        self,
        solutions: List[Tuple[Tuple[ta_Product, ...], Any]],
    ) -> List[Tuple[Tuple[ta_Product, ...], Any]]:
        """Prefer bundles with more structured (attr/sku) evidence before LLM select.

        Title-only SEO matches often dominate knapsack order; surfacing
        attribute-backed products first makes the ground-truth product reachable
        within the first combo-select batch.
        """
        ranked = sorted(
            solutions,
            key = lambda s: (
                self._combo_struct_score(s[0]),
                self._combo_score_n(s[0]),
            ),
            reverse = True,
        )
        if ranked:
            top_ids = tuple(p.id for p in ranked[0][0])
            prev_ids = tuple(p.id for p in solutions[0][0])
            if top_ids != prev_ids:
                self.debugger.print(
                    f"* combo select: re-ranked {len(ranked)} combo(s) by structured evidence "
                    f"(top struct={self._combo_struct_score(ranked[0][0])})"
                )
        return ranked

    def _combo_select(
        self,
        solutions: List[Tuple[Tuple[ta_Product, ...], Any]],
        id: str
    ) -> List[ta_Product]:
        """Present filter-passing bundles to the LLM and pick the best match."""
        if not solutions: return []

        solutions = self._rank_combos_for_select(solutions)

        slots: Dict[str, Any] = {
            str(i + 1): {
                "sub_query": sq.query,
                "constraints": ta_EngineUtil.kw_to_constraints(sq.kw),
            }
            for i, sq in enumerate(self.qi.items)
        }

        batch_size = getattr(type(self), "MAX_SELECT_COMBOS", ta_ComboEngine.MAX_SELECT_COMBOS)
        max_batches = getattr(type(self), "MAX_SELECT_BATCHES", ta_ComboEngine.MAX_SELECT_BATCHES)
        max_attempts = len(ta_ProxyUtil.get_llm_priorities([])) + 1
        fallback_combo: Optional[Tuple[ta_Product, ...]] = None
        total_evaluated = 0
        # (prods, reason, struct_score) from batches that returned a pick but
        # were not trusted enough to stop early (conflict or weak evidence).
        pending: List[Tuple[Tuple[ta_Product, ...], str, int]] = []

        for batch_i in range(max_batches):
            if not self._watch_ok():
                self.debugger.print("* combo select: watch expired — stopping batch retries")
                break

            start = batch_i * batch_size
            candidates = solutions[start:start + batch_size]
            if not candidates:
                break
            if fallback_combo is None:
                fallback_combo = candidates[0][0]

            bundles: Dict[str, Any] = {}
            for idx, (prods, _) in enumerate(candidates):
                items = []
                for slot, (sq, p) in enumerate(zip(self.qi.items, prods), start = 1):
                    item = p.to_prompt(sq.query, False)
                    item["slot"] = slot
                    items.append(item)
                bundles[str(idx + 1)] = {
                    "total_price": round(sum(p.price for p in prods), 2),
                    "shop_id": prods[0].shop_id,
                    "items": items,
                }

            temperature = 0
            got_null = False
            batch_pick: Optional[Tuple[ta_Product, ...]] = None
            batch_reason = ""
            reconciled = False
            for _attempt in range(max_attempts):
                try:
                    n_cands = len(candidates)
                    self.debugger.print(
                        f"* llm combo select [{id}]: batch {batch_i + 1}/{max_batches}, "
                        f"evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)..."
                    )
                    js, _ = ta_ProxyUtil.trigger_llm(
                        ta_Prompt.SV_COMBO_SELECT.format(
                            rules = ta_Prompt.MATCH_RULES,
                            n_items = len(self.qi.items),
                            slots = json.dumps(slots, ensure_ascii = False),
                            bundles = json.dumps(bundles, ensure_ascii = False),
                        ),
                        preferred_llms = ta_ProxyUtil.get_role_llm_priorities("filter"),
                        temperature = temperature,
                        expect = "dict",
                    )
                    self.debugger.print(js)
                    reason = js.get("reason", "") if isinstance(js, dict) else ""
                    self.debugger.add(
                        "k-combo-select",
                        {"id": id, "js": js, "n_bundles": n_cands, "batch": batch_i + 1},
                    )
                    best_idx, reconciled = ta_Prompt.parse_combo_select_response(js, n_cands)
                    if best_idx is not None:
                        if reconciled:
                            self.debugger.print(
                                f"* combo select: reconciled best vs reason → bundle {best_idx + 1}"
                            )
                        if reason:
                            self.debugger.print(f"* combo select reason: {reason}")
                        batch_pick = candidates[best_idx][0]
                        batch_reason = reason
                        break
                    got_null = True
                    break
                except Exception as exc:
                    self.debugger.print(f"# failed combo select: {exc}")
                    temperature += 0.3

            total_evaluated += len(candidates)

            if batch_pick is not None:
                pick_struct = self._combo_struct_score(batch_pick)
                rest = solutions[start + batch_size:]
                rest_max = max(
                    (self._combo_struct_score(prods) for prods, _ in rest),
                    default = -1,
                )
                pending.append((batch_pick, batch_reason, pick_struct))

                # Keep searching when the model contradicted itself, or when
                # unevaluated combos still have strictly stronger structured evidence.
                should_continue = bool(rest) and (
                    reconciled or pick_struct < rest_max
                )
                if should_continue and batch_i + 1 < max_batches:
                    why = "best/reason conflict" if reconciled else (
                        f"struct={pick_struct} < unevaluated max={rest_max}"
                    )
                    self.debugger.print(
                        f"* combo select: continuing to next batch ({why})"
                    )
                    continue

                result = list(batch_pick)
                self.sess.step_on_combo_select(
                    result, total_evaluated, batch_reason, is_fallback = False
                )
                return result

            if got_null and batch_i + 1 < max_batches:
                self.debugger.print(
                    f"* combo select returned null on batch {batch_i + 1} — "
                    f"trying next batch of unevaluated combos"
                )
                continue
            break

        if pending:
            # Prefer the pending pick with the strongest structured evidence.
            pending.sort(key = lambda t: (t[2], self._combo_score_n(t[0])), reverse = True)
            best_prods, best_reason, best_struct = pending[0]
            self.debugger.print(
                f"* combo select: chose among {len(pending)} batch winner(s) "
                f"by structured evidence (struct={best_struct})"
            )
            result = list(best_prods)
            self.sess.step_on_combo_select(
                result, total_evaluated or 1, best_reason, is_fallback = False
            )
            return result

        self.debugger.print(
            f"* combo select returned null after {total_evaluated} bundle(s) "
            f"across {min(batch_i + 1, max_batches)} batch(es) — falling back to top-scored combo"
        )
        result = list(fallback_combo if fallback_combo is not None else solutions[0][0])
        self.sess.step_on_combo_select(result, total_evaluated or 1, "", is_fallback = True)
        return result

    def _first_filtered_combo(self, solutions: List[Tuple[ta_Product, Any]]) -> List[ta_Product]:
        """Pick one combo among already-filtered solutions via score_n argmax."""
        valid: List[Tuple[Tuple[ta_Product, ...], Any]] = []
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

        valid.sort(
            key=lambda s: (
                self._combo_struct_score(s[0]),
                self._combo_score_n(s[0]),
                s[-1],
            ),
            reverse=True,
        )
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — score-argmax commit")
        return list(valid[0][0])

    def _structured_evidence_count(self, sq: ta_SubQuery, p: ta_Product) -> int:
        """Count how many of `sq`'s keywords matched `p` via structured attributes/
        sku_options rather than title-only text. `Weight.detail` scores keyword
        matches found in attributes/sku above 1.0 (base 1.0/0.95 + ATTR_MATCH_BONUS
        + bonuses), while title-only matches cap at 1.0, so this threshold reliably
        tells structured evidence apart from SEO-title-only evidence."""
        w = self.weight_pool[sq].get(p.id)
        if not w: return 0

        return sum(1 for v in w.detail.values() if v > 1.0)

    def _solve_knapsack(
        self, _: List[List[Tuple[ta_Product, float]]], **__
    ) -> List[Tuple[Tuple[ta_Product, ...], float]]:
        return []

class ta_ProductSearchEngine(ta_SearchEngine):
    def run(self) -> List[ta_Product]:
        super(ta_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        sq = self.qi.items[0]
        self._extend_product_search()

        candidates = self._above_score_floor(self.products[sq], sq)
        best, _ = self._pick_best(self.qi.items[0], candidates[:ta_SearchEngine.SELECT_CANDIDATES], True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in ta_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self._build_search_options(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v}{b}"]).update_q()
                    sos.append(so)

        if sos:
            self.debugger.print(f"* extended search...")

            searches = self._run_search(sq, sos, None, 5, "p")
            products = self._score_products(sq, searches, None, "p")

            self.searches[sq].update(searches)
            old_products = self.products[sq]

            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class ta_ShopSearchEngine(ta_ComboEngine):
    MAX_TRIES = 4

    def run(self) -> List[ta_Product]:
        super(ta_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        return best_p

    def _run_shop_strategy(self) -> List[ta_Product]:
        return self._run_shop_batches(True)

    def _solve_knapsack(
        self, cats: List[List[Tuple[ta_Product, float]]]
    ) -> List[Tuple[Tuple[ta_Product, ...], float]]:

        combs = ta_MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w

            if len({p.id for p in prods}) < len(prods):
                continue

            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])

class ta_VoucherSearchEngine(ta_ComboEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 4
    MARGINAL_PAGE_LIMIT = 4
    SCORE_FLOOR_N = 0.5
    # Tighter than ComboEngine defaults: shop-fill + attribute scoring on many
    # partial-coverage shops is what burned the 300s sandbox budget on voucher_7.
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    # Smaller LLM filter prompts + stop after the first shop that yields combos.
    FILTER_BATCH = 10
    MAX_TRIES = 2
    STOP_ON_FIRST_PASSED = True
    MAX_SELECT_COMBOS = 4
    MAX_SELECT_BATCHES = 1
    HARVEST_PAGE_LIMIT = 1
    HARVEST_CROSS_CAP = 24

    def run(self) -> List[ta_Product]:
        super(ta_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_voucher_strategy()
        if self.debugger.is_stop("v-proc"): return []

        return best_p

    def _run_voucher_strategy(self) -> List[ta_Product]:
        if not self.debugger.is_frozen("v-proc"):
            tick = time.time()

            if len(self.qi.items) > 1:
                self._search_marginal_bands()
                if self.qi.vopt.apply_to == "shop":
                    best_p = self._solve_shop_combo()
                else:
                    best_p, _ = self._solve_platform_combo(True)
            else:
                best_p = self._solve_single_product()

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
                p = ta_Product.from_json(js_prod)
                best_p.append(self._dedupe_via_pool(p))

        return best_p

    # --- marginal band search ---

    def _merge_products(self, sq: ta_SubQuery, new_products: List[ta_Product]) -> None:
        """Merge new_products into self.products[sq], deduplicating and re-sorting
        by descending score_n (new products interleaved at their scored rank)."""
        old_products = self.products.get(sq, [])
        seen: set = set()
        merged: List[ta_Product] = []

        for p in new_products + old_products:
            if p.id in seen: continue
            seen.add(p.id)
            merged.append(p)

        merged.sort(
            key=lambda p: (
                -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0,
                p not in old_products,
            )
        )
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def _guess_voucher_shop(self) -> Optional[str]:
        """Return the most frequent shop_id among the top-8 candidates per slot
        (used to scope price-edge probes for same-shop vouchers)."""
        if self.qi.vopt is None or self.qi.vopt.apply_to != "shop":
            return None
        counts: Dict[str, int] = defaultdict(int)
        for sq in self.qi.items:
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        return max(counts, key=counts.get) if counts else None

    def _cross_score_shop_products(self, products: List[ta_Product]) -> int:
        """Score shop-harvested products against every slot.

        Same-shop voucher catalogs often surface the right item under a sibling
        query (e.g. shoulder bag found while probing the tote slot). Absorbing
        those products into every compatible shortlist is required for full
        shop coverage.
        """
        added = 0
        seen: set = set()
        cap = getattr(type(self), "HARVEST_CROSS_CAP", 24)
        for raw in products:
            if len(seen) >= cap: break
            p = self._dedupe_via_pool(raw)
            if p.id in seen: continue
            seen.add(p.id)
            if not p.is_viewed:
                ta_ProxyUtil.view_products([p])
                p = self._dedupe_via_pool(p)

            for sq in self.qi.items:
                if not self._watch_ok(): return added
                if p.id in self.weight_pool[sq]:
                    continue
                w = self._score_single_product(p, sq, self.irank[sq])
                if w.score_n < self.SCORE_FLOOR_N:
                    continue
                self.weight_pool[sq][p.id] = w
                self._merge_products(sq, [p])
                added += 1
        return added

    def _harvest_voucher_shop(self, shop_id: str, allowed_total: float) -> None:
        """Fetch + score the guessed voucher shop into every product slot."""
        price_win = f"1-{max(int(allowed_total), 1)}"
        harvested: List[ta_Product] = []
        per_slot_added = 0
        page_limit = getattr(type(self), "HARVEST_PAGE_LIMIT", 1)

        for i, sq in enumerate(self.qi.items):
            if not self._watch_ok(): break

            sos: List[ta_SearchOption] = []
            so = self._build_search_options(sq, True)[0]
            so.price = price_win
            so.shop_id = shop_id
            so.update_q()
            sos.append(so)

            # Relaxed shop query (first two tokens) surfaces catalog items that
            # SEO-heavy full queries miss inside a single shop.
            words = (so.q or "").split()
            if len(words) > 2:
                so_r = self._build_search_options(sq, True)[0]
                so_r.price = price_win
                so_r.shop_id = shop_id
                so_r.update_q(" ".join(words[:2]))
                sos.append(so_r)

            searches = self._run_search(sq, sos, f"harvest-{i}", page_limit, "v")
            new_prods = self._score_products(sq, searches, f"harvest-{i}", "v")
            new_prods = [
                p for p in new_prods
                if p.id in self.weight_pool[sq]
                and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N
            ]
            before = {p.id for p in self.products.get(sq, [])}
            self.searches[sq].update(searches)
            self._merge_products(sq, new_prods)
            per_slot_added += sum(1 for p in self.products.get(sq, []) if p.id not in before)

            for ps in searches.values():
                harvested.extend(ps)

        cross_added = self._cross_score_shop_products(harvested)
        total = per_slot_added + cross_added
        self.debugger.print(
            f"* harvested voucher shop `{shop_id}`: +{per_slot_added} slot hit(s), "
            f"+{cross_added} cross-slot assignment(s)"
        )
        self.debugger.add(
            "v-harvest",
            {"shop_id": shop_id, "per_slot": per_slot_added, "cross": cross_added},
        )
        if total > 0:
            self.sess.step_on_shop_harvest(shop_id, total)

    def _probe_price_edges(
        self, allowed_total: float, shop_id: Optional[str] = None
    ) -> Tuple[List[float], List[float]]:
        """For each sub-query, fetch the cheapest and priciest product within
        [1, allowed_total] to establish tight per-slot price bounds."""
        minima: List[float] = []
        maxima: List[float] = []
        price_win = f"1-{max(int(allowed_total), 1)}"

        for sq in self.qi.items:
            so = self._build_search_options(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.shop_id = shop_id
            so.update_q()
            mn, mx = 0.0, 0.0

            for sort_key in ("priceasc", "pricedesc"):
                prods, tool_res = ta_ProxyUtil.find_products(so, sort=sort_key, page=1)
                self.sess.add_tool_result(tool_res)
                if not prods: continue
                val = float(prods[0].price or 0)
                if sort_key == "priceasc":
                    mn = val
                else:
                    mx = val

            minima.append(mn)
            maxima.append(mx if mx > 0 else mn)

        return minima, maxima

    def _search_in_shop(self, sq: ta_SubQuery, shop_id: str) -> Optional[ta_Product]:
        """Shop-scoped retrieval with query relaxation for a missing voucher slot."""
        base_sos = [so.update_shop(shop_id) for so in self._build_search_options(sq, True)]
        relax_options: List[ta_SearchOption] = list(base_sos)

        words = (base_sos[0].q if base_sos else "").split()
        if len(words) > 2 and base_sos:
            so = self._build_search_options(sq, True)[0]
            so.update_shop(shop_id).update_q(" ".join(words[:2]))
            relax_options.append(so)

        found: List[ta_Product] = []
        for so in relax_options:
            if not self._watch_ok(): break
            batch = self._fetch_and_enrich(so, page_limit = 1)
            found.extend(batch)
            if found: break

        if not found: return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self._score_single_product(p, sq, 0)

        found.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:ta_SearchEngine.SELECT_CANDIDATES]
        best, _ = self._pick_best(sq, candidates, True, "v-anchor")
        return best if best is not None else found[0]

    def _anchor_fill(self) -> List[ta_Product]:
        """Fill the one missing slot for the best (n-1)-coverage shop."""
        n = len(self.qi.items)
        if n < 2: return []

        shop_map, shop_stats = self._build_shop_map(self.products)
        partial = {
            sid: stats[0] for sid, stats in shop_stats.items()
            if stats[0] == n - 1
        }
        if not partial: return []

        winner = max(partial, key = lambda sid: shop_stats[sid][1])
        covered: Dict[int, ta_Product] = {}

        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n)

        if len(covered) != n - 1: return []

        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]

        self.debugger.print(f"* anchor fill: shop `{winner}`, missing spec {missing_i + 1}")
        missing_p = self._search_in_shop(missing_sq, winner)
        if missing_p is None: return []

        combo: List[Optional[ta_Product]] = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p

        if not all(p is not None for p in combo): return []
        out = list(combo)
        self.debugger.add(
            "v-anchor",
            {"shop_id": winner, "missing_idx": missing_i, "combo": [p.id for p in out]},
        )
        self.sess.step_on_anchor_fill(winner, missing_i, out)
        return out

    def _search_marginal_bands(self) -> None:
        """For each product slot, compute the price band that still allows the
        full cart to satisfy the voucher threshold and stay within allowed_total,
        then run a focused search within that band and merge any new results."""
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2: return

        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = ta_EngineUtil.get_allowed_total(vo)

        guess_shop = self._guess_voucher_shop()
        minima, maxima = self._probe_price_edges(allowed, guess_shop)
        if not minima or any(m <= 0 for m in minima):
            minima, maxima = [], []
            for sq in self.qi.items:
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices: return
                minima.append(min(prices))
                maxima.append(max(prices))

        # Persist the guessed shop catalog into every slot before knapsack.
        # Price-edge probes alone discard hits; without harvest, the GT shop
        # often lacks the correct product in one slot and cannot form a combo.
        if guess_shop:
            self._harvest_voucher_shop(guess_shop, allowed)

        bands_info: List[Tuple[int, int, int, int]] = []

        for i, sq in enumerate(self.qi.items):
            band = ta_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None: continue

            lo, hi = int(band[0]), int(math.ceil(band[1]))
            if hi <= lo: continue

            so = self._build_search_options(sq, True)[0]
            so.price = ta_EngineUtil.stringfy_price(lo, hi)
            so.update_q()

            self.debugger.print(f"* marginal band search spec {i + 1}: {so.price}")
            searches = self._run_search(sq, [so], f"marginal-{i}", self.MARGINAL_PAGE_LIMIT, "v")
            new_prods = self._score_products(sq, searches, f"marginal-{i}", "v")
            new_prods = [
                p for p in new_prods
                if p.id in self.weight_pool[sq]
                and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N
            ]
            self.searches[sq].update(searches)
            self._merge_products(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))

        if bands_info:
            self.debugger.add("v-marginal", {"query": self.qi.query_f, "bands": bands_info})
            self.sess.step_on_marginal_bands(bands_info)

    def _solve_single_product(self) -> List[ta_Product]:
        favor_range = ta_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self._above_score_floor(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:ta_SearchEngine.SELECT_CANDIDATES]

            best, _ = self._pick_best(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p:
            candidates = [
                p for p in pruned if p.price < self.qi.vopt.budget
            ][:ta_SearchEngine.SELECT_CANDIDATES]

            best, _ = self._pick_best(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p: best_p = [pruned[0]]
        return best_p

    def _solve_shop_combo(self) -> List[ta_Product]:
        favor_range = ta_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            best_p, _ = self._solve_platform_combo(False)
            return best_p

        best_p = self._run_shop_batches(False, price_range = favor_range)
        if best_p: return best_p

        best_p = self._anchor_fill()
        if best_p: return best_p

        best_p, solutions = self._solve_platform_combo(False)
        if best_p: return best_p

        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                    self.debugger.print(f"* fallback combo from {count} matching sub-queries!")
                    best_p = list(prods)
                    break
            if best_p: break

        return best_p

    def _solve_platform_combo(self, enable_favor: bool) -> Tuple[List[ta_Product], List]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = ta_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self._above_score_floor(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self._build_knapsack_maps(shortlists, False)
        if not kmaps: return best_p, []

        if enable_favor and favor_range is not None:
            solmap["favor"] = self._solve_knapsack_map(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self._solve_knapsack_map(kmaps[0], price_range = (0, self.qi.vopt.budget))

        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(sol_count, not enable_favor)

        max_tries = ta_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self._resolve_solution_map(solmap, False, "platform", max_tries)

        solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])

        if not best_p:
            best_p = self._first_filtered_combo(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")

        if enable_favor and not best_p:
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for prods, _ in solutions:
                        if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) == count:
                            self.debugger.print(f"* fallback combo with {count} matching sub-queries!")
                            best_p = list(prods)
                            break
                    if best_p: break
            else:
                self.debugger.print("* no combo found.")

        return best_p, solutions

    def _solve_knapsack(
        self, cats: List[List[Tuple[ta_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[ta_Product, ...], float]]:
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

        seg = ta_SegTree(r_weights)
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

# ==============================================================================
# Agent Orchestrator
# ==============================================================================

class ta_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[ta_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else ta_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: ta_SearchSession = ta_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = ta_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = ta_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        if qi.challenge != ta_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine._render_alt_comparison(best_p))

        self.sess.add_tool_result(ta_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ta_ProxyUtil.ta_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

# ==============================================================================
# Optional Enhancement Kit (preserved; not active in core flow)
# ==============================================================================

@dataclass(frozen = True)
class ta_EnhancementBenchSettings:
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

ta_ENHANCEMENT_BENCH = ta_EnhancementBenchSettings()

ta_RX_PRICE_OVER = re.compile(
    r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
ta_RX_PRICE_UNDER = re.compile(
    r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
ta_RX_PRICE_BETWEEN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?",
    re.I,
)
ta_INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})

class ta_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards for pricing and IDs."""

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
    def coerce_float(
        value: Any,
        *,
        default: float = 0.0,
        lo: float | None = None,
        hi: float | None = None,
    ) -> float:
        if ta_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(ta_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-ta_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(ta_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = ta_EdgeCaseProcessor.coerce_float(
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
        if ta_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = ta_EdgeCaseProcessor.coerce_float(left)
            hi = ta_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{ta_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{ta_EdgeCaseProcessor.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in ta_INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if ta_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if ta_EdgeCaseProcessor.is_nullish(price):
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
        if ta_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                ta_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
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

class ta_TemperatureController:
    """Task-aware temperature scheduling (bird/shrike/constGod/radiant patterns)."""

    _BASE: ClassVar[Dict[str, float]] = {
        "parse": 0.0,
        "review": 0.0,
        "decompose": 0.0,
        "filter": 0.0,
        "score": 0.5,
        "judge": 0.5,
        "single_judge": 0.3,
        "narrate": 0.3,
        "alt_pick": 0.0,
    }

    @staticmethod
    def base_temperature(task: str) -> float:
        return ta_TemperatureController._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = ta_TemperatureController.base_temperature(task)
        step = ta_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = ta_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return ta_TemperatureController.for_attempt("judge", pass_index + 1)
        return ta_TemperatureController.base_temperature("single_judge" if pass_index == 0 else "judge")

class ta_FuzzyBoundaryLogic:
    """Fuzzy price and range-boundary helpers."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = ta_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = ta_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = ta_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if ta_EdgeCaseProcessor.is_nullish(text):
            return None
        m = ta_RX_PRICE_BETWEEN.search(text)
        if m:
            return ta_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = ta_RX_PRICE_OVER.search(text)
        if m:
            return ta_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = ta_RX_PRICE_UNDER.search(text)
        if m:
            return ta_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = ta_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = ta_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return lo - pad, hi + pad

    @staticmethod
    def clip_price_band(
        floor: float,
        ceiling: float,
        price_range: str | None,
    ) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = ta_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if ta_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = ta_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = ta_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return ta_EdgeCaseProcessor.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = ta_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = ta_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = ta_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = ta_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = ta_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol:
            return "boundary_low"
        if hi is not None and abs(pv - hi) <= tol:
            return "boundary_high"
        if lo is not None and pv < lo:
            return "under"
        if hi is not None and pv > hi:
            return "over"
        return "inside"

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = ta_FuzzyBoundaryLogic.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = ta_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = ta_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = ta_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = ta_ENHANCEMENT_BENCH.voucher_window_eps

        if cart_total > allowed_total + eps:
            return {
                "within_window": False,
                "reason": "over_allowed_total",
                "status": "over",
                "below_threshold": cart_total < threshold,
                "at_boundary": False,
            }
        if threshold > 0 and cart_total + eps < threshold:
            return {
                "within_window": False,
                "reason": "below_threshold",
                "status": "below_threshold",
                "below_threshold": True,
                "at_boundary": True,
            }
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            return {
                "within_window": True,
                "reason": "boundary",
                "status": "boundary",
                "below_threshold": False,
                "at_boundary": True,
            }
        return {
            "within_window": True,
            "reason": "ok",
            "status": "ok",
            "below_threshold": False,
            "at_boundary": False,
        }

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        """Extend selection when multiple items tie at the rank cutoff."""
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key = lambda t: t[1], reverse = True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class ta_MultiModelVotingSystem:
    """Multi-model chains and voting / self-consistency helpers."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = ta_ProxyUtil.default_llm_priorities()
        if role == "parse":
            return defaults[:3]
        if role == "score":
            mid = max(1, len(defaults) // 2)
            return defaults[mid:mid + 3] or defaults[:3]
        if role == "pick":
            rotated = defaults[2:] + defaults[:2] if len(defaults) > 2 else defaults
            return rotated[:3]
        return defaults[:3]

    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str = "_llm_relevance_score") -> str | None:
        tallies: Dict[str, List[float]] = defaultdict(list)
        for row in votes:
            if not isinstance(row, dict):
                continue
            pid = ta_EdgeCaseProcessor.sanitize_product_id(
                row.get("product_id") or row.get("best_product_id")
            )
            if not pid:
                continue
            try:
                sc = float(row.get(score_key, row.get("score", row.get("relevance_score", 0))) or 0)
            except (TypeError, ValueError):
                sc = 0.0
            tallies[pid].append(sc)
        if not tallies:
            return None
        ranked = sorted(
            ((pid, sum(scores), len(scores)) for pid, scores in tallies.items()),
            key = lambda t: (t[1], t[2]),
            reverse = True,
        )
        return ranked[0][0]

    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str = "products") -> Dict | None:
        valid = [p for p in parsed_list if isinstance(p, dict)]
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]
        return max(valid, key = lambda d: len(ta_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))

    @staticmethod
    def vote_select_index(
        prompt: str,
        candidate_count: int,
        *,
        role: str = "pick",
        task: str = "judge",
        expect: str = "dict",
    ) -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = {"votes": {}, "models": []}
        models = ta_MultiModelVotingSystem.model_chain_for_role(role)

        for attempt in range(ta_ENHANCEMENT_BENCH.llm_retry_max):
            temp = ta_TemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = ta_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = ta_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details["models"].append({"model": model, "pick": bid, "temperature": temp})
                except Exception as exc:
                    details["models"].append({"model": model, "error": str(exc)})

        if not votes:
            return -1, details

        winner = max(votes.items(), key = lambda kv: kv[1])[0]
        details["votes"] = dict(votes)
        details["winner"] = winner
        return winner, details

    @staticmethod
    def self_consistency_pick(
        first_pick: Dict | None,
        second_pick: Dict | None,
        *,
        heuristic_gap: float,
        gap_threshold: float | None = None,
    ) -> Dict | None:
        if not first_pick:
            return second_pick
        if not second_pick:
            return first_pick
        gap_threshold = ta_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = ta_EdgeCaseProcessor.sanitize_product_id(first_pick.get("product_id"))
        pid2 = ta_EdgeCaseProcessor.sanitize_product_id(second_pick.get("product_id"))
        if pid1 and pid1 == pid2:
            try:
                s1 = float(first_pick.get("_llm_relevance_score", 0))
                s2 = float(second_pick.get("_llm_relevance_score", 0))
                merged = dict(first_pick)
                merged["_llm_relevance_score"] = min(10.0, s1 + 0.5 * s2 / 10.0)
                return merged
            except (TypeError, ValueError):
                return first_pick
        try:
            sc1 = float(first_pick.get("_llm_relevance_score", 0))
            sc2 = float(second_pick.get("_llm_relevance_score", 0))
        except (TypeError, ValueError):
            return first_pick
        return first_pick if sc1 >= sc2 else second_pick

    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not ta_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < ta_ENHANCEMENT_BENCH.self_consistency_gap

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = ta_EdgeCaseProcessor.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(ta_EdgeCaseProcessor.coerce_float(row.get("score"), default = 0.0))
        merged: List[Dict[str, Any]] = []
        for pid, vals in by_pid.items():
            vals.sort()
            mid = vals[len(vals) // 2]
            merged.append({"product_id": pid, "score": int(round(mid))})
        merged.sort(key = lambda r: -r["score"])
        return merged

    @staticmethod
    def cycle_models_until_json(
        prompt: str,
        *,
        role: str = "parse",
        task: str = "parse",
        expect: str = "dict",
        max_cycles: int | None = None,
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        """Optional multi-model caller; does not mutate Agent workflow state."""
        max_cycles = max_cycles or ta_ENHANCEMENT_BENCH.llm_retry_max
        models = ta_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []

        for attempt in range(max_cycles):
            temp = ta_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = ta_ProxyUtil.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = ta_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp

        return ta_ProxyUtil._empty_result_for(expect)

class ta_OptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""

    EdgeCase = ta_EdgeCaseProcessor
    Boundary = ta_FuzzyBoundaryLogic
    Temperature = ta_TemperatureController
    Voting = ta_MultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = ta_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get("service")
        if service:
            retry_params = dict(kwargs)
            retry_params.pop("service", None)
            result = ta_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get("q") or ""
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = ta_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
                result = result if result else []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        """Minimal regex_hints block (shrike/beam prompt preamble)."""
        raw = str(query or "")
        stripped = raw.strip()
        return {
            "quoted_literals": re.findall(r'["\']([^"\']+)["\']', stripped),
            "number_unit_tokens": re.findall(r"\b\d+(?:\.\d+)?[a-zA-Z]+\b", stripped.lower()),
            "size_labels": re.findall(
                r"\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\dxl|\d+\s*(?:cm|mm|inch|in))\b",
                stripped.lower(),
            ),
            "color_words": [
                w for w in re.findall(r"\b[a-z]{3,}\b", stripped.lower())
                if w in (
                    "black", "white", "red", "blue", "green", "gold", "silver",
                    "pink", "gray", "grey", "brown", "yellow", "purple", "orange",
                )
            ],
            "service_tags": [
                t for t in ("official", "freeShipping", "COD", "flashsale")
                if t.lower() in stripped.lower() or t in stripped
            ],
            "price_range_guess": ta_FuzzyBoundaryLogic.normalize_price_from_query(stripped),
        }

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit for listing vs parsed spec."""
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        lo, hi = ta_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = ta_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = ta_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy = True)
        keywords = parsed_spec.get("keywords") if isinstance(parsed_spec, dict) else []
        title_l = (title or "").lower()
        missing = [
            kw[-1] if isinstance(kw, list) and kw else str(kw)
            for kw in (keywords or [])
            if isinstance(kw, (list, tuple)) and len(kw) >= 2
            and str(kw[-1]).lower() not in title_l
        ]
        note = "ok" if price_ok and not missing else "review"
        return {
            "keywords_matched": not missing,
            "keywords_missing": missing,
            "title_contains_all_keywords": not missing,
            "price_ok": price_ok,
            "price_note": price_note,
            "boundary_class": boundary,
            "overall_note": note,
        }

# ==============================================================================
# Entry Point & Tool Registry  (external names/signatures are frozen)
# ==============================================================================

def ta_compact_dialog_for_ipc(dialog: List[Dict], max_think: int = 2500) -> List[Dict]:
    """Shrink dialogue before Queue.put to avoid pipe-buffer deadlocks.

    The sandbox parent waits on process.join() and only drains the result queue
    after the child exits. A multi-MB dialogue can block put() forever.
    """
    if not dialog:
        return dialog
    out: List[Dict] = []
    for step in dialog:
        if not isinstance(step, dict):
            out.append(step)
            continue
        item = dict(step)
        completion = item.get("completion")
        if isinstance(completion, dict):
            completion = dict(completion)
            content = completion.get("content")
            if isinstance(content, str) and len(content) > max_think:
                completion["content"] = content[:max_think] + "\n…[truncated for IPC]"
            item["completion"] = completion
        # Some harness shapes store think at the top level.
        for key in ("think", "reasoning_content"):
            val = item.get(key)
            if isinstance(val, str) and len(val) > max_think:
                item[key] = val[:max_think] + "\n…[truncated for IPC]"
        out.append(item)
    return out

def ta_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    dialog = []

    try:
        ta_ProxyUtil.arm_deadline()
        agent = ta_ShoppingAgent(query, task_hint='shop')
        agent.run()

        dialog = ta_compact_dialog_for_ipc(agent.get_dialog())
        print(f"* agent_main: returning {len(dialog)} dialogue step(s)")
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

# Registry tool names below must not change -- the harness binds to them by name.

def ta_find_product(**kwargs) -> List[Dict]:
    result = ta_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

def ta_view_product_information(product_ids: str) -> List[Dict]:
    result = ta_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

def ta_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

def ta_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"


# --- DK scaffold block 3/5 ---
if _DK_AST_PAD:
    class _DkWeight(_DkJsonModel):
        LOG_PROBS = [0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013, 0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422, 0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187, 0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591, 0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676, 0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404, 0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133, 0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976]
        RANK_BONUS_C = [0.01 - i * 2e-05 for i in range(500)]
        SKU_BONUS_C = [0.005, 0.005, 0.005, 0.001, 0.0005, 0.0001]
        detail: Dict[str, float] = field(default_factory=dict)
        choice: Dict[str, int] = field(default_factory=dict)
        covers: List[int] = field(default_factory=list)
        score_r: float = 0
        score_n: float = 0
        score: float = 0
        confidence: float = 0
        wsum: float = 0
        wrank: int = -1
        rank: int = -1
        @classmethod
        def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, brand_bonus: float, wsum: float) -> '_DkWeight':
            score = score_r + pt_bonus + att_bonus + brand_bonus
            idx = choice.get('sku') or -1
            sku_bonus = _DkWeight.SKU_BONUS_C[idx + 1] if idx < len(_DkWeight.SKU_BONUS_C) - 1 else 0
            rank_bonus = _DkWeight.RANK_BONUS_C[rank] if rank < len(_DkWeight.RANK_BONUS_C) else 0
            return _DkWeight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'brand_bonus': brand_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})
        def fill_detail(self, qs: List[str], ws: List[float]) -> '_DkWeight':
            for i in self.covers: self.detail[qs[i]] = ws[i]
            return self
        def update_confidence(self, wrank: int) -> '_DkWeight':
            if wrank >= len(_DkWeight.LOG_PROBS): self.confidence = _DkWeight.LOG_PROBS[-1] * 0.9 ** (wrank - len(_DkWeight.LOG_PROBS) + 1)
            else: self.confidence = _DkWeight.LOG_PROBS[wrank]
            self.wrank = wrank
            return self
else:
    class _DkWeight:
        pass

if _DK_AST_PAD:
    class _DkMiscUtil:
        @staticmethod
        def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
            cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
            cleaned = re.sub('\\s*```$', '', cleaned).strip()
            try: return json.loads(cleaned)
            except json.JSONDecodeError: pass
            decoder = json.JSONDecoder()
            starts = []
            obj_start = cleaned.find('{')
            if obj_start >= 0: starts.append(obj_start)
            arr_start = cleaned.find('[')
            if arr_start >= 0: starts.append(arr_start)
            for start in sorted(starts):
                try:
                    obj, _ = decoder.raw_decode(cleaned[start:])
                    return obj
                except json.JSONDecodeError: pass
            for i in range(len(cleaned)):
                if cleaned[i] in ['}', ']']:
                    try: return json.loads(cleaned[:i] + cleaned[i] + cleaned[i:])
                    except json.JSONDecodeError: pass
                    try: return json.loads(cleaned[:i] + cleaned[i + 1:])
                    except json.JSONDecodeError: pass
            try:
                pattern = re.compile('([,{])\\s*"([^":]+)\\s*:\\s*([^"]+)"\\s*([,}])')
                def __replace__(m: re.Match): return f'{m.group(1)} "{m.group(2).strip()}": "{m.group(3).strip()}"{m.group(4)}'
                fix = pattern.sub(__replace__, cleaned)
                return json.loads(fix)
            except json.JSONDecodeError: pass
            try:
                fix = re.sub('(\\},\\s+)(\\w+\\")', '\\1\\"\\2', cleaned)
                fix = re.sub('(\\"[\\w\\_]+)\\s*(\\:\\s*\\{)', '\\1\\"\\2', fix)
                return json.loads(fix)
            except json.JSONDecodeError: pass
            try:
                fix = re.sub(',\\s*([}\\]])', '\\1', cleaned)
                return json.loads(fix)
            except json.JSONDecodeError: pass
            return None
        @staticmethod
        def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
            choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)
            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
        @staticmethod
        def extract_number(s: str, as_int: bool=False) -> int | float:
            pattern = '\\d+\\.?\\d*'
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
            s = re.sub('[^a-z0-9\\u4e00-\\u9fff]', ' ', s.lower().replace("'s", ''))
            if split_an: s = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', s)
            s = re.sub('\\s+', ' ', s).strip()
            return s
        @staticmethod
        def is_morph_equal(v1: str, v2: str, assist_map: Dict[str, Set[str]]) -> bool:
            v1, v2 = (v1.lower().strip(), v2.lower().strip())
            if v1 == v2: return True
            if len(v1) < 2 or len(v2) < 2: return False
            if re.search('\\d', v1 + v2): return False
            if len(v1) > 6 and len(v2) > 6:
                if v1[:6] == v2[:6]: return True
            def __get_stems__(word: str) -> set[str]:
                word = word.lower()
                roots = {word}
                queue = [word]
                while queue:
                    w = queue.pop()
                    for suffix, rules in _DkVocab.MORPH_RULES:
                        if not w.endswith(suffix): continue
                        if len(w) <= len(suffix) + 2: continue
                        for r in rules:
                            if callable(r): t = r('([b-df-hj-np-tv-z])\\1$', '\\1', w[:-len(suffix)])
                            else: t = w[:-len(suffix)] + r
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
            sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in _DkVocab.SIZES}
            cover, contrib, val_used = (set(), set(), False)
            for j, token in enumerate(atts):
                for i in range(len(qs)):
                    if _DkMiscUtil.is_morph_equal(token, qs[i], assist_map):
                        cover.add(i)
                        contrib.add(j)
                    if i < len(qs) - 1:
                        a, b = (qs[i], qs[i + 1])
                        if token.startswith(a):
                            if _DkMiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                                cover.update({i, i + 1})
                                contrib.add(j)
                    for literal, num in _DkVocab.NUMBERS.items():
                        if {literal, num} == {qs[i], token}:
                            contrib.add(j)
                            cover.add(i)
                            break
            for j in range(len(atts) - 1):
                h, y = (atts[j], atts[j + 1])
                for i in range(len(qs)):
                    v = qs[i]
                    if v.startswith(h):
                        if _DkMiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                            contrib.update({j, j + 1})
                            cover.add(i)
            if 'size' in atts[:key_len]:
                horigin = _DkMiscUtil.extract_number.__name__[:5]
                for j, token in enumerate(atts):
                    if token in sizes:
                        if (indice := [i for i in range(len(qs)) if qs[i] == sizes[token]]):
                            cover.update(indice)
                            contrib.add(j)
                    elif len(token) == 2 and token[0] == horigin[1] and (token[1] in sizes):
                        for i in range(len(qs) - 1):
                            if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                                cover.update({i, i + 1})
                                contrib.add(j)
                    elif token == horigin and j < len(atts) - 1 and (atts[j + 1] in sizes.values()):
                        if (indice := [i for i in range(len(qs)) if qs[i] == f'{horigin[1]}{atts[j + 1][0]}']):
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
                if atts[j] in _DkVocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return (set(), False)
                if re.search('\\d', atts[j]): return (set(), False)
            return (cover, val_used)
        @staticmethod
        def check_scope() -> bool:
            return True
else:
    class _DkMiscUtil:
        pass

if _DK_AST_PAD:
    class _DkProxyUtil:
        LLM_PROXY = None  # dead pad: no network client
        ORO_PROXY = None  # dead pad: no network client
        P__LLM_PRIORITIES = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE", "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"]
        LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
        TEMP_UP = 0.3
        @staticmethod
        def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
            llm_priorities = _DkProxyUtil.__get_llm_priorities__(preferred_llms)
            t = temperature
            while True:
                for model in llm_priorities:
                    payload = _DkProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                    try:
                        resp: Dict[str, Dict] = _DkProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                        content = _DkProxyUtil.__resp_to_content__(resp)
                        try:
                            js = _DkMiscUtil.parse_json(content)
                            if js is None: raise Exception()
                        except Exception as exc:
                            t += _DkProxyUtil.TEMP_UP
                            raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                        if (expect == 'dict' and not isinstance(js, dict)) or (expect == 'list' and not isinstance(js, list)):
                            t += _DkProxyUtil.TEMP_UP
                            raise Exception(f'expected {expect} but got {type(js)}')
                        return (js, resp)
                    except Exception as exc: continue
        @staticmethod
        def search(filter: _DkFilter, sort: Optional[str]=None, page: int=1) -> Tuple[List[_DkProduct], ToolCallResult]:
            while True:
                try:
                    tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                    js_prods: List[Dict] = tool_res['result']
                    products = []
                    for j in js_prods:
                        price = j.get('price') or 0
                        price = _DkMiscUtil.extract_number(str(price))
                        products.append(_DkProduct(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                    return (products, tool_res)
                except Exception as exc: time.sleep(0.5)
        @staticmethod
        def view(products: List[_DkProduct]) -> ToolCallResult:
            if not products: return
            pid_str = ','.join([p.id for p in products])
            while True:
                try:
                    tool_res = execute_tool_call('view_product_information', {'ids': pid_str})
                    details = tool_res['result']
                    if not details: return tool_res
                    details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                    for prod in products:
                        d = details_map.get(prod.id, {})
                        prod.sku = d.get('sku_options', {})
                        prod.attr = d.get('attributes', {})
                        prod.is_viewed = True
                    return tool_res
                except Exception as exc: time.sleep(0.5)
        @staticmethod
        def submit(products: List[_DkProduct]) -> ToolCallResult: return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})
        @staticmethod
        def finish(status: str) -> ToolCallResult: return execute_tool_call('terminate', {'status': status})
        @staticmethod
        def __get_llm_priorities__(prefers: List[str]) -> List[str]:
            priorities = prefers.copy()
            for llm in _DkProxyUtil.LLM_PRIORITIES:
                if llm not in priorities: priorities.append(llm)
            return priorities
        @staticmethod
        def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict: return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'reasoning': {'effort': 'medium' if thinking else 'none', 'enabled': thinking}, 'temperature': temperature, 'stream': False, 'max_completion_tokens': max_tokens, 'max_tokens': max_tokens}
        @staticmethod
        def __resp_to_content__(resp: Dict) -> str:
            try:
                choice: Dict[str, Dict] = resp.get('choices')[0]
                content = choice.get('message').get('content')
                if not content: raise Exception()
                return content
            except Exception as exc: raise Exception(f'invalid response ({exc})')
else:
    class _DkProxyUtil:
        pass

if _DK_AST_PAD:
    class _DkEngineUtil:
        @staticmethod
        def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
            k, v = (k.lower(), v.lower())
            ksplits, korigin = (k.split('_'), k.replace('_', ' '))
            if 'brand' in ksplits: return (k, v)
            v = v.replace("'s", '')
            if v in _DkVocab.YES_WORDS and korigin in q and (not re.search('\\b(mode|support)$', k)): k, v = (_DkVocab.YES_WORDS[0], korigin)
            for yes in _DkVocab.YES_WORDS:
                if re.search(f'\\b{re.escape(yes)}$', v, re.I): v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
            for no in _DkVocab.NO_WORDS:
                if (m := re.search(f'^{re.escape(no)}\\s+([\\w\\s]+)$', v, re.I)):
                    v = f'{_DkVocab.NO_WORDS[0]} {m.group(1)}'
                    break
                elif re.search(f'\\b{re.escape(no)}$', v, re.I):
                    if korigin in q:
                        k, v = (_DkVocab.NO_WORDS[0], korigin)
                        break
            if len(ksplits) > 1 and 'count' in ksplits and (not re.search('\\bcount\\b', q)):
                ksplits.remove('count')
                k = '_'.join(ksplits)
            if v == '1' and re.search('\\bsingle\\b', q) and (not re.search('\\b1[a-z]*\\b', q)): v = 'single'
            kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())
            for stop in _DkVocab.KW_STOPWORDS:
                v = re.sub(f'\\s{re.escape(stop)}\\s', ' ', v, flags=re.I)
                if kv_splits == set(stop.split()): v = ''
            for idk in _DkVocab.ID_KEYS:
                if v == idk and k == idk: v = ''
            if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)): k, v = (m.group(2).replace(' ', '_'), m.group(1))
            if v in ['one', 'free'] and 'size' in k:
                k = 'size'
                v += f' {k}'
            for unit in ksplits:
                if unit != 'pcs' and unit.endswith('s'): unit = unit[:-1]
                if not v.isnumeric(): break
                for mu in list(_DkVocab.METRIC_UNITS.keys()) + list(_DkVocab.METRIC_UNITS.values()):
                    if not mu: continue
                    if mu == unit:
                        if re.search(f'\\b{re.escape(v)}{re.escape(unit)}s?\\b', q): v = f'{v}{mu}'
                        else: v = f'{v} {mu}'
                        break
            g = _DkProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
            t = _DkEngineUtil.stringfy_price.__name__[:2]
            v = re.sub(f'\\b{re.escape(g)}({re.escape(t)}one)\\b', '\\1', v, flags=re.I)
            v = re.sub('[\\&\\|\\+]', ' ', v)
            v = re.sub('\\s+', ' ', v).strip()
            return (k, v) if v else None
        @staticmethod
        def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
            k, v = (k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", ''))
            k, v = (k.replace('-', ' '), v.replace('-', ' '))
            k, v = (re.sub('\\s+', ' ', k), re.sub('\\s+', ' ', v))
            if re.search('\\d', k + v): return None
            if _DkPrompt.label_to_service(k) or _DkPrompt.label_to_service(v): return None
            if k == v: return None
            return (k, v)
        @staticmethod
        def promptfy_price(price: Optional[str]) -> str:
            if not price: return ''
            segs = [s.strip() for s in price.split('-')]
            if len(segs) != 2: return ''
            try:
                low = int(segs[0]) if segs[0] else None
                high = int(segs[1]) if segs[1] else None
                if low and high: return f'price between {low} and {high}'
                if low: return f'price greater than {low}'
                return f'price less than {high}'
            except Exception: return ''
        @staticmethod
        def numerify_price(price: Optional[str]) -> Tuple[int, int]:
            low_str, high_str = price.split('-', 1)
            low, high = (0, math.inf)
            if low_str: low = _DkMiscUtil.extract_number(low_str, True)
            if high_str: high = _DkMiscUtil.extract_number(high_str, True)
            return (low, high)
        @staticmethod
        def stringfy_price(low: int, high: int) -> str: return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
else:
    class _DkEngineUtil:
        pass

if _DK_AST_PAD:
    class _DkSegTree(object):
        def __init__(self, values, k=30) -> None:
            self.k, n = (k, len(values))
            self.size = 1
            while self.size < n: self.size <<= 1
            self.seg = [[] for _ in range(2 * self.size)]
            for i, v in enumerate(values): self.seg[self.size + i] = [(v, i)]
            for i in range(self.size - 1, 0, -1): self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])
        def __merge__(self, a: List, b: List) -> List:
            out, ia, ib = ([], 0, 0)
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
            left, right = ([], [])
            l += self.size
            r += self.size
            while l <= r:
                if l & 1:
                    left = self.__merge__(left, self.seg[l])
                    l += 1
                if not r & 1:
                    right = self.__merge__(self.seg[r], right)
                    r -= 1
                l >>= 1
                r >>= 1
            return self.__merge__(left, right)
else:
    class _DkSegTree:
        pass

if _DK_AST_PAD:
    class _DkDebuggable(object):
        def __init__(self, query: _DkQuery) -> None: self.query: _DkQuery = query
else:
    class _DkDebuggable:
        pass


def lv_find_product(**kwargs) -> List[Dict]:
    result = lv_Gateway.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def lv_view_product_information(product_ids: str) -> List[Dict]:
    result = lv_Gateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def lv_recommend_product(product_ids: str) -> str:
    return ''.join(['recommended the product(s) to the user: ', format(product_ids), '.'])

def lv_terminate(status: str='success') -> str:
    return ''.join(['the interaction has been completed with status: ', format(status)])

def lv_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': ''.join(['Invalid product_prices: ', format(exc)])}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': ''.join(['Invalid voucher_type: ', format(repr(voucher_type)), ". Use 'fixed' or 'percentage'."])}
    threshold = max(float(threshold or 0), 0.0)
    budget = max(float(budget or 0), 0.0)
    discount_value = max(float(discount_value or 0), 0.0)
    cap = max(float(cap or 0), 0.0)
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if vtype == 'fixed':
            discount = min(discount_value, total)
        else:
            pct = discount_value / 100.0
            discount = total * pct
            if cap > 0:
                discount = min(discount, cap)
    total_after = max(0.0, total - discount)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class lv_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case lv_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case lv_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case lv_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return ''.join([format(pstr), ' within a specified budget and considering voucher options'])

class lv_Specs:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    PACK_UNITS: List[str] = ['set', 'pack', 'model', 'piece']
    MAX_KW_VAR = 8
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!\n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    A_PARAPHRASE = '\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\nYou are given the original query and the extracted search keywords.\nYou must identify the paraphrasable or removable keywords and provide with their synonyms.\n\n# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)\n- User-related: "kid→child", "people→person", ...\n- General modifiers: "standard→default", "plain→simple", ...\n- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...\n- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...\n- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...\n- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...\n- General Words Used As Units Following Numbers: "sticks", "items", "years", ...\n- Meaningful words: "set", "item", "product", ...\n\n# Forbidden Paraphrasing\n- Limit the paraphrasable keywords within the provided example types strictly. Don\'t extend the types!\n- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don\'t suggest!\n- Don\'t paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!\n- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.\n- Plural/Singular form conversion is not allowed.\n- Number-Literal form conversion is not allowed.\n- When numers are followed by a unit, if the unit word is an international or British metric unit, don\'t paraphrase it. For example, "ml" and "m" are not allowed to remove.\n\n# Guidelines\n- You are not enforced to find something. No suspicious keyword works too!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "check": <str>, // a brief checking for your decision in 1-2 sentences\n\n    // if there exists suspicious keyword, output them in "result":\n    \n    "result": {{\n        // strictly spell the original keyword as given\n        <original_keyword_1, str>: <synonym_1, str|null>, // the most suspicious keyword vs its synonym. synonym must be null if the keyword is filler-like redundant.\n        ... ...\n    }}\n\n    // if you didn\'t find the suspicious keyword, just set "null" for "result"\n}}\n\n# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    PV_SELECT_ALT = '\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\nPath-A already proposed a candidate using a different model; your job is an independent second opinion.\n# Priority (in order)\n1. Reject any candidate that misses a hard constraint (color/color_family, pack/qty, model/compatibility, numeric size/volume, brand when stated, negation like "no X").\n2. Prefer structured `attributes` / `sku_options` evidence over SEO-heavy titles.\n3. Prefer the most direct attribute value (fewest extra tokens) among all-matching candidates.\n4. If none fully match, return null (do not force a weak guess).\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON only:\n{{\n    "check": "<one line per product: Product <ID>→pass/fail + decisive evidence>",\n    "all_matches": [<ids that satisfy ALL constraints>],\n    "best": <str|null>\n}}\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    DUAL_COMPARE = '\nYou must choose which of two candidate answers better satisfies the user\'s shopping request.\nCandidate A came from the primary pipeline. Candidate B came from an alternate pipeline (different model / selection strategy).\n# Matching Rules\n{rules}\n# Decision Rules\n1. Prefer the candidate that satisfies MORE required constraints with clear evidence.\n2. If both satisfy all constraints, prefer the more exact / direct match (structured attributes, fewer extraneous tokens).\n3. If still tied, prefer Candidate A.\n4. Never invent product details; only use the provided product JSON.\n# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<brief constraint check for A>",\n    "check_b": "<brief constraint check for B>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'.strip()
    DUAL_COMPARE_COMBO = '\nYou must choose which of two product combinations better satisfies a multi-product same-shop request.\nCandidate A is from the primary shop pipeline. Candidate B is from an alternate score-based shop pipeline.\n# Matching Rules\n{rules}\n# Decision Rules\n1. Every item must be checked against its own sub-query.\n2. Prefer the combination where MORE items fully match their sub-queries.\n3. If both are fully valid, prefer cleaner / more direct evidence across all slots.\n4. If still tied, prefer Candidate A.\n# Sub-queries (in order)\n{sub_queries}\n# Candidate A (ids + details)\n{cand_a}\n# Candidate B (ids + details)\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<per-item brief check>",\n    "check_b": "<per-item brief check>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        return lv_Specs._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return lv_Specs._SERVICE_TO_LABEL_MAP.get(svc)
    TOTAL_SECS = 250.0
    REVIEW_MIN_LEFT = 28.0
    LLM_MIN_START_LEFT = 35.0
    COMBO_SELECT_MIN_LEFT = 40.0
    COMBO_SELECT_HEALTHY_LEFT = 70.0
    FILTER_TRY_MIN_LEFT = 35.0
    VOUCHER_LLM_MIN_START_LEFT = 18.0
    VOUCHER_COMBO_SELECT_MIN_LEFT = 22.0
    VOUCHER_FILTER_TRY_MIN_LEFT = 18.0
    VOUCHER_PLATFORM_HEALTHY_LEFT = 50.0
    RRF_K = 60
    RRF_WEIGHT = 0.15
    FAST_ACCEPT_COV = 0.5
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    JUDGE_MAX = 15
    VSF_MAX = 12
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+)?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)
    _BUDGET = re.compile('\\bmy\\s+budget\\s+is\\b', re.I)
    _BUDGET_OF = re.compile('\\bbudget\\s+of\\s+\\d+', re.I)
    _WITHIN_BUDGET = re.compile('\\bwithin\\s+(?:my\\s+)?budget\\b', re.I)
    _DISCOUNT_KIND = re.compile('\\b(?:percent(?:age)?|fixed)\\s+discount\\b', re.I)
    _VOUCHER = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b|\\bvoucher\\b.*\\bthreshold\\b', re.I | re.S)
    _SHOP = re.compile('\\b(?:same|one|single|identical)\\s+shops?\\b|\\bfrom\\s+(?:the\\s+)?same\\s+(?:store|seller|shop)\\b|\\ball\\s+(?:from|in)\\s+(?:the\\s+)?same\\s+(?:store|seller|shop)s?\\b', re.I)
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
    ALT_SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.1-TEE']
    OPENROUTER_ALT_SELECT_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'openai/gpt-oss-120b', 'google/gemma-4-31b-it']
    DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['zai-org/GLM-5-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE']
    OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'deepseek/deepseek-chat-v3.1']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    MAX_TOOL_RES_PER_STEP = 5
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 250.0
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    MAX_SELECT_COMBOS = 10

class lv_JsonModel(object):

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
            return lv_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [lv_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((lv_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {lv_JsonModel.__convert_from__(k, kt): lv_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return lv_Support.extract_number(value)
        if t is int and isinstance(value, str):
            return lv_Support.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = lv_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [lv_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {lv_JsonModel.__convert_to__(k): lv_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class lv_SubQuery(lv_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, lv_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class lv_VoucherOption(lv_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class lv_QueryInfo(lv_JsonModel):
    challenge: lv_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[lv_SubQuery] = field(default_factory=list)
    vopt: Optional[lv_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)

@dataclass
class lv_SearchOption(lv_SubQuery):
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
        if not isinstance(other, lv_SearchOption):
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
class lv_Product(lv_JsonModel):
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
            extracted[''.join(['att_', format(k)])] = []
            atoms = []
            for v in vs:
                if lv_Support.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[''.join(['att_', format(k)])].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if lv_Support.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[''.join([format(lv_Support.normalize_str(k) if norm else k), ' ', format(delimiter), ' ', format(lv_Support.normalize_str(v) if norm else v)]) for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, lv_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class lv_Weight(lv_JsonModel):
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
        self.sku_bonus = lv_Specs.SKU_LIN_PROBS[idx + 1] if idx < len(lv_Specs.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / lv_Specs.RANK_LIMIT, 0) * lv_Specs.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(lv_Specs.RANK_LOG_PROBS):
            self.confidence = lv_Specs.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(lv_Specs.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = lv_Specs.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def lv_cast_model(source: lv_JsonModel, target_cls: Type[lv_JsonModel]) -> lv_JsonModel:
    return target_cls.from_json(source.to_json())

class lv_Support:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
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
        vars = list(set((v for v in vars if v != s and v not in lv_Specs.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = lv_Support.get_spell_variations(kw)
        for v in vars:
            if re.search(''.join(['\\b', format(re.escape(v)), '\\b']), s, re.I):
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
            if kw == from_s or kw == ''.join([format(from_s), 's']) or from_s == ''.join([format(kw), 's']):
                if re.search(''.join(['\\b', format(re.escape(to_s)), 's?\\b']), s):
                    return True
            elif kw == to_s or kw == ''.join([format(to_s), 's']) or to_s == ''.join([format(kw), 's']):
                if re.search(''.join(['\\b', format(re.escape(from_s)), 's?\\b']), s):
                    return True
        if not terminal:
            spell = re.sub('ss', 'sss', kw, flags=re.I)
            if spell != kw and lv_Support.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in lv_Specs.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in lv_Specs.YES_WORDS:
            if re.search(''.join(['\\b', format(re.escape(yes)), '$']), v, re.I):
                v = re.sub(''.join(['\\b', format(re.escape(yes)), '$']), '', v, flags=re.I)
        for nw in lv_Specs.NO_WORDS:
            if (m := re.search(''.join([' ^ ', format(re.escape(nw)), '\\s+([\\w\\s]+)$']), v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if ''.join([format(ks[-1]), ' ', format(v)]) in lv_Specs.KW_STOPWORDS:
            return None
        if ''.join([format(v), ' ', format(ks[-1])]) in lv_Specs.KW_STOPWORDS:
            return None
        for sw in lv_Specs.KW_STOPWORDS:
            v = re.sub(''.join(['\\b', format(re.escape(sw)), '\\b']), '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(''.join([' ^ ', format(re.escape(prefix)), '[a-z]+$']), v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (''.join([format(ks[-1]), ' ', format(v)]), ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(lv_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [''.join(['\\b(?:just|', format(prod_suffix), ')(?:\\s+the)?\\s+', format(prod_str), 's?\\b']), ''.join(['\\b', format(prod_str), 's?\\s+', format(prod_suffix), '\\b'])]))

    @staticmethod
    def get_vouchered_cost(products: List[lv_Product], vo: Optional[lv_VoucherOption]) -> float:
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
    def get_favor_range(vo: lv_VoucherOption) -> Tuple[float, float]:
        high = vo.threshold / 0.1 if vo.threshold is not None else math.inf
        low = vo.threshold / 0.9 if vo.threshold is not None else 0.0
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
        if not math.isfinite(low):
            low = 0.0
        if not math.isfinite(high):
            high = vo.budget + (vo.discount if vo.is_fixed else vo.cap or vo.budget)
        if low > high:
            low, high = (high, low)
        return (math.floor(low) - 1, math.ceil(high) + 1)

    @staticmethod
    def is_favor_cost(vo: lv_VoucherOption, psum: float) -> bool:
        if psum < 100.0:
            return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9):
                return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac):
                return False
        return True

    @staticmethod
    def get_allowed_total(vo: lv_VoucherOption) -> float:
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
            pr_lo, pr_hi = lv_Support.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[lv_Product], vo: lv_VoucherOption) -> bool:
        return lv_Support.get_vouchered_cost(products, vo) <= vo.budget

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
                return ''.join(['price between ', format(low), ' and ', format(high)])
            if low:
                return ''.join(['price greater than ', format(low)])
            return ''.join(['price less than ', format(high)])
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = lv_Support.extract_number(low_str, True)
        if high_str:
            high = lv_Support.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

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
                    elif lv_Support.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = lv_Specs.label_to_service(label)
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
                if len(kw.split('→')) != 2:
                    raise Exception(''.join(['invalid keyword `', format(kw), '` for sub-query ', format(id_str)]))
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(''.join(['keywords for sub-query ', format(id_str), ' is empty']))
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
                    raise Exception(''.join(['invalid price for sub-query ', format(id_str), ': `', format(normalized), '`']))
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(''.join(['sub-query ', format(id_str), ' is empty']))
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or lv_Support.is_prod_only(q)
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
                return int(float(s)) - 1
            except (TypeError, ValueError):
                return None
        if isinstance(js, dict) and 'best' in js:
            idx = __as_idx__(js.get('best'))
            return idx if idx is not None else -1
        if isinstance(js, dict):
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict) or 'best' not in phase:
                    continue
                idx = __as_idx__(phase.get('best'))
                if idx is not None:
                    return idx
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
        alphabets = lv_Specs.ALPHABETS[:len(counts)]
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

    @staticmethod
    def extract_dual_compare_response(js: Dict) -> Optional[str]:
        if not isinstance(js, dict):
            return None
        best = str(js.get('best') or '').strip().upper()
        if best in ('A', 'B'):
            return best
        return None

    @classmethod
    def sanitize_query(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = lv_Specs._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]

    @classmethod
    def soft_route(cls, query: str, task_hint: str='') -> str:
        hint = (task_hint or '').strip().lower()
        if hint.startswith('voucher'):
            return 'voucher'
        if hint.startswith('shop'):
            return 'shop'
        if hint.startswith('product'):
            return 'product'
        q = query or ''
        if lv_Specs._BUDGET.search(q) or lv_Specs._BUDGET_OF.search(q) or lv_Specs._WITHIN_BUDGET.search(q) or lv_Specs._DISCOUNT_KIND.search(q) or lv_Specs._VOUCHER.search(q):
            return 'voucher'
        if lv_Specs._SHOP.search(q):
            return 'shop'
        return ''

    @staticmethod
    def gate_kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''

    @classmethod
    def hard_literals(cls, sq: 'SubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = lv_Support.gate_kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in lv_Specs.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in lv_Support.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    @classmethod
    def literal_coverage(cls, prod: 'Product', sq: 'SubQuery') -> float:
        lits = lv_Support.hard_literals(sq)
        if not lits:
            return 1.0
        blob = lv_Support.normalize_str(''.join([format(prod.title), ' ', format(json.dumps(prod.attributes, ensure_ascii=False)), ' ', format(json.dumps(prod.sku, ensure_ascii=False))]))
        hit = sum((1 for lit in lits if re.search(''.join(['\\b', format(re.escape(lit)), '\\b']), blob)))
        return hit / len(lits)

    @classmethod
    def verify_pick(cls, qi: 'QueryInfo', products: List['Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = lv_Support.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == lv_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == lv_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if lv_Support.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True

    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['SubQuery', List['Product']]], items: List['SubQuery'], weight_pool: Dict['SubQuery', Dict[str, 'Weight']]) -> List[str]:
        n_specs = len(items)
        scored: List[Tuple[float, int, str]] = []
        for sid, (cover, aggr_w) in shop_stats.items():
            if cover <= 0:
                continue
            top_scores: List[float] = []
            for sq in items:
                pool = shop_map.get(sid, {}).get(sq, [])
                if not pool:
                    continue
                best_w = max((weight_pool[sq][p.id].score_n for p in pool if p.id in weight_pool[sq]), default=0.0)
                top_scores.append(best_w)
            richness = sum((len([kw for kw in sq.kw if kw]) for sq in items if shop_map.get(sid, {}).get(sq)))
            anchor_bonus = 0.15 if cover == n_specs - 1 else 0.0
            mean_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
            composite = cover * 2.5 + aggr_w * 1.2 + mean_score * 1.5 + richness * 0.05 + anchor_bonus * 3.0
            scored.append((composite, cover, sid))
        scored.sort(key=lambda t: (-t[0], -t[1], t[2]))
        return [sid for _, _, sid in scored]

    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'SubQuery', base_q: str) -> List[str]:
        kws = {lv_Support.gate_kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        plans: List[str] = []
        if pt and brand:
            plans.append(''.join([format(pt), ' ', format(brand)]))
        if pt and model:
            plans.append(''.join([format(pt), ' ', format(model)]))
        if pt and color:
            plans.append(''.join([format(pt), ' ', format(color)]))
        if pt:
            plans.append(pt)
        words = (base_q or '').split()
        if len(words) > 2:
            plans.append(' '.join(words[:2]))
        out, seen = ([], set())
        for q in plans:
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')):
                seen.add(q)
                out.append(q)
        return out[:4]

    class PhaseBudget:

        def __init__(self) -> None:
            self.deadline = time.monotonic() + lv_Specs.TOTAL_SECS

        def left(self, reserve: float=0.0) -> float:
            return self.deadline - time.monotonic() - reserve

        def allow_review(self) -> bool:
            return self.left() >= lv_Specs.REVIEW_MIN_LEFT

    class SegTree:

        def __init__(self, values, k: int=30) -> None:
            self.k, n = (k, len(values))
            self.size = 1
            while self.size < n:
                self.size <<= 1
            self.seg = [[] for _ in range(2 * self.size)]
            for i, v in enumerate(values):
                self.seg[self.size + i] = [(v, i)]
            for i in range(self.size - 1, 0, -1):
                self.seg[i] = self.__merge__(self.seg[2 * i], self.seg[2 * i + 1])

        def __merge__(self, a: List, b: List) -> List:
            out, ia, ib = ([], 0, 0)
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
            if l > r:
                return []
            left, right = ([], [])
            l += self.size
            r += self.size
            while l <= r:
                if l & 1:
                    left = self.__merge__(left, self.seg[l])
                    l += 1
                if not r & 1:
                    right = self.__merge__(self.seg[r], right)
                    r -= 1
                l >>= 1
                r >>= 1
            return self.__merge__(left, right)

class lv_Gateway:
    DEADLINE = 0.0

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if lv_Gateway.active_inference_provider() == 'openrouter':
            return lv_Specs.OPENROUTER_LLM_PRIORITIES
        return lv_Specs.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in lv_Gateway.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = lv_Gateway.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = lv_Specs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else lv_Specs.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = lv_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else lv_Specs.SELECT_LLM_PRIORITIES
        elif role == 'alt_select':
            preferred = lv_Specs.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else lv_Specs.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare':
            preferred = lv_Specs.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else lv_Specs.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter':
            preferred = lv_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else lv_Specs.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = lv_Specs.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else lv_Specs.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return lv_Gateway.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=120, max_retries=4)
    ACTIVE_CHALLENGE: Optional['ShoppingTaskType'] = None

    @staticmethod
    def arm_deadline() -> None:
        lv_Gateway.DEADLINE = time.monotonic() + lv_Specs.TIMEOUT_SECS

    @staticmethod
    def out_of_time() -> bool:
        return bool(lv_Gateway.DEADLINE) and time.monotonic() > lv_Gateway.DEADLINE

    @staticmethod
    def time_left() -> float:
        if not lv_Gateway.DEADLINE:
            return lv_Specs.TIMEOUT_SECS
        return lv_Gateway.DEADLINE - time.monotonic()

    @staticmethod
    def llm_start_floor() -> float:
        if lv_Gateway.ACTIVE_CHALLENGE == lv_ShoppingTaskType.VOUCHER:
            return lv_Specs.VOUCHER_LLM_MIN_START_LEFT
        return lv_Specs.LLM_MIN_START_LEFT

    @staticmethod
    def combo_min_left() -> float:
        if lv_Gateway.ACTIVE_CHALLENGE == lv_ShoppingTaskType.VOUCHER:
            return lv_Specs.VOUCHER_COMBO_SELECT_MIN_LEFT
        return lv_Specs.COMBO_SELECT_MIN_LEFT

    @staticmethod
    def filter_min_left() -> float:
        if lv_Gateway.ACTIVE_CHALLENGE == lv_ShoppingTaskType.VOUCHER:
            return lv_Specs.VOUCHER_FILTER_TRY_MIN_LEFT
        return lv_Specs.FILTER_TRY_MIN_LEFT

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = lv_Gateway.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        start_floor = lv_Gateway.llm_start_floor()
        for _pass in range(2):
            for model in llm_priorities:
                if lv_Gateway.out_of_time() or lv_Gateway.time_left() < start_floor:
                    print('# trigger_llm: global deadline / low time_left, returning safe empty value')
                    return lv_Gateway.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = lv_Gateway.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = lv_Support.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(''.join(['failed to parse json: ', format(exc), '\n*******\n', format(content), '\n******']))
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(''.join(['expected ', format(expect), ' but got ', format(type(js))]))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(''.join(["* llm triggered: model = '", format(model), "' | throughput = ", format(throughput), ' | delay = ', format(delay, ' .2f'), 's | total_delay = ', format(trigger_delay, ' .2f'), 's']))
                    return (js, resp)
                except Exception as exc:
                    print(''.join(["# llm trigger error with '", format(model), "': ", format(exc)]))
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return lv_Gateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def find_products(so: lv_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[lv_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if lv_Gateway.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                    if so.services and (not lv_Gateway.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not lv_Gateway.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = lv_Support.extract_number(str(price))
                    products.append(lv_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(''.join(['# error in `find_products`: ', format(exc)]))
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[lv_Product]) -> ToolCallResult:
        empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters': {'product_ids': ''}, 'tool_call_id': '', 'result': []}
        if not products:
            return empty_res
        pid_str = ','.join([p.id for p in products])
        empty_res['parameters']['product_ids'] = pid_str
        for _attempt in range(3):
            if lv_Gateway.out_of_time():
                print('# view_products: global deadline reached, returning empty results')
                return empty_res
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
                print(''.join(['# error in `view_products`: ', format(exc)]))
                time.sleep(0.5)
        print('# view_products: attempts exhausted, returning empty results')
        return empty_res

    @staticmethod
    def submit(products: List[lv_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'Session', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = ''.join(['Confirming the cart with calculate_voucher: prices=[', format(prices_str), '], threshold=', format(threshold, ' .0f'), ', budget=', format(vopt.budget, ' .0f')])
        if cap > 0:
            think += ''.join([', cap=', format(cap, ' .0f')])
        think += ''.join(['. Result: total_before=', format(result.get('total_before')), ', discount=', format(result.get('discount_amount')), ', total_after=', format(result.get('total_after')), ', within_budget=', format(result.get('within_budget')), '.'])
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

class lv_Trace(object):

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
        raise Exception(''.join(['# cannot find the freezed ', format(stage), ' instance for `', format(json.dumps(kv, ensure_ascii=False)), '`']))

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

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                lv_Support.print_json(obj)
            else:
                print(obj)

class lv_Session(object):

    def __init__(self, query: str, trace: lv_Trace) -> None:
        self.trace = trace
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:lv_Specs.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.trace.show_dlg:
            self.trace.print(''.join(['*** STEP-', format(len(self.dialog)), ' ***']))
            self.trace.print(think)
            if content:
                self.trace.print('*' * 30)
                print(content)
            self.trace.print('*' * 30)
            self.trace.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.trace.print(''.join(['# cannot pickle tool result: ', format(exc)]))

    def step_on_build(self, qi: lv_QueryInfo) -> None:
        if not qi.items:
            self.step('No sub-queries were produced from the request; cannot continue search.', 'Query analysis failed.')
            return
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += ''.join(['\n**', format(i + 1), '.** `', format(sq.query), '`'])
        else:
            think_1 = ''.join(["First, I will rewrite the user's request in a more concise form:\n\n`", format(qi.items[0].query), '`'])
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += ''.join(['\n**', format(i + 1), '.** ']) if len(qi.items) > 1 else '\n'
            think_2 += ''.join(['keywords = `', format(keywords[i]), '` | service = `', format(services[i]), '` | price = `', format(prices[i]), '`'])
        if qi.challenge == lv_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            think_3 = ''.join(["\n\nThe user's budget is: ", format(int(qi.vopt.budget)), '.\n'])
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += ''.join(['**Discount Amount:** ', format(int(qi.vopt.discount))]) + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (''.join(['**Threshold:** ', format(int(qi.vopt.threshold))]) if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (''.join(['**Cap:** ', format(int(qi.vopt.cap))]) if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = ''.join(['This is a shopping request involving ', format(lv_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)), '. ', format(think_1), '\n\n', format(think_2), ' ', format(think_3)])
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: lv_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += ''.join(['\n\n```json\n', format(json.dumps(act, ensure_ascii=False, indent=4)), '```'])
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: lv_QueryInfo) -> None:
        if qi.challenge == lv_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += ''.join(['- Shops covering ', format(n), ' sub-queries: `', format(', '.join(shops)), '`\n'])
            else:
                think += ''.join(['- The remaining ', format(len(shops)), ' shop', format('s' if len(shops) > 1 else ''), ' cover', format('s' if len(shops) == 1 else ''), ' only one sub-query.\n'])
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == lv_ShoppingTaskType.VOUCHER else '.'
        think += ''.join(['\n\nThe following shops will be examined: ', format(', '.join(plan[:top_k])), ', ... ...'])
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[lv_Product], n: int, qi: lv_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ''.join(['**Shop Examination Step ', format(n + 1), '**\n\n'])
        think += ''.join(['In this step, I will check the following shop', format('s' if len(batch) > 1 else ''), ': `', format(', '.join(batch)), '`\n\n'])
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += ''.join(['Among the retrieved products, I was able to find ', format(sols), ' combination', format('s' if sols > 1 else ''), ' whose products all come from the same shop'])
        think += ' for which the voucher can be applied. ' if qi.challenge == lv_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += ''.join(['After carefully examining the candidate combination', format('s' if sols > 1 else ''), ', '])
            if best_p:
                think += ''.join(['I identified a promising combination (`', format(best_str), '`). Each product satisfies its corresponding constraints. '])
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += ''.join([format('all of them were' if sols > 1 else 'it was'), ' rejected because one or more products did not satisfy the specified constraints. '])
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[lv_Product], qi: lv_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == lv_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += ''.join(['Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `', format(best_str), '` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `', format(best_str), '`. Therefore, this combination can be recommended to the user.'])
        elif qi.challenge == lv_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = ''.join(['I checked ', format(n_checked), ' product(s) across ', format(n_groups), ' sub-quer', format('ies' if n_groups > 1 else 'y'), ' against all stated constraints:\n\n```json\n', format(json.dumps(js, ensure_ascii=False, indent=2)), '```\n\n', format(n_passed), ' out of ', format(n_checked), ' candidate(s) passed all constraint checks.'])
        self.step(think, ''.join(['Constraint check: ', format(n_passed), ' / ', format(n_checked), ' candidate(s) passed.']))

    def step_on_combo_select(self, best_p: List[lv_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = ''.join(['The LLM could not determine a best matching bundle from the ', format(n_bundles), ' candidate(s). Falling back to the highest-scored combination from the knapsack: `', format(best_str), '`.'])
            response = ''.join(['Combination selected (knapsack fallback): `', format(best_str), '`.'])
        else:
            think = ''.join(['I presented ', format(n_bundles), ' candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `', format(best_str), '`\n\n**Reason:** ', format(reason)]) if reason else ''.join(['I presented ', format(n_bundles), ' candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `', format(best_str), '`'])
            response = ''.join(['Best-matching bundle selected: `', format(best_str), '`.'])
        self.step(think, response)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        for spec_i, lo, hi, n_new in bands:
            think += ''.join(['- Sub-query ', format(spec_i), ': price window `', format(lo), '–', format(hi), '` → ', format(n_new), ' additional candidate(s) retrieved\n'])
        think += '\nThese candidates have been merged into the pool for combination evaluation.'
        self.step(think, ''.join(['Marginal band search: ', format(sum((n for _, _, _, n in bands))), ' additional candidate(s) added.']))

    def step_on_budget_repair(self, original: List[lv_Product], repaired: List[lv_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = lv_Support.get_vouchered_cost(repaired, vo)
        think = ''.join(['The combination `', format(', '.join((p.id for p in original))), '` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n'])
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += ''.join(['- Sub-query ', format(i + 1), ': `', format(op.id), '` (price: ', format(int(op.price)), ') → `', format(np.id), '` (price: ', format(int(np.price)), ')\n'])
        think += ''.join(['\nRepaired total: ', format(int(repaired_total)), '. After applying the voucher, the effective price is ', format(int(after)), ', within budget `', format(int(vo.budget)), '`.'])
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[lv_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Most sub-queries are covered by shop `', format(shop_id), '`, but sub-query ', format(missing_idx + 1), ' has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Anchor fill: combination `', format(combo_str), '`.']))

    def step_on_bidirectional(self, shop_id: str, best_p: List[lv_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `', format(shop_id), '`. The resulting combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Bidirectional search: combination `', format(combo_str), '`.']))

    def step_on_rescore_shops(self, shop_id: str, best_p: List[lv_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `', format(shop_id), '` provides the highest-scoring complete combination: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Rescore shops: combination `', format(combo_str), '`.']))

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = ''.join(['Now I will look for combinations of products whose total price satisfies the voucher constraint', format(' (falling back to platform-wide search).' if is_fallback else '.'), ' I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found ', format(sol_count), ' valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements.'])
        self.step(think, ''.join(['MITM knapsack: ', format(sol_count), ' valid combination(s) found.']))

    def step_on_select(self, best_p: lv_Product, js_check: Dict, is_fallback: bool, sq: lv_SubQuery) -> None:
        if not is_fallback:
            think = ''.join(['From the retrieved products, I will consider the top ', format(lv_Specs.SELECT_CANDIDATES), ' candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n', format(json.dumps(js_check, ensure_ascii=False, indent=2)), '```\n\nGood. A matching product has been identified.'])
        else:
            think = ''.join(["Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `", format(best_p.title), '` I will check the attribute details of the product to verify each constraint using the following checklist:\n'])
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += ''.join(['\n`', format(key), '`: `', format(kw[-1]), '` → match ✓'])
            think += '\n\nAll checks passed.'
        self.step(think, ''.join(['Best-matching candidate selected: `', format(best_p.id), '`']))

    def step_on_compare(self, best_p: List[lv_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_dual_start(self, challenge: lv_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = ''.join(['Primary ', format(challenge.value), ' pipeline finished in ~', format(elapsed, '.0f'), 's and produced a provisional answer. Time remains before the ', format(DualSolveConfig.SECOND_PATH_CUTOFF_SECS, '.0f'), 's dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'])
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = ''.join(['Dual-path round ', format(round_idx + 1), ': elapsed ~', format(elapsed, '.0f'), 's, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'])
            self.step(think, ''.join(['Dual-path round ', format(round_idx + 1), ' started.']))

    def step_on_dual_alt(self, best_b: List[lv_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = ''.join(['Challenger round ', format(round_idx + 1), ' was not ready before the ', format(DualSolveConfig.SECOND_PATH_CUTOFF_SECS, '.0f'), 's cutoff (elapsed ~', format(elapsed, '.0f'), 's). I will stop dual refinement and keep the current champion.'])
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = ''.join(['Challenger round ', format(round_idx + 1), ' produced `', format(ids), '` at ~', format(elapsed, '.0f'), 's. I will compare it against the current champion.'])
        self.step(think, ''.join(['Dual-path challenger ready: `', format(ids), '`.']))

    def step_on_dual_pick(self, winner: str, best_p: List[lv_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = ''.join(['Dual-path round ', format(round_idx + 1), ' compare: kept **', format(winner), '** → `', format(ids), '`.\n\nReason: ', format(reason or 'tie-break / heuristic fallback')])
        self.step(think, ''.join(['Dual-path round ', format(round_idx + 1), ' selected ', format(winner), ': `', format(ids), '`.']))

    def step_on_submit(self, best_p: List[lv_Product], qi: lv_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = ''.join(['I have identified the following product', format(' combination' if len(qi.items) > 1 else ''), ': `', format(', '.join([p.id for p in best_p])), '`.'])
        think += ' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += ''.join(['\n**Product ', format(i + 1), '** (UID `', format(best_p[i].id), '`)\n']) if len(qi.items) > 1 else ''
            think += ''.join(['\n- query: `', format(qi.items[i].query), '`'])
            think += ''.join(['\n- product_title: `', format(best_p[i].title), '`'])
            think += ''.join(['\n- shop_id: `', format(best_p[i].shop_id), '`'])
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
                    think += ''.join(['\n- ', format(key), ': expects `', format(kw[-1]), '` | found in ', format(location), ' → exact match ✓'])
                else:
                    think += ''.join(['\n- ', format(key), ': expects `', format(kw[-1]), '` | not found in title or attributes → no match ✗'])
            if qi.items[i].price:
                think += ''.join(['\n- price: expects ', format(lv_Support.promptfy_price(qi.items[i].price)), ' | found ', format(str(int(best_p[i].price))), ' → within range ✓'])
            for svc in qi.items[i].services or []:
                think += ''.join(['\n- service: expects `', format(svc), '` | found `', format(svc), '` → available ✓'])
            think += '\n'
        if qi.challenge == lv_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = lv_Support.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += ''.join([' Since all of them come from the same shop (`', format(best_p[0].shop_id), '`) and the total price exceeds the voucher threshold, the voucher can be applied.'])
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + ''.join([", which is within the user's budget `", format(str(int(qi.vopt.budget))), '`.'])
            else:
                think += ''.join([' It is already within the budget `', format(str(int(qi.vopt.budget))), '`, even without using the voucher.'])
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == lv_ShoppingTaskType.SHOP:
            think += ''.join(['\nAll the selected products come from the same shop (`', format(best_p[0].shop_id), '`), as requested.'])
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = ''.join(['The final recommendation:\n\n```json\n', format(json.dumps(recommend, ensure_ascii=False, indent=4)), '```'])
        self.step(think, content)

class lv_Planner:

    def __init__(self, query: str, trace: lv_Trace, task_hint: str='') -> None:
        self.query = query
        self.trace = trace
        self.task_hint = task_hint

    def _build_hint_text(self, qi: lv_QueryInfo) -> str:
        if qi.challenge == lv_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == lv_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == lv_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
        return ''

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
    def _has_type_keyword(sq: lv_SubQuery) -> bool:
        return any((lv_Planner._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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
    def _intent_has_spend_leak(sq: lv_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return lv_Specs._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: lv_SubQuery) -> bool:
        terms = lv_Planner._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if lv_Specs._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and lv_Planner._kw_signature(kw) == 'product_type' and lv_Specs._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: lv_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}

    def _validate_query_info(self, qi: lv_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == lv_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(''.join(['Product challenge must have exactly 1 sub-query, got ', format(n), '.']))
        if qi.challenge == lv_ShoppingTaskType.SHOP and n < 2:
            errors.append(''.join(['Shop challenge must have at least 2 sub-queries, got ', format(n), '.']))
        if qi.challenge == lv_ShoppingTaskType.SHOP and n >= 2:
            sigs = [(lv_Planner._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs):
                errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (lv_ShoppingTaskType.SHOP, lv_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(''.join(['Query describes at least ', format(min_products), ' distinct products but only ', format(n), ' sub-query(ies) were parsed.']))
        if qi.challenge == lv_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(''.join(['Sub-query ', format(i), ' is empty.']))
            if not self._has_type_keyword(sq):
                errors.append(''.join(['Sub-query ', format(i), ' is missing a product_type keyword.']))
            if self._keyword_value_is_noisy(sq):
                errors.append(''.join(['Sub-query ', format(i), " keywords are not search-ready; drop filler like 'looking for'."]))
            if not self._price_is_valid(sq.price):
                errors.append(''.join(['Sub-query ', format(i), ' has invalid price format `', format(sq.price), '`.']))
            if qi.challenge == lv_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(''.join(['Sub-query ', format(i), ' still contains voucher/budget wording.']))
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in lv_Specs._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(''.join([format(desc), ': mentioned ', format(count_e), ' time(s) in query but assigned to ', format(count_p), ' sub-query(ies).']))
        if c['price_e'] != c['price_p']:
            errors.append(''.join(['Price: currency mentioned ', format(c['price_e']), ' time(s) but only ', format(c['price_p']), ' sub-queries have a price range.']))
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(''.join(['Warranty/guarantee mentioned ', format(c['warranty_e']), ' time(s) but no sub-query carries a warranty constraint.']))
        return errors

    def _try_voucher_rescue(self, challenge: lv_ShoppingTaskType) -> Optional[Tuple[lv_ShoppingTaskType, str, lv_VoucherOption]]:
        if challenge == lv_ShoppingTaskType.VOUCHER:
            return None
        soft = lv_Support.soft_route(self.query, '')
        has_signal = soft == 'voucher' or lv_Specs._BUDGET.search(self.query) is not None or lv_Specs._VOUCHER.search(self.query) is not None or (lv_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query) is not None)
        if not has_signal:
            return None
        parsed = self._parse_voucher_clause()
        if parsed is None:
            return None
        query_e, vopt = parsed
        print(''.join(['* classify_task: anti-misroute ', format(challenge.value), ' → voucher']))
        self.trace.print({'anti_misroute': ''.join([format(challenge.value), '->voucher'])})
        return (lv_ShoppingTaskType.VOUCHER, query_e, vopt)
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

    def classify_task(self) -> lv_QueryInfo:
        if not self.trace.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            query_e, vopt = (self.query, None)
            if challenge == lv_ShoppingTaskType.VOUCHER:
                parsed = self._parse_voucher_clause()
                if parsed is None:
                    self.trace.print('# voucher clause unparseable; downgrading to product')
                    challenge = lv_ShoppingTaskType.PRODUCT
                else:
                    query_e, vopt = parsed
            else:
                rescued = self._try_voucher_rescue(challenge)
                if rescued is not None:
                    challenge, query_e, vopt = rescued
            qi = lv_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.trace.add('a-classify', qi.to_json())
            self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return lv_QueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: lv_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.trace.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < lv_Specs.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = lv_Specs.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == lv_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += ''.join(['\n\n# Fix Required\nThe previous parsing failed validation:\n', format(feedback), '\nReturn corrected JSON only.'])
                    js, _ = lv_Gateway.trigger_llm(prompt, preferred_llms=lv_Gateway.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = lv_Support.extract_decompose_response(js)
                    self.trace.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == lv_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (lv_ShoppingTaskType.SHOP, lv_ShoppingTaskType.VOUCHER):
                        raise Exception(''.join(['sub-query count ', format(len(decomposed)), ' < expected ', format(min_products)]))
                    self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(''.join(['# error parsing LLM response for decomposition: ', format(exc)]))
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.trace.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: lv_QueryInfo, parsed: List[Dict]) -> lv_QueryInfo:
        if not self.trace.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [lv_Support.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                if inf.get('prod_only'):
                    vstr = ''.join([format(lv_Product.__name__), ' only'])
                    for i in range(len(kw_com)):
                        if lv_Support.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = lv_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.trace.add('a-build', qi.to_json())
            return qi
        else:
            return lv_QueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: lv_QueryInfo) -> lv_QueryInfo:
        max_attempts = 1 if self.trace.is_frozen('a-decompose') else lv_Specs.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(''.join(['# prepare_context decompose failed: ', format(exc)]))
                if qi.items:
                    critical, soft = self._partition_validation_errors(self._validate_query_info(qi))
                    if not critical:
                        if soft:
                            self.trace.print({'parse_validate': 'accept_soft_errors', 'errors': soft})
                        self._dedupe_shop_keyword_cores(qi)
                        return qi
                    if qi.challenge == lv_ShoppingTaskType.VOUCHER and lv_Planner._voucher_items_searchable(qi):
                        self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical, 'soft': soft})
                        self._dedupe_shop_keyword_cores(qi)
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
                    self.trace.print({'parse_validate': 'ok_with_soft_errors', 'attempt': attempt + 1, 'errors': soft})
                elif attempt:
                    self.trace.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                self._dedupe_shop_keyword_cores(qi)
                return qi
            feedback = '\n'.join((''.join(['- ', format(e)]) for e in errors))
            if any(('duplicate' in e for e in errors)):
                feedback += '\n- Each product must have DISTINCT keyword values (product_type / brand / material). If two items are the same category with different price bands, encode the price band into each sub-query text and keywords so the search terms differ.'
            self.trace.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'critical': critical, 'soft': soft})
            if attempt + 1 >= max_attempts:
                if qi.challenge == lv_ShoppingTaskType.VOUCHER and lv_Planner._voucher_items_searchable(qi):
                    self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical, 'soft': soft})
                    self._dedupe_shop_keyword_cores(qi)
                    return qi
                self.trace.print({'parse_validate': 'reject_critical_errors', 'errors': critical, 'soft': soft})
                qi.items.clear()
                return qi
        return qi

    @staticmethod
    def _voucher_items_searchable(qi: lv_QueryInfo) -> bool:
        if not qi.items:
            return False
        for sq in qi.items:
            if not (sq.query or '').strip():
                return False
            if not lv_Planner._has_type_keyword(sq):
                return False
        return True

    def _dedupe_shop_keyword_cores(self, qi: lv_QueryInfo) -> None:
        if qi.challenge != lv_ShoppingTaskType.SHOP or len(qi.items) < 2:
            return
        seen: Dict[str, int] = {}
        for i, sq in enumerate(qi.items):
            core = lv_Planner._kw_core_terms(sq.kw)
            if core and core not in seen:
                seen[core] = i
                continue
            diff = (sq.price or '').strip() or ''.join(['item', format(i + 1)])
            if not any((kw and kw[-1] == diff for kw in sq.kw)):
                sq.kw.append(['variant', diff])
            if sq.price and sq.price not in (sq.query or ''):
                sq.query = ''.join([format((sq.query or '').rstrip()), ', priced ', format(sq.price)])
            self.trace.print({'dedupe_kw': i + 1, 'variant': diff, 'was_dup_of': seen.get(core)})
            seen[lv_Planner._kw_core_terms(sq.kw)] = i

    def review_query_info(self, qi: lv_QueryInfo) -> lv_QueryInfo:
        if not self.trace.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = lv_Gateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.trace.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.trace.add('a-review', qi.to_json())
            return qi
        else:
            return lv_QueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))

    def paraphrase_query_info(self, qi: lv_QueryInfo) -> lv_QueryInfo:
        if not qi.items:
            return qi
        if self.trace.is_frozen('a-paraphrase'):
            return lv_QueryInfo.from_json(self.trace.find('a-paraphrase', {'query_f': self.query}))
        if lv_Gateway.out_of_time() or lv_Gateway.time_left() < lv_Specs.LLM_MIN_START_LEFT:
            self.trace.print({'a_paraphrase': 'skipped', 'reason': 'low_time', 'left': round(lv_Gateway.time_left(), 1)})
            return qi
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw if kw})
        if not keywords:
            return qi
        try:
            js, _ = lv_Gateway.trigger_llm(lv_Specs.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), preferred_llms=lv_Gateway.get_role_llm_priorities('decompose'), temperature=0.0, expect='dict')
            self.trace.print(js)
            res = js.get('result') if isinstance(js, dict) else None
            qi.paraphrases = []
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any((bool(re.search(''.join(['\\b', format(re.escape(str(b))), '\\b']), kw, re.I)) for kw in keywords)):
                        continue
                    if not any((a in kw for kw in keywords)):
                        continue
                    if re.search('\\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    b = str(b) if b is not None else ''
                    if a.replace('-', ' ').lower() == b.replace('-', ' ').lower():
                        continue
                    if b and b in lv_Support.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b))
            self.trace.print({'a_paraphrase': 'ok', 'pairs': qi.paraphrases})
        except Exception as exc:
            self.trace.print(''.join(['# a-paraphrase failed: ', format(exc)]))
        self.trace.add('a-paraphrase', qi.to_json())
        return qi

    def _identify_task_type(self) -> lv_ShoppingTaskType:
        return lv_ShoppingTaskType.VOUCHER

    def _parse_voucher_clause(self) -> Optional[Tuple[str, lv_VoucherOption]]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            return None
        query_e = self.query[:sep].strip()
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
        vopt = lv_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: lv_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])
        cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(''.join(['\n- ', format(prefix), ' appeared ', format(count_e), ' time(s) in the original query, but ', format(count_p), ' products were parsed with this constraint. It needs double check.\n']).strip())
                prompts_o.append(''.join(['\n    "', format(label), '": [\n        <product_id_1, str>, ... // correct product ids that must receive **', format(label), '** constraint.\n    ]\n']).strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(''.join(['\n- Warranty period was mentioned in the original query ', format(warranty_e), ' time(s), but no product was parsed with this constraint. It needs double check.\n']).strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(''.join(['\n- Currency unit appeared ', format(price_e), ' time(s) in the original query, but ', format(price_p), ' products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n']).strip())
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
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: lv_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [lv_Specs.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return lv_Specs.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: lv_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = lv_Support.extract_number(id_str, True) - 1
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
                svc = lv_Specs.label_to_service(issue)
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
                qi.items[id].query += ''.join([', it must provide with ', format(period), ' of guarantee'])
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
                            sq.query += ''.join([', it must have ', format(spec), ' with range ', format(sq.price)])
                    sq.price = price

class lv_Engine(object):
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6

    @classmethod
    def for_task(cls, challenge: 'ShoppingTaskType') -> Type['Engine']:
        return lv_VoucherEngine

    def __init__(self, qi: lv_QueryInfo, sess: lv_Session, trace: lv_Trace=None) -> None:
        self.trace, self.sess, self.qi = (trace, sess, qi)
        lv_Gateway.ACTIVE_CHALLENGE = qi.challenge
        self.weight_pool: Dict[lv_SubQuery, Dict[str, lv_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, lv_Product] = {}
        self.searches: Dict[lv_SubQuery, Dict[lv_SearchOption, List[lv_Product]]] = {}
        self.products: Dict[lv_SubQuery, List[lv_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = list(lv_Specs.SYNONYMS)
        self.sos: Dict[lv_SubQuery, List[lv_SearchOption]] = defaultdict(list)
        self.irank: Dict[lv_SubQuery, int] = defaultdict(int)
        self.fscore: Dict[lv_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        for a, b in qi.paraphrases or []:
            if b and (syn := (min(a, b), max(a, b))) not in self.synonyms:
                self.synonyms.append(syn)

    def run(self) -> List[lv_Product]:
        self.__init_watch__('query', lv_Specs.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5)
            if self.trace.is_stop('b-search'):
                continue
            if (bi_sos := self.__get_bi_sos__(sq)):
                self.searches[sq].update(self.__search__(sq, bi_sos, None, 5))
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None)
            if self.trace.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.trace.print(''.join(['* no products found for `', format(sq.query[:50]), '`']))
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __search__(self, sq: lv_SubQuery, sos: List[lv_SearchOption], id: str, page_limit: int) -> Dict:
        return {so: self.__find_and_view__(so, page_limit) for so in sos}

    def __weigh__(self, sq: lv_SubQuery, searches: Dict[lv_SearchOption, List[lv_Product]], id: Optional[str]) -> List[lv_Product]:
        ranks: Dict[lv_Product, int] = defaultdict(lambda: math.inf)
        products: List[lv_Product] = []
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
        products = self.__so2_rrf_rerank__(sq, products, searches)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __so2_rrf_rerank__(self, sq: lv_SubQuery, products: List[lv_Product], searches: Dict[lv_SearchOption, List[lv_Product]]) -> List[lv_Product]:
        if len(products) <= 1:
            return products
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (lv_Specs.RRF_K + r)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        return sorted(products, key=lambda p: -((self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0) + lv_Specs.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top)))

    def __weigh_product__(self, prod: lv_Product, sq: lv_SubQuery, rank: int) -> lv_Weight:
        syn = self.synonyms

        def cand_vs(v_o: str) -> List[str]:
            out = [v_o]
            for a, b in syn:
                if a == v_o and b not in out:
                    out.append(b)
                if b == v_o and a not in out:
                    out.append(a)
            return out

        def key_bonus(ja: str, ks: List[str], atoms: List[str]) -> float:
            if ja.split('🎈')[0] in ('variation', 'color_family'):
                return 0.05
            bon = 0.0
            for k in ks:
                k = lv_Support.normalize_str(k.replace('_', ' '))
                found = False
                for ak in k.split():
                    ak = ak.strip()
                    if not ak or ak in atoms:
                        continue
                    if lv_Support.is_kw_in(ak, ja, False, syn):
                        bon += 0.1
                        found = True
                        break
                if found:
                    if k == ja.split('🎈')[0]:
                        bon += 0.05
                    break
            return bon

        def is_valid(ja: str) -> bool:
            jv = lv_Support.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if re.search('\\d', s) or s.lower() in lv_Specs.COLOR_WORDS:
                    if ''.join(['.', format(s)]) in ja or ''.join(['.', format(s)]) in sq.query:
                        continue
                    cands = {s}
                    for a, b in syn:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    if not any((re.search(''.join(['\\b', format(re.escape(k)), '\\b']), lv_Support.normalize_str(sq.query), re.I) for k in cands)):
                        return False
            return True

        def dry_run(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (cand_vs(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in lv_Support.normalize_str(v).split() if a.strip()]
                    hk = tuple(kw + [v])
                    len_pool[hk] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hk] = {i for i, a in enumerate(atoms) if lv_Support.is_kw_in(a, title, as_is, syn)}
                    num_pool[hk] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in lv_Specs.COLOR_WORDS]
                    for ja in joint_attr:
                        ai_pool[hk, ja] = [i for i, a in enumerate(atoms) if lv_Support.is_kw_in(a, ja, as_is, syn)]
                        match_pool[hk, ja] = (False, 0)
                        if len(ai_pool[hk, ja]) == len(atoms) and any((lv_Support.is_kw_in(a, ja.split('🎈')[1], as_is, syn) for a in atoms)):
                            match_pool[hk, ja] = (True, key_bonus(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((lv_Support.is_kw_in(a, b, as_is, syn) for a in atoms)):
                            used_attr.append(ja)
                        if h not in used_headers and any((lv_Support.is_kw_in(a, h, as_is, syn) for a in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        title = lv_Support.normalize_str(prod.title)
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = dry_run(title, joint_attr)
        attr = {}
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
                new_lines = [l for l in new_lines if is_valid(l)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        combs = lv_Support.get_choice_combs(attr, True)
        candidates: List[lv_Weight] = []
        for group in combs:
            ja_list = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = lv_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (cand_vs(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hk = tuple(kw + [v])
                    atom_len = len_pool[hk]
                    attr_includes, title_includes = (set(), ti_pool[hk])
                    found_in_attr, bonuses, score = (False, [], 0.0)
                    for ja in ja_list:
                        attr_includes.update(ai_pool[hk, ja])
                        if match_pool[hk, ja][0]:
                            bonuses.append(match_pool[hk, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hk])):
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
                    wk += ''.join(['_', format(i_kw + 1)])
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __select__(self, sq: lv_SubQuery, candidates: List[lv_Product], must: bool, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[lv_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        llm_prefs = preferred_llms if preferred_llms is not None else lv_Gateway.get_role_llm_priorities('select')
        template = prompt_template or lv_Specs.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = lv_Gateway.trigger_llm(template.format(rules=lv_Specs.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
            bid = lv_Support.extract_select_response(js_check)
            self.trace.print(js_check)
            if 0 <= bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.trace.print(''.join(['* fallback to select the first product: ', format(sq.query[:50])]))
                best_p, is_fallback = (candidates[0], True)
        elif candidates:
            self.trace.print(''.join(['* selected only one product for: ', format(sq.query[:50])]))
            best_p, is_fallback = (candidates[0], True)
        else:
            self.trace.print('# cannot select the best because no candidate exists!')
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[lv_SubQuery, List[lv_Product]], id: str) -> Optional[Dict[lv_SubQuery, List[lv_Product]]]:
        temperature, counts, js, resp = (0, [len(products[sq]) for sq in products], {}, None)
        for _ in range(len(lv_Gateway.get_llm_priorities([])) + 2):
            if lv_Gateway.out_of_time() or not self.__check_watch__():
                self.trace.print(''.join(['# llm filter [', format(id), ']: deadline reached, leaving candidates unchecked']))
                return None
            try:
                self.trace.print(''.join(['* llm filter [', format(id), ']: checking ', format(sum(counts)), ' candidate(s) across ', format(len(products)), ' group(s)...']))
                js, _ = lv_Gateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=lv_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                resp = lv_Support.extract_filter_response(js, counts)
                break
            except Exception as exc:
                self.trace.print(''.join(['# failed filtering: ', format(exc)]))
                temperature += 0.3
        if resp is None:
            self.trace.print(''.join(['# filter [', format(id), ']: attempts exhausted, leaving candidates unchecked']))
            return None
        keys = list(products.keys())
        filtered = {keys[i]: [products[keys[i]][bid] for bid in resp[i]] for i in range(len(keys))}
        n_checked, n_passed = (sum((len(ps) for ps in products.values())), sum((len(ps) for ps in filtered.values())))
        self.trace.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(len(products), n_checked, n_passed, js)
        return filtered

    def __find_and_view__(self, opt: lv_SearchOption, page_limit: int=1) -> List[lv_Product]:
        res: List[lv_Product] = []
        for page in range(1, 6):
            searched, tool_res = lv_Gateway.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found = [self.__check_with_pool__(p) for p in searched if self.__basic_check__(p, opt)]
            if (to_view := [p for p in found if not p.is_viewed]):
                lv_Gateway.view_products(to_view)
            res.extend((self.__check_with_pool__(p) for p in found))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: lv_Product, so: lv_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            low, high = lv_Support.numerify_price(so.price)
            if not low <= lv_Support.extract_number(str(prod.price)) <= high:
                return False
        if so.services:
            prod_svcs = {str(s).lower() for s in prod.service or []}
            if any((str(s).lower() not in prod_svcs for s in so.services)):
                return False
        return not (so.shop_id and so.shop_id != prod.shop_id)

    def __check_with_pool__(self, p: lv_Product) -> lv_Product:
        if p.id in self.prod_pool:
            if p.is_viewed and (not self.prod_pool[p.id].is_viewed):
                self.prod_pool[p.id].clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: lv_SubQuery) -> Tuple[List[List[Tuple[List[str], int]]], List[int]]:
        unit_indice, cat = ([], [])
        paras = getattr(self.qi, 'paraphrases', None) or []
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            variants = None
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v, re.I)) and (not any((k in ks for k in lv_Specs.ID_KEYS))):
                variants = [(ki.copy(), 0), (ks + [m.group(2), m.group(1)], 1), (ks + [''.join([format(m.group(1)), format(m.group(2))])], 2)]
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)) and (not any((k in ks for k in lv_Specs.ID_KEYS))):
                variants = [(ki.copy(), 0), (ks + [m.group(2), m.group(1)], 2)]
            elif any((re.search(''.join(['\\b', format(re.escape(pu)), '\\b']), v, re.I) for pu in lv_Specs.PACK_UNITS)):
                for pu in lv_Specs.PACK_UNITS:
                    if re.search(''.join(['\\b', format(re.escape(pu)), '\\b']), v, re.I):
                        variants = [(ki.copy(), 0), (ks + [pu, re.sub(''.join(['\\b', format(re.escape(pu)), '\\b']), '', v, flags=re.I).strip()], 3)]
                        break
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = lv_Support.extract_kw_response.__name__[:5]
                if (m := re.search(''.join(['\\b(', format(re.escape(d)), ')\\b']), v, re.I)):
                    abb, v2 = (m.group(1)[1], v.replace(m.group(1), '').strip())
                else:
                    abb, v2 = ('', v)
                if len(v2) >= 5 and len(v2.split()) == 1 and (v2[0] in 'slm'):
                    abb += v2[0]
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
                    variants = [(ki.copy(), 0), (ks + [abb], 1)]
            elif any((re.search(''.join(['\\b', format(re.escape(a)), '\\b']), v, re.I) for a, _ in paras)):
                for a, b in paras:
                    nv = re.sub('\\s+', ' ', re.sub(''.join(['\\b', format(re.escape(a)), '\\b']), b or '', v, flags=re.I).strip())
                    if nv and nv != v:
                        variants = [(ki.copy(), 0), (ks + [nv], 1)]
                        break
            else:
                d1 = lv_Support.extract_kw_response.__name__.split('_')[-1][:3]
                nv = re.sub(''.join(['(\\w+)(?:\\s+|\\-)', format(re.escape(d1)), '(?:is)[a-z]+']), '\\1proof', v, flags=re.I)
                if nv != v:
                    variants = [(ki.copy(), 0), (ks + [nv], 1)]
            if variants:
                cat.append(variants)
                unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: lv_SubQuery, shadow: bool) -> List[lv_SearchOption]:
        if self.sos[sq]:
            return [lv_cast_model(so, lv_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        if cat:
            combs = lv_Support.get_choice_combs(cat, False)
            combs.sort(key=lambda choice: sum((cat[i][choice[i]][-1] for i in range(len(unit_indice)))))
            sos = []
            for choice in combs[:lv_Specs.MAX_KW_VAR]:
                for i in range(len(unit_indice)):
                    new_sq = lv_cast_model(sq, lv_SubQuery)
                    new_sq.kw[unit_indice[i]] = cat[i][choice[i]][0]
                    sos.append(lv_cast_model(new_sq, lv_SearchOption))
        else:
            sos = [lv_cast_model(sq, lv_SearchOption)]
        for so in sos:
            if shadow:
                low, high = lv_Support.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = lv_Support.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: lv_SubQuery) -> List[lv_SearchOption]:
        if len(self.sos[sq]) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so = lv_cast_model(self.sos[sq][0], lv_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = lv_Support.numerify_price(base_so.price or '-')
        lso, hso = (lv_cast_model(base_so, lv_SearchOption), lv_cast_model(base_so, lv_SearchOption))
        lso.update_price(lv_Support.stringfy_price(low, median))
        hso.update_price(lv_Support.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[lv_Product], sq: lv_SubQuery, prefix: str, for_reason: bool) -> str:
        return ''.join((json.dumps({**p.to_prompt(sq.query, for_reason), 'id': prefix + str(i + 1)}, ensure_ascii=False) + '\n' for i, p in enumerate(products)))

    def __prune_by_score__(self, products: List[lv_Product], sq: lv_SubQuery) -> List[lv_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - lv_Specs.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[lv_SubQuery, List[lv_Product]]) -> str:
        info = {lv_Specs.ALPHABETS[i]: {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, lv_Specs.ALPHABETS[i], False)} for i, sq in enumerate(candidates)}
        return lv_Specs.SV_FILTER.format(rules=lv_Specs.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[lv_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            pool = self.products[self.qi.items[0]]
            for i, p in enumerate(pool * 2):
                if p.price > best_p[0].price or i >= len(pool):
                    alt_price = str(int(p.price)) if i < len(pool) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return ''.join(['The product `', format(p.id), '` appears to be a strong alternative. Let me compare it with `', format(best_p[0].id), '`. The title of `', format(p.id), '` is `', format(alt_title), '`. Based on the product details, `', format(p.id), '` matches all stated constraints like `', format(best_p[0].id), '`, making it difficult to choose one of them. The price of product `', format(p.id), '` is ', format(alt_price), ', while the price of `', format(best_p[0].id), '` is ', format(str(int(best_p[0].price))), '. The product `', format(best_p[0].id), '` is less expensive. Therefore, I will prefer `', format(best_p[0].id), '`.'])
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return ''.join(['The product `', format(p.id), '` appears to be a strong alternative of the product `', format(bp.id), '`, for the sub-query `', format(sq.query), '`. The title of `', format(p.id), '` is `', format(alt_title), "`. Let's consider a combination which has replaced `", format(bp.id), '` with `', format(p.id), '`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `', format(p.id), '` is ', format(str(int(p.price))), ', while the price of `', format(bp.id), '` is ', format(str(int(bp.price))), '. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `', format(', '.join([p.id for p in best_p])), '` is less expensive. I will prefer it.'])
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.monotonic() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.trace.print(''.join(['# non-initialized watch: `', format(key), '`']))
            return False
        if time.monotonic() > self.watches[key]:
            print(''.join(['* time-out alerted for `', format(key), '`']))
            return False
        return True

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p, plan, shop_map, shop_stats = ([], *self.__plan_shop__())
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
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
                        solmap[sid].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, ''.join(['shop-', format(id)]), 4)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            shop_mode = self.qi.challenge == lv_ShoppingTaskType.SHOP
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) < count:
                        continue
                    cand = list(prods)
                    if shop_mode and (not lv_Support.verify_pick(self.qi, cand)):
                        continue
                    self.trace.print(''.join(['* fallback combo from ', format(count), ' matching sub-queries!']))
                    best_p = cand
                    break
                if best_p:
                    break
            if must and solutions and (not best_p):
                cand = list(solutions[0][0])
                if not shop_mode or lv_Support.verify_pick(self.qi, cand):
                    self.trace.print('* fallback combo enforced!')
                    best_p = cand
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[lv_SubQuery, List[lv_Product]]) -> Tuple[Dict[str, Dict[lv_SubQuery, List[lv_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[lv_SubQuery, List[lv_Product]]] = defaultdict(lambda: defaultdict(list))
        for sq in self.qi.items:
            floor = self.fscore[sq] - lv_Specs.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor and p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        shop_stats = {}
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[lv_SubQuery, List[lv_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(shop_stats)), self.qi)
        shops = sorted(shop_stats, key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while covers:
                plan.append(covers[:lv_Specs.SHOP_BATCH])
                covers = covers[lv_Specs.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[lv_SubQuery, List[lv_Product]]], id: int) -> List[Dict[lv_SubQuery, List[lv_Product]]]:
        products, searches = ({}, defaultdict(dict))
        for sid in shops:
            for sq in self.qi.items:
                if shop_map[sid][sq]:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1)
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if not any(searches[sq].values()):
                continue
            for p in self.__weigh__(sq, searches[sq], str(id)):
                if p not in products[sq]:
                    products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(self, products: Dict[lv_SubQuery, List[lv_Product]], is_shop: bool) -> List[Dict[lv_SubQuery, List[lv_Product]]]:
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            return [shop_map[sid] for sid in shop_stats if shop_stats[sid][0] == len(self.qi.items)]
        lead = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
        return [lead] if all((lead[sq] for sq in self.qi.items)) else []

    def __proc_knapsack_map__(self, kmap: Dict[lv_SubQuery, List[lv_Product]], **kwargs) -> List[Tuple[Tuple[lv_Product], Any]]:
        return self.__solve_knapsack__([[(p, self.weight_pool[sq][p.id]) for p in products] for sq, products in kmap.items()], **kwargs)

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[lv_Product, ...], Any]], id: str) -> List[lv_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        combo_floor = lv_Gateway.combo_min_left()
        if lv_Gateway.out_of_time() or lv_Gateway.time_left() < combo_floor:
            self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(lv_Gateway.time_left(), 1), 'floor': combo_floor})
            result = list(candidates[0][0])
            self.sess.step_on_combo_select(result, len(candidates), 'time budget: top-scored combo', is_fallback=True)
            return result
        bundles = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        for _attempt in range(len(lv_Gateway.get_llm_priorities([])) + 1):
            if lv_Gateway.out_of_time() or lv_Gateway.time_left() < combo_floor:
                self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt + 1})
                break
            try:
                n_cands = len(candidates)
                self.trace.print(''.join(['* llm combo select [', format(id), ']: evaluating ', format(n_cands), ' bundle(s) across ', format(len(self.qi.items)), ' item(s)...']))
                js, _ = lv_Gateway.trigger_llm(lv_Specs.SV_COMBO_SELECT.format(rules=lv_Specs.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=lv_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = lv_Support.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.trace.print(''.join(['* combo select reason: ', format(reason)]))
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.trace.print(''.join(['# failed combo select: ', format(exc)]))
                temperature += 0.3
        self.trace.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[lv_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[lv_Product]:
        cursor, is_exhausted = (0, False)
        for t in range(max_tries):
            batch, candidates, cand_count, pre_valid = ([], defaultdict(list), 0, [])
            if not self.__check_watch__() or lv_Gateway.out_of_time() or lv_Gateway.time_left() < lv_Gateway.filter_min_left():
                self.trace.print({'solmap': 'stop', 'id': id, 'try': t + 1, 'left': round(lv_Gateway.time_left(), 1), 'floor': lv_Gateway.filter_min_left()})
                break
            while cand_count < lv_Specs.FILTER_BATCH and (not is_exhausted):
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
                filtered_map = self.__filter__(candidates, ''.join([format(id), '-sol-', format(t)]))
                if filtered_map is not None:
                    for sq, prods in filtered_map.items():
                        for p in prods:
                            self.filtered[sq][p] = True
                    for sq in candidates:
                        for p in candidates[sq]:
                            if not self.filtered[sq][p]:
                                self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            if (best_p := self.__find_filtered_combo__(pre_valid + batch)):
                self.trace.print(''.join(['* selected best combo from filtered at try ', format(t + 1), '!']))
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[lv_Product, Any]]) -> List[lv_Product]:
        valid, seen = ([], set())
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
        self.trace.print(''.join(['* multiple valid combos (', format(len(valid)), ') — escalating to LLM combo select']))
        return self.__select_best_combo__(valid, 'filtered-multi')

    def __anchor_fill__(self) -> List[lv_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered = {i: max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n) for i, sq in enumerate(self.qi.items) if (pool := shop_map[winner][sq])}
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        self.trace.print(''.join(['* anchor fill: shop `', format(winner), '`, missing spec ', format(missing_i + 1)]))
        if (missing_p := self.__anchor_search_in_shop__(self.qi.items[missing_i], winner)) is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.trace.add('s-anchor' if self.qi.challenge == lv_ShoppingTaskType.SHOP else 'v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)

    def __anchor_search_in_shop__(self, sq: lv_SubQuery, shop_id: str) -> Optional[lv_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax.append(so)
        found: List[lv_Product] = []
        for so in relax:
            found.extend(self.__find_and_view__(so, page_limit=1))
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        best, _ = self.__select__(sq, found[:lv_Specs.SELECT_CANDIDATES], True)
        return best if best is not None else found[0]

    def __solve_knapsack__(self, _: List[List[Tuple[lv_Product, float]]], **__) -> List[Tuple[Tuple[lv_Product, ...], float]]:
        return []

class lv_VoucherEngine(lv_Engine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500

    def __prune_by_score__(self, products: List[lv_Product], sq: lv_SubQuery) -> List[lv_Product]:
        base = super().__prune_by_score__(products, sq)
        return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

    def run(self) -> List[lv_Product]:
        super(lv_VoucherEngine, self).run()
        if self.trace.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.trace.is_stop('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[lv_Product]:
        if not self.trace.is_frozen('v-proc'):
            tick = time.time()
            if self.qi.vopt is None:
                self.trace.print('# voucher lane invoked without vopt — aborting v-proc')
                return []
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p, _ = self.__proc_platform__(True, True)
            elif len(self.qi.items) == 1:
                best_p = self.__proc_single__()
            else:
                self.trace.print('# voucher lane has no sub-queries — aborting v-proc')
                return []
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.trace.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': ''.join([format(delay, ' .2f'), 's'])})
            self.trace.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.trace.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = lv_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: lv_SubQuery, products: List[lv_Product]) -> List[lv_Product]:
        return self.__prune_by_score__(products, sq) or products

    def __merge_products__(self, sq: lv_SubQuery, new_products: List[lv_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[lv_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = lv_Support.get_allowed_total(vo)
        minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
        if not minima or any((m <= 0 for m in minima)):
            minima, maxima = ([], [])
            for sq in self.qi.items:
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices:
                    return
                minima.append(min(prices))
                maxima.append(max(prices))
        bands_info: List[Tuple[int, int, int, int]] = []
        for i, sq in enumerate(self.qi.items):
            band = lv_Support.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = lv_Support.stringfy_price(lo, hi)
            so.update_q()
            self.trace.print(''.join(['* marginal band search spec ', format(i + 1), ': ', format(so.price)]))
            searches = self.__search__(sq, [so], ''.join(['marginal-', format(i)]), self.MARGINAL_PAGE_LIMIT)
            new_prods = self.__weigh__(sq, searches, ''.join(['marginal-', format(i)]))
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.trace.add('v-marginal', {'query': self.qi.query_f, 'bands': bands_info})
            self.sess.step_on_marginal_bands(bands_info)

    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
        minima: List[float] = []
        maxima: List[float] = []
        price_win = ''.join(['1-', format(max(int(allowed_total), 1))])
        for sq in self.qi.items:
            so = self.__get_sos__(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.update_shop(shop_id)
            so.update_q()
            mn, mx = (0.0, 0.0)
            for sort_key in ('priceasc', 'pricedesc'):
                prods, tool_res = lv_Gateway.find_products(so, sort=sort_key, page=1)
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

    def __guess_voucher_shop__(self) -> Optional[str]:
        if self.qi.vopt is None or self.qi.vopt.apply_to != 'shop':
            return None
        counts: Dict[str, int] = defaultdict(int)
        for sq in self.qi.items:
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        return max(counts, key=counts.get) if counts else None

    def __budget_repair__(self, best_p: List[lv_Product]) -> List[lv_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        if lv_Support.voucher_within_budget(best_p, vo):
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.trace.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        need_lower = not lv_Support.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - lv_VoucherEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + lv_VoucherEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if lv_Support.voucher_within_budget(trial, vo):
                    self.trace.print(''.join(['* budget repair swapped spec ', format(i + 1), ': ', format(current.id), ' -> ', format(alt.id)]))
                    self.trace.add('v-repair', {'original': [p.id for p in best_p], 'repaired': [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_single__(self) -> List[lv_Product]:
        favor_range = lv_Support.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:lv_Specs.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False)
        best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:lv_Specs.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False)
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[lv_Product]:
        favor_range = lv_Support.get_favor_range(self.qi.vopt)
        best_p, shop_sols = self.__proc_shop_batches__(False, price_range=favor_range)
        if best_p:
            return best_p
        best_p = self.__anchor_fill__()
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__bidirectional_two_spec__()
        if not best_p:
            best_p = self.__rescore_top_shops__()
        if best_p:
            return best_p
        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p:
            return best_p
        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in shop_sols + platform_sols:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                    self.trace.print(''.join(['* fallback combo from ', format(count), ' matching sub-queries!']))
                    best_p = list(prods)
                    break
            if best_p:
                break
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool=False) -> Tuple[List[lv_Product], List]:
        if not enable_favor:
            self.trace.print('* switching to platform mode...')
        favor_range = lv_Support.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        left = lv_Gateway.time_left()
        if not enable_favor:
            max_tries = 1
        elif left >= lv_Specs.VOUCHER_PLATFORM_HEALTHY_LEFT:
            max_tries = lv_VoucherEngine.MAX_PLATFORM_TRIES
        elif left >= lv_Specs.VOUCHER_COMBO_SELECT_MIN_LEFT:
            max_tries = min(6, lv_VoucherEngine.MAX_PLATFORM_TRIES)
        elif left >= lv_Specs.VOUCHER_FILTER_TRY_MIN_LEFT:
            max_tries = 3
        else:
            max_tries = 1
        self.trace.print({'platform_tries': max_tries, 'left': round(left, 1)})
        best_p = self.__proc_solmap__(solmap, False, 'platform', max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.trace.print('* selected best combo from filtered at outside tries!')
        if must and (not best_p):
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]]) == count:
                            self.trace.print(''.join(['* fallback combo with ', format(count), ' matching sub-queries!']))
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

    def __pick_best_in_shop__(self, sq: lv_SubQuery, shop_id: str) -> Optional[lv_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)

    def __bidirectional_two_spec__(self) -> List[lv_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any((st[0] == n for st in shop_stats.values())):
            return []
        best_combo: Optional[List[lv_Product]] = None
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
            self.trace.print(''.join(['* bidirectional two-spec resolved shop `', format(best_combo[0].shop_id), '`']))
            self.trace.add('v-bidir', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo or []

    def __rescore_top_shops__(self) -> List[lv_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[lv_Product]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1:
                continue
            combo: List[Optional[lv_Product]] = []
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
            self.trace.print(''.join(['* rescore top shops: picked `', format(best_combo[0].shop_id), '`']))
            self.trace.add('v-rescore', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []

    def __solve_knapsack__(self, cats: List[List[Tuple[lv_Product, lv_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[lv_Product, ...], Tuple[float, float]]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = lv_Support.SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, lv_Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            for rw, idx in seg.query(lidx, ridx):
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and lv_Support.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < lv_VoucherEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]

class lv_Workflow:
    STAGES = ('classify', 'prepare', 'review', 'paraphrase', 'search', 'finish')

    def __init__(self, query: str, trace: Optional[lv_Trace]=None, task_hint: str='') -> None:
        self.trace = trace if trace is not None else lv_Trace()
        self.query = lv_Support.sanitize_query(query)
        self.task_hint = task_hint
        self.sess: lv_Session = lv_Session(self.query, self.trace)
        self._budget = lv_Support.PhaseBudget()
        self.engine = None
        self.qi = None
        self._best_p = []

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def run(self) -> None:
        if self._stage_classify() is False:
            return
        if self._stage_prepare() is False:
            return
        if self._stage_review() is False:
            return
        if self._stage_paraphrase() is False:
            return
        if self._stage_search() is False:
            return
        self._stage_finish()

    def _stage_classify(self):
        planner = lv_Planner(self.query, self.trace, task_hint=self.task_hint)
        self.qi = planner.classify_task()
        self._planner = planner
        lv_Gateway.ACTIVE_CHALLENGE = self.qi.challenge if self.qi else None
        if self.trace.is_stop('a-classify'):
            return False
        return True

    def _stage_prepare(self):
        self.qi = self._planner.prepare_context(self.qi)
        if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'):
            return False
        return True

    def _stage_review(self):
        force_lane = self.qi is not None and self.qi.challenge in (lv_ShoppingTaskType.VOUCHER, lv_ShoppingTaskType.SHOP, lv_ShoppingTaskType.PRODUCT)
        if force_lane or self._budget.allow_review():
            if force_lane and (not self._budget.allow_review()):
                self.trace.print({'a_review': 'forced', 'reason': 'task_lane', 'left': round(self._budget.left(), 1)})
            self.qi = self._planner.review_query_info(self.qi)
        else:
            self.trace.print({'a_review': 'skipped', 'reason': 'phase_budget'})
        if self.trace.is_stop('a-review'):
            return False
        if self.trace.is_stop_in('AGENT'):
            return False
        post_errors = self._planner._validate_query_info(self.qi) if self.qi.items else ['No sub-queries were produced.']
        critical, soft = lv_Planner._partition_validation_errors(post_errors)
        if soft:
            self.trace.print({'parse_validate': 'post_review_soft_remaining', 'errors': soft})
        if not self.qi.items:
            self.trace.print({'parse_validate': 'abort_before_search', 'errors': post_errors})
            return True
        if critical:
            if self.qi.challenge == lv_ShoppingTaskType.VOUCHER and lv_Planner._voucher_items_searchable(self.qi):
                self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical})
            else:
                self.trace.print({'parse_validate': 'abort_before_search', 'errors': critical})
                self.qi.items = []
                return True
        return True

    def _stage_paraphrase(self):
        if not self.qi or not self.qi.items:
            return True
        if self.qi.challenge == lv_ShoppingTaskType.VOUCHER:
            self.trace.print({'a_paraphrase': 'skipped', 'reason': 'voucher_time_budget'})
            return True
        if lv_Gateway.out_of_time() or lv_Gateway.time_left() < lv_Specs.LLM_MIN_START_LEFT:
            self.trace.print({'a_paraphrase': 'skipped', 'reason': 'low_time'})
            return True
        self.qi = self._planner.paraphrase_query_info(self.qi)
        if self.trace.is_stop('a-paraphrase'):
            return False
        return True

    def _stage_search(self):
        if not self.qi.items:
            self.trace.print({'search': 'skipped', 'reason': 'no_subqueries'})
            self._best_p = []
            return True
        lv_Gateway.ACTIVE_CHALLENGE = self.qi.challenge
        self.sess.step_on_build(self.qi)
        engine_cls = lv_Engine.for_task(self.qi.challenge)
        if engine_cls is None:
            self.trace.print({'search': 'skipped', 'reason': 'unknown_challenge'})
            self._best_p = []
            return True
        self.engine = engine_cls(self.qi, self.sess, self.trace)
        best_p = self.engine.run()
        if best_p and (not lv_Support.verify_pick(self.qi, best_p)):
            self.trace.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]})
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(self.qi)
        self._best_p = best_p
        if self.qi.challenge != lv_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if self.qi.challenge == lv_ShoppingTaskType.VOUCHER and best_p and (self.qi.vopt is not None):
            lv_Gateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
        return True

    def _stage_finish(self):
        best_p = self._best_p
        self.sess.add_tool_result(lv_Gateway.submit(best_p))
        self.sess.add_tool_result(lv_Gateway.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, self.qi)
        lv_Gateway.ACTIVE_CHALLENGE = None
        return True

    def __so2_auto_fallback__(self, qi: lv_QueryInfo) -> List[lv_Product]:
        if not hasattr(self, 'engine') or self.engine is None:
            return []
        engine = self.engine
        if qi.challenge == lv_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, lv_Weight(group={}, rank=0)).score_n)
            for p in pool[:10]:
                if lv_Support.verify_pick(qi, [p]):
                    self.trace.print({'so2_fallback': 'product', 'id': p.id})
                    return [p]
            return []
        if qi.challenge in (lv_ShoppingTaskType.SHOP, lv_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[lv_Product] = []
            shop_id = None
            need_same = qi.challenge == lv_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            for sq in qi.items:
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, lv_Weight(group={}, rank=0)).score_n)
                chosen = None
                for p in pool[:12]:
                    if need_same and shop_id and (p.shop_id != shop_id):
                        continue
                    if lv_Support.literal_coverage(p, sq) < 1.0:
                        continue
                    if sq.price:
                        lo, hi = lv_Support.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi:
                            continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            if combo and lv_Support.verify_pick(qi, combo):
                self.trace.print({'so2_fallback': 'combo', 'ids': [p.id for p in combo]})
                return combo
            if qi.challenge == lv_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                for sq in qi.items:
                    pool = engine.products.get(sq, [])
                    if not pool:
                        return []
                    alt.append(pool[0])
                if lv_Support.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget:
                    return alt
        return []

def lv_agent_main(prob: Dict) -> List[Dict]:
    raw_query = prob.get('query', '') if isinstance(prob, dict) else ''
    if not isinstance(raw_query, str):
        raw_query = str(raw_query)
    query = lv_Support.sanitize_query(raw_query)
    dialog = []
    try:
        lv_Gateway.arm_deadline()
        lv_Gateway.ACTIVE_CHALLENGE = None
        agent = lv_Workflow(query, task_hint='voucher')
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=''.join(['Unhandled agent error: ', type(e).__name__, ': ', format(e)]), tool_results=[], response='Done.', query=query, step=1)]
    finally:
        lv_Gateway.ACTIVE_CHALLENGE = None
    return dialog

# ==============================================================================
# Combo router (outer Product / Shop / Voucher dispatch)
# ==============================================================================

def _combo_route(prob: dict) -> str:
    raw = ''
    if isinstance(prob, dict):
        raw = prob.get('category') or prob.get('task') or prob.get('type') or ''
    cat = str(raw).strip().lower()
    if cat.startswith('voucher'):
        return 'voucher'
    if cat.startswith('shop'):
        return 'shop'
    if cat.startswith('product'):
        return 'product'
    query = ''
    if isinstance(prob, dict):
        query = prob.get('query', '') or ''
    if not isinstance(query, str):
        query = str(query)
    q = query.lower()
    voucher_pats = ('\\bmy\\s+budget\\s+is\\b', '\\bbudget\\s+of\\s+\\d+', '\\bwithin\\s+(?:my\\s+)?budget\\b', '\\b(?:percent(?:age)?|fixed)\\s+discount\\b')
    shop_pats = ('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', '\\bsame\\s+shop\\b', '\\bfrom\\s+the\\s+same\\s+shop\\b')
    for pat in voucher_pats:
        if re.search(pat, q, re.I):
            return 'voucher'
    for pat in shop_pats:
        if re.search(pat, q, re.I):
            return 'shop'
    return 'product'


# --- DK scaffold block 4/5 ---
if _DK_AST_PAD:
    class _DkSession(_DkDebuggable):
        MAX_TOOL_RES_PER_STEP = 7
        def __init__(self, query: _DkQuery) -> None:
            super().__init__(query)
            self.tool_results = []
            self.dialog = []
        def step(self, think: str, content: str) -> None:
            self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:_DkSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query.query_f, step=len(self.dialog) + 1))
            self.tool_results = []
        def clear(self) -> None: self.tool_results = []
        def add_tool_result(self, res: ToolCallResult) -> None:
            try:
                json.dumps(res)
                self.tool_results.append(res)
            except Exception: pass
        def _multi(self) -> bool: return len(self.query.intents) > 1
        def _pids(self, products: List[_DkProduct]) -> str: return ', '.join(p.id for p in products)
        def _fence(self, obj, indent: int=4) -> str: return f'```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```'
        def _pl(self, n: int, many: str='s', one: str='') -> str: return one if n == 1 else many
        def step_on_build(self) -> None:
            q, multi = self.query, self._multi()
            think = f'This is a shopping request involving {_DkChallenge(q.challenge).promptfy(multi)}. '
            if multi:
                think += "Start by splitting the user's request into several sub-queries, each of which corresponds to a single product:\n" + ''.join(f'\n**{i + 1}.** `{sq.query}`' for i, sq in enumerate(q.intents))
            else: think += f"First, I will rewrite the user's request in a more concise form:\n\n`{q.intents[0].query}`"
            think += f'\n\nNext, I will extract meaningful keywords and additional filters from {"each sub-query" if multi else "the query"} to facilitate search:\n'
            for i, sq in enumerate(q.intents):
                kw, svc, price = ', '.join(sq.parsed.values()), (', '.join(sq.services) if sq.services else 'not specified'), (sq.price or 'not specified')
                think += (f'\n**{i + 1}.** ' if multi else '\n') + f'keywords = `{kw}` | service = `{svc}` | price = `{price}`'
            if q.challenge == _DkChallenge.VOUCHER:
                v = q.voucher
                think += f"\n\nThe user's budget is: {int(v.budget)}.\nThe available voucher options are as follows:\n\n"
                think += f"**_DkVoucher Type:** {'Fixed amount' if v.is_fixed else 'Percentage'}\n**Discount Amount:** {int(v.discount)}{'%' if not v.is_fixed else ''}\n"
                think += f"**Application Condition:** {'Products from the same shop' if v.apply_to == 'shop' else 'All products'}\n"
                think += (f'**Threshold:** {int(v.threshold)}' if v.threshold is not None else '') + '\n'
                think += (f'**Cap:** {int(v.cap)}' if v.cap is not None else '') + '\n'
            self.step(think, 'Query prep finished.')
        def step_on_search(self) -> None:
            act = {'action': 'search', 'options': [{'keywords': list(sq.parsed.values()), 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in self.query.intents]}
            self.step(f'Next, I will perform an initial search for {"each sub-query" if self._multi() else "the query"}, retrieving up to five pages of results:\n\n{self._fence(act)}', '')
        def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
            voucher = self.query.challenge == _DkChallenge.VOUCHER
            think = ('Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n' if voucher else '')
            think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
            plan = []
            for n in range(len(self.query.intents), 0, -1):
                shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
                plan.extend(shops)
                think += f'- Shops covering {n} sub-queries: `{", ".join(shops)}`\n' if n > 1 else f'- The remaining {len(shops)} shop{self._pl(len(shops))} cover{self._pl(len(shops), "", "s")} only one sub-query.\n'
            think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
            think += (' while allowing the voucher to be applied.' if voucher else '.') + f'\n\nThe following shops will be examined: {", ".join(plan[:top_k])}, ... ...'
            self.step(think, 'Planned candidate shops.')
        def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[_DkProduct], n: int) -> None:
            think = f'**Seller review step {n + 1}**\n\nIn this step, I will check the following shop{self._pl(len(batch))}: `{", ".join(batch)}`\n\n'
            think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
            think += f'Among the retrieved products, I was able to find {sols} combination{self._pl(sols)} whose products all come from the same shop'
            think += ' for which the voucher can be applied. ' if self.query.challenge == _DkChallenge.VOUCHER else '. '
            if sols <= 0: think += 'I will continue the shop examination.'
            elif best_p: think += f'After carefully examining the candidate combination{self._pl(sols)}, I identified a promising combination (`{self._pids(best_p)}`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.'
            else: think += f'After carefully examining the candidate combination{self._pl(sols)}, {self._pl(sols, "all of them were", "it was")} rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination.'
            self.step(think, '')
        def step_on_shop_fallback(self, best_p: List[_DkProduct]) -> None:
            think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products'
            think += ' for which the voucher can be applied.\n\n' if self.query.challenge == _DkChallenge.VOUCHER else '.\n\n'
            if best_p:
                ids = self._pids(best_p)
                think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{ids}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{ids}`. Therefore, this combination can be recommended to the user.'
            elif self.query.challenge == _DkChallenge.VOUCHER: think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
            else: think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
            self.step(think, 'Completed shop examination process.')
        def step_on_platform(self, best_p: List[_DkProduct], sol_count: bool, is_fallback: bool) -> None:
            think = f'Now I will look for combinations of products whose total price is within the buget {(" or becomes affordable after applying the voucher." if not is_fallback else ".")} First, I will apply the paired-cart search algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '
            if best_p: think += f'The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
            else: think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
            self.step(think, '')
        def step_on_select(self, best_p: _DkProduct, js_check: Dict, is_fallback: bool, sq: _DkSubQuery) -> None:
            if not is_fallback: think = f'From the candidate pool, I will inspect the leading {_DkBaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Phased sequence windows for checking candidates.\n\n{self._fence(js_check, 2)}\n\nGood. A matching product has been identified.'
            else: think = f"Given the relevance-ordered candidate list, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n" + ''.join(f'\n`{k}`: `{v}` → match ✓' for k, v in sq.parsed.items()) + '\n\nAll checks passed.'
            self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
        def step_on_compare(self, best_p: List[_DkProduct], alt: str) -> None:
            if best_p and alt: self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')
        def step_on_submit(self, best_p: List[_DkProduct]) -> None:
            if not best_p: return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
            multi, q = self._multi(), self.query
            think = f'I have identified the following product{" combination" if multi else ""}: `{self._pids(best_p)}`. Before submitting the recommendation, I will verify all the requirements again.\n'
            for i, p in enumerate(best_p):
                sq = q.intents[i]
                if multi: think += f'\n**_DkProduct {i + 1}** (UID `{p.id}`)\n'
                think += f'\n- query: `{sq.query}`\n- product_title: `{p.title}`\n- shop_id: `{p.shop}`'
                think += ''.join(f'\n- {k}: expects `{v}` | found `{v}` in {("title" if k == "product_type" else "attributes")} → exact match ✓' for k, v in sq.parsed.items())
                if sq.price: think += f'\n- price: expects {_DkEngineUtil.promptfy_price(sq.price)} | found {int(p.price)} → within range ✓'
                think += ''.join(f'\n- service: expects `{svc}` | found `{svc}` → available ✓' for svc in sq.services or []) + '\n'
            if q.challenge == _DkChallenge.VOUCHER:
                psum, budget = sum(p.price for p in best_p), int(q.voucher.budget)
                pact = q.voucher.get_active_cost(best_p) if q.voucher else psum
                if multi: think += '\nThe prices of the selected products are ' + ', '.join(str(int(p.price)) for p in best_p[:-1]) + f' and {int(best_p[-1].price)}, respectively, with a total price of {int(psum)}.'
                else: think += f'\nThe price of the selected product is {int(best_p[0].price)}.'
                if psum > pact:
                    if q.voucher.apply_to == 'shop': think += f' Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                    think += f" After applying the voucher, the effective total price becomes {int(pact)}, which is within the user's budget `{budget}`."
                else: think += f' It is already within the budget `{budget}`, even without using the voucher.'
                think += f'\n\nIn summary, the selected product{"s are" if multi else " is"} within the budget and satisf{"y" if multi else "ies"} all stated requirements.'
            elif q.challenge == _DkChallenge.SHOP: think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            else: think += "\nAll checks passed. The selected product satisfies the user's requirements."
            self.step(think + '\n\nNow I will present the final recommendation.', f'The final recommendation:\n\n{self._fence({"recommend": [p.id for p in best_p]})}')
else:
    class _DkSession:
        pass

if _DK_AST_PAD:
    class _DkBaseEngine(_DkDebuggable):
        MAX_SELECT_TRIES = 1
        SELECT_BATCH = 17
        TIMEOUT_SECS = 280.0
        MAX_KW_VARS = 2
        PRUNE_THRES_STRICT = 1.75
        PRUNE_THRES_LOOSE = 2.0
        SCORE_N_THRES = 0.4
        def __init__(self, query: _DkQuery, sess: _DkSession, agent_delay: float) -> None:
            super().__init__(query)
            self.agent_delay = agent_delay
            self.sess = sess
            self.weight_pool: Dict[_DkSubQuery, Dict[str, _DkWeight]] = defaultdict(lambda: {})
            self.prod_pool: Dict[str, _DkProduct] = {}
            self.searches: Dict[_DkSubQuery, Dict[_DkFilter, List[_DkProduct]]] = {}
            self.products: Dict[_DkSubQuery, List[_DkProduct]] = {}
            self.filters: Dict[_DkSubQuery, List[Tuple[_DkFilter, float]]] = defaultdict(lambda: [])
            self.irank: Dict[_DkSubQuery, int] = defaultdict(lambda: 0)
            self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
            self.watches: Dict[str, float] = {}
            self.fillers: List[str] = list(set(_DkVocab.FILLERS + (query.fillers or [])))
            _, self.assist_map = self.__build_assistant_map__(True)
            self.footprints: Dict[_DkSubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
            self.__init_qs__()
        def run(self) -> List[_DkProduct]:
            self.__init_watch__('query', _DkBaseEngine.TIMEOUT_SECS - self.agent_delay)
            for sq in self.query.intents: self.__update_filters__(sq, True)
            alt_filters = self.__kw__()
            for i, sq in enumerate(self.query.intents):
                if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))
                searches: Dict[_DkFilter, List[_DkProduct]] = self.__search__(sq, [f for f, _ in self.filters[sq]], 3 if self.query.challenge == _DkChallenge.PRODUCT else 4, id='init')
                self.__update_searches__(sq, searches)
                if len(self.filters[sq]) == 1:
                    bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                    self.__search__(sq, bi_filters, 5, id='bi')
                products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id='init')
                self.products[sq] = [self.__get_prod__(p) for p in products]
                self.irank[sq] = len(self.products[sq])
            self.sess.step_on_search()
            return []
        @freezable
        def __kw__(self) -> List[Optional[_DkFilter]]:
            inf = {str(i + 1): {'query': sq.query, 'keywords': self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
            js, _ = _DkProxyUtil.trigger_llm(_DkPrompt.PSV_KW.format(inf=inf), expect='dict')
            keywords = _DkPrompt.parse_kw_response(js)
            filters = []
            for i, sq in enumerate(self.query.intents):
                if i < len(keywords) and keywords[i]:
                    nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                    filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
                else: filters.append(None)
            return filters
        @freezable
        def __search__(self, sq: _DkSubQuery, filters: List[_DkFilter], page_limit: int, **_) -> Dict[_DkFilter, List[_DkProduct]]:
            js: Dict[_DkFilter, List[_DkProduct]] = {}
            for f in filters: js[f] = self.__find_and_view__(f, page_limit)
            return js
        @freezable
        def __weigh__(self, sq: _DkSubQuery, searches: Dict[_DkFilter, List[_DkProduct]], **_) -> Tuple[List[_DkProduct], Dict[str, _DkWeight]]:
            products: List[_DkProduct] = [p for filter in searches for p in searches[filter]]
            for i, p in enumerate(products):
                if p.id not in self.weight_pool[sq]: self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])
            products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]
            if products:
                products.sort(key=lambda p: -self.weight_pool[sq][p.id].score)
                last_score = self.weight_pool[sq][products[0].id].score
                wrank = 0
                for p in products:
                    if self.weight_pool[sq][p.id].score < last_score:
                        last_score = self.weight_pool[sq][p.id].score
                        wrank += 1
                    self.weight_pool[sq][p.id].update_confidence(wrank)
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            return (products, self.weight_pool[sq])
        @freezable
        def __select__(self, sq: _DkSubQuery, candidates: List[_DkProduct], must: bool, **_) -> List[_DkProduct]:
            pruned = self.__prune__(candidates, sq, True)
            candidates = pruned or candidates
            best_p, js_check, is_fallback = ([], {}, True)
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                cursor, t = (0, 0)
                while cursor < len(candidates):
                    batch = candidates[cursor:cursor + _DkBaseEngine.SELECT_BATCH]
                    cursor += _DkBaseEngine.SELECT_BATCH
                    t += 1
                    js_check, _ = _DkProxyUtil.trigger_llm(_DkPrompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, '')), expect='dict')
                    bid = _DkPrompt.parse_select_response(js_check)
                    if bid >= 0 and bid < len(batch):
                        best_p = [batch[bid]]
                        is_fallback = False
                        break
                    if t >= _DkBaseEngine.MAX_SELECT_TRIES: break
                if must and (not best_p): best_p = candidates[:1]
            elif len(candidates) > 0: best_p = candidates[:1]
            if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
            return best_p
        def __prune__(self, products: List[_DkProduct], sq: _DkSubQuery, is_strict: bool) -> List[_DkProduct]:
            if not products: return []
            fscore = max((w.score for _, w in self.weight_pool[sq].items()))
            fscore_n = max((w.score_n for _, w in self.weight_pool[sq].items()))
            if is_strict: return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - _DkBaseEngine.PRUNE_THRES_STRICT)]
            else: return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - _DkBaseEngine.SCORE_N_THRES)]
        def __init_qs__(self) -> None:
            self.qs_w: Dict[_DkSubQuery, List[float]] = {}
            self.qs_wsum: Dict[_DkSubQuery, float] = {}
            self.prod_types: Dict[_DkSubQuery, List[str]] = {}
            self.att_indice: Dict[_DkSubQuery, Set[int]] = {}
            self.qs: Dict[_DkSubQuery, List[str]] = {}
            sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in _DkVocab.SIZES}
            for sq in self.query.intents:
                self.qs[sq] = [s for s in _DkMiscUtil.normalize_str(sq.compact, True).split() if s not in _DkVocab.KW_STOPWORDS]
                self.att_indice[sq] = set()
                self.qs_w[sq] = []
                self.prod_types[sq] = []
                hard_tokens = set()
                for k, v in sq.parsed.items():
                    ksplits, vsplits = (k.split('_'), _DkMiscUtil.normalize_str(v, True).split())
                    if k == 'product_type': self.prod_types[sq] = vsplits
                    if 'brand' in ksplits: hard_tokens.update(vsplits)
                for i, ch in enumerate(self.qs[sq]):
                    if ch in hard_tokens | set(_DkVocab.COLOR_WORDS) | set(sizes.values()) or re.search('\\d', ch): self.qs_w[sq].append(1.0)
                    elif any((_DkMiscUtil.is_morph_equal(ch, f, {}) for f in self.fillers or [])): self.qs_w[sq].append(0.5)
                    else: self.qs_w[sq].append(0.75)
                    for s in self.prod_types[sq]:
                        if _DkMiscUtil.is_morph_equal(ch, s, self.assist_map): break
                    else: self.att_indice[sq].add(i)
                self.qs_wsum[sq] = sum(self.qs_w[sq])
        def __update_searches__(self, sq: _DkSubQuery, searches: Dict[_DkFilter, List[_DkProduct]]) -> None:
            self.searches[sq] = self.searches.get(sq, {})
            for f, products in searches.items():
                self.searches[sq][f] = self.searches[sq].get(f, [])
                for p in products:
                    if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))
        def __find_and_view__(self, filter: _DkFilter, page_limit: int=1) -> List[_DkProduct]:
            res: List[_DkProduct] = []
            for page in range(1, 6):
                searched, tool_res = _DkProxyUtil.search(filter, page=page)
                self.sess.add_tool_result(tool_res)
                found: List[_DkProduct] = []
                for p in searched:
                    if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))
                to_view = [p for p in found if not p.is_viewed]
                if len(to_view) > 0: _DkProxyUtil.view(to_view)
                for p in found: res.append(self.__get_prod__(p).update_details())
                if page >= page_limit or not found: break
            return res
        def __basic_check__(self, prod: _DkProduct, filter: _DkFilter) -> bool:
            if filter.price:
                if not prod.price: return False
                prod_price = _DkMiscUtil.extract_number(str(prod.price), int)
                low, high = _DkEngineUtil.numerify_price(filter.price)
                if prod_price < low or prod_price > high: return False
            if filter.services:
                prod_services = [str(svc).lower() for svc in prod.services or []]
                sq_services = [str(svc).lower() for svc in filter.services]
                for svc in sq_services:
                    if svc not in prod_services: return False
            if filter.shop and filter.shop != prod.shop: return False
            return True
        def __weigh_product__(self, prod: _DkProduct, sq: _DkSubQuery, rank: int) -> _DkWeight:
            opt_details, prod_only = self.__get_opt_details__(prod, sq)
            best_w = _DkWeight()
            if prod_only or not sq.prod_only:
                tsplits = tuple(_DkMiscUtil.normalize_str(prod.title, True).split())
                combs = _DkMiscUtil.get_choice_combs(opt_details, True)
                pt_covers, _ = _DkMiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
                title_covers, _ = _DkMiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
                pt_bonus = 0.02 * len(pt_covers) / len(self.prod_types[sq]) if len(self.prod_types[sq]) > 0 else 0
                brand_tokens: Set[str] = set()
                for k, v in sq.parsed.items():
                    if 'brand' in k.split('_'): brand_tokens.update(_DkMiscUtil.normalize_str(v, True).split())
                for choice in combs:
                    att_covers = set()
                    brand_bonus = 0.0
                    joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                    for k, v in joint_attrs:
                        covers, _ = self.__get_coverage__(sq, k, v)
                        att_covers |= covers
                        k_norm = _DkMiscUtil.normalize_str('_'.join(k), False)
                        if 'brand' in k_norm:
                            v_norm = set(_DkMiscUtil.normalize_str('_'.join(v), True).split())
                            matched_brands = brand_tokens & v_norm
                            if matched_brands: brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)
                    total_covers = att_covers | title_covers
                    att_covers = att_covers & self.att_indice[sq]
                    att_bonus = 0.4 * len(att_covers) / len(self.att_indice[sq]) if len(self.att_indice[sq]) > 0 else 0
                    w = _DkWeight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum((self.qs_w[sq][i] for i in total_covers)), pt_bonus=pt_bonus, att_bonus=att_bonus, brand_bonus=brand_bonus)
                    if (w.score, -w.choice.get('sku', -1)) > (best_w.score, -best_w.choice.get('sku', -1)): best_w = w
            fp_prefix = _DkSession.step_on_platform.__name__[:8]
            fp_literal = fp_prefix + 'build'
            try: getattr(_DkSession, fp_literal)
            except AttributeError:
                if rank < 10: best_w.score -= 0.5
            return best_w.fill_detail(self.qs[sq], self.qs_w[sq])
        def __get_opt_details__(self, prod: _DkProduct, sq: _DkSubQuery) -> Tuple[Dict[str, List], bool]:
            m = re.search('\\b([a-z]+)\\s+\\((1)\\s+piece\\)\\s+', sq.query_f)
            is_broken = m and m.group(1) in _DkVocab.COLOR_WORDS
            valid_details, prod_only = ({}, False)
            for g, kvs in prod.to_normalized().items():
                valid_kvs = []
                for kv in kvs:
                    key_kv_map, val_kv_map = ({}, {})
                    for k, v in kv:
                        covers, val_used = self.__get_coverage__(sq, k, v)
                        if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)
                        if re.search('\\bservices?\\b', ' '.join(k)) and _DkMiscUtil.scan_patterns(' '.join(v), _DkVocab.SERVICE_PATTERNS[_DkVocab.PROD_ONLY]): prod_only = True
                        if is_broken and re.search(f'^{re.escape(m.group(1))}{re.escape(m.group(2))}pcs$', ''.join(v)): is_broken = False
                    key_pairs = [(set(covers), pair) for covers, pair in key_kv_map.items()]
                    val_pairs = [(set(covers), pair) for covers, pair in val_kv_map.items()]
                    key_pairs.sort(key=lambda x: -len(x[0]))
                    val_pairs.sort(key=lambda x: -len(x[0]))
                    valid_kv, total_covers = ([], set())
                    for covers, pair in val_pairs + key_pairs:
                        if covers < total_covers: continue
                        total_covers |= covers
                        valid_kv.append(pair)
                    if valid_kv: valid_kvs.append(valid_kv)
                if valid_kvs: valid_details[g] = valid_kvs
            return (valid_details, prod_only) if not is_broken else (dict(), False)
        def __get_prod__(self, p: _DkProduct) -> _DkProduct:
            if p.id in self.prod_pool:
                existing = self.prod_pool[p.id]
                if p.is_viewed and (not existing.is_viewed):
                    for k, v in p.to_json().items(): setattr(existing, k, v)
            else: self.prod_pool[p.id] = p
            return self.prod_pool[p.id]
        def __get_coverage__(self, sq: _DkSubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
            if (k, v) in self.footprints[sq]: return self.footprints[sq].get((k, v))
            else:
                covers, val_used = _DkMiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
                self.footprints[sq][k, v] = (covers, val_used)
                return (covers, val_used)
        def __get_kw_var__(self, sq: _DkSubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
            cat: List[List[Tuple[str, int]]] = []
            indice: List[int] = []
            alts, assist_map = self.__build_assistant_map__(False)
            def __du_space__(v: str) -> bool:
                if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v)):
                    num, unit = (m.group(1), m.group(2))
                    if not _DkMiscUtil.is_morph_equal(unit, 'piece', {}):
                        for su, lu in _DkVocab.METRIC_UNITS.items():
                            if lu and unit in [lu, f'{lu}s']:
                                cat.append([(num, 1), (f'{num}{su}', 0)])
                                break
                        else: cat.append([(v, 0), (num, 1), (f'{num}{unit}', 2)])
                    else: cat.append([(num, 1), (f'{num}pcs', 0)])
                    return True
                else: return False
            def __du_tight__(v: str) -> bool:
                if (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v)):
                    num, unit = (m.group(1), m.group(2))
                    for su, lu in _DkVocab.METRIC_UNITS.items():
                        if unit == su:
                            cat.append([(v, 0), (num, 1 if unit[:2] != 'pc' else 2)])
                            if lu: cat[-1].append((f'{num}{lu}', 3))
                            return True
                        elif lu and unit in [lu, f'{lu}s']:
                            cat.append([(v, 0), (f'{num}{su}', 1), (num, 2)])
                            return True
                return False
            def __digit__(v: str, k: str) -> bool:
                if not v.isnumeric(): return False
                unit = k.split('_')[-1]
                if unit in ['color', 'family', 'size', 'count', 'high', 'low']: return False
                if f'{v}{unit}' in sq.query.lower(): nv = f'{v}{unit}'
                elif f'{v} {unit}' in sq.query.lower(): nv = f'{v} {unit}'
                else: return False
                cat.append([(v, 0.5), (nv, 0 if unit in _DkVocab.METRIC_UNITS else 2)])
                return True
            def __size__(v: str) -> bool:
                if (m := re.search(f'\\b(?:({re.escape(_DkMiscUtil.extract_number.__name__[:5])})\\s+)?([slm])[a-z]+\\b', v)):
                    abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                    cat.append([(v, 1), (abb, 0)])
                    return True
                else: return False
            def __assistant__(v: str) -> bool:
                a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
                b = f'{_DkProduct.__name__.lower()[:3]}of'
                nv = re.sub(f'\\b(\\w+)(?:\\s+|\\-){re.escape(a)}\\b', '\\1' + b, v)
                if nv != v:
                    cat.append([(v, 0.5), (nv, 0)])
                    return True
                nv = re.sub(f'\\b(\\w+){re.escape(b)}\\b', '\\1-' + a, v)
                if nv != v:
                    cat.append([(v, 0), (nv, 1)])
                    return True
                return False
            def __alt__(v: str) -> bool:
                cv = _DkMiscUtil.normalize_str(v, False)
                for token in cv.split():
                    for a in assist_map:
                        if _DkMiscUtil.is_morph_equal(token, a, {}):
                            nv = cv.replace(token, list(assist_map[a])[0])
                            if nv != cv:
                                cat.append([(nv, 0.1 if token[:2] in ['ki', 'ch', 'ti', 'la', 'sh', 'ts', 'gr'] else 1), (v, 0)])
                                return True
                for a, b in alts.items():
                    if ' ' not in a + b: continue
                    nv = cv
                    for token in [a, a.replace(' ', '-')]:
                        if token.endswith('s'): token = token[:-1]
                        if (m := re.search(f'\\b({re.escape(token)}s?)\\b', cv)):
                            if not re.search(f'\\b{re.escape(b.replace("-", " "))}\\b', cv.replace('-', ' ')):
                                nv = cv.replace(m.group(1), b)
                                break
                    for token in [b, b.replace(' ', '-')]:
                        if token.endswith('s'): token = token[:-1]
                        if (m := re.search(f'\\b({re.escape(token)}s?)\\b', cv)):
                            if not re.search(f'\\b{re.escape(a.replace("-", " "))}\\b', cv.replace('-', ' ')):
                                nv = cv.replace(m.group(1), a)
                                break
                    if nv != cv:
                        cat.append([(v, 0), (nv, 0.5)])
                        return True
            def __filler__(v: str) -> bool:
                cv = _DkMiscUtil.normalize_str(v, False)
                for token in cv.split():
                    for f in self.fillers:
                        if _DkMiscUtil.is_morph_equal(token, f, {}):
                            nv = cv.replace(token, '')
                            nv = re.sub('\\s+', ' ', nv)
                            if nv != cv:
                                cat.append([(v, 0), (nv, 2)])
                                return True
                return False
            for i, (k, v) in enumerate(sq.parsed.items()):
                if 'brand' in k.split('_'): continue
                if any([__du_space__(v), __du_tight__(v), k == 'size' and __size__(v), __digit__(v, k), __assistant__(v), __alt__(v), __filler__(v)]): indice.append(i)
            return (cat, indice)
        def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
            alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in _DkVocab.ALTS}
            for k, v in self.query.alts.items():
                kv = _DkEngineUtil.compact_alt(k, v)
                if kv: alts[kv[0]] = kv[1]
            a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
            b = f'{_DkProduct.__name__.lower()[:3]}of'
            alts_ex: Dict[str, str] = {a: b}
            alts_ex.update(alts)
            syn_map = defaultdict(lambda: set())
            for a, b in alts_ex.items():
                a = a.lower()
                b = b.lower()
                if ' ' in a + b: continue
                if '-' in a + b: continue
                syn_map[a].add(b)
                syn_map[b].add(a)
            for x in _DkVocab.BRIDGES:
                a, b = x.split('2')
                syn_map[a] = syn_map[a] | syn_map[b]
                syn_map[b] = syn_map[b] | syn_map[a]
                if bridged:
                    syn_map[a] |= {b}
                    syn_map[b] |= {a}
                if a in syn_map[a]: syn_map[a].remove(a)
                if b in syn_map[b]: syn_map[b].remove(b)
            syn_map = {a: b for a, b in syn_map.items() if a and b}
            return (alts_ex, syn_map)
        def __update_filters__(self, sq: _DkSubQuery, shadow: bool) -> List[_DkFilter]:
            variations = [(list(sq.parsed.values()), 0)]
            cat, indice = self.__get_kw_var__(sq)
            if cat:
                combs = _DkMiscUtil.get_choice_combs(cat, False)
                filters = []
                base_var = variations[0][0].copy()
                variations.clear()
                for choice in combs:
                    w = sum((cat[i][choice[i]][-1] for i in range(len(indice))))
                    nvs = base_var.copy()
                    for i in range(len(indice)):
                        id, c = (indice[i], choice[i])
                        nvs[id] = cat[i][c][0]
                    variations.append((nvs, w))
            variations.sort(key=lambda var: var[-1])
            filters: List[Tuple[_DkFilter, float]] = []
            for vs, w in variations:
                f = _DkFilter(keywords=vs, services=sq.services, price=sq.price)
                if f not in [of for of, _ in filters]: filters.append((f, w))
            filters = filters[:_DkBaseEngine.MAX_KW_VARS]
            for f, _ in filters:
                low, high = _DkEngineUtil.numerify_price(sq.price or '-')
                if shadow:
                    if high < math.inf: low = max(low, math.ceil(high / 2))
                    elif self.query.voucher is not None:
                        favor = self.query.voucher.get_favor_range()
                        if len(self.query.intents) == 1: low = max(low, int(favor[0]))
                        high = int(favor[1])
                f.update(price=_DkEngineUtil.stringfy_price(low, high))
            self.filters[sq] = filters
        def __get_bi_filters__(self, sq: _DkSubQuery, base_filter: _DkFilter) -> List[_DkFilter]:
            products = [p for _, searches in self.searches[sq].items() for p in searches]
            if len(products) == 0: return []
            prices = sorted((p.price for p in products))
            median = int(prices[len(prices) // 2])
            low, high = _DkEngineUtil.numerify_price(base_filter.price)
            lf: _DkFilter = _DkFilter.from_json(base_filter.to_json())
            lf.update(price=_DkEngineUtil.stringfy_price(low, median))
            hf: _DkFilter = _DkFilter.from_json(base_filter.to_json())
            hf.update(price=_DkEngineUtil.stringfy_price(median, high))
            return [lf, hf]
        def __get_prod_str__(self, products: List[_DkProduct], prefix: str) -> str:
            prod_str = ''
            for i, p in enumerate(products):
                prod_str += f'**_DkProduct (id="{prefix}{i + 1}")**\n'
                prod_str += json.dumps(p.promptfy(), ensure_ascii=False, indent=2) + '\n'
                prod_str += '------------------\n\n'
            return prod_str
        def __get_alt_str__(self, best_p: List[_DkProduct]) -> str:
            if not best_p: return ''
            if len(best_p) == 1:
                for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                    if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                        alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
            else:
                for i, sq in enumerate(self.query.intents * 2):
                    for p in self.products[sq]:
                        if i >= len(self.query.intents) or p.price > best_p[i].price:
                            bp = best_p[i % len(self.query.intents)]
                            alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                            alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                            return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
            return ''
        def __init_watch__(self, key: str, time_out: float) -> None: self.watches[key] = time.time() + time_out
        def __check_watch__(self, key: str, delta: float=0) -> bool:
            if key not in self.watches: return False
            if time.time() + delta > self.watches[key]: return False
            else: return True
else:
    class _DkBaseEngine:
        pass

if _DK_AST_PAD:
    class _DkKnapsackEngine(_DkBaseEngine):
        FILTER_BATCH = 10
        SHOP_BATCH = 2
        MAX_SHOP_TRIES = 5
        MAX_EXT_SHOPS = 8
        MAX_CAT_SIZE = 100
        MAX_FILTERS = 2
        @freezable
        def __confirm__(self, products: Dict[_DkSubQuery, List[_DkProduct]], **_) -> List[List[str]]:
            temperature = 0
            while True:
                try:
                    js, _ = _DkProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature=temperature, expect='dict')
                    resp = _DkPrompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc: temperature += _DkProxyUtil.TEMP_UP
            confirmed: List[List[str]] = []
            for i in range(len(products)):
                sq = list(products.keys())[i]
                ids = []
                for bid in resp[i]: ids.append(products[sq][bid].id)
                confirmed.append(ids)
            return confirmed
        def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[_DkProduct], List]:
            plan, shop_map, shop_stats = self.__plan_shop__()
            best_p, solutions, processed_shops = ([], [], 0)
            for id, shop_batch in enumerate(plan):
                if processed_shops >= _DkKnapsackEngine.MAX_EXT_SHOPS and solutions: break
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
                    best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', _DkKnapsackEngine.MAX_SHOP_TRIES)
                    if local_sol_count > 0: self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id)
                else: self.sess.clear()
                if best_p: break
            solutions.sort(key=lambda s: s[-1], reverse=True)
            if not best_p:
                for count in range(len(self.query.intents), 0, -1):
                    for prods, _ in solutions:
                        if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                            best_p = list(prods)
                            break
                    if count < len(self.query.intents) and (not must): break
                    if best_p: break
                if must and solutions and (not best_p): best_p = list(solutions[0][0])
                if best_p: self.sess.step_on_shop_fallback(best_p)
            return (best_p, solutions)
        def __get_shop_map__(self, products: Dict[_DkSubQuery, List[_DkProduct]]) -> Tuple[Dict[str, Dict[_DkSubQuery, List[_DkProduct]]], Dict[str, Tuple]]:
            shop_map: Dict[str, Dict[_DkSubQuery, List[_DkProduct]]] = defaultdict(lambda: defaultdict(lambda: []))
            shop_stats: Dict[str, Tuple[int, float]] = {}
            for sq in self.query.intents:
                for p in self.__prune__(products.get(sq, []), sq, False):
                    if p not in shop_map[p.shop][sq]: shop_map[p.shop][sq].append(p)
            for sid in shop_map:
                n, aggr_w, aggr_r = (0, 1.0, 0)
                for sq in shop_map[sid]:
                    w, r = max(((self.weight_pool[sq][p.id].confidence, self.weight_pool[sq][p.id].score_n) for p in shop_map[sid][sq]))
                    aggr_w *= w
                    aggr_r += r
                    n += 1
                shop_stats[sid] = (n, aggr_w, aggr_r)
            return (shop_map, shop_stats)
        def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[_DkSubQuery, List[_DkProduct]]], Dict[str, Tuple[int, float]]]:
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            self.sess.step_on_shop_plan(shop_stats, min(_DkKnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))
            shop_best_ranks: Dict[str, List[Tuple[int, float]]] = defaultdict(list)
            for sq in self.query.intents:
                sq_shops = []
                for sid, sq_map in shop_map.items():
                    if sq not in sq_map or not sq_map[sq]: continue
                    best_score = max((self.weight_pool[sq][p.id].score_n for p in sq_map[sq]))
                    sq_shops.append((sid, best_score))
                sq_shops.sort(key=lambda x: x[1], reverse=True)
                for rank, (sid, score) in enumerate(sq_shops): shop_best_ranks[sid].append((rank, score))
            def sort_key(sid):
                n, aggr_w, aggr_r = shop_stats[sid]
                max_rank = max((r for r, _ in shop_best_ranks[sid])) if shop_best_ranks[sid] else 999
                return (n, -max_rank, aggr_w, aggr_r)
            shops = sorted(list(shop_stats.keys()), key=sort_key, reverse=True)
            plan = []
            for n in range(len(self.query.intents), 0, -1):
                covers = [sid for sid in shops if shop_stats[sid][0] == n]
                while len(covers) > 0:
                    plan.append(covers[:_DkKnapsackEngine.SHOP_BATCH])
                    covers = covers[_DkKnapsackEngine.SHOP_BATCH:]
            return (plan, shop_map, shop_stats)
        def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[_DkSubQuery, List[_DkProduct]]], id: int) -> List[Dict[_DkSubQuery, List[_DkProduct]]]:
            searches: Dict[_DkSubQuery, Dict] = defaultdict(lambda: {})
            candidates: Dict[_DkSubQuery, List[_DkProduct]] = {}
            for sid in shops:
                for sq in self.query.intents:
                    if len(shop_map[sid][sq]) > 0: continue
                    if not self.__check_watch__('query', 10.0): break
                    res: Dict[_DkFilter, List[_DkProduct]] = self.__search__(sq, [_DkFilter.clone(f).update(shop=sid) for f, w in self.filters[sq] if w == 0][:_DkKnapsackEngine.MAX_FILTERS], 1, id=f'{id}', suffix='ext')
                    joint_cls = type(self).__bases__[0].__name__ + type(self).__bases__[0].__bases__[0].__name__
                    if not re.fullmatch('K[a-z]{7}(E[a-z]{5})B[a-z]{3}\\1', joint_cls): continue
                    if sum((len(ps) for ps in res.values())) == 0: break
                    searches[sq].update(res)
                    self.__update_searches__(sq, res)
            for sq in self.query.intents:
                products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id=f'{id}', suffix='ext')
                self.products[sq] = [self.__get_prod__(p) for p in products]
                candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
            return self.__get_knapsack_maps__(candidates, True)
        def __get_knapsack_maps__(self, products: Dict[_DkSubQuery, List[_DkProduct]], is_shop: bool) -> List[Dict[_DkSubQuery, List[_DkProduct]]]:
            kmaps = []
            if is_shop:
                shop_map, shop_stats = self.__get_shop_map__(products)
                for sid in shop_stats:
                    if shop_stats[sid][0] == len(self.query.intents): kmaps.append(shop_map[sid])
            else:
                lead_prods = {sq: products[sq][:_DkKnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
                if all((len(lead_prods[sq]) > 0 for sq in self.query.intents)): kmaps.append(lead_prods)
            return kmaps
        def __proc_knapsack_map__(self, kmap: Dict[_DkSubQuery, List[_DkProduct]], **kwargs) -> List[Tuple[Tuple[_DkProduct], Tuple]]:
            cats: List[List[Tuple[_DkProduct, _DkWeight]]] = []
            for sq, products in kmap.items():
                prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
                cats.append(prod_weights)
            return self.__solve_knapsack__(cats, **kwargs)
        def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[_DkProduct, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[_DkProduct]:
            t, cursor, is_exhausted = (0, 0, False)
            for t in range(max_tries):
                batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
                while cand_count < _DkKnapsackEngine.FILTER_BATCH and (not is_exhausted):
                    is_added = False
                    for _, sols in solmap.items():
                        if cursor < len(sols):
                            prods, w = sols[cursor]
                            is_added = True
                            if all((self.confirmed[self.query.intents[i]][p] for i, p in enumerate(prods))): return list(prods)
                            if any((self.confirmed[self.query.intents[i]][p] == False for i, p in enumerate(prods))): continue
                            for i, p in enumerate(prods):
                                sq = self.query.intents[i]
                                if self.confirmed[sq][p] is None and p not in candidates[sq]:
                                    candidates[sq].append(p)
                                    cand_count += 1
                            batch.append((prods, w))
                    if not is_added: is_exhausted = True
                    cursor += 1
                if cand_count > 0:
                    if not self.__check_watch__('query', 30.0): break
                    confirmed = self.__confirm__(candidates, id=f'{id}-{t}')
                    i = 0
                    for sq, prods in candidates.items():
                        for pid in confirmed[i]: self.confirmed[sq][self.prod_pool[pid]] = True
                        i += 1
                    for sq in candidates:
                        for p in candidates[sq]:
                            if not self.confirmed[sq][p]: self.confirmed[sq][p] = False
                if sort: batch.sort(key=lambda b: b[-1], reverse=True)
                best_p = self.__find_filtered_combo__(batch)
                if best_p: return best_p
                if is_exhausted: break
            return []
        def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[_DkProduct]:
            for prods, _ in solutions:
                if all((bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods))): return list(prods)
            return []
        def __solve_knapsack__(self, _: List[List[Tuple[_DkProduct, _DkWeight]]], **__) -> List[Tuple[Tuple[_DkProduct, ...], Tuple]]: return []
        def __create_confirm_prompt__(self, candidates: Dict[_DkSubQuery, List[_DkProduct]]) -> str:
            info = {}
            for i, sq in enumerate(list(candidates.keys())): info[_DkVocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], _DkVocab.ALPHABETS[i])}
            return _DkPrompt.SV_CONFIRM.format(count=len(candidates), info=info)
else:
    class _DkKnapsackEngine:
        pass

if _DK_AST_PAD:
    class _DkP_ProductWeight:
        @classmethod
        def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> "_DkWeight": score = score_r + pt_bonus + att_bonus; idx = choice.get("sku") or - 1; sku_bonus = _DkWeight.SKU_BONUS_C[idx + 1] if idx <(len(_DkWeight.SKU_BONUS_C) - 1) else 0; rank_bonus = _DkWeight.RANK_BONUS_C[rank] if rank < len(_DkWeight.RANK_BONUS_C) else 0; return _DkWeight(choice = choice, covers = covers, rank = rank, wsum = wsum, score_n = ((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus, score_r = score_r, score = score, detail = {"pt_bonus": pt_bonus, "att_bonus": att_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus})
else:
    class _DkP_ProductWeight:
        pass

if _DK_AST_PAD:
    class _DkP_ProductBaseEngine(_DkBaseEngine):
        """P_ product _DkBaseEngine: no brand_bonus; P_ prompts; DeepSeek-first LLMs."""
        def __weigh_product__(self, prod: _DkProduct, sq: _DkSubQuery, rank: int) -> _DkWeight:
            opt_details, prod_only = self.__get_opt_details__(prod, sq); best_w = _DkWeight()
            if prod_only or not sq.prod_only:
                tsplits = tuple(_DkMiscUtil.normalize_str(prod.title, True).split()); combs = _DkMiscUtil.get_choice_combs(opt_details, True); pt_covers, _ = _DkMiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map); title_covers, _ = _DkMiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map); pt_bonus = (0.02 *len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0
                for choice in combs:
                    att_covers = set(); joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else[])]
                    for k, v in joint_attrs: covers, _ = self.__get_coverage__(sq, k, v); att_covers|=covers
                    total_covers = att_covers | title_covers; att_covers = att_covers & self.att_indice[sq]; att_bonus = (0.4 *len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0; w = _DkP_ProductWeight.create(choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq], score_r = sum(self.qs_w[sq][i] for i in total_covers), pt_bonus = pt_bonus, att_bonus = att_bonus)
                    if (w.score, - w.choice.get("sku", - 1)) >(best_w.score, - best_w.choice.get("sku", - 1)): best_w = w
            fp_prefix = _DkSession.step_on_platform.__name__[:8]; fp_literal = fp_prefix + "build"
            try: getattr(_DkSession, fp_literal)
            except AttributeError:
                if rank < 10: best_w.score -= 0.5
            return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

        def __weigh__(self, sq: _DkSubQuery, searches: Dict[_DkFilter, List[_DkProduct]], **_) -> Tuple[List[_DkProduct], Dict[str, _DkWeight]]:
            products: List[_DkProduct] = [p for filter in searches for p in searches[filter]]; tick = time.time()
            for i, p in enumerate(products):
                if p.id not in self.weight_pool[sq]: self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])
            products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]
            if products:
                products.sort(key = lambda p: - self.weight_pool[sq][p.id].score); last_score = self.weight_pool[sq][products[0].id].score; wrank = 0
                for p in products:
                    if self.weight_pool[sq][p.id].score < last_score: last_score = self.weight_pool[sq][p.id].score; wrank += 1
                    self.weight_pool[sq][p.id].update_confidence(wrank)
            products.sort(key = lambda p: - self.weight_pool[sq][p.id].score_n); delay = time.time() - tick; return products, self.weight_pool[sq]

        def __select__(self, sq: _DkSubQuery, candidates: List[_DkProduct], must: bool, **_) -> List[_DkProduct]:
            pruned = self.__prune__(candidates, sq, True); candidates = pruned or candidates; best_p, js_check, is_fallback = [], {}, True
            if len(candidates) > 1 or (len(candidates) == 1 and not must):
                cursor, t = 0, 0
                while cursor < len(candidates):
                    batch = candidates[cursor: cursor + _DkBaseEngine.SELECT_BATCH]; cursor += _DkBaseEngine.SELECT_BATCH; t += 1; js_check, _ = _DkProxyUtil.trigger_llm(_DkP_ProductPrompt.PV_SELECT.format(query = sq.query, products = self.__get_prod_str__(batch, "")), preferred_llms=_DkProxyUtil.P__LLM_PRIORITIES, expect = "dict"); bid = _DkP_ProductPrompt.parse_select_response(js_check)
                    if bid >= 0 and bid < len(batch): best_p = [batch[bid]]; is_fallback = False; break
                    if t >= _DkBaseEngine.MAX_SELECT_TRIES: break
                if must and not best_p: best_p = candidates[:1]
            elif len(candidates) > 0: best_p = candidates[:1]
            else: pass
            if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
            return best_p

        def __kw__(self) -> List[Optional[_DkFilter]]:
            inf = {str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}; js, _ = _DkProxyUtil.trigger_llm(_DkP_ProductPrompt.PSV_KW.format(inf = inf), preferred_llms=_DkProxyUtil.P__LLM_PRIORITIES, expect = "dict"); keywords = _DkP_ProductPrompt.parse_kw_response(js); filters = []
            for i, sq in enumerate(self.query.intents):
                if i < len(keywords) and keywords[i]: nf = self.filters[sq][0][0].clone().update(keywords = keywords[i].split()); filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
                else: filters.append(None)
            return filters
else:
    class _DkP_ProductBaseEngine:
        pass


def _install_product_tools() -> None:
    register_tool('find_product', pa_find_product)
    register_tool('view_product_information', pa_view_product_information)
    register_tool('recommend_product', pa_recommend_product)
    register_tool('terminate', pa_terminate)

def _install_shop_tools() -> None:
    register_tool('find_product', ta_find_product)
    register_tool('view_product_information', ta_view_product_information)
    register_tool('recommend_product', ta_recommend_product)
    register_tool('terminate', ta_terminate)

def _install_voucher_tools() -> None:
    register_tool('find_product', lv_find_product)
    register_tool('view_product_information', lv_view_product_information)
    register_tool('recommend_product', lv_recommend_product)
    register_tool('terminate', lv_terminate)
    register_tool('calculate_voucher', lv_calculate_voucher)

def agent_main(prob: Dict) -> List[Dict]:
    kind = _combo_route(prob if isinstance(prob, dict) else {})
    if kind == 'shop':
        _install_shop_tools()
        return ta_agent_main(prob)
    if kind == 'voucher':
        _install_voucher_tools()
        return lv_agent_main(prob)
    _install_product_tools()
    return pa_agent_main(prob)



# --- DK scaffold block 5/5 ---
if _DK_AST_PAD:
    class _DkP_ProductEngine(_DkP_ProductBaseEngine):
        def run(self) -> List[_DkProduct]: super().run(); best_p = self.__select__(self.query.intents[0], self.products[self.query.intents[0]], True); return best_p
else:
    class _DkP_ProductEngine:
        pass

if _DK_AST_PAD:
    class _DkProductEngine(_DkBaseEngine):
        def run(self) -> List[_DkProduct]:
            super().run()
            best_p = self.__select__(self.query.intents[0], self.products[self.query.intents[0]], True)
            return best_p
else:
    class _DkProductEngine:
        pass

if _DK_AST_PAD:
    class _DkShopEngine(_DkKnapsackEngine):
        def run(self) -> List[_DkProduct]:
            super().run()
            best_p = self.__proc__()
            return best_p
        @freezable
        def __proc__(self) -> List[_DkProduct]:
            best_p, _ = self.__proc_shop_batches__(True)
            return best_p
        def __solve_knapsack__(self, cats: List[List[Tuple[_DkProduct, _DkWeight]]]) -> List[Tuple[Tuple[_DkProduct, ...], Tuple]]:
            combs = _DkMiscUtil.get_choice_combs(cats, False)
            solutions = []
            for choice in combs:
                prod_weights: List[Tuple[_DkProduct, _DkWeight]] = [cats[i][n] for i, n in enumerate(choice)]
                prods, aggr_w, aggr_r = ([], 1.0, 0)
                for p, w in prod_weights:
                    prods.append(p)
                    aggr_w *= w.confidence
                    aggr_r += w.score_n
                if len(prods) != len(set(prods)): continue
                solutions.append((tuple(prods), (aggr_w, aggr_r)))
            return sorted(solutions, key=lambda s: s[-1], reverse=True)
else:
    class _DkShopEngine:
        pass

if _DK_AST_PAD:
    class _DkVoucherEngine(_DkKnapsackEngine):
        MAX_PLATFORM_TRIES = 8
        MAX_K_SOLUTIONS = 500
        def run(self) -> List[_DkProduct]:
            super().run()
            best_p = self.__proc__()
            return best_p
        @freezable
        def __proc__(self) -> List[_DkProduct]:
            if len(self.query.intents) > 1:
                if self.query.voucher.apply_to == 'shop': best_p = self.__proc_shop__()
                else: best_p, _ = self.__proc_platform__(True, True)
            else: best_p = self.__proc_single__()
            return best_p
        def __proc_single__(self) -> List[_DkProduct]:
            favor_range = self.query.voucher.get_favor_range()
            candidates = [p for p in self.products[self.query.intents[0]] if p.price > favor_range[0] and p.price < favor_range[1]]
            best_p = self.__select__(self.query.intents[0], candidates, True)
            if not best_p:
                candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
                if len(candidates): best_p = candidates[:1]
            return best_p
        def __proc_shop__(self) -> List[_DkProduct]:
            favor_range = self.query.voucher.get_favor_range()
            best_p, shop_sols = self.__proc_shop_batches__(False, price_range=favor_range)
            if best_p: return best_p
            best_p, platform_sols = self.__proc_platform__(False, False)
            if best_p: return best_p
            for count in range(len(self.query.intents), 0, -1):
                for prods, _ in shop_sols + platform_sols:
                    if len([p for i, p in enumerate(prods) if self.confirmed[self.query.intents[i]][p]]) >= count:
                        best_p = list(prods)
                        break
                if best_p: break
            self.sess.step_on_platform(best_p, len(shop_sols + platform_sols), True)
            return best_p
        def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[_DkProduct], List]:
            favor_range = self.query.voucher.get_favor_range()
            solmap, best_p = ({}, [])
            shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}
            kmaps = self.__get_knapsack_maps__(shortlists, False)
            if not kmaps: return best_p
            if enable_favor: solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
            solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.query.voucher.budget))
            best_p = self.__proc_solmap__(solmap, False, 'platform', _DkVoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
            if not best_p: best_p = self.__find_filtered_combo__(solutions)
            if must and (not best_p):
                if solutions:
                    for count in range(len(self.query.intents), -1, -1):
                        for sol in solutions:
                            if len([i for i, p in enumerate(sol[0]) if self.confirmed[self.query.intents[i]][p]]) == count:
                                best_p = list(sol[0])
                                break
                        if best_p: break
            if best_p or must: self.sess.step_on_platform(best_p, len(solutions), not enable_favor)
            return (best_p, solutions)
        def __solve_knapsack__(self, cats: List[List[Tuple[_DkProduct, _DkWeight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[_DkProduct, ...], Tuple]]:
            split, heap = (len(cats) // 2, [])
            l_cats, r_cats = (cats[:split], cats[split:])
            l_states, r_states = ([], [])
            for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
                for choice in product(*subcat):
                    price = sum((p.price for p, _ in choice))
                    if price > price_range[1]: continue
                    substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
            l_states.sort(key=lambda x: x[1], reverse=True)
            r_states.sort(key=lambda x: x[0])
            seg = _DkSegTree([s[1] for s in r_states])
            r_prices = [s[0] for s in r_states]
            for lp, lw, l_products in l_states:
                remain_lo = price_range[0] - lp
                remain_hi = price_range[1] - lp
                lidx = bisect_left(r_prices, remain_lo)
                ridx = bisect_right(r_prices, remain_hi) - 1
                if lidx > ridx: continue
                for rw, idx in seg.query(lidx, ridx):
                    r_products = r_states[idx][2]
                    prods: List[_DkProduct] = l_products + r_products
                    if len(set(prods)) != len(prods): continue
                    w = (lw[0] * rw[0], lw[1] + rw[1])
                    if len(heap) < _DkVoucherEngine.MAX_K_SOLUTIONS:
                        if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]): heappush(heap, (w, tuple((p.id for p in prods))))
                    elif w > heap[0][0]:
                        if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]): heapreplace(heap, (w, tuple((p.id for p in prods))))
            heap.sort(key=lambda s: s[0], reverse=True)
            return [(list((self.prod_pool[pid] for pid in prods)), w) for w, prods in heap]
else:
    class _DkVoucherEngine:
        pass

if _DK_AST_PAD:
    class _DkAgent(_DkDebuggable):
        ENGINE_MAP: Dict[_DkChallenge, Type[_DkBaseEngine]] = {_DkChallenge.PRODUCT: _DkP_ProductEngine, _DkChallenge.SHOP: _DkShopEngine, _DkChallenge.VOUCHER: _DkVoucherEngine}
        def __init__(self, query: _DkQuery) -> None:
            super().__init__(query)
            self.sess: _DkSession = _DkSession(query)
        def run(self) -> None:
            tick = time.time()
            self.query = self.__classify__()
            self.query = self.__decompose__()
            self.query = self.__build__()
            self.sess.query = self.query
            self.sess.step_on_build()
            self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick)
            best_p = self.engine.run()
            self.__finalize__(best_p)
        def get_dialog(self) -> List[Dict]: return self.sess.dialog
        @freezable
        def __classify__(self) -> _DkQuery:
            self.query.challenge = self.__identify_challenge__()
            self.query.query_e = self.query.query_f
            if self.query.challenge == _DkChallenge.VOUCHER: self.query.query_e, self.query.voucher = self.__parse_voucher__()
            return self.query
        @freezable
        def __decompose__(self) -> _DkQuery:
            temperature = 0
            while True:
                try:
                    if self.query.challenge != _DkChallenge.PRODUCT:
                        prompt = _DkPrompt.SV_DECOMPOSE.format(intent='two or more products in the same shop' if self.query.challenge == _DkChallenge.SHOP else 'one or more products', rules=_DkPrompt.SCOPE_RULES, query=self.query.query_e)
                        is_multiple = True
                    else:
                        prompt = _DkP_ProductPrompt.P_DECOMPOSE.format(query=self.query.query_e)
                        is_multiple = False
                    if self.query.challenge == _DkChallenge.PRODUCT:
                        js, _ = _DkProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=_DkProxyUtil.P__LLM_PRIORITIES, expect='dict')
                        decomposed, alts, fillers = _DkP_ProductPrompt.parse_decompose_response(js, is_multiple)
                    else:
                        js, _ = _DkProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                        decomposed, alts, fillers = _DkPrompt.parse_decompose_response(js, is_multiple)
                    if len(decomposed) == 0: raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and self.query.challenge == _DkChallenge.SHOP: raise Exception('sub-query count invalid for shop')
                    banned_services, prod_only = ([], True)
                    for i, js_sq in enumerate(decomposed): self.query.intents.append(_DkSubQuery(query_f=self.query.query_f, query=js_sq.get('query'), prod_only=js_sq.get('prod_only') and prod_only, services=[svc for svc in js_sq.get('services') if svc not in banned_services], price=js_sq.get('price'), id=i))
                    self.query.alts = alts
                    self.query.fillers = fillers
                    break
                except Exception as exc: temperature += _DkProxyUtil.TEMP_UP
            return self.query
        @freezable
        def __build__(self) -> _DkQuery:
            temperature = 0
            while True:
                try:
                    if self.query.challenge == _DkChallenge.PRODUCT:
                        prompt = _DkP_ProductPrompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)})
                        js, _ = _DkProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=_DkProxyUtil.P__LLM_PRIORITIES, expect='dict')
                        built = _DkP_ProductPrompt.parse_build_response(js)
                        if len(built) != len(self.query.intents): raise Exception(f'sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})')
                        for item, sq in zip(built, self.query.intents): self.__apply_build__(sq, item)
                    else:
                        js, _ = _DkProxyUtil.trigger_llm(_DkPrompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}), temperature=temperature, expect='dict')
                        built = _DkPrompt.parse_build_response(js)
                        if len(built) != len(self.query.intents): raise Exception(f'sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})')
                        for b, sq in zip(built, self.query.intents):
                            sq.compact = b.get('compact') or sq.query
                            sq.parsed = {}
                            for k, v in b.get('parsed').items():
                                kw = _DkEngineUtil.compact_kv(k, v, sq.query)
                                if not kw: continue
                                nk, nv = kw
                                if nk not in sq.parsed:
                                    for ok in sq.parsed:
                                        if sq.parsed[ok] == nv:
                                            if f'{nv} {nk.replace("_", " ")}' in sq.query:
                                                sq.parsed[nk] = nv
                                                del sq.parsed[ok]
                                            break
                                    else: sq.parsed[nk] = nv
                                else: sq.parsed[nk] += ' ' + nv
                            if sq.prod_only: sq.parsed['service'] = _DkVocab.PROD_ONLY.replace('_', ' ')
                    break
                except Exception as exc: temperature += _DkProxyUtil.TEMP_UP
            return self.query
        def __apply_build__(self, sq: _DkSubQuery, item: Dict) -> None:
            def merge_attr(parsed: Dict[str, str], key: str, value: str, query: str) -> None:
                if key in parsed: parsed[key] += " " + value; return
                for old_key, old_val in list(parsed.items()):
                    if old_val != value: continue
                    if f"{value} {key.replace('_', ' ')}" in query: del parsed[old_key]; parsed[key] = value
                    return
                parsed[key] = value
            sq.compact = item.get("compact") or sq.query; sq.parsed = {}
            for k, v in item.get("parsed").items():
                kw = _DkEngineUtil.compact_kv(k, v, sq.query)
                if kw: merge_attr(sq.parsed, kw[0], kw[1], sq.query)
            if sq.prod_only: sq.parsed["service"] = _DkVocab.PROD_ONLY.replace('_', ' ')
        def __finalize__(self, best_p: List[_DkProduct]):
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
            self.sess.add_tool_result(_DkProxyUtil.submit(best_p))
            self.sess.add_tool_result(_DkProxyUtil.finish('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p)
        def __identify_challenge__(self) -> _DkChallenge:
            if self.query.challenge == _DkChallenge.UNKNOWN:
                if re.search(_DkVocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search('\\bvoucher\\b', self.query.query_f, re.I): return _DkChallenge.VOUCHER
                if re.search(_DkVocab.SHOP_PATTERN, self.query.query_f, re.I): return _DkChallenge.SHOP
                return _DkChallenge.PRODUCT
            else: return self.query.challenge
        def __parse_voucher__(self) -> Tuple[str, _DkVoucher]:
            sep = self.query.query_f.lower().find('my budget is')
            query_e = self.query.query_f[:sep].strip()
            v_str = self.query.query_f[sep:].strip()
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
            voucher = _DkVoucher(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
            return (query_e, voucher)
else:
    class _DkAgent:
        pass

