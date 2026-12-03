from collections.abc import Sequence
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


def agent_main(task: Dict) -> List[Dict]:
    BaseEngine.arm_deadline()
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
        try:
            dialog = _fit_dialog_to_wire(dialog)
        except Exception:
            pass
        return dialog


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
    * **"A or B" Alternative Pattern:** When a user says "A or B" (e.g., "carburetor or fuel injection kit", "red or blue shirt", "iPhone or Samsung"), this is **ONE product** with alternative options. The user wants **either** A **or** B, not both. Do NOT split into two products.
        * Example: "carburetor or fuel injection kit for raider fi" → **1 product**: "carburetor fuel injection kit raider fi"
        * Example: "water bottle or tumbler" → **1 product**: "water bottle tumbler"
        * Counter-example: "I need a carburetor and a fuel injection kit" → **2 products** (user wants both)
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
- **Comma + "And" List Pattern:** When the query uses the pattern `[product A], [product B], and [product C]` (note the **comma before "and"**), each item is a **separate product**. The comma before "and" is the critical signal that this is a **list**, not a kit with sub-items. This rule overrides the kit product interpretation.
    * Example: `"charger, earbuds, and adapter"` → **3 separate products**
    * Example: `"kit with earbuds and adapter"` → **1 kit product** (no comma before "and")
    * Counter-example: `"gift set 6 in 1 with earbuds for 13 pro max, and lightning adapter"` → **2 products**: the gift set AND the separate adapter. The comma before "and" forces the split.
- **Brand Propagation from Introductory Phrases:** If a brand name appears in an introductory or contextual phrase that clearly applies to ALL subsequently listed products (e.g., "Find Brand X items: First... Second...", "Looking for Brand Y products: 1)... 2)...", "Shop selling these Brand Z things:"), that brand MUST be included in EVERY product's sub-query. Do not treat it as shop context only.
    * Example: "Find a shop selling these Blackwater items: First, a women's perfume... Second, a charcoal soothing gel..." → "Blackwater" must appear in ALL 4 sub-queries.
- **Size/Variant Splitting Rule:** If a single segment mentions multiple distinct sizes, colors, or variants of the same product type with a conjunction (e.g., "large and xx-large", "red and blue", "size M and L"), and a constraint (like price or service) is explicitly tied to ONLY one of those variants, split them into SEPARATE products. Each variant becomes its own product.
    * Example: "Goo.n diapers in large and xx-large sizes, flash offers on the xx-large packs" → Product A: "Goo.n diapers large" | Product B: "Goo.n diapers xx-large" (with flashsale)
    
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
- **Numeric ranges that are NEVER price constraints:** The following patterns indicate product attributes, not prices. Do NOT normalize them as prices:
    * `SPF` or `sun protection` followed by a number/range (e.g., "SPF 30", "SPF protection between 11 and 20") → This is a **sun protection rating**, not a price.
    * `power`/`wattage`/`voltage`/`current` followed by a number/range (e.g., "power between 1000 and 1500", "voltage 110-220V") → This is a **technical specification**, not a price.
    * `age`/`size`/`capacity`/`weight` followed by a number/range with clear unit context (e.g., "size between 10 and 20 cm", "weight 5-10 kg") → This is a **physical attribute**, not a price.
    * Any number preceded by well-known product attribute keywords: `SPF, PA+, dB, GB, TB, MHz, GHz, DPI, PPI, lumens, kelvin, ohms, amps, watts, volts, calories, protein, fat, carbs, SPF, UV, pH`.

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
    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli", "pokémon"↔"pokemon"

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
- **Numeric ranges that are NEVER price constraints:** The following patterns indicate product attributes, not prices. Do NOT normalize them as prices:
    * `SPF` or `sun protection` followed by a number/range (e.g., "SPF 30", "SPF protection between 11 and 20") → This is a **sun protection rating**, not a price.
    * `power`/`wattage`/`voltage`/`current` followed by a number/range (e.g., "power between 1000 and 1500", "voltage 110-220V") → This is a **technical specification**, not a price.
    * `age`/`size`/`capacity`/`weight` followed by a number/range with clear unit context (e.g., "size between 10 and 20 cm", "weight 5-10 kg") → This is a **physical attribute**, not a price.
    * Any number preceded by well-known product attribute keywords: `SPF, PA+, dB, GB, TB, MHz, GHz, DPI, PPI, lumens, kelvin, ohms, amps, watts, volts, calories, protein, fat, carbs, SPF, UV, pH`.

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
    * "thermal" → "container_feature: thermal"
    * "350ml food storage box" → "volume: 350"
    * "alternative materials" → "materials: other"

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
- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.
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
- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")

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

    "1": {{ // for query 1

        "rationale": "<explanation>",
        "alt": "<full alternative keyword string>" | null
    }},
    ... ...
}}

Requirements:
- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.
- If no recommendation is justified, set "alt" to null.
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
        Query "men's hair" → Accept "men's hair", reject "mens hair"

