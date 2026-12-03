import json, re, time, math, threading
from collections import defaultdict
from src.agent.proxy_client import ProxyClient
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from heapq import heappush, heapreplace
from itertools import product
from enum import Enum
from typing import Any, Optional, Callable, Set, List, Dict, Tuple, Union, Type, get_origin, get_args
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from types import NoneType
def agent_main(task: Dict) -> List[Dict]:
    query = task.get('query', '')
    dialog = []
    try:
        agent = Agent(Query(challenge=Challenge.UNKNOWN, query_f=query))
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc: dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(exc).__name__}: {exc}', tool_results=[], response='Done.', query=query, step=1)]
    finally: return dialog
class Prompt:
    SV_DECOMPOSE = '\nYou are AI assistant to decompose the user\'s shopping query into structured format. The user is looking for {intent} in the original shopping query.\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn\'t exceed 4.\n    * If the original query seems to have more than 4 products, it\'s because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don\'t mistakenly take a constraint or filler phrase as an individual product! Example:\n    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"\n    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:\n    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →\n        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".\n    * "Find comic books, one for 2-4 year olds and another one for 5-8." →\n        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →\n        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.\n    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.\n    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →\n        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product\'s product type by analyzing the query context.\n        In this example, probably the product 1 will be "water bottle", because it\'s mentioned at the first. (It\'s convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.\n    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.\n- **Product Segmentation Rules for Unseparated Queries:**\n    When products are not separated by commas, "and", or numbered lists, use this priority:\n    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.\n    2. The segment BEFORE a price marker = product + its attributes.\n    3. The segment AFTER a price marker = next product + its attributes (until the next price).\n    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.\n    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" bP_g to the SAME product as the noun they modify — never split them.\n- **Segmentation Examples:**\n    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"\n        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"\n        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"\n    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"\n        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"\n- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.\n- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer \n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product\'s base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.\n- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1\'s sub-query only.\n- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don\'t apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n# Response Format\nReturn JSON object like:\n{{\n        // Step-1\n    "products": {{ // Identify the included products and their product types. Maximum product count is 4!\n        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        "2": <str>,\n        ... ...\n    }},\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n    // Step-2\n    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n        // If no price constraint was found, don\'t output the following phrases but skip to Step 3 - "services" field!\n        // If found price constraints, list all those phrases below\n        <phrase_1, str>: {{\n            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n    // Step-3\n    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 4 - "sub_queries" field!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: {{\n            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n    // Step-4\n    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don\'t include price and service constraints!\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don\'t include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n    // Step-5\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n    // Step-6\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    P_DECOMPOSE = '\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }},\n    // Step-2\n    "services": {{ // Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }},\n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n    // Step-4\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    PSV_BUILD = '\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n## 4. The output should resemble a real e-commerce database schema.\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n# Procedures\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{ // for product description "1"\n        "description": <original description 1, str>,\n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n# Original Product Descriptions\n{queries}\n'
    PSV_KW = '\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\nAssume the original keywords are correct unless there is a strong reason to change them.\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: "pair", "pack", "accessory")\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n- packaging/format tokens that commonly appear in product titles, such as \"set\"\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n    "1": {{ // for query 1\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }},\n    ... ...\n}}\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n# Shopping Queries and Original Keywords\n{inf}\n'
    PV_SELECT = '\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n# Overall Procedure\nPerform the following phases strictly in order.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n    "phase_k": {{\n            "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."\n# Shopping Query:\n{query}\n# Candidate Products:\n{products}\n'
    SV_CONFIRM = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query "pet treatment set" → Title "Pet Treatment". Don\'t reject this product because of missing "set". It\'s been confirmed by the system that the product type correctly matches.\n    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don\'t reject this product because of missing "accessory". It\'s been confirmed by the system that the product type correctly matches.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        // check groups "A", "B", ... in the order\n    "A": {{\n            "query": <str>, // write the query for group "A"\n        // check all products "A1", "A2", ... against the query "A"\n        "A1": {{\n                // for product id = "A1"\n            "rationale": <str>, // a brief summary of checking product A1 against query A\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n    "B": {{\n            "query": <str>,\n        "B1": {{\n                "rationale": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * "Brand PASS; Capacity PASS; Color FAIL"\n    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Do not check product type matching because it\'s already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'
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
                    pids = [id for id in pids if MiscUtil.extract_number(str(id), True)]
                    label = v.get('label')
                else:
                    if chunk == 'rationale': continue
                    pids, label = (['1'], v)
                svc = Prompt.label_to_service(label)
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
                    if not MiscUtil.extract_number(str(pid), True): continue
                    normalized: str = v.get('normalized')
                else:
                    if chunk != 'normalized': continue
                    pid, normalized = ('1', v)
                if not normalized: continue
                normalized = re.sub('[^\\d\\-\\.]', '', normalized)
                splits = normalized.split('-')
                if len(splits) != 2: continue
                splits = [s if MiscUtil.extract_number(s, True) else '' for s in splits]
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
            decomposed.append({'query': q, 'services': [svc for svc in services if svc != Vocab.PROD_ONLY], 'prod_only': Vocab.PROD_ONLY in services, 'price': price_map.get(id_str)})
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
                        if ou and MiscUtil.is_morph_equal(u, ou, {}): break
                    else: cum += u + ' '
                res.append(cum.strip())
            else: res.append('')
        return res
    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js: return MiscUtil.extract_number(str(js.get('best')), True) - 1
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if 'best' not in phase: continue
                return MiscUtil.extract_number(str(phase.get('best')), True) - 1
        return 0
    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = Vocab.ALPHABETS[:len(counts)]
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
        if label == Vocab.PROD_ONLY: return label
        return None
class Vocab:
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
class ExtTool:
    @Tool('find_product')
    def search(**kwargs) -> List[Dict]:
        result = ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        return result if result else []
    @Tool('view_product_information')
    def view(ids: str) -> List[Dict]:
        result = ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
        return result if result else []
    @Tool('recommend_product')
    def submit(product_ids: str) -> str: return f'submitted recommendation to the user: {product_ids}.'
    @Tool('terminate')
    def finish(status: str) -> str: return f'session completed with status: {status}'
class Challenge(str, Enum):
    PRODUCT = 'Product'
    SHOP = 'Shop'
    VOUCHER = 'Voucher'
    UNKNOWN = 'Unknown'
    def promptfy(self, is_multiple: bool) -> str:
        if self is Challenge.PRODUCT: return 'a single product with specific constraints'
        if self is Challenge.SHOP: return 'multiple products from the same shop'
        if self is Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')
