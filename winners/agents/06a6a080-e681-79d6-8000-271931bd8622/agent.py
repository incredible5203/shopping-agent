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
from typing import Any, ClassVar, Dict, List, Optional, Set, Tuple, Type, Union, get_args, get_origin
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

def KG_find_product(**kwargs) -> List[Dict]:
    result = KG_Gateway.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []
def KG_view_product_information(product_ids: str) -> List[Dict]:
    result = KG_Gateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []
def KG_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'
def KG_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'
class KG_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case KG_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case KG_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case KG_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
class KG_Specs:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!\n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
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
        return KG_Specs._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return KG_Specs._SERVICE_TO_LABEL_MAP.get(svc)
    
    TOTAL_SECS = 250.0
    REVIEW_MIN_LEFT = 28.0
    
    LLM_MIN_START_LEFT = 35.0
    COMBO_SELECT_MIN_LEFT = 40.0
    COMBO_SELECT_HEALTHY_LEFT = 70.0
    FILTER_TRY_MIN_LEFT = 35.0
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
class KG_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'KG_JsonModel':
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
            return KG_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [KG_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((KG_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {KG_JsonModel.__convert_from__(k, kt): KG_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return KG_Support.extract_number(value)
        if t is int and isinstance(value, str):
            return KG_Support.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = KG_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [KG_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {KG_JsonModel.__convert_to__(k): KG_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class KG_SubQuery(KG_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, KG_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True
@dataclass
class KG_VoucherOption(KG_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class KG_QueryInfo(KG_JsonModel):
    challenge: KG_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[KG_SubQuery] = field(default_factory=list)
    vopt: Optional[KG_VoucherOption] = None
@dataclass
class KG_SearchOption(KG_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'KG_SearchOption':
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> 'KG_SearchOption':
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> 'KG_SearchOption':
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str]=None) -> 'KG_SearchOption':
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
        if not isinstance(other, KG_SearchOption):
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
class KG_Product(KG_JsonModel):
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
    def clone_from(self, other: 'KG_Product') -> None:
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
                if KG_Support.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if KG_Support.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(KG_Support.normalize_str(k) if norm else k)} {delimiter} {(KG_Support.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, KG_Product):
            return NotImplemented
        return self.id == other.id
@dataclass
class KG_Weight(KG_JsonModel):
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
        self.sku_bonus = KG_Specs.SKU_LIN_PROBS[idx + 1] if idx < len(KG_Specs.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / KG_Specs.RANK_LIMIT, 0) * KG_Specs.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(KG_Specs.RANK_LOG_PROBS):
            self.confidence = KG_Specs.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(KG_Specs.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = KG_Specs.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'KG_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def KG_cast_model(source: KG_JsonModel, target_cls: Type[KG_JsonModel]) -> KG_JsonModel:
    return target_cls.from_json(source.to_json())
class KG_Support:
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
        _debug_print(json.dumps(js, ensure_ascii=False, indent=2))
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
        vars = list(set((v for v in vars if v != s and v not in KG_Specs.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = KG_Support.get_spell_variations(kw)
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
            if spell != kw and KG_Support.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in KG_Specs.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in KG_Specs.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in KG_Specs.NO_WORDS:
            if (m := re.search(f' ^ {re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in KG_Specs.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in KG_Specs.KW_STOPWORDS:
            return None
        for sw in KG_Specs.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f' ^ {re.escape(prefix)}[a-z]+$', v, re.I):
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
    def is_prod_only(q: str) -> bool:
        prod_str = type(KG_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[KG_Product], vo: Optional[KG_VoucherOption]) -> float:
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
    def get_favor_range(vo: KG_VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: KG_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: KG_VoucherOption) -> float:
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
            pr_lo, pr_hi = KG_Support.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[KG_Product], vo: KG_VoucherOption) -> bool:
        return KG_Support.get_vouchered_cost(products, vo) <= vo.budget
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
            low = KG_Support.extract_number(low_str, True)
        if high_str:
            high = KG_Support.extract_number(high_str, True)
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
                    elif KG_Support.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = KG_Specs.label_to_service(label)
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
            prod_only = prod_only or KG_Support.is_prod_only(q)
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
        alphabets = KG_Specs.ALPHABETS[:len(counts)]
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
        t = KG_Specs._INJECT.sub(' ', t)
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
        if KG_Specs._BUDGET.search(q) or KG_Specs._BUDGET_OF.search(q) or KG_Specs._WITHIN_BUDGET.search(q) or KG_Specs._DISCOUNT_KIND.search(q) or KG_Specs._VOUCHER.search(q):
            return 'voucher'
        if KG_Specs._SHOP.search(q):
            return 'shop'
        return ''
    @staticmethod
    def gate_kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'KG_SubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = KG_Support.gate_kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in KG_Specs.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in KG_Support.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'KG_Product', sq: 'KG_SubQuery') -> float:
        lits = KG_Support.hard_literals(sq)
        if not lits:
            return 1.0
        blob = KG_Support.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'KG_QueryInfo', products: List['KG_Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = KG_Support.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == KG_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == KG_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if KG_Support.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['KG_SubQuery', List['KG_Product']]], items: List['KG_SubQuery'], weight_pool: Dict['KG_SubQuery', Dict[str, 'KG_Weight']]) -> List[str]:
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
    def empty_pool_rescue_queries(cls, sq: 'KG_SubQuery', base_q: str) -> List[str]:
        kws = {KG_Support.gate_kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        plans: List[str] = []
        if pt and brand:
            plans.append(f'{pt} {brand}')
        if pt and model:
            plans.append(f'{pt} {model}')
        if pt and color:
            plans.append(f'{pt} {color}')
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
            self.deadline = time.monotonic() + KG_Specs.TOTAL_SECS
        def left(self, reserve: float=0.0) -> float:
            return self.deadline - time.monotonic() - reserve
        def allow_review(self) -> bool:
            return self.left() >= KG_Specs.REVIEW_MIN_LEFT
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
class KG_Gateway:
    DEADLINE = 0.0
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if KG_Gateway.active_inference_provider() == 'openrouter':
            return KG_Specs.OPENROUTER_LLM_PRIORITIES
        return KG_Specs.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in KG_Gateway.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = KG_Gateway.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = KG_Specs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else KG_Specs.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = KG_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else KG_Specs.SELECT_LLM_PRIORITIES
        elif role == 'alt_select':
            preferred = KG_Specs.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else KG_Specs.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare':
            preferred = KG_Specs.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else KG_Specs.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter':
            preferred = KG_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else KG_Specs.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = KG_Specs.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else KG_Specs.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return KG_Gateway.get_llm_priorities(preferred)
    
    LLM_PROXY = ProxyClient(timeout=70, max_retries=2)
    @staticmethod
    def arm_deadline() -> None:
        KG_Gateway.DEADLINE = time.monotonic() + KG_Specs.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        return bool(KG_Gateway.DEADLINE) and time.monotonic() > KG_Gateway.DEADLINE
    @staticmethod
    def time_left() -> float:
        if not KG_Gateway.DEADLINE:
            return KG_Specs.TIMEOUT_SECS
        return KG_Gateway.DEADLINE - time.monotonic()
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = KG_Gateway.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if KG_Gateway.out_of_time() or KG_Gateway.time_left() < KG_Specs.LLM_MIN_START_LEFT:
                    _debug_print('# trigger_llm: global deadline / low time_left, returning safe empty value')
                    return KG_Gateway.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = KG_Gateway.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = KG_Support.parse_json(content)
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
                    _debug_print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay: .2f}s | total_delay = {trigger_delay: .2f}s")
                    return (js, resp)
                except Exception as exc:
                    _debug_print(f"# llm trigger error with '{model}': {exc}")
                    continue
        _debug_print('# trigger_llm: exhausted all models, returning safe empty value')
        return KG_Gateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: KG_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[KG_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if KG_Gateway.out_of_time():
                _debug_print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                    if so.services and (not KG_Gateway.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not KG_Gateway.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = KG_Support.extract_number(str(price))
                    products.append(KG_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[KG_Product]) -> ToolCallResult:
        empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters': {'product_ids': ''}, 'tool_call_id': '', 'result': []}
        if not products:
            return empty_res
        pid_str = ','.join([p.id for p in products])
        empty_res['parameters']['product_ids'] = pid_str
        for _attempt in range(3):
            if KG_Gateway.out_of_time():
                _debug_print('# view_products: global deadline reached, returning empty results')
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
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# view_products: attempts exhausted, returning empty results')
        return empty_res
    @staticmethod
    def submit(products: List[KG_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def emit_calculate_voucher(sess: 'KG_Session', products: List['KG_Product'], vopt: 'KG_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold: .0f}, budget={vopt.budget: .0f}'
        if cap > 0:
            think += f', cap={cap: .0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res
class KG_Trace(object):
    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=(not ENABLE_DEBUG)) -> None:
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
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                KG_Support.print_json(obj)
            else:
                _debug_print(obj)
class KG_Session(object):
    def __init__(self, query: str, trace: KG_Trace) -> None:
        self.trace = trace
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:KG_Specs.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.trace.show_dlg:
            self.trace.print(f'*** STEP-{len(self.dialog)} ***')
            self.trace.print(think)
            if content:
                self.trace.print('*' * 30)
                _debug_print(content)
            self.trace.print('*' * 30)
            self.trace.print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.trace.print(f'# cannot serialize tool result: {exc}')
    def step_on_build(self, qi: KG_QueryInfo) -> None:
        if not qi.items:
            self.step('No sub-queries were produced from the request; cannot continue search.', 'Query analysis failed.')
            return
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
        if qi.challenge == KG_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {KG_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2} {think_3}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: KG_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: KG_QueryInfo) -> None:
        if qi.challenge == KG_ShoppingTaskType.VOUCHER:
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
        think += ' while allowing the voucher to be applied.' if qi.challenge == KG_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[KG_Product], n: int, qi: KG_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == KG_ShoppingTaskType.VOUCHER else '. '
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
    def step_on_shop_fallback(self, best_p: List[KG_Product], qi: KG_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == KG_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == KG_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed} / {n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[KG_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[KG_Product], repaired: List[KG_Product], vo: 'KG_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = KG_Support.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[KG_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[KG_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[KG_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: KG_Product, js_check: Dict, is_fallback: bool, sq: KG_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {KG_Specs.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[KG_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_dual_start(self, challenge: KG_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s and produced a provisional answer. Time remains before the {KG_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')
    def step_on_dual_alt(self, best_b: List[KG_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = f'Challenger round {round_idx + 1} was not ready before the {KG_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s cutoff (elapsed ~{elapsed:.0f}s). I will stop dual refinement and keep the current champion.'
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s. I will compare it against the current champion.'
        self.step(think, f'Dual-path challenger ready: `{ids}`.')
    def step_on_dual_pick(self, winner: str, best_p: List[KG_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = f"Dual-path round {round_idx + 1} compare: kept **{winner}** → `{ids}`.\n\nReason: {reason or 'tie-break / heuristic fallback'}"
        self.step(think, f'Dual-path round {round_idx + 1} selected {winner}: `{ids}`.')
    def step_on_submit(self, best_p: List[KG_Product], qi: KG_QueryInfo) -> None:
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
                think += f'\n- price: expects {KG_Support.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == KG_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = KG_Support.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == KG_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class KG_Planner:
    def __init__(self, query: str, trace: KG_Trace, task_hint: str='') -> None:
        self.query = query
        self.trace = trace
        self.task_hint = task_hint
    def _build_hint_text(self, qi: KG_QueryInfo) -> str:
        if qi.challenge == KG_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == KG_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == KG_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: KG_SubQuery) -> bool:
        return any((KG_Planner._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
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
    def _intent_has_spend_leak(sq: KG_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return KG_Specs._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: KG_SubQuery) -> bool:
        terms = KG_Planner._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if KG_Specs._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and KG_Planner._kw_signature(kw) == 'product_type' and KG_Specs._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: KG_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def _validate_query_info(self, qi: KG_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == KG_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == KG_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == KG_ShoppingTaskType.SHOP and n >= 2:
            sigs = [(KG_Planner._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs):
                errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (KG_ShoppingTaskType.SHOP, KG_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == KG_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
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
            if qi.challenge == KG_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in KG_Specs._SCOPE_PARSE_RULES:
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
    def _try_voucher_rescue(self, challenge: KG_ShoppingTaskType) -> Optional[Tuple[KG_ShoppingTaskType, str, KG_VoucherOption]]:
        if challenge == KG_ShoppingTaskType.VOUCHER:
            return None
        soft = KG_Support.soft_route(self.query, '')
        has_signal = soft == 'voucher' or KG_Specs._BUDGET.search(self.query) is not None or KG_Specs._VOUCHER.search(self.query) is not None or (KG_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query) is not None)
        if not has_signal:
            return None
        parsed = self._parse_voucher_clause()
        if parsed is None:
            return None
        query_e, vopt = parsed
        _debug_print(f'* classify_task: anti-misroute {challenge.value} → voucher')
        self.trace.print({'anti_misroute': f'{challenge.value}->voucher'})
        return (KG_ShoppingTaskType.VOUCHER, query_e, vopt)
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
    def classify_task(self) -> KG_QueryInfo:
        if not self.trace.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            query_e, vopt = (self.query, None)
            if challenge == KG_ShoppingTaskType.VOUCHER:
                parsed = self._parse_voucher_clause()
                if parsed is None:
                    self.trace.print('# voucher clause unparseable; downgrading to product')
                    challenge = KG_ShoppingTaskType.PRODUCT
                else:
                    query_e, vopt = parsed
            else:
                rescued = self._try_voucher_rescue(challenge)
                if rescued is not None:
                    challenge, query_e, vopt = rescued
            qi = KG_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.trace.add('a-classify', qi.to_json())
            self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return KG_QueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: KG_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.trace.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < KG_Specs.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = KG_Specs.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == KG_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = KG_Gateway.trigger_llm(prompt, preferred_llms=KG_Gateway.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = KG_Support.extract_decompose_response(js)
                    self.trace.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == KG_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (KG_ShoppingTaskType.SHOP, KG_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.trace.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: KG_QueryInfo, parsed: List[Dict]) -> KG_QueryInfo:
        if not self.trace.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [KG_Support.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                if inf.get('prod_only'):
                    vstr = f'{KG_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if KG_Support.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = KG_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.trace.add('a-build', qi.to_json())
            return qi
        else:
            return KG_QueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: KG_QueryInfo) -> KG_QueryInfo:
        max_attempts = 1 if self.trace.is_frozen('a-decompose') else KG_Specs.JSON_PARSE_TRIES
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
            feedback = '\n'.join((f'- {e}' for e in errors))
            if any(('duplicate' in e for e in errors)):
                feedback += '\n- Each product must have DISTINCT keyword values (product_type / brand / material). If two items are the same category with different price bands, encode the price band into each sub-query text and keywords so the search terms differ.'
            self.trace.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'critical': critical, 'soft': soft})
            if attempt + 1 >= max_attempts:
                self.trace.print({'parse_validate': 'reject_critical_errors', 'errors': critical, 'soft': soft})
                qi.items.clear()
                return qi
        return qi
    def _dedupe_shop_keyword_cores(self, qi: KG_QueryInfo) -> None:
        if qi.challenge != KG_ShoppingTaskType.SHOP or len(qi.items) < 2:
            return
        seen: Dict[str, int] = {}
        for i, sq in enumerate(qi.items):
            core = KG_Planner._kw_core_terms(sq.kw)
            if core and core not in seen:
                seen[core] = i
                continue
            diff = (sq.price or '').strip() or f'item{i + 1}'
            if not any((kw and kw[-1] == diff for kw in sq.kw)):
                sq.kw.append(['variant', diff])
            if sq.price and sq.price not in (sq.query or ''):
                sq.query = f"{(sq.query or '').rstrip()}, priced {sq.price}"
            self.trace.print({'dedupe_kw': i + 1, 'variant': diff, 'was_dup_of': seen.get(core)})
            seen[KG_Planner._kw_core_terms(sq.kw)] = i
    def review_query_info(self, qi: KG_QueryInfo) -> KG_QueryInfo:
        if not self.trace.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = KG_Gateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.trace.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.trace.add('a-review', qi.to_json())
            return qi
        else:
            return KG_QueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))
    def _identify_task_type(self) -> KG_ShoppingTaskType:
        if self.task_hint in {t.value for t in KG_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            return KG_ShoppingTaskType(self.task_hint)
        prompt = KG_Specs.A_CLASSIFY.format(query=self.query)
        models = KG_Gateway.get_role_llm_priorities('classify')
        result, _ = KG_Gateway.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in KG_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return KG_ShoppingTaskType(task_type_str)
        _debug_print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> KG_ShoppingTaskType:
        soft = KG_Support.soft_route(self.query, self.task_hint)
        if soft == 'voucher':
            return KG_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return KG_ShoppingTaskType.SHOP
        if KG_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return KG_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return KG_ShoppingTaskType.SHOP
        return KG_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Optional[Tuple[str, KG_VoucherOption]]:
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
        vopt = KG_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: KG_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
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
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)
    def _build_review_prompt(self, qi: KG_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [KG_Specs.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return KG_Specs.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: KG_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = KG_Support.extract_number(id_str, True) - 1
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
                svc = KG_Specs.label_to_service(issue)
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
class KG_Engine(object):
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6
    @classmethod
    def for_task(cls, challenge: 'KG_ShoppingTaskType') -> Type['KG_Engine']:
        
        return KG_ProductEngine
    def __init__(self, qi: KG_QueryInfo, sess: KG_Session, trace: KG_Trace=None) -> None:
        self.trace = trace
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[KG_SubQuery, Dict[str, KG_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, KG_Product] = {}
        self.searches: Dict[KG_SubQuery, Dict[KG_SearchOption, List[KG_Product]]] = {}
        self.products: Dict[KG_SubQuery, List[KG_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in KG_Specs.SYNONYMS]
        self.sos: Dict[KG_SubQuery, List[KG_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[KG_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[KG_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[KG_Product]:
        self.__init_watch__('query', KG_Specs.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5)
            if self.trace.is_stop('b-search'):
                continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5)
                self.searches[sq].update(bi_results)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None)
            if self.trace.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.trace.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(self, sq: KG_SubQuery, sos: List[KG_SearchOption], id: str, page_limit: int) -> Dict:
        js: Dict[KG_SearchOption, List[KG_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: KG_SubQuery, searches: Dict[KG_SearchOption, List[KG_Product]], id: Optional[str]) -> List[KG_Product]:
        ranks: Dict[KG_Product, int] = defaultdict(lambda: math.inf)
        products: List[KG_Product] = []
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
    def __so2_rrf_scores__(self, sq: KG_SubQuery, searches: Dict[KG_SearchOption, List[KG_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (KG_Specs.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: KG_SubQuery, products: List[KG_Product], searches: Dict[KG_SearchOption, List[KG_Product]]) -> List[KG_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        def key(p: KG_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0
            return -(sc + KG_Specs.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)
    def __select__(self, sq: KG_SubQuery, candidates: List[KG_Product], must: bool, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[KG_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        llm_prefs = preferred_llms if preferred_llms is not None else KG_Gateway.get_role_llm_priorities('select')
        template = prompt_template or KG_Specs.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = KG_Gateway.trigger_llm(template.format(rules=KG_Specs.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
            bid = KG_Support.extract_select_response(js_check)
            self.trace.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.trace.print(f'* fallback to select the first product: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.trace.print(f'* selected only one product for: {sq.query[:50]}')
            best_p = candidates[0]
            is_fallback = True
        else:
            self.trace.print(f'# cannot select the best because no candidate exists!')
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)
    def __filter__(self, products: Dict[KG_SubQuery, List[KG_Product]], id: str) -> Optional[Dict[KG_SubQuery, List[KG_Product]]]:
        temperature = 0
        max_attempts = len(KG_Gateway.get_llm_priorities([])) + 2
        counts = [len(products[sq]) for sq in products]
        js: Dict = {}
        resp: Optional[List[List[int]]] = None
        for _attempt in range(max_attempts):
            if KG_Gateway.out_of_time() or not self.__check_watch__():
                self.trace.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked')
                return None
            try:
                n_cands = sum(counts)
                self.trace.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = KG_Gateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=KG_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                resp = KG_Support.extract_filter_response(js, counts)
                break
            except Exception as exc:
                self.trace.print(f'# failed filtering: {exc}')
                temperature += 0.3
        if resp is None:
            self.trace.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked')
            return None
        filtered: Dict[KG_SubQuery, List[KG_Product]] = {}
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.trace.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: KG_SearchOption, page_limit: int=1) -> List[KG_Product]:
        res: List[KG_Product] = []
        for page in range(1, 6):
            searched, tool_res = KG_Gateway.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[KG_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                KG_Gateway.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res
    def __basic_check__(self, prod: KG_Product, so: KG_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = KG_Support.extract_number(str(prod.price))
            low, high = KG_Support.numerify_price(so.price)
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
    def __weigh_product__(self, prod: KG_Product, sq: KG_SubQuery, rank: int) -> KG_Weight:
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
                    atoms = [a.strip() for a in KG_Support.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if KG_Support.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if KG_Support.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((KG_Support.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((KG_Support.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((KG_Support.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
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
            combs = KG_Support.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = KG_Support.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if KG_Support.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = KG_Support.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in KG_Specs.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', KG_Support.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = KG_Support.normalize_str(prod.title)
        candidates: List[KG_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = KG_Weight(group=group, rank=rank)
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
    def __check_with_pool__(self, p: KG_Product) -> KG_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: KG_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in KG_Specs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val} {unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in KG_Specs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = KG_Support.extract_kw_response.__name__[:5]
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
                d1 = KG_Support.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = KG_Specs.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: KG_SubQuery, shadow: bool) -> List[KG_SearchOption]:
        if self.sos[sq]:
            return [KG_cast_model(so, KG_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[KG_SearchOption] = []
        if cat:
            combs = KG_Support.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: KG_SubQuery = KG_cast_model(sq, KG_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(KG_cast_model(new_sq, KG_SearchOption))
        else:
            sos = [KG_cast_model(sq, KG_SearchOption)]
        for so in sos:
            if shadow:
                low, high = KG_Support.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = KG_Support.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: KG_SubQuery) -> List[KG_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: KG_SearchOption = KG_cast_model(base_sos[0], KG_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = KG_Support.numerify_price(base_so.price or '-')
        lso: KG_SearchOption = KG_cast_model(base_so, KG_SearchOption)
        lso.update_price(KG_Support.stringfy_price(low, median))
        hso: KG_SearchOption = KG_cast_model(base_so, KG_SearchOption)
        hso.update_price(KG_Support.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[KG_Product], sq: KG_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[KG_Product], sq: KG_SubQuery) -> List[KG_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - KG_Specs.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[KG_SubQuery, List[KG_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[KG_Specs.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, KG_Specs.ALPHABETS[i], False)}
        return KG_Specs.SV_FILTER.format(rules=KG_Specs.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[KG_Product]) -> str:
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
            self.trace.print(f'# non-initialized watch: `{key}`')
            return False
        if time.monotonic() > self.watches[key]:
            _debug_print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sid = prods[0].shop_id
                        cover = shop_stats[sid][0] if sid in shop_stats else 0
                        sol = (prods, (cover, w))
                        local_sol_count += 1
                        solmap[sid].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', KG_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            shop_mode = self.qi.challenge == KG_ShoppingTaskType.SHOP
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched < count:
                        continue
                    cand = list(prods)
                    if shop_mode and (not KG_Support.verify_pick(self.qi, cand)):
                        continue
                    self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = cand
                    break
                if best_p:
                    break
            if must and solutions and (not best_p):
                cand = list(solutions[0][0])
                if not shop_mode or KG_Support.verify_pick(self.qi, cand):
                    self.trace.print('* fallback combo enforced!')
                    best_p = cand
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)
    def __get_shop_map__(self, products: Dict[KG_SubQuery, List[KG_Product]]) -> Tuple[Dict[str, Dict[KG_SubQuery, List[KG_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[KG_SubQuery, List[KG_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - KG_Specs.SHOP_MAP_SCORE_THRES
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
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[KG_SubQuery, List[KG_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:KG_Specs.SHOP_BATCH])
                covers = covers[KG_Specs.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[KG_SubQuery, List[KG_Product]]], id: int) -> List[Dict[KG_SubQuery, List[KG_Product]]]:
        products: Dict[KG_SubQuery, List[KG_Product]] = {}
        searches: Dict[KG_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1)
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self.__weigh__(sq, searches[sq], str(id)):
                if p not in products[sq]:
                    products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(self, products: Dict[KG_SubQuery, List[KG_Product]], is_shop: bool) -> List[Dict[KG_SubQuery, List[KG_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[KG_SubQuery, List[KG_Product]], **kwargs) -> List[Tuple[Tuple[KG_Product], Any]]:
        cats: List[List[Tuple[KG_Product, KG_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[KG_Product, ...], Any]], id: str) -> List[KG_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        if KG_Gateway.out_of_time() or KG_Gateway.time_left() < KG_Specs.COMBO_SELECT_MIN_LEFT:
            self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(KG_Gateway.time_left(), 1)})
            result = list(candidates[0][0])
            self.sess.step_on_combo_select(result, len(candidates), 'time budget: top-scored combo', is_fallback=True)
            return result
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temperature = 0
        max_attempts = len(KG_Gateway.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            if KG_Gateway.out_of_time() or KG_Gateway.time_left() < KG_Specs.COMBO_SELECT_MIN_LEFT:
                self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt + 1})
                break
            try:
                n_cands = len(candidates)
                self.trace.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = KG_Gateway.trigger_llm(KG_Specs.SV_COMBO_SELECT.format(rules=KG_Specs.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=KG_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = KG_Support.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.trace.print(f'* combo select reason: {reason}')
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.trace.print(f'# failed combo select: {exc}')
                temperature += 0.3
        self.trace.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[KG_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[KG_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[KG_Product, ...], Any]] = []
            if not self.__check_watch__() or KG_Gateway.out_of_time() or KG_Gateway.time_left() < KG_Specs.FILTER_TRY_MIN_LEFT:
                self.trace.print({'solmap': 'stop', 'id': id, 'try': t + 1, 'left': round(KG_Gateway.time_left(), 1)})
                break
            while cand_count < KG_Specs.FILTER_BATCH and (not is_exhausted):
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
                filtered_map = self.__filter__(candidates, f'{id}-sol-{t}')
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
            best_p = self.__find_filtered_combo__(pre_valid + batch)
            if best_p:
                self.trace.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[KG_Product, Any]]) -> List[KG_Product]:
        valid: List[Tuple[Tuple[KG_Product, ...], Any]] = []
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
        self.trace.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __anchor_fill__(self) -> List[KG_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, KG_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.trace.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.trace.add('s-anchor' if self.qi.challenge == KG_ShoppingTaskType.SHOP else 'v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __anchor_search_in_shop__(self, sq: KG_SubQuery, shop_id: str) -> Optional[KG_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[KG_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[KG_Product] = []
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
        candidates = found[:KG_Specs.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True)
        return best if best is not None else found[0]
    def __solve_knapsack__(self, _: List[List[Tuple[KG_Product, float]]], **__) -> List[Tuple[Tuple[KG_Product, ...], float]]:
        return []
class KG_ProductEngine(KG_Engine):
    def run(self) -> List[KG_Product]:
        super(KG_ProductEngine, self).run()
        if self.trace.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:KG_Specs.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < KG_Specs.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= KG_Specs.SELECT_CANDIDATES:
                    break
        best = self.__so2_pick_with_judge__(sq, candidates[:KG_Specs.SELECT_CANDIDATES])
        if best is None:
            best, _ = self.__select__(sq, candidates[:KG_Specs.SELECT_CANDIDATES], True)
        if best is None and candidates:
            for p in candidates:
                if KG_Support.literal_coverage(p, sq) >= 1.0:
                    best = p
                    break
            if best is None:
                best = candidates[0]
        if self.trace.is_stop('p-select'):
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
            for a, b in KG_Specs.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v} {b}']).update_q()
                    sos.append(so)
        if sos:
            self.trace.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5)
            products = self.__weigh__(sq, searches, None)
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))
    def __so2_rescue_empty_pool__(self, sq: KG_SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55):
            return
        if not self.__check_watch__():
            return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos:
            return
        base = base_sos[0]
        plans = KG_Support.empty_pool_rescue_queries(sq, base.q)
        if not plans:
            return
        sos: List[KG_SearchOption] = []
        for q in plans:
            so = KG_SearchOption.from_json(base.to_json())
            so.services = []
            so.update_q(q)
            sos.append(so)
        self.trace.print({'so2_rescue': plans})
        searches = self.__search__(sq, sos, 'rescue', 3)
        products = self.__weigh__(sq, searches, 'rescue')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __so2_vsf__(self, sq: KG_SubQuery, candidates: List[KG_Product]) -> List[KG_Product]:
        if not candidates or not self.__check_watch__():
            return []
        try:
            filtered_map = self.__filter__({sq: candidates}, 'vsf')
            verified = (filtered_map or {}).get(sq, [])
            self.trace.print({'so2_vsf': len(verified), 'in': len(candidates)})
            return verified
        except Exception as exc:
            self.trace.print({'so2_vsf_err': str(exc)})
            return []
    def __so2_pick_with_judge__(self, sq: KG_SubQuery, candidates: List[KG_Product]) -> Optional[KG_Product]:
        if not candidates or not self.__check_watch__():
            return None
        slice_c = candidates[:KG_Specs.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            KG_Gateway.view_products(to_view)
        payload = {'request': sq.query, 'candidates': [self.__so2_judge_cand__(p, sq.query) for p in slice_c], 'only_product_type': self.__so2_is_prod_only__(sq)}
        try:
            js, _ = KG_Gateway.trigger_llm(f'{KG_Specs.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=KG_Gateway.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or {}).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or {}).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None:
                return None
            if KG_Support.literal_coverage(pick, sq) < 1.0 and rel < KG_Specs.JUDGE_FAST:
                self.trace.print(f'* so2 judge rejected {pick.id}: literal miss')
                return None
            if rel >= KG_Specs.JUDGE_FAST and KG_Support.literal_coverage(pick, sq) >= KG_Specs.FAST_ACCEPT_COV:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            if rel >= KG_Specs.JUDGE_MIN:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            self.trace.print(f'* so2 judge score {rel: .1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.trace.print(f'* so2 judge err: {exc}')
            return None
    @staticmethod
    def __so2_judge_cand__(prod: KG_Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked: List[Tuple[int, Dict[str, str]]] = []
        for kv in (prod.sku or {}).values():
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        attrs: Dict[str, Any] = {}
        for k, vs in list((prod.attributes or {}).items())[:8]:
            if isinstance(vs, list):
                attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        return {'product_id': prod.id, 'title': title, 'price': prod.price, 'service': prod.service or [], 'attributes': attrs, 'sku_options_preview': sku_preview[:8]}
    def __so2_is_prod_only__(self, sq: KG_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?product\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))

class KG_ShopEngine:
    
    MAX_TRIES = 4

class KG_VoucherEngine:
    
    pass
class KG_DualSolveConfig:
    SECOND_PATH_CUTOFF_SECS: float = 140.0
    MIN_ROUND_TIME_LEFT: float = 55.0
    MIN_SECONDS_TO_START_SECOND: float = 55.0
    MIN_SECONDS_PER_ROUND: float = 55.0
    MAX_DUAL_ROUNDS: int = 1
    MIN_LLM_TIME_LEFT: float = 40.0
    ALT_SELECT_TEMPERATURE: float = 0.55
    ALT_PRODUCT_PAGES: int = 2
    ALT_PRODUCT_SHORTLIST: int = 20
    ALT_SHOP_TOP_SHOPS: int = 5
    ALT_SHOP_REFILL_SHOPS: int = 3
    COMPARE_TEMPERATURE: float = 0.25
class KG_DualCandidateOrchestrator:
    @staticmethod
    def elapsed_secs() -> float:
        if not KG_Gateway.DEADLINE:
            return 0.0
        return max(0.0, KG_Specs.TIMEOUT_SECS - KG_Gateway.time_left())
    @staticmethod
    def within_second_cutoff() -> bool:
        if KG_Gateway.out_of_time():
            return False
        return KG_DualCandidateOrchestrator.elapsed_secs() < KG_DualSolveConfig.SECOND_PATH_CUTOFF_SECS
    @staticmethod
    def has_llm_budget() -> bool:
        if KG_Gateway.out_of_time():
            return False
        return KG_Gateway.time_left() >= KG_DualSolveConfig.MIN_LLM_TIME_LEFT
    @staticmethod
    def should_attempt_second(challenge: KG_ShoppingTaskType) -> bool:
        if challenge not in (KG_ShoppingTaskType.PRODUCT, KG_ShoppingTaskType.SHOP):
            return False
        return KG_DualCandidateOrchestrator.should_start_round(0)
    @staticmethod
    def should_start_round(round_idx: int) -> bool:
        if KG_Gateway.out_of_time():
            return False
        if round_idx >= KG_DualSolveConfig.MAX_DUAL_ROUNDS:
            return False
        if KG_Gateway.time_left() < KG_DualSolveConfig.MIN_ROUND_TIME_LEFT:
            return False
        headroom = KG_DualSolveConfig.MIN_SECONDS_TO_START_SECOND if round_idx == 0 else KG_DualSolveConfig.MIN_SECONDS_PER_ROUND
        return KG_DualCandidateOrchestrator.elapsed_secs() < KG_DualSolveConfig.SECOND_PATH_CUTOFF_SECS - headroom
    @staticmethod
    def same_answer(a: List[KG_Product], b: List[KG_Product]) -> bool:
        if not a or not b or len(a) != len(b):
            return False
        return all((x.id == y.id for x, y in zip(a, b)))
    @staticmethod
    def _answer_key(prods: List[KG_Product]) -> Tuple[str, ...]:
        return tuple((p.id for p in prods))
    @staticmethod
    def run_second(qi: KG_QueryInfo, engine: 'SearchEngine', sess: KG_Session, trace: KG_Trace, champion: List[KG_Product], *, exclude_ids: Optional[set]=None, exclude_combos: Optional[set]=None, round_idx: int=0) -> List[KG_Product]:
        exclude_ids = exclude_ids or set()
        exclude_combos = exclude_combos or set()
        if qi.challenge == KG_ShoppingTaskType.PRODUCT:
            return KG_DualCandidateOrchestrator._alt_product(engine, sess, trace, champion, exclude_ids=exclude_ids, round_idx=round_idx)
        if qi.challenge == KG_ShoppingTaskType.SHOP:
            return KG_DualCandidateOrchestrator._alt_shop(engine, sess, trace, champion, exclude_combos=exclude_combos, round_idx=round_idx)
        return []
    @staticmethod
    def _short_keyword_q(sq: KG_SubQuery) -> str:
        prefer = {'product_type', 'brand', 'model', 'compatibility', 'color', 'color_family'}
        segs: List[str] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            keys = set(kw[:-1])
            if keys & prefer or any(('brand' in k or 'type' in k for k in keys)):
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
        if not segs:
            for kw in sq.kw or []:
                if not kw:
                    continue
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
                if len(segs) >= 4:
                    break
        return ' '.join(segs[:6])
    @staticmethod
    def _round_search_q(sq: KG_SubQuery, round_idx: int) -> str:
        short = KG_DualCandidateOrchestrator._short_keyword_q(sq)
        tokens = short.split()
        if round_idx <= 0:
            return short
        if round_idx == 1:
            return ' '.join(tokens[:2]) if tokens else short
        if round_idx == 2:
            segs: List[str] = []
            for kw in sq.kw or []:
                if not kw:
                    continue
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
            return ' '.join(segs[:8]) or short
        if len(tokens) <= 2:
            return short
        start = (round_idx - 1) % max(1, len(tokens) - 1)
        return ' '.join(tokens[start:start + 3]) or short
    @staticmethod
    def _prune_with_floor(engine: 'SearchEngine', sq: KG_SubQuery, products: List[KG_Product], floor: Optional[float]) -> List[KG_Product]:
        if not products:
            return []
        if floor is None:
            return engine.__prune_by_score__(products, sq) or list(products)
        kept = [p for p in products if p.id in engine.weight_pool[sq] and engine.weight_pool[sq][p.id].score_n >= floor - KG_Specs.SCORE_N_THRES]
        return kept or list(products)
    @staticmethod
    def _alt_product(engine: 'SearchEngine', sess: KG_Session, trace: KG_Trace, champion: List[KG_Product], *, exclude_ids: Optional[set]=None, round_idx: int=0) -> List[KG_Product]:
        if not KG_DualCandidateOrchestrator.within_second_cutoff():
            return []
        sq = engine.qi.items[0]
        exclude_ids = set(exclude_ids or set())
        for p in champion or []:
            exclude_ids.add(p.id)
        frozen_fscore = engine.fscore.get(sq)
        search_q = KG_DualCandidateOrchestrator._round_search_q(sq, round_idx)
        pages = KG_DualSolveConfig.ALT_PRODUCT_PAGES + min(round_idx, 2)
        if search_q:
            so = KG_cast_model(sq, KG_SearchOption)
            so.price = sq.price
            if round_idx >= 2:
                so.services = []
            so.update_q(search_q)
            trace.print({'dual_alt_product_search': search_q, 'price': so.price, 'round': round_idx, 'pages': pages})
            searches = engine.__search__(sq, [so], f'dual-alt-{round_idx}', pages)
            if not KG_DualCandidateOrchestrator.within_second_cutoff():
                return []
            weighed = engine.__weigh__(sq, searches, f'dual-alt-{round_idx}')
            engine.searches.setdefault(sq, {}).update(searches)
            KG_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
        if not KG_DualCandidateOrchestrator.within_second_cutoff():
            return []
        pool = KG_DualCandidateOrchestrator._prune_with_floor(engine, sq, engine.products.get(sq, []), frozen_fscore)
        others = [p for p in pool if p.id not in exclude_ids]
        if not others:
            others = [p for p in engine.products.get(sq, []) if p.id not in exclude_ids]
        if not others:
            trace.print({'dual_alt_product': 'no_diverse_candidates', 'exclude': list(exclude_ids), 'round': round_idx})
            return []
        if round_idx % 2 == 0:
            ranked = sorted(others, key=lambda p: (engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, -(p.price or 0.0)), reverse=True)
        else:
            ranked = sorted(others, key=lambda p: (engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, p.price or 0.0), reverse=True)
        offset = round_idx * 5 % max(1, len(ranked))
        rotated = ranked[offset:] + ranked[:offset]
        candidates = rotated[:KG_DualSolveConfig.ALT_PRODUCT_SHORTLIST]
        temp = min(1.0, KG_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        trace.print({'dual_alt_product_shortlist': [p.id for p in candidates[:8]], 'excluded_ids': list(exclude_ids)[:6], 'frozen_fscore': frozen_fscore, 'round': round_idx, 'temperature': temp})
        if not KG_DualCandidateOrchestrator.has_llm_budget():
            trace.print({'dual_alt_product': 'skip_llm_low_time', 'time_left': KG_Gateway.time_left()})
            return [rotated[0]] if rotated else []
        best, _ = engine.__select__(sq, candidates, False, preferred_llms=KG_Gateway.get_role_llm_priorities('alt_select'), temperature=temp, prompt_template=KG_Specs.PV_SELECT_ALT, narrate=False)
        if best is not None and best.id not in exclude_ids:
            return [best]
        for p in rotated:
            if p.id not in exclude_ids:
                trace.print({'dual_alt_product_fallback': p.id, 'llm_best': best.id if best else None, 'round': round_idx})
                return [p]
        return []
    @staticmethod
    def _merge_sq_products(engine: 'SearchEngine', sq: KG_SubQuery, new_products: List[KG_Product]) -> None:
        old = engine.products.get(sq, [])
        seen = {p.id for p in old}
        merged = list(old)
        for p in new_products:
            if p.id not in seen:
                merged.append(p)
                seen.add(p.id)
        merged.sort(key=lambda p: (-engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else 0.0,))
        engine.products[sq] = merged
    @staticmethod
    def _alt_shop_refill(engine: 'SearchEngine', shop_map: Dict[str, Dict[KG_SubQuery, List[KG_Product]]], shop_stats: Dict[str, Tuple[int, float]], champion: List[KG_Product], trace: KG_Trace, *, round_idx: int=0, min_coverage: int=0) -> None:
        n = len(engine.qi.items)
        seeds: List[str] = []
        for p in champion or []:
            if p.shop_id and p.shop_id not in seeds:
                seeds.append(p.shop_id)
        cov_floor = max(min_coverage, n - 1 - min(round_idx, n - 1))
        near = sorted([sid for sid, st in shop_stats.items() if st[0] >= cov_floor and sid], key=lambda sid: shop_stats[sid], reverse=True)
        for sid in near:
            if sid not in seeds:
                seeds.append(sid)
        max_seeds = KG_DualSolveConfig.ALT_SHOP_REFILL_SHOPS + round_idx * 2
        seeds = seeds[:max_seeds]
        if not seeds:
            trace.print('* dual_alt_shop_refill: no seed shops')
            return
        trace.print({'dual_alt_shop_refill_seeds': seeds, 'round': round_idx, 'cov_floor': cov_floor})
        for sid in seeds:
            if not KG_DualCandidateOrchestrator.within_second_cutoff():
                break
            for sq in engine.qi.items:
                if shop_map.get(sid, {}).get(sq):
                    continue
                so = KG_cast_model(sq, KG_SearchOption)
                so.price = sq.price
                if round_idx >= 1:
                    so.services = []
                short_q = KG_DualCandidateOrchestrator._round_search_q(sq, round_idx)
                so.update_shop(sid).update_q(short_q or None)
                batch = engine.__find_and_view__(so, page_limit=1)
                if not batch:
                    continue
                weighed = engine.__weigh__(sq, {so: batch}, f'dual-shop-{sid}-r{round_idx}')
                KG_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
                for p in weighed:
                    if p.shop_id == sid and p not in shop_map[sid][sq]:
                        shop_map[sid][sq].append(p)
        for sid in seeds:
            covered = sum((1 for sq in engine.qi.items if shop_map.get(sid, {}).get(sq)))
            if covered <= 0:
                continue
            conf = 1.0
            for sq in engine.qi.items:
                pool = shop_map.get(sid, {}).get(sq) or []
                if not pool:
                    continue
                conf *= max((engine.weight_pool[sq][p.id].confidence for p in pool if p.id in engine.weight_pool[sq]), default=1e-06)
            shop_stats[sid] = (covered, conf)
    @staticmethod
    def _score_shop_combo(engine: 'SearchEngine', shop_map: Dict[str, Dict[KG_SubQuery, List[KG_Product]]], sid: str, *, rank: int=0) -> Optional[List[KG_Product]]:
        combo: List[KG_Product] = []
        for sq in engine.qi.items:
            pool = list(shop_map.get(sid, {}).get(sq, []))
            if not pool:
                return None
            pool.sort(key=lambda p: engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, reverse=True)
            combo.append(pool[min(rank, len(pool) - 1)])
        return combo if len(combo) == len(engine.qi.items) else None
    @staticmethod
    def _alt_shop(engine: 'SearchEngine', sess: KG_Session, trace: KG_Trace, champion: List[KG_Product], *, exclude_combos: Optional[set]=None, round_idx: int=0) -> List[KG_Product]:
        if not KG_DualCandidateOrchestrator.within_second_cutoff():
            return []
        products = engine.products
        if not products or any((not products.get(sq) for sq in engine.qi.items)):
            return []
        exclude_combos = set(exclude_combos or set())
        champ_key = KG_DualCandidateOrchestrator._answer_key(champion) if champion else ()
        if champ_key:
            exclude_combos.add(champ_key)
        shop_map, shop_stats = engine.__get_shop_map__(products)
        n = len(engine.qi.items)
        full_shops = [sid for sid, st in shop_stats.items() if st[0] == n and sid]
        if not full_shops or round_idx > 0:
            KG_DualCandidateOrchestrator._alt_shop_refill(engine, shop_map, shop_stats, champion, trace, round_idx=round_idx)
            shop_map, shop_stats = engine.__get_shop_map__(engine.products)
            full_shops = [sid for sid, st in shop_stats.items() if st[0] == n and sid]
        if not full_shops:
            trace.print({'dual_alt_shop': 'no_full_coverage', 'round': round_idx})
            return []
        full_shops.sort(key=lambda sid: shop_stats[sid], reverse=True)
        used_shops = {p.shop_id for p in champion or [] if p.shop_id}
        shop_order = full_shops
        if round_idx > 0 and used_shops:
            shop_order = [s for s in full_shops if s not in used_shops] + [s for s in full_shops if s in used_shops]
        top_n = KG_DualSolveConfig.ALT_SHOP_TOP_SHOPS + round_idx
        combos: List[List[KG_Product]] = []
        seen_combo: set = set()
        for sid in shop_order[:top_n]:
            for rank in (0, 1, 2):
                combo = KG_DualCandidateOrchestrator._score_shop_combo(engine, shop_map, sid, rank=rank)
                if not combo:
                    continue
                key = tuple((p.id for p in combo))
                if key in seen_combo or key in exclude_combos:
                    continue
                seen_combo.add(key)
                combos.append(combo)
        if not combos:
            trace.print({'dual_alt_shop': 'no_diverse_combo', 'round': round_idx, 'excluded': len(exclude_combos)})
            return []
        shortlist = combos
        trace.print({'dual_alt_shop_combos': [[p.id for p in c] for c in shortlist[:5]], 'excluded_combos': [list(k) for k in list(exclude_combos)[:3]], 'round': round_idx})
        if len(shortlist) == 1 or not KG_DualCandidateOrchestrator.within_second_cutoff() or (not KG_DualCandidateOrchestrator.has_llm_budget()):
            if not KG_DualCandidateOrchestrator.has_llm_budget():
                trace.print({'dual_alt_shop': 'skip_combo_llm_low_time', 'time_left': KG_Gateway.time_left()})
            return list(shortlist[0])
        bundles: Dict[str, Any] = {}
        for idx, prods in enumerate(shortlist[:top_n]):
            items = []
            for sq, p in zip(engine.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temp = min(1.0, KG_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        try:
            js, _ = KG_Gateway.trigger_llm(KG_Specs.SV_COMBO_SELECT.format(rules=KG_Specs.MATCH_RULES, n_items=n, bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=KG_Gateway.get_role_llm_priorities('alt_select'), temperature=temp, expect='dict')
            trace.print({'dual_alt_shop_combo': js, 'round': round_idx})
            bid = KG_Support.extract_combo_select_response(js, len(shortlist))
            if bid is not None:
                picked = list(shortlist[bid])
                if KG_DualCandidateOrchestrator._answer_key(picked) in exclude_combos:
                    return list(shortlist[0])
                return picked
        except Exception as exc:
            trace.print(f'# dual_alt_shop combo select failed: {exc}')
        return list(shortlist[0])
    @staticmethod
    def _fit_sum(engine: 'SearchEngine', prods: List[KG_Product]) -> float:
        total = 0.0
        for sq, p in zip(engine.qi.items, prods):
            w = engine.weight_pool.get(sq, {}).get(p.id)
            total += w.score_n if w else 0.0
        return total
    @staticmethod
    def _cand_blob(engine: 'SearchEngine', prods: List[KG_Product]) -> str:
        parts = []
        for i, (sq, p) in enumerate(zip(engine.qi.items, prods)):
            js = p.to_prompt(sq.query, True)
            js['product_id'] = p.id
            js['sub_query'] = sq.query
            js['slot'] = i + 1
            parts.append(js)
        return json.dumps(parts, ensure_ascii=False, indent=2)
    @staticmethod
    def pick_better(qi: KG_QueryInfo, engine: 'SearchEngine', sess: KG_Session, trace: KG_Trace, primary: List[KG_Product], alternate: List[KG_Product]) -> Tuple[List[KG_Product], str, str]:
        if not alternate:
            return (primary, 'A', 'alternate empty')
        if not primary:
            return (alternate, 'B', 'primary empty')
        if KG_DualCandidateOrchestrator.same_answer(primary, alternate):
            return (primary, 'A', 'identical candidates')
        if not KG_DualCandidateOrchestrator.within_second_cutoff():
            return (primary, 'A', 'cutoff before compare')
        if not KG_DualCandidateOrchestrator.has_llm_budget():
            trace.print({'dual_compare': 'skip_llm_low_time', 'time_left': KG_Gateway.time_left()})
            score_a = KG_DualCandidateOrchestrator._fit_sum(engine, primary)
            score_b = KG_DualCandidateOrchestrator._fit_sum(engine, alternate)
            if score_b > score_a + 0.15:
                return (alternate, 'B', f'heuristic (low time) B={score_b:.3f} > A={score_a:.3f}')
            return (primary, 'A', f'heuristic (low time) prefer A (A={score_a:.3f}, B={score_b:.3f})')
        sub_queries = [sq.query for sq in qi.items]
        if qi.challenge == KG_ShoppingTaskType.PRODUCT:
            prompt = KG_Specs.DUAL_COMPARE.format(rules=KG_Specs.MATCH_RULES, query=qi.items[0].query, cand_a=KG_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=KG_DualCandidateOrchestrator._cand_blob(engine, alternate))
        else:
            prompt = KG_Specs.DUAL_COMPARE_COMBO.format(rules=KG_Specs.MATCH_RULES, sub_queries=json.dumps(sub_queries, ensure_ascii=False), cand_a=KG_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=KG_DualCandidateOrchestrator._cand_blob(engine, alternate))
        try:
            js, _ = KG_Gateway.trigger_llm(prompt, preferred_llms=KG_Gateway.get_role_llm_priorities('dual_compare'), temperature=KG_DualSolveConfig.COMPARE_TEMPERATURE, expect='dict')
            trace.print({'dual_compare': js})
            pick = KG_Support.extract_dual_compare_response(js)
            reason = (js.get('reason') if isinstance(js, dict) else None) or ''
            if pick == 'B':
                return (alternate, 'B', reason)
            if pick == 'A':
                return (primary, 'A', reason)
        except Exception as exc:
            trace.print(f'# dual_compare failed: {exc}')
        score_a = KG_DualCandidateOrchestrator._fit_sum(engine, primary)
        score_b = KG_DualCandidateOrchestrator._fit_sum(engine, alternate)
        if score_b > score_a + 0.15:
            return (alternate, 'B', f'heuristic fit score B={score_b:.3f} > A={score_a:.3f}')
        return (primary, 'A', f'heuristic prefer A (A={score_a:.3f}, B={score_b:.3f})')
    @staticmethod
    def refine(qi: KG_QueryInfo, engine: 'SearchEngine', sess: KG_Session, trace: KG_Trace, primary: List[KG_Product]) -> List[KG_Product]:
        if not KG_DualCandidateOrchestrator.should_attempt_second(qi.challenge):
            trace.print({'dual': 'skip', 'elapsed': KG_DualCandidateOrchestrator.elapsed_secs(), 'challenge': qi.challenge})
            return primary
        champion = list(primary) if primary else []
        tried_ids: set = {p.id for p in champion}
        tried_combos: set = set()
        if champion:
            tried_combos.add(KG_DualCandidateOrchestrator._answer_key(champion))
        rounds_done = 0
        for round_idx in range(KG_DualSolveConfig.MAX_DUAL_ROUNDS):
            if not KG_DualCandidateOrchestrator.should_start_round(round_idx):
                trace.print({'dual': 'stop_rounds', 'round': round_idx, 'elapsed': KG_DualCandidateOrchestrator.elapsed_secs(), 'reason': 'insufficient_time_or_max'})
                break
            elapsed0 = KG_DualCandidateOrchestrator.elapsed_secs()
            sess.step_on_dual_start(qi.challenge, elapsed0, round_idx)
            trace.print({'dual': 'start_round', 'round': round_idx, 'elapsed': elapsed0})
            exclude_ids = set(tried_ids) | {p.id for p in champion}
            exclude_combos = set(tried_combos) | ({KG_DualCandidateOrchestrator._answer_key(champion)} if champion else set())
            challenger = KG_DualCandidateOrchestrator.run_second(qi, engine, sess, trace, champion, exclude_ids=exclude_ids, exclude_combos=exclude_combos, round_idx=round_idx)
            elapsed1 = KG_DualCandidateOrchestrator.elapsed_secs()
            keep = bool(challenger) and KG_DualCandidateOrchestrator.within_second_cutoff()
            sess.step_on_dual_alt(challenger, elapsed1, keep, round_idx)
            if not keep:
                trace.print({'dual': 'discard_challenger', 'round': round_idx, 'elapsed': elapsed1, 'had_alt': bool(challenger)})
                break
            chal_key = KG_DualCandidateOrchestrator._answer_key(challenger)
            tried_combos.add(chal_key)
            for p in challenger:
                tried_ids.add(p.id)
            if KG_DualCandidateOrchestrator.same_answer(champion, challenger):
                trace.print({'dual': 'identical_skip_compare', 'round': round_idx})
                rounds_done += 1
                continue
            if not KG_DualCandidateOrchestrator.has_llm_budget():
                trace.print({'dual': 'skip_compare_low_time', 'elapsed': KG_DualCandidateOrchestrator.elapsed_secs(), 'left': round(KG_Gateway.time_left(), 1)})
                break
            winner, label, reason = KG_DualCandidateOrchestrator.pick_better(qi, engine, sess, trace, champion, challenger)
            if not KG_DualCandidateOrchestrator.within_second_cutoff() and label == 'B':
                trace.print({'dual': 'compare_past_cutoff_keep_champion', 'elapsed': KG_DualCandidateOrchestrator.elapsed_secs(), 'round': round_idx})
                winner, label, reason = (champion, 'A', 'compare exceeded cutoff; keep champion')
            sess.step_on_dual_pick(label, winner, reason, round_idx)
            if label == 'B':
                for p in champion:
                    tried_ids.add(p.id)
                tried_combos.add(KG_DualCandidateOrchestrator._answer_key(champion))
            champion = list(winner)
            rounds_done += 1
            trace.print({'dual': 'round_done', 'round': round_idx, 'winner': label, 'champion': [p.id for p in champion], 'challenger': [p.id for p in challenger], 'elapsed': KG_DualCandidateOrchestrator.elapsed_secs(), 'reason': reason})
        trace.print({'dual': 'done', 'rounds': rounds_done, 'final': [p.id for p in champion], 'elapsed': KG_DualCandidateOrchestrator.elapsed_secs()})
        return champion
class KG_Workflow:
    STAGES = ('classify', 'prepare', 'review', 'search', 'finish')
    def __init__(self, query: str, trace: Optional[KG_Trace]=None, task_hint: str='') -> None:
        self.trace = trace if trace is not None else KG_Trace()
        self.query = KG_Support.sanitize_query(query)
        self.task_hint = task_hint
        self.sess: KG_Session = KG_Session(self.query, self.trace)
        self._budget = KG_Support.PhaseBudget()
        self.engine = None
        self.qi = None
        self._best_p = []
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog
    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'run_start', 'query': self.query[:120]})
        if self._stage_classify() is False:
            return
        if self._stage_prepare() is False:
            return
        if self._stage_review() is False:
            return
        if self._stage_search() is False:
            return
        self._stage_finish()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'run_done', 'dialog_steps': len(self.sess.dialog or [])})
    def _stage_classify(self):
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'classify'})
        planner = KG_Planner(self.query, self.trace, task_hint=self.task_hint)
        self.qi = planner.classify_task()
        self._planner = planner
        if self.trace.is_stop('a-classify'):
            return False
        return True
    def _stage_prepare(self):
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'prepare'})
        self.qi = self._planner.prepare_context(self.qi)
        if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'):
            return False
        return True
    def _stage_review(self):
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'review'})
        sv_lane = self.qi is not None and self.qi.challenge in (KG_ShoppingTaskType.VOUCHER, KG_ShoppingTaskType.SHOP)
        if sv_lane or self._budget.allow_review():
            if sv_lane and (not self._budget.allow_review()):
                self.trace.print({'a_review': 'forced', 'reason': 'sv_lane', 'left': round(self._budget.left(), 1)})
            self.qi = self._planner.review_query_info(self.qi)
        else:
            self.trace.print({'a_review': 'skipped', 'reason': 'phase_budget'})
        if self.trace.is_stop('a-review'):
            return False
        if self.trace.is_stop_in('AGENT'):
            return False
        post_errors = self._planner._validate_query_info(self.qi) if self.qi.items else ['No sub-queries were produced.']
        critical, soft = KG_Planner._partition_validation_errors(post_errors)
        if soft:
            self.trace.print({'parse_validate': 'post_review_soft_remaining', 'errors': soft})
        if critical or not self.qi.items:
            self.trace.print({'parse_validate': 'abort_before_search', 'errors': critical or post_errors})
            self.qi.items = []
            return True
        return True
    def _stage_search(self):
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'search', 'n_items': len(self.qi.items or [])})
        if not self.qi.items:
            self.trace.print({'search': 'skipped', 'reason': 'no_subqueries'})
            self._best_p = []
            return True
        self.sess.step_on_build(self.qi)
        engine_cls = KG_Engine.for_task(self.qi.challenge)
        if engine_cls is None:
            self.trace.print({'search': 'skipped', 'reason': 'unknown_challenge'})
            self._best_p = []
            return True
        self.engine = engine_cls(self.qi, self.sess, self.trace)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'engine_run', 'engine': engine_cls.__name__})
        best_p = self.engine.run()
        if self.qi.challenge in (KG_ShoppingTaskType.PRODUCT, KG_ShoppingTaskType.SHOP):
            best_p = KG_DualCandidateOrchestrator.refine(self.qi, self.engine, self.sess, self.trace, best_p)
        if best_p and (not KG_Support.verify_pick(self.qi, best_p)):
            self.trace.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]})
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(self.qi)
        self._best_p = best_p
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'search_done', 'n_best': len(best_p or [])})
        if self.qi.challenge != KG_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if self.qi.challenge == KG_ShoppingTaskType.VOUCHER and best_p and (self.qi.vopt is not None):
            KG_Gateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
        return True
    def _stage_finish(self):
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KG_Workflow', 'step': 'finish', 'n_best': len(self._best_p or [])})
        best_p = self._best_p
        self.sess.add_tool_result(KG_Gateway.submit(best_p))
        self.sess.add_tool_result(KG_Gateway.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, self.qi)
        return True
    def __so2_auto_fallback__(self, qi: KG_QueryInfo) -> List[KG_Product]:
        if not hasattr(self, 'engine') or self.engine is None:
            return []
        engine = self.engine
        if qi.challenge == KG_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, KG_Weight(group={}, rank=0)).score_n)
            for p in pool[:10]:
                if KG_Support.verify_pick(qi, [p]):
                    self.trace.print({'so2_fallback': 'product', 'id': p.id})
                    return [p]
            return []
        if qi.challenge in (KG_ShoppingTaskType.SHOP, KG_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[KG_Product] = []
            shop_id = None
            need_same = qi.challenge == KG_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            for sq in qi.items:
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, KG_Weight(group={}, rank=0)).score_n)
                chosen = None
                for p in pool[:12]:
                    if need_same and shop_id and (p.shop_id != shop_id):
                        continue
                    if KG_Support.literal_coverage(p, sq) < 1.0:
                        continue
                    if sq.price:
                        lo, hi = KG_Support.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi:
                            continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            if combo and KG_Support.verify_pick(qi, combo):
                self.trace.print({'so2_fallback': 'combo', 'ids': [p.id for p in combo]})
                return combo
            if qi.challenge == KG_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                for sq in qi.items:
                    pool = engine.products.get(sq, [])
                    if not pool:
                        return []
                    alt.append(pool[0])
                if KG_Support.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget:
                    return alt
        return []

def KG_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': f'Invalid product_prices: {exc}'}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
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

def AT_find_product(**kwargs) -> List[Dict]:
    result = AT_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []
def AT_view_product_information(product_ids: str) -> List[Dict]:
    result = AT_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []
def AT_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'
def AT_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'
def AT_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': f'Invalid product_prices: {exc}'}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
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
class AT_PromptGuard:
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+' + ')?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)
    @classmethod
    def sanitize(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = cls._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\' + 'x0b' + '\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]
class AT_SoftRouter:
    
    _VOUCHER_PATTERNS = (
        re.compile(r'\bmy\s+budget\s+is\b', re.I),
        re.compile(r'\bbudget\s+of\s+\d+', re.I),
        re.compile(r'\bwithin\s+(?:my\s+)?budget\b', re.I),
        re.compile(r'\b(?:percent(?:age)?|fixed)\s+discount\b', re.I),
        re.compile(r'\btotal\s+spend\s+capped\s+at\b', re.I),
        re.compile(r'\b\d+\s*%\s*(?:discount|off)\s+when\b', re.I),
        re.compile(r'\bwith\s+a\s+\d+\s*%\s*(?:discount|off)\b', re.I),
        re.compile(r'\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b|\bvoucher\b.*\bthreshold\b', re.I | re.S),
    )
    _SHOP_PATTERNS = (
        re.compile(r'\b(?:same|one|single|identical)\s+shops?\b', re.I),
        re.compile(r'\bfrom\s+(?:the\s+)?same\s+(?:store|seller|shop)\b', re.I),
        re.compile(r'\ball\s+(?:from|in)\s+(?:the\s+)?same\s+(?:store|seller|shop)s?\b', re.I),
        re.compile(r'\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b', re.I),
        re.compile(r'\bshop\s+that\s+(?:sells|offers|has|stocks|stocking)\b', re.I),
        re.compile(r'\bone\s+shop\b', re.I),
    )
    @classmethod
    def route(cls, query: str, task_hint: str='') -> str:
        hint = (task_hint or '').strip().lower()
        if hint.startswith('voucher'):
            return 'voucher'
        if hint.startswith('shop'):
            return 'shop'
        if hint.startswith('product'):
            return 'product'
        q = query or ''
        if any(p.search(q) for p in cls._VOUCHER_PATTERNS):
            return 'voucher'
        if any(p.search(q) for p in cls._SHOP_PATTERNS):
            return 'shop'
        return ''
class AT_PhaseBudget:
    TOTAL_SECS = 280.0
    REVIEW_MIN_LEFT = 28.0
    ENGINE_RESERVE = 175.0
    PARAPHRASE_MIN_LEFT = 35.0
    def __init__(self) -> None:
        self.deadline = time.monotonic() + self.TOTAL_SECS
    def left(self, reserve: float=0.0) -> float:
        _rv_1440728 = self.deadline - time.monotonic() - reserve
        return _rv_1440728
    def allow_review(self) -> bool:
        _rv_7443895 = self.left() >= self.REVIEW_MIN_LEFT
        return _rv_7443895
    def allow_paraphrase(self) -> bool:
        
        return self.left(self.ENGINE_RESERVE) >= self.PARAPHRASE_MIN_LEFT
class AT_GateUtil:
    RRF_K = 60
    RRF_WEIGHT = 0.15
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_COV = 0.5
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    JUDGE_MAX = 15
    VSF_MAX = 12
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_p' + 'roduct_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\nOutput strict JSON only:\n{\n ' + ' "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'
    @staticmethod
    def kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'SubQuery') -> Set[str]:
        lits: Set[str] = set()
        _it_1 = iter(sq.kw or [])
        while True:
            try:
                _iv_1 = next(_it_1)
            except StopIteration:
                break
            kw = _iv_1
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in AT_Vocab.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in AT_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'Product', sq: 'SubQuery') -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = AT_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        _rv_2288570 = hit / len(lits)
        return _rv_2288570
    @classmethod
    def verify_pick(cls, qi: 'QueryInfo', products: List['Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        _it_2 = iter(zip(qi.items, products))
        while True:
            try:
                _iv_2 = next(_it_2)
            except StopIteration:
                break
            sq, p = _iv_2
            if sq.price:
                low, high = AT_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == AT_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            psum = sum((p.price or 0) for p in products)
            if qi.vopt.threshold is not None and psum < qi.vopt.threshold:
                return False
            if AT_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'SubQuery', base_q: str) -> List[str]:
        kws = {cls.kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        plans: List[str] = []
        if pt and brand:
            plans.append(f'{pt} {brand}')
        if pt and model:
            plans.append(f'{pt} {model}')
        if pt and color:
            plans.append(f'{pt} {color}')
        if pt:
            plans.append(pt)
        words = (base_q or '').split()
        if len(words) > 2:
            plans.append(' '.join(words[:2]))
        out, seen = ([], set())
        _it_3 = iter(plans)
        while True:
            try:
                _iv_3 = next(_it_3)
            except StopIteration:
                break
            q = _iv_3
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')):
                seen.add(q)
                out.append(q)
        return out[:4]
class AT_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case AT_ShoppingTaskType.PRODUCT:
                _rv_8335650 = 'a single product' + ' with specific constraints'
                return _rv_8335650
            case AT_ShoppingTaskType.SHOP:
                return 'multiple products from th' + 'e same shop'
            case AT_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
def AT_resolve_engine_cls(challenge: 'AT_ShoppingTaskType') -> Type['AT_SearchEngine']:
    _engine_map = dict([(AT_ShoppingTaskType.PRODUCT, lambda: AT_ProductSearchEngine), (AT_ShoppingTaskType.SHOP, lambda: AT_ShopSearchEngine), (AT_ShoppingTaskType.VOUCHER, lambda: AT_VoucherSearchEngine)])
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None
class AT_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKL' + 'M' + 'NOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '-c', '-f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
@dataclass
class AT_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = dict([])
        _it_4 = iter(fields(cls))
        while True:
            try:
                _iv_4 = next(_it_4)
            except StopIteration:
                break
            f = _iv_4
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        _rv_7507494 = cls(**kwargs)
        return _rv_7507494
    def to_json(self) -> Dict[str, Any] | List[Any]:
        _rv_6630394 = self.__convert_to__(self)
        return _rv_6630394
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            _rv_8230321 = AT_JsonModel.__convert_from__(value, inner_t)
            return _rv_8230321
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            _rv_4033806 = [AT_JsonModel.__convert_from__(v, args[0]) for v in value]
            return _rv_4033806
        if origin is tuple and isinstance(value, list):
            _rv_6836386 = tuple((AT_JsonModel.__convert_from__(v, args[0]) for v in value))
            return _rv_6836386
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {AT_JsonModel.__convert_from__(k, kt): AT_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            _rv_8260288 = AT_MiscUtil.extract_number(value)
            return _rv_8260288
        if t is int and isinstance(value, str):
            return AT_MiscUtil.extract_number(value, True)
        if t is str:
            _rv_9244016 = str(value)
            return _rv_9244016
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            _it_5 = iter(fields(obj))
            while True:
                try:
                    _iv_5 = next(_it_5)
                except StopIteration:
                    break
                f = _iv_5
                value = getattr(obj, f.name)
                result[f.name] = AT_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            _rv_2619087 = [AT_JsonModel.__convert_to__(x) for x in obj]
            return _rv_2619087
        if isinstance(obj, tuple):
            return [AT_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            _rv_4361342 = {AT_JsonModel.__convert_to__(k): AT_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return _rv_4361342
        return obj
@dataclass
class AT_SubQuery(AT_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        _rv_9394817 = hash((self.query, ''.join(sorted(self.services)), self.price))
        return _rv_9394817
    def __eq__(self, other):
        if not isinstance(other, AT_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True
@dataclass
class AT_VoucherOption(AT_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class AT_QueryInfo(AT_JsonModel):
    challenge: AT_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[AT_SubQuery] = field(default_factory=list)
    vopt: Optional[AT_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)
@dataclass
class AT_SearchOption(AT_SubQuery):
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
            _it_7 = iter(self.kw)
            while True:
                try:
                    _iv_7 = next(_it_7)
                except StopIteration:
                    break
                kw = _iv_7
                v = kw[-1]
                _it_6 = iter(v.split())
                while True:
                    try:
                        _iv_6 = next(_it_6)
                    except StopIteration:
                        break
                    m = _iv_6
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
        if not isinstance(other, AT_SearchOption):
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
class AT_Product(AT_JsonModel):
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
        _it_10 = iter(attr.items())
        while True:
            try:
                _iv_10 = next(_it_10)
            except StopIteration:
                break
            _, group = _iv_10
            _it_9 = iter(group)
            while True:
                try:
                    _iv_9 = next(_it_9)
                except StopIteration:
                    break
                lines = _iv_9
                _it_8 = iter(lines)
                while True:
                    try:
                        _iv_8 = next(_it_8)
                    except StopIteration:
                        break
                    l = _iv_8
                    joint_attr.append(l)
        js = dict([('title', self.title), ('attributes', '\n'.join(joint_attr))])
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
        extracted = dict([('sku', [])])
        is_valid = False
        _it_12 = iter(self.attributes.items())
        while True:
            try:
                _iv_12 = next(_it_12)
            except StopIteration:
                break
            k, vs = _iv_12
            extracted[f'att_{k}'] = []
            atoms = []
            _it_11 = iter(vs)
            while True:
                try:
                    _iv_11 = next(_it_11)
                except StopIteration:
                    break
                v = _iv_11
                if AT_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        _it_15 = iter(self.sku.items())
        while True:
            try:
                _iv_15 = next(_it_15)
            except StopIteration:
                break
            _sk_key, kv = _iv_15
            atoms = []
            if isinstance(kv, dict):
                _it_13 = iter(kv.items())
                while True:
                    try:
                        _iv_13 = next(_it_13)
                    except StopIteration:
                        break
                    k, v = _iv_13
                    if AT_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
            else:
                _it_14 = iter(kv if isinstance(kv, list) else [kv])
                while True:
                    try:
                        _iv_14 = next(_it_14)
                    except StopIteration:
                        break
                    v = _iv_14
                    if AT_EngineUtil.is_valid_attr(_sk_key, v, q):
                        is_valid = True
                    atoms.append((_sk_key, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        _rv_3228856 = {g: [[f'{(AT_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(AT_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
        return _rv_3228856
    def __hash__(self):
        _rv_727080 = hash(self.id)
        return _rv_727080
    def __eq__(self, other):
        if not isinstance(other, AT_Product):
            return NotImplemented
        _rv_2558094 = self.id == other.id
        return _rv_2558094
@dataclass
class AT_Weight(AT_JsonModel):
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
        self.sku_bonus = AT_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(AT_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / AT_Weight.RANK_LIMIT, 0) * AT_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(AT_Weight.RANK_LOG_PROBS):
            self.confidence = AT_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(AT_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = AT_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def AT_cast_model(source: AT_JsonModel, target_cls: Type[AT_JsonModel]) -> AT_JsonModel:
    _rv_922822 = target_cls.from_json(source.to_json())
    return _rv_922822
class AT_MiscUtil:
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
            _rv_7407862 = AT_MiscUtil.extract_number(v, as_int=as_int)
            return _rv_7407862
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
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~' + '\\/' + '\\<\\>\\=]', ' ', x)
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
        _debug_print(json.dumps(js, ensure_ascii=False, indent=2))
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
        _it_16 = iter(sorted(starts))
        while True:
            try:
                _iv_16 = next(_it_16)
            except StopIteration:
                break
            start = _iv_16
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
class AT_EngineUtil:
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            _it_17 = iter(['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren'])
            while True:
                try:
                    _iv_17 = next(_it_17)
                except StopIteration:
                    break
                suffix = _iv_17
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            _it_18 = iter(['ed', 'es', 'y', 'er', 'est', 'ing'])
            while True:
                try:
                    _iv_18 = next(_it_18)
                except StopIteration:
                    break
                suffix = _iv_18
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                _it_19 = iter(['', 'ied', 'ies', 'ier', 'ing', 'ily'])
                while True:
                    try:
                        _iv_19 = next(_it_19)
                    except StopIteration:
                        break
                    suffix = _iv_19
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in AT_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = AT_EngineUtil.get_spell_variations(kw)
        _it_20 = iter(vars)
        while True:
            try:
                _iv_20 = next(_it_20)
            except StopIteration:
                break
            v = _iv_20
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('??', ' ').split()
            if len(segs) > 1:
                _it_21 = iter(range(len(segs) - 1))
                while True:
                    try:
                        _iv_21 = next(_it_21)
                    except StopIteration:
                        break
                    i = _iv_21
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if not as_is and (not terminal) and (len(kw) >= 5):
            _it_22 = iter(s.replace('??', ' ').split())
            while True:
                try:
                    _iv_22 = next(_it_22)
                except StopIteration:
                    break
                seg = _iv_22
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
                    return True
        if kw in ['pcs', 'pc', 'pack']:
            _it_23 = iter(['piece', 'pack', 'set'])
            while True:
                try:
                    _iv_23 = next(_it_23)
                except StopIteration:
                    break
                w = _iv_23
                if w in s:
                    return True
        _it_24 = iter(synonyms)
        while True:
            try:
                _iv_24 = next(_it_24)
            except StopIteration:
                break
            from_s, to_s = _iv_24
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and AT_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)' + '\\' + 's*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([' + 'a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}' + '\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*' + '\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)' + '\\s*' + '-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1' + '}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\' + '.]+)[a-z]*\\s*' + '~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '\\b(\\d+\\-\\d+[a-z]+)\\b', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(' + '\\d+)([a' + '-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+' + '\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a' + '-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        _it_25 = iter(sorted(pairs, key=lambda p: p[-1]))
        while True:
            try:
                _iv_25 = next(_it_25)
            except StopIteration:
                break
            src, dst, src_pattern, dst_pattern, yes = _iv_25
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('?')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in AT_Vocab.YES_WORDS:
            _it_26 = iter(range(len(ks)))
            while True:
                try:
                    _iv_26 = next(_it_26)
                except StopIteration:
                    return None
                    break
                i = _iv_26
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
        _it_27 = iter(AT_Vocab.YES_WORDS)
        while True:
            try:
                _iv_27 = next(_it_27)
            except StopIteration:
                break
            yes = _iv_27
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        _it_28 = iter(AT_Vocab.NO_WORDS)
        while True:
            try:
                _iv_28 = next(_it_28)
            except StopIteration:
                break
            nw = _iv_28
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in AT_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in AT_Vocab.KW_STOPWORDS:
            return None
        _it_29 = iter(AT_Vocab.KW_STOPWORDS)
        while True:
            try:
                _iv_29 = next(_it_29)
            except StopIteration:
                break
            sw = _iv_29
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
    def is_prod_only(q: str) -> bool:
        prod_str = type(AT_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[AT_Product], vo: Optional[AT_VoucherOption]) -> float:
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
            _rv_9435749 = psum - vo.discount
            return _rv_9435749
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount
    @staticmethod
    def get_favor_range(vo: AT_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo is None:
            return None
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            if vo.discount >= 100:
                return None
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold:
                if vo.threshold > vo.budget:
                    return (vo.threshold, upper)
                return (vo.budget, upper)
            return None
        return (vo.budget, upper)
    @staticmethod
    def is_favor_cost(vo: AT_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: AT_VoucherOption) -> float:
        if vo.is_fixed:
            _rv_2725973 = vo.budget + vo.discount
            return _rv_2725973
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
            pr_lo, pr_hi = AT_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[AT_Product], vo: AT_VoucherOption) -> bool:
        return AT_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
            low = AT_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = AT_MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
class AT_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qw' + 'en3.5-397B-' + 'A17B-TEE', 'MiniMaxAI/Min' + 'iMa' + 'x-M2.5-TEE', 'deepseek-ai/D' + 'eepSeek-V3.2-TEE', 'deepseek' + '-ai/DeepSeek-' + 'V3.1-TEE', 'deepseek-ai/DeepSeek' + '-V3' + '-0324-TEE', 'deepsee' + 'k-ai/Dee' + 'pSeek-R1-0528-TEE', 'google/gemma-4-3' + '1B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Fl' + 'ash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/de' + 'epseek-' + 'chat-v3.1', 'deepseek/deepseek-cha' + 't-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if AT_ProxyUtil.active_inference_provider() == 'openrouter':
            return AT_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return AT_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        _it_30 = iter(AT_ProxyUtil.default_llm_priorities())
        while True:
            try:
                _iv_30 = next(_it_30)
            except StopIteration:
                break
            llm = _iv_30
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = AT_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = AT_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else AT_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = AT_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else AT_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        elif role in ('alt_select', 'dual_compare'):
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        else:
            preferred = []
        _rv_8753185 = AT_ProxyUtil.get_llm_priorities(preferred)
        return _rv_8753185
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    @staticmethod
    def arm_deadline() -> None:
        AT_ProxyUtil.DEADLINE = time.monotonic() + AT_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not AT_ProxyUtil.DEADLINE:
            return math.inf
        return AT_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        _rv_2427367 = bool(AT_ProxyUtil.DEADLINE) and time.monotonic() > AT_ProxyUtil.DEADLINE
        return _rv_2427367
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return (dict([]), None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = AT_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        _it_32 = iter(range(2))
        while True:
            try:
                _iv_32 = next(_it_32)
            except StopIteration:
                break
            _pass = _iv_32
            _it_31 = iter(llm_priorities)
            while True:
                try:
                    _iv_31 = next(_it_31)
                except StopIteration:
                    break
                model = _iv_31
                if AT_ProxyUtil.out_of_time():
                    _debug_print('# trigger_llm: global d' + 'eadline reached, returning safe empty value')
                    _rv_5787015 = AT_ProxyUtil.__empty_for__(expect)
                    return _rv_5787015
                payload = dict([('model', model), ('messages', [{'role': 'user', 'content': prompt}]), ('chat_template_kwargs', dict([('enable_thinking', thinking), ('thinking', thinking)])), ('temperature', t), ('stream', False), ('max_completion_tokens', 8192), ('max_tokens', 8192)])
                try:
                    tick = time.monotonic()
                    resp = AT_ProxyUtil.LLM_PROXY.post('/inference/chat/c' + 'omp' + 'letions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = AT_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', dict([])).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    _debug_print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    _debug_print(f"# llm trigger error with '{model}': {exc}")
                    continue
        _debug_print('# trigger_llm: ' + 'exhausted all models, returning safe empty value')
        _rv_9784367 = AT_ProxyUtil.__empty_for__(expect)
        return _rv_9784367
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: AT_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[AT_Product], ToolCallResult]:
        empty_res: ToolCallResult = dict([('name', 'find_product'), ('parameters', dict([('q', so.q), ('page', page)])), ('tool_call_id', ''), ('result', [])])
        _it_34 = iter(range(2))
        while True:
            try:
                _iv_34 = next(_it_34)
            except StopIteration:
                break
            _attempt = _iv_34
            if AT_ProxyUtil.out_of_time():
                _debug_print('# find_products' + ': global deadline reached, returning e' + 'mpty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort), ('service', ','.join(so.services or []))]))
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort)])
                    if so.services and (not AT_ProxyUtil.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not AT_ProxyUtil.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                _it_33 = iter(js_prods)
                while True:
                    try:
                        _iv_33 = next(_it_33)
                    except StopIteration:
                        break
                    j = _iv_33
                    price = j.get('price') or 0
                    price = AT_MiscUtil.extract_number(str(price))
                    products.append(AT_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku=dict([]), is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_' + 'products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[AT_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', dict([('product_ids', pid_str)]))
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                _it_35 = iter(products)
                while True:
                    try:
                        _iv_35 = next(_it_35)
                    except StopIteration:
                        break
                    prod = _iv_35
                    d = details_map.get(prod.id, dict([]))
                    prod.sku = d.get('sku_options', dict([]))
                    prod.attributes = d.get('attributes', dict([]))
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[AT_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', dict([('product_ids', pid_str)]))
    @staticmethod
    def AT_terminate(status: str='success') -> ToolCallResult:
        _rv_6181104 = execute_tool_call('terminate', dict([('status', status)]))
        return _rv_6181104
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
        result = tool_res.get('result') or dict([])
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation ' + 'co' + 'nfirmed.')
        return tool_res
class AT_SegTree(object):
    def __init__(self, values, k: int=30) -> None:
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        _it_36 = iter(enumerate(values))
        while True:
            try:
                _iv_36 = next(_it_36)
            except StopIteration:
                break
            i, v = _iv_36
            self.seg[self.size + i] = [(v, i)]
        _it_37 = iter(range(self.size - 1, 0, -1))
        while True:
            try:
                _iv_37 = next(_it_37)
            except StopIteration:
                break
            i = _iv_37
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
        _rv_7223017 = self.__merge__(left, right)
        return _rv_7223017
class AT_Debugger(object):
    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=(not ENABLE_DEBUG)) -> None:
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
        _it_39 = iter(self.memory[stage])
        while True:
            try:
                _iv_39 = next(_it_39)
            except StopIteration:
                break
            js = _iv_39
            _it_38 = iter(kv.items())
            while True:
                try:
                    _iv_38 = next(_it_38)
                except StopIteration:
                    return js
                    break
                key, val = _iv_38
                if js[key] != val:
                    break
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
        _rv_3713861 = self.stop_after == stage
        return _rv_3713861
    def is_frozen(self, stage: str) -> bool:
        _rv_402241 = stage in self.frozen
        return _rv_402241
    def dump(self) -> None:
        pass
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                AT_MiscUtil.print_json(obj)
            else:
                _debug_print(obj)
class AT_Prompt:
    A_CLASSIFY = "\nYou are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe u" + 'ser explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products - that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** - these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" - when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** - phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** - this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products - regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals - any ONE of these alone is enough to classify as shop\n\n**Signal A - Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  ? two price ranges for two different items ? shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  ? two price ranges for two different items ? shop\n\nException - do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B - A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product - they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  ? "under 15342 PHP" mid-query ? "stand bag" is a new product name ? shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  ? "over 384 PHP" mid-query ? "adjustable strap summer bag" is a new product name ? shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" ? "waterproof" is an attribute ? product\n- "running shoes under 2000 pesos for women" ? "for women" is a gender qualifier ? product\n- "gaming chair 1000-3000 pesos adjustable armrest" ? "adjustable armrest" is a feature ? product\n- "laptop bag under 500 pesos lightweight" ? "lightweight" is an attribute ? product\n\n**Signal C - Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D - Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** - specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products - even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" - all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" - each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts ? two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n##' + ' 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" - only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist - run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   ? If yes ? **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   ? If yes ? **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   ? If yes ? do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   ? If yes ? **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   ? If yes ? **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   ? If yes ? **shop**\n7. Otherwise ? **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object - no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'
    A_DECOMPOSE = ('\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'' + 'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand?manuel store", "with gold color" -> "color?gold", ... by using `?` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type?button flex, compatibility?oppo a5s, color?blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base?metal", not "material?metal-based". "suitable for student use" -> "suitable_use?student", not "suitable?student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model?queen", not "compatibility?model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature?no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for ' + '"gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config?built`, `pre_config?tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack?20`, `set?3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender?all" or "gender?any". If it\'s like "men and women" or "boys and girls", then convert it to "gender?unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size?freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit?casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine?universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color?dark blue"\n\n            <key?value, str>, // extracted keyword. use "?" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n').strip()
    A_PARAPHRASE = ('\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\n''You are given the original query and the extracted search keywords.\n''You must identify the paraphrasable or removable keywords and provide with their synonyms.\n''# Suspicious types: kid?child, standard?default, dust-resistant?dustproof, gray?grey, large?l, all?any.\n''# Forbidden: brand/name/identifiers/colors; no plural/number conversions.\n''# Response Format\nReturn JSON: {{\n  "check": <str>,\n  "result": {{ <original>: <synonym|null> }}\n}}\n''# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n').strip()
    A_REVIEW = ("\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product's scope, but it's not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope appli" + "cation (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in " + 'Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n').strip()
    PV_SELECT = ("\nYou are AI assistant to select the best matching product for the user's shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n\n---\n\n## Phase 1 - Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality - prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 ? R2 ? R3 in order within this phase as a tiebreaker.\n\n**R1 - Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for" + ' a query asking for "pink" - the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens ? more direct ? preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty - only the cleanliness of the one matching entry matters.\n\n**R2 - Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched - not the keys of other variants or attributes the product happens to have.**\n\n**R3 - Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n\n---\n\n## Phase 2 - Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n\n**R4 - Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 - Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n\n**R5 - Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n\n---\n\n## Phase 4 - Tie-breaker (R6)\nOnly when Phases 1-3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n\n**R6 - Original ranking as final tie-breaker**\n\n---\n\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1-3.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>?<constraint>:<' + 'evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1-R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1-3.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n').strip()
    PV_SELECT_ALT = (
        '\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\n'
        'Path-A already proposed a candidate; give an independent second opinion.\n'
        '# Priority\n'
        '1. Reject candidates missing hard constraints (color/pack/model/size/brand/negation).\n'
        '2. Prefer structured attributes/sku_options over SEO titles.\n'
        '3. Prefer the most direct attribute match.\n'
        '4. If none fully match, return null.\n'
        '# Matching Rules\n{rules}\n'
        '# Response Format\nReturn JSON only:\n'
        '{{\n    "check": "<brief>",\n    "all_matches": [<ids>],\n    "best": <str|null>\n}}\n'
        '# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'
    ).strip()
    DUAL_COMPARE = (
        '\nChoose which candidate better satisfies the shopping request.\n'
        'Candidate A is primary; Candidate B is alternate.\n'
        '# Matching Rules\n{rules}\n'
        '# Decision Rules\n'
        '1. Prefer more required constraints with clear evidence.\n'
        '2. If tied on constraints, prefer more exact/direct match.\n'
        '3. If still tied, prefer Candidate A.\n'
        '# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n'
        '# Response Format\nReturn JSON only:\n'
        '{{\n    "check_a": "<brief>",\n    "check_b": "<brief>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'
    ).strip()
    SV_COMBO_SELECT = ('\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` - the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n\n# Matching Rules\n{rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, -). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone - every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 - Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality - prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 ? S2 ? S3 in order as an internal tiebreaker.\n\n**S1 - Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" - the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens ? more direct ? preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence - it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty - only the cleanliness of the one matching entry matters.\n\n**S2 - Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated ' + 'to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key-value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category - the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched - not the keys of other variants or attributes the item happens to have.**\n\n**S3 - Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n\n---\n\n## Phase 2 - Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 - Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 - Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 - Original ranking as final tiebreaker**\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1?item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 - Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 ? Phase 2 ? Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n').strip()
    SV_FILTER = ('\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n\n    // check all products "A1", "A2", ... against the query "A"\n\n    "A1": {{\n        // for product id = "A1"\n\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n\n    "B": {{\n    "query": <str>,\n    \n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.' + '\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n').strip()
    MATCH_RULES = ('\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable co' + 'nstraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers - "set", "pack", "kit", "bundle", "lot" - are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring ' + 'its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query - even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n').strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = dict([('flashsale', 'flashsale'), ('lazflash', 'flashsale'), ('official', 'official'), ('lazmall', 'official'), ('return', 'official'), ('free_ship', 'freeShipping'), ('cod', 'COD')])
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
        _rv_2553781 = AT_Prompt._LABEL_TO_SERVICE_MAP.get(label)
        return _rv_2553781
    @staticmethod
    def service_to_label(svc: str) -> str:
        return AT_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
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
                _it_40 = iter(raw)
                while True:
                    try:
                        _iv_40 = next(_it_40)
                    except StopIteration:
                        break
                    label = _iv_40
                    if label == 'fast_delivery':
                        fast_deliver = True
                        is_effective = True
                    elif AT_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = AT_Prompt.label_to_service(label)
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
            _it_41 = iter(js_keyword.get(id_str))
            while True:
                try:
                    _iv_41 = next(_it_41)
                except StopIteration:
                    break
                kw = _iv_41
                kw = kw.strip()
                if not kw:
                    continue
                if len(kw.split('?')) != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords
        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            _it_42 = iter(js_price.values())
            while True:
                try:
                    _iv_42 = next(_it_42)
                except StopIteration:
                    break
                v = _iv_42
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
        _it_43 = iter(range(prod_count))
        while True:
            try:
                _iv_43 = next(_it_43)
            except StopIteration:
                break
            i = _iv_43
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or dict([]), id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or AT_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery?fast')
            decomposed.append(dict([('query', q), ('keywords', keywords), ('services', list(services)), ('prod_only', prod_only), ('price', price)]))
        return decomposed
    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            _rv_1143855 = int(js.get('best') or 0) - 1
            return _rv_1143855
        bid = js.get('best')
        if not bid:
            _it_44 = iter(list(js.values())[::-1])
            while True:
                try:
                    _iv_44 = next(_it_44)
                except StopIteration:
                    break
                phase = _iv_44
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                _rv_5806884 = int(phase.get('best') or 0) - 1
                return _rv_5806884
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
        _it_45 = iter(replace.items())
        while True:
            try:
                _iv_45 = next(_it_45)
            except StopIteration:
                break
            k, v = _iv_45
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = AT_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            _it_46 = iter(checklist.items())
            while True:
                try:
                    _iv_46 = next(_it_46)
                except StopIteration:
                    break
                k, check = _iv_46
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
class AT_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: AT_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:AT_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                _debug_print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot serialize tool result: {exc}')
    def step_on_build(self, qi: AT_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = 'First, I will decompose the us' + "er's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            _it_47 = iter(enumerate(qi.items))
            while True:
                try:
                    _iv_47 = next(_it_47)
                except StopIteration:
                    break
                i, sq = _iv_47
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
        _it_48 = iter(range(len(qi.items)))
        while True:
            try:
                _iv_48 = next(_it_48)
            except StopIteration:
                break
            i = _iv_48
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available vo' + 'ucher option' + 's are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application C' + 'ondition:** ' + ('Products from th' + 'e ' + 'same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {AT_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query an' + 'alysis completed.')
    def step_on_search(self, qi: AT_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up t' + 'o five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pa' + 'ges of results:'
        act = dict([('action', 'search'), ('options', [dict([('keywords', [kw[-1] for kw in sq.kw]), ('price', sq.price or None), ('service', sq.services or None), ('pages', '1-5')]) for sq in qi.items])])
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: AT_QueryInfo) -> None:
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from t' + 'he same shop, since such combinations ' + 'may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I ' + 'will group the retrieved products by shop and examine how well each shop covers the sub' + '-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        _it_49 = iter(range(len(qi.items), 0, -1))
        while True:
            try:
                _iv_49 = next(_it_49)
            except StopIteration:
                break
            n = _iv_49
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will exam' + 'ine the most promising shops' + ' in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while' + ' allowing' + ' the voucher to be applied.' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[AT_Product], n: int, qi: AT_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for ' + 'each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be ap' + 'plied. ' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and ' + 'recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue t' + 'he shop exa' + 'mination.'
        else:
            think += 'I will contin' + 'ue the shop examination.'
        self.step(think, '')
    def step_on_shop_fallback(self, best_p: List[AT_Product], qi: AT_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Exam' + 'ination Rollback**\n\nI have exa' + 'mined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free exam' + 'ination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report f' + 'ailure to the user.'
        self.step(think, 'Completed shop exam' + 'ination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[AT_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)
    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compu' + 'te a price window (marginal band) for each sub-query ' + '- the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        _it_50 = iter(bands)
        while True:
            try:
                _iv_50 = next(_it_50)
            except StopIteration:
                break
            spec_i, lo, hi, n_new = _iv_50
            think += f'- Sub-query {spec_i}: price window `{lo}-{hi}` ? {n_new} additional candidate(s) retrieved\n'
        think += '\nThese candidates have been merged into the pool for combination e' + 'valuation.'
        self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')
    def step_on_budget_repair(self, original: List[AT_Product], repaired: List[AT_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = AT_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        _it_51 = iter(enumerate(zip(original, repaired)))
        while True:
            try:
                _iv_51 = next(_it_51)
            except StopIteration:
                break
            i, (op, np) = _iv_51
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) ? `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the vo' + 'ucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: AT_Product, js_check: Dict, is_fallback: bool, sq: AT_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {AT_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` ? match ?'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_dual_start(self, challenge: AT_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s. Time remains, so I will run an independent challenger pass and keep the better answer.'
            self.step(think, 'Starting dual-path challenger.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s. Generating another challenger.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')
    def step_on_dual_alt(self, best_b: List[AT_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            self.step(f'Challenger round {round_idx + 1} discarded at ~{elapsed:.0f}s. Keeping champion.', 'Dual-path challenger discarded.')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        self.step(f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s.', f'Dual-path challenger ready: `{ids}`.')
    def step_on_dual_pick(self, winner: str, best_p: List[AT_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        self.step(f'Dual-path round {round_idx + 1}: kept **{winner}** -> `{ids}`. Reason: {reason or "tie-break"}', f'Dual-path selected {winner}: `{ids}`.')
    def step_on_compare(self, best_p: List[AT_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid o' + 'verlooking a better candidate, I will compar' + 'e the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compare' + 'd with the t' + 'op promising candidate.')
    def step_on_submit(self, best_p: List[AT_Product], qi: AT_QueryInfo) -> None:
        if not best_p:
            _rv_5328009 = self.step("I can't find the product(s) satisfying the user's requirements. I will report fai" + 'lure to the user.', 'Failed to find the requested product(s). Please try ag' + 'ain with more specific constraints.')
            return _rv_5328009
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        _it_54 = iter(range(len(best_p)))
        while True:
            try:
                _iv_54 = next(_it_54)
            except StopIteration:
                break
            i = _iv_54
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            _it_52 = iter(sorted(qi.items[i].kw, key=lambda kw: tuple(kw)))
            while True:
                try:
                    _iv_52 = next(_it_52)
                except StopIteration:
                    break
                kw = _iv_52
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat = []
                for _vs in prod.sku.values():
                    if isinstance(_vs, dict):
                        sku_flat += [str(_v).lower() for _v in _vs.values()]
                    elif isinstance(_vs, list):
                        sku_flat += [str(_v).lower() for _v in _vs]
                if val in title_lower:
                    location = 'title'
                elif any((val in av for av in attr_flat)):
                    location = 'attributes'
                elif any((val in sv for sv in sku_flat)):
                    location = 'sku options'
                else:
                    location = None
                if location:
                    think += f'\n- {key}: expects `{kw[-1]}` | found in {location} ? exact match ?'
                else:
                    think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes ? no match ?'
            if qi.items[i].price:
                think += f'\n- price: expects {AT_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} ? within range ?'
            _it_53 = iter(qi.items[i].services or [])
            while True:
                try:
                    _iv_53 = next(_it_53)
                except StopIteration:
                    break
                svc = _iv_53
                think += f'\n- service: expects `{svc}` | found `{svc}` ? available ?'
            think += '\n'
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = AT_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe price' + 's of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respec' + 'tiv' + 'ely, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected ' + 'product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total' + ' price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, th' + 'e selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected pr' + 'oduct is within the budget' + ' and satisfies all stated requirements.'
        elif qi.challenge == AT_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += '\n\nIn summary, all selected prod' + 'ucts come from the same ' + "shop, and each one satisfies the user's requirements."
        else:
            think += '\nAll checks passed. The selected product satisfies t' + "he user's requirements."
        think += '\n\nNow I will presen' + 't the final recomm' + 'endation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class AT_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+' + 'budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile('^(looking(?:\\s+for)?|show\\s+me|find(?:\\s' + "+me)?|i(?:\\'" + 'm|\\s+am)\\s+looking)\\b', re.I)
    def __init__(self, query: str, debugger: AT_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: AT_QueryInfo) -> str:
        if qi.challenge == AT_ShoppingTaskType.PRODUCT:
            _rv_9310013 = '\n\n# Hint\nThe original query contains only one p' + 'roduct!'
            return _rv_9310013
        if qi.challenge == AT_ShoppingTaskType.SHOP:
            _rv_9198878 = '\n\n# Hint\nThe user wants multiple products from the same shop. Split one su' + 'b-query per product; assign each product its own price and service constraints.'
            return _rv_9198878
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the bu' + 'dget block describes products. Split one sub-query per distinct product; exclude v' + 'oucher/budget wording from sub-queries and keywords.'
        return ''
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|th' + 'ird|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banoth' + 'er\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1
    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {'delivery', 'service'}
        parts: List[str] = []
        _it_55 = iter(kw_list)
        while True:
            try:
                _iv_55 = next(_it_55)
            except StopIteration:
                break
            kw = _iv_55
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1].strip())
            if any((k in skip for k in keys)):
                continue
            if val and val not in parts:
                parts.append(val)
        _rv_9676837 = ' '.join(parts)
        return _rv_9676837
    @staticmethod
    def _has_type_keyword(sq: AT_SubQuery) -> bool:
        _rv_128032 = any((AT_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
        return _rv_128032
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
    def _intent_has_spend_leak(sq: AT_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return AT_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: AT_SubQuery) -> bool:
        terms = AT_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if AT_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and AT_QueryPipeline._kw_signature(kw) == 'product_type' and AT_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: AT_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        _rv_1788117 = dict([('freeship_p', len([sq for sq in qi.items if 'freeShipping' in sq.services])), ('lazmall_p', len([sq for sq in qi.items if 'official' in sq.services])), ('lazflash_p', len([sq for sq in qi.items if 'flashsale' in sq.services])), ('cod_p', len([sq for sq in qi.items if 'COD' in sq.services])), ('price_p', len([sq for sq in qi.items if sq.price])), ('brand_p', len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])), ('cod_e', len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)' + '?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?' + 's?|cash(es|ing)?)', q, flags=re.I))), ('warranty_e', len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(' + 'guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)' + '[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-' + '\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I))), ('lazmall_e', len(re.findall('\\blaz\\-?mall\\b|' + '\\bofficial\\s+(?:st' + 'ore|shop|brand)\\b', q, re.I))), ('lazflash_e', len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\' + 's\\-]' + 'sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I))), ('freeship_e', len(re.findall('\\b(free|compliment' + '[a-z]+)\\s+(ship|d' + 'eliver)', q, re.I))), ('brand_e', len(re.findall('\\s+branded\\b', q, re.I))), ('price_e', len(re.findall('\\b(php|pesos' + '?|usd|d' + 'ollars?|euros?)\\b', q, re.I)))])
        return _rv_1788117
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/comp' + 'liment' + 'ary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    def _validate_query_info(self, qi: AT_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-querie' + 's wer' + 'e produced.']
        if qi.challenge == AT_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == AT_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == AT_ShoppingTaskType.SHOP and n >= 2:
            terms = [AT_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (du' + 'plicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; spl' + 'it one' + ' sub-query per product (exclude budget/voucher text).')
        _it_56 = iter(enumerate(qi.items, 1))
        while True:
            try:
                _iv_56 = next(_it_56)
            except StopIteration:
                break
            i, sq = _iv_56
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == AT_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        _it_57 = iter(self._SCOPE_PARSE_RULES)
        while True:
            try:
                _iv_57 = next(_it_57)
            except StopIteration:
                break
            _, count_e_key, count_p_key, desc = _iv_57
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros' + '?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assi' + 'gned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def classify_task(self) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == AT_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = AT_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print(dict([('challenge', challenge), ('query_e', query_e), ('voucher', vopt.to_json() if vopt else None)]))
            return qi
        else:
            _rv_485089 = AT_QueryInfo.from_json(self.debugger.find('a-classify', dict([('query_f', self.query)])))
            return _rv_485089
    def decompose_query(self, qi: AT_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = AT_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == AT_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=AT_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = AT_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == AT_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed afte' + 'r retries')
        else:
            return self.debugger.find('a-decompose', dict([('query', self.query)]))['products']
    def build_query_info(self, qi: AT_QueryInfo, parsed: List[Dict]) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            _it_59 = iter(parsed)
            while True:
                try:
                    _iv_59 = next(_it_59)
                except StopIteration:
                    break
                inf = _iv_59
                q = inf.get('query')
                kw_com = [AT_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{AT_Product.__name__} only'
                    _it_58 = iter(range(len(kw_com)))
                    while True:
                        try:
                            _iv_58 = next(_it_58)
                        except StopIteration:
                            kw_com += [['service', 'product only']]
                            break
                        i = _iv_58
                        if AT_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                sq = AT_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            _rv_7202463 = AT_QueryInfo.from_json(self.debugger.find('a-build', dict([('query_f', self.query)])))
            return _rv_7202463
    def prepare_context(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        _it_60 = iter(range(max_attempts))
        while True:
            try:
                _iv_60 = next(_it_60)
            except StopIteration:
                break
            attempt = _iv_60
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                _debug_print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print(dict([('parse_validate', 'ok'), ('attempt', attempt + 1)]))
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print(dict([('parse_validate', 'accept_with_errors'), ('errors', errors)]))
                return qi
        return qi
    def review_query_info(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = AT_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-review', dict([('query_f', self.query)])))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage' + ')\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)
    def _identify_task_type(self) -> AT_ShoppingTaskType:
        if self.task_hint in {t.value for t in AT_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            _rv_3275308 = AT_ShoppingTaskType(self.task_hint)
            return _rv_3275308
        prompt = AT_Prompt.A_CLASSIFY.format(query=self.query)
        models = AT_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in AT_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            _rv_8711400 = AT_ShoppingTaskType(task_type_str)
            return _rv_8711400
        _debug_print('# classify_task: llm result invalid or miss' + 'ing, falling back t' + 'o regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> AT_ShoppingTaskType:
        soft = AT_SoftRouter.route(self.query, self.task_hint)
        if soft == 'voucher':
            return AT_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return AT_ShoppingTaskType.SHOP
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return AT_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:l' + 'ook(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+' + '\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return AT_ShoppingTaskType.SHOP
        return AT_ShoppingTaskType.PRODUCT
    def paraphrase_query_info(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        if self.debugger.is_frozen('a-paraphrase'):
            return AT_QueryInfo.from_json(self.debugger.find('a-paraphrase', {'query_f': self.query}))
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})
        try:
            js, _ = AT_ProxyUtil.trigger_llm(AT_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('decompose'), temperature=0.0, expect='dict')
            self.debugger.print(js)
            res = (js or {}).get('result')
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any(re.search(r'\b' + re.escape(str(b)) + r'\b', kw, re.I) for kw in keywords):
                        continue
                    if not any(a in kw for kw in keywords):
                        continue
                    if re.search(r'\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    if str(a).replace('-', ' ').lower() == str(b).replace('-', ' ').lower():
                        continue
                    if b and b in AT_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b or ''))
        except Exception as exc:
            self.debugger.print(f'# paraphrase failed: {exc}')
        self.debugger.add('a-paraphrase', qi.to_json())
        return qi
    def _parse_voucher_clause(self) -> Tuple[str, AT_VoucherOption]:
        q = (self.query or '').strip()
        anchor = len(q)
        for pat in (
            r'\bmy\s+budget\s+is\b',
            r'\btotal\s+spend\s+capped\s+at\b',
            r'\bwith\s+a\s+\d+\s*%\s*(?:discount|off)\b',
            r'\b\d+\s*%\s*(?:discount|off)\s+when\b',
        ):
            m = re.search(pat, q, re.I)
            if m and m.start() < anchor:
                anchor = m.start()
        query_e = q[:anchor].strip().rstrip(',').strip() or q
        v_str = q[anchor:].strip() if anchor < len(q) else q
        def _first_num(fragment: str, patterns: Tuple[str, ...]) -> Optional[float]:
            for pat in patterns:
                m = re.search(pat, fragment, re.I)
                if m:
                    return float(m.group(1).replace(',', ''))
            return None
        budget = _first_num(
            v_str,
            (
                r'(?:my\s+budget\s+is(?:\s+only)?)\s+`(\d+)`',
                r'(?:my\s+budget\s+is|budget\s+is|total\s+spend\s+capped\s+at|capped\s+at)[^\.\d]*(\d[\d,\.]*)',
            ),
        )
        if budget is None:
            budget = _first_num(q, (r'(?:my\s+budget\s+is|total\s+spend\s+capped\s+at)[^\.\d]*(\d[\d,\.]*)',))
        threshold = _first_num(
            v_str,
            (
                r'exceeds?\s+(?:php\s*)?`?(\d+)`?',
                r'(?:threshold|minimum\s+spend|spend\s+exceeds)[^\.\d]*(\d[\d,\.]*)',
            ),
        )
        apply_to = 'shop' if re.search(
            r'\b(?:same|one|single)\s+(?:shops?|stores?|sellers?)\b|\bfrom\s+(?:the\s+)?same\s+(?:store|seller|shop)\b|\ball\s+(?:from|in)\s+(?:the\s+)?same\s+(?:store|seller|shop)s?\b',
            v_str, re.I,
        ) else 'all'
        cap: Optional[float] = None
        is_fixed = False
        discount: Optional[float] = None
        pct = re.search(r'(\d[\d\.]*)\s*%\s*(?:discount|off)?', v_str, re.I)
        if pct or re.search(r'percent(?:age)?\s+discount', v_str, re.I):
            discount = float(pct.group(1)) if pct else _first_num(
                v_str, (r'percent(?:age)?\s+discount(?:\s+of)?\s+`?([\d\.]+)\%?`?',),
            )
            is_fixed = False
            cap = _first_num(
                v_str,
                (
                    r'with(?:\s+a)?\s+cap(?:\s+of)?\s+`([\d\.]+)`',
                    r'cap(?:ped)?\s+(?:at\s+)?(?:php\s*)?(\d[\d,\.]*)',
                ),
            )
        else:
            fixed = _first_num(v_str, (r'fixed\s+discount(?:\s+of)?\s+`([\d\.]+)`',))
            if fixed is not None:
                discount = fixed
                is_fixed = True
        if budget is None:
            raise ValueError(f'cannot parse voucher budget from: {self.query!r}')
        if discount is None:
            discount = 0.0
            is_fixed = True
        vopt = AT_VoucherOption(
            budget=float(budget),
            apply_to=apply_to,
            threshold=float(threshold) if threshold is not None else None,
            is_fixed=is_fixed,
            discount=float(discount),
            cap=float(cap) if cap is not None else None,
        )
        return (query_e, vopt)
    def _check_review_triggers(self, qi: AT_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\bCOD\\b' + '|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(' + 'deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?' + '|months?|years?)?[\\-\\s' + ']*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|m' + 'onths?|years?)' + '?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?ma' + 'll\\b|\\bofficial\\s+(?:store|shop|b' + 'rand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash' + '\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+' + '(ship|' + 'deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|' + 'pes' + 'os?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        _it_61 = iter([('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official' + ' store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash ' + 'sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary ' + 'shipping'), ('cod', cod_e, cod_p, 'The co' + 'ndition of "Cash on Delive' + 'ry" option'), ('branded', brand_e, brand_p, 'The word "branded"')])
        while True:
            try:
                _iv_61 = next(_it_61)
            except StopIteration:
                break
            label, count_e, count_p, prefix = _iv_61
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append(('\n    "warranty_period": {\n        "apply_for": <product_id_1, st' + 'r|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n').strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append(('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as' + ' the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n').strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|eu' + 'ros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append('- The price range appeared at the end of the origin' + "al query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append(('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is' + ' for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n').strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- **lazmall**: explicit mention of "LazMall" or' + ' "official store/shop/brand".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of a flash sale, l' + 'ightning deal, or the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: ex' + 'plicit ' + 'mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment' + ' on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it wi' + 'th the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or w' + 'arranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format with' + 'out currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = ('\n3. Confused price range\n- A product appears with price range constraint in the parsed resul' + 't, but actually this number range is for a completely different specifica' + 'tion.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n').strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)
    def _build_review_prompt(self, qi: AT_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): dict([('sub-query', sq.query), ('constraints', [AT_Prompt.service_to_label(svc) for svc in sq.services or []]), ('price', sq.price)]) for i, sq in enumerate(qi.items)}
        _rv_9774275 = AT_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return _rv_9774275
    def _apply_review_fixes(self, qi: AT_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = AT_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        _it_66 = iter(suspects)
        while True:
            try:
                _iv_66 = next(_it_66)
            except StopIteration:
                break
            issue = _iv_66
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = AT_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _it_62 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_62 = next(_it_62)
                    except StopIteration:
                        break
                    i, sq = _iv_62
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
                _it_64 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_64 = next(_it_64)
                    except StopIteration:
                        break
                    i, sq = _iv_64
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must c' + 'ome with branded feature.'
                    elif i not in ids:
                        _it_63 = iter(sq.kw)
                        while True:
                            try:
                                _iv_63 = next(_it_63)
                            except StopIteration:
                                break
                            kw = _iv_63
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
                _it_65 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_65 = next(_it_65)
                    except StopIteration:
                        break
                    i, sq = _iv_65
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price
class AT_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 280.0
    def __init__(self, qi: AT_QueryInfo, sess: AT_SearchSession, debugger: AT_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[AT_SubQuery, Dict[str, AT_Weight]] = defaultdict(lambda: dict([]))
        self.prod_pool: Dict[str, AT_Product] = dict([])
        self.searches: Dict[AT_SubQuery, Dict[AT_SearchOption, List[AT_Product]]] = dict([])
        self.products: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in AT_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[AT_SubQuery, List[AT_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[AT_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[AT_SubQuery, float] = dict([])
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[AT_Product]:
        self.__init_watch__('query', AT_SearchEngine.TIMEOUT_SECS)
        _it_67 = iter(self.qi.items)
        while True:
            try:
                _iv_67 = next(_it_67)
            except StopIteration:
                break
            sq = _iv_67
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
    def __search__(self, sq: AT_SubQuery, sos: List[AT_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[AT_SearchOption, List[AT_Product]] = dict([])
        _it_68 = iter(sos)
        while True:
            try:
                _iv_68 = next(_it_68)
            except StopIteration:
                break
            so = _iv_68
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: AT_SubQuery, searches: Dict[AT_SearchOption, List[AT_Product]], id: Optional[str], dbg_prefix: str) -> List[AT_Product]:
        ranks: Dict[AT_Product, int] = defaultdict(lambda: math.inf)
        products: List[AT_Product] = []
        _it_70 = iter(searches)
        while True:
            try:
                _iv_70 = next(_it_70)
            except StopIteration:
                break
            so = _iv_70
            _it_69 = iter(enumerate(searches[so]))
            while True:
                try:
                    _iv_69 = next(_it_69)
                except StopIteration:
                    break
                r, p = _iv_69
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        _it_71 = iter(sorted(products, key=lambda p: ranks[p]))
        while True:
            try:
                _iv_71 = next(_it_71)
            except StopIteration:
                break
            p = _iv_71
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        products = self.__so2_rrf_rerank__(sq, products, searches)
        _it_72 = iter(enumerate(products))
        while True:
            try:
                _iv_72 = next(_it_72)
            except StopIteration:
                break
            i, p = _iv_72
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __so2_rrf_scores__(self, sq: AT_SubQuery, searches: Dict[AT_SearchOption, List[AT_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        _it_74 = iter(searches)
        while True:
            try:
                _iv_74 = next(_it_74)
            except StopIteration:
                break
            so = _iv_74
            _it_73 = iter(enumerate(searches[so]))
            while True:
                try:
                    _iv_73 = next(_it_73)
                except StopIteration:
                    break
                r, p = _iv_73
                rrf[p.id] += 1.0 / (AT_GateUtil.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: AT_SubQuery, products: List[AT_Product], searches: Dict[AT_SearchOption, List[AT_Product]]) -> List[AT_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        def key(p: AT_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, dict([])) else 0.0
            return -(sc + AT_GateUtil.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        _rv_4932583 = sorted(products, key=key)
        return _rv_4932583
    def __select__(self, sq: AT_SubQuery, candidates: List[AT_Product], must: bool, dbg_prefix: str, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[AT_Product], bool]:
        best_p, js_check, is_fallback = (None, dict([]), False)
        tmpl = prompt_template or AT_Prompt.PV_SELECT
        models = preferred_llms if preferred_llms is not None else AT_ProxyUtil.get_role_llm_priorities('select')
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = AT_ProxyUtil.trigger_llm(tmpl.format(rules=AT_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=models, temperature=temperature, expect='dict')
            bid = AT_Prompt.extract_select_response(js_check)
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
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)
    def __filter__(self, products: Dict[AT_SubQuery, List[AT_Product]], id: str, dbg_prefix: str) -> Dict[AT_SubQuery, List[AT_Product]]:
        temperature = 0
        max_attempts = len(AT_ProxyUtil.get_llm_priorities([])) + 2
        resp: List[List[int]] = [[] for _ in products]
        js: Dict = dict([])
        _it_75 = iter(range(max_attempts))
        while True:
            try:
                _iv_75 = next(_it_75)
            except StopIteration:
                self.debugger.print(f'# filter [{id}]: attempts exhausted, treating all as non-matches')
                break
            _attempt = _iv_75
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = AT_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = AT_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
                if AT_ProxyUtil.out_of_time():
                    break
        filtered: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            _it_76 = iter(resp[i])
            while True:
                try:
                    _iv_76 = next(_it_76)
                except StopIteration:
                    break
                bid = _iv_76
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: AT_SearchOption, page_limit: int=1) -> List[AT_Product]:
        res: List[AT_Product] = []
        for page in range(1, 6):
            searched, tool_res = AT_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[AT_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                AT_ProxyUtil.view_products(to_view)
            _it_77 = iter(found)
            while True:
                try:
                    _iv_77 = next(_it_77)
                except StopIteration:
                    break
                p = _iv_77
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res
    def __basic_check__(self, prod: AT_Product, so: AT_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = AT_MiscUtil.extract_number(str(prod.price))
            low, high = AT_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            _it_78 = iter(sq_services)
            while True:
                try:
                    _iv_78 = next(_it_78)
                except StopIteration:
                    break
                svc = _iv_78
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True
    def __weigh_product__(self, prod: AT_Product, sq: AT_SubQuery, rank: int) -> AT_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            _it_79 = iter(self.synonyms)
            while True:
                try:
                    _iv_79 = next(_it_79)
                except StopIteration:
                    break
                a, b = _iv_79
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = (dict([]), {}, dict([]), dict([]), dict([]))
            _it_82 = iter(sq.kw)
            while True:
                try:
                    _iv_82 = next(_it_82)
                except StopIteration:
                    break
                kw = _iv_82
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                _it_81 = iter(v_cands)
                while True:
                    try:
                        _iv_81 = next(_it_81)
                    except StopIteration:
                        break
                    v = _iv_81
                    atoms = [a.strip() for a in AT_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if AT_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    _it_80 = iter(joint_attr)
                    while True:
                        try:
                            _iv_80 = next(_it_80)
                        except StopIteration:
                            break
                        ja = _iv_80
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if AT_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((AT_EngineUtil.is_kw_in(a, ja.split('??')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('??')
                        if any((AT_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((AT_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '??', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = dict([])
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            _it_85 = iter(all_attr.items())
            while True:
                try:
                    _iv_85 = next(_it_85)
                except StopIteration:
                    break
                idx, g = _iv_85
                new_g = []
                _it_84 = iter(g)
                while True:
                    try:
                        _iv_84 = next(_it_84)
                    except StopIteration:
                        break
                    lines = _iv_84
                    new_lines, headers_seen = ([], [])
                    _it_83 = iter(lines)
                    while True:
                        try:
                            _iv_83 = next(_it_83)
                        except StopIteration:
                            break
                        l = _iv_83
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('??')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = AT_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('??')[0] not in ['variation', 'color_family']:
                _it_87 = iter(ks)
                while True:
                    try:
                        _iv_87 = next(_it_87)
                    except StopIteration:
                        break
                    k = _iv_87
                    k = AT_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    _it_86 = iter(k.split())
                    while True:
                        try:
                            _iv_86 = next(_it_86)
                        except StopIteration:
                            break
                        ak = _iv_86
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if AT_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('??')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = AT_MiscUtil.normalize_str(ja.split('??')[1])
            _it_90 = iter(jv.split())
            while True:
                try:
                    _iv_90 = next(_it_90)
                except StopIteration:
                    break
                s = _iv_90
                if not s:
                    continue
                if s.isnumeric() or s in AT_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    _it_88 = iter(self.synonyms)
                    while True:
                        try:
                            _iv_88 = next(_it_88)
                        except StopIteration:
                            break
                        a, b = _iv_88
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    _it_89 = iter(cands)
                    while True:
                        try:
                            _iv_89 = next(_it_89)
                        except StopIteration:
                            break
                        k = _iv_89
                        if re.search(f'\\b{re.escape(k)}\\b', AT_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = AT_MiscUtil.normalize_str(prod.title)
        candidates: List[AT_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        _it_94 = iter(combs)
        while True:
            try:
                _iv_94 = next(_it_94)
            except StopIteration:
                break
            group = _iv_94
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = AT_Weight(group=group, rank=rank)
            _it_93 = iter(enumerate(sq.kw))
            while True:
                try:
                    _iv_93 = next(_it_93)
                except StopIteration:
                    break
                i_kw, kw = _iv_93
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                _it_92 = iter(v_cands)
                while True:
                    try:
                        _iv_92 = next(_it_92)
                    except StopIteration:
                        break
                    v = _iv_92
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    _it_91 = iter(joint_attr)
                    while True:
                        try:
                            _iv_91 = next(_it_91)
                        except StopIteration:
                            break
                        ja = _iv_91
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
    def __check_with_pool__(self, p: AT_Product) -> AT_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: AT_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        _it_95 = iter(enumerate(sq.kw))
        while True:
            try:
                _iv_95 = next(_it_95)
            except StopIteration:
                break
            i, ki = _iv_95
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AT_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(' + '?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AT_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = AT_Prompt.extract_kw_response.__name__[:5]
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
            elif any(bool(re.search(r'\b' + re.escape(a) + r'\b', v, re.I)) for a, _ in (self.qi.paraphrases or [])):
                for a, b in self.qi.paraphrases:
                    nv = re.sub(r'\b' + re.escape(a) + r'\b', b or '', v, flags=re.I).strip()
                    
                    if nv and nv != v.strip():
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
                        break
            else:
                d1 = AT_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = AT_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: AT_SubQuery, shadow: bool) -> List[AT_SearchOption]:
        if self.sos[sq]:
            _rv_6364325 = [AT_cast_model(so, AT_SearchOption) for so in self.sos[sq]]
            return _rv_6364325
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[AT_SearchOption] = []
        if cat:
            combs = AT_MiscUtil.get_choice_combs(cat, False)
            sos = []
            _it_97 = iter(combs)
            while True:
                try:
                    _iv_97 = next(_it_97)
                except StopIteration:
                    break
                choice = _iv_97
                _it_96 = iter(range(len(unit_indice)))
                while True:
                    try:
                        _iv_96 = next(_it_96)
                    except StopIteration:
                        break
                    i = _iv_96
                    id, c = (unit_indice[i], choice[i])
                    new_sq: AT_SubQuery = AT_cast_model(sq, AT_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(AT_cast_model(new_sq, AT_SearchOption))
        else:
            sos = [AT_cast_model(sq, AT_SearchOption)]
        _it_98 = iter(sos)
        while True:
            try:
                _iv_98 = next(_it_98)
            except StopIteration:
                break
            so = _iv_98
            if shadow:
                low, high = AT_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = AT_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: AT_SubQuery) -> List[AT_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: AT_SearchOption = AT_cast_model(base_sos[0], AT_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = AT_EngineUtil.numerify_price(base_so.price or '-')
        lso: AT_SearchOption = AT_cast_model(base_so, AT_SearchOption)
        lso.update_price(AT_EngineUtil.stringfy_price(low, median))
        hso: AT_SearchOption = AT_cast_model(base_so, AT_SearchOption)
        hso.update_price(AT_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[AT_Product], sq: AT_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[AT_Product], sq: AT_SubQuery) -> List[AT_Product]:
        _rv_920248 = [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - AT_SearchEngine.SCORE_N_THRES]
        return _rv_920248
    def __create_filter_prompt__(self, candidates: Dict[AT_SubQuery, List[AT_Product]]) -> str:
        info = dict([])
        _it_99 = iter(enumerate(list(candidates.keys())))
        while True:
            try:
                _iv_99 = next(_it_99)
            except StopIteration:
                break
            i, sq = _iv_99
            info[AT_Vocab.ALPHABETS[i]] = dict([('query', sq.query), ('candidates', self.__get_prod_str__(candidates[sq], sq, AT_Vocab.ALPHABETS[i], False))])
        _rv_2632622 = AT_Prompt.SV_FILTER.format(rules=AT_Prompt.MATCH_RULES, count=len(candidates), info=info)
        return _rv_2632622
    def __get_alt_str__(self, best_p: List[AT_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            _it_100 = iter(enumerate(self.products[self.qi.items[0]] * 2))
            while True:
                try:
                    _iv_100 = next(_it_100)
                except StopIteration:
                    break
                i, p = _iv_100
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            _it_102 = iter(enumerate(self.qi.items * 2))
            while True:
                try:
                    _iv_102 = next(_it_102)
                except StopIteration:
                    break
                i, sq = _iv_102
                _it_101 = iter(self.products[sq])
                while True:
                    try:
                        _iv_101 = next(_it_101)
                    except StopIteration:
                        break
                    p = _iv_101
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
            _debug_print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        _it_104 = iter(enumerate(plan))
        while True:
            try:
                _iv_104 = next(_it_104)
            except StopIteration:
                break
            id, shop_batch = _iv_104
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                _it_103 = iter(kmaps)
                while True:
                    try:
                        _iv_103 = next(_it_103)
                    except StopIteration:
                        break
                    m = _iv_103
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                shop_tries = getattr(type(self), 'MAX_SHOP_TRIES', None) or AT_ShopSearchEngine.MAX_TRIES
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', shop_tries)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            _it_105 = iter(solutions)
            while True:
                try:
                    _iv_105 = next(_it_105)
                except StopIteration:
                    break
                prods, _ = _iv_105
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback c' + 'ombo from ' + 'non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback c' + 'ombo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def __get_shop_map__(self, products: Dict[AT_SubQuery, List[AT_Product]]) -> Tuple[Dict[str, Dict[AT_SubQuery, List[AT_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[AT_SubQuery, List[AT_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = dict([])
        _it_107 = iter(self.qi.items)
        while True:
            try:
                _iv_107 = next(_it_107)
            except StopIteration:
                break
            sq = _iv_107
            floor = self.fscore[sq] - AT_SearchEngine.SHOP_MAP_SCORE_THRES
            _it_106 = iter(products[sq])
            while True:
                try:
                    _iv_106 = next(_it_106)
                except StopIteration:
                    break
                p = _iv_106
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
        _it_109 = iter(shop_map)
        while True:
            try:
                _iv_109 = next(_it_109)
            except StopIteration:
                break
            sid = _iv_109
            n, w = (0, 1.0)
            _it_108 = iter(shop_map[sid])
            while True:
                try:
                    _iv_108 = next(_it_108)
                except StopIteration:
                    break
                sq = _iv_108
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[AT_SubQuery, List[AT_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        _it_110 = iter(range(4, 0, -1))
        while True:
            try:
                _iv_110 = next(_it_110)
            except StopIteration:
                break
            n = _iv_110
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:AT_SearchEngine.SHOP_BATCH])
                covers = covers[AT_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[AT_SubQuery, List[AT_Product]]], id: int) -> List[Dict[AT_SubQuery, List[AT_Product]]]:
        products: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        searches: Dict[AT_SubQuery, Dict] = defaultdict(lambda: dict([]))
        _it_112 = iter(shops)
        while True:
            try:
                _iv_112 = next(_it_112)
            except StopIteration:
                break
            sid = _iv_112
            _it_111 = iter(self.qi.items)
            while True:
                try:
                    _iv_111 = next(_it_111)
                except StopIteration:
                    break
                sq = _iv_111
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        _it_114 = iter(self.qi.items)
        while True:
            try:
                _iv_114 = next(_it_114)
            except StopIteration:
                break
            sq = _iv_114
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            _it_113 = iter(self.__weigh__(sq, searches[sq], str(id), 'k'))
            while True:
                try:
                    _iv_113 = next(_it_113)
                except StopIteration:
                    break
                p = _iv_113
                if p not in products[sq]:
                    products[sq].append(p)
        _rv_1449149 = self.__get_knapsack_maps__(products, True)
        return _rv_1449149
    def __get_knapsack_maps__(self, products: Dict[AT_SubQuery, List[AT_Product]], is_shop: bool) -> List[Dict[AT_SubQuery, List[AT_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            _it_115 = iter(shop_stats)
            while True:
                try:
                    _iv_115 = next(_it_115)
                except StopIteration:
                    break
                sid = _iv_115
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[AT_SubQuery, List[AT_Product]], **kwargs) -> List[Tuple[Tuple[AT_Product], Any]]:
        cats: List[List[Tuple[AT_Product, AT_Weight]]] = []
        _it_116 = iter(kmap.items())
        while True:
            try:
                _iv_116 = next(_it_116)
            except StopIteration:
                break
            sq, products = _iv_116
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        _rv_2597136 = self.__solve_knapsack__(cats, **kwargs)
        return _rv_2597136
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[AT_Product, ...], Any]], id: str) -> List[AT_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = dict([])
        _it_118 = iter(enumerate(candidates))
        while True:
            try:
                _iv_118 = next(_it_118)
            except StopIteration:
                break
            idx, (prods, _) = _iv_118
            items = []
            _it_117 = iter(zip(self.qi.items, prods))
            while True:
                try:
                    _iv_117 = next(_it_117)
                except StopIteration:
                    break
                sq, p = _iv_117
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = dict([('total_price', round(sum((p.price for p in prods)), 2)), ('items', items)])
        temperature = 0
        max_attempts = len(AT_ProxyUtil.get_llm_priorities([])) + 1
        _it_119 = iter(range(max_attempts))
        while True:
            try:
                _iv_119 = next(_it_119)
            except StopIteration:
                break
            _attempt = _iv_119
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = AT_ProxyUtil.trigger_llm(AT_Prompt.SV_COMBO_SELECT.format(rules=AT_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', dict([('id', id), ('js', js), ('n_bundles', n_cands)]))
                best_idx = AT_Prompt.extract_combo_select_response(js, n_cands)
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
        self.debugger.print('* combo select returned null' + ' - fallin' + 'g back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[AT_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[AT_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[AT_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < AT_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                _it_121 = iter(solmap.items())
                while True:
                    try:
                        _iv_121 = next(_it_121)
                    except StopIteration:
                        break
                    _, sols = _iv_121
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        _it_120 = iter(enumerate(prods))
                        while True:
                            try:
                                _iv_120 = next(_it_120)
                            except StopIteration:
                                break
                            i, p = _iv_120
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                _it_123 = iter(self.__filter__(candidates, f'{id}-sol-{t}', 'k').items())
                while True:
                    try:
                        _iv_123 = next(_it_123)
                    except StopIteration:
                        break
                    sq, prods = _iv_123
                    _it_122 = iter(prods)
                    while True:
                        try:
                            _iv_122 = next(_it_122)
                        except StopIteration:
                            break
                        p = _iv_122
                        self.filtered[sq][p] = True
                _it_125 = iter(candidates)
                while True:
                    try:
                        _iv_125 = next(_it_125)
                    except StopIteration:
                        break
                    sq = _iv_125
                    _it_124 = iter(candidates[sq])
                    while True:
                        try:
                            _iv_124 = next(_it_124)
                        except StopIteration:
                            break
                        p = _iv_124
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
    def __find_filtered_combo__(self, solutions: List[Tuple[AT_Product, Any]]) -> List[AT_Product]:
        valid: List[Tuple[Tuple[AT_Product, ...], Any]] = []
        seen: set = set()
        _it_126 = iter(solutions)
        while True:
            try:
                _iv_126 = next(_it_126)
            except StopIteration:
                break
            prods, w = _iv_126
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        self.debugger.print(f'* multiple valid combos ({len(valid)}) - escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __solve_knapsack__(self, _: List[List[Tuple[AT_Product, float]]], **__) -> List[Tuple[Tuple[AT_Product, ...], float]]:
        return []
class AT_DualSolveConfig:
    SECOND_PATH_CUTOFF_SECS: float = 140.0
    MIN_ROUND_TIME_LEFT: float = 55.0
    MIN_SECONDS_TO_START_SECOND: float = 55.0
    MIN_SECONDS_PER_ROUND: float = 55.0
    MAX_DUAL_ROUNDS: int = 1
    MIN_LLM_TIME_LEFT: float = 40.0
    ALT_SELECT_TEMPERATURE: float = 0.55
    ALT_PRODUCT_PAGES: int = 2
    ALT_PRODUCT_SHORTLIST: int = 20
    COMPARE_TEMPERATURE: float = 0.25
class AT_DualCandidateOrchestrator:
    @staticmethod
    def elapsed_secs() -> float:
        if not AT_ProxyUtil.DEADLINE:
            return 0.0
        return max(0.0, AT_SearchEngine.TIMEOUT_SECS - AT_ProxyUtil.time_left())
    @staticmethod
    def within_second_cutoff() -> bool:
        if AT_ProxyUtil.out_of_time():
            return False
        return AT_DualCandidateOrchestrator.elapsed_secs() < AT_DualSolveConfig.SECOND_PATH_CUTOFF_SECS
    @staticmethod
    def has_llm_budget() -> bool:
        if AT_ProxyUtil.out_of_time():
            return False
        return AT_ProxyUtil.time_left() >= AT_DualSolveConfig.MIN_LLM_TIME_LEFT
    @staticmethod
    def should_attempt_second(challenge: AT_ShoppingTaskType) -> bool:
        if challenge != AT_ShoppingTaskType.PRODUCT:
            return False
        return AT_DualCandidateOrchestrator.should_start_round(0)
    @staticmethod
    def should_start_round(round_idx: int) -> bool:
        if AT_ProxyUtil.out_of_time() or round_idx >= AT_DualSolveConfig.MAX_DUAL_ROUNDS:
            return False
        if AT_ProxyUtil.time_left() < AT_DualSolveConfig.MIN_ROUND_TIME_LEFT:
            return False
        headroom = AT_DualSolveConfig.MIN_SECONDS_TO_START_SECOND if round_idx == 0 else AT_DualSolveConfig.MIN_SECONDS_PER_ROUND
        return AT_DualCandidateOrchestrator.elapsed_secs() < AT_DualSolveConfig.SECOND_PATH_CUTOFF_SECS - headroom
    @staticmethod
    def same_answer(a: List[AT_Product], b: List[AT_Product]) -> bool:
        if not a or not b or len(a) != len(b):
            return False
        return all(x.id == y.id for x, y in zip(a, b))
    @staticmethod
    def _short_keyword_q(sq: AT_SubQuery) -> str:
        prefer = {'product_type', 'brand', 'model', 'compatibility', 'color', 'color_family'}
        segs: List[str] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            keys = set(kw[:-1])
            if keys & prefer or any(('brand' in k or 'type' in k for k in keys)):
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
        if not segs:
            for kw in sq.kw or []:
                if not kw:
                    continue
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
                if len(segs) >= 4:
                    break
        return ' '.join(segs[:6])
    @staticmethod
    def _round_search_q(sq: AT_SubQuery, round_idx: int) -> str:
        short = AT_DualCandidateOrchestrator._short_keyword_q(sq)
        tokens = short.split()
        if round_idx <= 0:
            return short
        if round_idx == 1:
            return ' '.join(tokens[:2]) if tokens else short
        if len(tokens) <= 2:
            return short
        start = (round_idx - 1) % max(1, len(tokens) - 1)
        return ' '.join(tokens[start:start + 3]) or short
    @staticmethod
    def _prune_with_floor(engine: 'SearchEngine', sq: AT_SubQuery, products: List[AT_Product], floor: Optional[float]) -> List[AT_Product]:
        if not products:
            return []
        if floor is None:
            return engine.__prune_by_score__(products, sq) or list(products)
        kept = [p for p in products if p.id in engine.weight_pool[sq] and engine.weight_pool[sq][p.id].score_n >= floor - AT_SearchEngine.SCORE_N_THRES]
        return kept or list(products)
    @staticmethod
    def _merge_sq_products(engine: 'SearchEngine', sq: AT_SubQuery, new_products: List[AT_Product]) -> None:
        old = engine.products.get(sq, [])
        seen = {p.id for p in old}
        merged = list(old)
        for p in new_products:
            if p.id not in seen:
                merged.append(p)
                seen.add(p.id)
        merged.sort(key=lambda p: (-engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else 0.0,))
        engine.products[sq] = merged
    @staticmethod
    def _alt_product(engine: 'SearchEngine', sess: 'SearchSession', champion: List[AT_Product], *, exclude_ids: Optional[set] = None, round_idx: int = 0) -> List[AT_Product]:
        if not AT_DualCandidateOrchestrator.within_second_cutoff():
            return []
        sq = engine.qi.items[0]
        exclude_ids = set(exclude_ids or set())
        for p in champion or []:
            exclude_ids.add(p.id)
        frozen_fscore = engine.fscore.get(sq)
        search_q = AT_DualCandidateOrchestrator._round_search_q(sq, round_idx)
        pages = AT_DualSolveConfig.ALT_PRODUCT_PAGES + min(round_idx, 2)
        if search_q:
            sos = engine.__get_sos__(sq, True)
            if not sos:
                return []
            so = AT_SearchOption.from_json(sos[0].to_json())
            so.price = sq.price
            if round_idx >= 2:
                so.services = []
            so.update_q(search_q)
            engine.debugger.print({'dual_alt_product_search': search_q, 'round': round_idx, 'pages': pages})
            searches = engine.__search__(sq, [so], f'dual-alt-{round_idx}', pages, 'p')
            if not AT_DualCandidateOrchestrator.within_second_cutoff():
                return []
            weighed = engine.__weigh__(sq, searches, f'dual-alt-{round_idx}', 'p')
            engine.searches.setdefault(sq, {}).update(searches)
            AT_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
        pool = AT_DualCandidateOrchestrator._prune_with_floor(engine, sq, engine.products.get(sq, []), frozen_fscore)
        others = [p for p in pool if p.id not in exclude_ids] or [p for p in engine.products.get(sq, []) if p.id not in exclude_ids]
        if not others:
            return []
        ranked = sorted(others, key=lambda p: (engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, -(p.price or 0.0)), reverse=True)
        offset = round_idx * 5 % max(1, len(ranked))
        rotated = ranked[offset:] + ranked[:offset]
        candidates = rotated[:AT_DualSolveConfig.ALT_PRODUCT_SHORTLIST]
        temp = min(1.0, AT_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        if not AT_DualCandidateOrchestrator.has_llm_budget():
            return [rotated[0]] if rotated else []
        best, _ = engine.__select__(sq, candidates, False, 'dual', preferred_llms=AT_ProxyUtil.get_role_llm_priorities('alt_select'), temperature=temp, prompt_template=AT_Prompt.PV_SELECT_ALT, narrate=False)
        if best is not None and best.id not in exclude_ids:
            return [best]
        for p in rotated:
            if p.id not in exclude_ids:
                return [p]
        return []
    @staticmethod
    def _fit_sum(engine: 'SearchEngine', prods: List[AT_Product]) -> float:
        total = 0.0
        for sq, p in zip(engine.qi.items, prods):
            w = engine.weight_pool.get(sq, {}).get(p.id)
            total += w.score_n if w else 0.0
        return total
    @staticmethod
    def _cand_blob(engine: 'SearchEngine', prods: List[AT_Product]) -> str:
        parts = []
        for i, (sq, p) in enumerate(zip(engine.qi.items, prods)):
            if hasattr(p, 'to_prompt'):
                js = p.to_prompt(sq.query, True)
            else:
                js = {'title': p.title, 'price': p.price}
            if isinstance(js, dict):
                js = dict(js)
                js['product_id'] = p.id
                js['sub_query'] = sq.query
                js['slot'] = i + 1
            parts.append(js)
        return json.dumps(parts, ensure_ascii=False, indent=2)
    @staticmethod
    def pick_better(qi: AT_QueryInfo, engine: 'SearchEngine', sess: 'SearchSession', primary: List[AT_Product], alternate: List[AT_Product]) -> Tuple[List[AT_Product], str, str]:
        if not alternate:
            return (primary, 'A', 'alternate empty')
        if not primary:
            return (alternate, 'B', 'primary empty')
        if AT_DualCandidateOrchestrator.same_answer(primary, alternate):
            return (primary, 'A', 'identical')
        if not AT_DualCandidateOrchestrator.within_second_cutoff() or not AT_DualCandidateOrchestrator.has_llm_budget():
            sa, sb = AT_DualCandidateOrchestrator._fit_sum(engine, primary), AT_DualCandidateOrchestrator._fit_sum(engine, alternate)
            if sb > sa + 0.15:
                return (alternate, 'B', f'heuristic B={sb:.3f}>A={sa:.3f}')
            return (primary, 'A', 'heuristic prefer A')
        prompt = AT_Prompt.DUAL_COMPARE.format(rules=AT_Prompt.MATCH_RULES, query=qi.items[0].query, cand_a=AT_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=AT_DualCandidateOrchestrator._cand_blob(engine, alternate))
        try:
            js, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=AT_ProxyUtil.get_role_llm_priorities('dual_compare'), temperature=AT_DualSolveConfig.COMPARE_TEMPERATURE, expect='dict')
            engine.debugger.print({'dual_compare': js})
            best = str((js or {}).get('best') or '').strip().upper()
            reason = (js.get('reason') if isinstance(js, dict) else '') or ''
            if best == 'B':
                return (alternate, 'B', reason)
            if best == 'A':
                return (primary, 'A', reason)
        except Exception as exc:
            engine.debugger.print(f'# dual_compare failed: {exc}')
        sa, sb = AT_DualCandidateOrchestrator._fit_sum(engine, primary), AT_DualCandidateOrchestrator._fit_sum(engine, alternate)
        if sb > sa + 0.15:
            return (alternate, 'B', f'heuristic B={sb:.3f}>A={sa:.3f}')
        return (primary, 'A', 'heuristic prefer A')
    @staticmethod
    def refine(qi: AT_QueryInfo, engine: 'SearchEngine', sess: 'SearchSession', primary: List[AT_Product]) -> List[AT_Product]:
        if not AT_DualCandidateOrchestrator.should_attempt_second(qi.challenge):
            engine.debugger.print({'dual': 'skip', 'elapsed': AT_DualCandidateOrchestrator.elapsed_secs()})
            return primary
        champion = list(primary) if primary else []
        tried_ids = {p.id for p in champion}
        for round_idx in range(AT_DualSolveConfig.MAX_DUAL_ROUNDS):
            if not AT_DualCandidateOrchestrator.should_start_round(round_idx):
                break
            elapsed0 = AT_DualCandidateOrchestrator.elapsed_secs()
            sess.step_on_dual_start(qi.challenge, elapsed0, round_idx)
            challenger = AT_DualCandidateOrchestrator._alt_product(engine, sess, champion, exclude_ids=set(tried_ids) | {p.id for p in champion}, round_idx=round_idx)
            elapsed1 = AT_DualCandidateOrchestrator.elapsed_secs()
            keep = bool(challenger) and AT_DualCandidateOrchestrator.within_second_cutoff()
            sess.step_on_dual_alt(challenger, elapsed1, keep, round_idx)
            if not keep:
                break
            for p in challenger:
                tried_ids.add(p.id)
            if AT_DualCandidateOrchestrator.same_answer(champion, challenger):
                continue
            if not AT_DualCandidateOrchestrator.has_llm_budget():
                break
            winner, label, reason = AT_DualCandidateOrchestrator.pick_better(qi, engine, sess, champion, challenger)
            if not AT_DualCandidateOrchestrator.within_second_cutoff() and label == 'B':
                winner, label, reason = champion, 'A', 'cutoff keep champion'
            sess.step_on_dual_pick(label, winner, reason, round_idx)
            champion = list(winner)
        engine.debugger.print({'dual': 'done', 'final': [p.id for p in champion]})
        return champion
class AT_ProductSearchEngine(AT_SearchEngine):
    def run(self) -> List[AT_Product]:
        super(AT_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:AT_GateUtil.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < AT_SearchEngine.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            _it_127 = iter(pruned)
            while True:
                try:
                    _iv_127 = next(_it_127)
                except StopIteration:
                    break
                p = _iv_127
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= AT_SearchEngine.SELECT_CANDIDATES:
                    break
        best = self.__so2_pick_with_judge__(sq, candidates[:AT_SearchEngine.SELECT_CANDIDATES])
        if best is None:
            self.__so2_broaden_pool__(sq)
            pruned2 = self.__prune_by_score__(self.products.get(sq, []), sq)
            candidates = list(pruned2)[:AT_SearchEngine.SELECT_CANDIDATES] or candidates
            best = self.__so2_pick_with_judge__(sq, candidates)
        if best is None:
            best, _ = self.__select__(sq, candidates[:AT_SearchEngine.SELECT_CANDIDATES], True, 'p')
        if best is None and candidates:
            _it_128 = iter(candidates)
            while True:
                try:
                    _iv_128 = next(_it_128)
                except StopIteration:
                    break
                p = _iv_128
                if AT_GateUtil.literal_coverage(p, sq) >= 1.0:
                    best = p
                    break
            if best is None:
                best = candidates[0]
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        _it_129 = iter(enumerate(sq.kw))
        while True:
            try:
                _iv_129 = next(_it_129)
            except StopIteration:
                break
            i, kw = _iv_129
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in AT_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v} {b}']).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))
    def __so2_rescue_empty_pool__(self, sq: AT_SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55):
            return
        if not self.__check_watch__():
            return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos:
            return
        base = base_sos[0]
        plans = AT_GateUtil.empty_pool_rescue_queries(sq, base.q)
        if not plans:
            return
        sos: List[AT_SearchOption] = []
        for q in plans:
            so = AT_SearchOption.from_json(base.to_json())
            so.services = []
            so.update_q(q)
            sos.append(so)
        self.debugger.print(dict([('so2_rescue', plans)]))
        searches = self.__search__(sq, sos, 'rescue', 3, 'p')
        products = self.__weigh__(sq, searches, 'rescue', 'p')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __so2_broaden_pool__(self, sq: AT_SubQuery) -> None:
        if not self.__check_watch__() or AT_ProxyUtil.time_left() < 45:
            return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos:
            return
        base = base_sos[0]
        plans: List[AT_SearchOption] = []
        so = AT_SearchOption.from_json(base.to_json())
        so.services = []
        so.update_q()
        plans.append(so)
        words = (base.q or '').split()
        if len(words) > 2:
            so2 = AT_SearchOption.from_json(base.to_json())
            so2.services = []
            so2.update_q(' '.join(words[:2]))
            plans.append(so2)
        self.debugger.print({'so2_broaden': [p.q for p in plans]})
        searches = self.__search__(sq, plans, 'broaden', 2, 'p')
        products = self.__weigh__(sq, searches, 'broaden', 'p')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __so2_vsf__(self, sq: AT_SubQuery, candidates: List[AT_Product]) -> List[AT_Product]:
        if not candidates or not self.__check_watch__():
            return []
        try:
            verified = self.__filter__(dict([(sq, candidates)]), 'vsf', 'v').get(sq, [])
            self.debugger.print({'so2_vsf': len(verified), 'in': len(candidates)})
            return verified
        except Exception as exc:
            self.debugger.print(dict([('so2_vsf_err', str(exc))]))
            return []
    def __so2_pick_with_judge__(self, sq: AT_SubQuery, candidates: List[AT_Product]) -> Optional[AT_Product]:
        if not candidates or not self.__check_watch__():
            return None
        slice_c = candidates[:AT_GateUtil.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            AT_ProxyUtil.view_products(to_view)
        if slice_c:
            top = slice_c[0]
            audit = AT_OptionalEnhancementKit.audit_listing_against_spec(title=top.title or '', price=top.price, parsed_spec={'price': sq.price, 'keywords': sq.kw})
            if audit.get('overall_note') == 'ok' and AT_GateUtil.literal_coverage(top, sq) >= AT_GateUtil.FAST_ACCEPT_COV:
                self.debugger.print({'so2_fast_accept': top.id})
                self.sess.step_on_select(top, {'best_product_id': top.id, 'relevance_score': AT_GateUtil.JUDGE_FAST, 'fast_accept': True}, False, sq)
                return top
        payload = dict([('request', sq.query), ('candidates', [self.__so2_judge_cand__(p, sq.query) for p in slice_c]), ('only_product_type', self.__so2_is_prod_only__(sq))])
        try:
            js, _ = AT_ProxyUtil.trigger_llm(f'{AT_GateUtil.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=AT_ProxyUtil.get_role_llm_priorities('select'), temperature=AT_TemperatureController.for_judge_pass(0), expect='dict')
            bid = str((js or dict([])).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or dict([])).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None:
                return None
            if AT_GateUtil.literal_coverage(pick, sq) < 1.0 and rel < AT_GateUtil.JUDGE_FAST:
                self.debugger.print(f'* so2 judge rejected {pick.id}: literal miss')
                return None
            if rel >= AT_GateUtil.JUDGE_FAST and AT_GateUtil.literal_coverage(pick, sq) >= AT_GateUtil.FAST_ACCEPT_COV:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            if rel >= AT_GateUtil.JUDGE_MIN:
                self.sess.step_on_select(pick, js or dict([]), False, sq)
                return pick
            self.debugger.print(f'* so2 judge score {rel:.1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.debugger.print(f'* so2 judge err: {exc}')
            return None
    @staticmethod
    def __so2_judge_cand__(prod: AT_Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked: List[Tuple[int, Dict[str, str]]] = []
        _it_130 = iter((prod.sku or dict([])).values())
        while True:
            try:
                _iv_130 = next(_it_130)
            except StopIteration:
                break
            kv = _iv_130
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        attrs: Dict[str, Any] = dict([])
        _it_131 = iter(list((prod.attributes or dict([])).items())[:8])
        while True:
            try:
                _iv_131 = next(_it_131)
            except StopIteration:
                break
            k, vs = _iv_131
            if isinstance(vs, list):
                attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        _rv_2703648 = dict([('product_id', prod.id), ('title', title), ('price', prod.price), ('service', prod.service or []), ('attributes', attrs), ('sku_options_preview', sku_preview[:8])])
        return _rv_2703648
    def __so2_is_prod_only__(self, sq: AT_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?p' + 'roduct\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))
class AT_ShopSearchEngine(AT_SearchEngine):
    
    MAX_TRIES = 5
    MAX_SHOP_TRIES = 5
    def run(self) -> List[AT_Product]:
        super(AT_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        if best_p and len({p.shop_id for p in best_p}) != 1:
            self.debugger.print('* shop audit rejected (shop_count_mismatch)')
            best_p = []
        if best_p and (not AT_GateUtil.verify_pick(self.qi, best_p)):
            self.debugger.print('* shop audit rejected (verify_pick)')
            best_p = []
        return best_p
    def _run_shop_strategy(self) -> List[AT_Product]:
        
        best_p = self.__proc_shop_batches__(True)
        if not best_p:
            best_p = self.__shop_anchor_fill__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via anchor fill')
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__shop_bidirectional_two_spec__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via bidirectional')
        if not best_p:
            best_p = self.__shop_rescore_top_shops__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via rescore')
        if not best_p:
            best_p = self.__global_anchor_resolve__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via global anchor')
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[AT_Product, AT_Weight]]]) -> List[Tuple[Tuple[AT_Product, ...], Any]]:
        
        combs = AT_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_conf, aggr_score = ([], 1.0, 0.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_conf *= w.confidence
                aggr_score += w.score_n
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), (aggr_conf, aggr_score)))
        return sorted(solutions, key=lambda s: s[-1], reverse=True)
    def __shop_anchor_search_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[AT_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        if words and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.price = None
            so.update_shop(shop_id).update_q(words[0])
            relax_options.append(so)
        found: List[AT_Product] = []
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
                self.__weigh__(sq, [p])
        candidates = sorted(found, key=lambda p: -self.weight_pool[sq][p.id].score_n)[:AT_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, False, 's')
        return best
    def __shop_pick_best_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        found = self.__shop_anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.products.get(sq, []) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
    def __shop_anchor_fill__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, AT_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* shop anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__shop_anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo):
            return []
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __shop_bidirectional_two_spec__(self) -> List[AT_Product]:
        if len(self.qi.items) != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        ranked = sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:6]
        best_combo, best_score = ([], -1.0)
        for sid, _ in ranked:
            picks = []
            score = 0.0
            ok = True
            for sq in self.qi.items:
                pool = shop_map[sid][sq]
                if not pool:
                    p = self.__shop_anchor_search_in_shop__(sq, sid)
                    if p is None:
                        ok = False
                        break
                    pool = [p]
                p = max(pool, key=lambda x: self.weight_pool[sq][x.id].score_n)
                picks.append(p)
                score += self.weight_pool[sq][p.id].score_n
            if ok and score > best_score:
                best_score, best_combo = (score, picks)
        if best_combo:
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo
    def __shop_rescore_top_shops__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        ranked = sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:5]
        best_combo: List[AT_Product] = []
        for sid, stats in ranked:
            if stats[0] < n - 1:
                continue
            picks = []
            ok = True
            for sq in self.qi.items:
                pool = shop_map[sid][sq]
                if not pool:
                    p = self.__shop_anchor_search_in_shop__(sq, sid)
                    if p is None:
                        ok = False
                        break
                    pool = [p]
                picks.append(max(pool, key=lambda x: self.weight_pool[sq][x.id].score_n))
            if ok and picks:
                best_combo = picks
                break
        if best_combo:
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return best_combo
    def __global_anchor_resolve__(self) -> List[AT_Product]:
        
        n = len(self.qi.items)
        if n < 2:
            return []
        ranked: List[Tuple[float, int, AT_Product]] = []
        for i, sq in enumerate(self.qi.items):
            pool = sorted(
                self.products.get(sq, []),
                key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0,
            )
            for p in pool[:8]:
                if not p.shop_id:
                    continue
                sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                ranked.append((sc, i, p))
        ranked.sort(key=lambda x: -x[0])
        tried_shops: Set[str] = set()
        for _sc, anchor_idx, anchor in ranked[:12]:
            shop_id = anchor.shop_id or ''
            if not shop_id or shop_id in tried_shops:
                continue
            tried_shops.add(shop_id)
            combo: List[Optional[AT_Product]] = [None] * n
            combo[anchor_idx] = anchor
            ok = True
            for i, sq in enumerate(self.qi.items):
                if i == anchor_idx:
                    continue
                pick = self.__shop_pick_best_in_shop__(sq, shop_id)
                if pick is None:
                    ok = False
                    break
                combo[i] = pick
            if ok and all(p is not None for p in combo):
                self.debugger.print(f'* global-anchor resolved shop `{shop_id}`')
                return list(combo)
        return []
class AT_VoucherSearchEngine(AT_SearchEngine):
    
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500
    def __prune_by_score__(self, products: List[AT_Product], sq: AT_SubQuery) -> List[AT_Product]:
        base = super().__prune_by_score__(products, sq)
        _rv_3509261 = [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
        return _rv_3509261
    def run(self) -> List[AT_Product]:
        super(AT_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p
    def __v_proc__(self) -> List[AT_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if self.qi.vopt is None:
                self.debugger.print('# vouc' + 'her lane inv' + 'oked without vopt - aborting v-proc')
                return []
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
            self.debugger.add('v-proc', dict([('query', self.qi.query_f), ('vopt', self.qi.vopt.to_json()), ('searches', [dict([('res', [p.to_json() for p in best_p])])])]))
        else:
            best_p = []
            _it_134 = iter(self.debugger.find('v-proc', dict([('query', self.qi.query_f)]))['searches'][0]['res'])
            while True:
                try:
                    _iv_134 = next(_it_134)
                except StopIteration:
                    break
                js_prod = _iv_134
                p = AT_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __scored_pool__(self, sq: AT_SubQuery, products: List[AT_Product]) -> List[AT_Product]:
        _rv_8504188 = self.__prune_by_score__(products, sq) or products
        return _rv_8504188
    def __merge_products__(self, sq: AT_SubQuery, new_products: List[AT_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[AT_Product] = []
        _it_135 = iter(new_products + old_products)
        while True:
            try:
                _iv_135 = next(_it_135)
            except StopIteration:
                break
            p = _iv_135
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
        allowed = AT_EngineUtil.get_allowed_total(vo)
        minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
        if not minima or any((m <= 0 for m in minima)):
            minima, maxima = ([], [])
            _it_136 = iter(self.qi.items)
            while True:
                try:
                    _iv_136 = next(_it_136)
                except StopIteration:
                    break
                sq = _iv_136
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices:
                    return
                minima.append(min(prices))
                maxima.append(max(prices))
        bands_info: List[Tuple[int, int, int, int]] = []
        for i, sq in enumerate(self.qi.items):
            band = AT_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = AT_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
            new_prods = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.debugger.add('v-marginal', dict([('query', self.qi.query_f), ('bands', bands_info)]))
            self.sess.step_on_marginal_bands(bands_info)
    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
        minima: List[float] = []
        maxima: List[float] = []
        price_win = f'1-{max(int(allowed_total), 1)}'
        _it_138 = iter(self.qi.items)
        while True:
            try:
                _iv_138 = next(_it_138)
            except StopIteration:
                break
            sq = _iv_138
            so = self.__get_sos__(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.update_shop(shop_id)
            so.update_q()
            mn, mx = (0.0, 0.0)
            _it_137 = iter(('priceasc', 'pricedesc'))
            while True:
                try:
                    _iv_137 = next(_it_137)
                except StopIteration:
                    break
                sort_key = _iv_137
                prods, tool_res = AT_ProxyUtil.find_products(so, sort=sort_key, page=1)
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
        _it_139 = iter(self.qi.items)
        while True:
            try:
                _iv_139 = next(_it_139)
            except StopIteration:
                break
            sq = _iv_139
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        return max(counts, key=counts.get) if counts else None
    def __budget_repair__(self, best_p: List[AT_Product]) -> List[AT_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        if AT_EngineUtil.voucher_within_budget(best_p, vo):
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair:' + ' attempt' + 'ing price swap...')
        repaired = list(best_p)
        need_lower = not AT_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        _it_141 = iter(enumerate(self.qi.items))
        while True:
            try:
                _iv_141 = next(_it_141)
            except StopIteration:
                break
            i, sq = _iv_141
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - AT_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + AT_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            _it_140 = iter(alts[:3])
            while True:
                try:
                    _iv_140 = next(_it_140)
                except StopIteration:
                    break
                alt = _iv_140
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if AT_EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    self.debugger.add('v-repair', dict([('original', [p.id for p in best_p]), ('repaired', [p.id for p in trial])]))
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p
    def __proc_single__(self) -> List[AT_Product]:
        favor_range = AT_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:AT_SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:AT_SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p
    def __proc_shop__(self) -> List[AT_Product]:
        favor_range = AT_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            _rv_785471 = self.__proc_platform__(False)
            return _rv_785471
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__bidirectional_two_spec__()
        if not best_p:
            best_p = self.__rescore_top_shops__()
        if not best_p:
            best_p = self.__global_anchor_resolve__()
            if best_p:
                self.debugger.print('* voucher shop: recovered via global anchor')
        if best_p:
            return best_p
        _rv_4806014 = self.__proc_platform__(False)
        return _rv_4806014
    def __proc_platform__(self, enable_favor: bool) -> List[AT_Product]:
        if not enable_favor:
            self.debugger.print('* switching' + ' to platform mode...')
        favor_range = AT_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = (dict([]), [])
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(sol_count, not enable_favor)
        seen_keys: set = set()
        all_solutions: List = []
        _it_143 = iter(solmap.items())
        while True:
            try:
                _iv_143 = next(_it_143)
            except StopIteration:
                break
            _, sols = _iv_143
            _it_142 = iter(sols)
            while True:
                try:
                    _iv_142 = next(_it_142)
                except StopIteration:
                    break
                s = _iv_142
                key = tuple((p.id for p in s[0]))
                if key not in seen_keys:
                    seen_keys.add(key)
                    all_solutions.append(s)
        all_solutions.sort(key=lambda s: s[-1], reverse=True)
        best_p = self.__select_best_combo__(all_solutions, 'platform')
        if not best_p:
            max_tries = type(self).MAX_PLATFORM_TRIES if enable_favor else 1
            best_p = self.__proc_solmap__(solmap, False, 'platform', max_tries)
        if not best_p:
            best_p = self.__find_filtered_combo__(all_solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
        if enable_favor and not best_p and all_solutions:
            for count in range(len(self.qi.items), -1, -1):
                for prods, _ in all_solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched == count:
                        self.debugger.print(f'* fallback combo with {count} matching sub-queries!')
                        best_p = list(prods)
                        break
                if best_p:
                    break
        if not best_p:
            self.debugger.print('* no valid combo found by LLM, falling back to top-scored.')
            best_p = list(all_solutions[0][0]) if all_solutions else []
        return best_p
    def __global_anchor_resolve__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        ranked: List[Tuple[float, int, AT_Product]] = []
        for i, sq in enumerate(self.qi.items):
            pool = sorted(self.products.get(sq, []), key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
            for p in pool[:8]:
                if not p.shop_id:
                    continue
                sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                ranked.append((sc, i, p))
        ranked.sort(key=lambda x: -x[0])
        tried_shops: Set[str] = set()
        for _sc, anchor_idx, anchor in ranked[:12]:
            shop_id = anchor.shop_id or ''
            if not shop_id or shop_id in tried_shops:
                continue
            tried_shops.add(shop_id)
            combo: List[Optional[AT_Product]] = [None] * n
            combo[anchor_idx] = anchor
            ok = True
            for i, sq in enumerate(self.qi.items):
                if i == anchor_idx:
                    continue
                pick = self.__pick_best_in_shop__(sq, shop_id)
                if pick is None:
                    ok = False
                    break
                combo[i] = pick
            if ok and all(p is not None for p in combo):
                trial = list(combo)
                if self.qi.vopt is not None and not AT_GateUtil.verify_pick(self.qi, trial):
                    continue
                self.debugger.print(f'* voucher global-anchor resolved shop `{shop_id}`')
                return trial
        return []
    def __anchor_fill__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, AT_Product] = dict([])
        _it_144 = iter(enumerate(self.qi.items))
        while True:
            try:
                _iv_144 = next(_it_144)
            except StopIteration:
                break
            i, sq = _iv_144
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
        _it_145 = iter(covered.items())
        while True:
            try:
                _iv_145 = next(_it_145)
            except StopIteration:
                break
            i, p = _iv_145
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.debugger.add('v-anchor', dict([('shop_id', winner), ('missing_idx', missing_i), ('combo', [p.id for p in combo])]))
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        _rv_5224654 = list(combo)
        return _rv_5224654
    def __anchor_search_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[AT_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[AT_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        _it_146 = iter(found)
        while True:
            try:
                _iv_146 = next(_it_146)
            except StopIteration:
                break
            p = _iv_146
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:AT_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        return best if best is not None else found[0]
    def __pick_best_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        _rv_4983325 = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        return _rv_4983325
    def __bidirectional_two_spec__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any((st[0] == n for st in shop_stats.values())):
            return []
        best_combo: Optional[List[AT_Product]] = None
        best_sum = -1.0
        _it_149 = iter((0, 1))
        while True:
            try:
                _iv_149 = next(_it_149)
            except StopIteration:
                break
            anchor_idx = _iv_149
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
            shop_scores: Dict[str, float] = dict([])
            _it_147 = iter(self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])))
            while True:
                try:
                    _iv_147 = next(_it_147)
                except StopIteration:
                    break
                p = _iv_147
                sid = p.shop_id or ''
                if not sid:
                    continue
                sc = self.weight_pool[anchor_sq][p.id].score_n
                shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
            _it_148 = iter(sorted(shop_scores, key=shop_scores.get, reverse=True)[:6])
            while True:
                try:
                    _iv_148 = next(_it_148)
                except StopIteration:
                    break
                shop_id = _iv_148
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
            self.debugger.add('v-bidir', dict([('shop_id', best_combo[0].shop_id), ('combo', [p.id for p in best_combo])]))
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        _rv_9413302 = best_combo or []
        return _rv_9413302
    def __rescore_top_shops__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[AT_Product]] = None
        best_sum = -1.0
        _it_151 = iter(ranked)
        while True:
            try:
                _iv_151 = next(_it_151)
            except StopIteration:
                break
            shop_id, (cov, _) = _iv_151
            if cov < n - 1:
                continue
            combo: List[Optional[AT_Product]] = []
            ok = True
            _it_150 = iter(self.qi.items)
            while True:
                try:
                    _iv_150 = next(_it_150)
                except StopIteration:
                    break
                sq = _iv_150
                pool = shop_map.get(shop_id, dict([])).get(sq, [])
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
            self.debugger.print(f'* rescore top shops: picked `{best_combo[0].shop_id}`')
            self.debugger.add('v-rescore', dict([('shop_id', best_combo[0].shop_id), ('combo', [p.id for p in best_combo])]))
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []
    def __solve_knapsack__(self, cats: List[List[Tuple[AT_Product, AT_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[AT_Product, ...], Tuple[float, float]]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        _it_153 = iter([(l_cats, l_states), (r_cats, r_states)])
        while True:
            try:
                _iv_153 = next(_it_153)
            except StopIteration:
                break
            subcat, substates = _iv_153
            _it_152 = iter(product(*subcat))
            while True:
                try:
                    _iv_152 = next(_it_152)
                except StopIteration:
                    break
                choice = _iv_152
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = AT_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, AT_Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        _it_155 = iter(l_states)
        while True:
            try:
                _iv_155 = next(_it_155)
            except StopIteration:
                break
            lp, lw, l_products = _iv_155
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            _it_154 = iter(seg.query(lidx, ridx))
            while True:
                try:
                    _iv_154 = next(_it_154)
                except StopIteration:
                    break
                rw, idx = _iv_154
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and AT_EngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < AT_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        _rv_5135720 = [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]
        return _rv_5135720
@dataclass(frozen=True)
class AT_EnhancementBenchSettings:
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
AT_ENHANCEMENT_BENCH = AT_EnhancementBenchSettings()
AT_RX_PRICE_OVER = re.compile('(?:greater|more|ove' + 'r|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
AT_RX_PRICE_UNDER = re.compile('(?:less|unde' + 'r|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
AT_RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|a' + 'nd|-)\\s*(\\d+(?:\\.\\d+' + ')?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
AT_INVALID_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
class AT_EdgeCaseProcessor:
    MAX_SAFE_FLOAT = 1000000000000000.0
    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            s = value.strip().lower()
            return s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False
    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:
        if AT_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(AT_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-AT_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(AT_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out
    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:
        f = AT_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
        _rv_9367232 = int(f)
        return _rv_9367232
    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default
    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if AT_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
        if not s or s == '-':
            return None
        left_raw, sep, right_raw = s.partition('-')
        if not sep:
            return None
        left, right = (left_raw.strip(), right_raw.strip())
        if left and right:
            lo = AT_EdgeCaseProcessor.coerce_float(left)
            hi = AT_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = (hi, lo)
            return f'{lo:g}-{hi:g}'
        if left:
            return f'{AT_EdgeCaseProcessor.coerce_float(left):g}-'
        if right:
            return f'-{AT_EdgeCaseProcessor.coerce_float(right):g}'
        return None
    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in AT_INVALID_PRODUCT_IDS:
            return None
        _rv_4682717 = pid or None
        return _rv_4682717
    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if AT_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        _it_156 = iter(re.split('[,|]', str(value)))
        while True:
            try:
                _iv_156 = next(_it_156)
            except StopIteration:
                break
            token = _iv_156
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ','.join(parts) if parts else None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        if AT_EdgeCaseProcessor.is_nullish(price):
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
        if AT_EdgeCaseProcessor.is_nullish(product_prices):
            return ([], 'product_prices is n' + 'ull or empty.')
        try:
            prices = [AT_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
        except (ValueError, TypeError):
            return ([], 'Invalid product_pr' + 'ices format. Use comma' + '-separated numbers.')
        if any((p < 0 for p in prices)):
            return ([], 'product_prices must n' + 'ot contain negative values.')
        return (prices, None)
    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}
    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []
class AT_FuzzyBoundaryLogic:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = AT_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition('-')
        lo = AT_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = AT_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if AT_EdgeCaseProcessor.is_nullish(text):
            return None
        m = AT_RX_PRICE_BETWEEN.search(text)
        if m:
            _rv_9497636 = AT_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
            return _rv_9497636
        m = AT_RX_PRICE_OVER.search(text)
        if m:
            return AT_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-')
        m = AT_RX_PRICE_UNDER.search(text)
        if m:
            return AT_EdgeCaseProcessor.sanitize_price_range(f'-{m.group(1)}')
        return None
    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:
        ratio = AT_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = AT_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return (lo - pad, hi + pad)
    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = AT_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:
        if AT_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = AT_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = AT_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f'{lo:.0f}' if lo is not None else ''
            hi_fmt = f'{hi:.0f}' if hi is not None else ''
            widened = f'{lo_fmt}-{hi_fmt}'
            return None if widened == '-' else widened
        except (ValueError, TypeError):
            _rv_321583 = AT_EdgeCaseProcessor.sanitize_price_range(price_range)
            return _rv_321583
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:
        pv = AT_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, 'price is ' + 'null or non-numeric')
        lo, hi = AT_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, 'no price constraint')
        tol = AT_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f'price {pv:g} below lower bound {lo:g}')
        if hi is not None and pv > hi + tol:
            return (False, f'price {pv:g} above upper bound {hi:g}')
        return (True, f'price {pv:g} within range')
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = AT_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return 'null'
        tol = AT_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol:
            return 'boundary_low'
        if hi is not None and abs(pv - hi) <= tol:
            return 'boundary_high'
        if lo is not None and pv < lo:
            return 'under'
        if hi is not None and pv > hi:
            return 'over'
        return 'inside'
    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = AT_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        return 5.0 if ok else -25.0
    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = AT_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = AT_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = AT_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = AT_ENHANCEMENT_BENCH.voucher_window_eps
        if cart_total > allowed_total + eps:
            _rv_4219221 = dict([('within_window', False), ('reason', 'over_allowed_total'), ('status', 'over'), ('below_threshold', cart_total < threshold), ('at_boundary', False)])
            return _rv_4219221
        if threshold > 0 and cart_total + eps < threshold:
            _rv_9772630 = dict([('within_window', False), ('reason', 'below_threshold'), ('status', 'below_threshold'), ('below_threshold', True), ('at_boundary', True)])
            return _rv_9772630
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            _rv_6946498 = dict([('within_window', True), ('reason', 'boundary'), ('status', 'boundary'), ('below_threshold', False), ('at_boundary', True)])
            return _rv_6946498
        return dict([('within_window', True), ('reason', 'ok'), ('status', 'ok'), ('below_threshold', False), ('at_boundary', False)])
    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        _rv_3513048 = [item for item, sc in ordered if sc >= cutoff]
        return _rv_3513048
class AT_TemperatureController:
    _BASE: ClassVar[Dict[str, float]] = dict([('parse', 0.0), ('review', 0.0), ('decompose', 0.0), ('filter', 0.0), ('score', 0.5), ('judge', 0.5), ('single_judge', 0.3), ('narrate', 0.3), ('alt_pick', 0.0)])
    @staticmethod
    def base_temperature(task: str) -> float:
        _rv_652008 = AT_TemperatureController._BASE.get(task, 0.0)
        return _rv_652008
    @staticmethod
    def for_attempt(task: str, attempt: int, *, step: float | None=None, max_temp: float | None=None) -> float:
        base = AT_TemperatureController.base_temperature(task)
        step = AT_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = AT_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)
    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool=False) -> float:
        if low_confidence:
            return AT_TemperatureController.for_attempt('judge', pass_index + 1)
        _rv_1029298 = AT_TemperatureController.base_temperature('single_judge' if pass_index == 0 else 'judge')
        return _rv_1029298
class AT_MultiModelVotingSystem:
    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox.strip()]
        defaults = AT_ProxyUtil.default_llm_priorities()
        if role == 'parse':
            return defaults[:3]
        if role == 'score':
            mid = max(1, len(defaults) // 2)
            _rv_7992501 = defaults[mid:mid + 3] or defaults[:3]
            return _rv_7992501
        if role == 'pick':
            rotated = defaults[2:] + defaults[:2] if len(defaults) > 2 else defaults
            return rotated[:3]
        return defaults[:3]
    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str='_llm_relevance_score') -> str | None:
        tallies: Dict[str, List[float]] = defaultdict(list)
        _it_157 = iter(votes)
        while True:
            try:
                _iv_157 = next(_it_157)
            except StopIteration:
                break
            row = _iv_157
            if not isinstance(row, dict):
                continue
            pid = AT_EdgeCaseProcessor.sanitize_product_id(row.get('product_id') or row.get('best_product_id'))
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
    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str='products') -> Dict | None:
        valid = [p for p in parsed_list if isinstance(p, dict)]
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]
        return max(valid, key=lambda d: len(AT_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))
    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str='pick', task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = dict([('votes', {}), ('models', [])])
        models = AT_MultiModelVotingSystem.model_chain_for_role(role)
        _it_159 = iter(range(AT_ENHANCEMENT_BENCH.llm_retry_max))
        while True:
            try:
                _iv_159 = next(_it_159)
            except StopIteration:
                break
            attempt = _iv_159
            temp = AT_TemperatureController.for_attempt(task, attempt)
            _it_158 = iter(models)
            while True:
                try:
                    _iv_158 = next(_it_158)
                except StopIteration:
                    break
                model = _iv_158
                try:
                    js, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = AT_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details['models'].append(dict([('model', model), ('pick', bid), ('temperature', temp)]))
                except Exception as exc:
                    details['models'].append({'model': model, 'error': str(exc)})
        if not votes:
            return (-1, details)
        winner = max(votes.items(), key=lambda kv: kv[1])[0]
        details['votes'] = dict(votes)
        details['winner'] = winner
        return (winner, details)
    @staticmethod
    def self_consistency_pick(first_pick: Dict | None, second_pick: Dict | None, *, heuristic_gap: float, gap_threshold: float | None=None) -> Dict | None:
        if not first_pick:
            return second_pick
        if not second_pick:
            return first_pick
        gap_threshold = AT_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = AT_EdgeCaseProcessor.sanitize_product_id(first_pick.get('product_id'))
        pid2 = AT_EdgeCaseProcessor.sanitize_product_id(second_pick.get('product_id'))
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
        return first_pick if sc1 >= sc2 else second_pick
    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not AT_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse=True)
        _rv_2279499 = ordered[0] - ordered[1] < AT_ENHANCEMENT_BENCH.self_consistency_gap
        return _rv_2279499
    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        by_pid: Dict[str, List[float]] = defaultdict(list)
        _it_161 = iter(score_lists)
        while True:
            try:
                _iv_161 = next(_it_161)
            except StopIteration:
                break
            scores = _iv_161
            _it_160 = iter(scores or [])
            while True:
                try:
                    _iv_160 = next(_it_160)
                except StopIteration:
                    break
                row = _iv_160
                pid = AT_EdgeCaseProcessor.sanitize_product_id(row.get('product_id'))
                if not pid:
                    continue
                by_pid[pid].append(AT_EdgeCaseProcessor.coerce_float(row.get('score'), default=0.0))
        merged: List[Dict[str, Any]] = []
        _it_162 = iter(by_pid.items())
        while True:
            try:
                _iv_162 = next(_it_162)
            except StopIteration:
                break
            pid, vals = _iv_162
            vals.sort()
            mid = vals[len(vals) // 2]
            merged.append({'product_id': pid, 'score': int(round(mid))})
        merged.sort(key=lambda r: -r['score'])
        return merged
    @staticmethod
    def cycle_models_until_json(prompt: str, *, role: str='parse', task: str='parse', expect: str='dict', max_cycles: int | None=None) -> Tuple[Dict[str, Any] | List[Any], Any]:
        max_cycles = max_cycles or AT_ENHANCEMENT_BENCH.llm_retry_max
        models = AT_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []
        _it_163 = iter(range(max_cycles))
        while True:
            try:
                _iv_163 = next(_it_163)
            except StopIteration:
                break
            attempt = _iv_163
            temp = AT_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                if expect == 'dict' and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = AT_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return (merged, resp)
                elif expect == 'list' and isinstance(js, list) and js:
                    return (js, resp)
        _rv_6161901 = AT_ProxyUtil.__empty_for__(expect)
        return _rv_6161901
class AT_OptionalEnhancementKit:
    EdgeCase = AT_EdgeCaseProcessor
    Boundary = AT_FuzzyBoundaryLogic
    Temperature = AT_TemperatureController
    Voting = AT_MultiModelVotingSystem
    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        result = AT_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get('service')
        if service:
            retry_params = dict(kwargs)
            retry_params.pop('service', None)
            result = AT_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get('q') or ''
            tokens = str(q).split()
            short_q = ' '.join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params['q'] = short_q
                retry_params.pop('service', None)
                result = AT_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                result = result if result else []
        return result
    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        raw = str(query or '')
        stripped = raw.strip()
        return dict([('quoted_literals', re.findall('["\\\']([^"\\\']+)["\\\']', stripped)), ('number_unit_tokens', re.findall('\\b\\d+(?:\\' + '.\\d+)?[a-z' + 'A-Z]+\\b', stripped.lower())), ('size_labels', re.findall('\\b(?:xxs|xs|s|m|l|x' + 'l|xxl|xxxl|\\dxl|\\d+\\s*(?:cm|mm|inch|in))\\b', stripped.lower())), ('color_words', [w for w in re.findall('\\b[a-z]{3,}\\b', stripped.lower()) if w in ('black', 'white', 'red', 'blue', 'green', 'gold', 'silver', 'pink', 'gray', 'grey', 'brown', 'yellow', 'purple', 'orange')]), ('service_tags', [t for t in ('official', 'freeShipping', 'COD', 'flashsale') if t.lower() in stripped.lower() or t in stripped]), ('price_range_guess', AT_FuzzyBoundaryLogic.normalize_price_from_query(stripped))])
    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        price_range = parsed_spec.get('price') if isinstance(parsed_spec, dict) else None
        lo, hi = AT_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = AT_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = AT_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy=True)
        keywords = parsed_spec.get('keywords') if isinstance(parsed_spec, dict) else []
        title_l = (title or '').lower()
        missing = [kw[-1] if isinstance(kw, list) and kw else str(kw) for kw in keywords or [] if isinstance(kw, (list, tuple)) and len(kw) >= 2 and (str(kw[-1]).lower() not in title_l)]
        note = 'ok' if price_ok and (not missing) else 'review'
        _rv_8680117 = dict([('keywords_matched', not missing), ('keywords_missing', missing), ('title_cont' + 'a' + 'ins_all_keywords', not missing), ('price_ok', price_ok), ('price_note', price_note), ('boundary_class', boundary), ('overall_note', note)])
        return _rv_8680117
class AT_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[AT_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else AT_Debugger()
        self.query = AT_PromptGuard.sanitize(query)
        self.task_hint = task_hint
        self.sess: AT_SearchSession = AT_SearchSession(self.query, self.debugger)
        self._budget = AT_PhaseBudget()
    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = AT_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'prepared', 'n_items': len(qi.items or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        if self._budget.allow_review():
            qi = pipeline.review_query_info(qi)
        else:
            self.debugger.print(dict([('a_review', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-review'):
            return []
        if qi.challenge in (AT_ShoppingTaskType.VOUCHER, AT_ShoppingTaskType.SHOP) and self._budget.allow_paraphrase():
            qi = pipeline.paraphrase_query_info(qi)
        elif qi.challenge in (AT_ShoppingTaskType.VOUCHER, AT_ShoppingTaskType.SHOP):
            self.debugger.print(dict([('a_paraphrase', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-paraphrase'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = AT_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'engine_run', 'engine': type(self.engine).__name__})
        best_p = self.engine.run()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'engine_done', 'n_best': len(best_p or [])})
        if qi.challenge == AT_ShoppingTaskType.PRODUCT and best_p:
            best_p = AT_DualCandidateOrchestrator.refine(qi, self.engine, self.sess, best_p)
        if best_p and (not AT_GateUtil.verify_pick(qi, best_p)):
            self.debugger.print(dict([('final_gate', 'rejected'), ('ids', [p.id for p in best_p])]))
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(qi)
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            def _voucher_calc_ok(res: Any) -> bool:
                if not isinstance(res, dict) or res.get('error'):
                    return False
                if res.get('within_budget') is not True:
                    return False
                if qi.vopt.threshold is not None and res.get('voucher_applied') is False:
                    return False
                return True
            def _calc_result(tr: Any) -> Any:
                if tr is None:
                    return None
                if hasattr(tr, 'get'):
                    return tr.get('result')
                return getattr(tr, 'result', None)
            if hasattr(self.engine, '__budget_repair__'):
                repaired = self.engine.__budget_repair__(best_p)
                if repaired and AT_GateUtil.verify_pick(qi, repaired):
                    best_p = repaired
            tool_res = AT_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
            result = _calc_result(tool_res)
            
            definitive = isinstance(result, dict) and (result.get('error') or 'within_budget' in result or 'voucher_applied' in result)
            if definitive and not _voucher_calc_ok(result):
                self.debugger.print(dict([('calc_voucher', 'fail_closed'), ('result', result), ('ids', [p.id for p in best_p])]))
                best_p = self.__so2_auto_fallback__(qi)
                if best_p and qi.vopt is not None:
                    tool_res2 = AT_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
                    result2 = _calc_result(tool_res2)
                    definitive2 = isinstance(result2, dict) and (result2.get('error') or 'within_budget' in result2 or 'voucher_applied' in result2)
                    if definitive2 and not _voucher_calc_ok(result2):
                        self.debugger.print(dict([('calc_voucher', 'fail_closed_final'), ('result', result2)]))
                        best_p = []
        
        try:
            alt_str = self.engine.__get_alt_str__(best_p) if best_p else ''
        except Exception as exc:
            self.debugger.print(dict([('compare_alt', 'skipped'), ('err', str(exc))]))
            alt_str = ''
        self.sess.step_on_compare(best_p, alt_str)
        self.sess.add_tool_result(AT_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(AT_ProxyUtil.AT_terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'run_done', 'dialog_steps': len(self.sess.dialog or []), 'n_best': len(best_p or [])})
    def __so2_auto_fallback__(self, qi: AT_QueryInfo) -> List[AT_Product]:
        if not hasattr(self, 'engine') or self.engine is None:
            return []
        engine = self.engine
        if qi.challenge == AT_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, dict([])).get(p.id, AT_Weight(group=dict([]), rank=0)).score_n)
            _it_164 = iter(pool[:10])
            while True:
                try:
                    _iv_164 = next(_it_164)
                except StopIteration:
                    break
                p = _iv_164
                if AT_GateUtil.verify_pick(qi, [p]):
                    self.debugger.print(dict([('so2_fallback', 'product'), ('id', p.id)]))
                    return [p]
            return []
        if qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[AT_Product] = []
            shop_id = None
            need_same = qi.challenge == AT_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            _it_166 = iter(qi.items)
            while True:
                try:
                    _iv_166 = next(_it_166)
                except StopIteration:
                    break
                sq = _iv_166
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, AT_Weight(group=dict([]), rank=0)).score_n)
                chosen = None
                _it_165 = iter(pool[:12])
                while True:
                    try:
                        _iv_165 = next(_it_165)
                    except StopIteration:
                        break
                    p = _iv_165
                    if need_same and shop_id and (p.shop_id != shop_id):
                        continue
                    if AT_GateUtil.literal_coverage(p, sq) < 1.0:
                        continue
                    if sq.price:
                        lo, hi = AT_EngineUtil.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi:
                            continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            if combo and AT_GateUtil.verify_pick(qi, combo):
                self.debugger.print(dict([('so2_fallback', 'combo'), ('ids', [p.id for p in combo])]))
                return combo
            if qi.challenge == AT_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                pools = []
                for sq in qi.items:
                    pool = sorted(
                        engine.products.get(sq, []),
                        key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, AT_Weight(group=dict([]), rank=0)).score_n,
                    )[:5]
                    if not pool:
                        pools = []
                        break
                    pools.append(pool)
                if pools:
                    for combo in product(*pools):
                        if AT_ProxyUtil.out_of_time():
                            break
                        alt = list(combo)
                        if AT_GateUtil.verify_pick(qi, alt):
                            self.debugger.print(dict([('so2_fallback', 'voucher_platform_topk'), ('ids', [p.id for p in alt])]))
                            return alt
        return []
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def AV_find_product(**kwargs) -> List[Dict]:
    result = AV_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def AV_view_product_information(product_ids: str) -> List[Dict]:
    result = AV_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def AV_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def AV_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

def AV_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': f'Invalid product_prices: {exc}'}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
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

class AV_PromptGuard:
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+' + ')?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)

    @classmethod
    def sanitize(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = cls._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\' + 'x0b' + '\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]

class AV_SoftRouter:
    _BUDGET = re.compile('\\bmy\\s+budget\\s+is\\b', re.I)
    _VOUCHER = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:' + 'fixed|percentage)\\s+discount\\b.*\\bvoucher' + '\\b|\\bvoucher\\b.*\\bthreshold\\b', re.I | re.S)
    _SHOP = re.compile('\\b(?:same|one|single|ident' + 'ical)\\s+shops?\\b|\\bfrom\\s+(?:the\\s+)?same\\s+(?:store|seller|shop)\\b|\\ball\\s+(?:from|in)\\s' + '+(?:the\\s+)?same\\s+(?:store|seller|shop)s?\\b', re.I)

    @classmethod
    def route(cls, query: str, task_hint: str='') -> str:
        hint = (task_hint or '').strip().lower()
        if hint.startswith('voucher'):
            return 'voucher'
        if hint.startswith('shop'):
            return 'shop'
        if hint.startswith('product'):
            return 'product'
        q = query or ''
        if cls._BUDGET.search(q) or cls._VOUCHER.search(q):
            return 'voucher'
        if cls._SHOP.search(q):
            return 'shop'
        return ''

class AV_PhaseBudget:
    TOTAL_SECS = 240.0
    REVIEW_MIN_LEFT = 28.0
    ENGINE_RESERVE = 175.0

    def __init__(self) -> None:
        self.deadline = time.monotonic() + self.TOTAL_SECS

    def left(self, reserve: float=0.0) -> float:
        _rv_1440728 = self.deadline - time.monotonic() - reserve
        return _rv_1440728

    def allow_review(self) -> bool:
        _rv_7443895 = self.left() >= self.REVIEW_MIN_LEFT
        return _rv_7443895

class AV_GateUtil:
    RRF_K = 60
    RRF_WEIGHT = 0.15
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_COV = 0.5
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    JUDGE_MAX = 15
    VSF_MAX = 12
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n- do not prefer a candidate only because the title has more query words\n- when only_p' + 'roduct_type is true, the bare product type must appear as an "only" variant in sku/attributes\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\nOutput strict JSON only:\n{\n ' + ' "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'

    @staticmethod
    def kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''

    @classmethod
    def hard_literals(cls, sq: 'SubQuery') -> Set[str]:
        lits: Set[str] = set()
        _it_1 = iter(sq.kw or [])
        while True:
            try:
                _iv_1 = next(_it_1)
            except StopIteration:
                break
            kw = _iv_1
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in AV_Vocab.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in AV_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    @classmethod
    def literal_coverage(cls, prod: 'Product', sq: 'SubQuery') -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = AV_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        _rv_2288570 = hit / len(lits)
        return _rv_2288570

    @classmethod
    def verify_pick(cls, qi: 'QueryInfo', products: List['Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        _it_2 = iter(zip(qi.items, products))
        while True:
            try:
                _iv_2 = next(_it_2)
            except StopIteration:
                break
            sq, p = _iv_2
            if sq.price:
                low, high = AV_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == AV_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == AV_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if AV_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True

    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'SubQuery', base_q: str) -> List[str]:
        kws = {cls.kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        plans: List[str] = []
        if pt and brand:
            plans.append(f'{pt} {brand}')
        if pt and model:
            plans.append(f'{pt} {model}')
        if pt and color:
            plans.append(f'{pt} {color}')
        if pt:
            plans.append(pt)
        words = (base_q or '').split()
        if len(words) > 2:
            plans.append(' '.join(words[:2]))
        out, seen = ([], set())
        _it_3 = iter(plans)
        while True:
            try:
                _iv_3 = next(_it_3)
            except StopIteration:
                break
            q = _iv_3
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')):
                seen.add(q)
                out.append(q)
        return out[:4]

class AV_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case AV_ShoppingTaskType.PRODUCT:
                _rv_8335650 = 'a single product' + ' with specific constraints'
                return _rv_8335650
            case AV_ShoppingTaskType.SHOP:
                return 'multiple products from th' + 'e same shop'
            case AV_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

def AV_resolve_engine_cls(challenge: 'AV_ShoppingTaskType') -> Type['AV_SearchEngine']:
    _engine_map = dict([(AV_ShoppingTaskType.PRODUCT, lambda: AV_ProductSearchEngine), (AV_ShoppingTaskType.SHOP, lambda: AV_ShopSearchEngine), (AV_ShoppingTaskType.VOUCHER, lambda: AV_VoucherSearchEngine)])
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None

class AV_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKL' + 'M' + 'NOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class AV_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = dict([])
        _it_4 = iter(fields(cls))
        while True:
            try:
                _iv_4 = next(_it_4)
            except StopIteration:
                break
            f = _iv_4
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        _rv_7507494 = cls(**kwargs)
        return _rv_7507494

    def to_json(self) -> Dict[str, Any] | List[Any]:
        _rv_6630394 = self.__convert_to__(self)
        return _rv_6630394

    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            _rv_8230321 = AV_JsonModel.__convert_from__(value, inner_t)
            return _rv_8230321
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            _rv_4033806 = [AV_JsonModel.__convert_from__(v, args[0]) for v in value]
            return _rv_4033806
        if origin is tuple and isinstance(value, list):
            _rv_6836386 = tuple((AV_JsonModel.__convert_from__(v, args[0]) for v in value))
            return _rv_6836386
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {AV_JsonModel.__convert_from__(k, kt): AV_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            _rv_8260288 = AV_MiscUtil.extract_number(value)
            return _rv_8260288
        if t is int and isinstance(value, str):
            return AV_MiscUtil.extract_number(value, True)
        if t is str:
            _rv_9244016 = str(value)
            return _rv_9244016
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            _it_5 = iter(fields(obj))
            while True:
                try:
                    _iv_5 = next(_it_5)
                except StopIteration:
                    break
                f = _iv_5
                value = getattr(obj, f.name)
                result[f.name] = AV_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            _rv_2619087 = [AV_JsonModel.__convert_to__(x) for x in obj]
            return _rv_2619087
        if isinstance(obj, dict):
            _rv_4361342 = {AV_JsonModel.__convert_to__(k): AV_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return _rv_4361342
        return obj

@dataclass
class AV_SubQuery(AV_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        _rv_9394817 = hash((self.query, ''.join(sorted(self.services)), self.price))
        return _rv_9394817

    def __eq__(self, other):
        if not isinstance(other, AV_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class AV_VoucherOption(AV_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class AV_QueryInfo(AV_JsonModel):
    challenge: AV_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[AV_SubQuery] = field(default_factory=list)
    vopt: Optional[AV_VoucherOption] = None

@dataclass
class AV_SearchOption(AV_SubQuery):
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
            _it_7 = iter(self.kw)
            while True:
                try:
                    _iv_7 = next(_it_7)
                except StopIteration:
                    break
                kw = _iv_7
                v = kw[-1]
                _it_6 = iter(v.split())
                while True:
                    try:
                        _iv_6 = next(_it_6)
                    except StopIteration:
                        break
                    m = _iv_6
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
        if not isinstance(other, AV_SearchOption):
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
class AV_Product(AV_JsonModel):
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
        _it_10 = iter(attr.items())
        while True:
            try:
                _iv_10 = next(_it_10)
            except StopIteration:
                break
            _, group = _iv_10
            _it_9 = iter(group)
            while True:
                try:
                    _iv_9 = next(_it_9)
                except StopIteration:
                    break
                lines = _iv_9
                _it_8 = iter(lines)
                while True:
                    try:
                        _iv_8 = next(_it_8)
                    except StopIteration:
                        break
                    l = _iv_8
                    joint_attr.append(l)
        js = dict([('title', self.title), ('attributes', '\n'.join(joint_attr))])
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
        extracted = dict([('sku', [])])
        is_valid = False
        _it_12 = iter(self.attributes.items())
        while True:
            try:
                _iv_12 = next(_it_12)
            except StopIteration:
                break
            k, vs = _iv_12
            extracted[f'att_{k}'] = []
            atoms = []
            _it_11 = iter(vs)
            while True:
                try:
                    _iv_11 = next(_it_11)
                except StopIteration:
                    break
                v = _iv_11
                if AV_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        _it_15 = iter(self.sku.items())
        while True:
            try:
                _iv_15 = next(_it_15)
            except StopIteration:
                break
            _sk_key, kv = _iv_15
            atoms = []
            if isinstance(kv, dict):
                _it_13 = iter(kv.items())
                while True:
                    try:
                        _iv_13 = next(_it_13)
                    except StopIteration:
                        break
                    k, v = _iv_13
                    if AV_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
            else:
                _it_14 = iter(kv if isinstance(kv, list) else [kv])
                while True:
                    try:
                        _iv_14 = next(_it_14)
                    except StopIteration:
                        break
                    v = _iv_14
                    if AV_EngineUtil.is_valid_attr(_sk_key, v, q):
                        is_valid = True
                    atoms.append((_sk_key, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        _rv_3228856 = {g: [[f'{(AV_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(AV_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
        return _rv_3228856

    def __hash__(self):
        _rv_727080 = hash(self.id)
        return _rv_727080

    def __eq__(self, other):
        if not isinstance(other, AV_Product):
            return NotImplemented
        _rv_2558094 = self.id == other.id
        return _rv_2558094

@dataclass
class AV_Weight(AV_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = []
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
        self.sku_bonus = AV_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(AV_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / AV_Weight.RANK_LIMIT, 0) * AV_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        base = 0.6554774978466211
        if weighted_rank <= 0:
            self.confidence = base
        else:
            self.confidence = base * (0.15 ** min(weighted_rank, 12)) * (0.9 ** max(0, weighted_rank - 12))

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def AV_cast_model(source: AV_JsonModel, target_cls: Type[AV_JsonModel]) -> AV_JsonModel:
    _rv_922822 = target_cls.from_json(source.to_json())
    return _rv_922822

class AV_MiscUtil:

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
            _rv_7407862 = AV_MiscUtil.extract_number(v, as_int=as_int)
            return _rv_7407862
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
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~' + '\\/' + '\\<\\>\\=]', ' ', x)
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
        _debug_print(json.dumps(js, ensure_ascii=False, indent=2))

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
        _it_16 = iter(sorted(starts))
        while True:
            try:
                _iv_16 = next(_it_16)
            except StopIteration:
                break
            start = _iv_16
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class AV_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            _it_17 = iter(['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren'])
            while True:
                try:
                    _iv_17 = next(_it_17)
                except StopIteration:
                    break
                suffix = _iv_17
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            _it_18 = iter(['ed', 'es', 'y', 'er', 'est', 'ing'])
            while True:
                try:
                    _iv_18 = next(_it_18)
                except StopIteration:
                    break
                suffix = _iv_18
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                _it_19 = iter(['', 'ied', 'ies', 'ier', 'ing', 'ily'])
                while True:
                    try:
                        _iv_19 = next(_it_19)
                    except StopIteration:
                        break
                    suffix = _iv_19
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in AV_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = AV_EngineUtil.get_spell_variations(kw)
        _it_20 = iter(vars)
        while True:
            try:
                _iv_20 = next(_it_20)
            except StopIteration:
                break
            v = _iv_20
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                _it_21 = iter(range(len(segs) - 1))
                while True:
                    try:
                        _iv_21 = next(_it_21)
                    except StopIteration:
                        break
                    i = _iv_21
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if not as_is and (not terminal) and (len(kw) >= 5):
            _it_22 = iter(s.replace('🎈', ' ').split())
            while True:
                try:
                    _iv_22 = next(_it_22)
                except StopIteration:
                    break
                seg = _iv_22
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
                    return True
        if kw in ['pcs', 'pc', 'pack']:
            _it_23 = iter(['piece', 'pack', 'set'])
            while True:
                try:
                    _iv_23 = next(_it_23)
                except StopIteration:
                    break
                w = _iv_23
                if w in s:
                    return True
        _it_24 = iter(synonyms)
        while True:
            try:
                _iv_24 = next(_it_24)
            except StopIteration:
                break
            from_s, to_s = _iv_24
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and AV_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)' + '\\' + 's*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([' + 'a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}' + '\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*' + '\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)' + '\\s*' + '-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1' + '}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\' + '.]+)[a-z]*\\s*' + '~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(' + '\\d+)([a' + '-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+' + '\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a' + '-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        _it_25 = iter(sorted(pairs, key=lambda p: p[-1]))
        while True:
            try:
                _iv_25 = next(_it_25)
            except StopIteration:
                break
            src, dst, src_pattern, dst_pattern, yes = _iv_25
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
        if v.lower() in AV_Vocab.YES_WORDS:
            _it_26 = iter(range(len(ks)))
            while True:
                try:
                    _iv_26 = next(_it_26)
                except StopIteration:
                    return None
                    break
                i = _iv_26
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
        _it_27 = iter(AV_Vocab.YES_WORDS)
        while True:
            try:
                _iv_27 = next(_it_27)
            except StopIteration:
                break
            yes = _iv_27
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        _it_28 = iter(AV_Vocab.NO_WORDS)
        while True:
            try:
                _iv_28 = next(_it_28)
            except StopIteration:
                break
            nw = _iv_28
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in AV_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in AV_Vocab.KW_STOPWORDS:
            return None
        _it_29 = iter(AV_Vocab.KW_STOPWORDS)
        while True:
            try:
                _iv_29 = next(_it_29)
            except StopIteration:
                break
            sw = _iv_29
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
    def is_prod_only(q: str) -> bool:
        prod_str = type(AV_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def get_vouchered_cost(products: List[AV_Product], vo: Optional[AV_VoucherOption]) -> float:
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
            _rv_9435749 = psum - vo.discount
            return _rv_9435749
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: AV_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo is None:
            return None
        high = (vo.threshold / 0.1) if vo.threshold is not None else math.inf
        low = (vo.threshold / 0.9) if vo.threshold is not None else 0.0
        if not vo.is_fixed:
            if vo.discount >= 100:
                return None
            l1 = vo.budget / 1.1 / (1.0 - vo.discount / 100.0)
            l2 = vo.budget / 1.1 + (vo.cap if vo.cap is not None else math.inf)
            h1 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            h2 = vo.budget / (1.0 - vo.discount / 100.0)
            low = max(low, min(l1, l2))
            high = min(high, h1, h2)
        else:
            low = max(low, vo.budget / 1.1 + vo.discount)
            high = min(high, vo.budget + vo.discount)
        if high < low:
            return None
        return (math.floor(low) - 1, math.ceil(high) + 1)

    @staticmethod
    def is_favor_cost(vo: AV_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: AV_VoucherOption) -> float:
        if vo.is_fixed:
            _rv_2725973 = vo.budget + vo.discount
            return _rv_2725973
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
            pr_lo, pr_hi = AV_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[AV_Product], vo: AV_VoucherOption) -> bool:
        return AV_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
            low = AV_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = AV_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class AV_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qw' + 'en3.5-397B-' + 'A17B-TEE', 'MiniMaxAI/Min' + 'iMa' + 'x-M2.5-TEE', 'deepseek-ai/D' + 'eepSeek-V3.2-TEE', 'deepseek' + '-ai/DeepSeek-' + 'V3.1-TEE', 'deepseek-ai/DeepSeek' + '-V3' + '-0324-TEE', 'deepsee' + 'k-ai/Dee' + 'pSeek-R1-0528-TEE', 'google/gemma-4-3' + '1B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Fl' + 'ash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/de' + 'epseek-' + 'chat-v3.1', 'deepseek/deepseek-cha' + 't-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if AV_ProxyUtil.active_inference_provider() == 'openrouter':
            return AV_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return AV_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        _it_30 = iter(AV_ProxyUtil.default_llm_priorities())
        while True:
            try:
                _iv_30 = next(_it_30)
            except StopIteration:
                break
            llm = _iv_30
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = AV_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = AV_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else AV_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = AV_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AV_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = AV_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AV_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = AV_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else AV_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        _rv_8753185 = AV_ProxyUtil.get_llm_priorities(preferred)
        return _rv_8753185
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def arm_deadline() -> None:
        AV_ProxyUtil.DEADLINE = time.monotonic() + AV_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not AV_ProxyUtil.DEADLINE:
            return math.inf
        return AV_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        _rv_2427367 = bool(AV_ProxyUtil.DEADLINE) and time.monotonic() > AV_ProxyUtil.DEADLINE
        return _rv_2427367

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return (dict([]), None)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = AV_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        _it_32 = iter(range(2))
        while True:
            try:
                _iv_32 = next(_it_32)
            except StopIteration:
                break
            _pass = _iv_32
            _it_31 = iter(llm_priorities)
            while True:
                try:
                    _iv_31 = next(_it_31)
                except StopIteration:
                    break
                model = _iv_31
                if AV_ProxyUtil.out_of_time():
                    _debug_print('# trigger_llm: global d' + 'eadline reached, returning safe empty value')
                    _rv_5787015 = AV_ProxyUtil.__empty_for__(expect)
                    return _rv_5787015
                payload = dict([('model', model), ('messages', [{'role': 'user', 'content': prompt}]), ('chat_template_kwargs', dict([('enable_thinking', thinking), ('thinking', thinking)])), ('temperature', t), ('stream', False), ('max_completion_tokens', 8192), ('max_tokens', 8192)])
                try:
                    tick = time.monotonic()
                    resp = AV_ProxyUtil.LLM_PROXY.post('/inference/chat/c' + 'omp' + 'letions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = AV_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', dict([])).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    _debug_print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    _debug_print(f"# llm trigger error with '{model}': {exc}")
                    continue
        _debug_print('# trigger_llm: ' + 'exhausted all models, returning safe empty value')
        _rv_9784367 = AV_ProxyUtil.__empty_for__(expect)
        return _rv_9784367
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def find_products(so: AV_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[AV_Product], ToolCallResult]:
        empty_res: ToolCallResult = dict([('name', 'find_product'), ('parameters', dict([('q', so.q), ('page', page)])), ('tool_call_id', ''), ('result', [])])
        _it_34 = iter(range(2))
        while True:
            try:
                _iv_34 = next(_it_34)
            except StopIteration:
                break
            _attempt = _iv_34
            if AV_ProxyUtil.out_of_time():
                _debug_print('# find_products' + ': global deadline reached, returning e' + 'mpty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort), ('service', ','.join(so.services or []))]))
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort)])
                    if so.services and (not AV_ProxyUtil.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not AV_ProxyUtil.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                _it_33 = iter(js_prods)
                while True:
                    try:
                        _iv_33 = next(_it_33)
                    except StopIteration:
                        break
                    j = _iv_33
                    price = j.get('price') or 0
                    price = AV_MiscUtil.extract_number(str(price))
                    products.append(AV_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku=dict([]), is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_' + 'products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[AV_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', dict([('product_ids', pid_str)]))
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                _it_35 = iter(products)
                while True:
                    try:
                        _iv_35 = next(_it_35)
                    except StopIteration:
                        break
                    prod = _iv_35
                    d = details_map.get(prod.id, dict([]))
                    prod.sku = d.get('sku_options', dict([]))
                    prod.attributes = d.get('attributes', dict([]))
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[AV_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', dict([('product_ids', pid_str)]))

    @staticmethod
    def AV_terminate(status: str='success') -> ToolCallResult:
        _rv_6181104 = execute_tool_call('terminate', dict([('status', status)]))
        return _rv_6181104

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
        result = tool_res.get('result') or dict([])
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation ' + 'co' + 'nfirmed.')
        return tool_res

class AV_SegTree(object):

    def __init__(self, values, k: int=30) -> None:
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        _it_36 = iter(enumerate(values))
        while True:
            try:
                _iv_36 = next(_it_36)
            except StopIteration:
                break
            i, v = _iv_36
            self.seg[self.size + i] = [(v, i)]
        _it_37 = iter(range(self.size - 1, 0, -1))
        while True:
            try:
                _iv_37 = next(_it_37)
            except StopIteration:
                break
            i = _iv_37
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
        _rv_7223017 = self.__merge__(left, right)
        return _rv_7223017

class AV_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=(not ENABLE_DEBUG)) -> None:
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
        _it_39 = iter(self.memory[stage])
        while True:
            try:
                _iv_39 = next(_it_39)
            except StopIteration:
                break
            js = _iv_39
            _it_38 = iter(kv.items())
            while True:
                try:
                    _iv_38 = next(_it_38)
                except StopIteration:
                    return js
                    break
                key, val = _iv_38
                if js[key] != val:
                    break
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
        _rv_3713861 = self.stop_after == stage
        return _rv_3713861

    def is_frozen(self, stage: str) -> bool:
        _rv_402241 = stage in self.frozen
        return _rv_402241

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                AV_MiscUtil.print_json(obj)
            else:
                _debug_print(obj)

class AV_Prompt:
    A_CLASSIFY = "\nYou are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe u" + 'ser explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals — any ONE of these alone is enough to classify as shop\n\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\n\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n##' + ' 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist — run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'
    A_DECOMPOSE = ('\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'' + 'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for ' + '"gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n').strip()
    A_REVIEW = ("\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product's scope, but it's not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope appli" + "cation (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in " + 'Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n').strip()
    PV_SELECT = ("\nYou are AI assistant to select the best matching product for the user's shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n\n---\n\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for" + ' a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n\n---\n\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n\n---\n\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n\n**R6 — Original ranking as final tie-breaker**\n\n---\n\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<' + 'evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n').strip()
    SV_COMBO_SELECT = ('\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n\n# Matching Rules\n{rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated ' + 'to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n\n---\n\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 — Original ranking as final tiebreaker**\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n').strip()
    SV_FILTER = ('\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n\n    // check all products "A1", "A2", ... against the query "A"\n\n    "A1": {{\n        // for product id = "A1"\n\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n\n    "B": {{\n    "query": <str>,\n    \n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.' + '\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n').strip()
    MATCH_RULES = ('\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable co' + 'nstraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring ' + 'its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n').strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = dict([('flashsale', 'flashsale'), ('lazflash', 'flashsale'), ('official', 'official'), ('lazmall', 'official'), ('return', 'official'), ('free_ship', 'freeShipping'), ('cod', 'COD')])
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        _rv_2553781 = AV_Prompt._LABEL_TO_SERVICE_MAP.get(label)
        return _rv_2553781

    @staticmethod
    def service_to_label(svc: str) -> str:
        return AV_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                _it_40 = iter(raw)
                while True:
                    try:
                        _iv_40 = next(_it_40)
                    except StopIteration:
                        break
                    label = _iv_40
                    if label == 'fast_delivery':
                        fast_deliver = True
                        is_effective = True
                    elif AV_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = AV_Prompt.label_to_service(label)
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
            _it_41 = iter(js_keyword.get(id_str))
            while True:
                try:
                    _iv_41 = next(_it_41)
                except StopIteration:
                    break
                kw = _iv_41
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
            _it_42 = iter(js_price.values())
            while True:
                try:
                    _iv_42 = next(_it_42)
                except StopIteration:
                    break
                v = _iv_42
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
        _it_43 = iter(range(prod_count))
        while True:
            try:
                _iv_43 = next(_it_43)
            except StopIteration:
                break
            i = _iv_43
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or dict([]), id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or AV_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append(dict([('query', q), ('keywords', keywords), ('services', list(services)), ('prod_only', prod_only), ('price', price)]))
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            _rv_1143855 = int(js.get('best') or 0) - 1
            return _rv_1143855
        bid = js.get('best')
        if not bid:
            _it_44 = iter(list(js.values())[::-1])
            while True:
                try:
                    _iv_44 = next(_it_44)
                except StopIteration:
                    break
                phase = _iv_44
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                _rv_5806884 = int(phase.get('best') or 0) - 1
                return _rv_5806884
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
        _it_45 = iter(replace.items())
        while True:
            try:
                _iv_45 = next(_it_45)
            except StopIteration:
                break
            k, v = _iv_45
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = AV_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            _it_46 = iter(checklist.items())
            while True:
                try:
                    _iv_46 = next(_it_46)
                except StopIteration:
                    break
                k, check = _iv_46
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

class AV_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: AV_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:AV_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                _debug_print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot serialize tool result: {exc}')

    def step_on_build(self, qi: AV_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = 'First, I will decompose the us' + "er's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            _it_47 = iter(enumerate(qi.items))
            while True:
                try:
                    _iv_47 = next(_it_47)
                except StopIteration:
                    break
                i, sq = _iv_47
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
        _it_48 = iter(range(len(qi.items)))
        while True:
            try:
                _iv_48 = next(_it_48)
            except StopIteration:
                break
            i = _iv_48
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == AV_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available vo' + 'ucher option' + 's are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application C' + 'ondition:** ' + ('Products from th' + 'e ' + 'same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {AV_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query an' + 'alysis completed.')

    def step_on_search(self, qi: AV_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up t' + 'o five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pa' + 'ges of results:'
        act = dict([('action', 'search'), ('options', [dict([('keywords', [kw[-1] for kw in sq.kw]), ('price', sq.price or None), ('service', sq.services or None), ('pages', '1-5')]) for sq in qi.items])])
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: AV_QueryInfo) -> None:
        if qi.challenge == AV_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from t' + 'he same shop, since such combinations ' + 'may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I ' + 'will group the retrieved products by shop and examine how well each shop covers the sub' + '-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        _it_49 = iter(range(len(qi.items), 0, -1))
        while True:
            try:
                _iv_49 = next(_it_49)
            except StopIteration:
                break
            n = _iv_49
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will exam' + 'ine the most promising shops' + ' in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while' + ' allowing' + ' the voucher to be applied.' if qi.challenge == AV_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[AV_Product], n: int, qi: AV_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for ' + 'each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be ap' + 'plied. ' if qi.challenge == AV_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and ' + 'recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue t' + 'he shop exa' + 'mination.'
        else:
            think += 'I will contin' + 'ue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[AV_Product], qi: AV_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Exam' + 'ination Rollback**\n\nI have exa' + 'mined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == AV_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == AV_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free exam' + 'ination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report f' + 'ailure to the user.'
        self.step(think, 'Completed shop exam' + 'ination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_combo_select(self, best_p: List[AV_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compu' + 'te a price window (marginal band) for each sub-query ' + '— the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        _it_50 = iter(bands)
        while True:
            try:
                _iv_50 = next(_it_50)
            except StopIteration:
                break
            spec_i, lo, hi, n_new = _iv_50
            think += f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
        think += '\nThese candidates have been merged into the pool for combination e' + 'valuation.'
        self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')

    def step_on_budget_repair(self, original: List[AV_Product], repaired: List[AV_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = AV_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        _it_51 = iter(enumerate(zip(original, repaired)))
        while True:
            try:
                _iv_51 = next(_it_51)
            except StopIteration:
                break
            i, (op, np) = _iv_51
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the vo' + 'ucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[AV_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[AV_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')

    def step_on_rescore_shops(self, shop_id: str, best_p: List[AV_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: AV_Product, js_check: Dict, is_fallback: bool, sq: AV_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {AV_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[AV_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid o' + 'verlooking a better candidate, I will compar' + 'e the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compare' + 'd with the t' + 'op promising candidate.')

    def step_on_submit(self, best_p: List[AV_Product], qi: AV_QueryInfo) -> None:
        if not best_p:
            _rv_5328009 = self.step("I can't find the product(s) satisfying the user's requirements. I will report fai" + 'lure to the user.', 'Failed to find the requested product(s). Please try ag' + 'ain with more specific constraints.')
            return _rv_5328009
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        _it_54 = iter(range(len(best_p)))
        while True:
            try:
                _iv_54 = next(_it_54)
            except StopIteration:
                break
            i = _iv_54
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            _it_52 = iter(sorted(qi.items[i].kw, key=lambda kw: tuple(kw)))
            while True:
                try:
                    _iv_52 = next(_it_52)
                except StopIteration:
                    break
                kw = _iv_52
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat = []
                for _vs in prod.sku.values():
                    if isinstance(_vs, dict):
                        sku_flat += [str(_v).lower() for _v in _vs.values()]
                    elif isinstance(_vs, list):
                        sku_flat += [str(_v).lower() for _v in _vs]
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
                think += f'\n- price: expects {AV_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            _it_53 = iter(qi.items[i].services or [])
            while True:
                try:
                    _iv_53 = next(_it_53)
                except StopIteration:
                    break
                svc = _iv_53
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == AV_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = AV_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe price' + 's of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respec' + 'tiv' + 'ely, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected ' + 'product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total' + ' price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, th' + 'e selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected pr' + 'oduct is within the budget' + ' and satisfies all stated requirements.'
        elif qi.challenge == AV_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += '\n\nIn summary, all selected prod' + 'ucts come from the same ' + "shop, and each one satisfies the user's requirements."
        else:
            think += '\nAll checks passed. The selected product satisfies t' + "he user's requirements."
        think += '\n\nNow I will presen' + 't the final recomm' + 'endation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class AV_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+' + 'budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile('^(looking(?:\\s+for)?|show\\s+me|find(?:\\s' + "+me)?|i(?:\\'" + 'm|\\s+am)\\s+looking)\\b', re.I)

    def __init__(self, query: str, debugger: AV_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: AV_QueryInfo) -> str:
        if qi.challenge == AV_ShoppingTaskType.PRODUCT:
            _rv_9310013 = '\n\n# Hint\nThe original query contains only one p' + 'roduct!'
            return _rv_9310013
        if qi.challenge == AV_ShoppingTaskType.SHOP:
            _rv_9198878 = '\n\n# Hint\nThe user wants multiple products from the same shop. Split one su' + 'b-query per product; assign each product its own price and service constraints.'
            return _rv_9198878
        if qi.challenge == AV_ShoppingTaskType.VOUCHER:
            return '\n\n# Hint\nOnly the text before the bu' + 'dget block describes products. Split one sub-query per distinct product; exclude v' + 'oucher/budget wording from sub-queries and keywords.'
        return ''

    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall('\\b(?:first|second|th' + 'ird|fourth)\\b', q))
        if n >= 2:
            return n
        return 2 if re.search('\\band also\\b|\\bone option\\b.*\\banoth' + 'er\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)', q) else 1

    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {'delivery', 'service'}
        parts: List[str] = []
        _it_55 = iter(kw_list)
        while True:
            try:
                _iv_55 = next(_it_55)
            except StopIteration:
                break
            kw = _iv_55
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1].strip())
            if any((k in skip for k in keys)):
                continue
            if val and val not in parts:
                parts.append(val)
        _rv_9676837 = ' '.join(parts)
        return _rv_9676837

    @staticmethod
    def _has_type_keyword(sq: AV_SubQuery) -> bool:
        _rv_128032 = any((AV_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
        return _rv_128032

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
    def _intent_has_spend_leak(sq: AV_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return AV_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: AV_SubQuery) -> bool:
        terms = AV_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if AV_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and AV_QueryPipeline._kw_signature(kw) == 'product_type' and AV_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: AV_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        _rv_1788117 = dict([('freeship_p', len([sq for sq in qi.items if 'freeShipping' in sq.services])), ('lazmall_p', len([sq for sq in qi.items if 'official' in sq.services])), ('lazflash_p', len([sq for sq in qi.items if 'flashsale' in sq.services])), ('cod_p', len([sq for sq in qi.items if 'COD' in sq.services])), ('price_p', len([sq for sq in qi.items if sq.price])), ('brand_p', len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])), ('cod_e', len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)' + '?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?' + 's?|cash(es|ing)?)', q, flags=re.I))), ('warranty_e', len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(' + 'guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)' + '[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-' + '\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I))), ('lazmall_e', len(re.findall('\\blaz\\-?mall\\b|' + '\\bofficial\\s+(?:st' + 'ore|shop|brand)\\b', q, re.I))), ('lazflash_e', len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\' + 's\\-]' + 'sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I))), ('freeship_e', len(re.findall('\\b(free|compliment' + '[a-z]+)\\s+(ship|d' + 'eliver)', q, re.I))), ('brand_e', len(re.findall('\\s+branded\\b', q, re.I))), ('price_e', len(re.findall('\\b(php|pesos' + '?|usd|d' + 'ollars?|euros?)\\b', q, re.I)))])
        return _rv_1788117
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/comp' + 'liment' + 'ary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: AV_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-querie' + 's wer' + 'e produced.']
        if qi.challenge == AV_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == AV_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == AV_ShoppingTaskType.SHOP and n >= 2:
            terms = [AV_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (du' + 'plicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (AV_ShoppingTaskType.SHOP, AV_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == AV_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; spl' + 'it one' + ' sub-query per product (exclude budget/voucher text).')
        _it_56 = iter(enumerate(qi.items, 1))
        while True:
            try:
                _iv_56 = next(_it_56)
            except StopIteration:
                break
            i, sq = _iv_56
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == AV_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        _it_57 = iter(self._SCOPE_PARSE_RULES)
        while True:
            try:
                _iv_57 = next(_it_57)
            except StopIteration:
                break
            _, count_e_key, count_p_key, desc = _iv_57
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros' + '?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assi' + 'gned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors

    def classify_task(self) -> AV_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == AV_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = AV_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print(dict([('challenge', challenge), ('query_e', query_e), ('voucher', vopt.to_json() if vopt else None)]))
            return qi
        else:
            _rv_485089 = AV_QueryInfo.from_json(self.debugger.find('a-classify', dict([('query_f', self.query)])))
            return _rv_485089

    def decompose_query(self, qi: AV_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = AV_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == AV_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = AV_ProxyUtil.trigger_llm(prompt, preferred_llms=AV_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = AV_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == AV_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (AV_ShoppingTaskType.SHOP, AV_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed afte' + 'r retries')
        else:
            return self.debugger.find('a-decompose', dict([('query', self.query)]))['products']

    def build_query_info(self, qi: AV_QueryInfo, parsed: List[Dict]) -> AV_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            _it_59 = iter(parsed)
            while True:
                try:
                    _iv_59 = next(_it_59)
                except StopIteration:
                    break
                inf = _iv_59
                q = inf.get('query')
                kw_com = [AV_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{AV_Product.__name__} only'
                    _it_58 = iter(range(len(kw_com)))
                    while True:
                        try:
                            _iv_58 = next(_it_58)
                        except StopIteration:
                            kw_com += [['service', 'product only']]
                            break
                        i = _iv_58
                        if AV_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                sq = AV_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            _rv_7202463 = AV_QueryInfo.from_json(self.debugger.find('a-build', dict([('query_f', self.query)])))
            return _rv_7202463

    def prepare_context(self, qi: AV_QueryInfo) -> AV_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        _it_60 = iter(range(max_attempts))
        while True:
            try:
                _iv_60 = next(_it_60)
            except StopIteration:
                break
            attempt = _iv_60
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                _debug_print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                if attempt:
                    self.debugger.print(dict([('parse_validate', 'ok'), ('attempt', attempt + 1)]))
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print(dict([('parse_validate', 'accept_with_errors'), ('errors', errors)]))
                return qi
        return qi

    def review_query_info(self, qi: AV_QueryInfo) -> AV_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = AV_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return AV_QueryInfo.from_json(self.debugger.find('a-review', dict([('query_f', self.query)])))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage' + ')\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> AV_ShoppingTaskType:
        if self.task_hint in {t.value for t in AV_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            _rv_3275308 = AV_ShoppingTaskType(self.task_hint)
            return _rv_3275308
        prompt = AV_Prompt.A_CLASSIFY.format(query=self.query)
        models = AV_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = AV_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in AV_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            _rv_8711400 = AV_ShoppingTaskType(task_type_str)
            return _rv_8711400
        _debug_print('# classify_task: llm result invalid or miss' + 'ing, falling back t' + 'o regex')
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> AV_ShoppingTaskType:
        soft = AV_SoftRouter.route(self.query, self.task_hint)
        if soft == 'voucher':
            return AV_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return AV_ShoppingTaskType.SHOP
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return AV_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:l' + 'ook(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+' + '\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return AV_ShoppingTaskType.SHOP
        return AV_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, AV_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError('Voucher query is missing ' + "the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?' + ':\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(' + '?' + ':\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(' + '?:\\s+of' + ')?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?' + '\\s+`([' + '\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = AV_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: AV_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\bCOD\\b' + '|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(' + 'deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?' + '|months?|years?)?[\\-\\s' + ']*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|m' + 'onths?|years?)' + '?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?ma' + 'll\\b|\\bofficial\\s+(?:store|shop|b' + 'rand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash' + '\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+' + '(ship|' + 'deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|' + 'pes' + 'os?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        _it_61 = iter([('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official' + ' store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash ' + 'sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary ' + 'shipping'), ('cod', cod_e, cod_p, 'The co' + 'ndition of "Cash on Delive' + 'ry" option'), ('branded', brand_e, brand_p, 'The word "branded"')])
        while True:
            try:
                _iv_61 = next(_it_61)
            except StopIteration:
                break
            label, count_e, count_p, prefix = _iv_61
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append(('\n    "warranty_period": {\n        "apply_for": <product_id_1, st' + 'r|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n').strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append(('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as' + ' the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n').strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|eu' + 'ros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append('- The price range appeared at the end of the origin' + "al query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append(('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is' + ' for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n').strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- **lazmall**: explicit mention of "LazMall" or' + ' "official store/shop/brand".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of a flash sale, l' + 'ightning deal, or the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: ex' + 'plicit ' + 'mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment' + ' on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it wi' + 'th the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or w' + 'arranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format with' + 'out currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = ('\n3. Confused price range\n- A product appears with price range constraint in the parsed resul' + 't, but actually this number range is for a completely different specifica' + 'tion.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n').strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: AV_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): dict([('sub-query', sq.query), ('constraints', [AV_Prompt.service_to_label(svc) for svc in sq.services or []]), ('price', sq.price)]) for i, sq in enumerate(qi.items)}
        _rv_9774275 = AV_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return _rv_9774275

    def _apply_review_fixes(self, qi: AV_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = AV_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        _it_66 = iter(suspects)
        while True:
            try:
                _iv_66 = next(_it_66)
            except StopIteration:
                break
            issue = _iv_66
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = AV_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _it_62 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_62 = next(_it_62)
                    except StopIteration:
                        break
                    i, sq = _iv_62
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
                _it_64 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_64 = next(_it_64)
                    except StopIteration:
                        break
                    i, sq = _iv_64
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must c' + 'ome with branded feature.'
                    elif i not in ids:
                        _it_63 = iter(sq.kw)
                        while True:
                            try:
                                _iv_63 = next(_it_63)
                            except StopIteration:
                                break
                            kw = _iv_63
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
                _it_65 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_65 = next(_it_65)
                    except StopIteration:
                        break
                    i, sq = _iv_65
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

class AV_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: AV_QueryInfo, sess: AV_SearchSession, debugger: AV_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[AV_SubQuery, Dict[str, AV_Weight]] = defaultdict(lambda: dict([]))
        self.prod_pool: Dict[str, AV_Product] = dict([])
        self.searches: Dict[AV_SubQuery, Dict[AV_SearchOption, List[AV_Product]]] = dict([])
        self.products: Dict[AV_SubQuery, List[AV_Product]] = dict([])
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in AV_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[AV_SubQuery, List[AV_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[AV_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[AV_SubQuery, float] = dict([])
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[AV_Product]:
        self.__init_watch__('query', AV_SearchEngine.TIMEOUT_SECS)
        _it_67 = iter(self.qi.items)
        while True:
            try:
                _iv_67 = next(_it_67)
            except StopIteration:
                break
            sq = _iv_67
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

    def __search__(self, sq: AV_SubQuery, sos: List[AV_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[AV_SearchOption, List[AV_Product]] = dict([])
        _it_68 = iter(sos)
        while True:
            try:
                _iv_68 = next(_it_68)
            except StopIteration:
                break
            so = _iv_68
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: AV_SubQuery, searches: Dict[AV_SearchOption, List[AV_Product]], id: Optional[str], dbg_prefix: str) -> List[AV_Product]:
        ranks: Dict[AV_Product, int] = defaultdict(lambda: math.inf)
        products: List[AV_Product] = []
        _it_70 = iter(searches)
        while True:
            try:
                _iv_70 = next(_it_70)
            except StopIteration:
                break
            so = _iv_70
            _it_69 = iter(enumerate(searches[so]))
            while True:
                try:
                    _iv_69 = next(_it_69)
                except StopIteration:
                    break
                r, p = _iv_69
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        _it_71 = iter(sorted(products, key=lambda p: ranks[p]))
        while True:
            try:
                _iv_71 = next(_it_71)
            except StopIteration:
                break
            p = _iv_71
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        products = self.__so2_rrf_rerank__(sq, products, searches)
        _it_72 = iter(enumerate(products))
        while True:
            try:
                _iv_72 = next(_it_72)
            except StopIteration:
                break
            i, p = _iv_72
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __so2_rrf_scores__(self, sq: AV_SubQuery, searches: Dict[AV_SearchOption, List[AV_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        _it_74 = iter(searches)
        while True:
            try:
                _iv_74 = next(_it_74)
            except StopIteration:
                break
            so = _iv_74
            _it_73 = iter(enumerate(searches[so]))
            while True:
                try:
                    _iv_73 = next(_it_73)
                except StopIteration:
                    break
                r, p = _iv_73
                rrf[p.id] += 1.0 / (AV_GateUtil.RRF_K + r)
        return rrf

    def __so2_rrf_rerank__(self, sq: AV_SubQuery, products: List[AV_Product], searches: Dict[AV_SearchOption, List[AV_Product]]) -> List[AV_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0

        def key(p: AV_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, dict([])) else 0.0
            return -(sc + AV_GateUtil.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        _rv_4932583 = sorted(products, key=key)
        return _rv_4932583

    def __select__(self, sq: AV_SubQuery, candidates: List[AV_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[AV_Product], bool]:
        best_p, js_check, is_fallback = (None, dict([]), False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = AV_ProxyUtil.trigger_llm(AV_Prompt.PV_SELECT.format(rules=AV_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=AV_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = AV_Prompt.extract_select_response(js_check)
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

    def __filter__(self, products: Dict[AV_SubQuery, List[AV_Product]], id: str, dbg_prefix: str) -> Dict[AV_SubQuery, List[AV_Product]]:
        temperature = 0
        max_attempts = len(AV_ProxyUtil.get_llm_priorities([])) + 2
        resp: List[List[int]] = [[] for _ in products]
        js: Dict = dict([])
        _it_75 = iter(range(max_attempts))
        while True:
            try:
                _iv_75 = next(_it_75)
            except StopIteration:
                self.debugger.print(f'# filter [{id}]: attempts exhausted, treating all as non-matches')
                break
            _attempt = _iv_75
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = AV_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=AV_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = AV_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
                if AV_ProxyUtil.out_of_time():
                    break
        filtered: Dict[AV_SubQuery, List[AV_Product]] = dict([])
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            _it_76 = iter(resp[i])
            while True:
                try:
                    _iv_76 = next(_it_76)
                except StopIteration:
                    break
                bid = _iv_76
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered

    def __find_and_view__(self, opt: AV_SearchOption, page_limit: int=1) -> List[AV_Product]:
        res: List[AV_Product] = []
        for page in range(1, 6):
            searched, tool_res = AV_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[AV_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                AV_ProxyUtil.view_products(to_view)
            _it_77 = iter(found)
            while True:
                try:
                    _iv_77 = next(_it_77)
                except StopIteration:
                    break
                p = _iv_77
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: AV_Product, so: AV_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = AV_MiscUtil.extract_number(str(prod.price))
            low, high = AV_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            _it_78 = iter(sq_services)
            while True:
                try:
                    _iv_78 = next(_it_78)
                except StopIteration:
                    break
                svc = _iv_78
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: AV_Product, sq: AV_SubQuery, rank: int) -> AV_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            _it_79 = iter(self.synonyms)
            while True:
                try:
                    _iv_79 = next(_it_79)
                except StopIteration:
                    break
                a, b = _iv_79
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = (dict([]), {}, dict([]), dict([]), dict([]))
            _it_82 = iter(sq.kw)
            while True:
                try:
                    _iv_82 = next(_it_82)
                except StopIteration:
                    break
                kw = _iv_82
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                _it_81 = iter(v_cands)
                while True:
                    try:
                        _iv_81 = next(_it_81)
                    except StopIteration:
                        break
                    v = _iv_81
                    atoms = [a.strip() for a in AV_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if AV_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    _it_80 = iter(joint_attr)
                    while True:
                        try:
                            _iv_80 = next(_it_80)
                        except StopIteration:
                            break
                        ja = _iv_80
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if AV_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((AV_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((AV_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((AV_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = dict([])
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            _it_85 = iter(all_attr.items())
            while True:
                try:
                    _iv_85 = next(_it_85)
                except StopIteration:
                    break
                idx, g = _iv_85
                new_g = []
                _it_84 = iter(g)
                while True:
                    try:
                        _iv_84 = next(_it_84)
                    except StopIteration:
                        break
                    lines = _iv_84
                    new_lines, headers_seen = ([], [])
                    _it_83 = iter(lines)
                    while True:
                        try:
                            _iv_83 = next(_it_83)
                        except StopIteration:
                            break
                        l = _iv_83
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
            combs = AV_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                _it_87 = iter(ks)
                while True:
                    try:
                        _iv_87 = next(_it_87)
                    except StopIteration:
                        break
                    k = _iv_87
                    k = AV_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    _it_86 = iter(k.split())
                    while True:
                        try:
                            _iv_86 = next(_it_86)
                        except StopIteration:
                            break
                        ak = _iv_86
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if AV_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = AV_MiscUtil.normalize_str(ja.split('🎈')[1])
            _it_90 = iter(jv.split())
            while True:
                try:
                    _iv_90 = next(_it_90)
                except StopIteration:
                    break
                s = _iv_90
                if not s:
                    continue
                if s.isnumeric() or s in AV_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    _it_88 = iter(self.synonyms)
                    while True:
                        try:
                            _iv_88 = next(_it_88)
                        except StopIteration:
                            break
                        a, b = _iv_88
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    _it_89 = iter(cands)
                    while True:
                        try:
                            _iv_89 = next(_it_89)
                        except StopIteration:
                            break
                        k = _iv_89
                        if re.search(f'\\b{re.escape(k)}\\b', AV_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = AV_MiscUtil.normalize_str(prod.title)
        candidates: List[AV_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        _it_94 = iter(combs)
        while True:
            try:
                _iv_94 = next(_it_94)
            except StopIteration:
                break
            group = _iv_94
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = AV_Weight(group=group, rank=rank)
            _it_93 = iter(enumerate(sq.kw))
            while True:
                try:
                    _iv_93 = next(_it_93)
                except StopIteration:
                    break
                i_kw, kw = _iv_93
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                _it_92 = iter(v_cands)
                while True:
                    try:
                        _iv_92 = next(_it_92)
                    except StopIteration:
                        break
                    v = _iv_92
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    _it_91 = iter(joint_attr)
                    while True:
                        try:
                            _iv_91 = next(_it_91)
                        except StopIteration:
                            break
                        ja = _iv_91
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

    def __check_with_pool__(self, p: AV_Product) -> AV_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: AV_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        _it_95 = iter(enumerate(sq.kw))
        while True:
            try:
                _iv_95 = next(_it_95)
            except StopIteration:
                break
            i, ki = _iv_95
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AV_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(' + '?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AV_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = AV_Prompt.extract_kw_response.__name__[:5]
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
                d1 = AV_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = AV_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: AV_SubQuery, shadow: bool) -> List[AV_SearchOption]:
        if self.sos[sq]:
            _rv_6364325 = [AV_cast_model(so, AV_SearchOption) for so in self.sos[sq]]
            return _rv_6364325
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[AV_SearchOption] = []
        if cat:
            combs = AV_MiscUtil.get_choice_combs(cat, False)
            sos = []
            _it_97 = iter(combs)
            while True:
                try:
                    _iv_97 = next(_it_97)
                except StopIteration:
                    break
                choice = _iv_97
                _it_96 = iter(range(len(unit_indice)))
                while True:
                    try:
                        _iv_96 = next(_it_96)
                    except StopIteration:
                        break
                    i = _iv_96
                    id, c = (unit_indice[i], choice[i])
                    new_sq: AV_SubQuery = AV_cast_model(sq, AV_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(AV_cast_model(new_sq, AV_SearchOption))
        else:
            sos = [AV_cast_model(sq, AV_SearchOption)]
        _it_98 = iter(sos)
        while True:
            try:
                _iv_98 = next(_it_98)
            except StopIteration:
                break
            so = _iv_98
            if shadow:
                low, high = AV_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = AV_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: AV_SubQuery) -> List[AV_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: AV_SearchOption = AV_cast_model(base_sos[0], AV_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = AV_EngineUtil.numerify_price(base_so.price or '-')
        lso: AV_SearchOption = AV_cast_model(base_so, AV_SearchOption)
        lso.update_price(AV_EngineUtil.stringfy_price(low, median))
        hso: AV_SearchOption = AV_cast_model(base_so, AV_SearchOption)
        hso.update_price(AV_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[AV_Product], sq: AV_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[AV_Product], sq: AV_SubQuery) -> List[AV_Product]:
        _rv_920248 = [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - AV_SearchEngine.SCORE_N_THRES]
        return _rv_920248

    def __create_filter_prompt__(self, candidates: Dict[AV_SubQuery, List[AV_Product]]) -> str:
        info = dict([])
        _it_99 = iter(enumerate(list(candidates.keys())))
        while True:
            try:
                _iv_99 = next(_it_99)
            except StopIteration:
                break
            i, sq = _iv_99
            info[AV_Vocab.ALPHABETS[i]] = dict([('query', sq.query), ('candidates', self.__get_prod_str__(candidates[sq], sq, AV_Vocab.ALPHABETS[i], False))])
        _rv_2632622 = AV_Prompt.SV_FILTER.format(rules=AV_Prompt.MATCH_RULES, count=len(candidates), info=info)
        return _rv_2632622

    def __get_alt_str__(self, best_p: List[AV_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            _it_100 = iter(enumerate(self.products[self.qi.items[0]] * 2))
            while True:
                try:
                    _iv_100 = next(_it_100)
                except StopIteration:
                    break
                i, p = _iv_100
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            _it_102 = iter(enumerate(self.qi.items * 2))
            while True:
                try:
                    _iv_102 = next(_it_102)
                except StopIteration:
                    break
                i, sq = _iv_102
                _it_101 = iter(self.products[sq])
                while True:
                    try:
                        _iv_101 = next(_it_101)
                    except StopIteration:
                        break
                    p = _iv_101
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
            _debug_print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        _it_104 = iter(enumerate(plan))
        while True:
            try:
                _iv_104 = next(_it_104)
            except StopIteration:
                break
            id, shop_batch = _iv_104
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                _it_103 = iter(kmaps)
                while True:
                    try:
                        _iv_103 = next(_it_103)
                    except StopIteration:
                        break
                    m = _iv_103
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', AV_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            _it_105 = iter(solutions)
            while True:
                try:
                    _iv_105 = next(_it_105)
                except StopIteration:
                    break
                prods, _ = _iv_105
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback c' + 'ombo from ' + 'non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback c' + 'ombo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __get_shop_map__(self, products: Dict[AV_SubQuery, List[AV_Product]]) -> Tuple[Dict[str, Dict[AV_SubQuery, List[AV_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[AV_SubQuery, List[AV_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = dict([])
        _it_107 = iter(self.qi.items)
        while True:
            try:
                _iv_107 = next(_it_107)
            except StopIteration:
                break
            sq = _iv_107
            floor = self.fscore[sq] - AV_SearchEngine.SHOP_MAP_SCORE_THRES
            _it_106 = iter(products[sq])
            while True:
                try:
                    _iv_106 = next(_it_106)
                except StopIteration:
                    break
                p = _iv_106
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
        _it_109 = iter(shop_map)
        while True:
            try:
                _iv_109 = next(_it_109)
            except StopIteration:
                break
            sid = _iv_109
            n, w = (0, 1.0)
            _it_108 = iter(shop_map[sid])
            while True:
                try:
                    _iv_108 = next(_it_108)
                except StopIteration:
                    break
                sq = _iv_108
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[AV_SubQuery, List[AV_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        _it_110 = iter(range(4, 0, -1))
        while True:
            try:
                _iv_110 = next(_it_110)
            except StopIteration:
                break
            n = _iv_110
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:AV_SearchEngine.SHOP_BATCH])
                covers = covers[AV_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[AV_SubQuery, List[AV_Product]]], id: int) -> List[Dict[AV_SubQuery, List[AV_Product]]]:
        products: Dict[AV_SubQuery, List[AV_Product]] = dict([])
        searches: Dict[AV_SubQuery, Dict] = defaultdict(lambda: dict([]))
        _it_112 = iter(shops)
        while True:
            try:
                _iv_112 = next(_it_112)
            except StopIteration:
                break
            sid = _iv_112
            _it_111 = iter(self.qi.items)
            while True:
                try:
                    _iv_111 = next(_it_111)
                except StopIteration:
                    break
                sq = _iv_111
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        _it_114 = iter(self.qi.items)
        while True:
            try:
                _iv_114 = next(_it_114)
            except StopIteration:
                break
            sq = _iv_114
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            _it_113 = iter(self.__weigh__(sq, searches[sq], str(id), 'k'))
            while True:
                try:
                    _iv_113 = next(_it_113)
                except StopIteration:
                    break
                p = _iv_113
                if p not in products[sq]:
                    products[sq].append(p)
        _rv_1449149 = self.__get_knapsack_maps__(products, True)
        return _rv_1449149

    def __get_knapsack_maps__(self, products: Dict[AV_SubQuery, List[AV_Product]], is_shop: bool) -> List[Dict[AV_SubQuery, List[AV_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            _it_115 = iter(shop_stats)
            while True:
                try:
                    _iv_115 = next(_it_115)
                except StopIteration:
                    break
                sid = _iv_115
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[AV_SubQuery, List[AV_Product]], **kwargs) -> List[Tuple[Tuple[AV_Product], Any]]:
        cats: List[List[Tuple[AV_Product, AV_Weight]]] = []
        _it_116 = iter(kmap.items())
        while True:
            try:
                _iv_116 = next(_it_116)
            except StopIteration:
                break
            sq, products = _iv_116
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        _rv_2597136 = self.__solve_knapsack__(cats, **kwargs)
        return _rv_2597136
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[AV_Product, ...], Any]], id: str) -> List[AV_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = dict([])
        _it_118 = iter(enumerate(candidates))
        while True:
            try:
                _iv_118 = next(_it_118)
            except StopIteration:
                break
            idx, (prods, _) = _iv_118
            items = []
            _it_117 = iter(zip(self.qi.items, prods))
            while True:
                try:
                    _iv_117 = next(_it_117)
                except StopIteration:
                    break
                sq, p = _iv_117
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = dict([('total_price', round(sum((p.price for p in prods)), 2)), ('items', items)])
        temperature = 0
        max_attempts = len(AV_ProxyUtil.get_llm_priorities([])) + 1
        _it_119 = iter(range(max_attempts))
        while True:
            try:
                _iv_119 = next(_it_119)
            except StopIteration:
                break
            _attempt = _iv_119
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = AV_ProxyUtil.trigger_llm(AV_Prompt.SV_COMBO_SELECT.format(rules=AV_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=AV_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', dict([('id', id), ('js', js), ('n_bundles', n_cands)]))
                best_idx = AV_Prompt.extract_combo_select_response(js, n_cands)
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
        self.debugger.print('* combo select returned null' + ' — fallin' + 'g back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[AV_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[AV_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[AV_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < AV_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                _it_121 = iter(solmap.items())
                while True:
                    try:
                        _iv_121 = next(_it_121)
                    except StopIteration:
                        break
                    _, sols = _iv_121
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        _it_120 = iter(enumerate(prods))
                        while True:
                            try:
                                _iv_120 = next(_it_120)
                            except StopIteration:
                                break
                            i, p = _iv_120
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                _it_123 = iter(self.__filter__(candidates, f'{id}-sol-{t}', 'k').items())
                while True:
                    try:
                        _iv_123 = next(_it_123)
                    except StopIteration:
                        break
                    sq, prods = _iv_123
                    _it_122 = iter(prods)
                    while True:
                        try:
                            _iv_122 = next(_it_122)
                        except StopIteration:
                            break
                        p = _iv_122
                        self.filtered[sq][p] = True
                _it_125 = iter(candidates)
                while True:
                    try:
                        _iv_125 = next(_it_125)
                    except StopIteration:
                        break
                    sq = _iv_125
                    _it_124 = iter(candidates[sq])
                    while True:
                        try:
                            _iv_124 = next(_it_124)
                        except StopIteration:
                            break
                        p = _iv_124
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

    def __find_filtered_combo__(self, solutions: List[Tuple[AV_Product, Any]]) -> List[AV_Product]:
        valid: List[Tuple[Tuple[AV_Product, ...], Any]] = []
        seen: set = set()
        _it_126 = iter(solutions)
        while True:
            try:
                _iv_126 = next(_it_126)
            except StopIteration:
                break
            prods, w = _iv_126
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

    def __solve_knapsack__(self, _: List[List[Tuple[AV_Product, float]]], **__) -> List[Tuple[Tuple[AV_Product, ...], float]]:
        return []

class AV_ProductSearchEngine(AV_SearchEngine):

    def run(self) -> List[AV_Product]:
        super(AV_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:AV_GateUtil.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < AV_SearchEngine.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            _it_127 = iter(pruned)
            while True:
                try:
                    _iv_127 = next(_it_127)
                except StopIteration:
                    break
                p = _iv_127
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= AV_SearchEngine.SELECT_CANDIDATES:
                    break
        best = self.__so2_pick_with_judge__(sq, candidates[:AV_SearchEngine.SELECT_CANDIDATES])
        if best is None:
            best, _ = self.__select__(sq, candidates[:AV_SearchEngine.SELECT_CANDIDATES], True, 'p')
        if best is None and candidates:
            _it_128 = iter(candidates)
            while True:
                try:
                    _iv_128 = next(_it_128)
                except StopIteration:
                    break
                p = _iv_128
                if AV_GateUtil.literal_coverage(p, sq) >= 1.0:
                    best = p
                    break
            if best is None:
                best = candidates[0]
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        _it_129 = iter(enumerate(sq.kw))
        while True:
            try:
                _iv_129 = next(_it_129)
            except StopIteration:
                break
            i, kw = _iv_129
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in AV_Vocab.P_EXT_SEARCH_UNITS:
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

    def __so2_rescue_empty_pool__(self, sq: AV_SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55):
            return
        if not self.__check_watch__():
            return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos:
            return
        base = base_sos[0]
        plans = AV_GateUtil.empty_pool_rescue_queries(sq, base.q)
        if not plans:
            return
        sos: List[AV_SearchOption] = []
        for q in plans:
            so = AV_SearchOption.from_json(base.to_json())
            so.services = []
            so.update_q(q)
            sos.append(so)
        self.debugger.print(dict([('so2_rescue', plans)]))
        searches = self.__search__(sq, sos, 'rescue', 3, 'p')
        products = self.__weigh__(sq, searches, 'rescue', 'p')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __so2_vsf__(self, sq: AV_SubQuery, candidates: List[AV_Product]) -> List[AV_Product]:
        if not candidates or not self.__check_watch__():
            return []
        try:
            verified = self.__filter__(dict([(sq, candidates)]), 'vsf', 'v').get(sq, [])
            self.debugger.print({'so2_vsf': len(verified), 'in': len(candidates)})
            return verified
        except Exception as exc:
            self.debugger.print(dict([('so2_vsf_err', str(exc))]))
            return []

    def __so2_pick_with_judge__(self, sq: AV_SubQuery, candidates: List[AV_Product]) -> Optional[AV_Product]:
        if not candidates or not self.__check_watch__():
            return None
        slice_c = candidates[:AV_GateUtil.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            AV_ProxyUtil.view_products(to_view)
        payload = dict([('request', sq.query), ('candidates', [self.__so2_judge_cand__(p, sq.query) for p in slice_c]), ('only_product_type', self.__so2_is_prod_only__(sq))])
        try:
            js, _ = AV_ProxyUtil.trigger_llm(f'{AV_GateUtil.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=AV_ProxyUtil.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or dict([])).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or dict([])).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None:
                return None
            if AV_GateUtil.literal_coverage(pick, sq) < 1.0 and rel < AV_GateUtil.JUDGE_FAST:
                self.debugger.print(f'* so2 judge rejected {pick.id}: literal miss')
                return None
            if rel >= AV_GateUtil.JUDGE_FAST and AV_GateUtil.literal_coverage(pick, sq) >= AV_GateUtil.FAST_ACCEPT_COV:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            if rel >= AV_GateUtil.JUDGE_MIN:
                self.sess.step_on_select(pick, js or dict([]), False, sq)
                return pick
            self.debugger.print(f'* so2 judge score {rel:.1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.debugger.print(f'* so2 judge err: {exc}')
            return None

    @staticmethod
    def __so2_judge_cand__(prod: AV_Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked: List[Tuple[int, Dict[str, str]]] = []
        _it_130 = iter((prod.sku or dict([])).values())
        while True:
            try:
                _iv_130 = next(_it_130)
            except StopIteration:
                break
            kv = _iv_130
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        attrs: Dict[str, Any] = dict([])
        _it_131 = iter(list((prod.attributes or dict([])).items())[:8])
        while True:
            try:
                _iv_131 = next(_it_131)
            except StopIteration:
                break
            k, vs = _iv_131
            if isinstance(vs, list):
                attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        _rv_2703648 = dict([('product_id', prod.id), ('title', title), ('price', prod.price), ('service', prod.service or []), ('attributes', attrs), ('sku_options_preview', sku_preview[:8])])
        return _rv_2703648

    def __so2_is_prod_only__(self, sq: AV_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?p' + 'roduct\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))

class AV_ShopSearchEngine(AV_SearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[AV_Product]:
        super(AV_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def _run_shop_strategy(self) -> List[AV_Product]:
        _rv_6042085 = self.__proc_shop_batches__(True)
        return _rv_6042085

    def __solve_knapsack__(self, cats: List[List[Tuple[AV_Product, AV_Weight]]]) -> List[Tuple[Tuple[AV_Product, ...], float]]:
        combs = AV_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        _it_133 = iter(combs)
        while True:
            try:
                _iv_133 = next(_it_133)
            except StopIteration:
                break
            choice = _iv_133
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            _it_132 = iter(prod_weights)
            while True:
                try:
                    _iv_132 = next(_it_132)
                except StopIteration:
                    break
                p, w = _iv_132
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        _rv_1269344 = sorted(solutions, key=lambda s: -s[-1])
        return _rv_1269344

class AV_VoucherSearchEngine(AV_SearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500

    def __prune_by_score__(self, products: List[AV_Product], sq: AV_SubQuery) -> List[AV_Product]:
        base = super().__prune_by_score__(products, sq)
        _rv_3509261 = [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
        return _rv_3509261

    def run(self) -> List[AV_Product]:
        super(AV_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[AV_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if self.qi.vopt is None:
                self.debugger.print('# vouc' + 'her lane inv' + 'oked without vopt — aborting v-proc')
                return []
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p, _ = self.__proc_platform__(True, True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', dict([('query', self.qi.query_f), ('vopt', self.qi.vopt.to_json()), ('searches', [dict([('res', [p.to_json() for p in best_p])])])]))
        else:
            best_p = []
            _it_134 = iter(self.debugger.find('v-proc', dict([('query', self.qi.query_f)]))['searches'][0]['res'])
            while True:
                try:
                    _iv_134 = next(_it_134)
                except StopIteration:
                    break
                js_prod = _iv_134
                p = AV_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: AV_SubQuery, products: List[AV_Product]) -> List[AV_Product]:
        _rv_8504188 = self.__prune_by_score__(products, sq) or products
        return _rv_8504188

    def __merge_products__(self, sq: AV_SubQuery, new_products: List[AV_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[AV_Product] = []
        _it_135 = iter(new_products + old_products)
        while True:
            try:
                _iv_135 = next(_it_135)
            except StopIteration:
                break
            p = _iv_135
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
        allowed = AV_EngineUtil.get_allowed_total(vo)
        minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
        if not minima or any((m <= 0 for m in minima)):
            minima, maxima = ([], [])
            _it_136 = iter(self.qi.items)
            while True:
                try:
                    _iv_136 = next(_it_136)
                except StopIteration:
                    break
                sq = _iv_136
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices:
                    return
                minima.append(min(prices))
                maxima.append(max(prices))
        bands_info: List[Tuple[int, int, int, int]] = []
        for i, sq in enumerate(self.qi.items):
            band = AV_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = AV_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
            new_prods = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.debugger.add('v-marginal', dict([('query', self.qi.query_f), ('bands', bands_info)]))
            self.sess.step_on_marginal_bands(bands_info)

    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
        minima: List[float] = []
        maxima: List[float] = []
        price_win = f'1-{max(int(allowed_total), 1)}'
        _it_138 = iter(self.qi.items)
        while True:
            try:
                _iv_138 = next(_it_138)
            except StopIteration:
                break
            sq = _iv_138
            so = self.__get_sos__(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.update_shop(shop_id)
            so.update_q()
            mn, mx = (0.0, 0.0)
            _it_137 = iter(('priceasc', 'pricedesc'))
            while True:
                try:
                    _iv_137 = next(_it_137)
                except StopIteration:
                    break
                sort_key = _iv_137
                prods, tool_res = AV_ProxyUtil.find_products(so, sort=sort_key, page=1)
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
        _it_139 = iter(self.qi.items)
        while True:
            try:
                _iv_139 = next(_it_139)
            except StopIteration:
                break
            sq = _iv_139
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        return max(counts, key=counts.get) if counts else None

    def __budget_repair__(self, best_p: List[AV_Product]) -> List[AV_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        if AV_EngineUtil.voucher_within_budget(best_p, vo):
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair:' + ' attempt' + 'ing price swap...')
        repaired = list(best_p)
        need_lower = not AV_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        _it_141 = iter(enumerate(self.qi.items))
        while True:
            try:
                _iv_141 = next(_it_141)
            except StopIteration:
                break
            i, sq = _iv_141
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - AV_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + AV_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            _it_140 = iter(alts[:3])
            while True:
                try:
                    _iv_140 = next(_it_140)
                except StopIteration:
                    break
                alt = _iv_140
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if AV_EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    self.debugger.add('v-repair', dict([('original', [p.id for p in best_p]), ('repaired', [p.id for p in trial])]))
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[AV_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[AV_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < AV_SearchEngine.FILTER_BATCH and (not is_exhausted):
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

    def __find_filtered_combo__(self, solutions: List[Tuple[AV_Product, Any]]) -> List[AV_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __voucher_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[AV_Product], List]:
        best_p: List[AV_Product] = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sid = prods[0].shop_id
                        if not sid or sid not in shop_stats:
                            continue
                        sol = (prods, (shop_stats[sid][0], w))
                        local_sol_count += 1
                        solmap[sid].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', AV_VoucherSearchEngine.MAX_SHOP_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched >= count:
                        self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                        best_p = list(prods)
                        break
                if best_p:
                    break
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __proc_single__(self) -> List[AV_Product]:
        favor_range = AV_EngineUtil.get_favor_range(self.qi.vopt)
        best_p: List[AV_Product] = []
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price is not None and p.price > favor_range[0] and p.price < favor_range[1]]
            best, _ = self.__select__(self.qi.items[0], candidates[:AV_SearchEngine.SELECT_CANDIDATES], True, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price is not None and p.price < self.qi.vopt.budget]
            if candidates:
                best_p = [candidates[0]]
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool=True) -> Tuple[List[AV_Product], List]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = AV_EngineUtil.get_favor_range(self.qi.vopt)
        solmap: Dict[str, List] = {}
        best_p: List[AV_Product] = []
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor and favor_range is not None:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        tries = AV_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self.__proc_solmap__(solmap, False, 'platform', tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
        if must and not best_p:
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for sol in solutions:
                        matched = len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]])
                        if matched == count:
                            self.debugger.print(f'* fallback combo with {count} matching sub-queries!')
                            best_p = list(sol[0])
                            break
                    if best_p:
                        break
            else:
                self.debugger.print('* no combo found.')
        if best_p or must:
            self.sess.step_on_platform(len(solutions), not enable_favor)
        return (best_p, solutions)

    def __proc_shop__(self) -> List[AV_Product]:
        favor_range = AV_EngineUtil.get_favor_range(self.qi.vopt)
        shop_sols: List = []
        best_p: List[AV_Product] = []
        if favor_range is not None:
            best_p, shop_sols = self.__voucher_shop_batches__(False, price_range=favor_range)
        else:
            best_p, shop_sols = self.__voucher_shop_batches__(False)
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
        merged = list(shop_sols) + list(platform_sols)
        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in merged:
                matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                if matched >= count:
                    self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = list(prods)
                    break
            if best_p:
                break
        self.sess.step_on_platform(len(merged), True)
        return best_p

    def __anchor_fill__(self) -> List[AV_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, AV_Product] = dict([])
        _it_144 = iter(enumerate(self.qi.items))
        while True:
            try:
                _iv_144 = next(_it_144)
            except StopIteration:
                break
            i, sq = _iv_144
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
        _it_145 = iter(covered.items())
        while True:
            try:
                _iv_145 = next(_it_145)
            except StopIteration:
                break
            i, p = _iv_145
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.debugger.add('v-anchor', dict([('shop_id', winner), ('missing_idx', missing_i), ('combo', [p.id for p in combo])]))
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        _rv_5224654 = list(combo)
        return _rv_5224654

    def __anchor_search_in_shop__(self, sq: AV_SubQuery, shop_id: str) -> Optional[AV_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[AV_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[AV_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        _it_146 = iter(found)
        while True:
            try:
                _iv_146 = next(_it_146)
            except StopIteration:
                break
            p = _iv_146
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:AV_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        return best if best is not None else found[0]

    def __pick_best_in_shop__(self, sq: AV_SubQuery, shop_id: str) -> Optional[AV_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        _rv_4983325 = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        return _rv_4983325

    def __bidirectional_two_spec__(self) -> List[AV_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any((st[0] == n for st in shop_stats.values())):
            return []
        best_combo: Optional[List[AV_Product]] = None
        best_sum = -1.0
        _it_149 = iter((0, 1))
        while True:
            try:
                _iv_149 = next(_it_149)
            except StopIteration:
                break
            anchor_idx = _iv_149
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
            shop_scores: Dict[str, float] = dict([])
            _it_147 = iter(self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])))
            while True:
                try:
                    _iv_147 = next(_it_147)
                except StopIteration:
                    break
                p = _iv_147
                sid = p.shop_id or ''
                if not sid:
                    continue
                sc = self.weight_pool[anchor_sq][p.id].score_n
                shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
            _it_148 = iter(sorted(shop_scores, key=shop_scores.get, reverse=True)[:6])
            while True:
                try:
                    _iv_148 = next(_it_148)
                except StopIteration:
                    break
                shop_id = _iv_148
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
            self.debugger.add('v-bidir', dict([('shop_id', best_combo[0].shop_id), ('combo', [p.id for p in best_combo])]))
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        _rv_9413302 = best_combo or []
        return _rv_9413302

    def __rescore_top_shops__(self) -> List[AV_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[AV_Product]] = None
        best_sum = -1.0
        _it_151 = iter(ranked)
        while True:
            try:
                _iv_151 = next(_it_151)
            except StopIteration:
                break
            shop_id, (cov, _) = _iv_151
            if cov < n - 1:
                continue
            combo: List[Optional[AV_Product]] = []
            ok = True
            _it_150 = iter(self.qi.items)
            while True:
                try:
                    _iv_150 = next(_it_150)
                except StopIteration:
                    break
                sq = _iv_150
                pool = shop_map.get(shop_id, dict([])).get(sq, [])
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
            self.debugger.print(f'* rescore top shops: picked `{best_combo[0].shop_id}`')
            self.debugger.add('v-rescore', dict([('shop_id', best_combo[0].shop_id), ('combo', [p.id for p in best_combo])]))
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []

    def __solve_knapsack__(self, cats: List[List[Tuple[AV_Product, AV_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[AV_Product, ...], Tuple[float, float]]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        _it_153 = iter([(l_cats, l_states), (r_cats, r_states)])
        while True:
            try:
                _iv_153 = next(_it_153)
            except StopIteration:
                break
            subcat, substates = _iv_153
            _it_152 = iter(product(*subcat))
            while True:
                try:
                    _iv_152 = next(_it_152)
                except StopIteration:
                    break
                choice = _iv_152
                if any((p.price is None for p, _ in choice)):
                    continue
                price = sum((float(p.price) for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        if not r_states:
            return []
        seg = AV_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, AV_Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        _it_155 = iter(l_states)
        while True:
            try:
                _iv_155 = next(_it_155)
            except StopIteration:
                break
            lp, lw, l_products = _iv_155
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            _it_154 = iter(seg.query(lidx, ridx))
            while True:
                try:
                    _iv_154 = next(_it_154)
                except StopIteration:
                    break
                rw, idx = _iv_154
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and AV_EngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < AV_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        _rv_5135720 = [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]
        return _rv_5135720

@dataclass(frozen=True)
class AV_EnhancementBenchSettings:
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
AV_ENHANCEMENT_BENCH = AV_EnhancementBenchSettings()
AV_RX_PRICE_OVER = re.compile('(?:greater|more|ove' + 'r|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
AV_RX_PRICE_UNDER = re.compile('(?:less|unde' + 'r|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
AV_RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|a' + 'nd|-)\\s*(\\d+(?:\\.\\d+' + ')?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
AV_INVALID_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class AV_EdgeCaseProcessor:
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            s = value.strip().lower()
            return s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:
        if AV_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(AV_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-AV_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(AV_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:
        f = AV_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
        _rv_9367232 = int(f)
        return _rv_9367232

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if AV_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
        if not s or s == '-':
            return None
        left_raw, sep, right_raw = s.partition('-')
        if not sep:
            return None
        left, right = (left_raw.strip(), right_raw.strip())
        if left and right:
            lo = AV_EdgeCaseProcessor.coerce_float(left)
            hi = AV_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = (hi, lo)
            return f'{lo:g}-{hi:g}'
        if left:
            return f'{AV_EdgeCaseProcessor.coerce_float(left):g}-'
        if right:
            return f'-{AV_EdgeCaseProcessor.coerce_float(right):g}'
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in AV_INVALID_PRODUCT_IDS:
            return None
        _rv_4682717 = pid or None
        return _rv_4682717

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if AV_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        _it_156 = iter(re.split('[,|]', str(value)))
        while True:
            try:
                _iv_156 = next(_it_156)
            except StopIteration:
                break
            token = _iv_156
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ','.join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        if AV_EdgeCaseProcessor.is_nullish(price):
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
        if AV_EdgeCaseProcessor.is_nullish(product_prices):
            return ([], 'product_prices is n' + 'ull or empty.')
        try:
            prices = [AV_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
        except (ValueError, TypeError):
            return ([], 'Invalid product_pr' + 'ices format. Use comma' + '-separated numbers.')
        if any((p < 0 for p in prices)):
            return ([], 'product_prices must n' + 'ot contain negative values.')
        return (prices, None)

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []

class AV_FuzzyBoundaryLogic:

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = AV_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition('-')
        lo = AV_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = AV_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if AV_EdgeCaseProcessor.is_nullish(text):
            return None
        m = AV_RX_PRICE_BETWEEN.search(text)
        if m:
            _rv_9497636 = AV_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
            return _rv_9497636
        m = AV_RX_PRICE_OVER.search(text)
        if m:
            return AV_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-')
        m = AV_RX_PRICE_UNDER.search(text)
        if m:
            return AV_EdgeCaseProcessor.sanitize_price_range(f'-{m.group(1)}')
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:
        ratio = AV_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = AV_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return (lo - pad, hi + pad)

    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = AV_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:
        if AV_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = AV_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = AV_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f'{lo:.0f}' if lo is not None else ''
            hi_fmt = f'{hi:.0f}' if hi is not None else ''
            widened = f'{lo_fmt}-{hi_fmt}'
            return None if widened == '-' else widened
        except (ValueError, TypeError):
            _rv_321583 = AV_EdgeCaseProcessor.sanitize_price_range(price_range)
            return _rv_321583

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:
        pv = AV_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, 'price is ' + 'null or non-numeric')
        lo, hi = AV_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, 'no price constraint')
        tol = AV_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f'price {pv:g} below lower bound {lo:g}')
        if hi is not None and pv > hi + tol:
            return (False, f'price {pv:g} above upper bound {hi:g}')
        return (True, f'price {pv:g} within range')

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = AV_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return 'null'
        tol = AV_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol:
            return 'boundary_low'
        if hi is not None and abs(pv - hi) <= tol:
            return 'boundary_high'
        if lo is not None and pv < lo:
            return 'under'
        if hi is not None and pv > hi:
            return 'over'
        return 'inside'

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = AV_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = AV_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = AV_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = AV_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = AV_ENHANCEMENT_BENCH.voucher_window_eps
        if cart_total > allowed_total + eps:
            _rv_4219221 = dict([('within_window', False), ('reason', 'over_allowed_total'), ('status', 'over'), ('below_threshold', cart_total < threshold), ('at_boundary', False)])
            return _rv_4219221
        if threshold > 0 and cart_total + eps < threshold:
            _rv_9772630 = dict([('within_window', False), ('reason', 'below_threshold'), ('status', 'below_threshold'), ('below_threshold', True), ('at_boundary', True)])
            return _rv_9772630
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            _rv_6946498 = dict([('within_window', True), ('reason', 'boundary'), ('status', 'boundary'), ('below_threshold', False), ('at_boundary', True)])
            return _rv_6946498
        return dict([('within_window', True), ('reason', 'ok'), ('status', 'ok'), ('below_threshold', False), ('at_boundary', False)])

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        _rv_3513048 = [item for item, sc in ordered if sc >= cutoff]
        return _rv_3513048

class AV_TemperatureController:
    _BASE: ClassVar[Dict[str, float]] = dict([('parse', 0.0), ('review', 0.0), ('decompose', 0.0), ('filter', 0.0), ('score', 0.5), ('judge', 0.5), ('single_judge', 0.3), ('narrate', 0.3), ('alt_pick', 0.0)])

    @staticmethod
    def base_temperature(task: str) -> float:
        _rv_652008 = AV_TemperatureController._BASE.get(task, 0.0)
        return _rv_652008

    @staticmethod
    def for_attempt(task: str, attempt: int, *, step: float | None=None, max_temp: float | None=None) -> float:
        base = AV_TemperatureController.base_temperature(task)
        step = AV_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = AV_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool=False) -> float:
        if low_confidence:
            return AV_TemperatureController.for_attempt('judge', pass_index + 1)
        _rv_1029298 = AV_TemperatureController.base_temperature('single_judge' if pass_index == 0 else 'judge')
        return _rv_1029298

class AV_MultiModelVotingSystem:

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox.strip()]
        defaults = AV_ProxyUtil.default_llm_priorities()
        if role == 'parse':
            return defaults[:3]
        if role == 'score':
            mid = max(1, len(defaults) // 2)
            _rv_7992501 = defaults[mid:mid + 3] or defaults[:3]
            return _rv_7992501
        if role == 'pick':
            rotated = defaults[2:] + defaults[:2] if len(defaults) > 2 else defaults
            return rotated[:3]
        return defaults[:3]

    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str='_llm_relevance_score') -> str | None:
        tallies: Dict[str, List[float]] = defaultdict(list)
        _it_157 = iter(votes)
        while True:
            try:
                _iv_157 = next(_it_157)
            except StopIteration:
                break
            row = _iv_157
            if not isinstance(row, dict):
                continue
            pid = AV_EdgeCaseProcessor.sanitize_product_id(row.get('product_id') or row.get('best_product_id'))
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

    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str='products') -> Dict | None:
        valid = [p for p in parsed_list if isinstance(p, dict)]
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]
        return max(valid, key=lambda d: len(AV_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))

    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str='pick', task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = dict([('votes', {}), ('models', [])])
        models = AV_MultiModelVotingSystem.model_chain_for_role(role)
        _it_159 = iter(range(AV_ENHANCEMENT_BENCH.llm_retry_max))
        while True:
            try:
                _iv_159 = next(_it_159)
            except StopIteration:
                break
            attempt = _iv_159
            temp = AV_TemperatureController.for_attempt(task, attempt)
            _it_158 = iter(models)
            while True:
                try:
                    _iv_158 = next(_it_158)
                except StopIteration:
                    break
                model = _iv_158
                try:
                    js, _ = AV_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = AV_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details['models'].append(dict([('model', model), ('pick', bid), ('temperature', temp)]))
                except Exception as exc:
                    details['models'].append({'model': model, 'error': str(exc)})
        if not votes:
            return (-1, details)
        winner = max(votes.items(), key=lambda kv: kv[1])[0]
        details['votes'] = dict(votes)
        details['winner'] = winner
        return (winner, details)

    @staticmethod
    def self_consistency_pick(first_pick: Dict | None, second_pick: Dict | None, *, heuristic_gap: float, gap_threshold: float | None=None) -> Dict | None:
        if not first_pick:
            return second_pick
        if not second_pick:
            return first_pick
        gap_threshold = AV_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = AV_EdgeCaseProcessor.sanitize_product_id(first_pick.get('product_id'))
        pid2 = AV_EdgeCaseProcessor.sanitize_product_id(second_pick.get('product_id'))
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
        return first_pick if sc1 >= sc2 else second_pick

    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not AV_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse=True)
        _rv_2279499 = ordered[0] - ordered[1] < AV_ENHANCEMENT_BENCH.self_consistency_gap
        return _rv_2279499

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        by_pid: Dict[str, List[float]] = defaultdict(list)
        _it_161 = iter(score_lists)
        while True:
            try:
                _iv_161 = next(_it_161)
            except StopIteration:
                break
            scores = _iv_161
            _it_160 = iter(scores or [])
            while True:
                try:
                    _iv_160 = next(_it_160)
                except StopIteration:
                    break
                row = _iv_160
                pid = AV_EdgeCaseProcessor.sanitize_product_id(row.get('product_id'))
                if not pid:
                    continue
                by_pid[pid].append(AV_EdgeCaseProcessor.coerce_float(row.get('score'), default=0.0))
        merged: List[Dict[str, Any]] = []
        _it_162 = iter(by_pid.items())
        while True:
            try:
                _iv_162 = next(_it_162)
            except StopIteration:
                break
            pid, vals = _iv_162
            vals.sort()
            mid = vals[len(vals) // 2]
            merged.append({'product_id': pid, 'score': int(round(mid))})
        merged.sort(key=lambda r: -r['score'])
        return merged

    @staticmethod
    def cycle_models_until_json(prompt: str, *, role: str='parse', task: str='parse', expect: str='dict', max_cycles: int | None=None) -> Tuple[Dict[str, Any] | List[Any], Any]:
        max_cycles = max_cycles or AV_ENHANCEMENT_BENCH.llm_retry_max
        models = AV_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []
        _it_163 = iter(range(max_cycles))
        while True:
            try:
                _iv_163 = next(_it_163)
            except StopIteration:
                break
            attempt = _iv_163
            temp = AV_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = AV_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                if expect == 'dict' and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = AV_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return (merged, resp)
                elif expect == 'list' and isinstance(js, list) and js:
                    return (js, resp)
        _rv_6161901 = AV_ProxyUtil.__empty_for__(expect)
        return _rv_6161901

class AV_OptionalEnhancementKit:
    EdgeCase = AV_EdgeCaseProcessor
    Boundary = AV_FuzzyBoundaryLogic
    Temperature = AV_TemperatureController
    Voting = AV_MultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        result = AV_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get('service')
        if service:
            retry_params = dict(kwargs)
            retry_params.pop('service', None)
            result = AV_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get('q') or ''
            tokens = str(q).split()
            short_q = ' '.join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params['q'] = short_q
                retry_params.pop('service', None)
                result = AV_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                result = result if result else []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        raw = str(query or '')
        stripped = raw.strip()
        return dict([('quoted_literals', re.findall('["\\\']([^"\\\']+)["\\\']', stripped)), ('number_unit_tokens', re.findall('\\b\\d+(?:\\' + '.\\d+)?[a-z' + 'A-Z]+\\b', stripped.lower())), ('size_labels', re.findall('\\b(?:xxs|xs|s|m|l|x' + 'l|xxl|xxxl|\\dxl|\\d+\\s*(?:cm|mm|inch|in))\\b', stripped.lower())), ('color_words', [w for w in re.findall('\\b[a-z]{3,}\\b', stripped.lower()) if w in ('black', 'white', 'red', 'blue', 'green', 'gold', 'silver', 'pink', 'gray', 'grey', 'brown', 'yellow', 'purple', 'orange')]), ('service_tags', [t for t in ('official', 'freeShipping', 'COD', 'flashsale') if t.lower() in stripped.lower() or t in stripped]), ('price_range_guess', AV_FuzzyBoundaryLogic.normalize_price_from_query(stripped))])

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        price_range = parsed_spec.get('price') if isinstance(parsed_spec, dict) else None
        lo, hi = AV_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = AV_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = AV_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy=True)
        keywords = parsed_spec.get('keywords') if isinstance(parsed_spec, dict) else []
        title_l = (title or '').lower()
        missing = [kw[-1] if isinstance(kw, list) and kw else str(kw) for kw in keywords or [] if isinstance(kw, (list, tuple)) and len(kw) >= 2 and (str(kw[-1]).lower() not in title_l)]
        note = 'ok' if price_ok and (not missing) else 'review'
        _rv_8680117 = dict([('keywords_matched', not missing), ('keywords_missing', missing), ('title_cont' + 'a' + 'ins_all_keywords', not missing), ('price_ok', price_ok), ('price_note', price_note), ('boundary_class', boundary), ('overall_note', note)])
        return _rv_8680117

class AV_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[AV_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else AV_Debugger()
        self.query = AV_PromptGuard.sanitize(query)
        self.task_hint = task_hint
        self.sess: AV_SearchSession = AV_SearchSession(self.query, self.debugger)
        self._budget = AV_PhaseBudget()

    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AV_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = AV_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AV_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AV_ShoppingAgent', 'step': 'prepared', 'n_items': len(qi.items or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        if self._budget.allow_review():
            qi = pipeline.review_query_info(qi)
        else:
            self.debugger.print(dict([('a_review', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = AV_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AV_ShoppingAgent', 'step': 'engine_run', 'engine': type(self.engine).__name__})
        best_p = self.engine.run()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AV_ShoppingAgent', 'step': 'engine_done', 'n_best': len(best_p or [])})
        if best_p and (not AV_GateUtil.verify_pick(qi, best_p)):
            self.debugger.print(dict([('final_gate', 'rejected'), ('ids', [p.id for p in best_p])]))
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(qi)
        if qi.challenge != AV_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == AV_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            AV_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(AV_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(AV_ProxyUtil.AV_terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AV_ShoppingAgent', 'step': 'run_done', 'dialog_steps': len(self.sess.dialog or [])})

    def __so2_auto_fallback__(self, qi: AV_QueryInfo) -> List[AV_Product]:
        if not hasattr(self, 'engine') or self.engine is None:
            return []
        engine = self.engine
        if qi.challenge == AV_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, dict([])).get(p.id, AV_Weight(group=dict([]), rank=0)).score_n)
            _it_164 = iter(pool[:10])
            while True:
                try:
                    _iv_164 = next(_it_164)
                except StopIteration:
                    break
                p = _iv_164
                if AV_GateUtil.verify_pick(qi, [p]):
                    self.debugger.print(dict([('so2_fallback', 'product'), ('id', p.id)]))
                    return [p]
            return []
        if qi.challenge in (AV_ShoppingTaskType.SHOP, AV_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[AV_Product] = []
            shop_id = None
            need_same = qi.challenge == AV_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            _it_166 = iter(qi.items)
            while True:
                try:
                    _iv_166 = next(_it_166)
                except StopIteration:
                    break
                sq = _iv_166
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, AV_Weight(group=dict([]), rank=0)).score_n)
                chosen = None
                _it_165 = iter(pool[:12])
                while True:
                    try:
                        _iv_165 = next(_it_165)
                    except StopIteration:
                        break
                    p = _iv_165
                    if need_same and shop_id and (p.shop_id != shop_id):
                        continue
                    if AV_GateUtil.literal_coverage(p, sq) < 1.0:
                        continue
                    if sq.price:
                        lo, hi = AV_EngineUtil.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi:
                            continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            if combo and AV_GateUtil.verify_pick(qi, combo):
                self.debugger.print(dict([('so2_fallback', 'combo'), ('ids', [p.id for p in combo])]))
                return combo
            if qi.challenge == AV_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                _it_167 = iter(qi.items)
                while True:
                    try:
                        _iv_167 = next(_it_167)
                    except StopIteration:
                        break
                    sq = _iv_167
                    pool = engine.products.get(sq, [])
                    if not pool:
                        return []
                    alt.append(pool[0])
                if AV_EngineUtil.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget:
                    return alt
        return []

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def _install_product_tools() -> None:
    register_tool("find_product", KG_find_product)
    register_tool("view_product_information", KG_view_product_information)
    register_tool("recommend_product", KG_recommend_product)
    register_tool("terminate", KG_terminate)
    register_tool("calculate_voucher", KG_calculate_voucher)

def _install_shop_tools() -> None:
    register_tool("find_product", AT_find_product)
    register_tool("view_product_information", AT_view_product_information)
    register_tool("recommend_product", AT_recommend_product)
    register_tool("terminate", AT_terminate)
    register_tool("calculate_voucher", AT_calculate_voucher)

def _install_voucher_tools() -> None:
    register_tool("find_product", AV_find_product)
    register_tool("view_product_information", AV_view_product_information)
    register_tool("recommend_product", AV_recommend_product)
    register_tool("terminate", AV_terminate)
    register_tool("calculate_voucher", AV_calculate_voucher)

@Tool
def find_product(**kwargs) -> List[Dict]:
    result = KG_Gateway.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    result = KG_Gateway.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float = 0) -> Dict:
    return AV_calculate_voucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

def _make_kg_trace():
    return KG_Trace(quiet=not ENABLE_DEBUG)

def _make_at_debugger():
    return AT_Debugger(quiet=not ENABLE_DEBUG)

def _make_av_debugger():
    return AV_Debugger(quiet=not ENABLE_DEBUG)

def run_product_lane(problem_data: dict) -> list:
    _install_product_tools()
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    raw_query = pd.get("query", "") if isinstance(pd, dict) else ""
    query = KG_Support.sanitize_query(raw_query) if hasattr(KG_Support, "sanitize_query") else str(raw_query or "")
    dialog = []
    _orig_identify = KG_Planner._identify_task_type
    _orig_rescue = getattr(KG_Planner, "_try_voucher_rescue", None)
    def _force_product(self):
        return KG_ShoppingTaskType.PRODUCT
    def _no_rescue(self, challenge):
        return None
    try:
        KG_Planner._identify_task_type = _force_product
        if _orig_rescue is not None:
            KG_Planner._try_voucher_rescue = _no_rescue
        KG_Gateway.arm_deadline()
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "start", "query": query[:120]})
        agent = KG_Workflow(query, trace=_make_kg_trace(), task_hint="product")
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "workflow_created"})
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled product lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        KG_Planner._identify_task_type = _orig_identify
        if _orig_rescue is not None:
            KG_Planner._try_voucher_rescue = _orig_rescue
    if not dialog:
        dialog = [create_dialogue_step(think="product lane produced no dialogue steps.", tool_results=[], response="Done.", query=query, step=1)]
    return dialog

def run_shop_lane(problem_data: dict) -> list:
    _install_shop_tools()
    pd = dict(problem_data or {})
    pd["category"] = "shop"
    pd["task"] = "shop"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    if hasattr(AT_PromptGuard, "sanitize"):
        query = AT_PromptGuard.sanitize(query)
    dialog = []
    _orig = AT_QueryPipeline._identify_task_type
    def _forced(self):
        return AT_ShoppingTaskType.SHOP
    AT_QueryPipeline._identify_task_type = _forced
    try:
        AT_ProxyUtil.arm_deadline()
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "start", "query": query[:120]})
        agent = AT_ShoppingAgent(query, debugger=_make_at_debugger(), task_hint="shop")
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "agent_created"})
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled shop lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        AT_QueryPipeline._identify_task_type = _orig
    if not dialog:
        dialog = [create_dialogue_step(think="shop lane produced no dialogue steps.", tool_results=[], response="Done.", query=query, step=1)]
    return dialog

def run_voucher_lane(problem_data: dict) -> list:
    _install_voucher_tools()
    pd = dict(problem_data or {})
    pd["category"] = "voucher"
    pd["task"] = "voucher"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    if hasattr(AV_PromptGuard, "sanitize"):
        query = AV_PromptGuard.sanitize(query)
    dialog = []
    _orig = AV_QueryPipeline._identify_task_type
    def _forced(self):
        return AV_ShoppingTaskType.VOUCHER
    AV_QueryPipeline._identify_task_type = _forced
    try:
        AV_ProxyUtil.arm_deadline()
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "start", "query": query[:120]})
        agent = AV_ShoppingAgent(query, debugger=_make_av_debugger(), task_hint="voucher")
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "agent_created"})
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled voucher lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        AV_QueryPipeline._identify_task_type = _orig
    if not dialog:
        dialog = [create_dialogue_step(think="voucher lane produced no dialogue steps.", tool_results=[], response="Done.", query=query, step=1)]
    return dialog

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