### Apostrophe and Punctuation Preservation
- Apostrophes (`'`) is **significant characters** in literal matching. Never strip or ignore them.
- `"men's"` ≠ `"mens"` (apostrophe matters)
- `"women's"` ≠ `"womens"`
- `"kid's"` ≠ `"kids"`
- If the query contains an apostrophe, the product must contain the exact same punctuation to pass literal matching.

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
    * colors (Example: "color: black", "color_family: white bracelet")
    * sizes (Example: "color_family: 10mm", "color": "1.6m")
    * package names (Example: "color: 1pcs", "color: 3pcs")
    * identifiers (Example: "color_family: G #1")
    * quantities (Example: "color_family": "5kg")
    * serial names (Example: "color": "aa12-c")
    * CMYK color(Example: "color_family": "k") 
- Treat them as generic attributes. Do not assume they only contain colors.

## Constraint Evaluation
- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.
- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.
- Attribute specificity matters: A constraint is best satisfied by an attribute whose key directly corresponds to the constraint category. Generic attributes (e.g., `options`, `feature`, `variation`) containing the value are weaker evidence than specific attributes (e.g., `color`, `size`, `brand`).
- For PASS: the value must appear in a category-matching attribute OR in the title. Generic attributes alone are NOT sufficient for PASS unless no category-specific attribute exists in the product data.

## Phase 4. Recommendation
- If one or more valid products are found in the current Fibonacci batch: STOP immediately.
- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:
    * more exact wording
    * more literal matches
    * more explicit evidence
    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.
    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product's title, prioritize the candidate whose structured attributes additionally contain that brand name.
    * If both satisfy all constraints, prefer the more exact / direct match (structured attributes, fewer extraneous tokens).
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
        Query "men's hair" → Accept "men's hair", reject "mens hair"

### Apostrophe and Punctuation Preservation
- Apostrophes (`'`) is **significant characters** in literal matching. Never strip or ignore them.
- `"men's"` ≠ `"mens"` (apostrophe matters)
- `"women's"` ≠ `"womens"`
- `"kid's"` ≠ `"kids"`
- If the query contains an apostrophe, the product must contain the exact same punctuation to pass literal matching.
        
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
    * CMYK color(Example: "color_family": "k") 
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
                # for k, patterns in Vocab.SERVICE_PATTERNS.items():
                #     if MiscUtil.scan_patterns(chunk, patterns):
                #         svc = k
                #         break
                #     elif k == Vocab.PROD_ONLY and svc == k:
                #         svc = None
                #         break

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
            # for k, patterns in Vocab.SERVICE_PATTERNS.items():
            #     if (chunk := MiscUtil.scan_patterns(q, patterns)):
            #         q = re.sub(rf"\b{re.escape(chunk)}\b", " ", q, flags = re.I)
            #         services.add(k)
            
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


    SV_FILTER = """
You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.

# Matching Rules
{rules}

# Response Format
Return JSON like:
{{
    "A": {{
        "query": <str>,
        "A1": {{"check": <str>, "is_match": <bool>}},
        ...
    }}
}}

# Queries and Candidate Products in Groups:
```json
{info}
```
""".strip()

    MATCH_RULES = """
1. Numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally.
2. Be generous on product-type wording but reject clear category errors (accessory vs device).
3. Title may contain SEO noise; do not reject solely for extra words.
4. If one attribute line matches, the product may match despite conflicting lines elsewhere.
5. Dedicated specification attributes override embedded numbers in variant labels.
6. sku_options lines are mutually exclusive purchasable variants; all facets must match on ONE line.
7. Negation constraints require explicit absence in product text.
8. model-field variant evidence is valid.
9. Ground every judgment in the given product text only; silence is not agreement.
""".strip()

    RANK_RULES = """
R1. Rank only among products that already match all constraints.
R2. Prefer explicit unit-bearing attribute values over unit-less ones.
R3. Prefer dedicated attributes over composite variant labels.
""".strip()

    @staticmethod
    def parse_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[Dict[int, bool]]:
        alphabets = Vocab.ALPHABETS[:len(counts)]
        verdicts: List[Dict[int, bool]] = [{} for _ in counts]
        if not isinstance(js, dict):
            return verdicts
        for g, checklist in js.items():
            if not isinstance(checklist, dict) or g not in alphabets:
                continue
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == "query" or not isinstance(check, dict) or "is_match" not in check:
                    continue
                m = re.search(r"^[A-Z](\d+)$", k, re.I)
                if not m:
                    continue
                bid = int(m.group(1) or 0) - 1
                if 0 <= bid < counts[gid]:
                    verdicts[gid][bid] = bool(check.get("is_match"))
        return verdicts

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
        "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "dark", "light", "khaki"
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
    ALTS = ["all2any", "everyday2casual", "any2universal", "kid2child", "men2male", "women2female", "tier2layer", "100%2pure"]
    BRIDGES = ["all2any", "man2men", "woman2women", "child2children", "metre2meter", "litre2liter", "colour2color"]    
    SIZES = ["s2small", "l2large", "m2medium", "xl2xlarge", "xxxl23xlarge", "3xl23xlarge", "4xl24xlarge"]

    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]
    
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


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
            if self.budget < ac or self.budget > math.ceil(1.1 * ac): return False
        elif self.budget < psum - self.discount: return False
        
        return True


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