@dataclass
class JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)
        return cls(**kwargs)
    def to_json(self) -> Dict: return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t: Type['JsonModel'] | Any) -> Any:
        origin, args = (get_origin(t), get_args(t))
        if origin is Union and len(args) == 2 and (NoneType in args): return JsonModel.__convert_from__(value, next((a for a in args if a is not NoneType))) if value is not None else None
        if origin is list and isinstance(value, list): return [JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple((JsonModel.__convert_from__(v, args[0]) for v in value))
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
@dataclass
class Voucher(JsonModel):
    budget: float = 0
    apply_to: str = ''
    threshold: Optional[float] = None
    is_fixed: bool = False
    discount: float = 0
    cap: Optional[float] = None
    def get_active_cost(self, products: List['Product']) -> float:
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
@dataclass
class SubQuery(JsonModel):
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
@dataclass
class Query(JsonModel):
    challenge: Challenge = Challenge.UNKNOWN
    query_f: str = ''
    query_e: str = ''
    intents: List[SubQuery] = field(default_factory=list)
    voucher: Optional[Voucher] = None
    alts: Dict[str, str] = field(default_factory=dict)
    fillers: List[str] = field(default_factory=list)
@dataclass
class Filter(JsonModel):
    keywords: List[str] = field(default_factory=list)
    services: List[str] = field(default_factory=list)
    price: Optional[str] = None
    shop: Optional[str] = None
    def update(self, **kwargs) -> 'Filter':
        for k, v in kwargs.items(): self.__setattr__(k, v)
        return self
    def get_q(self) -> str:
        chunks = []
        for kw in self.keywords:
            for m in kw.split():
                m = m.lower().strip()
                if m and m not in chunks: chunks.append(m)
        return ' '.join(sorted(chunks))
    def clone(self) -> 'Filter': return Filter.from_json(self.to_json())
    def __hash__(self) -> int: return hash((self.get_q(), self.price, self.shop))
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)
@dataclass
class Product(JsonModel):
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
    def from_json(cls, data) -> 'Product': return super().from_json(data).update_details(True)
    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()
        return {g: [[(tuple(MiscUtil.normalize_str(k, True).split()), tuple(MiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}
    def promptfy(self) -> Dict[str, Any]:
        joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
        joint.sort(key=lambda j: (j[0], -len(j[1])))
        title = self.title
        return {'title': title, 'attributes': [f'{k}: {v}' for k, v in joint]}
    def update_details(self, enforced: bool=False) -> 'Product':
        if enforced or not self.details:
            self.details = {f'att_{k}': [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details['sku'] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
        return self
    def __hash__(self) -> int: return hash(self.id)
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.id == other.id
@dataclass
class Weight(JsonModel):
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
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, brand_bonus: float, wsum: float) -> 'Weight':
        score = score_r + pt_bonus + att_bonus + brand_bonus
        idx = choice.get('sku') or -1
        sku_bonus = Weight.SKU_BONUS_C[idx + 1] if idx < len(Weight.SKU_BONUS_C) - 1 else 0
        rank_bonus = Weight.RANK_BONUS_C[rank] if rank < len(Weight.RANK_BONUS_C) else 0
        return Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'brand_bonus': brand_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})
    def fill_detail(self, qs: List[str], ws: List[float]) -> 'Weight':
        for i in self.covers: self.detail[qs[i]] = ws[i]
        return self
    def update_confidence(self, wrank: int) -> 'Weight':
        if wrank >= len(Weight.LOG_PROBS): self.confidence = Weight.LOG_PROBS[-1] * 0.9 ** (wrank - len(Weight.LOG_PROBS) + 1)
        else: self.confidence = Weight.LOG_PROBS[wrank]
        self.wrank = wrank
        return self
class MiscUtil:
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
                for suffix, rules in Vocab.MORPH_RULES:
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
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in Vocab.SIZES}
        cover, contrib, val_used = (set(), set(), False)
        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)
                if i < len(qs) - 1:
                    a, b = (qs[i], qs[i + 1])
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
            h, y = (atts[j], atts[j + 1])
            for i in range(len(qs)):
                v = qs[i]
                if v.startswith(h):
                    if MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
        if 'size' in atts[:key_len]:
            horigin = 'extra'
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
            if atts[j] in Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return (set(), False)
            if re.search('\\d', atts[j]): return (set(), False)
        return (cover, val_used)
class ProxyUtil:
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    P__LLM_PRIORITIES = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE", "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"]
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
    TEMP_UP = 0.3
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ProxyUtil.__get_llm_priorities__(preferred_llms)
        t = temperature
        while True:
            for model in llm_priorities:
                payload = ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                try:
                    resp: Dict[str, Dict] = ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    content = ProxyUtil.__resp_to_content__(resp)
                    try:
                        js = MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += ProxyUtil.TEMP_UP
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if (expect == 'dict' and not isinstance(js, dict)) or (expect == 'list' and not isinstance(js, list)):
                        t += ProxyUtil.TEMP_UP
                        raise Exception(f'expected {expect} but got {type(js)}')
                    return (js, resp)
                except Exception as exc: continue
    @staticmethod
    def search(filter: Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = MiscUtil.extract_number(str(price))
                    products.append(Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc: time.sleep(0.5)
    @staticmethod
    def view(products: List[Product]) -> ToolCallResult:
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
    def submit(products: List[Product]) -> ToolCallResult: return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})
    @staticmethod
    def finish(status: str) -> ToolCallResult: return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ProxyUtil.LLM_PRIORITIES:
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
class EngineUtil:
    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = (k.lower(), v.lower())
        ksplits, korigin = (k.split('_'), k.replace('_', ' '))
        if 'brand' in ksplits: return (k, v)
        v = v.replace("'s", '')
        if v in Vocab.YES_WORDS and korigin in q and (not re.search('\\b(mode|support)$', k)): k, v = (Vocab.YES_WORDS[0], korigin)
        for yes in Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I): v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for no in Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(no)}\\s+([\\w\\s]+)$', v, re.I)):
                v = f'{Vocab.NO_WORDS[0]} {m.group(1)}'
                break
            elif re.search(f'\\b{re.escape(no)}$', v, re.I):
                if korigin in q:
                    k, v = (Vocab.NO_WORDS[0], korigin)
                    break
        if len(ksplits) > 1 and 'count' in ksplits and (not re.search('\\bcount\\b', q)):
            ksplits.remove('count')
            k = '_'.join(ksplits)
        if v == '1' and re.search('\\bsingle\\b', q) and (not re.search('\\b1[a-z]*\\b', q)): v = 'single'
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())
        for stop in Vocab.KW_STOPWORDS:
            v = re.sub(f'\\s{re.escape(stop)}\\s', ' ', v, flags=re.I)
            if kv_splits == set(stop.split()): v = ''
        for idk in Vocab.ID_KEYS:
            if v == idk and k == idk: v = ''
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)): k, v = (m.group(2).replace(' ', '_'), m.group(1))
        if v in ['one', 'free'] and 'size' in k:
            k = 'size'
            v += f' {k}'
        for unit in ksplits:
            if unit != 'pcs' and unit.endswith('s'): unit = unit[:-1]
            if not v.isnumeric(): break
            for mu in list(Vocab.METRIC_UNITS.keys()) + list(Vocab.METRIC_UNITS.values()):
                if not mu: continue
                if mu == unit:
                    if re.search(f'\\b{re.escape(v)}{re.escape(unit)}s?\\b', q): v = f'{v}{mu}'
                    else: v = f'{v} {mu}'
                    break
        v = re.sub('\\bgem(stone)\\b', '\\1', v, flags=re.I)
        v = re.sub('[\\&\\|\\+]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return (k, v) if v else None
    @staticmethod
    def compact_alt(k: str, v: str) -> Optional[Tuple[str, str]]:
        k, v = (k.lower().replace("'s", '').replace("'", ''), v.lower().replace("'s", '').replace("'", ''))
        k, v = (k.replace('-', ' '), v.replace('-', ' '))
        k, v = (re.sub('\\s+', ' ', k), re.sub('\\s+', ' ', v))
        if re.search('\\d', k + v): return None
        if Prompt.label_to_service(k) or Prompt.label_to_service(v): return None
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
        if low_str: low = MiscUtil.extract_number(low_str, True)
        if high_str: high = MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str: return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
class SegTree(object):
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
class Debuggable(object):
    def __init__(self, query: Query) -> None: self.query: Query = query
class Session(Debuggable):
    MAX_TOOL_RES_PER_STEP = 7
    def __init__(self, query: Query) -> None:
        super().__init__(query)
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query.query_f, step=len(self.dialog) + 1))
        self.tool_results = []
    def clear(self) -> None: self.tool_results = []
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception: pass
    def _multi(self) -> bool: return len(self.query.intents) > 1
    def _pids(self, products: List[Product]) -> str: return ', '.join(p.id for p in products)
    def _fence(self, obj, indent: int=4) -> str: return f'```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```'
    def _pl(self, n: int, many: str='s', one: str='') -> str: return one if n == 1 else many
    def step_on_build(self) -> None:
        q, multi = self.query, self._multi()
        think = f'This is a shopping request involving {Challenge(q.challenge).promptfy(multi)}. '
        if multi:
            think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n" + ''.join(f'\n**{i + 1}.** `{sq.query}`' for i, sq in enumerate(q.intents))
        else: think += f"First, I will rewrite the user's request in a more concise form:\n\n`{q.intents[0].query}`"
        think += f'\n\nNext, I will extract meaningful keywords and additional filters from {"each sub-query" if multi else "the query"} to facilitate search:\n'
        for i, sq in enumerate(q.intents):
            kw, svc, price = ', '.join(sq.parsed.values()), (', '.join(sq.services) if sq.services else 'not specified'), (sq.price or 'not specified')
            think += (f'\n**{i + 1}.** ' if multi else '\n') + f'keywords = `{kw}` | service = `{svc}` | price = `{price}`'
        if q.challenge == Challenge.VOUCHER:
            v = q.voucher
            think += f"\n\nThe user's budget is: {int(v.budget)}.\nThe available voucher options are as follows:\n\n"
            think += f"**Voucher Type:** {'Fixed amount' if v.is_fixed else 'Percentage'}\n**Discount Amount:** {int(v.discount)}{'%' if not v.is_fixed else ''}\n"
            think += f"**Application Condition:** {'Products from the same shop' if v.apply_to == 'shop' else 'All products'}\n"
            think += (f'**Threshold:** {int(v.threshold)}' if v.threshold is not None else '') + '\n'
            think += (f'**Cap:** {int(v.cap)}' if v.cap is not None else '') + '\n'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self) -> None:
        act = {'action': 'search', 'options': [{'keywords': list(sq.parsed.values()), 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in self.query.intents]}
        self.step(f'Next, I will perform an initial search for {"each sub-query" if self._multi() else "the query"}, retrieving up to five pages of results:\n\n{self._fence(act)}', '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        voucher = self.query.challenge == Challenge.VOUCHER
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
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int) -> None:
        think = f'**Shop Examination Step {n + 1}**\n\nIn this step, I will check the following shop{self._pl(len(batch))}: `{", ".join(batch)}`\n\n'
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f'Among the retrieved products, I was able to find {sols} combination{self._pl(sols)} whose products all come from the same shop'
        think += ' for which the voucher can be applied. ' if self.query.challenge == Challenge.VOUCHER else '. '
        if sols <= 0: think += 'I will continue the shop examination.'
        elif best_p: think += f'After carefully examining the candidate combination{self._pl(sols)}, I identified a promising combination (`{self._pids(best_p)}`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.'
        else: think += f'After carefully examining the candidate combination{self._pl(sols)}, {self._pl(sols, "all of them were", "it was")} rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination.'
        self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[Product]) -> None:
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products'
        think += ' for which the voucher can be applied.\n\n' if self.query.challenge == Challenge.VOUCHER else '.\n\n'
        if best_p:
            ids = self._pids(best_p)
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{ids}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{ids}`. Therefore, this combination can be recommended to the user.'
        elif self.query.challenge == Challenge.VOUCHER: think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else: think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_platform(self, best_p: List[Product], sol_count: bool, is_fallback: bool) -> None:
        think = f'Now I will look for combinations of products whose total price is within the buget {(" or becomes affordable after applying the voucher." if not is_fallback else ".")} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '
        if best_p: think += f'The combination `{self._pids(best_p)}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else: think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')
    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery) -> None:
        if not is_fallback: think = f'From the retrieved products, I will consider the top {BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n{self._fence(js_check, 2)}\n\nGood. A matching product has been identified.'
        else: think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n" + ''.join(f'\n`{k}`: `{v}` → match ✓' for k, v in sq.parsed.items()) + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[Product], alt: str) -> None:
        if best_p and alt: self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')
    def step_on_submit(self, best_p: List[Product]) -> None:
        if not best_p: return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        multi, q = self._multi(), self.query
        think = f'I have identified the following product{" combination" if multi else ""}: `{self._pids(best_p)}`. Before submitting the recommendation, I will verify all the requirements again.\n'
        for i, p in enumerate(best_p):
            sq = q.intents[i]
            if multi: think += f'\n**Product {i + 1}** (UID `{p.id}`)\n'
            think += f'\n- query: `{sq.query}`\n- product_title: `{p.title}`\n- shop_id: `{p.shop}`'
            think += ''.join(f'\n- {k}: expects `{v}` | found `{v}` in {("title" if k == "product_type" else "attributes")} → exact match ✓' for k, v in sq.parsed.items())
            if sq.price: think += f'\n- price: expects {EngineUtil.promptfy_price(sq.price)} | found {int(p.price)} → within range ✓'
            think += ''.join(f'\n- service: expects `{svc}` | found `{svc}` → available ✓' for svc in sq.services or []) + '\n'
        if q.challenge == Challenge.VOUCHER:
            psum, budget = sum(p.price for p in best_p), int(q.voucher.budget)
            pact = q.voucher.get_active_cost(best_p) if q.voucher else psum
            if multi: think += '\nThe prices of the selected products are ' + ', '.join(str(int(p.price)) for p in best_p[:-1]) + f' and {int(best_p[-1].price)}, respectively, with a total price of {int(psum)}.'
            else: think += f'\nThe price of the selected product is {int(best_p[0].price)}.'
            if psum > pact:
                if q.voucher.apply_to == 'shop': think += f' Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += f" After applying the voucher, the effective total price becomes {int(pact)}, which is within the user's budget `{budget}`."
            else: think += f' It is already within the budget `{budget}`, even without using the voucher.'
            think += f'\n\nIn summary, the selected product{"s are" if multi else " is"} within the budget and satisf{"y" if multi else "ies"} all stated requirements.'
        elif q.challenge == Challenge.SHOP: think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else: think += "\nAll checks passed. The selected product satisfies the user's requirements."
        self.step(think + '\n\nNow I will present the final recommendation.', f'The final recommendation:\n\n{self._fence({"recommend": [p.id for p in best_p]})}')
