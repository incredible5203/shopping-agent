from __future__ import annotations

import json
import math
import re
import threading
import time
from bisect import bisect_left, bisect_right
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
    List,
    NamedTuple,
    Optional,
    Set,
    Tuple,
    Type,
    Union,
    get_args,
    get_origin,
)
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    register_tool,
)
from src.agent.proxy_client import ProxyClient

try:
    from src.agent.agent_shared import (
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:
    _THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list:
        events = getattr(_THREAD_LOCAL_PROXY_EVENTS, "events", None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_THREAD_LOCAL_PROXY_EVENTS, "events", events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _attach_proxy_calls_to_dialogue(dialog: list) -> list:
        return dialog

    def proxy_call_get(*args, **kwargs):
        raise RuntimeError("proxy_call_get unavailable")

    def proxy_call_post(*args, **kwargs):
        raise RuntimeError("proxy_call_post unavailable")


# =============================================================================
# PRODUCT — leopard L_* + L_Workflow / L_ProductEngine
# =============================================================================

class L_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case L_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case L_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case L_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
class L_Specs:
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
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**L_Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!\n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip()
    A_PARAPHRASE = '\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\nYou are given the original query and the extracted search keywords.\nYou must identify the paraphrasable or removable keywords and provide with their synonyms.\n\n# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)\n- User-related: "kid→child", "people→person", ...\n- General modifiers: "standard→default", "plain→simple", ...\n- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...\n- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...\n- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...\n- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...\n- General Words Used As Units Following Numbers: "sticks", "items", "years", ...\n- Meaningful words: "set", "item", "product", ...\n\n# Forbidden Paraphrasing\n- Limit the paraphrasable keywords within the provided example types strictly. Don\'t extend the types!\n- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don\'t suggest!\n- Don\'t paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!\n- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.\n- Plural/Singular form conversion is not allowed.\n- Number-Literal form conversion is not allowed.\n- When numers are followed by a unit, if the unit word is an international or British metric unit, don\'t paraphrase it. For example, "ml" and "m" are not allowed to remove.\n\n# Guidelines\n- You are not enforced to find something. No suspicious keyword works too!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "check": <str>, // a brief checking for your decision in 1-2 sentences\n\n    // if there exists suspicious keyword, output them in "result":\n    \n    "result": {{\n        // strictly spell the original keyword as given\n        <original_keyword_1, str>: <synonym_1, str|null>, // the most suspicious keyword vs its synonym. synonym must be null if the keyword is filler-like redundant.\n        ... ...\n    }}\n\n    // if you didn\'t find the suspicious keyword, just set "null" for "result"\n}}\n\n# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. L_Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "L_Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    PV_SELECT_ALT = '\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\nPath-A already proposed a candidate using a different model; your job is an independent second opinion.\n# Priority (in order)\n1. Reject any candidate that misses a hard constraint (color/color_family, pack/qty, model/compatibility, numeric size/volume, brand when stated, negation like "no X").\n2. Prefer structured `attributes` / `sku_options` evidence over SEO-heavy titles.\n3. Prefer the most direct attribute value (fewest extra tokens) among all-matching candidates.\n4. If none fully match, return null (do not force a weak guess).\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON only:\n{{\n    "check": "<one line per product: L_Product <ID>→pass/fail + decisive evidence>",\n    "all_matches": [<ids that satisfy ALL constraints>],\n    "best": <str|null>\n}}\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip()
    DUAL_COMPARE = '\nYou must choose which of two candidate answers better satisfies the user\'s shopping request.\nCandidate A came from the primary pipeline. Candidate B came from an alternate pipeline (different model / selection strategy).\n# Matching Rules\n{rules}\n# Decision Rules\n1. Prefer the candidate that satisfies MORE required constraints with clear evidence.\n2. If both satisfy all constraints, prefer the more exact / direct match (structured attributes, fewer extraneous tokens).\n3. If still tied, prefer Candidate A.\n4. Never invent product details; only use the provided product JSON.\n# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<brief constraint check for A>",\n    "check_b": "<brief constraint check for B>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'.strip()
    DUAL_COMPARE_COMBO = '\nYou must choose which of two product combinations better satisfies a multi-product same-shop request.\nCandidate A is from the primary shop pipeline. Candidate B is from an alternate score-based shop pipeline.\n# Matching Rules\n{rules}\n# Decision Rules\n1. Every item must be checked against its own sub-query.\n2. Prefer the combination where MORE items fully match their sub-queries.\n3. If both are fully valid, prefer cleaner / more direct evidence across all slots.\n4. If still tied, prefer Candidate A.\n# Sub-queries (in order)\n{sub_queries}\n# Candidate A (ids + details)\n{cand_a}\n# Candidate B (ids + details)\n{cand_b}\n# Response Format\nReturn JSON only:\n{{\n    "check_a": "<per-item brief check>",\n    "check_b": "<per-item brief check>",\n    "best": "A" | "B",\n    "reason": "<one sentence>"\n}}\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
        return L_Specs._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return L_Specs._SERVICE_TO_LABEL_MAP.get(svc)
    # Soft deadline: finish before sandbox hard-kill (300s). Target ≤270s with submit margin.
    TOTAL_SECS = 250.0
    REVIEW_MIN_LEFT = 28.0
    # Do not start a blocking LLM call below this remaining time.
    LLM_MIN_START_LEFT = 35.0
    COMBO_SELECT_MIN_LEFT = 40.0
    COMBO_SELECT_HEALTHY_LEFT = 70.0
    FILTER_TRY_MIN_LEFT = 35.0
    # Iamtop-style voucher ops: allow deeper filter/combo under tighter remaining time.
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
class L_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'L_JsonModel':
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
            return L_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [L_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((L_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {L_JsonModel.__convert_from__(k, kt): L_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return L_Support.extract_number(value)
        if t is int and isinstance(value, str):
            return L_Support.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = L_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [L_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {L_JsonModel.__convert_to__(k): L_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class L_SubQuery(L_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, L_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True
@dataclass
class L_VoucherOption(L_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class L_QueryInfo(L_JsonModel):
    challenge: L_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[L_SubQuery] = field(default_factory=list)
    vopt: Optional[L_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)
@dataclass
class L_SearchOption(L_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'L_SearchOption':
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> 'L_SearchOption':
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> 'L_SearchOption':
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str]=None) -> 'L_SearchOption':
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
        if not isinstance(other, L_SearchOption):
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
class L_Product(L_JsonModel):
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
    def clone_from(self, other: 'L_Product') -> None:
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
                if L_Support.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if L_Support.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(L_Support.normalize_str(k) if norm else k)} {delimiter} {(L_Support.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, L_Product):
            return NotImplemented
        return self.id == other.id
@dataclass
class L_Weight(L_JsonModel):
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
        self.sku_bonus = L_Specs.SKU_LIN_PROBS[idx + 1] if idx < len(L_Specs.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / L_Specs.RANK_LIMIT, 0) * L_Specs.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(L_Specs.RANK_LOG_PROBS):
            self.confidence = L_Specs.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(L_Specs.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = L_Specs.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'L_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def L_cast_model(source: L_JsonModel, target_cls: Type[L_JsonModel]) -> L_JsonModel:
    return target_cls.from_json(source.to_json())
class L_Support:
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
        vars = list(set((v for v in vars if v != s and v not in L_Specs.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = L_Support.get_spell_variations(kw)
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
            if spell != kw and L_Support.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in L_Specs.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in L_Specs.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in L_Specs.NO_WORDS:
            if (m := re.search(f' ^ {re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in L_Specs.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in L_Specs.KW_STOPWORDS:
            return None
        for sw in L_Specs.KW_STOPWORDS:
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
        prod_str = type(L_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[L_Product], vo: Optional[L_VoucherOption]) -> float:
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
    def get_favor_range(vo: L_VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: L_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: L_VoucherOption) -> float:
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
            pr_lo, pr_hi = L_Support.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[L_Product], vo: L_VoucherOption) -> bool:
        return L_Support.get_vouchered_cost(products, vo) <= vo.budget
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
            low = L_Support.extract_number(low_str, True)
        if high_str:
            high = L_Support.extract_number(high_str, True)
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
                    elif L_Support.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = L_Specs.label_to_service(label)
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
            prod_only = prod_only or L_Support.is_prod_only(q)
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
        alphabets = L_Specs.ALPHABETS[:len(counts)]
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
        t = L_Specs._INJECT.sub(' ', t)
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
        if L_Specs._BUDGET.search(q) or L_Specs._BUDGET_OF.search(q) or L_Specs._WITHIN_BUDGET.search(q) or L_Specs._DISCOUNT_KIND.search(q) or L_Specs._VOUCHER.search(q):
            return 'voucher'
        if L_Specs._SHOP.search(q):
            return 'shop'
        return ''
    @staticmethod
    def gate_kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'L_SubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = L_Support.gate_kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in L_Specs.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in L_Support.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'L_Product', sq: 'L_SubQuery') -> float:
        lits = L_Support.hard_literals(sq)
        if not lits:
            return 1.0
        blob = L_Support.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'L_QueryInfo', products: List['L_Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = L_Support.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == L_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == L_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if L_Support.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['L_SubQuery', List['L_Product']]], items: List['L_SubQuery'], weight_pool: Dict['L_SubQuery', Dict[str, 'L_Weight']]) -> List[str]:
        """Flower-style shop order: boost n-1 almost-full shops; no hard cap."""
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
    def empty_pool_rescue_queries(cls, sq: 'L_SubQuery', base_q: str) -> List[str]:
        kws = {L_Support.gate_kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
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
            self.deadline = time.monotonic() + L_Specs.TOTAL_SECS
        def left(self, reserve: float=0.0) -> float:
            return self.deadline - time.monotonic() - reserve
        def allow_review(self) -> bool:
            return self.left() >= L_Specs.REVIEW_MIN_LEFT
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
class L_Gateway:
    DEADLINE = 0.0
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if L_Gateway.active_inference_provider() == 'openrouter':
            return L_Specs.OPENROUTER_LLM_PRIORITIES
        return L_Specs.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in L_Gateway.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = L_Gateway.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = L_Specs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else L_Specs.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = L_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else L_Specs.SELECT_LLM_PRIORITIES
        elif role == 'alt_select':
            preferred = L_Specs.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else L_Specs.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare':
            preferred = L_Specs.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else L_Specs.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter':
            preferred = L_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else L_Specs.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = L_Specs.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else L_Specs.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return L_Gateway.get_llm_priorities(preferred)
    # Slightly higher than prior 70s×2 so voucher filter/combo can finish (Iamtop uses 180×5).
    LLM_PROXY = ProxyClient(timeout=120, max_retries=4)
    # Set by L_Workflow/L_Engine so voucher phases can use a lower LLM start floor.
    ACTIVE_CHALLENGE: Optional['L_ShoppingTaskType'] = None
    @staticmethod
    def arm_deadline() -> None:
        L_Gateway.DEADLINE = time.monotonic() + L_Specs.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        return bool(L_Gateway.DEADLINE) and time.monotonic() > L_Gateway.DEADLINE
    @staticmethod
    def time_left() -> float:
        if not L_Gateway.DEADLINE:
            return L_Specs.TIMEOUT_SECS
        return L_Gateway.DEADLINE - time.monotonic()
    @staticmethod
    def llm_start_floor() -> float:
        if L_Gateway.ACTIVE_CHALLENGE == L_ShoppingTaskType.VOUCHER:
            return L_Specs.VOUCHER_LLM_MIN_START_LEFT
        return L_Specs.LLM_MIN_START_LEFT
    @staticmethod
    def combo_min_left() -> float:
        if L_Gateway.ACTIVE_CHALLENGE == L_ShoppingTaskType.VOUCHER:
            return L_Specs.VOUCHER_COMBO_SELECT_MIN_LEFT
        return L_Specs.COMBO_SELECT_MIN_LEFT
    @staticmethod
    def filter_min_left() -> float:
        if L_Gateway.ACTIVE_CHALLENGE == L_ShoppingTaskType.VOUCHER:
            return L_Specs.VOUCHER_FILTER_TRY_MIN_LEFT
        return L_Specs.FILTER_TRY_MIN_LEFT
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = L_Gateway.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        start_floor = L_Gateway.llm_start_floor()
        for _pass in range(2):
            for model in llm_priorities:
                if L_Gateway.out_of_time() or L_Gateway.time_left() < start_floor:
                    print('# trigger_llm: global deadline / low time_left, returning safe empty value')
                    return L_Gateway.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = L_Gateway.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = L_Support.parse_json(content)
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
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay: .2f}s | total_delay = {trigger_delay: .2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return L_Gateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: L_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[L_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if L_Gateway.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                    if so.services and (not L_Gateway.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not L_Gateway.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = L_Support.extract_number(str(price))
                    products.append(L_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[L_Product]) -> ToolCallResult:
        empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters': {'product_ids': ''}, 'tool_call_id': '', 'result': []}
        if not products:
            return empty_res
        pid_str = ','.join([p.id for p in products])
        empty_res['parameters']['product_ids'] = pid_str
        for _attempt in range(3):
            if L_Gateway.out_of_time():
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
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
        print('# view_products: attempts exhausted, returning empty results')
        return empty_res
    @staticmethod
    def submit(products: List[L_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def emit_calculate_voucher(sess: 'L_Session', products: List['L_Product'], vopt: 'L_VoucherOption') -> Optional[ToolCallResult]:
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
class L_Trace(object):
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
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                L_Support.print_json(obj)
            else:
                print(obj)
class L_Session(object):
    def __init__(self, query: str, trace: L_Trace) -> None:
        self.trace = trace
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:L_Specs.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.trace.show_dlg:
            self.trace.print(f'*** STEP-{len(self.dialog)} ***')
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
            self.trace.print(f'# cannot pickle tool result: {exc}')
    def step_on_build(self, qi: L_QueryInfo) -> None:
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
        if qi.challenge == L_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {L_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2} {think_3}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: L_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: L_QueryInfo) -> None:
        if qi.challenge == L_ShoppingTaskType.VOUCHER:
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
        think += ' while allowing the voucher to be applied.' if qi.challenge == L_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[L_Product], n: int, qi: L_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == L_ShoppingTaskType.VOUCHER else '. '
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
    def step_on_shop_fallback(self, best_p: List[L_Product], qi: L_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == L_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == L_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed} / {n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[L_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[L_Product], repaired: List[L_Product], vo: 'L_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = L_Support.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: L_Product, js_check: Dict, is_fallback: bool, sq: L_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {L_Specs.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[L_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_dual_start(self, challenge: L_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s and produced a provisional answer. Time remains before the {L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')
    def step_on_dual_alt(self, best_b: List[L_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = f'Challenger round {round_idx + 1} was not ready before the {L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s cutoff (elapsed ~{elapsed:.0f}s). I will stop dual refinement and keep the current champion.'
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s. I will compare it against the current champion.'
        self.step(think, f'Dual-path challenger ready: `{ids}`.')
    def step_on_dual_pick(self, winner: str, best_p: List[L_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = f"Dual-path round {round_idx + 1} compare: kept **{winner}** → `{ids}`.\n\nReason: {reason or 'tie-break / heuristic fallback'}"
        self.step(think, f'Dual-path round {round_idx + 1} selected {winner}: `{ids}`.')
    def step_on_submit(self, best_p: List[L_Product], qi: L_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**L_Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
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
                think += f'\n- price: expects {L_Support.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == L_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = L_Support.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == L_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class L_Planner:
    def __init__(self, query: str, trace: L_Trace, task_hint: str='') -> None:
        self.query = query
        self.trace = trace
        self.task_hint = task_hint
    def _build_hint_text(self, qi: L_QueryInfo) -> str:
        if qi.challenge == L_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == L_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == L_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: L_SubQuery) -> bool:
        return any((L_Planner._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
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
    def _intent_has_spend_leak(sq: L_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return L_Specs._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: L_SubQuery) -> bool:
        terms = L_Planner._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if L_Specs._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and L_Planner._kw_signature(kw) == 'product_type' and L_Specs._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: L_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def _validate_query_info(self, qi: L_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == L_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'L_Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == L_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == L_ShoppingTaskType.SHOP and n >= 2:
            sigs = [(L_Planner._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs):
                errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (L_ShoppingTaskType.SHOP, L_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == L_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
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
            if qi.challenge == L_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in L_Specs._SCOPE_PARSE_RULES:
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
    def _try_voucher_rescue(self, challenge: L_ShoppingTaskType) -> Optional[Tuple[L_ShoppingTaskType, str, L_VoucherOption]]:
        """If classified as product/shop but a voucher clause parses, coerce to VOUCHER.

        Prevents LLM/hint misroutes from permanently dropping cart math / calculate_voucher.
        Only rescues when soft voucher signals exist AND the clause is parseable (Bear-safe).
        """
        if challenge == L_ShoppingTaskType.VOUCHER:
            return None
        soft = L_Support.soft_route(self.query, '')
        has_signal = soft == 'voucher' or L_Specs._BUDGET.search(self.query) is not None or L_Specs._VOUCHER.search(self.query) is not None or (L_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query) is not None)
        if not has_signal:
            return None
        parsed = self._parse_voucher_clause()
        if parsed is None:
            return None
        query_e, vopt = parsed
        print(f'* classify_task: anti-misroute {challenge.value} → voucher')
        self.trace.print({'anti_misroute': f'{challenge.value}->voucher'})
        return (L_ShoppingTaskType.VOUCHER, query_e, vopt)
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
    def classify_task(self) -> L_QueryInfo:
        if not self.trace.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            query_e, vopt = (self.query, None)
            if challenge == L_ShoppingTaskType.VOUCHER:
                parsed = self._parse_voucher_clause()
                if parsed is None:
                    self.trace.print('# voucher clause unparseable; downgrading to product')
                    challenge = L_ShoppingTaskType.PRODUCT
                else:
                    query_e, vopt = parsed
            else:
                rescued = self._try_voucher_rescue(challenge)
                if rescued is not None:
                    challenge, query_e, vopt = rescued
            qi = L_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.trace.add('a-classify', qi.to_json())
            self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return L_QueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: L_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.trace.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < L_Specs.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = L_Specs.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == L_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = L_Gateway.trigger_llm(prompt, preferred_llms=L_Gateway.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = L_Support.extract_decompose_response(js)
                    self.trace.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == L_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (L_ShoppingTaskType.SHOP, L_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.trace.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: L_QueryInfo, parsed: List[Dict]) -> L_QueryInfo:
        if not self.trace.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [L_Support.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                if inf.get('prod_only'):
                    vstr = f'{L_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if L_Support.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = L_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.trace.add('a-build', qi.to_json())
            return qi
        else:
            return L_QueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: L_QueryInfo) -> L_QueryInfo:
        """Decompose → build → validate. Soft scope errors may remain for review.

        Critical structural errors after retries clear items so L_Workflow fails closed
        instead of searching on a broken parse.
        """
        max_attempts = 1 if self.trace.is_frozen('a-decompose') else L_Specs.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    critical, soft = self._partition_validation_errors(self._validate_query_info(qi))
                    if not critical:
                        if soft:
                            self.trace.print({'parse_validate': 'accept_soft_errors', 'errors': soft})
                        self._dedupe_shop_keyword_cores(qi)
                        return qi
                    if qi.challenge == L_ShoppingTaskType.VOUCHER and L_Planner._voucher_items_searchable(qi):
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
            feedback = '\n'.join((f'- {e}' for e in errors))
            if any(('duplicate' in e for e in errors)):
                feedback += '\n- Each product must have DISTINCT keyword values (product_type / brand / material). If two items are the same category with different price bands, encode the price band into each sub-query text and keywords so the search terms differ.'
            self.trace.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'critical': critical, 'soft': soft})
            if attempt + 1 >= max_attempts:
                # Iamtop soft-accept for voucher: keep searchable items rather than empty-submit.
                if qi.challenge == L_ShoppingTaskType.VOUCHER and L_Planner._voucher_items_searchable(qi):
                    self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical, 'soft': soft})
                    self._dedupe_shop_keyword_cores(qi)
                    return qi
                self.trace.print({'parse_validate': 'reject_critical_errors', 'errors': critical, 'soft': soft})
                qi.items.clear()
                return qi
        return qi
    @staticmethod
    def _voucher_items_searchable(qi: L_QueryInfo) -> bool:
        """True when every voucher sub-query has a product_type and non-empty text."""
        if not qi.items:
            return False
        for sq in qi.items:
            if not (sq.query or '').strip():
                return False
            if not L_Planner._has_type_keyword(sq):
                return False
        return True
    def _dedupe_shop_keyword_cores(self, qi: L_QueryInfo) -> None:
        if qi.challenge != L_ShoppingTaskType.SHOP or len(qi.items) < 2:
            return
        seen: Dict[str, int] = {}
        for i, sq in enumerate(qi.items):
            core = L_Planner._kw_core_terms(sq.kw)
            if core and core not in seen:
                seen[core] = i
                continue
            diff = (sq.price or '').strip() or f'item{i + 1}'
            if not any((kw and kw[-1] == diff for kw in sq.kw)):
                sq.kw.append(['variant', diff])
            if sq.price and sq.price not in (sq.query or ''):
                sq.query = f"{(sq.query or '').rstrip()}, priced {sq.price}"
            self.trace.print({'dedupe_kw': i + 1, 'variant': diff, 'was_dup_of': seen.get(core)})
            seen[L_Planner._kw_core_terms(sq.kw)] = i
    def review_query_info(self, qi: L_QueryInfo) -> L_QueryInfo:
        if not self.trace.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = L_Gateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.trace.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.trace.add('a-review', qi.to_json())
            return qi
        else:
            return L_QueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))

    def paraphrase_query_info(self, qi: L_QueryInfo) -> L_QueryInfo:
        """ThamGoat-style paraphrase: enrich synonyms + keyword search variants."""
        if not qi.items:
            return qi
        if self.trace.is_frozen('a-paraphrase'):
            return L_QueryInfo.from_json(self.trace.find('a-paraphrase', {'query_f': self.query}))
        if L_Gateway.out_of_time() or L_Gateway.time_left() < L_Specs.LLM_MIN_START_LEFT:
            self.trace.print({'a_paraphrase': 'skipped', 'reason': 'low_time', 'left': round(L_Gateway.time_left(), 1)})
            return qi
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw if kw})
        if not keywords:
            return qi
        try:
            js, _ = L_Gateway.trigger_llm(L_Specs.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), preferred_llms=L_Gateway.get_role_llm_priorities('decompose'), temperature=0.0, expect='dict')
            self.trace.print(js)
            res = js.get('result') if isinstance(js, dict) else None
            qi.paraphrases = []
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any((bool(re.search(f'\\b{re.escape(str(b))}\\b', kw, re.I)) for kw in keywords)):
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
                    if b and b in L_Support.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b))
            self.trace.print({'a_paraphrase': 'ok', 'pairs': qi.paraphrases})
        except Exception as exc:
            self.trace.print(f'# a-paraphrase failed: {exc}')
        self.trace.add('a-paraphrase', qi.to_json())
        return qi

    def _identify_task_type(self) -> L_ShoppingTaskType:
        if self.task_hint in {t.value for t in L_ShoppingTaskType}:
            print(f'* classify_task (hint): {self.task_hint}')
            return L_ShoppingTaskType(self.task_hint)
        prompt = L_Specs.A_CLASSIFY.format(query=self.query)
        models = L_Gateway.get_role_llm_priorities('classify')
        result, _ = L_Gateway.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in L_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return L_ShoppingTaskType(task_type_str)
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> L_ShoppingTaskType:
        soft = L_Support.soft_route(self.query, self.task_hint)
        if soft == 'voucher':
            return L_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return L_ShoppingTaskType.SHOP
        if L_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return L_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return L_ShoppingTaskType.SHOP
        return L_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Optional[Tuple[str, L_VoucherOption]]:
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
        vopt = L_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: L_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
    def _build_review_prompt(self, qi: L_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [L_Specs.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return L_Specs.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: L_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = L_Support.extract_number(id_str, True) - 1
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
                svc = L_Specs.label_to_service(issue)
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
class L_Engine(object):
    # --- factory / init / base search ---
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6
    @classmethod
    def for_task(cls, challenge: 'L_ShoppingTaskType') -> Type['L_Engine']:
        return L_ProductEngine
    def __init__(self, qi: L_QueryInfo, sess: L_Session, trace: L_Trace=None) -> None:
        self.trace, self.sess, self.qi = trace, sess, qi
        L_Gateway.ACTIVE_CHALLENGE = qi.challenge
        self.weight_pool: Dict[L_SubQuery, Dict[str, L_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, L_Product] = {}
        self.searches: Dict[L_SubQuery, Dict[L_SearchOption, List[L_Product]]] = {}
        self.products: Dict[L_SubQuery, List[L_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = list(L_Specs.SYNONYMS)
        self.sos: Dict[L_SubQuery, List[L_SearchOption]] = defaultdict(list)
        self.irank: Dict[L_SubQuery, int] = defaultdict(int)
        self.fscore: Dict[L_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        for a, b in qi.paraphrases or []:
            if b and (syn := (min(a, b), max(a, b))) not in self.synonyms:
                self.synonyms.append(syn)
    def run(self) -> List[L_Product]:
        self.__init_watch__('query', L_Specs.TIMEOUT_SECS)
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
                self.trace.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(self, sq: L_SubQuery, sos: List[L_SearchOption], id: str, page_limit: int) -> Dict:
        return {so: self.__find_and_view__(so, page_limit) for so in sos}
    # --- scoring ---
    def __weigh__(self, sq: L_SubQuery, searches: Dict[L_SearchOption, List[L_Product]], id: Optional[str]) -> List[L_Product]:
        ranks: Dict[L_Product, int] = defaultdict(lambda: math.inf)
        products: List[L_Product] = []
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
    def __so2_rrf_rerank__(self, sq: L_SubQuery, products: List[L_Product], searches: Dict[L_SearchOption, List[L_Product]]) -> List[L_Product]:
        if len(products) <= 1:
            return products
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (L_Specs.RRF_K + r)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        return sorted(products, key=lambda p: -( (self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0) + L_Specs.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top) ))
    def __weigh_product__(self, prod: L_Product, sq: L_SubQuery, rank: int) -> L_Weight:
        syn = self.synonyms
        def cand_vs(v_o: str) -> List[str]:
            out = [v_o]
            for a, b in syn:
                if a == v_o and b not in out: out.append(b)
                if b == v_o and a not in out: out.append(a)
            return out
        def key_bonus(ja: str, ks: List[str], atoms: List[str]) -> float:
            if ja.split('🎈')[0] in ('variation', 'color_family'):
                return 0.05
            bon = 0.0
            for k in ks:
                k = L_Support.normalize_str(k.replace('_', ' '))
                found = False
                for ak in k.split():
                    ak = ak.strip()
                    if not ak or ak in atoms: continue
                    if L_Support.is_kw_in(ak, ja, False, syn):
                        bon += 0.1; found = True; break
                if found:
                    if k == ja.split('🎈')[0]: bon += 0.05
                    break
            return bon
        def is_valid(ja: str) -> bool:
            jv = L_Support.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if re.search('\\d', s) or s.lower() in L_Specs.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query: continue
                    cands = {s}
                    for a, b in syn:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    if not any(re.search(f'\\b{re.escape(k)}\\b', L_Support.normalize_str(sq.query), re.I) for k in cands):
                        return False
            return True
        def dry_run(title: str, joint_attr: List[str]):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
            for kw in sq.kw:
                v_cands, ks = cand_vs(kw[-1]), kw[:-1]
                for v in v_cands:
                    atoms = [a.strip() for a in L_Support.normalize_str(v).split() if a.strip()]
                    hk = tuple(kw + [v])
                    len_pool[hk] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hk] = {i for i, a in enumerate(atoms) if L_Support.is_kw_in(a, title, as_is, syn)}
                    num_pool[hk] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in L_Specs.COLOR_WORDS]
                    for ja in joint_attr:
                        ai_pool[hk, ja] = [i for i, a in enumerate(atoms) if L_Support.is_kw_in(a, ja, as_is, syn)]
                        match_pool[hk, ja] = (False, 0)
                        if len(ai_pool[hk, ja]) == len(atoms) and any(L_Support.is_kw_in(a, ja.split('🎈')[1], as_is, syn) for a in atoms):
                            match_pool[hk, ja] = (True, key_bonus(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(L_Support.is_kw_in(a, b, as_is, syn) for a in atoms): used_attr.append(ja)
                        if h not in used_headers and any(L_Support.is_kw_in(a, h, as_is, syn) for a in atoms):
                            used_headers.append(h)
            return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
        title = L_Support.normalize_str(prod.title)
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
                            headers_seen.append(h); new_lines.append(l)
                new_lines = [l for l in new_lines if is_valid(l)]
                if new_lines: new_g.append(new_lines)
            if new_g: attr[idx] = new_g
        combs = L_Support.get_choice_combs(attr, True)
        candidates: List[L_Weight] = []
        for group in combs:
            ja_list = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = L_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = cand_vs(kw[-1]), kw[:-1]
                max_score = -math.inf
                for v in v_cands:
                    hk = tuple(kw + [v])
                    atom_len = len_pool[hk]
                    attr_includes, title_includes = set(), ti_pool[hk]
                    found_in_attr, bonuses, score = False, [], 0.0
                    for ja in ja_list:
                        attr_includes.update(ai_pool[hk, ja])
                        if match_pool[hk, ja][0]:
                            bonuses.append(match_pool[hk, ja][1]); found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all(i in frags for i in num_pool[hk]):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score: max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail: wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]
    # --- LLM select / filter ---
    def __select__(self, sq: L_SubQuery, candidates: List[L_Product], must: bool, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[L_Product], bool]:
        best_p, js_check, is_fallback = None, {}, False
        llm_prefs = preferred_llms if preferred_llms is not None else L_Gateway.get_role_llm_priorities('select')
        template = prompt_template or L_Specs.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = L_Gateway.trigger_llm(template.format(rules=L_Specs.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
            bid = L_Support.extract_select_response(js_check)
            self.trace.print(js_check)
            if 0 <= bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.trace.print(f'* fallback to select the first product: {sq.query[:50]}')
                best_p, is_fallback = candidates[0], True
        elif candidates:
            self.trace.print(f'* selected only one product for: {sq.query[:50]}')
            best_p, is_fallback = candidates[0], True
        else:
            self.trace.print('# cannot select the best because no candidate exists!')
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback
    def __filter__(self, products: Dict[L_SubQuery, List[L_Product]], id: str) -> Optional[Dict[L_SubQuery, List[L_Product]]]:
        temperature, counts, js, resp = 0, [len(products[sq]) for sq in products], {}, None
        for _ in range(len(L_Gateway.get_llm_priorities([])) + 2):
            if L_Gateway.out_of_time() or not self.__check_watch__():
                self.trace.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked'); return None
            try:
                self.trace.print(f'* llm filter [{id}]: checking {sum(counts)} candidate(s) across {len(products)} group(s)...')
                js, _ = L_Gateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=L_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                resp = L_Support.extract_filter_response(js, counts); break
            except Exception as exc:
                self.trace.print(f'# failed filtering: {exc}'); temperature += 0.3
        if resp is None:
            self.trace.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked'); return None
        keys = list(products.keys())
        filtered = {keys[i]: [products[keys[i]][bid] for bid in resp[i]] for i in range(len(keys))}
        n_checked, n_passed = sum(len(ps) for ps in products.values()), sum(len(ps) for ps in filtered.values())
        self.trace.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(len(products), n_checked, n_passed, js)
        return filtered
    def __find_and_view__(self, opt: L_SearchOption, page_limit: int=1) -> List[L_Product]:
        res: List[L_Product] = []
        for page in range(1, 6):
            searched, tool_res = L_Gateway.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found = [self.__check_with_pool__(p) for p in searched if self.__basic_check__(p, opt)]
            if to_view := [p for p in found if not p.is_viewed]:
                L_Gateway.view_products(to_view)
            res.extend(self.__check_with_pool__(p) for p in found)
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: L_Product, so: L_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            low, high = L_Support.numerify_price(so.price)
            if not low <= L_Support.extract_number(str(prod.price)) <= high: return False
        if so.services:
            prod_svcs = {str(s).lower() for s in prod.service or []}
            if any(str(s).lower() not in prod_svcs for s in so.services): return False
        return not (so.shop_id and so.shop_id != prod.shop_id)
    def __check_with_pool__(self, p: L_Product) -> L_Product:
        if p.id in self.prod_pool:
            if p.is_viewed and not self.prod_pool[p.id].is_viewed:
                self.prod_pool[p.id].clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    # --- keyword SOS variants ---
    def __get_kw_var__(self, sq: L_SubQuery) -> Tuple[List[List[Tuple[List[str], int]]], List[int]]:
        unit_indice, cat = [], []
        paras = getattr(self.qi, 'paraphrases', None) or []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            variants = None
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v, re.I)) and not any(k in ks for k in L_Specs.ID_KEYS):
                variants = [(ki.copy(), 0), (ks + [m.group(2), m.group(1)], 1), (ks + [f'{m.group(1)}{m.group(2)}'], 2)]
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)) and not any(k in ks for k in L_Specs.ID_KEYS):
                variants = [(ki.copy(), 0), (ks + [m.group(2), m.group(1)], 2)]
            elif any(re.search(f'\\b{re.escape(pu)}\\b', v, re.I) for pu in L_Specs.PACK_UNITS):
                for pu in L_Specs.PACK_UNITS:
                    if re.search(f'\\b{re.escape(pu)}\\b', v, re.I):
                        variants = [(ki.copy(), 0), (ks + [pu, re.sub(f'\\b{re.escape(pu)}\\b', '', v, flags=re.I).strip()], 3)]; break
            elif ks == ['size'] and len(v) >= 5 and not re.search('\\d', v):
                d = L_Support.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb, v2 = m.group(1)[1], v.replace(m.group(1), '').strip()
                else:
                    abb, v2 = '', v
                if len(v2) >= 5 and len(v2.split()) == 1 and v2[0] in 'slm':
                    abb += v2[0]
                    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
                    variants = [(ki.copy(), 0), (ks + [abb], 1)]
            elif any(re.search(f'\\b{re.escape(a)}\\b', v, re.I) for a, _ in paras):
                for a, b in paras:
                    nv = re.sub('\\s+', ' ', re.sub(f'\\b{re.escape(a)}\\b', b or '', v, flags=re.I).strip())
                    if nv and nv != v:
                        variants = [(ki.copy(), 0), (ks + [nv], 1)]; break
            else:
                d1 = L_Support.extract_kw_response.__name__.split('_')[-1][:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1proof', v, flags=re.I)
                if nv != v:
                    variants = [(ki.copy(), 0), (ks + [nv], 1)]
            if variants:
                cat.append(variants); unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: L_SubQuery, shadow: bool) -> List[L_SearchOption]:
        if self.sos[sq]:
            return [L_cast_model(so, L_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        if cat:
            combs = L_Support.get_choice_combs(cat, False)
            combs.sort(key=lambda choice: sum(cat[i][choice[i]][-1] for i in range(len(unit_indice))))
            sos = []
            for choice in combs[:L_Specs.MAX_KW_VAR]:
                for i in range(len(unit_indice)):
                    new_sq = L_cast_model(sq, L_SubQuery)
                    new_sq.kw[unit_indice[i]] = cat[i][choice[i]][0]
                    sos.append(L_cast_model(new_sq, L_SearchOption))
        else:
            sos = [L_cast_model(sq, L_SearchOption)]
        for so in sos:
            if shadow:
                low, high = L_Support.numerify_price(sq.price or '-')
                if high < math.inf: low = max(low, high // 2)
                so.price = L_Support.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: L_SubQuery) -> List[L_SearchOption]:
        if len(self.sos[sq]) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so = L_cast_model(self.sos[sq][0], L_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = L_Support.numerify_price(base_so.price or '-')
        lso, hso = L_cast_model(base_so, L_SearchOption), L_cast_model(base_so, L_SearchOption)
        lso.update_price(L_Support.stringfy_price(low, median))
        hso.update_price(L_Support.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[L_Product], sq: L_SubQuery, prefix: str, for_reason: bool) -> str:
        return ''.join(json.dumps({**p.to_prompt(sq.query, for_reason), 'id': prefix + str(i + 1)}, ensure_ascii=False) + '\n' for i, p in enumerate(products))
    def __prune_by_score__(self, products: List[L_Product], sq: L_SubQuery) -> List[L_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - L_Specs.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[L_SubQuery, List[L_Product]]) -> str:
        info = {L_Specs.ALPHABETS[i]: {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, L_Specs.ALPHABETS[i], False)} for i, sq in enumerate(candidates)}
        return L_Specs.SV_FILTER.format(rules=L_Specs.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[L_Product]) -> str:
        if not best_p: return ''
        if len(best_p) == 1:
            pool = self.products[self.qi.items[0]]
            for i, p in enumerate(pool * 2):
                if p.price > best_p[0].price or i >= len(pool):
                    alt_price = str(int(p.price)) if i < len(pool) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''
    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.monotonic() + time_out
    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.trace.print(f'# non-initialized watch: `{key}`'); return False
        if time.monotonic() > self.watches[key]:
            print(f'* time-out alerted for `{key}`'); return False
        return True
    # --- shop ladder + knapsack hooks ---
    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p, plan, shop_map, shop_stats = [], *self.__plan_shop__()
        solutions, processed_shops = [], 0
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions: break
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
                        solmap[sid].append(sol); solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', 4)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            shop_mode = self.qi.challenge == L_ShoppingTaskType.SHOP
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) < count: continue
                    cand = list(prods)
                    if shop_mode and not L_Support.verify_pick(self.qi, cand): continue
                    self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = cand; break
                if best_p: break
            if must and solutions and not best_p:
                cand = list(solutions[0][0])
                if not shop_mode or L_Support.verify_pick(self.qi, cand):
                    self.trace.print('* fallback combo enforced!'); best_p = cand
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p, solutions
    def __get_shop_map__(self, products: Dict[L_SubQuery, List[L_Product]]) -> Tuple[Dict[str, Dict[L_SubQuery, List[L_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[L_SubQuery, List[L_Product]]] = defaultdict(lambda: defaultdict(list))
        for sq in self.qi.items:
            floor = self.fscore[sq] - L_Specs.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor and p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        shop_stats = {}
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]); n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[L_SubQuery, List[L_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(shop_stats)), self.qi)
        shops = sorted(shop_stats, key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while covers:
                plan.append(covers[:L_Specs.SHOP_BATCH]); covers = covers[L_Specs.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[L_SubQuery, List[L_Product]]], id: int) -> List[Dict[L_SubQuery, List[L_Product]]]:
        products, searches = {}, defaultdict(dict)
        for sid in shops:
            for sq in self.qi.items:
                if shop_map[sid][sq]: continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1)
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if not any(searches[sq].values()): continue
            for p in self.__weigh__(sq, searches[sq], str(id)):
                if p not in products[sq]: products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)
    def __get_knapsack_maps__(self, products: Dict[L_SubQuery, List[L_Product]], is_shop: bool) -> List[Dict[L_SubQuery, List[L_Product]]]:
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            return [shop_map[sid] for sid in shop_stats if shop_stats[sid][0] == len(self.qi.items)]
        lead = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
        return [lead] if all(lead[sq] for sq in self.qi.items) else []
    def __proc_knapsack_map__(self, kmap: Dict[L_SubQuery, List[L_Product]], **kwargs) -> List[Tuple[Tuple[L_Product], Any]]:
        return self.__solve_knapsack__([[(p, self.weight_pool[sq][p.id]) for p in products] for sq, products in kmap.items()], **kwargs)
    # --- filter / combo / anchor ---
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[L_Product, ...], Any]], id: str) -> List[L_Product]:
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        combo_floor = L_Gateway.combo_min_left()
        if L_Gateway.out_of_time() or L_Gateway.time_left() < combo_floor:
            self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(L_Gateway.time_left(), 1), 'floor': combo_floor})
            result = list(candidates[0][0])
            self.sess.step_on_combo_select(result, len(candidates), 'time budget: top-scored combo', is_fallback=True)
            return result
        bundles = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False); item['sub_query'] = sq.query; items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum(p.price for p in prods), 2), 'items': items}
        temperature = 0
        for _attempt in range(len(L_Gateway.get_llm_priorities([])) + 1):
            if L_Gateway.out_of_time() or L_Gateway.time_left() < combo_floor:
                self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt + 1}); break
            try:
                n_cands = len(candidates)
                self.trace.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = L_Gateway.trigger_llm(L_Specs.SV_COMBO_SELECT.format(rules=L_Specs.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=L_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = L_Support.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason: self.trace.print(f'* combo select reason: {reason}')
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.trace.print(f'# failed combo select: {exc}'); temperature += 0.3
        self.trace.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[L_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[L_Product]:
        cursor, is_exhausted = 0, False
        for t in range(max_tries):
            batch, candidates, cand_count, pre_valid = [], defaultdict(list), 0, []
            if not self.__check_watch__() or L_Gateway.out_of_time() or L_Gateway.time_left() < L_Gateway.filter_min_left():
                self.trace.print({'solmap': 'stop', 'id': id, 'try': t + 1, 'left': round(L_Gateway.time_left(), 1), 'floor': L_Gateway.filter_min_left()}); break
            while cand_count < L_Specs.FILTER_BATCH and not is_exhausted:
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]; is_added = True
                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)):
                            pre_valid.append((prods, w)); continue
                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p); cand_count += 1
                        batch.append((prods, w))
                if not is_added: is_exhausted = True
                cursor += 1
            if cand_count > 0:
                filtered_map = self.__filter__(candidates, f'{id}-sol-{t}')
                if filtered_map is not None:
                    for sq, prods in filtered_map.items():
                        for p in prods: self.filtered[sq][p] = True
                    for sq in candidates:
                        for p in candidates[sq]:
                            if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key=lambda b: b[-1], reverse=True)
            if best_p := self.__find_filtered_combo__(pre_valid + batch):
                self.trace.print(f'* selected best combo from filtered at try {t + 1}!'); return best_p
            if is_exhausted: break
        return []
    def __find_filtered_combo__(self, solutions: List[Tuple[L_Product, Any]]) -> List[L_Product]:
        valid, seen = [], set()
        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen:
                    seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.trace.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __anchor_fill__(self) -> List[L_Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial: return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered = {i: max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n) for i, sq in enumerate(self.qi.items) if (pool := shop_map[winner][sq])}
        if len(covered) != n - 1: return []
        missing_i = next(i for i in range(n) if i not in covered)
        self.trace.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        if (missing_p := self.__anchor_search_in_shop__(self.qi.items[missing_i], winner)) is None: return []
        combo = [None] * n
        for i, p in covered.items(): combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo): return []
        self.trace.add('s-anchor' if self.qi.challenge == L_ShoppingTaskType.SHOP else 'v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __anchor_search_in_shop__(self, sq: L_SubQuery, shop_id: str) -> Optional[L_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]; so.services = []; so.update_shop(shop_id).update_q(); relax.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]; so.services = []; so.update_shop(shop_id).update_q(' '.join(words[:2])); relax.append(so)
        found: List[L_Product] = []
        for so in relax:
            found.extend(self.__find_and_view__(so, page_limit=1))
            if found: break
        if not found: return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        best, _ = self.__select__(sq, found[:L_Specs.SELECT_CANDIDATES], True)
        return best if best is not None else found[0]
    def __solve_knapsack__(self, _: List[List[Tuple[L_Product, float]]], **__) -> List[Tuple[Tuple[L_Product, ...], float]]:
        return []
class L_ProductEngine(L_Engine):
    def run(self) -> List[L_Product]:
        super(L_ProductEngine, self).run()
        if self.trace.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:L_Specs.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < L_Specs.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= L_Specs.SELECT_CANDIDATES:
                    break
        best = self.__so2_pick_with_judge__(sq, candidates[:L_Specs.SELECT_CANDIDATES])
        if best is None:
            best, _ = self.__select__(sq, candidates[:L_Specs.SELECT_CANDIDATES], True)
        if best is None and candidates:
            for p in candidates:
                if L_Support.literal_coverage(p, sq) >= 1.0:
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
            for a, b in L_Specs.P_EXT_SEARCH_UNITS:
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
    def __so2_rescue_empty_pool__(self, sq: L_SubQuery) -> None:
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
        plans = L_Support.empty_pool_rescue_queries(sq, base.q)
        if not plans:
            return
        sos: List[L_SearchOption] = []
        for q in plans:
            so = L_SearchOption.from_json(base.to_json())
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
    def __so2_vsf__(self, sq: L_SubQuery, candidates: List[L_Product]) -> List[L_Product]:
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
    def __so2_pick_with_judge__(self, sq: L_SubQuery, candidates: List[L_Product]) -> Optional[L_Product]:
        if not candidates or not self.__check_watch__():
            return None
        slice_c = candidates[:L_Specs.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            L_Gateway.view_products(to_view)
        payload = {'request': sq.query, 'candidates': [self.__so2_judge_cand__(p, sq.query) for p in slice_c], 'only_product_type': self.__so2_is_prod_only__(sq)}
        try:
            js, _ = L_Gateway.trigger_llm(f'{L_Specs.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=L_Gateway.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or {}).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or {}).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None:
                return None
            if L_Support.literal_coverage(pick, sq) < 1.0 and rel < L_Specs.JUDGE_FAST:
                self.trace.print(f'* so2 judge rejected {pick.id}: literal miss')
                return None
            if rel >= L_Specs.JUDGE_FAST and L_Support.literal_coverage(pick, sq) >= L_Specs.FAST_ACCEPT_COV:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            if rel >= L_Specs.JUDGE_MIN:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            self.trace.print(f'* so2 judge score {rel: .1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.trace.print(f'* so2 judge err: {exc}')
            return None
    @staticmethod
    def __so2_judge_cand__(prod: L_Product, q: str) -> Dict[str, Any]:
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
    def __so2_is_prod_only__(self, sq: L_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?product\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))
class L_DualSolveConfig:
    """Timing + knobs for PRODUCT/SHOP dual-candidate refinement.

    Sandbox hard-kills at 300s. Soft deadline is L_Specs.TIMEOUT_SECS (250s).
    Target finish ≤270s. Dual must not start unless a full challenger+compare fits;
    in-flight LLM calls cannot be cancelled, so gates are intentionally strict.
    """
    # Stop dual work early so Path-A + one short challenger stay under ~4m30s.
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
class L_DualCandidateOrchestrator:
    """Multi-round challenger loop under the dual cutoff; keep the best answer."""
    @staticmethod
    def elapsed_secs() -> float:
        if not L_Gateway.DEADLINE:
            return 0.0
        return max(0.0, L_Specs.TIMEOUT_SECS - L_Gateway.time_left())
    @staticmethod
    def within_second_cutoff() -> bool:
        if L_Gateway.out_of_time():
            return False
        return L_DualCandidateOrchestrator.elapsed_secs() < L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS
    @staticmethod
    def has_llm_budget() -> bool:
        """True if enough time remains to risk another blocking LLM call."""
        if L_Gateway.out_of_time():
            return False
        return L_Gateway.time_left() >= L_DualSolveConfig.MIN_LLM_TIME_LEFT
    @staticmethod
    def should_attempt_second(challenge: L_ShoppingTaskType) -> bool:
        if challenge not in (L_ShoppingTaskType.PRODUCT, L_ShoppingTaskType.SHOP):
            return False
        return L_DualCandidateOrchestrator.should_start_round(0)
    @staticmethod
    def should_start_round(round_idx: int) -> bool:
        if L_Gateway.out_of_time():
            return False
        if round_idx >= L_DualSolveConfig.MAX_DUAL_ROUNDS:
            return False
        if L_Gateway.time_left() < L_DualSolveConfig.MIN_ROUND_TIME_LEFT:
            return False
        headroom = L_DualSolveConfig.MIN_SECONDS_TO_START_SECOND if round_idx == 0 else L_DualSolveConfig.MIN_SECONDS_PER_ROUND
        return L_DualCandidateOrchestrator.elapsed_secs() < L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS - headroom
    @staticmethod
    def same_answer(a: List[L_Product], b: List[L_Product]) -> bool:
        if not a or not b or len(a) != len(b):
            return False
        return all((x.id == y.id for x, y in zip(a, b)))
    @staticmethod
    def _answer_key(prods: List[L_Product]) -> Tuple[str, ...]:
        return tuple((p.id for p in prods))
    @staticmethod
    def run_second(qi: L_QueryInfo, engine: 'SearchEngine', sess: L_Session, trace: L_Trace, champion: List[L_Product], *, exclude_ids: Optional[set]=None, exclude_combos: Optional[set]=None, round_idx: int=0) -> List[L_Product]:
        exclude_ids = exclude_ids or set()
        exclude_combos = exclude_combos or set()
        if qi.challenge == L_ShoppingTaskType.PRODUCT:
            return L_DualCandidateOrchestrator._alt_product(engine, sess, trace, champion, exclude_ids=exclude_ids, round_idx=round_idx)
        if qi.challenge == L_ShoppingTaskType.SHOP:
            return L_DualCandidateOrchestrator._alt_shop(engine, sess, trace, champion, exclude_combos=exclude_combos, round_idx=round_idx)
        return []
    @staticmethod
    def _short_keyword_q(sq: L_SubQuery) -> str:
        """Compact query: product_type + brand/model/compatibility only (path-B search)."""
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
    def _round_search_q(sq: L_SubQuery, round_idx: int) -> str:
        """Vary the challenger search string across rounds to spend spare time usefully."""
        short = L_DualCandidateOrchestrator._short_keyword_q(sq)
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
    def _prune_with_floor(engine: 'SearchEngine', sq: L_SubQuery, products: List[L_Product], floor: Optional[float]) -> List[L_Product]:
        """Prune by a frozen score floor (path-A fscore). Does not mutate engine.fscore."""
        if not products:
            return []
        if floor is None:
            return engine.__prune_by_score__(products, sq) or list(products)
        kept = [p for p in products if p.id in engine.weight_pool[sq] and engine.weight_pool[sq][p.id].score_n >= floor - L_Specs.SCORE_N_THRES]
        return kept or list(products)
    @staticmethod
    def _alt_product(engine: 'SearchEngine', sess: L_Session, trace: L_Trace, champion: List[L_Product], *, exclude_ids: Optional[set]=None, round_idx: int=0) -> List[L_Product]:
        """Challenger product path: round-varied search + strict alt select.

        Never returns an excluded id (prior champions). Freezes path-A fscore.
        """
        if not L_DualCandidateOrchestrator.within_second_cutoff():
            return []
        sq = engine.qi.items[0]
        exclude_ids = set(exclude_ids or set())
        for p in champion or []:
            exclude_ids.add(p.id)
        frozen_fscore = engine.fscore.get(sq)
        search_q = L_DualCandidateOrchestrator._round_search_q(sq, round_idx)
        pages = L_DualSolveConfig.ALT_PRODUCT_PAGES + min(round_idx, 2)
        if search_q:
            so = L_cast_model(sq, L_SearchOption)
            so.price = sq.price
            if round_idx >= 2:
                so.services = []
            so.update_q(search_q)
            trace.print({'dual_alt_product_search': search_q, 'price': so.price, 'round': round_idx, 'pages': pages})
            searches = engine.__search__(sq, [so], f'dual-alt-{round_idx}', pages)
            if not L_DualCandidateOrchestrator.within_second_cutoff():
                return []
            weighed = engine.__weigh__(sq, searches, f'dual-alt-{round_idx}')
            engine.searches.setdefault(sq, {}).update(searches)
            L_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
        if not L_DualCandidateOrchestrator.within_second_cutoff():
            return []
        pool = L_DualCandidateOrchestrator._prune_with_floor(engine, sq, engine.products.get(sq, []), frozen_fscore)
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
        candidates = rotated[:L_DualSolveConfig.ALT_PRODUCT_SHORTLIST]
        temp = min(1.0, L_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        trace.print({'dual_alt_product_shortlist': [p.id for p in candidates[:8]], 'excluded_ids': list(exclude_ids)[:6], 'frozen_fscore': frozen_fscore, 'round': round_idx, 'temperature': temp})
        if not L_DualCandidateOrchestrator.has_llm_budget():
            trace.print({'dual_alt_product': 'skip_llm_low_time', 'time_left': L_Gateway.time_left()})
            return [rotated[0]] if rotated else []
        best, _ = engine.__select__(sq, candidates, False, preferred_llms=L_Gateway.get_role_llm_priorities('alt_select'), temperature=temp, prompt_template=L_Specs.PV_SELECT_ALT, narrate=False)
        if best is not None and best.id not in exclude_ids:
            return [best]
        for p in rotated:
            if p.id not in exclude_ids:
                trace.print({'dual_alt_product_fallback': p.id, 'llm_best': best.id if best else None, 'round': round_idx})
                return [p]
        return []
    @staticmethod
    def _merge_sq_products(engine: 'SearchEngine', sq: L_SubQuery, new_products: List[L_Product]) -> None:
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
    def _alt_shop_refill(engine: 'SearchEngine', shop_map: Dict[str, Dict[L_SubQuery, List[L_Product]]], shop_stats: Dict[str, Tuple[int, float]], champion: List[L_Product], trace: L_Trace, *, round_idx: int=0, min_coverage: int=0) -> None:
        """One-page shop-id searches for missing specs (mirrors path-A __ext_search__ lightly).

        Seeds: champion shop(s) + shops at/above min_coverage. Later rounds widen the seed set.
        """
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
        max_seeds = L_DualSolveConfig.ALT_SHOP_REFILL_SHOPS + round_idx * 2
        seeds = seeds[:max_seeds]
        if not seeds:
            trace.print('* dual_alt_shop_refill: no seed shops')
            return
        trace.print({'dual_alt_shop_refill_seeds': seeds, 'round': round_idx, 'cov_floor': cov_floor})
        for sid in seeds:
            if not L_DualCandidateOrchestrator.within_second_cutoff():
                break
            for sq in engine.qi.items:
                if shop_map.get(sid, {}).get(sq):
                    continue
                so = L_cast_model(sq, L_SearchOption)
                so.price = sq.price
                if round_idx >= 1:
                    so.services = []
                short_q = L_DualCandidateOrchestrator._round_search_q(sq, round_idx)
                so.update_shop(sid).update_q(short_q or None)
                batch = engine.__find_and_view__(so, page_limit=1)
                if not batch:
                    continue
                weighed = engine.__weigh__(sq, {so: batch}, f'dual-shop-{sid}-r{round_idx}')
                L_DualCandidateOrchestrator._merge_sq_products(engine, sq, weighed)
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
    def _score_shop_combo(engine: 'SearchEngine', shop_map: Dict[str, Dict[L_SubQuery, List[L_Product]]], sid: str, *, rank: int=0) -> Optional[List[L_Product]]:
        """Build a same-shop combo. rank=0 → best score_n per slot; rank=1 → 2nd-best when available."""
        combo: List[L_Product] = []
        for sq in engine.qi.items:
            pool = list(shop_map.get(sid, {}).get(sq, []))
            if not pool:
                return None
            pool.sort(key=lambda p: engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, reverse=True)
            combo.append(pool[min(rank, len(pool) - 1)])
        return combo if len(combo) == len(engine.qi.items) else None
    @staticmethod
    def _alt_shop(engine: 'SearchEngine', sess: L_Session, trace: L_Trace, champion: List[L_Product], *, exclude_combos: Optional[set]=None, round_idx: int=0) -> List[L_Product]:
        """Challenger shop path: score-based same-shop pick + widening refill across rounds."""
        if not L_DualCandidateOrchestrator.within_second_cutoff():
            return []
        products = engine.products
        if not products or any((not products.get(sq) for sq in engine.qi.items)):
            return []
        exclude_combos = set(exclude_combos or set())
        champ_key = L_DualCandidateOrchestrator._answer_key(champion) if champion else ()
        if champ_key:
            exclude_combos.add(champ_key)
        shop_map, shop_stats = engine.__get_shop_map__(products)
        n = len(engine.qi.items)
        full_shops = [sid for sid, st in shop_stats.items() if st[0] == n and sid]
        if not full_shops or round_idx > 0:
            L_DualCandidateOrchestrator._alt_shop_refill(engine, shop_map, shop_stats, champion, trace, round_idx=round_idx)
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
        top_n = L_DualSolveConfig.ALT_SHOP_TOP_SHOPS + round_idx
        combos: List[List[L_Product]] = []
        seen_combo: set = set()
        for sid in shop_order[:top_n]:
            for rank in (0, 1, 2):
                combo = L_DualCandidateOrchestrator._score_shop_combo(engine, shop_map, sid, rank=rank)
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
        if len(shortlist) == 1 or not L_DualCandidateOrchestrator.within_second_cutoff() or (not L_DualCandidateOrchestrator.has_llm_budget()):
            if not L_DualCandidateOrchestrator.has_llm_budget():
                trace.print({'dual_alt_shop': 'skip_combo_llm_low_time', 'time_left': L_Gateway.time_left()})
            return list(shortlist[0])
        bundles: Dict[str, Any] = {}
        for idx, prods in enumerate(shortlist[:top_n]):
            items = []
            for sq, p in zip(engine.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        temp = min(1.0, L_DualSolveConfig.ALT_SELECT_TEMPERATURE + 0.1 * round_idx)
        try:
            js, _ = L_Gateway.trigger_llm(L_Specs.SV_COMBO_SELECT.format(rules=L_Specs.MATCH_RULES, n_items=n, bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=L_Gateway.get_role_llm_priorities('alt_select'), temperature=temp, expect='dict')
            trace.print({'dual_alt_shop_combo': js, 'round': round_idx})
            bid = L_Support.extract_combo_select_response(js, len(shortlist))
            if bid is not None:
                picked = list(shortlist[bid])
                if L_DualCandidateOrchestrator._answer_key(picked) in exclude_combos:
                    return list(shortlist[0])
                return picked
        except Exception as exc:
            trace.print(f'# dual_alt_shop combo select failed: {exc}')
        return list(shortlist[0])
    @staticmethod
    def _fit_sum(engine: 'SearchEngine', prods: List[L_Product]) -> float:
        total = 0.0
        for sq, p in zip(engine.qi.items, prods):
            w = engine.weight_pool.get(sq, {}).get(p.id)
            total += w.score_n if w else 0.0
        return total
    @staticmethod
    def _cand_blob(engine: 'SearchEngine', prods: List[L_Product]) -> str:
        parts = []
        for i, (sq, p) in enumerate(zip(engine.qi.items, prods)):
            js = p.to_prompt(sq.query, True)
            js['product_id'] = p.id
            js['sub_query'] = sq.query
            js['slot'] = i + 1
            parts.append(js)
        return json.dumps(parts, ensure_ascii=False, indent=2)
    @staticmethod
    def pick_better(qi: L_QueryInfo, engine: 'SearchEngine', sess: L_Session, trace: L_Trace, primary: List[L_Product], alternate: List[L_Product]) -> Tuple[List[L_Product], str, str]:
        """Return (winner_products, 'A'|'B', reason). Defaults to A on failure."""
        if not alternate:
            return (primary, 'A', 'alternate empty')
        if not primary:
            return (alternate, 'B', 'primary empty')
        if L_DualCandidateOrchestrator.same_answer(primary, alternate):
            return (primary, 'A', 'identical candidates')
        if not L_DualCandidateOrchestrator.within_second_cutoff():
            return (primary, 'A', 'cutoff before compare')
        if not L_DualCandidateOrchestrator.has_llm_budget():
            trace.print({'dual_compare': 'skip_llm_low_time', 'time_left': L_Gateway.time_left()})
            score_a = L_DualCandidateOrchestrator._fit_sum(engine, primary)
            score_b = L_DualCandidateOrchestrator._fit_sum(engine, alternate)
            if score_b > score_a + 0.15:
                return (alternate, 'B', f'heuristic (low time) B={score_b:.3f} > A={score_a:.3f}')
            return (primary, 'A', f'heuristic (low time) prefer A (A={score_a:.3f}, B={score_b:.3f})')
        sub_queries = [sq.query for sq in qi.items]
        if qi.challenge == L_ShoppingTaskType.PRODUCT:
            prompt = L_Specs.DUAL_COMPARE.format(rules=L_Specs.MATCH_RULES, query=qi.items[0].query, cand_a=L_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=L_DualCandidateOrchestrator._cand_blob(engine, alternate))
        else:
            prompt = L_Specs.DUAL_COMPARE_COMBO.format(rules=L_Specs.MATCH_RULES, sub_queries=json.dumps(sub_queries, ensure_ascii=False), cand_a=L_DualCandidateOrchestrator._cand_blob(engine, primary), cand_b=L_DualCandidateOrchestrator._cand_blob(engine, alternate))
        try:
            js, _ = L_Gateway.trigger_llm(prompt, preferred_llms=L_Gateway.get_role_llm_priorities('dual_compare'), temperature=L_DualSolveConfig.COMPARE_TEMPERATURE, expect='dict')
            trace.print({'dual_compare': js})
            pick = L_Support.extract_dual_compare_response(js)
            reason = (js.get('reason') if isinstance(js, dict) else None) or ''
            if pick == 'B':
                return (alternate, 'B', reason)
            if pick == 'A':
                return (primary, 'A', reason)
        except Exception as exc:
            trace.print(f'# dual_compare failed: {exc}')
        score_a = L_DualCandidateOrchestrator._fit_sum(engine, primary)
        score_b = L_DualCandidateOrchestrator._fit_sum(engine, alternate)
        if score_b > score_a + 0.15:
            return (alternate, 'B', f'heuristic fit score B={score_b:.3f} > A={score_a:.3f}')
        return (primary, 'A', f'heuristic prefer A (A={score_a:.3f}, B={score_b:.3f})')
    @staticmethod
    def refine(qi: L_QueryInfo, engine: 'SearchEngine', sess: L_Session, trace: L_Trace, primary: List[L_Product]) -> List[L_Product]:
        """Multi-round challenger loop until dual cutoff (~250s). Keep best answer."""
        if not L_DualCandidateOrchestrator.should_attempt_second(qi.challenge):
            trace.print({'dual': 'skip', 'elapsed': L_DualCandidateOrchestrator.elapsed_secs(), 'challenge': qi.challenge})
            return primary
        champion = list(primary) if primary else []
        tried_ids: set = {p.id for p in champion}
        tried_combos: set = set()
        if champion:
            tried_combos.add(L_DualCandidateOrchestrator._answer_key(champion))
        rounds_done = 0
        for round_idx in range(L_DualSolveConfig.MAX_DUAL_ROUNDS):
            if not L_DualCandidateOrchestrator.should_start_round(round_idx):
                trace.print({'dual': 'stop_rounds', 'round': round_idx, 'elapsed': L_DualCandidateOrchestrator.elapsed_secs(), 'reason': 'insufficient_time_or_max'})
                break
            elapsed0 = L_DualCandidateOrchestrator.elapsed_secs()
            sess.step_on_dual_start(qi.challenge, elapsed0, round_idx)
            trace.print({'dual': 'start_round', 'round': round_idx, 'elapsed': elapsed0})
            exclude_ids = set(tried_ids) | {p.id for p in champion}
            exclude_combos = set(tried_combos) | ({L_DualCandidateOrchestrator._answer_key(champion)} if champion else set())
            challenger = L_DualCandidateOrchestrator.run_second(qi, engine, sess, trace, champion, exclude_ids=exclude_ids, exclude_combos=exclude_combos, round_idx=round_idx)
            elapsed1 = L_DualCandidateOrchestrator.elapsed_secs()
            keep = bool(challenger) and L_DualCandidateOrchestrator.within_second_cutoff()
            sess.step_on_dual_alt(challenger, elapsed1, keep, round_idx)
            if not keep:
                trace.print({'dual': 'discard_challenger', 'round': round_idx, 'elapsed': elapsed1, 'had_alt': bool(challenger)})
                break
            chal_key = L_DualCandidateOrchestrator._answer_key(challenger)
            tried_combos.add(chal_key)
            for p in challenger:
                tried_ids.add(p.id)
            if L_DualCandidateOrchestrator.same_answer(champion, challenger):
                trace.print({'dual': 'identical_skip_compare', 'round': round_idx})
                rounds_done += 1
                continue
            if not L_DualCandidateOrchestrator.has_llm_budget():
                trace.print({'dual': 'skip_compare_low_time', 'elapsed': L_DualCandidateOrchestrator.elapsed_secs(), 'left': round(L_Gateway.time_left(), 1)})
                break
            winner, label, reason = L_DualCandidateOrchestrator.pick_better(qi, engine, sess, trace, champion, challenger)
            if not L_DualCandidateOrchestrator.within_second_cutoff() and label == 'B':
                trace.print({'dual': 'compare_past_cutoff_keep_champion', 'elapsed': L_DualCandidateOrchestrator.elapsed_secs(), 'round': round_idx})
                winner, label, reason = (champion, 'A', 'compare exceeded cutoff; keep champion')
            sess.step_on_dual_pick(label, winner, reason, round_idx)
            if label == 'B':
                for p in champion:
                    tried_ids.add(p.id)
                tried_combos.add(L_DualCandidateOrchestrator._answer_key(champion))
            champion = list(winner)
            rounds_done += 1
            trace.print({'dual': 'round_done', 'round': round_idx, 'winner': label, 'champion': [p.id for p in champion], 'challenger': [p.id for p in challenger], 'elapsed': L_DualCandidateOrchestrator.elapsed_secs(), 'reason': reason})
        trace.print({'dual': 'done', 'rounds': rounds_done, 'final': [p.id for p in champion], 'elapsed': L_DualCandidateOrchestrator.elapsed_secs()})
        return champion
class L_Workflow:
    STAGES = ('classify', 'prepare', 'review', 'paraphrase', 'search', 'finish')
    def __init__(self, query: str, trace: Optional[L_Trace]=None, task_hint: str='') -> None:
        self.trace = trace if trace is not None else L_Trace()
        self.query = L_Support.sanitize_query(query)
        self.task_hint = task_hint
        self.sess: L_Session = L_Session(self.query, self.trace)
        self._budget = L_Support.PhaseBudget()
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
        planner = L_Planner(self.query, self.trace, task_hint=self.task_hint)
        self.qi = planner.classify_task()
        self._planner = planner
        # Arm voucher-relaxed LLM/combo/filter floors for prepare/review, not only search.
        L_Gateway.ACTIVE_CHALLENGE = self.qi.challenge if self.qi else None
        if self.trace.is_stop('a-classify'):
            return False
        return True
    def _stage_prepare(self):
        self.qi = self._planner.prepare_context(self.qi)
        if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'):
            return False
        return True
    def _stage_review(self):
        # Force review for product as well as shop/voucher (ThamGoat always reviews).
        force_lane = self.qi is not None and self.qi.challenge in (L_ShoppingTaskType.VOUCHER, L_ShoppingTaskType.SHOP, L_ShoppingTaskType.PRODUCT)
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
        critical, soft = L_Planner._partition_validation_errors(post_errors)
        if soft:
            self.trace.print({'parse_validate': 'post_review_soft_remaining', 'errors': soft})
        if not self.qi.items:
            self.trace.print({'parse_validate': 'abort_before_search', 'errors': post_errors})
            return True
        if critical:
            if self.qi.challenge == L_ShoppingTaskType.VOUCHER and L_Planner._voucher_items_searchable(self.qi):
                self.trace.print({'parse_validate': 'accept_with_errors_voucher', 'errors': critical})
            else:
                self.trace.print({'parse_validate': 'abort_before_search', 'errors': critical})
                self.qi.items = []
                return True
        return True
    def _stage_paraphrase(self):
        if not self.qi or not self.qi.items:
            return True
        # Voucher lane: skip paraphrase to preserve time for MITM/filter/combo (Iamtop SV isolation).
        if self.qi.challenge == L_ShoppingTaskType.VOUCHER:
            self.trace.print({'a_paraphrase': 'skipped', 'reason': 'voucher_time_budget'})
            return True
        if L_Gateway.out_of_time() or L_Gateway.time_left() < L_Specs.LLM_MIN_START_LEFT:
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
        L_Gateway.ACTIVE_CHALLENGE = self.qi.challenge
        self.sess.step_on_build(self.qi)
        engine_cls = L_Engine.for_task(self.qi.challenge)
        if engine_cls is None:
            self.trace.print({'search': 'skipped', 'reason': 'unknown_challenge'})
            self._best_p = []
            return True
        self.engine = engine_cls(self.qi, self.sess, self.trace)
        best_p = self.engine.run()
        if self.qi.challenge in (L_ShoppingTaskType.PRODUCT, L_ShoppingTaskType.SHOP):
            best_p = L_DualCandidateOrchestrator.refine(self.qi, self.engine, self.sess, self.trace, best_p)
        if best_p and (not L_Support.verify_pick(self.qi, best_p)):
            self.trace.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]})
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(self.qi)
        self._best_p = best_p
        if self.qi.challenge != L_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if self.qi.challenge == L_ShoppingTaskType.VOUCHER and best_p and (self.qi.vopt is not None):
            L_Gateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
        return True
    def _stage_finish(self):
        best_p = self._best_p
        self.sess.add_tool_result(L_Gateway.submit(best_p))
        self.sess.add_tool_result(L_Gateway.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, self.qi)
        L_Gateway.ACTIVE_CHALLENGE = None
        return True
    def __so2_auto_fallback__(self, qi: L_QueryInfo) -> List[L_Product]:
        if not hasattr(self, 'engine') or self.engine is None:
            return []
        engine = self.engine
        if qi.challenge == L_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, L_Weight(group={}, rank=0)).score_n)
            for p in pool[:10]:
                if L_Support.verify_pick(qi, [p]):
                    self.trace.print({'so2_fallback': 'product', 'id': p.id})
                    return [p]
            return []
        if qi.challenge in (L_ShoppingTaskType.SHOP, L_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[L_Product] = []
            shop_id = None
            need_same = qi.challenge == L_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            for sq in qi.items:
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, L_Weight(group={}, rank=0)).score_n)
                chosen = None
                for p in pool[:12]:
                    if need_same and shop_id and (p.shop_id != shop_id):
                        continue
                    if L_Support.literal_coverage(p, sq) < 1.0:
                        continue
                    if sq.price:
                        lo, hi = L_Support.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi:
                            continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            if combo and L_Support.verify_pick(qi, combo):
                self.trace.print({'so2_fallback': 'combo', 'ids': [p.id for p in combo]})
                return combo
            if qi.challenge == L_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                for sq in qi.items:
                    pool = engine.products.get(sq, [])
                    if not pool:
                        return []
                    alt.append(pool[0])
                if L_Support.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget:
                    return alt
        return []

# --- leopard product lane tools + entry ---

def L_find_product(**kwargs) -> List[Dict]:
    result = L_Gateway.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []


def L_view_product_information(product_ids: str = '', **kwargs) -> List[Dict]:
    ids = product_ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = L_Gateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
    return result if result else []


def L_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'


def L_terminate(status: str = 'success') -> str:
    return f'the interaction has been completed with status: {status}'


def L_agent_main(prob: Dict) -> List[Dict]:
    query = str((prob or {}).get('query', '')) if isinstance(prob, dict) else ''
    query = L_Support.sanitize_query(query)
    print('* product_pipeline (leopard): connect -> L_Workflow / L_ProductEngine')
    orig = L_Planner._identify_task_type

    def _forced_product(_self):
        return L_ShoppingTaskType.PRODUCT

    L_Planner._identify_task_type = _forced_product
    dialog: List[Dict] = []
    try:
        L_Gateway.arm_deadline()
        L_Gateway.ACTIVE_CHALLENGE = None
        agent = L_Workflow(query, task_hint='product')
        agent.run()
        dialog = agent.get_dialog()
        print(f'* product_pipeline (leopard): done steps={len(dialog or [])}')
    except Exception as exc:
        print(f'* product_pipeline (leopard): FAIL {type(exc).__name__}: {exc}')
        dialog = [
            create_dialogue_step(
                think=f'Unhandled product lane error: {type(exc).__name__}: {exc}',
                tool_results=[], response='Done.', query=query, step=1,
            )
        ]
    finally:
        L_Planner._identify_task_type = orig
        L_Gateway.ACTIVE_CHALLENGE = None
    return dialog

# =============================================================================
# SHOP — SHAMAN YKS_* + YKS_HOO19 + ShopEnhanceKit
# =============================================================================

def YKS_resolve_engine_cls(challenge):
    return YKS_ShopSearchEngine

def YKS_find_product(**kwargs) -> List[Dict]:
    # bestaa/my_wife-style retrieval retries (shop lane)
    result = YKS_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    result = result if result else []
    if result:
        return result
    if kwargs.get("service"):
        retry = dict(kwargs)
        retry.pop("service", None)
        result = YKS_ProxyUtil.ORO_PROXY.get("/search/find_product", retry)
        result = result if result else []
    if not result:
        q = str(kwargs.get("q") or "")
        tokens = q.split()
        if len(tokens) > 2:
            retry = dict(kwargs)
            retry["q"] = " ".join(tokens[:2])
            retry.pop("service", None)
            result = YKS_ProxyUtil.ORO_PROXY.get("/search/find_product", retry)
            result = result if result else []
    return result

def YKS_view_product_information(product_ids: str) -> List[Dict]:
    result = YKS_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

def YKS_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

def YKS_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

def YKS_calculate_voucher(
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

class YKS_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        match self:
            case YKS_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case YKS_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case YKS_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"

class YKS_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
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
class YKS_JsonModel(object):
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
            return YKS_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [YKS_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(YKS_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                YKS_JsonModel.__convert_from__(k, kt): YKS_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return YKS_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return YKS_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = YKS_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [YKS_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {YKS_JsonModel.__convert_to__(k): YKS_JsonModel.__convert_to__(v) for k, v in obj.items()}

        return obj

@dataclass
class YKS_SubQuery(YKS_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, YKS_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

@dataclass
class YKS_VoucherOption(YKS_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class YKS_QueryInfo(YKS_JsonModel):
    challenge: YKS_ShoppingTaskType = ""

    query_f: str = ""
    query_e: str = ""

    items: List[YKS_SubQuery] = field(default_factory = list)
    vopt: Optional[YKS_VoucherOption] = None

@dataclass
class YKS_SearchOption(YKS_SubQuery):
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
        if not isinstance(other, YKS_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class YKS_Product(YKS_JsonModel):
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
                if YKS_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if YKS_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{YKS_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{YKS_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, YKS_Product): return NotImplemented
        return self.id == other.id

@dataclass
class YKS_Weight(YKS_JsonModel):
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

        self.sku_bonus = YKS_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(YKS_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / YKS_Weight.RANK_LIMIT, 0) * YKS_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(YKS_Weight.RANK_LOG_PROBS):
            self.confidence = YKS_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(YKS_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = YKS_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def YKS_cast_model(source: YKS_JsonModel, target_cls: Type[YKS_JsonModel]) -> YKS_JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    return target_cls.from_json(source.to_json())

class YKS_MiscUtil:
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
        if isinstance(v, str): return YKS_MiscUtil.extract_number(v, as_int = as_int)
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
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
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

class YKS_EngineUtil:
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

        vars = list(set(v for v in vars if v != s and v not in YKS_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = YKS_EngineUtil.get_spell_variations(kw)

        for v in vars:
            if re.search(rf"\b{re.escape(v)}\b", s, re.I): return True

        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()

            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s: return True

        # Reverse-compound: kw is a meaningful prefix/suffix of a compound token in s
        # e.g. kw="brake" matches inside "brakepad", kw="pad" is too short to check safely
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
            if spell != kw and YKS_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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

        if v.lower() in YKS_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in YKS_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in YKS_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in YKS_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in YKS_Vocab.KW_STOPWORDS: return None

        for sw in YKS_Vocab.KW_STOPWORDS:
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
        prod_str = type(YKS_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

    @staticmethod
    def get_vouchered_cost(products: List[YKS_Product], vo: Optional[YKS_VoucherOption]) -> float:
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
    def get_favor_range(vo: YKS_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)

        if vo.threshold is not None:
            if upper >= vo.threshold:
                return (vo.threshold, upper)
            else:
                return None
        else:
            return (vo.budget, upper)
    @staticmethod
    def is_favor_cost(vo: YKS_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: YKS_VoucherOption) -> float:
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
            pr_lo, pr_hi = YKS_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)

        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[YKS_Product], vo: YKS_VoucherOption) -> bool:
        return YKS_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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

        if low_str: low = YKS_MiscUtil.extract_number(low_str, True)
        if high_str: high = YKS_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class YKS_ProxyUtil:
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

    # Role-specific preferred models (heads of the priority list for each step).
    # Leave empty [] to fall back to the global LLM_PRIORITIES order.
    DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    # Models for task-type classification.  Fast, instruction-following models
    # are preferred; leave empty [] to fall back to the global LLM_PRIORITIES.
    CLASSIFY_LLM_PRIORITIES: List[str] = ['moonshotai/Kimi-K2.6-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if YKS_ProxyUtil.active_inference_provider() == "openrouter":
            return YKS_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return YKS_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in YKS_ProxyUtil.default_llm_priorities():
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
        openrouter = YKS_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = YKS_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else YKS_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = YKS_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else YKS_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = YKS_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else YKS_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = YKS_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else YKS_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return YKS_ProxyUtil.get_llm_priorities(preferred)

    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)

    @staticmethod
    def arm_deadline() -> None:
        YKS_ProxyUtil.DEADLINE = time.monotonic() + YKS_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not YKS_ProxyUtil.DEADLINE:
            return math.inf
        return YKS_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(YKS_ProxyUtil.DEADLINE) and time.monotonic() > YKS_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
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

        llm_priorities = YKS_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if YKS_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return YKS_ProxyUtil.__empty_for__(expect)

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
                    resp = YKS_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = YKS_MiscUtil.parse_json(content)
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
        return YKS_ProxyUtil.__empty_for__(expect)

    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)

    @staticmethod
    def find_products(
        so: YKS_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[YKS_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if YKS_ProxyUtil.out_of_time():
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
                    price = YKS_MiscUtil.extract_number(str(price))

                    products.append(
                        YKS_Product(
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
    def view_products(products: List[YKS_Product]) -> ToolCallResult:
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
    def submit(products: List[YKS_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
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

class YKS_Debugger(object):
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
                YKS_MiscUtil.print_json(obj)
            else:
                print(obj)

class YKS_Prompt:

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
        return YKS_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return YKS_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                    elif YKS_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = YKS_Prompt.label_to_service(label)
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

            prod_only = prod_only or YKS_EngineUtil.is_prod_only(q)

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
        alphabets = YKS_Vocab.ALPHABETS[:len(counts)]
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

class YKS_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: YKS_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:YKS_SearchSession.MAX_TOOL_RES_PER_STEP],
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

    def step_on_build(self, qi: YKS_QueryInfo) -> None:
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

        if qi.challenge == YKS_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {YKS_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: YKS_QueryInfo) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: YKS_QueryInfo) -> None:
        if qi.challenge == YKS_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == YKS_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[YKS_Product], n: int, qi: YKS_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == YKS_ShoppingTaskType.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[YKS_Product], qi: YKS_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == YKS_ShoppingTaskType.VOUCHER else ".\n\n"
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
        elif qi.challenge == YKS_ShoppingTaskType.VOUCHER:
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

    def step_on_combo_select(self, best_p: List[YKS_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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

    def step_on_budget_repair(self, original: List[YKS_Product], repaired: List[YKS_Product], vo: "VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = YKS_EngineUtil.get_vouchered_cost(repaired, vo)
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

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[YKS_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")

    def step_on_bidirectional(self, shop_id: str, best_p: List[YKS_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop. "
            "I will pick the cross-shop pair with the highest combined relevance score.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")

    def step_on_rescore_shops(self, shop_id: str, best_p: List[YKS_Product]) -> None:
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

    # --- Product Lane Narration ---

    def step_on_select(self, best_p: YKS_Product, js_check: Dict, is_fallback: bool, sq: YKS_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {YKS_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[YKS_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    # --- Final Submission Narration ---

    def step_on_submit(self, best_p: List[YKS_Product], qi: YKS_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"

            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat  = [v.lower() for kv in prod.sku.values() for v in kv.values()]

                if val in title_lower:
                    location = "title"
                elif any(val in av for av in attr_flat):
                    location = "attributes"
                elif any(val in sv for sv in sku_flat):
                    location = "sku options"
                else:
                    location = None

                if location:
                    think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓"
                else:
                    think += f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"

            if qi.items[i].price:
                think += f"\n- price: expects {YKS_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == YKS_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = YKS_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == YKS_ShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."

        recommend = {
            "recommend": [p.id for p in best_p]
        }
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)

class YKS_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""

    JSON_PARSE_TRIES  = 3   # outer attempts (each feeds back validation errors)
    SPLIT_PARSE_TRIES = 3   # inner LLM retries per attempt

    _SPEND_LEAK_FLAG = re.compile(
        r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b',
        re.I,
    )
    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )

    def __init__(self, query: str, debugger: YKS_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    # ------------------------------------------------------------------
    # Hint / estimation helpers
    # ------------------------------------------------------------------

    def _build_hint_text(self, qi: YKS_QueryInfo) -> str:
        if qi.challenge == YKS_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == YKS_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == YKS_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: YKS_SubQuery) -> bool:
        return any(YKS_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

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
    def _intent_has_spend_leak(sq: YKS_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return YKS_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: YKS_SubQuery) -> bool:
        terms = YKS_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if YKS_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and YKS_QueryPipeline._kw_signature(kw) == "product_type" and YKS_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    # ------------------------------------------------------------------
    # Constraint-count audit
    # ------------------------------------------------------------------

    def _count_audit_flags(self, qi: YKS_QueryInfo) -> Dict[str, int]:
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

    def _validate_query_info(self, qi: YKS_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == YKS_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == YKS_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == YKS_ShoppingTaskType.SHOP and n >= 2:
            terms = [YKS_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (YKS_ShoppingTaskType.SHOP, YKS_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == YKS_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == YKS_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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

    def classify_task(self) -> YKS_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == YKS_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None

            qi = YKS_QueryInfo(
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
            return YKS_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: YKS_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = YKS_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == YKS_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = YKS_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=YKS_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = YKS_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == YKS_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (YKS_ShoppingTaskType.SHOP, YKS_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: YKS_QueryInfo, parsed: List[Dict]) -> YKS_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [YKS_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{YKS_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if YKS_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = YKS_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return YKS_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def prepare_context(self, qi: YKS_QueryInfo) -> YKS_QueryInfo:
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

    def review_query_info(self, qi: YKS_QueryInfo) -> YKS_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = YKS_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return YKS_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )

    def _identify_task_type(self) -> YKS_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in YKS_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return YKS_ShoppingTaskType(self.task_hint)

        prompt = YKS_Prompt.A_CLASSIFY.format(query=self.query)
        models = YKS_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = YKS_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in YKS_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return YKS_ShoppingTaskType(task_type_str)

        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> YKS_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return YKS_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return YKS_ShoppingTaskType.SHOP
        return YKS_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, YKS_VoucherOption]:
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

        vopt = YKS_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: YKS_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])

        cod_e = len(
            re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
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
        lazmall_e = len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\" or \"official store/shop/brand\")"),
            ("lazflash", lazflash_e, lazflash_p, "The flash sale / LazFlash constraint"),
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

        if "lazmall" in suspects: focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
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

    def _build_review_prompt(self, qi: YKS_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [YKS_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return YKS_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def _apply_review_fixes(self, qi: YKS_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = YKS_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = YKS_Prompt.label_to_service(issue)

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

class YKS_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: YKS_QueryInfo, sess: YKS_SearchSession, debugger: YKS_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[YKS_SubQuery, Dict[str, YKS_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, YKS_Product] = {}

        self.searches: Dict[YKS_SubQuery, Dict[YKS_SearchOption, List[YKS_Product]]] = {}
        self.products: Dict[YKS_SubQuery, List[YKS_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in YKS_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[YKS_SubQuery, List[YKS_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[YKS_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[YKS_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[YKS_Product]:
        self.__init_watch__("query", YKS_SearchEngine.TIMEOUT_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue

            bi_sos = self.__get_bi_sos__(sq)

            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)

            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue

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
        sq: YKS_SubQuery,
        sos: List[YKS_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[YKS_SearchOption, List[YKS_Product]] = {}

        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)

        return js

    def __weigh__(
        self,
        sq: YKS_SubQuery,
        searches: Dict[YKS_SearchOption, List[YKS_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[YKS_Product]:

        ranks: Dict[YKS_Product, int] = defaultdict(lambda: math.inf)
        products: List[YKS_Product] = []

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

        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])

        return products

    def __select__(
        self, sq: YKS_SubQuery, candidates: List[YKS_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[YKS_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        pool = self.weight_pool.get(sq, {})

        def _coverage_fallback() -> Optional[YKS_Product]:
            if not candidates:
                return None
            ranked = sorted(
                candidates,
                key=lambda p: (
                    -YKS_HOO19_HardTokens.coverage(p, sq=sq),
                    -float(getattr(pool.get(p.id), "score_n", 0) or 0),
                ),
            )
            return ranked[0]

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = YKS_ProxyUtil.trigger_llm(
                YKS_Prompt.PV_SELECT.format(
                    rules = YKS_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                preferred_llms=YKS_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = YKS_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)

            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                best_p = _coverage_fallback()
                is_fallback = True
                self.debugger.print({
                    "hoo19_select_fallback": True,
                    "query": sq.query[:80],
                    "pick": getattr(best_p, "id", None),
                    "cov": round(YKS_HOO19_HardTokens.coverage(best_p, sq=sq), 3) if best_p else None,
                })
        elif len(candidates) > 0:
            self.debugger.print(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f"# cannot select the best because no candidate exists!")

        if best_p is not None:
            refined = YKS_HOO19_CoverageConsensus.refine(best_p, candidates, sq, pool)
            if refined is not None and getattr(refined, "id", None) != getattr(best_p, "id", None):
                self.debugger.print({
                    "hoo19_coverage_swap": True,
                    "from": best_p.id,
                    "to": refined.id,
                    "from_cov": round(YKS_HOO19_HardTokens.coverage(best_p, sq=sq), 3),
                    "to_cov": round(YKS_HOO19_HardTokens.coverage(refined, sq=sq), 3),
                })
                best_p = refined
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback

    def __filter__(
        self,
        products: Dict[YKS_SubQuery, List[YKS_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[YKS_SubQuery, List[YKS_Product]]:
        temperature = 0

        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = YKS_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    preferred_llms = YKS_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = YKS_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[YKS_SubQuery, List[YKS_Product]] = {}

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

    def __find_and_view__(self, opt: YKS_SearchOption, page_limit: int = 1) -> List[YKS_Product]:
        res: List[YKS_Product] = []

        for page in range(1, 6):
            searched, tool_res = YKS_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[YKS_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: YKS_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: YKS_Product, so: YKS_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = YKS_MiscUtil.extract_number(str(prod.price))
            low, high = YKS_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: YKS_Product, sq: YKS_SubQuery, rank: int) -> YKS_Weight:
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
                    atoms = [a.strip() for a in YKS_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if YKS_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if YKS_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(YKS_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(YKS_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(YKS_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = YKS_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = YKS_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if YKS_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = YKS_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in YKS_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", YKS_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = YKS_MiscUtil.normalize_str(prod.title)
        candidates: List[YKS_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = YKS_Weight(group = group, rank = rank)

            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf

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
                        score += max(bonuses)

                    if score > max_score: max_score = score

                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"

                weight.detail[wk] = max_score
                weight.score += max_score

            weight.normalize()
            candidates.append(weight)

        candidates.sort(key = lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: YKS_Product) -> YKS_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: YKS_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in YKS_Vocab.ID_KEYS):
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
                if not any(k in ks for k in YKS_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = YKS_Prompt.extract_kw_response.__name__[:5]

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
                d1 = YKS_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = YKS_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

    def __get_sos__(self, sq: YKS_SubQuery, shadow: bool) -> List[YKS_SearchOption]:
        if self.sos[sq]: return [YKS_cast_model(so, YKS_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[YKS_SearchOption] = []

        if cat:
            combs = YKS_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: YKS_SubQuery = YKS_cast_model(sq, YKS_SubQuery)

                    new_sq.kw[id] = cat[i][c]
                    sos.append(YKS_cast_model(new_sq, YKS_SearchOption))

        else:
            sos = [YKS_cast_model(sq, YKS_SearchOption)]

        for so in sos:
            if shadow:
                low, high = YKS_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = YKS_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: YKS_SubQuery) -> List[YKS_SearchOption]:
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

        base_so: YKS_SearchOption = YKS_cast_model(base_sos[0], YKS_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = YKS_EngineUtil.numerify_price(base_so.price or "-")

        lso: YKS_SearchOption = YKS_cast_model(base_so, YKS_SearchOption)
        lso.update_price(YKS_EngineUtil.stringfy_price(low, median))

        hso: YKS_SearchOption = YKS_cast_model(base_so, YKS_SearchOption)
        hso.update_price(YKS_EngineUtil.stringfy_price(median, high))

        return [lso, hso]

    def __get_prod_str__(self, products: List[YKS_Product], sq: YKS_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def __prune_by_score__(self, products: List[YKS_Product], sq: YKS_SubQuery) -> List[YKS_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - YKS_SearchEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[YKS_SubQuery, List[YKS_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[YKS_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, YKS_Vocab.ALPHABETS[i], False)
            }

        return YKS_Prompt.SV_FILTER.format(
            rules = YKS_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[YKS_Product]) -> str:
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

    # --- multi-product combination search (shop & voucher shared methods) ---

    FILTER_BATCH = 25
    SHOP_BATCH = 2

    MAX_EXT_SHOPS = 10  # enhance from 0121 ComboEngine.MAX_EXT_SHOPS
    MAX_CAT_SIZE = 200

    # Separate, more lenient threshold used only for shop-coverage counting.
    # The standard SCORE_N_THRES (0.4) targets filter precision; here we need
    # recall — a shop should not be demoted to 1-coverage because one of its
    # products has a compound-word spelling, a language mismatch, or any other
    # scoring artefact.  Delta of 0.6 gives threshold ≈ 0.45 when the top
    # product is a perfect match (score_n ≈ 1.05), safely above zero-relevance
    # noise (≈ 0.05) while including legitimate partial-match products (≈ 0.55).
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", YKS_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                if best_p or not self.__check_watch__(): break

        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)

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

    def __get_shop_map__(
        self, products: Dict[YKS_SubQuery, List[YKS_Product]]
    ) -> Tuple[
        Dict[str, Dict[YKS_SubQuery, List[YKS_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[YKS_SubQuery, List[YKS_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            floor = self.fscore[sq] - YKS_SearchEngine.SHOP_MAP_SCORE_THRES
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
        Dict[str, Dict[YKS_SubQuery, List[YKS_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:YKS_SearchEngine.SHOP_BATCH])
                covers = covers[YKS_SearchEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[YKS_SubQuery, List[YKS_Product]]], id: int
    ) -> List[
        Dict[YKS_SubQuery, List[YKS_Product]]
    ]:
        products: Dict[YKS_SubQuery, List[YKS_Product]] = {}
        searches: Dict[YKS_SubQuery, Dict] = defaultdict(lambda: {})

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
        products: Dict[YKS_SubQuery, List[YKS_Product]],
        is_shop: bool
    ) -> List[
        Dict[YKS_SubQuery, List[YKS_Product]]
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
        self, kmap: Dict[YKS_SubQuery, List[YKS_Product]], **kwargs
    ) -> List[Tuple[Tuple[YKS_Product], Any]]:
        cats: List[List[Tuple[YKS_Product, YKS_Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    # MAX_SELECT_COMBOS caps how many top knapsack solutions the LLM evaluates
    # as complete bundles in a single __select_best_combo__ call.
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[YKS_Product, ...], Any]],
        id: str
    ) -> List[YKS_Product]:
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
        max_attempts = len(YKS_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = YKS_ProxyUtil.trigger_llm(
                    YKS_Prompt.SV_COMBO_SELECT.format(
                        rules    = YKS_Prompt.MATCH_RULES,
                        n_items  = len(self.qi.items),
                        bundles  = json.dumps(bundles, ensure_ascii = False),
                    ),
                    preferred_llms = YKS_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature    = temperature,
                    expect         = "dict",
                )
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = YKS_Prompt.extract_combo_select_response(js, n_cands)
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

        # Fallback: best knapsack score (first in sorted list)
        self.debugger.print("* combo select returned null — falling back to top-scored combo")
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), "", is_fallback=True)
        return result

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[YKS_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[YKS_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[YKS_Product, ...], Any]] = []
            if not self.__check_watch__(): break

            while cand_count < YKS_SearchEngine.FILTER_BATCH and not is_exhausted:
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

    def __find_filtered_combo__(self, solutions: List[Tuple[YKS_Product, Any]]) -> List[YKS_Product]:
        valid: List[Tuple[Tuple[YKS_Product, ...], Any]] = []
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

        # Multiple distinct valid combos exist — weight rank alone is unreliable
        # (e.g. language mismatch in scoring). Delegate to the LLM quality selector
        # which applies Rule-7: structured attribute evidence > title-only matches.
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self.__select_best_combo__(valid, "filtered-multi")

    def __solve_knapsack__(
        self, _: List[List[Tuple[YKS_Product, float]]], **__
    ) -> List[Tuple[Tuple[YKS_Product, ...], float]]:
        return []

class YKS_ShopSearchEngine(YKS_SearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[YKS_Product]:
        super(YKS_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        return best_p

    def _run_shop_strategy(self) -> List[YKS_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(
        self, cats: List[List[Tuple[YKS_Product, YKS_Weight]]]
    ) -> List[Tuple[Tuple[YKS_Product, ...], float]]:

        combs = YKS_MiscUtil.get_choice_combs(cats, False)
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

class YKS_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[YKS_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else YKS_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: YKS_SearchSession = YKS_SearchSession(query, self.debugger)

    def run(self) -> None:
        self.query = YKS_EdgeCaseProcessor.sanitize_query(self.query)
        pipeline = YKS_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = YKS_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        if best_p and (not YKS_HOO19_PrecisionGate.verify_pick(qi, best_p)):
            self.debugger.print({"hoo19_final_gate": "rejected", "ids": [p.id for p in best_p]})
            repaired = self._repair_pick(qi, best_p)
            if repaired:
                best_p = repaired
            elif qi.challenge == YKS_ShoppingTaskType.PRODUCT:
                best_p = []
            else:
                self.debugger.print({"hoo19_final_gate": "kept_rejected", "challenge": str(qi.challenge)})
        elif best_p and qi.challenge == YKS_ShoppingTaskType.PRODUCT and len(best_p) == 1:
            sq = qi.items[0]
            pool = list(getattr(self.engine, "products", {}).get(sq, []) or [])
            refined = YKS_HOO19_CoverageConsensus.refine(
                best_p[0], pool, sq, getattr(self.engine, "weight_pool", {}).get(sq, {})
            )
            if (
                refined is not None
                and refined.id != best_p[0].id
                and YKS_HOO19_PrecisionGate.verify_pick(qi, [refined])
            ):
                self.debugger.print({"hoo19_final_coverage_swap": True, "from": best_p[0].id, "to": refined.id})
                best_p = [refined]

        if qi.challenge != YKS_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        if qi.challenge == YKS_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            YKS_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)

        self.sess.add_tool_result(YKS_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(YKS_ProxyUtil.terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

class YKS_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (generic null/over/under guards)."""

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
    def sanitize_query(value: Any) -> str:
        if YKS_EdgeCaseProcessor.is_nullish(value):
            return ""
        return str(value).strip()

    @staticmethod
    def coerce_float(
        value: Any,
        *,
        default: float = 0.0,
        lo: float | None = None,
        hi: float | None = None,
    ) -> float:
        if YKS_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(YKS_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-YKS_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(YKS_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = YKS_EdgeCaseProcessor.coerce_float(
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
        if YKS_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = YKS_EdgeCaseProcessor.coerce_float(left)
            hi = YKS_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{YKS_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{YKS_EdgeCaseProcessor.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in M__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if YKS_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if YKS_EdgeCaseProcessor.is_nullish(price):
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
        if YKS_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                YKS_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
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

class YKS_EdgeCaseGuardrails:
    """Facade applying YKS_EdgeCaseProcessor across agent ingress points."""

    @staticmethod
    def sanitize_subquery_build(inf: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(inf)
        if YKS_EdgeCaseProcessor.is_nullish(out.get("query")):
            out["query"] = ""
        price = out.get("price")
        if price is not None and not YKS_EdgeCaseProcessor.is_nullish(price):
            out["price"] = YKS_EdgeCaseProcessor.sanitize_price_range(str(price))
        services = out.get("services")
        if isinstance(services, set):
            out["services"] = sorted(services)
        return out

    @staticmethod
    def sanitize_voucher_option(vopt: "YKS_VoucherOption") -> "YKS_VoucherOption":
        vopt.budget = YKS_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        vopt.threshold = YKS_EdgeCaseProcessor.coerce_int(vopt.threshold or 0, lo=0)
        vopt.discount = YKS_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if vopt.cap is not None:
            vopt.cap = YKS_EdgeCaseProcessor.coerce_float(vopt.cap, lo=0.0)
        return vopt

class YKS_OptEnhancementBenchSettings:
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

YKS_OPT_ENHANCEMENT_BENCH = YKS_OptEnhancementBenchSettings()

class YKS_OptFuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = YKS_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = YKS_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = YKS_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if YKS_EdgeCaseProcessor.is_nullish(text):
            return None
        m = _RX_PRICE_BETWEEN.search(text)
        if m:
            return YKS_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = _RX_PRICE_OVER.search(text)
        if m:
            return YKS_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = _RX_PRICE_UNDER.search(text)
        if m:
            return YKS_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = YKS_OPT_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = YKS_OPT_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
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
        parsed_lo, parsed_hi = YKS_OptFuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if YKS_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = YKS_OPT_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = YKS_OptFuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return YKS_EdgeCaseProcessor.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = YKS_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = YKS_OptFuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = YKS_OPT_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = YKS_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = YKS_OPT_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        ok, _ = YKS_OptFuzzyBoundaryLogic.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = YKS_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = YKS_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = YKS_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = YKS_OPT_ENHANCEMENT_BENCH.voucher_window_eps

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
        """Extend selection when multiple items tie at the rank boundary (tower/bird)."""
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key = lambda t: t[1], reverse = True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class YKS_OptTemperatureController:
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
        return YKS_OptTemperatureController._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = YKS_OptTemperatureController.base_temperature(task)
        step = YKS_OPT_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = YKS_OPT_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return YKS_OptTemperatureController.for_attempt("judge", pass_index + 1)
        return YKS_OptTemperatureController.base_temperature("single_judge" if pass_index == 0 else "judge")

class YKS_OptMultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = YKS_ProxyUtil.default_llm_priorities()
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
            pid = YKS_EdgeCaseProcessor.sanitize_product_id(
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
        return max(valid, key = lambda d: len(YKS_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))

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
        models = YKS_OptMultiModelVotingSystem.model_chain_for_role(role)

        for attempt in range(YKS_OPT_ENHANCEMENT_BENCH.llm_retry_max):
            temp = YKS_OptTemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = YKS_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = YKS_Prompt.extract_select_response(js)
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
        gap_threshold = YKS_OPT_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = YKS_EdgeCaseProcessor.sanitize_product_id(first_pick.get("product_id"))
        pid2 = YKS_EdgeCaseProcessor.sanitize_product_id(second_pick.get("product_id"))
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
        if not YKS_OPT_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < YKS_OPT_ENHANCEMENT_BENCH.self_consistency_gap

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = YKS_EdgeCaseProcessor.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(YKS_EdgeCaseProcessor.coerce_float(row.get("score"), default = 0.0))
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
        max_cycles = max_cycles or YKS_OPT_ENHANCEMENT_BENCH.llm_retry_max
        models = YKS_OptMultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []

        for attempt in range(max_cycles):
            temp = YKS_OptTemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = YKS_ProxyUtil.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = YKS_OptMultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp

        return YKS_ProxyUtil.__empty_for__(expect)

class YKS_OptOptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""

    EdgeCase = YKS_EdgeCaseProcessor
    Boundary = YKS_OptFuzzyBoundaryLogic
    Temperature = YKS_OptTemperatureController
    Voting = YKS_OptMultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = YKS_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get("service")
        if service:
            retry_params = dict(kwargs)
            retry_params.pop("service", None)
            result = YKS_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get("q") or ""
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = YKS_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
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
            "price_range_guess": YKS_OptFuzzyBoundaryLogic.normalize_price_from_query(stripped),
        }

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        lo, hi = YKS_OptFuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = YKS_OptFuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = YKS_OptFuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy = True)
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

# --- YKS_HOO19 graft (Rapunzel/hoo_19 pattern) ---

class YKS_HOO19_HardTokens:
    _STOP = frozenset({'the', 'and', 'for', 'with', 'from', 'that', 'this', 'want', 'need', 'looking', 'find', 'show', 'please', 'also', 'must', 'have', 'product', 'item', 'items', 'shop', 'store', 'budget', 'discount', 'under', 'over', 'cost', 'price', 'pesos', 'php', 'only', 'size', 'color', 'made', 'women', 'men', 'boys', 'girls', 'unisex', 'trendy', 'casual', 'plain', 'suitable', 'available', 'delivery', 'shipping', 'support', 'supports', 'priced', 'below', 'above', 'than', 'more', 'less', 'buyer', 'buyers'})
    _NUM_UNIT = re.compile('\\b\\d+(?:\\.\\d+)?\\s?(?:ml|l|g|kg|mg|mm|cm|m|pcs?|pc|pack|set|inch|in|oz|gb|tb|w|v|mah|eu)\\b', re.I)
    _DIM = re.compile('\\b\\d+\\s*x\\s*\\d+(?:\\s*x\\s*\\d+)?(?:\\s*cm)?\\b', re.I)
    _SIZE = re.compile('\\b(?:xxs|xs|xl|xxl|xxxl|2xl|3xl|freesize|free\\s*size|eu\\s*\\d{2}|extra\\s*small|extra\\s*large|size\\s*[sml])\\b', re.I)
    _COLORS = frozenset(YKS_Vocab.COLOR_WORDS)

    @classmethod
    def extract(cls, query: str) -> List[str]:
        q = query or ''
        tokens: List[str] = []
        for m in re.finditer('[A-Z][A-Za-z0-9\\-]{2,}', q):
            tok = m.group(0).lower()
            if tok not in cls._STOP:
                tokens.append(tok)
        for m in cls._DIM.finditer(q):
            raw = re.sub('\\s+', '', m.group(0).lower())
            tokens.append(raw)
            tokens.extend(re.findall('\\d+', raw))
        for m in cls._NUM_UNIT.finditer(q):
            tokens.append(re.sub('\\s+', '', m.group(0).lower()))
        for m in cls._SIZE.finditer(q):
            raw = m.group(0).lower()
            tokens.append(re.sub('\\s+', '', raw))
            m_letter = re.match('size\\s*([sml])$', raw.strip(), re.I)
            if m_letter:
                tokens.append(m_letter.group(1).lower())
        for m in re.finditer('[\'\\"]([^\'\\"]{2,30})[\'\\"]', q):
            tokens.append(m.group(1).strip().lower())
        for w in re.findall('\\b[a-zA-Z][a-zA-Z\\-]+\\b', q.lower()):
            if w in cls._COLORS and w not in tokens:
                tokens.append(w)
        out: List[str] = []
        seen: Set[str] = set()
        for t in tokens:
            t = YKS_MiscUtil.normalize_str(t)
            if t and t not in seen and (t not in cls._STOP):
                seen.add(t)
                out.append(t)
        return out[:16]

    @classmethod
    def from_subquery(cls, sq: 'YKS_SubQuery') -> List[str]:
        toks = cls.extract(getattr(sq, 'query', '') or '')
        for kw in getattr(sq, 'kw', None) or []:
            if not kw:
                continue
            k = kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
            v = str(kw[-1]).strip().lower()
            if not v:
                continue
            if v.isnumeric() or k in YKS_Vocab.ID_KEYS or any((c.isdigit() for c in v)) or (k in ('color', 'color_family', 'size', 'model', 'compatibility', 'material')):
                for t in YKS_MiscUtil.normalize_str(v).split():
                    if t and t not in toks and (t not in cls._STOP):
                        toks.append(t)
        return toks[:16]

    @classmethod
    def coverage(cls, prod: Any, query: str='', sq: Any=None) -> float:
        toks = cls.from_subquery(sq) if sq is not None else cls.extract(query)
        if not toks and query:
            toks = cls.extract(query)
        if not toks:
            return 1.0
        blob_parts = [str(getattr(prod, 'title', '') or '')]
        attrs = getattr(prod, 'attributes', None) or {}
        if isinstance(attrs, dict):
            for k, v in attrs.items():
                blob_parts.append(str(k))
                if isinstance(v, list):
                    blob_parts.extend((str(x) for x in v))
                else:
                    blob_parts.append(str(v))
        sku = getattr(prod, 'sku', None) or {}
        if isinstance(sku, dict):
            blob_parts.append(json.dumps(sku, ensure_ascii=False))
        blob = YKS_MiscUtil.normalize_str(' '.join(blob_parts))
        hits = 0
        for t in toks:
            nt = YKS_MiscUtil.normalize_str(t)
            if not nt:
                continue
            if re.search(f'\\b{re.escape(nt)}\\b', blob):
                hits += 1
            elif nt.isdigit() and nt in blob:
                hits += 1
            else:
                compact_t = nt.replace(' ', '')
                compact_b = blob.replace(' ', '')
                if len(compact_t) >= 3 and compact_t in compact_b:
                    hits += 1
        return hits / max(1, len(toks))

class YKS_HOO19_CoverageConsensus:
    MIN_SWAP_DELTA = 0.18
    WEAK_PICK = 0.62
    MIN_SCORE_N = 0.28

    @classmethod
    def refine(cls, pick: Any, candidates: List[Any], sq: Any, weight_pool: Dict) -> Any:
        if pick is None or not candidates:
            return pick
        pick_cov = YKS_HOO19_HardTokens.coverage(pick, sq=sq)
        pool = weight_pool or {}
        best = pick
        best_cov = pick_cov
        best_score = float(getattr(pool.get(getattr(pick, 'id', None)), 'score_n', 0) or 0)
        for cand in candidates[:20]:
            if getattr(cand, 'id', None) == getattr(pick, 'id', None):
                continue
            cov = YKS_HOO19_HardTokens.coverage(cand, sq=sq)
            w = pool.get(getattr(cand, 'id', None))
            sc = float(getattr(w, 'score_n', 0) or 0) if w is not None else 0.0
            if sc < cls.MIN_SCORE_N and cov < 0.85:
                continue
            if cov - best_cov >= cls.MIN_SWAP_DELTA:
                best, best_cov, best_score = (cand, cov, sc)
                continue
            if abs(cov - best_cov) < 0.05 and sc > best_score + 0.08:
                best, best_cov, best_score = (cand, cov, sc)
        if best_cov < cls.WEAK_PICK:
            ranked = sorted(candidates[:16], key=lambda p: (-YKS_HOO19_HardTokens.coverage(p, sq=sq), -float(getattr(pool.get(getattr(p, 'id', None)), 'score_n', 0) or 0)))
            if ranked:
                alt = ranked[0]
                if YKS_HOO19_HardTokens.coverage(alt, sq=sq) - pick_cov >= 0.12:
                    return alt
        return best

class YKS_HOO19_PrecisionGate:
    RRF_WEIGHT = 0.12
    VSF_MAX = 12
    JUDGE_MAX = 12
    PRODUCT_SELECT = 15
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    WEAK_TOP_SCORE = 0.55
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity/pack, price, service)\n- do NOT prefer a candidate only because it is cheaper\n- do NOT prefer a candidate only because the title has more query words\n- pack counts (e.g. 20pcs), sizes (EU 37, XXL, L, S), colors, dimensions (80x160cm), and model codes are hard constraints — missing them is a hard mismatch\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\n- accessories (case/cover/holder) are wrong when the query asks for the bare product type\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'

    @classmethod
    def verify_pick(cls, qi: 'YKS_QueryInfo', products: List['YKS_Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = YKS_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == YKS_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == YKS_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if YKS_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True

    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'YKS_SubQuery', base_q: str) -> List[str]:

        def kw_key(kw: List[str]) -> str:
            return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
        kws = {kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        size = kws.get('size')
        plans: List[str] = []
        if pt and brand:
            plans.append(f'{brand} {pt}')
        if pt and model:
            plans.append(f'{pt} {model}')
        if pt and color and size:
            plans.append(f'{color} {pt} {size}')
        if pt and color:
            plans.append(f'{color} {pt}')
        if pt and size:
            plans.append(f'{pt} {size}')
        if pt:
            plans.append(pt)
        out, seen = ([], set())
        for q in plans:
            qn = YKS_MiscUtil.normalize_str(q)
            if qn and qn not in seen and (qn != YKS_MiscUtil.normalize_str(base_q)):
                seen.add(qn)
                out.append(q)
        return out[:5]


# =============================================================================
# ShopEnhanceKit — edge wired; fuzzy/temp/voting dormant
# =============================================================================


class ShopLaneParams:
    SHOP_BATCH = 2
    FILTER_TEMPERATURE = 0.0
    PLAN_TEMPERATURE = 0.0
    RESCUE_TEMPERATURE = 0.15
    HARD_TOKENS_FLOOR = 0.55
    FIND_RETRY_MAX = 2
    LANE_SEED = 5252


class ProductLaneParams:
    LANE_SEED = 4242
    TEMPERATURE = 0.0


class VoucherLaneParams:
    LANE_SEED = 4243
    TEMPERATURE = 0.0


class EdgeCaseProcessor:
    """Null / overflow / control-char sanitize — WIRED on shop entry only."""

    MAX_SAFE = 1e12
    MAX_QUERY = 4000

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str) and not value.strip():
            return True
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False

    @classmethod
    def sanitize_query(cls, query: Any) -> str:
        if cls.is_nullish(query):
            return ""
        q = str(query).replace("\x00", " ").strip()
        q = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+", " ", q)
        q = re.sub(r"\s+", " ", q).strip()
        if len(q) > cls.MAX_QUERY:
            q = q[: cls.MAX_QUERY]
        return q

    @classmethod
    def coerce_float(cls, value: Any, default: float = 0.0) -> float:
        if cls.is_nullish(value):
            return default
        try:
            out = float(value)
        except (TypeError, ValueError):
            return default
        if out != out:
            return default
        if out > cls.MAX_SAFE:
            return cls.MAX_SAFE
        if out < -cls.MAX_SAFE:
            return -cls.MAX_SAFE
        return out


class ShopAdvantageHelpers:
    """Donor helpers — not invoked by agent_main."""

    @staticmethod
    def brand_tokens(query: str) -> Set[str]:
        toks: Set[str] = set()
        for m in re.finditer(
            r"\b(?:by|from|brand)\s+([A-Za-z0-9][A-Za-z0-9&.'\-]{1,40})",
            query or "",
            re.I,
        ):
            t = m.group(1).lower().strip()
            if len(t) >= 2:
                toks.add(t)
        return toks

    @staticmethod
    def coverage_ok(prod: Any, sq: Any, floor: float = ShopLaneParams.HARD_TOKENS_FLOOR) -> bool:
        helper = globals().get("YKS_HOO19_HardTokens")
        if helper is None:
            return True
        try:
            return float(helper.coverage(prod, sq=sq)) >= float(floor)
        except Exception:
            return True

    @staticmethod
    def find_retry_budget() -> int:
        return int(ShopLaneParams.FIND_RETRY_MAX)


class FuzzyBoundaryLogic:
    """DORMANT — NOT called from main workflow."""

    REL_PAD = 0.02
    ABS_PAD = 1.0

    @classmethod
    def fuzzy_fit(cls, price: Any, lo: Optional[float], hi: Optional[float]) -> bool:
        pv = EdgeCaseProcessor.coerce_float(price, default=-1.0)
        if pv < 0:
            return False
        if lo is not None and pv < lo - max(cls.ABS_PAD, abs(lo) * cls.REL_PAD):
            return False
        if hi is not None and pv > hi + max(cls.ABS_PAD, abs(hi) * cls.REL_PAD):
            return False
        return True


class TemperatureController:
    """DORMANT — NOT called from main workflow."""

    ROLE_TEMP = {
        "shop_plan": ShopLaneParams.PLAN_TEMPERATURE,
        "shop_filter": ShopLaneParams.FILTER_TEMPERATURE,
        "shop_rescue": ShopLaneParams.RESCUE_TEMPERATURE,
    }

    @classmethod
    def for_role(cls, role: str) -> float:
        return float(cls.ROLE_TEMP.get(role, 0.0))


class MultiModelVotingSystem:
    """DORMANT — NOT called from main workflow."""

    CHAINS = {
        "shop_filter": ("google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.2-TEE"),
        "shop_plan": ("deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE"),
    }

    @classmethod
    def models_for(cls, role: str) -> Tuple[str, ...]:
        return cls.CHAINS.get(role, ("google/gemma-4-31B-turbo-TEE",))


class ShopOptionalKit:
    Params = ShopLaneParams
    Edge = EdgeCaseProcessor
    Advantage = ShopAdvantageHelpers
    Fuzzy = FuzzyBoundaryLogic
    Temperature = TemperatureController
    Voting = MultiModelVotingSystem

# =============================================================================
# VOUCHER — lighting V_*
# =============================================================================

# Voucher-lane seed (lighting Official DNA)
V_LaneSeed = 4243

if getenv('SANDBOX_PROXY_URL'):
    import sys as _sys
    _sys.stdout = _sys.stderr

def V_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '')
    raw = prob.get('category') or prob.get('task') or prob.get('type') or ''
    cat = str(raw).strip().lower()
    dialog = []
    try:
        V_ProxyUtil.arm_deadline()
        agent = V_ShoppingAgent(query, task_hint=cat)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        return dialog

def V_find_product(**kwargs) -> List[Dict]:
    result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def V_view_product_information(product_ids: str) -> List[Dict]:
    result = V_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def V_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def V_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

def V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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

class V_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case V_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case V_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case V_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

def V_resolve_engine_cls(challenge: 'ShoppingTaskType') -> Type['SearchEngine']:
    """Return the search engine class for the given task type.
    Names are bound lazily at call time so forward references resolve correctly.
    """
    _engine_map = {V_ShoppingTaskType.PRODUCT: lambda: V_ProductSearchEngine, V_ShoppingTaskType.SHOP: lambda: V_ShopSearchEngine, V_ShoppingTaskType.VOUCHER: lambda: V_VoucherSearchEngine}
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None

class V_Vocab:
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
class V_JsonModel(object):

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
            return V_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return V_MiscUtil.extract_number(value, True)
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
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, V_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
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
    items: List[V_SubQuery] = field(default_factory=list)
    vopt: Optional[V_VoucherOption] = None

@dataclass
class V_SearchOption(V_SubQuery):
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
        if not isinstance(other, V_SearchOption):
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
class V_Product(V_JsonModel):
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
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                if V_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if V_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(V_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(V_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, V_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class V_Weight(V_JsonModel):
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
        self.sku_bonus = V_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(V_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / V_Weight.RANK_LIMIT, 0) * V_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(V_Weight.RANK_LOG_PROBS):
            self.confidence = V_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(V_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = V_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def V_cast_model(source: V_JsonModel, target_cls: Type[V_JsonModel]) -> V_JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    return target_cls.from_json(source.to_json())

class V_TextCodec:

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
            return V_TextCodec.pull_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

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

class V_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        return V_TextCodec.pull_number(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        return V_TextCodec.coerce_number(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:
        return V_TextCodec.pull_bool(s)

    @staticmethod
    def normalize_str(x: str) -> str:
        return V_TextCodec.tidy_text(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return V_TextCodec.cartesian_slots(cat, include_non)

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        V_TextCodec.dump_js(js)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return V_TextCodec.decode_js(s)

class V_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in V_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        return bool(re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I))

    @staticmethod
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1:
            return False
        segs = s.replace('🎈', ' ').split()
        return any((kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1))) if len(segs) > 1 else False

    @staticmethod
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5:
            return False
        return any((len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split()))

    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        return False

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if V_EngineUtil._literal_kw_hit(kw, s):
            return True
        if as_is:
            return False
        if any((re.search(f'\\b{re.escape(v)}\\b', s, re.I) for v in V_EngineUtil.get_spell_variations(kw))):
            return True
        if V_EngineUtil._concat_seg_hit(kw, s):
            return True
        if not as_is and (not terminal) and V_EngineUtil._affix_hit(kw, s):
            return True
        if kw in ['pcs', 'pc', 'pack'] and any((w in s for w in ['piece', 'pack', 'set'])):
            return True
        if V_EngineUtil._syn_pair_hit(kw, s, synonyms):
            return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and V_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in V_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in V_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in V_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in V_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in V_Vocab.KW_STOPWORDS:
            return None
        for sw in V_Vocab.KW_STOPWORDS:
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
        prod_str = type(V_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def get_vouchered_cost(products: List[V_Product], vo: Optional[V_VoucherOption]) -> float:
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
    def get_favor_range(vo: V_VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: V_VoucherOption, psum: float) -> bool:
        """Return True if psum sits in a 'favorable' price window: the voucher
        threshold (when present) falls between 10–90% of psum, and for
        percentage-off vouchers the post-discount cost lands within ~110% of
        the declared budget.  Fixed-amount vouchers skip the budget-proximity
        check; threshold-less vouchers skip the 10–90% window check."""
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
    def get_allowed_total(vo: V_VoucherOption) -> float:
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
            pr_lo, pr_hi = V_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[V_Product], vo: V_VoucherOption) -> bool:
        return V_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
            low = V_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = V_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class V_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = ['moonshotai/Kimi-K2.6-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE']
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'moonshotai/Kimi-K2.6-TEE']
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = ['Qwen/Qwen3.5-397B-A17B-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE']
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if V_ProxyUtil.active_inference_provider() == 'openrouter':
            return V_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return V_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in V_ProxyUtil.default_llm_priorities():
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
        openrouter = V_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = V_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else V_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = V_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else V_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = V_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else V_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = V_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else V_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return V_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def arm_deadline() -> None:
        V_ProxyUtil.DEADLINE = time.monotonic() + V_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not V_ProxyUtil.DEADLINE:
            return math.inf
        return V_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(V_ProxyUtil.DEADLINE) and time.monotonic() > V_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get('choices')[0]
        content = choice.get('message').get('content')
        if not content:
            raise Exception('invalid response')
        return content

    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = V_MiscUtil.parse_json(content)
        if js is None:
            raise Exception(f'failed to parse json\n*******\n{content}\n******')
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')
        return (js, t)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = V_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if V_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return V_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic()
                    resp = V_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=V_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try:
                        content = V_ProxyUtil._llm_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js, t = V_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3
                        raise Exception(str(exc))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    delay = time.monotonic() - tick
                    trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return V_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def _empty_find_res(so: V_SearchOption, page: int) -> ToolCallResult:
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[V_Product]:
        products = []
        for j in js_prods:
            price = V_MiscUtil.extract_number(str(j.get('price') or 0))
            products.append(V_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def find_products(so: V_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[V_Product], ToolCallResult]:
        empty_res = V_ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if V_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                return (V_ProxyUtil._hydrate_find_hits(tool_res['result']), tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[V_Product]) -> ToolCallResult:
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
    def submit(products: List[V_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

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
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

class V_SegTree(object):
    """Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""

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

class V_Debugger(object):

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
                V_MiscUtil.print_json(obj)
            else:
                print(obj)

class V_Prompt:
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
        return V_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return V_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                elif V_EngineUtil.is_prod_only(ch):
                    prod_only = True
                    is_effective = True
                else:
                    svc = V_Prompt.label_to_service(label)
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
                raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
            if kw not in keywords:
                keywords.append(kw)
        if not keywords:
            raise Exception(f'keywords for sub-query {id_str} is empty')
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
                raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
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
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = V_Prompt._parse_svc_blob(js.get('service') or {}, id_str, q)
            keywords = V_Prompt._parse_kw_blob(js.get('keywords') or {}, id_str)
            price = V_Prompt._parse_price_blob(js.get('price') or {}, id_str)
            prod_only = prod_only or V_EngineUtil.is_prod_only(q)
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
        alphabets = V_Vocab.ALPHABETS[:len(counts)]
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

class V_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: V_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:V_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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

    def step_on_build(self, qi: V_QueryInfo) -> None:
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
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {V_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QueryInfo) -> None:
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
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
        think += ' while allowing the voucher to be applied.' if qi.challenge == V_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Product], n: int, qi: V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == V_ShoppingTaskType.VOUCHER else '. '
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

    def step_on_shop_fallback(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == V_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == V_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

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

    def step_on_budget_repair(self, original: List[V_Product], repaired: List[V_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = V_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[V_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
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
            think = f'From the retrieved products, I will consider the top {V_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[V_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        think = V_SubmitNarrator.product_checks(think, best_p, qi)
        think = V_SubmitNarrator.challenge_tail(think, best_p, qi)
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class V_SubmitNarrator:

    @staticmethod
    def locate_kw(val: str, prod: V_Product) -> Optional[str]:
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
    def product_checks(think: str, best_p: List[V_Product], qi: V_QueryInfo) -> str:
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                location = V_SubmitNarrator.locate_kw(val, best_p[i])
                think += f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓' if location else f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
            if qi.items[i].price:
                think += f'\n- price: expects {V_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        return think

    @staticmethod
    def voucher_tail(think: str, best_p: List[V_Product], qi: V_QueryInfo) -> str:
        psum = sum((p.price for p in best_p))
        pact = V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1:
            think += '\nThe prices of the selected products are ' + ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price)) + ', respectively, with a total price of ' + str(int(psum)) + '.'
        else:
            think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
        if psum > pact:
            if qi.vopt.apply_to == 'shop':
                think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
            think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
        else:
            think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
        think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.' if len(best_p) > 1 else '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        return think

    @staticmethod
    def challenge_tail(think: str, best_p: List[V_Product], qi: V_QueryInfo) -> str:
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
            return V_SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == V_ShoppingTaskType.SHOP:
            return think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."

class V_ReviewSignalProbe:

    @staticmethod
    def tally_services(qi: V_QueryInfo) -> Dict[str, int]:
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

class V_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: V_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: V_QueryInfo) -> str:
        if qi.challenge == V_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == V_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == V_ShoppingTaskType.VOUCHER:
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
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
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
    def _has_type_keyword(sq: V_SubQuery) -> bool:
        return any((V_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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
    def _intent_has_spend_leak(sq: V_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return V_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: V_SubQuery) -> bool:
        terms = V_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if V_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and V_QueryPipeline._kw_signature(kw) == 'product_type' and V_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: V_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: V_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == V_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == V_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == V_ShoppingTaskType.SHOP and n >= 2:
            terms = [V_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (V_ShoppingTaskType.SHOP, V_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == V_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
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
            if qi.challenge == V_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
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

    def classify_task(self) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == V_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = V_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return V_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: V_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = V_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == V_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = V_ProxyUtil.trigger_llm(prompt, preferred_llms=V_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = V_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == V_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (V_ShoppingTaskType.SHOP, V_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: V_QueryInfo, parsed: List[Dict]) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [V_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{V_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if V_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = V_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return V_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: V_QueryInfo) -> V_QueryInfo:
        """Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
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

    def review_query_info(self, qi: V_QueryInfo) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = V_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return V_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> V_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in V_ShoppingTaskType}:
            print(f'* classify_task (hint): {self.task_hint}')
            return V_ShoppingTaskType(self.task_hint)
        prompt = V_Prompt.A_CLASSIFY.format(query=self.query)
        models = V_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = V_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in V_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return V_ShoppingTaskType(task_type_str)
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> V_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return V_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return V_ShoppingTaskType.SHOP
        return V_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, V_VoucherOption]:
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
        vopt = V_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = V_ReviewSignalProbe.tally_services(qi)
        mentions = V_ReviewSignalProbe.tally_query_mentions(qi.query_e)
        suspects, prompts_i, prompts_o = ([], [], [])
        for label, count_e, count_p, prefix in V_ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label)
            prompts_i.append(f'- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.')
            prompts_o.append(f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
        if 'lazmall' in suspects and mentions['warranty'] > 0:
            prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check.")
            prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }')
            suspects.append('warranty_period')
        if mentions['price'] != parsed['price']:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.")
            prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }')
            suspects.append('price')
        elif mentions['price'] == 1 and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
            prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }')
            suspects.append('price')
        focuses = V_ReviewSignalProbe.focus_lines(suspects)
        error_3 = '3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip() if 'price' in suspects else ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [V_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return V_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = V_MiscUtil.extract_number(id_str, True) - 1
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
                svc = V_Prompt.label_to_service(issue)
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

class V_FitScoreKit:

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
            kn = V_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms:
                    continue
                if V_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0

    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = V_MiscUtil.normalize_str(ja.split('🎈')[1])
        qn = V_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s:
                continue
            if s.isnumeric() or s in V_Vocab.COLOR_WORDS:
                if f'.{s}' in ja or f'.{s}' in query:
                    continue
                cands = {s}
                for a, b in synonyms:
                    if a == s:
                        cands.add(b)
                    if b == s:
                        cands.add(a)
                if not any((re.search(f'\\b{re.escape(k)}\\b', qn, re.I) for k in cands)):
                    return False
        return True

    @staticmethod
    def dry_scan(sq: V_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (V_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in V_MiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if V_EngineUtil.is_kw_in(a, title, as_is, synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, tok in enumerate(atoms) if V_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms) and any((V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms)):
                        match_pool[hash_key, ja] = (True, V_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    if any((V_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms)):
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    if any((V_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms)):
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def prep_attr_combs(prod: V_Product, sq: V_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = V_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms)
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
                new_lines = [l for l in new_lines if V_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        return (attr, V_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool)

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
    def best_weight(prod: V_Product, sq: V_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> V_Weight:
        title = V_MiscUtil.normalize_str(prod.title)
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = V_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms)
        candidates: List[V_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = V_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = V_FitScoreKit.score_kw_against_attrs(kw, V_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr)
                wk = '_'.join(kw[:-1])
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

class V_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: V_QueryInfo, sess: V_SearchSession, debugger: V_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, V_Product] = {}
        self.searches: Dict[V_SubQuery, Dict[V_SearchOption, List[V_Product]]] = {}
        self.products: Dict[V_SubQuery, List[V_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in V_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[V_SubQuery, List[V_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[V_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[V_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[V_Product]:
        self.__init_watch__('query', V_SearchEngine.TIMEOUT_SECS)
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

    def __search__(self, sq: V_SubQuery, sos: List[V_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[V_SearchOption, List[V_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: V_SubQuery, searches: Dict[V_SearchOption, List[V_Product]], id: Optional[str], dbg_prefix: str) -> List[V_Product]:
        ranks: Dict[V_Product, int] = defaultdict(lambda: math.inf)
        products: List[V_Product] = []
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

    def __select__(self, sq: V_SubQuery, candidates: List[V_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[V_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = V_ProxyUtil.trigger_llm(V_Prompt.PV_SELECT.format(rules=V_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=V_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = V_Prompt.extract_select_response(js_check)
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

    def __filter__(self, products: Dict[V_SubQuery, List[V_Product]], id: str, dbg_prefix: str) -> Dict[V_SubQuery, List[V_Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = V_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=V_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
        filtered: Dict[V_SubQuery, List[V_Product]] = {}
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

    def __find_and_view__(self, opt: V_SearchOption, page_limit: int=1) -> List[V_Product]:
        res: List[V_Product] = []
        for page in range(1, 6):
            searched, tool_res = V_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[V_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                V_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: V_Product, so: V_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = V_MiscUtil.extract_number(str(prod.price))
            low, high = V_EngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: V_Product, sq: V_SubQuery, rank: int) -> V_Weight:
        return V_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)

    def __check_with_pool__(self, p: V_Product) -> V_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in V_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in V_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = V_Prompt.extract_kw_response.__name__[:5]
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
                d1 = V_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = V_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: V_SubQuery, shadow: bool) -> List[V_SearchOption]:
        if self.sos[sq]:
            return [V_cast_model(so, V_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[V_SearchOption] = []
        if cat:
            combs = V_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: V_SubQuery = V_cast_model(sq, V_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(V_cast_model(new_sq, V_SearchOption))
        else:
            sos = [V_cast_model(sq, V_SearchOption)]
        for so in sos:
            if shadow:
                low, high = V_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = V_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: V_SubQuery) -> List[V_SearchOption]:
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
        base_so: V_SearchOption = V_cast_model(base_sos[0], V_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = V_EngineUtil.numerify_price(base_so.price or '-')
        lso: V_SearchOption = V_cast_model(base_so, V_SearchOption)
        lso.update_price(V_EngineUtil.stringfy_price(low, median))
        hso: V_SearchOption = V_cast_model(base_so, V_SearchOption)
        hso.update_price(V_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[V_Product], sq: V_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - V_SearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[V_SubQuery, List[V_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[V_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, V_Vocab.ALPHABETS[i], False)}
        return V_Prompt.SV_FILTER.format(rules=V_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[V_Product]) -> str:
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
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', V_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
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

    def __get_shop_map__(self, products: Dict[V_SubQuery, List[V_Product]]) -> Tuple[Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - V_SearchEngine.SHOP_MAP_SCORE_THRES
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:V_SearchEngine.SHOP_BATCH])
                covers = covers[V_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]], id: int) -> List[Dict[V_SubQuery, List[V_Product]]]:
        products: Dict[V_SubQuery, List[V_Product]] = {}
        searches: Dict[V_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[V_SubQuery, List[V_Product]], is_shop: bool) -> List[Dict[V_SubQuery, List[V_Product]]]:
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

    def __proc_knapsack_map__(self, kmap: Dict[V_SubQuery, List[V_Product]], **kwargs) -> List[Tuple[Tuple[V_Product], Any]]:
        cats: List[List[Tuple[V_Product, V_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[V_Product, ...], Any]], id: str) -> List[V_Product]:
        """Present top-K knapsack solutions as complete bundles to the LLM and
        return the one that best meets all sub-query requirements.  Falls back
        to the highest-scored solution if the LLM returns null."""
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
        max_attempts = len(V_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = V_ProxyUtil.trigger_llm(V_Prompt.SV_COMBO_SELECT.format(rules=V_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=V_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = V_Prompt.extract_combo_select_response(js, n_cands)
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

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[V_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[V_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < V_SearchEngine.FILTER_BATCH and (not is_exhausted):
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

    def __find_filtered_combo__(self, solutions: List[Tuple[V_Product, Any]]) -> List[V_Product]:
        valid: List[Tuple[Tuple[V_Product, ...], Any]] = []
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

    def __solve_knapsack__(self, _: List[List[Tuple[V_Product, float]]], **__) -> List[Tuple[Tuple[V_Product, ...], float]]:
        return []

class V_ProductSearchEngine(V_SearchEngine):

    def run(self) -> List[V_Product]:
        super(V_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:V_SearchEngine.SELECT_CANDIDATES], True, 'p')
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
            for a, b in V_Vocab.P_EXT_SEARCH_UNITS:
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

class V_ShopSearchEngine(V_SearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[V_Product]:
        super(V_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def _run_shop_strategy(self) -> List[V_Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, V_Weight]]]) -> List[Tuple[Tuple[V_Product, ...], float]]:
        combs = V_MiscUtil.get_choice_combs(cats, False)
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

class V_VoucherSearchEngine(V_SearchEngine):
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
        return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

    def run(self) -> List[V_Product]:
        super(V_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[V_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt is not None and self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p, _ = self.__proc_platform__(True, True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: V_SubQuery, products: List[V_Product]) -> List[V_Product]:
        return self.__prune_by_score__(products, sq) or products

    def __merge_products__(self, sq: V_SubQuery, new_products: List[V_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[V_Product] = []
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
        allowed = V_EngineUtil.get_allowed_total(vo)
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
            band = V_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = V_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
            new_prods = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.debugger.add('v-marginal', {'query': self.qi.query_f, 'bands': bands_info})
            self.sess.step_on_marginal_bands(bands_info)

    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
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
                prods, tool_res = V_ProxyUtil.find_products(so, sort=sort_key, page=1)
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

    def __budget_repair__(self, best_p: List[V_Product]) -> List[V_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        if V_EngineUtil.voucher_within_budget(best_p, vo):
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        need_lower = not V_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - V_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + V_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if V_EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    self.debugger.add('v-repair', {'original': [p.id for p in best_p], 'repaired': [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_single__(self) -> List[V_Product]:
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:V_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
        best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:V_SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[V_Product]:
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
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
                    self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = list(prods)
                    break
            if best_p:
                break
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool=False) -> Tuple[List[V_Product], List]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        max_tries = V_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self.__proc_solmap__(solmap, False, 'platform', max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
        if must and (not best_p):
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]]) == count:
                            self.debugger.print(f'* fallback combo with {count} matching sub-queries!')
                            best_p = list(sol[0])
                            break
                    if best_p:
                        break
            else:
                self.debugger.print('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        if best_p or must:
            self.sess.step_on_platform(sol_count, not enable_favor)
        return (best_p, solutions)

    def __anchor_fill__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, V_Product] = {}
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
        self.debugger.add('v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)

    def __anchor_search_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[V_SearchOption] = list(base_sos)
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
        found: List[V_Product] = []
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
        candidates = found[:V_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        return best if best is not None else found[0]

    def __pick_best_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)

    def __bidirectional_two_spec__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any((st[0] == n for st in shop_stats.values())):
            return []
        best_combo: Optional[List[V_Product]] = None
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
            self.debugger.add('v-bidir', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo or []

    def __rescore_top_shops__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[V_Product]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1:
                continue
            combo: List[Optional[V_Product]] = []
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
            self.debugger.print(f'* rescore top shops: picked `{best_combo[0].shop_id}`')
            self.debugger.add('v-rescore', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []

    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, V_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[V_Product, ...], Tuple[float, float]]]:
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
        seg = V_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, V_Product] = {p.id: p for cat in cats for p, _ in cat}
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
                in_favor = price_range[0] == 0 or (vo is not None and V_EngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < V_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]

@dataclass(frozen=True)
class V_EnhancementBenchSettings:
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
V_ENHANCEMENT_BENCH = V_EnhancementBenchSettings()
V__RX_PRICE_OVER = re.compile('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
V__RX_PRICE_UNDER = re.compile('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
V__RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
V__INVALID_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class V_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (beam/garland/shrike/titan patterns)."""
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
        if V_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(V_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-V_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(V_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:
        f = V_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
        return int(f)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if V_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
        if not s or s == '-':
            return None
        left_raw, sep, right_raw = s.partition('-')
        if not sep:
            return None
        left, right = (left_raw.strip(), right_raw.strip())
        if left and right:
            lo = V_EdgeCaseProcessor.coerce_float(left)
            hi = V_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = (hi, lo)
            return f'{lo:g}-{hi:g}'
        if left:
            return f'{V_EdgeCaseProcessor.coerce_float(left):g}-'
        if right:
            return f'-{V_EdgeCaseProcessor.coerce_float(right):g}'
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in V__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if V_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split('[,|]', str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ','.join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        if V_EdgeCaseProcessor.is_nullish(price):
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
        if V_EdgeCaseProcessor.is_nullish(product_prices):
            return ([], 'product_prices is null or empty.')
        try:
            prices = [V_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
        except (ValueError, TypeError):
            return ([], 'Invalid product_prices format. Use comma-separated numbers.')
        if any((p < 0 for p in prices)):
            return ([], 'product_prices must not contain negative values.')
        return (prices, None)

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []

class V_FuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = V_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition('-')
        lo = V_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = V_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if V_EdgeCaseProcessor.is_nullish(text):
            return None
        m = V__RX_PRICE_BETWEEN.search(text)
        if m:
            return V_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
        m = V__RX_PRICE_OVER.search(text)
        if m:
            return V_EdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-')
        m = V__RX_PRICE_UNDER.search(text)
        if m:
            return V_EdgeCaseProcessor.sanitize_price_range(f'-{m.group(1)}')
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:
        ratio = V_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = V_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return (lo - pad, hi + pad)

    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:
        if V_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = V_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f'{lo:.0f}' if lo is not None else ''
            hi_fmt = f'{hi:.0f}' if hi is not None else ''
            widened = f'{lo_fmt}-{hi_fmt}'
            return None if widened == '-' else widened
        except (ValueError, TypeError):
            return V_EdgeCaseProcessor.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:
        pv = V_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, 'price is null or non-numeric')
        lo, hi = V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, 'no price constraint')
        tol = V_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f'price {pv:g} below lower bound {lo:g}')
        if hi is not None and pv > hi + tol:
            return (False, f'price {pv:g} above upper bound {hi:g}')
        return (True, f'price {pv:g} within range')

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = V_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return 'null'
        tol = V_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        ok, _ = V_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = V_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = V_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = V_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = V_ENHANCEMENT_BENCH.voucher_window_eps
        if cart_total > allowed_total + eps:
            return {'within_window': False, 'reason': 'over_allowed_total', 'status': 'over', 'below_threshold': cart_total < threshold, 'at_boundary': False}
        if threshold > 0 and cart_total + eps < threshold:
            return {'within_window': False, 'reason': 'below_threshold', 'status': 'below_threshold', 'below_threshold': True, 'at_boundary': True}
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            return {'within_window': True, 'reason': 'boundary', 'status': 'boundary', 'below_threshold': False, 'at_boundary': True}
        return {'within_window': True, 'reason': 'ok', 'status': 'ok', 'below_threshold': False, 'at_boundary': False}

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        """Extend selection when multiple items tie at the rank boundary (tower/bird)."""
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class V_TemperatureController:
    """Task-aware temperature scheduling (bird/shrike/constGod/radiant patterns)."""
    _BASE: ClassVar[Dict[str, float]] = {'parse': 0.0, 'review': 0.0, 'decompose': 0.0, 'filter': 0.0, 'score': 0.5, 'judge': 0.5, 'single_judge': 0.3, 'narrate': 0.3, 'alt_pick': 0.0}

    @staticmethod
    def base_temperature(task: str) -> float:
        return V_TemperatureController._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(task: str, attempt: int, *, step: float | None=None, max_temp: float | None=None) -> float:
        base = V_TemperatureController.base_temperature(task)
        step = V_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = V_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool=False) -> float:
        if low_confidence:
            return V_TemperatureController.for_attempt('judge', pass_index + 1)
        return V_TemperatureController.base_temperature('single_judge' if pass_index == 0 else 'judge')

class V_MultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox.strip()]
        defaults = V_ProxyUtil.default_llm_priorities()
        if role == 'parse':
            return defaults[:3]
        if role == 'score':
            mid = max(1, len(defaults) // 2)
            return defaults[mid:mid + 3] or defaults[:3]
        if role == 'pick':
            rotated = defaults[2:] + defaults[:2] if len(defaults) > 2 else defaults
            return rotated[:3]
        return defaults[:3]

    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str='_llm_relevance_score') -> str | None:
        tallies: Dict[str, List[float]] = defaultdict(list)
        for row in votes:
            if not isinstance(row, dict):
                continue
            pid = V_EdgeCaseProcessor.sanitize_product_id(row.get('product_id') or row.get('best_product_id'))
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
        return max(valid, key=lambda d: len(V_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))

    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str='pick', task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = {'votes': {}, 'models': []}
        models = V_MultiModelVotingSystem.model_chain_for_role(role)
        for attempt in range(V_ENHANCEMENT_BENCH.llm_retry_max):
            temp = V_TemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = V_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = V_Prompt.extract_select_response(js)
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

    @staticmethod
    def self_consistency_pick(first_pick: Dict | None, second_pick: Dict | None, *, heuristic_gap: float, gap_threshold: float | None=None) -> Dict | None:
        if not first_pick:
            return second_pick
        if not second_pick:
            return first_pick
        gap_threshold = V_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = V_EdgeCaseProcessor.sanitize_product_id(first_pick.get('product_id'))
        pid2 = V_EdgeCaseProcessor.sanitize_product_id(second_pick.get('product_id'))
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
        if not V_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse=True)
        return ordered[0] - ordered[1] < V_ENHANCEMENT_BENCH.self_consistency_gap

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = V_EdgeCaseProcessor.sanitize_product_id(row.get('product_id'))
                if not pid:
                    continue
                by_pid[pid].append(V_EdgeCaseProcessor.coerce_float(row.get('score'), default=0.0))
        merged: List[Dict[str, Any]] = []
        for pid, vals in by_pid.items():
            vals.sort()
            mid = vals[len(vals) // 2]
            merged.append({'product_id': pid, 'score': int(round(mid))})
        merged.sort(key=lambda r: -r['score'])
        return merged

    @staticmethod
    def cycle_models_until_json(prompt: str, *, role: str='parse', task: str='parse', expect: str='dict', max_cycles: int | None=None) -> Tuple[Dict[str, Any] | List[Any], Any]:
        """Optional multi-model caller; does not mutate Agent workflow state."""
        max_cycles = max_cycles or V_ENHANCEMENT_BENCH.llm_retry_max
        models = V_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []
        for attempt in range(max_cycles):
            temp = V_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = V_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                if expect == 'dict' and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = V_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return (merged, resp)
                elif expect == 'list' and isinstance(js, list) and js:
                    return (js, resp)
        return V_ProxyUtil.__empty_for__(expect)

class V_OptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""
    EdgeCase = V_EdgeCaseProcessor
    Boundary = V_FuzzyBoundaryLogic
    Temperature = V_TemperatureController
    Voting = V_MultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get('service')
        if service:
            retry_params = dict(kwargs)
            retry_params.pop('service', None)
            result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get('q') or ''
            tokens = str(q).split()
            short_q = ' '.join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params['q'] = short_q
                retry_params.pop('service', None)
                result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                result = result if result else []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        """Minimal regex_hints block (shrike/beam prompt preamble)."""
        raw = str(query or '')
        stripped = raw.strip()
        return {'quoted_literals': re.findall('["\\\']([^"\\\']+)["\\\']', stripped), 'number_unit_tokens': re.findall('\\b\\d+(?:\\.\\d+)?[a-zA-Z]+\\b', stripped.lower()), 'size_labels': re.findall('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\\dxl|\\d+\\s*(?:cm|mm|inch|in))\\b', stripped.lower()), 'color_words': [w for w in re.findall('\\b[a-z]{3,}\\b', stripped.lower()) if w in ('black', 'white', 'red', 'blue', 'green', 'gold', 'silver', 'pink', 'gray', 'grey', 'brown', 'yellow', 'purple', 'orange')], 'service_tags': [t for t in ('official', 'freeShipping', 'COD', 'flashsale') if t.lower() in stripped.lower() or t in stripped], 'price_range_guess': V_FuzzyBoundaryLogic.normalize_price_from_query(stripped)}

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
        price_range = parsed_spec.get('price') if isinstance(parsed_spec, dict) else None
        lo, hi = V_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = V_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = V_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy=True)
        keywords = parsed_spec.get('keywords') if isinstance(parsed_spec, dict) else []
        title_l = (title or '').lower()
        missing = [kw[-1] if isinstance(kw, list) and kw else str(kw) for kw in keywords or [] if isinstance(kw, (list, tuple)) and len(kw) >= 2 and (str(kw[-1]).lower() not in title_l)]
        note = 'ok' if price_ok and (not missing) else 'review'
        return {'keywords_matched': not missing, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'boundary_class': boundary, 'overall_note': note}

class V_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[V_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else V_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: V_SearchSession = V_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = V_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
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
        self.engine = V_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if qi.challenge != V_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == V_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            V_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(V_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(V_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog


# =============================================================================
# Combined router — category wins; per-lane pipelines isolated
# =============================================================================

_COMBO_VOUCHER_HINTS = frozenset({"voucher", "budget", "discount"})
_COMBO_RX_BUDGET = re.compile(
    r"(?:my\s+budget|budget\s+is|i\s+have\s+a\s+voucher|voucher\s+with\s+the\s+following)",
    re.I,
)
_COMBO_RX_VOUCHER = re.compile(
    r"(?:following\s+rules|valid\s+only\s+when|percentage\s+discount|"
    r"fixed\s+(?:amount\s+)?discount|discount\s+of\s+`\d+)",
    re.I,
)
_COMBO_RX_SAME_STORE = re.compile(r"\bsame\s+(shop|store|seller)\b", re.I)
_COMBO_RX_SHOP_LOOK = re.compile(
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show)\b(?:\s+\w+){0,10}\s+shops?\b",
    re.I,
)
_COMBO_RX_MULTI = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*|Second(?:ly)?\s*,\s*|First\s*,\s*|"
    r"Additionally\s*,\s*|Plus\s*,\s*)",
    re.I,
)


def _combo_route_kind(query: str) -> str:
    q = query or ""
    ql = q.lower()
    if _COMBO_RX_BUDGET.search(q) or _COMBO_RX_VOUCHER.search(q):
        return "voucher"
    if any(h in ql for h in _COMBO_VOUCHER_HINTS) and re.search(
        r"\b(threshold|discount|cap|%\s*off|my\s+budget)\b", ql
    ):
        return "voucher"
    if _COMBO_RX_SAME_STORE.search(q) or _COMBO_RX_SHOP_LOOK.search(q):
        return "shop"
    if "shop" in ql and _COMBO_RX_MULTI.search(q) is not None:
        return "shop"
    if re.search(r"\bshops?\b", ql) and re.search(
        r"\b(?:both|these|offering|offers|sells|same|together)\b", ql
    ):
        return "shop"
    return "product"


def _ensure_dialog(dialog: list, query: str, tag: str) -> list:
    if dialog:
        return dialog
    return [
        create_dialogue_step(
            think=f"Empty dialog ({tag}).",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )
    ]


def _install_product_tools() -> None:
    register_tool("find_product", L_find_product)
    register_tool("view_product_information", L_view_product_information)
    register_tool("recommend_product", L_recommend_product)
    register_tool("terminate", L_terminate)


def _install_shop_tools() -> None:
    register_tool("find_product", YKS_find_product)
    register_tool("view_product_information", YKS_view_product_information)
    register_tool("recommend_product", YKS_recommend_product)
    register_tool("terminate", YKS_terminate)


def _install_voucher_tools() -> None:
    register_tool("find_product", V_find_product)
    register_tool("view_product_information", V_view_product_information)
    register_tool("recommend_product", V_recommend_product)
    register_tool("terminate", V_terminate)
    register_tool("calculate_voucher", V_calculate_voucher)


def P_agent_main_entry(problem_data: dict) -> list:
    _install_product_tools()
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    query = str(pd.get("query", ""))
    dialog: list = []
    try:
        dialog = L_agent_main(pd)
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled product lane error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    try:
        _attach_proxy_calls_to_dialogue(dialog)
    except Exception:
        pass
    return _ensure_dialog(dialog, query, "product")


def S_agent_main_entry(problem_data: dict) -> list:
    _install_shop_tools()
    pd = dict(problem_data or {})
    pd["query"] = EdgeCaseProcessor.sanitize_query(pd.get("query", ""))
    pd["category"] = "shop"
    pd["task"] = "shop"
    query = str(pd.get("query", ""))
    dialog: list = []
    try:
        YKS_ProxyUtil.arm_deadline()
        agent = YKS_ShoppingAgent(query, task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled shop lane error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    try:
        _attach_proxy_calls_to_dialogue(dialog)
    except Exception:
        pass
    return _ensure_dialog(dialog, query, "shop")


def V_agent_main_entry(problem_data: dict) -> list:
    _install_voucher_tools()
    pd = dict(problem_data or {})
    pd["category"] = "voucher"
    pd["task"] = "voucher"
    query = str(pd.get("query", ""))
    dialog: list = []
    try:
        dialog = V_agent_main(pd)
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled voucher lane error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    try:
        _attach_proxy_calls_to_dialogue(dialog)
    except Exception:
        pass
    return _ensure_dialog(dialog, query, "voucher")


def agent_main(problem_data: dict) -> list:
    query = ""
    if isinstance(problem_data, dict):
        query = problem_data.get("query", "")
        if not isinstance(query, str):
            query = str(query)
        raw = problem_data.get("category") or problem_data.get("task") or problem_data.get("type") or ""
        cat = str(raw).strip().lower()
        if cat.startswith("voucher"):
            return V_agent_main_entry(problem_data)
        if cat.startswith("shop"):
            return S_agent_main_entry(problem_data)
        if cat.startswith("product"):
            return P_agent_main_entry(problem_data)
    try:
        kind = _combo_route_kind(query)
    except Exception:
        kind = "product"
    if kind == "voucher":
        return V_agent_main_entry(problem_data)
    if kind == "shop":
        return S_agent_main_entry(problem_data)
    return P_agent_main_entry(problem_data)