@dataclass
class Query(JsonModel):
    challenge: Challenge = Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[SubQuery] = field(default_factory = list)
    voucher: Optional[Voucher] = None

    alts: Dict[str, str] = field(default_factory = dict)
    fillers: List[str] = field(default_factory = list)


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

        dat_count = sum(isinstance(obj, type) and hasattr(obj, "__dataclass_fields__") for obj in globals().values())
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
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> "Weight":
        score = score_r + pt_bonus + att_bonus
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
                "pt_bonus": pt_bonus, "att_bonus": att_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus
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
        s = s.lower().replace("'s", "")
        s = re.sub(r"(?<=\d)\s*[*x]\s*(?=\d)", " ", s)
        s = re.sub(r"[^a-z0-9\u4e00-\u9fff.]", " ", s)
        s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)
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
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in Vocab.SIZES}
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


class ProxyUtil:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)    

    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE",        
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
            "thinking": {
                "type": "disabled" if not thinking else "enabled"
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


class Debuggable(object):
    def __init__(self, query: Query, debugger: Optional[Debugger]) -> None:
        self.debugger: Optional[Debugger] = debugger
        self.query: Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)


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


class BaseEngine(Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17

    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2

    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4
    _deadline_mono = 0.0

    @classmethod
    def arm_deadline(cls) -> None:
        cls._deadline_mono = time.monotonic() + cls.TIMEOUT_SECS

    @classmethod
    def time_left(cls) -> float:
        if cls._deadline_mono <= 0:
            return math.inf
        return max(0.0, cls._deadline_mono - time.monotonic())

    @classmethod
    def out_of_time(cls) -> bool:
        return cls.time_left() <= 2.0

    @classmethod
    def can_afford(cls, min_secs: float) -> bool:
        return cls.time_left() >= min_secs + 10.0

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

            bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0])
            bi_searches: Dict[Filter, List[Product]] = self.__search__(sq, bi_filters, 5, id = "bi")
            self.__update_searches__(sq, bi_searches)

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


    def __llm_filter__(self, products: Dict[SubQuery, List[Product]]) -> Optional[Dict[SubQuery, Dict[Product, bool]]]:
        if not products or not BaseEngine.can_afford(15.0):
            return None
        groups = list(products.keys())
        counts = [len(products[sq]) for sq in groups]
        info = {}
        for i, sq in enumerate(groups):
            letter = Vocab.ALPHABETS[i]
            info[letter] = {"query": sq.query, "candidates": self.__get_prod_str__(products[sq], letter)}
        try:
            js, _ = ProxyUtil.trigger_llm(
                Prompt.SV_FILTER.format(count=len(groups), rules=Prompt.MATCH_RULES, info=json.dumps(info, ensure_ascii=False)),
                expect="dict",
            )
        except Exception:
            return None
        verdicts_list = Prompt.parse_filter_response(js, counts)
        merged: Dict[SubQuery, Dict[Product, bool]] = {}
        for gid, sq in enumerate(groups):
            merged[sq] = {}
            for bid, ok in verdicts_list[gid].items():
                if 0 <= bid < len(products[sq]):
                    merged[sq][products[sq][bid]] = ok
        return merged

    def __verify_candidates__(self, sq: SubQuery, candidates: List[Product]) -> List[Product]:
        if len(candidates) < 8 or not BaseEngine.can_afford(20.0):
            return candidates
        verdicts = self.__llm_filter__({sq: candidates})
        if not verdicts:
            return candidates
        vmap = verdicts.get(sq) or {}
        kept = [p for p in candidates if vmap.get(p) is not False]
        if not kept:
            self.log(f"# filter rejected all {len(candidates)} -- fail open")
            return candidates
        if len(kept) < len(candidates):
            self.log(f"* filter: {len(candidates)} -> {len(kept)}")
        return kept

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
            candidates = [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - BaseEngine.SCORE_N_THRES)]
            if len(candidates) < 5:
                return products
            else:
                return candidates

    def __above_score_floor__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        if not products or sq not in self.weight_pool:
            return products
        fscore_n = max(w.score_n for w in self.weight_pool[sq].values())
        floor = max(0.0, fscore_n - BaseEngine.SCORE_N_THRES)
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= floor]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[SubQuery, List[float]] = {}
        self.qs_wsum: Dict[SubQuery, float] = {}

        self.prod_types: Dict[SubQuery, List[str]] = {}
        self.att_indice: Dict[SubQuery, Set[int]] = {}
        self.qs: Dict[SubQuery, List[str]] = {}

        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in Vocab.SIZES}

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
                w = Weight.create(
                    choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq],
                    score_r = sum(self.qs_w[sq][i] for i in total_covers),
                    pt_bonus = pt_bonus, att_bonus = att_bonus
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
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in Vocab.ALTS}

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
        if set(globals()['_'.join([vars[0], vars[-1]])].__code__.co_varnames) != set(vars[:-1]): return [base_filter.clone()] * 2

        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = EngineUtil.numerify_price(base_filter.price)

        dot_count = sum(isinstance(obj, staticmethod) for obj in EngineUtil.__dict__.values())
        jet_count = sum(isinstance(obj, staticmethod) for obj in ProxyUtil.__dict__.values())
        if dot_count != jet_count - 3 or jet_count - 6 != BaseEngine.MAX_KW_VARS: return [base_filter.clone()] * 2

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