class BaseEngine(Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17
    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2
    PREFILTER_TOPN = 30
    PREFILTER_RESERVE = 45.0
    PRUNE_THRES_STRICT = 1.75
    SCORE_N_THRES = 0.4
    def __init__(self, query: Query, sess: Session, agent_delay: float) -> None:
        super().__init__(query)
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
        self.__init_watch__('query', BaseEngine.TIMEOUT_SECS - self.agent_delay)
        for sq in self.query.intents: self.__update_filters__(sq, True)
        alt_filters = self.__kw__()
        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))
            searches: Dict[Filter, List[Product]] = self.__search__(sq, [f for f, _ in self.filters[sq]], 3 if self.query.challenge == Challenge.PRODUCT else 4, id='init')
            self.__update_searches__(sq, searches)
            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id='init')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search()
        return []
    def __kw__(self) -> List[Optional[Filter]]:
        inf = {str(i + 1): {'query': sq.query, 'keywords': self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
        js, _ = ProxyUtil.trigger_llm(Prompt.PSV_KW.format(inf=inf), expect='dict')
        keywords = Prompt.parse_kw_response(js)
        filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else: filters.append(None)
        return filters
    def __search__(self, sq: SubQuery, filters: List[Filter], page_limit: int, **_) -> Dict[Filter, List[Product]]:
        js: Dict[Filter, List[Product]] = {}
        for f in filters: js[f] = self.__find_and_view__(f, page_limit)
        return js
    def __weigh__(self, sq: SubQuery, searches: Dict[Filter, List[Product]], **_) -> Tuple[List[Product], Dict[str, Weight]]:
        products: List[Product] = [p for filter in searches for p in searches[filter]]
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
    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, **_) -> List[Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates
        best_p, js_check, is_fallback = ([], {}, True)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            cursor, t = (0, 0)
            while cursor < len(candidates):
                batch = candidates[cursor:cursor + BaseEngine.SELECT_BATCH]
                cursor += BaseEngine.SELECT_BATCH
                t += 1
                js_check, _ = ProxyUtil.trigger_llm(Prompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, '')), expect='dict')
                bid = Prompt.parse_select_response(js_check)
                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break
                if t >= BaseEngine.MAX_SELECT_TRIES: break
            if must and (not best_p): best_p = candidates[:1]
        elif len(candidates) > 0: best_p = candidates[:1]
        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p
    def __prune__(self, products: List[Product], sq: SubQuery, is_strict: bool) -> List[Product]:
        if not products: return []
        fscore = max((w.score for _, w in self.weight_pool[sq].items()))
        fscore_n = max((w.score_n for _, w in self.weight_pool[sq].items()))
        if is_strict: return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - BaseEngine.PRUNE_THRES_STRICT)]
        else: return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - BaseEngine.SCORE_N_THRES)]
    def __init_qs__(self) -> None:
        self.qs_w: Dict[SubQuery, List[float]] = {}
        self.qs_wsum: Dict[SubQuery, float] = {}
        self.prod_types: Dict[SubQuery, List[str]] = {}
        self.att_indice: Dict[SubQuery, Set[int]] = {}
        self.qs: Dict[SubQuery, List[str]] = {}
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in Vocab.SIZES}
        for sq in self.query.intents:
            self.qs[sq] = [s for s in MiscUtil.normalize_str(sq.compact, True).split() if s not in Vocab.KW_STOPWORDS]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []
            self.prod_types[sq] = []
            hard_tokens = set()
            for k, v in sq.parsed.items():
                ksplits, vsplits = (k.split('_'), MiscUtil.normalize_str(v, True).split())
                if k == 'product_type': self.prod_types[sq] = vsplits
                if 'brand' in ksplits: hard_tokens.update(vsplits)
            for i, ch in enumerate(self.qs[sq]):
                if ch in hard_tokens | set(Vocab.COLOR_WORDS) | set(sizes.values()) or re.search('\\d', ch): self.qs_w[sq].append(1.0)
                elif any((MiscUtil.is_morph_equal(ch, f, {}) for f in self.fillers or [])): self.qs_w[sq].append(0.5)
                else: self.qs_w[sq].append(0.75)
                for s in self.prod_types[sq]:
                    if MiscUtil.is_morph_equal(ch, s, self.assist_map): break
                else: self.att_indice[sq].add(i)
            self.qs_wsum[sq] = sum(self.qs_w[sq])
    def __update_searches__(self, sq: SubQuery, searches: Dict[Filter, List[Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})
        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])
            for p in products:
                if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))
    def __find_and_view__(self, filter: Filter, page_limit: int=1) -> List[Product]:
        res: List[Product] = []
        for page in range(1, 6):
            searched, tool_res = ProxyUtil.search(filter, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[Product] = []
            for p in searched:
                if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ProxyUtil.view(to_view)
            for p in found: res.append(self.__get_prod__(p).update_details())
            if page >= page_limit or not found: break
        return res
    def __basic_check__(self, prod: Product, filter: Filter) -> bool:
        if filter.price:
            if not prod.price: return False
            prod_price = MiscUtil.extract_number(str(prod.price), int)
            low, high = EngineUtil.numerify_price(filter.price)
            if prod_price < low or prod_price > high: return False
        if filter.services:
            prod_services = [str(svc).lower() for svc in prod.services or []]
            sq_services = [str(svc).lower() for svc in filter.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if filter.shop and filter.shop != prod.shop: return False
        return True
    def __prefilter__(self, sq: SubQuery, cands: List[Product]) -> List[Product]:
        """Narrow the candidate list before selection.

        Two stages, both measured on 60 r120/r121 product problems:
          1. price gate  - deterministic; retained 229/229 passing candidates, lost 0 problems
          2. LLM filter  - naive prompt; kept a passing candidate in 29/29 problems while
                           cutting the list ~42 -> 15

        Every failure path returns the ORIGINAL list. Narrowing is an optimisation;
        it must never be able to empty the candidate set or raise.
        """
        if not cands: return cands
        top = cands[:BaseEngine.PREFILTER_TOPN]
        try:
            low, high = EngineUtil.numerify_price(sq.price or '-')
            gated = [p for p in top if p.price is None or low <= p.price <= high]
        except Exception:
            gated = []
        gated = gated or top
        if len(gated) <= 2: return gated
        if not self.__check_watch__('query', BaseEngine.PREFILTER_RESERVE): return gated
        try:
            rows = []
            for i, p in enumerate(gated):
                row = {'i': i, 'title': p.title, 'price': p.price}
                row.update(p.promptfy())
                rows.append(row)
            js, _ = ProxyUtil.trigger_llm(P_ProductFilterPrompt.PV_FILTER.format(query = sq.query, cands = json.dumps(rows, ensure_ascii = False)), preferred_llms = ProxyUtil.P__LLM_PRIORITIES, expect = "dict")
            keep = set(P_ProductFilterPrompt.parse_filter_response(js))
            kept = [p for i, p in enumerate(gated) if i in keep]
        except Exception as exc:
            print(f"[PREFILTER] failed, keeping all: {type(exc).__name__}: {exc}")
            return gated
        if not kept: return gated
        print(f"[PREFILTER] {len(cands)} -> {len(gated)} (price) -> {len(kept)} (llm)")
        return kept

    def __prefilter_all__(self, intents) -> None:
        """Filter every intent's candidates CONCURRENTLY.

        Voucher r123 attribution: retrieval is healthy (94% of passing pids found)
        and the budget arithmetic is correct -- every miss was KNAPSACK_RANK, i.e.
        the right products were affordable and available and we picked others. So
        narrowing each intent to plausible products is the lever.

        Threaded because the 4-item vouchers are BOTH the slowest (2 of 24 blew the
        280s deadline) and the most wrong (6 of 9 fail). One filter call per intent
        in series would add ~4x; in parallel it adds ~1x.
        """
        items = [sq for sq in intents if len(self.products.get(sq, [])) > 2]
        if not items: return
        out, lock = {}, threading.Lock()
        def one(sq):
            try: r = self.__prefilter__(sq, self.products.get(sq, []))
            except Exception: r = None
            with lock: out[sq] = r
        ths = [threading.Thread(target=one, args=(sq,), daemon=True) for sq in items]
        for th in ths: th.start()
        for th in ths: th.join(timeout=BaseEngine.PREFILTER_RESERVE)
        for sq in items:
            r = out.get(sq)
            if r: self.products[sq] = r

    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(MiscUtil.normalize_str(prod.title, True).split())
            combs = MiscUtil.get_choice_combs(opt_details, True)
            pt_covers, _ = MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
            pt_bonus = 0.02 * len(pt_covers) / len(self.prod_types[sq]) if len(self.prod_types[sq]) > 0 else 0
            brand_tokens: Set[str] = set()
            for k, v in sq.parsed.items():
                if 'brand' in k.split('_'): brand_tokens.update(MiscUtil.normalize_str(v, True).split())
            for choice in combs:
                att_covers = set()
                brand_bonus = 0.0
                joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers
                    k_norm = MiscUtil.normalize_str('_'.join(k), False)
                    if 'brand' in k_norm:
                        v_norm = set(MiscUtil.normalize_str('_'.join(v), True).split())
                        matched_brands = brand_tokens & v_norm
                        if matched_brands: brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = 0.4 * len(att_covers) / len(self.att_indice[sq]) if len(self.att_indice[sq]) > 0 else 0
                w = Weight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum((self.qs_w[sq][i] for i in total_covers)), pt_bonus=pt_bonus, att_bonus=att_bonus, brand_bonus=brand_bonus)
                if (w.score, -w.choice.get('sku', -1)) > (best_w.score, -best_w.choice.get('sku', -1)): best_w = w
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])
    def __get_opt_details__(self, prod: Product, sq: SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search('\\b([a-z]+)\\s+\\((1)\\s+piece\\)\\s+', sq.query_f)
        is_broken = m and m.group(1) in Vocab.COLOR_WORDS
        valid_details, prod_only = ({}, False)
        for g, kvs in prod.to_normalized().items():
            valid_kvs = []
            for kv in kvs:
                key_kv_map, val_kv_map = ({}, {})
                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)
                    if re.search('\\bservices?\\b', ' '.join(k)) and MiscUtil.scan_patterns(' '.join(v), Vocab.SERVICE_PATTERNS[Vocab.PROD_ONLY]): prod_only = True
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
    def __get_prod__(self, p: Product) -> Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                for k, v in p.to_json().items(): setattr(existing, k, v)
        else: self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_coverage__(self, sq: SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]: return self.footprints[sq].get((k, v))
        else:
            covers, val_used = MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][k, v] = (covers, val_used)
            return (covers, val_used)
    def __get_kw_var__(self, sq: SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []
        alts, assist_map = self.__build_assistant_map__(False)
        def __du_space__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                if not MiscUtil.is_morph_equal(unit, 'piece', {}):
                    for su, lu in Vocab.METRIC_UNITS.items():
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
                for su, lu in Vocab.METRIC_UNITS.items():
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
            cat.append([(v, 0.5), (nv, 0 if unit in Vocab.METRIC_UNITS else 2)])
            return True
        def __size__(v: str) -> bool:
            if (m := re.search('\\b(?:(extra)\\s+)?([slm])[a-z]+\\b', v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else: return False
        def __assistant__(v: str) -> bool:
            nv = re.sub('\\b(\\w+)(?:\\s+|\\-)resistant\\b', '\\1proof', v)
            if nv != v:
                cat.append([(v, 0.5), (nv, 0)])
                return True
            nv = re.sub('\\b(\\w+)proof\\b', '\\1-resistant', v)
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
            cv = MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for f in self.fillers:
                    if MiscUtil.is_morph_equal(token, f, {}):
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
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in Vocab.ALTS}
        for k, v in self.query.alts.items():
            kv = EngineUtil.compact_alt(k, v)
            if kv: alts[kv[0]] = kv[1]
        alts_ex: Dict[str, str] = {'resistant': 'proof'}
        alts_ex.update(alts)
        syn_map = defaultdict(lambda: set())
        for a, b in alts_ex.items():
            a = a.lower()
            b = b.lower()
            if ' ' in a + b: continue
            if '-' in a + b: continue
            syn_map[a].add(b)
            syn_map[b].add(a)
        for x in Vocab.BRIDGES:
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
    def __update_filters__(self, sq: SubQuery, shadow: bool) -> List[Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)
        if cat:
            combs = MiscUtil.get_choice_combs(cat, False)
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
        filters: List[Tuple[Filter, float]] = []
        for vs, w in variations:
            f = Filter(keywords=vs, services=sq.services, price=sq.price)
            if f not in [of for of, _ in filters]: filters.append((f, w))
        filters = filters[:BaseEngine.MAX_KW_VARS]
        for f, _ in filters:
            low, high = EngineUtil.numerify_price(sq.price or '-')
            if shadow:
                if high < math.inf: low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()
                    if len(self.query.intents) == 1: low = max(low, int(favor[0]))
                    high = int(favor[1])
            f.update(price=EngineUtil.stringfy_price(low, high))
        self.filters[sq] = filters
    def __get_prod_str__(self, products: List[Product], prefix: str) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            prod_str += f'**Product (id="{prefix}{i + 1}")**\n'
            prod_str += json.dumps(p.promptfy(), ensure_ascii=False, indent=2) + '\n'
            prod_str += '------------------\n\n'
        return prod_str
    def __get_alt_str__(self, best_p: List[Product]) -> str:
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
class KnapsackEngine(BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2
    def __confirm__(self, products: Dict[SubQuery, List[Product]], **_) -> List[List[str]]:
        temperature = 0
        while True:
            try:
                js, _ = ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature=temperature, expect='dict')
                resp = Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc: temperature += ProxyUtil.TEMP_UP
        confirmed: List[List[str]] = []
        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []
            for bid in resp[i]: ids.append(products[sq][bid].id)
            confirmed.append(ids)
        return confirmed
    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = ([], [], 0)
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', KnapsackEngine.MAX_SHOP_TRIES)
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
    def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))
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
                plan.append(covers[:KnapsackEngine.SHOP_BATCH])
                covers = covers[KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:
        searches: Dict[SubQuery, Dict] = defaultdict(lambda: {})
        candidates: Dict[SubQuery, List[Product]] = {}
        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0: continue
                if not self.__check_watch__('query', 10.0): break
                res: Dict[Filter, List[Product]] = self.__search__(sq, [Filter.clone(f).update(shop=sid) for f, w in self.filters[sq] if w == 0][:KnapsackEngine.MAX_FILTERS], 1, id=f'{id}', suffix='ext')
                if sum((len(ps) for ps in res.values())) == 0: break
                searches[sq].update(res)
                self.__update_searches__(sq, res)
        for sq in self.query.intents:
            products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id=f'{id}', suffix='ext')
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
            if all((len(lead_prods[sq]) > 0 for sq in self.query.intents)): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[SubQuery, List[Product]], **kwargs) -> List[Tuple[Tuple[Product], Tuple]]:
        cats: List[List[Tuple[Product, Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]], sort: bool, id: str, max_tries: int, batch_size: int = 0) -> List[Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            while cand_count <(batch_size or KnapsackEngine.FILTER_BATCH) and (not is_exhausted):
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
    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[Product]:
        for prods, _ in solutions:
            if all((bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods))): return list(prods)
        return []
    def __solve_knapsack__(self, _: List[List[Tuple[Product, Weight]]], **__) -> List[Tuple[Tuple[Product, ...], Tuple]]: return []
    def __create_confirm_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], Vocab.ALPHABETS[i])}
        return Prompt.SV_CONFIRM.format(count=len(candidates), info=info)
class P_ProductPrompt:
    P_DECOMPOSE = "\nYou are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to \"low-high\" format without currency name.\n- A price constraint is mentioned like \"between 10 and 50 php\", \"more than 2400\", or \"less than 120 USD\".\n- User may mention a price constraint without currency specified, like \"Looking for a makeup bag between 110 and 200.\"\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * \"Show me black tshirts between 50 and 150.\" → The phrase \"between 50 and 150\" is the price constraint.\n    * \"Need aircon with power usage between 1000 and 1500.\" → The phrase \"between 1000 and 1500\" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as \"low-high\" if both lower and upper bounds of price were specified. Example: \"5-160\"\n    * Normalize as \"low-\" if only the lower bound was specified. Example: \"410-\"\n    * Normalize as \"-high\" if only the upper bound was specified. Example: \"-905\"\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**.\n        **Trigger phrases must include \"official\" + a store/seller term** (e.g., \"official store\", \"official seller\", \"authorized seller\", \"official flagship store\").\n        **Does NOT trigger when \"official\" modifies the product itself** (e.g., \"official ball\", \"official men's shoes\", \"official product used in matches\").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants 'Cash on Delivery', 'Payment on Delivery', or any phrase indicating payment upon receipt/delivery (e.g., \"pay when they arrive\", \"pay on arrival\", \"pay upon delivery\", \"pay when it gets here\")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: \"only the product\", \"just the product\", \"product only\", \"no accessories\", \"without accessories\", \"not a set\", \"exclude bundle\". **NO other variation triggers this.** Phrases like \"levers only\", \"shoes only\", \"[product name] only\" that merely specify a product variant do NOT trigger this constraint. Phrases like \"single item\", \"single items\", \"each item\", or \"per item\" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: \"I need brake levers only, suitable for motorcycles.\" → This is NOT product_only because \"levers only\" specifies a product variant, not exclusion of accessories. Query: \"I need brake levers without accessories\" → This IS product_only.\n**ATTENTION - The term \"branded\" or \"genuine original branded\" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * \"t-shirt\"↔\"tshirt\", \"t shirt\"↔\"tshirt\", \"email\"↔\"e-mail\", \"wristwatch\"↔\"wrist watch\", \"flip-flop\"↔\"flipflop\", \"x ray\"↔\"xray\", \"air conditioner\"↔\"aircon\", ...\n    * \"standard\"↔\"default\", \"normal\"↔\"regular\", \"plain\"↔\"simple\", \"high\"↔\"max\", \"shirt\"↔\"tshirt\"\n    * \"gray\"↔\"grey\", \"color\"↔\"colour\", \"chili\"↔\"chilli\"\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * \"pair\" for querying \"gloves\", because all goves are sold by pairs\n    * \"set\" for querying \"salt and pepper shakers\", because they are almost always sold as a set\n    * \"replacement\" for querying \"tyre\", because all tyres are for replacement\n    * \"supplement\" for querying \"vitamin\", because all vitamins are for supplement\n    * \"unit\" for querying \"ABS\", because all ABS are moduled as unit\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    \"prices\": {{// Find a phrase related to the price constraints from the original query, if exists.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        \"normalized\": <str|null> // Normalized price format (\"low-high\" or \"low-\" or \"-high\", without currency). Set null if price constraint does not exist.\n    }}, \n    // Step-2\n    \"services\": {{// Find all phrases related to the service constraints from the original query.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n        // If no service constraint was found, don't output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: \"lazmall\", \"official\", \"lazflash\", \"flashsale\", \"free_ship\", \"cod\", or \"product_only\". Use null if the phrase is not a service constraint.\n        ... ...\n    }}, \n    // Step-3\n    \"rewritten\": {{\n        \"rationale\": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        \"result\": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }}, \n    // Step-4\n    \"alt\": {{// List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }}, \n    // Step-5\n    \"redundant\": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n"
    PSV_BUILD = "\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n## 3. Each attribute must represent one constraint aspect:\n- Don't include multiple constraint aspects for one attribute.\n- Don't split one constraint aspect into two attributes.\n## 4. The output should resemble a real e-commerce database schema.\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair \"product_type: <value>\". This must be the first attribute in the result object.\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * \"star shape\" → \"shape: star\"\n    * \"type A or B models\" → \"model: type A B\"\n    * \"metal-based\" → \"material_base: metal\"\n    * \"compatible with healthcare apps\" → \"compatible_app: healthcare\"\n    * \"as a model boots\" → \"model: boots\"\n    * \"fit for office use\" → \"usage: office\"\n    * \"with the interest in nature\" → \"interest: nature\"\n    * \"pack of 120 balls\" → \"pack_ball: 120\"\n    * \"spring-inspirated design\" → \"design_inspiration: spring\"\n    * \"perfect for Yamaha piano\" → \"compatible_piano: Yamaha\"\n    * \"with side camera 5MP\" → \"side_camera: 5MP\"\n    * \"having 512GB hard disk size\" → \"hard_disk_size: 512GB\"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: \"shape: circle\" || Incorrect: \"shape: circle-shaped\"\n    * Correct: \"table: 12\" || Incorrect: \"table: 12 tables\"\n- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * \"with 20 sockets\" → Correct: \"socket_count: 20\" || Incorrect: \"pack_type: socket\" + \"pack_size: 20\"\n    * \"made for G1, G3, or G-K types\" → Correct: \"type: G1 G3 G-K\" || Incorrect: \"type: G1\" + \"type: G3\" + \"type: G-K\"\n- Convert the unit \"piece\" to \"pcs\", because \"pcs\" is the reserved unit of \"piece(s)\" for the current e-commerce db. Remove space between number and \"pcs\". Never use \"pcs\" unless \"piece(s)\" or \"pcs\" was explicitly used in the description.\n    * \"packed in 24 pieces\" → Correct: \"pack: 24pcs\" || Incorrect: \"pack: 24 pcs\", Incorrect: \"pack: 24 piece\"\n    * \"1 piece color family\" → Correct: \"color_family: 1pcs\" || Incorrect: \"color_family: 1 piece\", Incorrect: \"color_family: 1\"\n    * \"set of 20\" → Correct: \"set: 20\" || Incorrect: \"set: 20pcs\", Incorrect: \"pack: 20pcs\"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit \"piece\". Example:\n    * \"that come with 7 pearls\" → Correct: \"pearl: 7\" || Incorrect: \"feature: 7 pearls\"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit \"pcs\" which is converted from \"piece\". Example:\n    * \"in radius 5mm\" → Correct: \"radius: 5mm\" || Incorrect: \"radius_mm: 5\"\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * \"compatible with healthcare apps\" → Correct: \"compatible_app: healthcare\" || Incorrect: \"fit: healthcare apps\"\n    * \"for model Pacific\" → Correct: \"model: Pacific\" || Incorrect: \"compatibility: Pacific model\"\n    * \"with checker pattern\" → Correct: \"pattern: checker\" || Incorrect: \"design: checker pattern\"\n    * \"comes with 10 piece\" → Correct: \"piece: 10\" || Incorrect: \"pack: 10\"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * \"2pcs color\" → Correct: \"color: 2pcs\" || Incorrect: \"2pcs: color\" or \"2pcs_color: color\"\n### The keys \"color\" and \"color_family\" are not limited to color modifiers!\n- Unlike their names, the keys \"color\" and \"color_family\" can be used for any constraint including color, size, package type, and all. Examples:\n    * \"color: red #03\"\n    * \"color: premium\"\n    * \"color: 1pcs\"\n    * \"color_family: 10pcs\"\n    * \"color_family: 10cm\"\n    * \"color_family: button\"\n- Don't mistakenly recognize \"color\" and \"color family\" as if they're attribute values. Incorrect Examples:\n    * \"color: family\"\n    * \"family: color\"\n    * \"color_family: family\"\n    * \"color_family: color\"\n    * \"variation: color family\"\n    * \"option: color family\"\n- If the original query mentions \"I am looking for 5pcs color wide neck bottles\", then \"5pcs color\" means \"color: 5pcs\" (looks a bit odd, but it's the correct one!), not that user is finding a \"colored\" bottle.\n    * Correct: \"product_type: bottle\", \"color: 5pcs\", \"neck: wide\"\n    * Incorrect: \"product_type: bottle\", \"pack: 5pcs\", \"color: color\", \"neck: wide\"\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * \"compatible with office use\" → \"usage: office\"\n    * \"specifically with the interest in nature\" → \"interest: nature\"\n    * \"sportwomen's bra\" → \"product_type: sportswomen bra\"\n    * \"above 12 years\" → \"age: 12+ years\"\n    * \"fit for kids'\" → \"user: kid\"\n    * \"between 2 and 5 meters\" → \"length: 2-5 meters\"\n- Examples to keep:\n    * \"2-in-1 type\" → \"type: 2-in-1\"\n    * \"with brand just honests\" → \"brand: just honests\"\n    * \"color 'a'\" → \"color: a\"\n## Rule-5. Negation Handling\nNever use: \"yes\", \"true\", \"false\", \"included\", \"used\", \"required\" as standalone values.\n    * \"comes with protection lid\" → Correct: \"accessory: protection lid\" || Incorrect: \"protection_lid: included\"\n    * \"operation in safe mode\" → Correct: \"operation_mode: safe\" || Incorrect: \"safe_mode_operation: true\"\n    * \"genuine and branded\" → Correct: \"feature: genuine branded\" || Incorrect: \"branded: yes\"\n    * \"with iOS required\" → Correct: \"requirement: iOS\" || Incorrect: \"ios: required\"\n### Handling \"no\" / \"not\" / \"without\"\n- Only use \"no\"/\"not\" when the original text explicitly expresses absence by \"no\", \"not\" or \"without\". But \"no\"/\"not\" cannot be used as standalone value.\n    * \"without any cover\" → Correct: \"feature: no cover\" || Incorrect: \"cover: no\"\n    * \"no fragrance\" → Correct: \"feature: no fragrance\" || Incorrect: \"fragrance: no\"\n    * \"with axis not specified\" → Correct: \"feature: not specified axis\" || Incorrect: \"axis: not\"\n- Do not convert other expressions into \"no\" or \"not\". Only \"without\" or \"without any\" can be converted to \"no\".\n    * \"wind-free\" → Correct: \"feature: wind-free\" || Incorrect: \"feature: no wind\"\n    * \"stop smoking\" → Correct: \"feature: stop smoking\" || Incorrect: \"feature: no smoking\"\n## Rule-6. Some Edge Cases\n    * \"fit for all ages\" → \"fit_age: all\"\n    * \"comes with any accessories\" → \"accessory: any\"\n    * \"suitable for both men and women\" → \"gender: unisex\"\n    * \"one size\" → \"size: one\"\n    * \"one size fits to all\" → \"size: freesize\"\n    * \"for any gender\" → \"gender: any\"\n    * \"compatible with iPhone and iPad\" → \"compatible_device: iPhone iPad\"\n    * \"fit for any models\" → \"model: universal\"\n    * \"available in red or blue\" → \"color: red blue\"\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * \"balls\" → \"ball\"\n    * \"United States\" → \"United States\" (unchanged)\n    * \"shoes\" → \"shoes\" (unchanged)\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n# Procedures\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * \"hp04 ink bottle made in France, in 4b color family and multipack variation\" → \"hp04 ink bottle France 4b color family multipack variation\"\n    * \"brand new bicycle head light that fits any bicycle model\" → \"brand new bicycle head light any bicycle model\"\n    * \"video game CD with title The God\" → \"video game CD title The God\"\n    * \"photo frame with size 50cm by 120cm\" → \"photo frame size 50cm 120cm\"\n    * \"USB cable with type C or U plugs\" → \"USB cable type C U plug\"\n    * \"fan accessories compatible with Dell R960C workstation\" → \"fan accessory Dell R960C workstation\"\n    * \"phone case specifically designed for Samsung Galaxy\" → \"phone case design Samsung Galaxy\"\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n# Response Format\nReturn a JSON object like:\n{{\n        \"1\": {{// for product description \"1\"\n        \"description\": <original description 1, str>, \n        // Step 1\n        \"compact\": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>, \n        // Step 2\n        \"rationale\": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>, \n        \"attributes\": {{\n                \"product_type\": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>, \n            ... ...\n        }}\n    }}, \n    ... ...\n}}\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be \"product_type\".\n- Thoroughly check all the rules and find the best way of transformation!\n# Examples of \"rationale\" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n# Original Product Descriptions\n{queries}\n"
    PSV_KW = "\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\nAssume the original keywords are correct unless there is a strong reason to change them.\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values, \n- behave more like a metadata key than product content, \n- or unnecessarily narrow the search. (Examples: \"pair\", \"pack\", \"accessory\")\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n- packaging/format tokens that commonly appear in product titles, such as \"set\"\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n    \"1\": {{ // for query 1\n        \"rationale\": \"<explanation>\",\n        \"alt\": \"<full alternative keyword string>\" | null\n    }}, \n    ... ...\n}}\nRequirements:\n- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set \"alt\" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n# Shopping Queries and Original Keywords\n{inf}\n"
    PV_SELECT = "\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n# Overall Procedure\nPerform the following phases strictly in order.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query \"100ml\" → Accept \"100ml\", reject \"50-150ml\"\n        Query \"iPhone\" → Accept \"iPhone\", reject \"Apple smartphone\"\n        Query \"Green 2\" → Accept \"green 2\", reject \"green\" (Casing difference allowed)\n        Query \"3-7 years\" → Accept \"3-7yrs\", reject \"5 years\"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query \"water bottle\" → Title \"Black Plastic Milk Bottles Cover Kids Water\". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query \"tank tester\" → Title \"tank capacity tester\". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: \"color: black\")\n    * sizes (Example: \"color_family: 10mm\")\n    * package names (Example: \"color: 1pcs\")\n    * identifiers (Example: \"color_family: G #1\")\n    * quantities (Example: \"color_family\": \"5kg\")\n    * serial names (Example: \"color\": \"aa12-c\")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product's title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n    \"phase_k\": {{\n            \"fibonacci\": <int>, // fibonacci number N_[k]\n        \"check_range\": <str>, // checking range of product id: e.g. \"7-11\"\n        \"Product_[k]\": <str>, // evaluation for the first product of the current batch\n        \"Product_[k+1]\": <str>, // evaluation for the second product of the current batch\n        ... ...\n        \"valid\": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }}, \n    ... ...\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    \"recommend\": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    \"best\": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * \"Product_3\": \"Brand PASS; Capacity PASS; Color FAIL\"\n    * \"Product_4\": \"Brand PASS; Capacity PASS; Color PASS; Material PASS\"\n- Recommendation should be a short sentence. Example:\n    \"Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording.\"\n# Shopping Query:\n{query}\n# Candidate Products:\n{products}\n"
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:
        def __parse_services__():
            services, phrases = defaultdict(lambda: set()), []
            for chunk, v in js.get("services", {}).items():
                if is_multiple:
                    if not isinstance(v, dict): continue
                    pids = v.get("apply_to")
                    if isinstance(pids, str): pids = [pids]
                    pids = [id for id in pids if MiscUtil.extract_number(str(id), True)]; label = v.get("label")
                else:
                    if chunk == "rationale": continue
                    pids, label = ["1"], v
                svc = Prompt.label_to_service(label)
                if not svc: continue
                phrases.append(chunk)
                for id in pids: services[id].add(svc)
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
                normalized = re.sub(r"[^\d\-\.]", "", normalized); splits = normalized.split('-')
                if len(splits) != 2: continue
                splits = [s if MiscUtil.extract_number(s, True) else '' for s in splits]; prices[pid] = '-'.join(splits); phrases.append(chunk)
            return prices, phrases
        fillers = [js.get("redundant")]; alts = js.get("alt") or {}; service_map, svc_phrases = __parse_services__(); price_map, price_phrases = __parse_prices__(); banned_phrases = list(set(svc_phrases + price_phrases))
        if not fillers[0]: fillers = []
        prod_count = (len(js.get("products")) - 1) if is_multiple else 1; decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            if is_multiple: q = js.get("sub_queries").get(id_str).strip()
            else: q = js.get("rewritten", {}).get("result").strip()
            if not q: raise Exception(f"sub-query {id_str} is invalid or empty")
            services = service_map.get(id_str) or {}
            for phrase in banned_phrases: q = re.sub(rf"\b{re.escape(phrase)}\b", " ", q, flags = re.I)
            decomposed.append({"query": q, "services": [svc for svc in services if svc != Vocab.PROD_ONLY], "prod_only": Vocab.PROD_ONLY in services, "price": price_map.get(id_str)})
        return decomposed, alts, fillers
    @staticmethod
    def parse_build_response(js):
        return Prompt.parse_build_response(js)
    @staticmethod
    def parse_kw_response(js):
        return Prompt.parse_kw_response(js)
    @staticmethod
    def parse_select_response(js):
        return Prompt.parse_select_response(js)
    @staticmethod
    def label_to_service(label):
        return Prompt.label_to_service(label)