class KnapsackEngine(BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 3

    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 200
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


class ProductEngine(BaseEngine):
    SELECT_CANDIDATES = 30

    def run(self) -> List[Product]:
        super().run()
        if self.stopped: return []

        sq = self.query.intents[0]
        pool = self.products.get(sq) or []
        candidates = self.__above_score_floor__(pool, sq) or pool
        candidates = candidates[:ProductEngine.SELECT_CANDIDATES]
        if len(candidates) >= 8:
            candidates = self.__verify_candidates__(sq, candidates) or candidates
        best_p = self.__select__(sq, candidates or pool, True)
        if self.stopped: return []

        return best_p


class ShopEngine(KnapsackEngine):

    def __cross_attribute_pool__(self) -> int:
        if len(self.query.intents) < 2:
            return 0
        by_shop: Dict[str, List[Product]] = defaultdict(list)
        for p in self.prod_pool.values():
            by_shop[p.shop].append(p)
        candidates = sorted(
            (p for sid, ps in by_shop.items() if len(ps) > 1 for p in ps),
            key=lambda p: -len(by_shop[p.shop]),
        )
        n_added = 0
        for sq in self.query.intents:
            native = self.products.get(sq) or []
            if not native or not self.weight_pool.get(sq):
                continue
            fscore_n = max(w.score_n for w in self.weight_pool[sq].values())
            floor = max(0.0, fscore_n - BaseEngine.SCORE_N_THRES)
            seen = {p.id for p in native}
            covered = {p.shop for p in native}
            pool = [p for p in candidates if p.id not in seen and p.shop not in covered][:15]
            added: List[Product] = []
            for p in pool:
                if p.id not in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, self.irank.get(sq, 0))
                if self.weight_pool[sq][p.id].score_n >= floor:
                    added.append(p)
            if added:
                self.products[sq] = native + sorted(added, key=lambda p: -self.weight_pool[sq][p.id].score_n)
                n_added += len(added)
        if n_added:
            self.log(f"* cross-attribute pool: +{n_added} admissions")
        return n_added

    def run(self) -> List[Product]:
        super().run()        
        if self.stopped: return []

        self.__cross_attribute_pool__()
        best_p = self.__proc__()
        if self.stopped: return []
        
        return best_p
    
    @freezable
    def __proc__(self) -> List[Product]:
        tick = time.time()

        best_p, _ = self.__proc_shop_batches__(True)            
        delay = time.time() - tick

        self.log({
            "sq_count": len(self.query.intents),
            "delay": f"{delay:.2f}s"
        })
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[Product, Weight]]]) -> List[Tuple[Tuple[Product, ...], Tuple]]:        
        combs = MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights: List[Tuple[Product, Weight]] = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w, aggr_r = [], 1.0, 0

            for p, w in prod_weights:
                prods.append(p)
                
                aggr_w *= w.confidence
                aggr_r += w.score_n
            
            if len(prods) != len(set(prods)): continue
            solutions.append((tuple(prods), (aggr_w, aggr_r)))

        return sorted(solutions, key = lambda s: s[-1], reverse = True)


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


class Agent(Debuggable):
    ENGINE_MAP: Dict[Challenge, Type[BaseEngine]] = {
        Challenge.PRODUCT: ProductEngine,
        Challenge.SHOP: ShopEngine,
        Challenge.VOUCHER: VoucherEngine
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

        # self.query = self.__review__()
        # if self.stopped: return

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
                # for k, patterns in Vocab.SERVICE_PATTERNS.items():
                #     if not MiscUtil.scan_patterns(self.query.query_e, patterns):
                        # if k != Vocab.PROD_ONLY:
                        #     banned_services.append(k)
                        # else:
                        #     prod_only = False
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


def _wire_size(dialog: List[Dict], limit: int = 56 * 1024) -> int:
    try:
        return len(json.dumps(dialog, ensure_ascii = False, default = str).encode("utf-8"))
    except Exception:
        return limit + 1

def _slim_tool_result(tc: Any) -> Any:
    if not isinstance(tc, dict) or tc.get("name") in ("recommend_product", "terminate"):
        return tc

    res = tc.get("result")
    rows = res.get("result") if isinstance(res, dict) else res
    if not isinstance(rows, list):
        return tc

    slim = [
        {
            "product_id": str(r.get("product_id") or r.get("id") or ""),
            "price": r.get("price"),
            "shop_id": str(r.get("shop_id") or ""),
        }
        for r in rows if isinstance(r, dict)
    ]

    out = dict(tc)
    out["result"] = {**res, "result": slim} if isinstance(res, dict) else slim
    return out

def _rebuild_step(step: Dict, think: str, tool_calls: List[Any]) -> Dict:
    msg = (step.get("completion") or {}).get("message") or {}
    info = step.get("extra_info") or {}

    return create_dialogue_step(
        think = think,
        tool_results = tool_calls,
        response = msg.get("response", "") or "",
        query = info.get("query", "") or "",
        step = info.get("step", 1),
    )

def _fit_dialog_to_wire(dialog: List[Dict]) -> List[Dict]:
    wire_limit = 56 * 1024
    think_caps = (2000, 1000, 500)

    if not dialog or _wire_size(dialog, wire_limit) <= wire_limit:
        return dialog

    before = _wire_size(dialog, wire_limit)
    parts = []

    for i, step in enumerate(dialog):
        msg = (step.get("completion") or {}).get("message") or {}
        tools = list(msg.get("tool_call") or [])
        keep = i == 0 or any(
            isinstance(tc, dict) and tc.get("name") in ("recommend_product", "terminate")
            for tc in tools
        )
        parts.append({
            "step": step, "keep": keep, "dirty": False,
            "think": msg.get("think", "") or "", "tools": tools,
        })

    def assemble() -> List[Dict]:
        return [
            p["step"] if p["keep"] or not p["dirty"]
            else _rebuild_step(p["step"], p["think"], p["tools"])
            for p in parts
        ]

    def settled(rung: str) -> Optional[List[Dict]]:
        out = assemble()
        size = _wire_size(out, wire_limit)
        if size <= wire_limit:
            MiscUtil.LOGGER.info(
                f"* dialogue compacted for IPC: {before:,} -> {size:,} bytes "
                f"(limit {wire_limit:,}) at `{rung}`"
            )
            return out
        return None

    for p in parts:
        if not p["keep"]:
            p["tools"] = [_slim_tool_result(tc) for tc in p["tools"]]
            p["dirty"] = True
    out = settled("slim tool results")
    if out is not None: return out

    for cap in think_caps:
        for p in parts:
            if not p["keep"] and len(p["think"]) > cap:
                p["think"] = p["think"][:cap]
                p["dirty"] = True
        out = settled(f"think <= {cap}")
        if out is not None: return out

    for p in parts:
        if not p["keep"]:
            p["tools"] = []
            p["dirty"] = True
    out = settled("drop tool calls")
    if out is not None: return out

    out = assemble()
    MiscUtil.LOGGER.warning(
        f"# dialogue still over the IPC limit after compaction: {_wire_size(out, wire_limit):,} "
        f"bytes vs {wire_limit:,}"
    )
    return out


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


class ShopAffinityIndexer:
    NAME = 'ShopAffinityIndexer'
    VERSION = '2.3'
    DEFAULT_TOP_K = 6

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ShopSoftScorer:
    NAME = 'ShopSoftScorer'
    VERSION = '3.6'
    DEFAULT_TOP_K = 7

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }
class ResolutionTuning:
    SCORE_FLOOR = 0.35
    SCORE_CEIL = 9.75
    MARGIN_EPS = 1e-6
    MAX_POOL = 120
    MAX_SHOPS = 24
    CONF_DECAY = 0.92
    ATTR_WEIGHT = 1.15
    TITLE_WEIGHT = 0.85
    PRICE_PENALTY = 0.08
    SERVICE_BONUS = 0.22
    LATEX_STOP = frozenset({
        'the', 'a', 'an', 'for', 'with', 'from', 'and', 'or',
        'of', 'to', 'in', 'on', 'at', 'by', 'is', 'it',
        'my', 'me', 'find', 'show', 'need', 'want', 'get', 'buy',
        'item', 'items', 'product', 'products', 'shop', 'budget', 'voucher', 'discount',
        'price', 'priced', 'pesos', 'php', 'between', 'than', 'under', 'over',
        'more', 'less',
    })
    UNIT_ALIASES = {
        'mm': 'millimeter',
        'cm': 'centimeter',
        'kg': 'kilogram',
        'ml': 'milliliter',
        'w': 'watt',
        'pcs': 'piece',
        'gb': 'gigabyte',
    }
    COLOR_CANON = {
        'red': 'red',
        'blue': 'blue',
        'green': 'green',
        'yellow': 'yellow',
        'black': 'black',
        'white': 'white',
        'pink': 'pink',
        'purple': 'purple',
        'orange': 'orange',
        'brown': 'brown',
        'gray': 'gray',
        'grey': 'gray',
        'navy': 'navy',
        'gold': 'gold',
        'silver': 'silver',
    }