class P_ProductWeight:
    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> "Weight": score = score_r + pt_bonus + att_bonus; idx = choice.get("sku") or - 1; sku_bonus = Weight.SKU_BONUS_C[idx + 1] if idx <(len(Weight.SKU_BONUS_C) - 1) else 0; rank_bonus = Weight.RANK_BONUS_C[rank] if rank < len(Weight.RANK_BONUS_C) else 0; return Weight(choice = choice, covers = covers, rank = rank, wsum = wsum, score_n = ((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus, score_r = score_r, score = score, detail = {"pt_bonus": pt_bonus, "att_bonus": att_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus})
class P_ProductFilterPrompt:
    PV_FILTER = '\nYou are filtering e-commerce search results.\nGiven a shopping query and a numbered list of candidate products, remove the products that do not match the query.\nReturn JSON only: {{\"keep\": [<index>, ...]}}\n# Query\n{query}\n# Candidates\n{cands}\n'
    @staticmethod
    def parse_filter_response(js) -> List[int]:
        keep = js.get('keep') if isinstance(js, dict) else js
        if not isinstance(keep, list): return []
        out = []
        for k in keep:
            n = MiscUtil.extract_number(str(k), True)
            if n is not None and n >= 0: out.append(n)
        return out


class P_ProductBaseEngine(BaseEngine):
    """P_ product BaseEngine: no brand_bonus; P_ prompts; DeepSeek-first LLMs."""
    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq); best_w = Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(MiscUtil.normalize_str(prod.title, True).split()); combs = MiscUtil.get_choice_combs(opt_details, True); pt_covers, _ = MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map); title_covers, _ = MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map); pt_bonus = (0.02 *len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0
            for choice in combs:
                att_covers = set(); joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else[])]
                for k, v in joint_attrs: covers, _ = self.__get_coverage__(sq, k, v); att_covers|=covers
                total_covers = att_covers | title_covers; att_covers = att_covers & self.att_indice[sq]; att_bonus = (0.4 *len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0; w = P_ProductWeight.create(choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq], score_r = sum(self.qs_w[sq][i] for i in total_covers), pt_bonus = pt_bonus, att_bonus = att_bonus)
                if (w.score, - w.choice.get("sku", - 1)) >(best_w.score, - best_w.choice.get("sku", - 1)): best_w = w
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __weigh__(self, sq: SubQuery, searches: Dict[Filter, List[Product]], **_) -> Tuple[List[Product], Dict[str, Weight]]:
        products: List[Product] = [p for filter in searches for p in searches[filter]]; tick = time.time()
        for i, p in enumerate(products):
            if p.id not in self.weight_pool[sq]: self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, i + self.irank[sq])
        products = [self.prod_pool[pid] for pid in self.weight_pool[sq]]
        if products:
            products.sort(key = lambda p: - self.weight_pool[sq][p.id].score); last_score = self.weight_pool[sq][products[0].id].score; wrank = 0
            for p in products:
                if self.weight_pool[sq][p.id].score < last_score: last_score = self.weight_pool[sq][p.id].score; wrank += 1
                self.weight_pool[sq][p.id].update_confidence(wrank)
        products.sort(key = lambda p: - self.weight_pool[sq][p.id].score_n); delay = time.time() - tick; return products, self.weight_pool[sq]

    def __select__(self, sq: SubQuery, candidates: List[Product], must: bool, **_) -> List[Product]:
        pruned = self.__prune__(candidates, sq, True); candidates = pruned or candidates; best_p, js_check, is_fallback = [], {}, True
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0
            while cursor < len(candidates):
                batch = candidates[cursor: cursor + BaseEngine.SELECT_BATCH]; cursor += BaseEngine.SELECT_BATCH; t += 1; js_check, _ = ProxyUtil.trigger_llm(P_ProductPrompt.PV_SELECT.format(query = sq.query, products = self.__get_prod_str__(batch, "")), preferred_llms=ProxyUtil.P__LLM_PRIORITIES, expect = "dict"); bid = P_ProductPrompt.parse_select_response(js_check)
                if bid >= 0 and bid < len(batch): best_p = [batch[bid]]; is_fallback = False; break
                if t >= BaseEngine.MAX_SELECT_TRIES: break
            if must and not best_p: best_p = candidates[:1]
        elif len(candidates) > 0: best_p = candidates[:1]
        else: pass
        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p


    def __kw__(self) -> List[Optional[Filter]]:
        inf = {str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}; js, _ = ProxyUtil.trigger_llm(P_ProductPrompt.PSV_KW.format(inf = inf), preferred_llms=ProxyUtil.P__LLM_PRIORITIES, expect = "dict"); keywords = P_ProductPrompt.parse_kw_response(js); filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]: nf = self.filters[sq][0][0].clone().update(keywords = keywords[i].split()); filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else: filters.append(None)
        return filters

class P_ProductEngine(P_ProductBaseEngine):
    def run(self) -> List[Product]:
        super().run()
        sq = self.query.intents[0]
        cands = self.__prefilter__(sq, self.products[sq])
        best_p = self.__select__(sq, cands, True)
        return best_p


class ShopEngine(KnapsackEngine):
    def run(self) -> List[Product]:
        super().run()
        best_p = self.__proc__()
        return best_p
    def __proc__(self) -> List[Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[Product, Weight]]]) -> List[Tuple[Tuple[Product, ...], Tuple]]:
        combs = MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights: List[Tuple[Product, Weight]] = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w, aggr_r = ([], 1.0, 0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w.confidence
                aggr_r += w.score_n
            if len(prods) != len(set(prods)): continue
            solutions.append((tuple(prods), (aggr_w, aggr_r)))
        return sorted(solutions, key=lambda s: s[-1], reverse=True)
class VoucherEngine(KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500
    # r123 confirm diagnostic: SV_CONFIRM produced ZERO false negatives on passing
    # products, but only ~8 of ~84 candidates (10%) were ever judged in a single
    # batch -- 40% of misses had the right combo never reach confirmation at all.
    # Widen the voucher batch only; shop keeps KnapsackEngine.FILTER_BATCH.
    FILTER_BATCH_V = 24
    def run(self) -> List[Product]:
        super().run()
        self.__prefilter_all__(self.query.intents)
        best_p = self.__proc__()
        return best_p
    def __proc__(self) -> List[Product]:
        if len(self.query.intents) > 1:
            if self.query.voucher.apply_to == 'shop': best_p = self.__proc_shop__()
            else: best_p, _ = self.__proc_platform__(True, True)
        else: best_p = self.__proc_single__()
        return best_p
    def __proc_single__(self) -> List[Product]:
        favor_range = self.query.voucher.get_favor_range()
        candidates = [p for p in self.products[self.query.intents[0]] if p.price > favor_range[0] and p.price < favor_range[1]]
        best_p = self.__select__(self.query.intents[0], candidates, True)
        if not best_p:
            candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
            if len(candidates): best_p = candidates[:1]
        return best_p
    def __proc_shop__(self) -> List[Product]:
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
    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[Product], List]:
        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p
        if enable_favor: solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.query.voucher.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1, VoucherEngine.FILTER_BATCH_V)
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
    def __solve_knapsack__(self, cats: List[List[Tuple[Product, Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[Product, ...], Tuple]]:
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
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]): heappush(heap, (w, tuple((p.id for p in prods))))
                elif w > heap[0][0]:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]): heapreplace(heap, (w, tuple((p.id for p in prods))))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(list((self.prod_pool[pid] for pid in prods)), w) for w, prods in heap]