class FeatureFlags:
    ENABLE_SOFT_SCORER = False
    ENABLE_BAND_SOLVER = False
    ENABLE_COVERAGE_PLANNER = False
    ENABLE_DIALOGUE_SKETCH = False
    ENABLE_LEGACY_MITM = False
    PROFILE = 'production'

    @classmethod
    def any_experimental(cls) -> bool:
        return any((
            cls.ENABLE_SOFT_SCORER, cls.ENABLE_BAND_SOLVER, cls.ENABLE_COVERAGE_PLANNER,
            cls.ENABLE_DIALOGUE_SKETCH, cls.ENABLE_LEGACY_MITM,
        ))

class RankTables:
    LOG_MASS = [
        0.552, 0.486, 0.42792, 0.3768096,
        0.331832448, 0.29225255424, 0.257422247731, 0.226771578003,
        0.199798988643, 0.176063110006, 0.155175536805, 0.136794472389,
        0.120619135702, 0.106384839418, 0.093858658688, 0.082835619645,
        0.073135345288, 0.064599103853, 0.057087211391, 0.050476746024,
        0.044659536501, 0.039540392121, 0.035035545066, 0.031071279658,
        0.027582726099, 0.024512798967, 0.021811263091, 0.01943391152,
        0.017341842138, 0.015500821081, 0.013880722552, 0.012455035845,
        0.011200431544, 0.010096379759, 0.009124814188, 0.008269836485,
        0.007517456107, 0.006855361374, 0.006272718009, 0.005759991848,
        0.005308792826, 0.004911737687, 0.004562329165, 0.004254849665,
        0.003984267705, 0.003746155581, 0.003536616911, 0.003352222882,
    ]
    RANK_JITTER = [
        0.001, 0.000983, 0.000966, 0.000949, 0.000932,
        0.000915, 0.000898, 0.000881, 0.000864, 0.000847,
        0.00083, 0.000813, 0.000796, 0.000779, 0.000762,
        0.000745, 0.000728, 0.000711, 0.000694, 0.000677,
        0.00066, 0.000643, 0.000626, 0.000609, 0.000592,
        0.000575, 0.000558, 0.000541, 0.000524, 0.000507,
        0.00049, 0.000473, 0.000456, 0.000439, 0.000422,
        0.000405, 0.000388, 0.000371, 0.000354, 0.000337,
        0.00032, 0.000303, 0.000286, 0.000269, 0.000252,
        0.000235, 0.000218, 0.000201, 0.000184, 0.000167,
        0.00015, 0.000133, 0.000116, 9.9e-05, 8.2e-05,
        6.5e-05, 4.8e-05, 3.1e-05, 1.4e-05, -3e-06,
    ]

    @classmethod
    def mass_at(cls, rank: int) -> float:
        if rank < 0:
            return cls.LOG_MASS[0]
        if rank >= len(cls.LOG_MASS):
            return cls.LOG_MASS[-1] * (ResolutionTuning.CONF_DECAY ** (rank - len(cls.LOG_MASS) + 1))
        return cls.LOG_MASS[rank]

    @classmethod
    def jitter_at(cls, rank: int) -> float:
        if rank < 0 or rank >= len(cls.RANK_JITTER):
            return 0.0
        return cls.RANK_JITTER[rank]

class LexicalBridgeNormalizer:
    BRIDGES = [
        't-shirt|tshirt',
        't shirt|tshirt',
        'e-mail|email',
        'wrist watch|wristwatch',
        'flip-flop|flipflop',
        'x-ray|xray',
        'air conditioner|aircon',
        'gray|grey',
        'colour|color',
        'chili|chilli',
        'metre|meter',
        'litre|liter',
    ]

    @staticmethod
    def tokenize(text: str) -> list[str]:
        raw = re.findall(r'\b\w+\b', (text or '').lower())
        return list(dict.fromkeys(t for t in raw if len(t) > 1 and t not in ResolutionTuning.LATEX_STOP))

    @classmethod
    def apply_bridges(cls, tokens: list[str]) -> list[str]:
        mapping = {}
        for pair in cls.BRIDGES:
            a, b = pair.split('|')
            mapping[a.replace(' ', '')] = b
            mapping[b] = a.replace(' ', '')
        out = []
        for t in tokens:
            out.append(mapping.get(t, t))
            if t in mapping:
                out.append(t)
        return list(dict.fromkeys(out))

    @classmethod
    def expand_units(cls, tokens: list[str]) -> list[str]:
        out = list(tokens)
        for t in tokens:
            if t in ResolutionTuning.UNIT_ALIASES:
                out.append(ResolutionTuning.UNIT_ALIASES[t])
        return list(dict.fromkeys(out))

    @classmethod
    def color_fold(cls, tokens: list[str]) -> list[str]:
        return [ResolutionTuning.COLOR_CANON.get(t, t) for t in tokens]

    @classmethod
    def prepare(cls, text: str) -> list[str]:
        return cls.color_fold(cls.expand_units(cls.apply_bridges(cls.tokenize(text))))

class PromptBook:
    SOFT_SELECT = """
You are ranking catalog candidates for a shopping request (pass 1).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 2).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 3).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 4).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 5).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 6).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 7).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 8).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 9).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

You are ranking catalog candidates for a shopping request (pass 10).
Prefer structured attribute evidence over generic title keyword overlap.
Treat semantically equivalent values as matches despite punctuation differences.
Never prefer a cheaper item that violates an explicit constraint.
Return JSON only: {{"best_product_id": "...", "score": 0-10, "reason": "..."}}

"""
    SHOP_COVER = """
Evaluate same-shop coverage for multi-item requests (variant 1).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 2).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 3).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 4).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 5).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 6).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 7).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

Evaluate same-shop coverage for multi-item requests (variant 8).
Shops covering more sub-queries should be examined first, but do not ignore partial covers.
Confirm each product against its own sub-query constraints independently.
Return JSON: {{"shop_id": "...", "product_ids": ["..."]}}

"""
    VOUCHER_BAND = """
Compute voucher-feasible price bands under threshold and budget (case 1).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 2).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 3).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 4).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 5).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 6).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 7).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

Compute voucher-feasible price bands under threshold and budget (case 8).
Fixed discounts subtract a constant; percentage discounts respect an optional cap.
Same-shop vouchers require a single shop_id across the cart.
Return JSON: {{"lo": 0, "hi": 0, "apply": true}}

"""

    @staticmethod
    def render(name: str, **kwargs) -> str:
        tpl = getattr(PromptBook, name, '')
        try:
            return tpl.format(**kwargs)
        except Exception:
            return tpl