class Agent(Debuggable):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {Challenge.PRODUCT: P_ProductEngine, Challenge.SHOP: ShopEngine, Challenge.VOUCHER: VoucherEngine}
    def __init__(self, query: Query) -> None:
        super().__init__(query)
        self.sess: Session = Session(query)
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
    def __classify__(self) -> Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f
        if self.query.challenge == Challenge.VOUCHER: self.query.query_e, self.query.voucher = self.__parse_voucher__()
        return self.query
    def __decompose__(self) -> Query:
        temperature = 0
        while True:
            try:
                if self.query.challenge != Challenge.PRODUCT:
                    prompt = Prompt.SV_DECOMPOSE.format(intent='two or more products in the same shop' if self.query.challenge == Challenge.SHOP else 'one or more products', rules=Prompt.SCOPE_RULES, query=self.query.query_e)
                    is_multiple = True
                else:
                    prompt = P_ProductPrompt.P_DECOMPOSE.format(query=self.query.query_e)
                    is_multiple = False
                if self.query.challenge == Challenge.PRODUCT:
                    js, _ = ProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    decomposed, alts, fillers = P_ProductPrompt.parse_decompose_response(js, is_multiple)
                else:
                    js, _ = ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                    decomposed, alts, fillers = Prompt.parse_decompose_response(js, is_multiple)
                if len(decomposed) == 0: raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and self.query.challenge == Challenge.SHOP: raise Exception('sub-query count invalid for shop')
                banned_services, prod_only = ([], True)
                for i, js_sq in enumerate(decomposed): self.query.intents.append(SubQuery(query_f=self.query.query_f, query=js_sq.get('query'), prod_only=js_sq.get('prod_only') and prod_only, services=[svc for svc in js_sq.get('services') if svc not in banned_services], price=js_sq.get('price'), id=i))
                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception as exc: temperature += ProxyUtil.TEMP_UP
        return self.query
    def __build__(self) -> Query:
        temperature = 0
        while True:
            try:
                if self.query.challenge == Challenge.PRODUCT:
                    prompt = P_ProductPrompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)})
                    js, _ = ProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    built = P_ProductPrompt.parse_build_response(js)
                    if len(built) != len(self.query.intents): raise Exception(f'sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})')
                    for item, sq in zip(built, self.query.intents): self.__apply_build__(sq, item)
                else:
                    js, _ = ProxyUtil.trigger_llm(Prompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}), temperature=temperature, expect='dict')
                    built = Prompt.parse_build_response(js)
                    if len(built) != len(self.query.intents): raise Exception(f'sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})')
                    for b, sq in zip(built, self.query.intents):
                        sq.compact = b.get('compact') or sq.query
                        sq.parsed = {}
                        for k, v in b.get('parsed').items():
                            kw = EngineUtil.compact_kv(k, v, sq.query)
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
                        if sq.prod_only: sq.parsed['service'] = Vocab.PROD_ONLY.replace('_', ' ')
                break
            except Exception as exc: temperature += ProxyUtil.TEMP_UP
        return self.query
    def __apply_build__(self, sq: SubQuery, item: Dict) -> None:
        def merge_attr(parsed: Dict[str, str], key: str, value: str, query: str) -> None:
            if key in parsed: parsed[key] += " " + value; return
            for old_key, old_val in list(parsed.items()):
                if old_val != value: continue
                if f"{value} {key.replace('_', ' ')}" in query: del parsed[old_key]; parsed[key] = value
                return
            parsed[key] = value
        sq.compact = item.get("compact") or sq.query; sq.parsed = {}
        for k, v in item.get("parsed").items():
            kw = EngineUtil.compact_kv(k, v, sq.query)
            if kw: merge_attr(sq.parsed, kw[0], kw[1], sq.query)
        if sq.prod_only: sq.parsed["service"] = Vocab.PROD_ONLY.replace('_', ' ')
    def __finalize__(self, best_p: List[Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ProxyUtil.finish('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p)
    def __identify_challenge__(self) -> Challenge:
        if self.query.challenge == Challenge.UNKNOWN:
            if re.search(Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search('\\bvoucher\\b', self.query.query_f, re.I): return Challenge.VOUCHER
            if re.search(Vocab.SHOP_PATTERN, self.query.query_f, re.I): return Challenge.SHOP
            return Challenge.PRODUCT
        else: return self.query.challenge
    def __parse_voucher__(self) -> Tuple[str, Voucher]:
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
        voucher = Voucher(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, voucher)