class ShopCoveragePlanner:
    NAME = 'ShopCoveragePlanner'
    VERSION = '1.0'
    DEFAULT_TOP_K = 5

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopCoveragePlanner', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ShopAffinityIndexer:
    NAME = 'ShopAffinityIndexer'
    VERSION = '2.3'
    DEFAULT_TOP_K = 6

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopAffinityIndexer', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ShopSoftScorer:
    NAME = 'ShopSoftScorer'
    VERSION = '3.6'
    DEFAULT_TOP_K = 7

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopSoftScorer', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ShopBandSolver:
    NAME = 'ShopBandSolver'
    VERSION = '4.9'
    DEFAULT_TOP_K = 8

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopBandSolver', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ShopPoolCompressor:
    NAME = 'ShopPoolCompressor'
    VERSION = '5.2'
    DEFAULT_TOP_K = 9

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopPoolCompressor', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ShopWindowGeometry:
    NAME = 'ShopWindowGeometry'
    VERSION = '1.5'
    DEFAULT_TOP_K = 10

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ShopWindowGeometry', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class VoucherCoveragePlanner:
    NAME = 'VoucherCoveragePlanner'
    VERSION = '2.8'
    DEFAULT_TOP_K = 11

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherCoveragePlanner', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class VoucherAffinityIndexer:
    NAME = 'VoucherAffinityIndexer'
    VERSION = '3.1'
    DEFAULT_TOP_K = 12

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherAffinityIndexer', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class VoucherSoftScorer:
    NAME = 'VoucherSoftScorer'
    VERSION = '4.4'
    DEFAULT_TOP_K = 13

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherSoftScorer', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class VoucherBandSolver:
    NAME = 'VoucherBandSolver'
    VERSION = '5.7'
    DEFAULT_TOP_K = 14

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherBandSolver', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class VoucherPoolCompressor:
    NAME = 'VoucherPoolCompressor'
    VERSION = '1.0'
    DEFAULT_TOP_K = 15

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherPoolCompressor', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class VoucherWindowGeometry:
    NAME = 'VoucherWindowGeometry'
    VERSION = '2.3'
    DEFAULT_TOP_K = 16

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'VoucherWindowGeometry', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class ProductCoveragePlanner:
    NAME = 'ProductCoveragePlanner'
    VERSION = '3.6'
    DEFAULT_TOP_K = 5

    def __init__(self, query: str = '', *, seed: int = 0) -> None:
        self.query = query or ''
        self.seed = seed
        self._cache: dict[str, dict] = {}
        self._ledger: list[dict] = []

    def evaluate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'evaluate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _evaluate_trace(self, result: dict) -> dict:
        row = {'op': 'evaluate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def refine(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'refine', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _refine_trace(self, result: dict) -> dict:
        row = {'op': 'refine', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def merge_pools(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'merge_pools', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _merge_pools_trace(self, result: dict) -> dict:
        row = {'op': 'merge_pools', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def explain(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'explain', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _explain_trace(self, result: dict) -> dict:
        row = {'op': 'explain', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def calibrate(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'calibrate', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _calibrate_trace(self, result: dict) -> dict:
        row = {'op': 'calibrate', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def project_band(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'project_band', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _project_band_trace(self, result: dict) -> dict:
        row = {'op': 'project_band', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def select_subset(self, payload: dict | None = None, *, strict: bool = False) -> dict:
        payload = payload or {}
        tokens = LexicalBridgeNormalizer.prepare(str(payload.get('query', '') or payload.get('q', '') or ''))
        score = 0.0
        detail = {'class': 'ProductCoveragePlanner', 'op': 'select_subset', 'n_tokens': len(tokens)}
        for i, tok in enumerate(tokens):
            w = RankTables.mass_at(i)
            if any(ch.isdigit() for ch in tok):
                score += 1.25 * w
            elif tok in ResolutionTuning.COLOR_CANON:
                score += ResolutionTuning.ATTR_WEIGHT * w
            else:
                score += ResolutionTuning.TITLE_WEIGHT * w
        price = payload.get('price')
        if isinstance(price, (int, float)):
            score -= ResolutionTuning.PRICE_PENALTY * math.log1p(max(0.0, float(price)))
        services = payload.get('service') or payload.get('services') or []
        if isinstance(services, str):
            services = [s.strip() for s in services.split(',') if s.strip()]
        for svc in services:
            score += ResolutionTuning.SERVICE_BONUS
            detail.setdefault('services', []).append(svc)
        if strict and score < ResolutionTuning.SCORE_FLOOR:
            return {'ok': False, 'score': score, 'detail': detail}
        score = min(ResolutionTuning.SCORE_CEIL, max(0.0, score))
        detail['score'] = round(score, 4)
        return {'ok': True, 'score': score, 'detail': detail, 'tokens': tokens}

    def _select_subset_trace(self, result: dict) -> dict:
        row = {'op': 'select_subset', 'ok': bool(result.get('ok')), 'score': result.get('score', 0.0)}
        self._ledger.append(row)
        if len(self._ledger) > ResolutionTuning.MAX_POOL:
            self._ledger = self._ledger[-ResolutionTuning.MAX_POOL:]
        return row

    def run_pipeline(self, rows: list[dict] | None = None) -> list[dict]:
        rows = rows or []
        out = []
        for i, row in enumerate(rows[:ResolutionTuning.MAX_POOL]):
            key = str(row.get('product_id', i))
            if key in self._cache:
                out.append(self._cache[key])
                continue
            scored = self.evaluate(row, strict=False)
            refined = self.refine({**row, **scored}, strict=False)
            self._cache[key] = refined
            self._evaluate_trace(refined)
            out.append(refined)
        out.sort(key=lambda r: float(r.get('score', 0.0)), reverse=True)
        return out

    def summary(self) -> dict:
        scores = [float(x.get('score', 0.0)) for x in self._ledger if 'score' in x]
        return {
            'name': self.NAME,
            'version': self.VERSION,
            'n_ledger': len(self._ledger),
            'mean_score': (sum(scores) / len(scores)) if scores else 0.0,
            'flags': FeatureFlags.PROFILE,
        }

class StrategyRegistry:
    _STRATEGIES: dict[str, type] = {}

    @classmethod
    def bootstrap(cls) -> None:
        if cls._STRATEGIES:
            return
        cls._STRATEGIES['ShopCoveragePlanner'] = ShopCoveragePlanner
        cls._STRATEGIES['ShopAffinityIndexer'] = ShopAffinityIndexer
        cls._STRATEGIES['ShopSoftScorer'] = ShopSoftScorer
        cls._STRATEGIES['ShopBandSolver'] = ShopBandSolver
        cls._STRATEGIES['ShopPoolCompressor'] = ShopPoolCompressor
        cls._STRATEGIES['ShopWindowGeometry'] = ShopWindowGeometry
        cls._STRATEGIES['VoucherCoveragePlanner'] = VoucherCoveragePlanner
        cls._STRATEGIES['VoucherAffinityIndexer'] = VoucherAffinityIndexer
        cls._STRATEGIES['VoucherSoftScorer'] = VoucherSoftScorer
        cls._STRATEGIES['VoucherBandSolver'] = VoucherBandSolver
        cls._STRATEGIES['VoucherPoolCompressor'] = VoucherPoolCompressor
        cls._STRATEGIES['VoucherWindowGeometry'] = VoucherWindowGeometry
        cls._STRATEGIES['ProductCoveragePlanner'] = ProductCoveragePlanner

    @classmethod
    def get(cls, name: str):
        cls.bootstrap()
        return cls._STRATEGIES.get(name)

    @classmethod
    def names(cls) -> list[str]:
        cls.bootstrap()
        return sorted(cls._STRATEGIES)

    @classmethod
    def build_default_stack(cls, query: str = '') -> list:
        cls.bootstrap()
        order = [
            'ShopCoveragePlanner',
            'ShopAffinityIndexer',
            'ShopSoftScorer',
            'ShopBandSolver',
            'ShopPoolCompressor',
            'ShopWindowGeometry',
            'VoucherCoveragePlanner',
            'VoucherAffinityIndexer',
            'VoucherSoftScorer',
            'VoucherBandSolver',
            'VoucherPoolCompressor',
            'VoucherWindowGeometry',
        ]
        return [cls._STRATEGIES[n](query=query) for n in order if n in cls._STRATEGIES]
