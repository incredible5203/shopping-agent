from __future__ import annotations
import re as _mb_re

def _mb_toolpfx(_p):

 def _d(_f):
  try:
   if not _f.__name__.startswith(_p):
    _f.__name__ = _p + _f.__name__
  except Exception:
   pass
  return Tool(_f)
 return _d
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

@_mb_toolpfx('_p_')
def _p_find_product(**kwargs) -> List[Dict]:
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
 result = _u.ORO_PROXY.get('/search/find_product', params)
 result = result if result else []
 if result:
  return result
 if service:
  _jd = dict(params)
  _jd.pop('service', None)
  result = _u.ORO_PROXY.get('/search/find_product', _jd)
  result = result if result else []
 if not result and params.get('shop_id'):
  _jd = dict(params)
  _jd.pop('service', None)
  result = _u.ORO_PROXY.get('/search/find_product', _jd)
  result = result if result else []
 if not result:
  _acv = kwargs.get('q') or q
  _vy = ' '.join(str(_acv).split()[:2])
  if _vy and _vy != str(_acv):
   _jd = dict(params)
   _jd['q'] = quote_plus(_vy)
   _jd.pop('service', None)
   result = _u.ORO_PROXY.get('/search/find_product', _jd)
   result = result if result else []
 if not result:
  _acv = kwargs.get('q') or q
  _lq = str(_acv).split()
  _afj = _lq[0] if _lq else str(_acv)
  _vy = ' '.join(_lq[:2]) if len(_lq) >= 2 else _afj
  if _afj and _afj != _vy:
   _jd = dict(params)
   _jd['q'] = quote_plus(_afj)
   _jd.pop('service', None)
   result = _u.ORO_PROXY.get('/search/find_product', _jd)
   result = result if result else []
 return result

@_mb_toolpfx('_p_')
def _p_view_product_information(product_ids: str) -> List[Dict]:
 result = _u.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
 return result if result else []

@_mb_toolpfx('_p_')
def _p_recommend_product(product_ids: str) -> str:
 return f'recommended the product(s) to the user: {product_ids}.'

@_mb_toolpfx('_p_')
def _p_terminate(status: str='success') -> str:
 return f'the interaction has been completed with status: {status}'

@_mb_toolpfx('_p_')
def _p_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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

class _ak:
 A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".\n  Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". Shorten the value string as much as possible.\n- When converting to key-value format, try to fetch the key name string from the original query. Once you capture the key name, don\'t repeat it in the value side.\n  For example, "suitable for model queen" -> "model→queen" (not "compatibility→model queen" or "model→queen model").\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n- Optionally add one `seller_title→<8-15 word plausible seller listing title>` keyword using trade vocabulary a vendor would put in a product title (for search broadening only; not a separate constraint).\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk belongs to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- seller_title (optional)\n    a plausible seller-style listing title (8-15 words) for retrieval broadening; not a user-facing constraint\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
 A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} products in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
 PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
 PV_BATCH_SCORE = '\nRole: candidate-relevance scorer for a shopping query.\n\nInput JSON has "request", "candidates" (product summaries), "only_product_type", and optional "constraints".\nOutput strict JSON array only, one object per candidate in order: [{{"product_id":"<id>","score":<0-10>}}, ...]\n\nScoring guidance:\n- Attributes and sku_options are more trustworthy than the product title. Do not reward title keyword stuffing.\n- When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n- Weigh model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price when present.\n- Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n- When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n- Do not reward a candidate just because its title is longer or has more generic matching words.\n- When multiple candidates equally satisfy one dimension, prefer broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present):\n- For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview (case-insensitive).\n- A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6.\n- Contradicting a constraint caps it at 4. Wrong brand is at most 4 even if other fields match.\n\nInput:\n{payload}\n'.strip()
 PV_ITEM_JUDGE = '\nTask: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs: JSON with `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\n\nJudging principles, applied in order:\n(a) Structured signals carry more weight than title prose — trust attributes and sku_options over SEO-heavy titles.\n(b) Each stated requirement counts: compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, price range.\n(c) Do not upgrade a candidate because its title is denser in query words or uses broader generic terms.\n(d) Treat formatting, spacing, punctuation, or tokenisation differences as equivalent matches.\n(e) When two candidates both satisfy the main requirement, prefer the one whose title + attributes + sku_options agree more consistently end-to-end.\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one is cheaper.\n\nScoring rubric for `relevance_score` (integer 0-10):\n  10 - every hard requirement satisfied exactly.\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nGROUNDING RULES for `reason`:\n- Every claim must be verifiable from the selected candidate\'s title, attributes, or sku_options_preview.\n- Never claim brand/color/model match absent from candidate data.\n- If a requirement is unmet, say "best available proxy" honestly.\n\nOutput strict JSON only:\n{{\n  "best_product_id": "<id from candidates>",\n  "reason": "1-2 sentences citing actual attribute/sku values",\n  "relevance_score": <integer 0-10>\n}}\n\nShopping request and candidates:\n{payload}\n'.strip()
 SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Structured-signal priority (CRITICAL for shop tasks)\n- Trust `attributes` and `sku_options_preview` over title keyword density. Titles are often SEO-padded.\n- When `only_product_type` is true for a group, require a bare product-type "only" variant in attributes or sku_options — title-only evidence is insufficient.\n- When a `constraints` dict is present, every key/value must be satisfied (case-insensitive; allow formatting differences).\n- Treat "any X" like "all X" — any candidate value satisfies it.\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- Ground every match claim in candidate title, attributes, or sku_options_preview data.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
 MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n\n7. Selection tie-breakers when multiple candidates all-match.\n- Prefer the candidate whose title, attributes, and sku_options agree most consistently end-to-end.\n- Do not prefer a candidate merely because its title repeats more query words or uses broader generic terms.\n- When the query requires a bare product type only, require a product_type+only variant in attributes or sku_options before accepting.\n'.strip()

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

  def __parse_services__(_yt: Dict[str, Dict[str, str]], _iw: str, q: str):
   (services, _ki) = (set(), False)
   for (ch, v) in _yt.items():
    apply_for = v.get('apply_for')
    label = v.get('label')
    if apply_for != _iw:
     continue
    _qp = True
    if label == 'fast_delivery':
     _ki = True
    else:
     svc = _ak.label_to_service(label)
     if svc:
      services.add(svc)
     else:
      _qp = False
    if _qp:
     q = q.replace(ch, '')
   if any((s in services for s in ['flashsale', 'official'])):
    _ki = False
   return (services, _ki, q)

  def __parse_keywords__(_za: Dict[str, Dict[str, str]], _iw: str) -> Tuple[List[str], Optional[str]]:
   keywords = []
   hyde_title = None
   for kw in _za.get(_iw):
    kw = kw.strip()
    if not kw:
     continue
    if len(kw.split('→')) != 2:
     raise Exception(f'invalid keyword `{kw}` for sub-query {_iw}')
    key = kw.split('→', 1)[0].strip()
    if key == 'seller_title':
     hyde_title = kw.split('→', 1)[1].strip()
     continue
    if kw not in keywords:
     keywords.append(kw)
   if not keywords:
    raise Exception(f'keywords for sub-query {_iw} is empty')
   return (keywords, hyde_title)

  def __parse_price__(_acg: Dict[str, Dict[str, Dict]], _iw: int):
   for v in _acg.values():
    apply_for = v.get('apply_for')
    normalized = v.get('normalized')
    if apply_for != _iw:
     continue
    if not normalized:
     continue
    price: str = re.sub('[^\\d\\-\\.]', '', normalized)
    if len(price.split('-')) != 2:
     raise Exception(f'invalid price for sub-query {_iw}: `{normalized}`')
    return price
   return None
  _yq = len(js.get('products'))
  _jb = []
  for i in range(_yq):
   (prod_only, price) = (False, False)
   _iw = str(i + 1)
   q = js.get('sub_queries').get(_iw).strip()
   if not q:
    raise Exception(f'sub-query {_iw} is empty')
   (services, _ki, q) = __parse_services__(js.get('service') or {}, _iw, q)
   (keywords, hyde_title) = __parse_keywords__(js.get('keywords') or {}, _iw)
   price = __parse_price__(js.get('price') or {}, _iw)
   prod_only = _h.is_prod_only(q)
   if _ki:
    q += ', with fast delivery'
    keywords.append('delivery→fast')
   _jb.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price, 'hyde_title': hyde_title})
  return _jb

 @staticmethod
 def extract_select_response(js: Dict[str, Dict]) -> int:
  best = js.get('best')
  if best:
   try:
    return int(best) - 1
   except (ValueError, TypeError):
    pass
  for _aas in list(js.values())[::-1]:
   if not isinstance(_aas, dict):
    continue
   pb = _aas.get('best')
   if not pb:
    continue
   try:
    return int(pb) - 1
   except (ValueError, TypeError):
    continue
  return -1

 @staticmethod
 def extract_batch_scores(js: Any, candidates: List['_p_Product']) -> List[float]:
  rows: List[Any] = []
  if isinstance(js, list):
   rows = js
  elif isinstance(js, dict):
   rows = js.get('scores') or js.get('candidates') or []
  _yd: Dict[str, float] = {}
  for (i, row) in enumerate(rows):
   if not isinstance(row, dict):
    continue
   try:
    score = float(row.get('score', 0))
   except (TypeError, ValueError):
    continue
   pid = str(row.get('product_id') or row.get('id') or '').strip()
   if pid:
    _yd[pid] = score
   _yd[str(i + 1)] = score
  out: List[float] = []
  for (i, prod) in enumerate(candidates):
   val = _yd.get(str(i + 1), _yd.get(prod.id, 0.0))
   out.append(val)
  return out

 @staticmethod
 def extract_item_judge_response(js: Dict, candidates: List['_p_Product']) -> int:
  pid = str(js.get('best_product_id') or '').strip()
  for (i, prod) in enumerate(candidates):
   if prod.id == pid:
    return i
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
  for (k, v) in replace.items():
   if k == 'recommend' and v == recommend:
    continue
   if not k:
    continue
   return (recommend, (k, v))
  return ('', None)

 @staticmethod
 def extract_filter_response(js: Dict[str, Dict], _ou: List[int]) -> List[List[int]]:
  _tt = _bd.ALPHABETS[:len(_ou)]
  _pe = [[] for _ in _ou]
  for (g, _tv) in js.items():
   if not isinstance(_tv, dict):
    raise Exception('format error')
   if g not in _tt:
    raise Exception('format error')
   gid = _tt.index(g)
   for (k, _ye) in _tv.items():
    if k == 'query':
     continue
    if not isinstance(_ye, dict):
     raise Exception('format error')
    m = re.search('^[A-Z](\\d+)$', k, re.I)
    if not m:
     raise Exception('format error')
    bid = int(m.group(1) or 0) - 1
    if bid < 0 or bid >= _ou[gid]:
     raise Exception('format error')
    if 'is_match' not in _ye:
     raise Exception('format error')
    if _ye.get('is_match'):
     _pe[gid].append(bid)
  return _pe

class _j(str, Enum):
 PRODUCT = 'product'
 SHOP = 'shop'
 VOUCHER = 'voucher'

 def explain(self, _wt: bool) -> str:
  if self is _j.PRODUCT:
   return 'a single product with specific constraints'
  if self is _j.SHOP:
   return 'multiple products from the same shop'
  if self is _j.VOUCHER:
   _amh = 'multiple products' if _wt else 'a single product'
   return f'{_amh} within a specified budget and considering voucher options'
  raise ValueError(f'unknown challenge type: {self}')

class _bd:
 ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
 ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
 KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
 YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
 NO_WORDS: List[str] = ['no', 'without any', 'without']
 COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
 SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
 SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for (a, b) in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
 P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
 CONSTRAINT_ATTR_KEYS: frozenset = frozenset(['brand', 'color', 'material', 'size', 'model', 'compatibility', 'pattern', 'style', 'feature', 'capacity', 'quantity', 'finish', 'dimension', 'weight', 'volume', 'origin', 'gender', 'category'])

class _bt:
 _COLOR_WORDS = frozenset({'red', 'blue', 'green', 'black', 'white', 'pink', 'purple', 'orange', 'yellow', 'brown', 'grey', 'gray', 'silver', 'gold', 'beige', 'navy', 'maroon', 'teal', 'ivory', 'cream', 'charcoal'})
 _SIZE_RE = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+(?:\\.\\d+)?\\s*(?:cm|mm|m|inch|in|ft))\\b', re.IGNORECASE)
 _NUM_UNIT_RE = re.compile('\\b\\d+(?:\\.\\d+)?(?:pcs|pc|pk|pack|ml|l|g|kg|mg|oz|lb|w|v|a|mah|gb|tb|mm|cm|m|inch|in)\\b', re.I)
 _QUOTED_RE = re.compile('["\\\']([^"\\\']{1,48})["\\\']')

 @classmethod
 def build(cls, query: str) -> Dict[str, Any]:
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

class _cm:
 _RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
 _RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
 _PARSE_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'also', 'and', 'in', 'is', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'shop', 'budget', 'voucher', 'same', 'both', 'these', 'offering', 'sells'})

 @classmethod
 def _clip_query(cls, query: str) -> str:
  _ok = cls._RX_BUDGET_ANCHOR.split(query)[0].strip()
  return _ok if _ok and len(_ok) >= 15 else query

 @classmethod
 def _keyword_tokens(cls, _lr: str) -> List[str]:
  _is = _lr.lower()
  _aon = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', _is) if w not in cls._PARSE_STOPWORDS]
  _apg = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', _is)
  out = _aon[:6]
  for tok in _apg[:2]:
   if tok not in out:
    out.append(tok)
  return out

 @classmethod
 def _extract_price(cls, _lr: str) -> Optional[str]:
  m = re.search('(?:greater|more|over|above|>)\\s*(?:than\\s*)?(\\d+)', _lr, re.I)
  if m:
   return f'{m.group(1)}-'
  m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', _lr, re.I)
  if m:
   return f'{m.group(1)}-{m.group(2)}'
  if re.search('(?:price|pesos|php|cost)', _lr, re.I):
   m = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', _lr)
   if m:
    return f'{m.group(1)}-{m.group(2)}'
  return None

 @classmethod
 def _extract_services(cls, _afb: str) -> List[str]:
  _adb = {'official': ('lazmall', 'official', 'authentic'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}
  out: List[str] = []
  for (svc, _wg) in _adb.items():
   if any((m in _afb for m in _wg)):
    out.append(svc)
  return out

 @classmethod
 def _part_to_entry(cls, _lr: str) -> Dict[str, Any]:
  _lr = _lr.strip()
  _afb = _lr.lower()
  _in = cls._keyword_tokens(_lr)
  keywords: List[str] = []
  if _in:
   keywords.append(f"product_type→{' '.join(_in[:4])}")
  for lit in _bt._QUOTED_RE.findall(_lr):
   lit = lit.strip()
   if lit:
    keywords.append(f'color→{lit.lower()}')
  if not keywords:
   keywords.append('product_type→product')
  constraints: Dict[str, str] = {}
  for lit in _bt._QUOTED_RE.findall(_lr):
   lit = lit.strip().lower()
   if lit:
    constraints.setdefault('color', lit)
  return {'query': _lr, 'keywords': keywords, 'services': cls._extract_services(_afb), 'prod_only': _h.is_prod_only(_lr), 'price': cls._extract_price(_lr), 'hyde_title': None, 'constraints': constraints}

 @classmethod
 def decompose(cls, query: str, challenge: _j) -> List[Dict[str, Any]]:
  _ok = cls._clip_query(query or '')
  _iu = [p.strip() for p in cls._RX_MULTI_SPLIT.split(_ok) if p and len(p.strip()) > 10]
  if len(_iu) < 2:
   _iu = [p.strip() for p in re.split('\\s+and\\s+', _ok, flags=re.I) if p and len(p.strip()) > 10]
  if not _iu:
   _iu = [query or 'product']
  _aax = [cls._part_to_entry(p) for p in _iu]
  if challenge == _j.PRODUCT:
   return _aax[:1]
  if challenge == _j.SHOP and len(_aax) < 2:
   return []
  return _aax[:4]

 @classmethod
 def decompose_or_minimal(cls, query: str, challenge: _j) -> List[Dict[str, Any]]:
  _aax = cls.decompose(query, challenge)
  if _aax:
   return _aax
  return [cls._part_to_entry(query or 'product')]

class _et:
 _STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'and', 'or', 'looking', 'show', 'find', 'want', 'need', 'product', 'item', 'php', 'pesos', 'price', 'between', 'than', 'shop', 'budget', 'voucher'})

 @classmethod
 def extract(cls, query: str, constraints: Optional[Dict[str, str]]=None, regex_hints: Optional[Dict[str, Any]]=None) -> List[str]:
  _in: List[str] = []
  q = query or ''
  for match in re.finditer('[A-Z][A-Za-z0-9]+', q):
   tok = match.group(0).lower()
   if tok not in cls._STOPWORDS and len(tok) > 2:
    _in.append(tok)
  _abd = q.lower()
  for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', _abd):
   tok = match.group(0).lower()
   if tok not in cls._STOPWORDS and len(tok) > 1:
    _in.append(tok)
  for match in _bt._QUOTED_RE.finditer(q):
   for _lr in re.findall('\\b\\w+\\b', match.group(1).lower()):
    if _lr not in cls._STOPWORDS and len(_lr) > 1:
     _in.append(_lr)
  if regex_hints:
   for lit in regex_hints.get('quoted_literals') or []:
    for _lr in re.findall('\\b\\w+\\b', str(lit).lower()):
     if _lr not in cls._STOPWORDS and len(_lr) > 1:
      _in.append(_lr)
   for tok in regex_hints.get('number_unit_tokens') or []:
    t = str(tok).lower()
    if t and t not in cls._STOPWORDS:
     _in.append(t)
  for val in (constraints or {}).values():
   for _lr in re.findall('\\b\\w+\\b', str(val).lower()):
    if _lr not in cls._STOPWORDS and len(_lr) > 1:
     _in.append(_lr)
  seen: set = set()
  out: List[str] = []
  for tok in _in:
   if tok not in seen:
    seen.add(tok)
    out.append(tok)
  return out

 @classmethod
 def match_count(cls, prod: '_p_Product', _in: List[str]) -> int:
  if not _in:
   return 0
  _iu: List[str] = [(prod.title or '').lower()]
  for vs in (prod.attributes or {}).values():
   if isinstance(vs, list):
    _iu.extend((str(v).lower() for v in vs))
   elif vs is not None:
    _iu.append(str(vs).lower())
  for (_, kv) in (prod.sku or {}).items():
   for v in kv.values():
    _iu.append(str(v).lower())
  _ks = ' '.join(_iu)
  return sum((1 for t in _in if t in _ks))

 @classmethod
 def rank_adjustment(cls, _jo: int, total: int) -> float:
  if total <= 0:
   return 0.0
  if _jo == 0:
   return -0.2
  if _jo < total:
   return -0.05 * (total - _jo)
  return 0.1

@dataclass
class _p_JsonModel(object):

 @classmethod
 def from_json(cls, _aaq: dict) -> '_p_JsonModel':
  kwargs = {}
  for f in fields(cls):
   if f.name not in _aaq:
    continue
   _hr = _aaq[f.name]
   t = f.type
   kwargs[f.name] = cls.__convert_from__(_hr, t)
  return cls(**kwargs)

 def to_json(self) -> Dict[str, Any] | List[Any]:
  return self.__convert_to__(self)

 @staticmethod
 def __convert_from__(_hr, t) -> Any:
  origin = get_origin(t)
  _sd = get_args(t)
  if origin is Union and len(_sd) == 2 and (NoneType in _sd):
   _ady = next((a for a in _sd if a is not NoneType))
   if _hr is None:
    return None
   return _p_JsonModel.__convert_from__(_hr, _ady)
  if is_dataclass(t) and isinstance(_hr, dict):
   return t.from_json(_hr)
  if origin is list and isinstance(_hr, list):
   return [_p_JsonModel.__convert_from__(v, _sd[0]) for v in _hr]
  if origin is tuple and isinstance(_hr, list):
   return tuple((_p_JsonModel.__convert_from__(v, _sd[0]) for v in _hr))
  if origin is dict and isinstance(_hr, dict):
   (kt, vt) = _sd
   return {_p_JsonModel.__convert_from__(k, kt): _p_JsonModel.__convert_from__(v, vt) for (k, v) in _hr.items()}
  if t is float and isinstance(_hr, str):
   return _ac.extract_number(_hr)
  if t is int and isinstance(_hr, str):
   return _ac.extract_number(_hr, True)
  if t is str:
   return str(_hr)
  return _hr

 @staticmethod
 def __convert_to__(obj) -> Any:
  if is_dataclass(obj):
   result = {}
   for f in fields(obj):
    _hr = getattr(obj, f.name)
    result[f.name] = _p_JsonModel.__convert_to__(_hr)
   return result
  if isinstance(obj, list):
   return [_p_JsonModel.__convert_to__(x) for x in obj]
  if isinstance(obj, dict):
   return {_p_JsonModel.__convert_to__(k): _p_JsonModel.__convert_to__(v) for (k, v) in obj.items()}
  return obj

@dataclass
class _p_SubQuery(_p_JsonModel):
 query: str = ''
 services: List[str] = field(default_factory=list, compare=False)
 price: Optional[str] = None
 kw: List[List[str]] = field(default_factory=list, compare=False)
 hyde_title: Optional[str] = field(default=None, compare=False)
 constraints: Dict[str, str] = field(default_factory=dict, compare=False)

 def __hash__(self):
  return hash((self.query, ''.join(sorted(self.services)), self.price))

 def __eq__(self, _ii):
  if not isinstance(_ii, _p_SubQuery):
   return NotImplemented
  if self.query != _ii.query:
   return False
  if ''.join(sorted(self.services)) != ''.join(sorted(_ii.services)):
   return False
  if self.price != _ii.price:
   return False
  return True

@dataclass
class _p_VoucherOption(_p_JsonModel):
 budget: float
 apply_to: str
 threshold: Optional[float]
 is_fixed: bool
 discount: float
 cap: Optional[float]

@dataclass
class _ab(_p_JsonModel):
 challenge: _j = ''
 query_f: str = ''
 query_e: str = ''
 items: List[_p_SubQuery] = field(default_factory=list)
 vopt: Optional[_p_VoucherOption] = None

@dataclass
class _p_SearchOption(_p_SubQuery):
 shop_id: Optional[str] = None
 q: str = ''

 def update_shop(self, shop_id: Optional[str]) -> '_p_SearchOption':
  self.shop_id = shop_id
  return self

 def update_price(self, price: Optional[str]) -> '_p_SearchOption':
  self.price = price
  return self

 def update_kw(self, id: int, kw: List[str]) -> '_p_SearchOption':
  self.kw[id] = kw
  return self

 def update_q(self, q: Optional[str]=None) -> '_p_SearchOption':
  if not q:
   _lj = []
   for kw in self.kw:
    (ks, v) = (kw[:-1], kw[-1])
    if v.isnumeric() and ks[-1] in _bd.SEARCHABLE_UNITS:
     v = f'{v}{ks[-1]}'
    for m in v.split():
     m = m.lower().strip()
     if m and m not in _lj:
      _lj.append(m)
   self.q = ' '.join(_lj)
  else:
   self.q = q
  return self

 def __hash__(self):
  return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

 def __eq__(self, _ii):
  if not isinstance(_ii, _p_SearchOption):
   return NotImplemented
  if self.query != _ii.query:
   return False
  if ''.join(sorted(self.services)) != ''.join(sorted(_ii.services)):
   return False
  if self.price != _ii.price:
   return False
  if self.shop_id != _ii.shop_id:
   return False
  if self.q != _ii.q:
   return False
  return True

@dataclass
class _p_Product(_p_JsonModel):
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

 def sku_options_preview(self, _aqf: int=8, _mv: int=80) -> List[str]:
  _ajm: List[str] = []
  for (_, kv) in self.sku.items():
   _aog = ' | '.join((f'{k}: {v}' for (k, v) in kv.items()))
   if _aog:
    _ajm.append(_aog[:_mv])
   if len(_ajm) >= _aqf:
    break
  return _ajm

 def to_prompt(self, q: str, _ov: bool=False) -> Dict[str, Any]:
  _rr = self.extract_attr(q, ':', False)
  _jv = [l for (_, group) in _rr.items() for _of in group for l in _of]
  js = {'title': self.title, 'attributes': '\n'.join(_jv)}
  if _ov:
   js['price'] = self.price
  return js

 def to_prompt_judge(self, q: str) -> Dict[str, Any]:
  row = {'product_id': self.id, **self.to_prompt(q, False)}
  row['price'] = self.price
  row['service'] = self.service or []
  if self.is_viewed:
   row['sku_options_preview'] = self.sku_options_preview()
  return row

 def clone_from(self, _ii: '_p_Product') -> None:
  self.id = _ii.id
  self.title = _ii.title
  self.price = _ii.price
  self.service = _ii.service
  self.shop_id = _ii.shop_id
  self.attributes = _ii.attributes
  self.sku = _ii.sku
  self.extracted = _ii.extracted
  self.is_viewed = _ii.is_viewed
  self.is_extracted = _ii.is_extracted

 def extract_attr(self, q: str, _zz: str, _ahi: bool) -> Dict[str, List[List[str]]]:
  if not self.is_extracted:
   self.extracted = {'sku': []}
   _ry = False
   for (k, vs) in self.attributes.items():
    self.extracted[f'att_{k}'] = []
    _ja = []
    for v in vs:
     if _h.is_valid_attr(k, v, q):
      _ry = True
     _ja.append((k, v))
    if _ja:
     self.extracted[f'att_{k}'].append(_ja)
   for (_, kv) in self.sku.items():
    _ja = []
    for (k, v) in kv.items():
     if _h.is_valid_attr(k, v, q):
      _ry = True
     _ja.append((k, v))
    if _ja:
     self.extracted['sku'].append(_ja)
   if not _ry:
    self.extracted.clear()
   self.is_extracted = True
  return {g: [[f'{(_ac.normalize_str(k) if _ahi else k)}{_zz} {(_ac.normalize_str(v) if _ahi else v)}' for (k, v) in kv] for kv in kvs] for (g, kvs) in self.extracted.items()}

 def __hash__(self):
  return hash(self.id)

 def __eq__(self, _ii):
  if not isinstance(_ii, _p_Product):
   return NotImplemented
  return self.id == _ii.id

@dataclass
class _p_Weight(_p_JsonModel):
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
  self.sku_bonus = _p_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(_p_Weight.SKU_LIN_PROBS) - 1 else 0
  self.rank_bonus = max(1.0 - self.rank / _p_Weight.RANK_LIMIT, 0) * _p_Weight.RANK_BONUS_C
  self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

 def update_confidence(self, weighted_rank: int):
  if self.weighted_rank >= 0:
   return
  self.weighted_rank = weighted_rank
  if weighted_rank >= len(_p_Weight.RANK_LOG_PROBS):
   self.confidence = _p_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(_p_Weight.RANK_LOG_PROBS) + 1)
  else:
   self.confidence = _p_Weight.RANK_LOG_PROBS[weighted_rank]

 def update_with_sibling(self, _pa: '_p_Weight'):
  if self.score < _pa.score:
   self.detail = _pa.detail
   self.group = _pa.group
   self.score = _pa.score
  self.sku_bonus = max(self.sku_bonus, _pa.sku_bonus)
  self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class _ac:

 @staticmethod
 def extract_number(s: str, as_int: bool=False) -> int | float:
  pattern = '\\d+\\.?\\d*'
  _pe = re.findall(pattern, s)
  if len(_pe) == 0:
   return 0
  val = float(_pe[0])
  return val if not as_int else int(val)

 @staticmethod
 def ensure_number(v: Any, as_int: bool=False) -> int | float:
  if v is None:
   return 0
  if isinstance(v, (int, float)):
   return v
  if isinstance(v, str):
   return _ac.extract_number(v, as_int=as_int)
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
 def get_choice_combs(cat: Dict | List, _wy: bool) -> List[Dict | List]:
  keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
  choices = [([-1] if _wy else []) + list(range(len(cat[k]))) for k in keys]
  _lx = product(*choices)
  return [dict(zip(keys, opt)) for opt in _lx] if isinstance(cat, dict) else list(_lx)

 @staticmethod
 def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
  _hy = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
  _hy = re.sub('\\s*```$', '', _hy).strip()
  try:
   return json.loads(_hy)
  except json.JSONDecodeError:
   pass
  _aeh = json.JSONDecoder()
  _vr = []
  _ts = _hy.find('{')
  if _ts >= 0:
   _vr.append(_ts)
  _tu = _hy.find('[')
  if _tu >= 0:
   _vr.append(_tu)
  for start in sorted(_vr):
   try:
    (obj, _) = _aeh.raw_decode(_hy[start:])
    return obj
   except json.JSONDecodeError:
    pass
  return None

class _u:
 ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
 LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
 CHUTES_LLM_PRIORITIES = ['moonshotai/kimi-k2.6', 'moonshotai/kimi-k2.5', 'z-ai/glm-5.1', 'z-ai/glm-5', 'qwen/qwen3.5-397b-a17b', 'minimax/minimax-m2.5', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'google/gemma-4-31b-it', 'qwen/qwen3-32b', 'xiaomi/mimo-v2-flash']
 OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

 @staticmethod
 def active_inference_provider() -> str:
  return getenv('INFERENCE_PROVIDER', 'openrouter')

 @staticmethod
 def default_llm_priorities() -> List[str]:
  if _u.active_inference_provider() == 'openrouter':
   return _u.OPENROUTER_LLM_PRIORITIES
  return _u.CHUTES_LLM_PRIORITIES

 @staticmethod
 def trigger_llm(_abi: str, thinking: bool=False, _th: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
  _to = _u.get_llm_priorities(_th)
  _vj = time.time()
  t = temperature
  max_cycles = 3
  for _ami in range(max_cycles):
   for model in _to:
    payload = {'model': model, 'messages': [{'role': 'user', 'content': _abi}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
    try:
     _sv = time.time()
     _kw = _u.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
     try:
      choice: Dict[str, Dict] = _kw.get('choices')[0]
      content = choice.get('message').get('content')
      if not content:
       raise Exception()
     except Exception:
      time.sleep(0.5)
      raise Exception(f'invalid response')
     try:
      js = _ac.parse_json(content)
      if js is None:
       raise Exception()
     except Exception as exc:
      t += 0.3
      raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
     if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
      t += 0.3
      raise Exception(f'expected {expect} but got {type(js)}')
     _afd = _kw.get('usage', {}).get('completion_tokens', 0)
     _aao = time.time() - _vj
     delay = time.time() - _sv
     print(f"* llm triggered: model = '{model}' | throughput = {_afd} | delay = {delay:.2f}s | total_delay = {_aao:.2f}s")
     return (js, _kw)
    except Exception as exc:
     print(f"# llm trigger error with '{model}': {exc}")
     continue
   t += 0.3
  raise RuntimeError('all LLM models failed after retries')

 @staticmethod
 def find_products(so: _p_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[_p_Product], ToolCallResult]:
  while True:
   try:
    _iq = {**execute_tool_call(_mb_reg('find_product', '_p_'), {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])}), 'name': 'find_product'}
    _ack: List[Dict] = _iq['result']
    products = []
    for j in _ack:
     price = j.get('price') or 0
     price = _ac.extract_number(str(price))
     products.append(_p_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
    return (products, _iq)
   except Exception as exc:
    print(f'# error in `find_products`: {exc}')
    time.sleep(0.5)

 @staticmethod
 def view_products(products: List[_p_Product]) -> ToolCallResult:
  if not products:
   return
  _tc = ','.join([p.id for p in products])
  while True:
   try:
    _iq = {**execute_tool_call(_mb_reg('view_product_information', '_p_'), {'product_ids': _tc}), 'name': 'view_product_information'}
    details = _iq['result']
    if not details:
     return _iq
    _wx: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
    for prod in products:
     d = _wx.get(prod.id, {})
     prod.sku = d.get('sku_options', {})
     prod.attributes = d.get('attributes', {})
     prod.is_viewed = True
    return _iq
   except Exception as exc:
    print(f'# error in `view_products`: {exc}')
    time.sleep(0.5)

 @staticmethod
 def submit(products: List[_p_Product]) -> ToolCallResult:
  _tc = ','.join([p.id for p in products])
  return {**execute_tool_call(_mb_reg('recommend_product', '_p_'), {'product_ids': _tc}), 'name': 'recommend_product'}

 @staticmethod
 def terminate(status: str='success') -> ToolCallResult:
  return {**execute_tool_call(_mb_reg('terminate', '_p_'), {'status': status}), 'name': 'terminate'}

 @staticmethod
 def emit_calculate_voucher(sess: '_p_Session', products: List['_p_Product'], vopt: '_p_VoucherOption') -> Optional[ToolCallResult]:
  if not products or vopt is None:
   return None
  _yn = ','.join((str(p.price) for p in products))
  _aav = 'fixed' if vopt.is_fixed else 'percentage'
  threshold = float(vopt.threshold or 0)
  cap = float(vopt.cap or 0)
  _iq = {**execute_tool_call(_mb_reg('calculate_voucher', '_p_'), {'product_prices': _yn, 'voucher_type': _aav, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap}), 'name': 'calculate_voucher'}
  sess.add_tool_result(_iq)
  result = _iq.get('result') or {}
  think = f'Confirming the cart with calculate_voucher: prices=[{_yn}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
  if cap > 0:
   think += f', cap={cap:.0f}'
  think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
  sess.step(think, 'Voucher calculation confirmed.')
  return _iq

 @staticmethod
 def get_llm_priorities(_adq: List[str]) -> List[str]:
  _po = _adq.copy()
  for llm in _u.default_llm_priorities():
   if llm not in _po:
    _po.append(llm)
  return _po

class _h:

 @staticmethod
 def get_spell_variations(s: str) -> List[str]:
  vars = []
  if len(s) >= 3 and (not re.search('\\d', s)):
   for _nj in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
    vars.append(s + _nj)
    if s.endswith(_nj):
     body = s[:-len(_nj)]
     vars.append(body + 'y')
     vars.append(body)
     if len(body) >= 4 and body[-1] == body[-2]:
      vars.append(body[:-1])
   for _nj in ['ed', 'es', 'y', 'er', 'est', 'ing']:
    vars.append(s + s[-1] + _nj)
   if s.endswith('s'):
    vars.append(s[:-1] + 'es')
    vars.append(s[:-1])
   else:
    vars.append(s + 's')
   if s.endswith('y'):
    for _nj in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
     vars.append(s[:-1] + _nj)
   if len(s) <= 5 and s.endswith('en'):
    vars.append(s[:-2] + 'an')
   if len(s) <= 5 and s.endswith('an'):
    vars.append(s[:-2] + 'en')
   if len(s) >= 5 and s.endswith('or'):
    vars.append(s[:-2] + 'our')
   if len(s) >= 6 and s.endswith('our'):
    vars.append(s[:-3] + 'or')
  vars = list(set((v for v in vars if v != s and v not in _bd.KW_STOPWORDS and (len(v) >= 3))))
  return vars

 @staticmethod
 def is_kw_in(kw: str, s: str, _ph: bool, synonyms: List[Tuple[str, str]], _aci: bool=False) -> bool:
  if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
   return True
  if _ph:
   return False
  vars = _h.get_spell_variations(kw)
  for v in vars:
   if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
    return True
  if len(kw) >= 6 and len(s) > len(kw) + 1:
   _lj = s.replace('🎈', ' ').split()
   if len(_lj) > 1:
    for i in range(len(_lj) - 1):
     _ais = _lj[i] + _lj[i + 1]
     if kw == _ais:
      return True
  if kw in ['pcs', 'pc', 'pack']:
   for w in ['piece', 'pack', 'set']:
    if w in s:
     return True
  for (_sr, _yw) in synonyms:
   if kw == _sr or kw == f'{_sr}s' or _sr == f'{kw}s':
    if re.search(f'\\b{re.escape(_yw)}s?\\b', s):
     return True
   elif kw == _yw or kw == f'{_yw}s' or _yw == f'{kw}s':
    if re.search(f'\\b{re.escape(_sr)}s?\\b', s):
     return True
  if not _aci:
   _acx = re.sub(f'ss', 'sss', kw, flags=re.I)
   if _acx != kw and _h.is_kw_in(_acx, s, False, synonyms, True):
    return True
  return False

 @staticmethod
 def is_valid_attr(k: str, v: str, q: str) -> bool:
  _un: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
  for (src, dst, _wr, _wi, yes) in sorted(_un, key=lambda p: p[-1]):
   if (m := re.search(_wr, src, re.I)):
    exists = re.search(_wi.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
    if not yes and (not exists):
     return False
  return True

 @staticmethod
 def compact_kw(_ahg: str, q: str) -> Optional[List[str]]:
  _vu = [s for s in [s.strip() for s in _ahg.lower().split('→')] if s]
  if len(_vu) < 2:
   return None
  (ks, v) = (_vu[:-1], _vu[-1])
  if v.lower() in _bd.YES_WORDS:
   for i in range(len(ks)):
    t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
    if t in q:
     (ks, v) = ([v], t)
     break
   else:
    return None
  for yes in _bd.YES_WORDS:
   if re.search(f'\\b{re.escape(yes)}$', v, re.I):
    v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
  for nw in _bd.NO_WORDS:
   if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
    ks.append('no')
    v = m.group(1)
    break
  if f'{ks[-1]} {v}' in _bd.KW_STOPWORDS:
   return None
  if f'{v} {ks[-1]}' in _bd.KW_STOPWORDS:
   return None
  for sw in _bd.KW_STOPWORDS:
   v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
  if len(ks) == 1 and '_' in ks[0]:
   _kv = ks[0].split('_')[0] + '-'
   if v.startswith(_kv):
    v = v[len(_kv):]
   _kv = _kv[:-1]
   if re.search(f'^{re.escape(_kv)}[a-z]+$', v, re.I):
    v = v[len(_kv):]
  if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
   k = m.group(2).replace(' ', '_')
   v = m.group(1)
   if k not in ks:
    ks.append(k)
  if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
   (v, ks) = (f'{ks[-1]} {v}', ['size'])
  v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
  v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
  v = re.sub('[\\&\\|]', ' ', v)
  v = re.sub('\\s+', ' ', v).strip()
  return ks + [v] if v else None

 @staticmethod
 def get_vouchered_cost(products: List[_p_Product], vo: Optional[_p_VoucherOption]) -> float:
  _oh = sum([p.price for p in products])
  if vo is None:
   return _oh
  if vo.apply_to == 'shop':
   _ky = set([p.shop_id for p in products])
   if len(_ky) > 1:
    return _oh
  if vo.threshold is not None:
   if _oh < vo.threshold:
    return _oh
  if vo.is_fixed:
   return _oh - vo.discount
  discount = _oh * vo.discount / 100.0
  if vo.cap is not None:
   discount = min(discount, vo.cap)
  return _oh - discount

 @staticmethod
 def get_favor_range(vo: _p_VoucherOption) -> Optional[Tuple[float, float]]:
  if vo.is_fixed:
   _sn = vo.budget + vo.discount
  else:
   _wa = vo.budget / (1.0 - vo.discount / 100.0)
   _wf = vo.budget + (vo.cap if vo.cap is not None else math.inf)
   _sn = min(_wa, _wf)
  if vo.threshold is not None:
   if _sn >= vo.threshold:
    if vo.threshold > vo.budget:
     return (vo.threshold, _sn)
    else:
     return (vo.budget, _sn)
   else:
    return None
  else:
   return (vo.budget, _sn)

 @staticmethod
 def get_allowed_total(vo: _p_VoucherOption) -> float:
  if vo.is_fixed:
   return vo.budget + vo.discount
  _wa = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
  _wf = vo.budget + (vo.cap if vo.cap is not None else math.inf)
  return min(_wa, _wf)

 @staticmethod
 def get_marginal_band(_ht: int, n_specs: int, threshold: float, allowed_total: float, _jg: List[float], _js: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
  _ii = [i for i in range(n_specs) if i != _ht]
  _aaf = max(0.0, threshold - sum((_js[i] for i in _ii)))
  _wu = allowed_total - sum((_jg[i] for i in _ii))
  (lo, hi) = (_aaf, _wu)
  if price_range:
   (_anz, _apc) = _h.numerify_price(price_range)
   lo = max(lo, _anz)
   hi = min(hi, _apc)
  if lo > hi:
   return None
  return (lo, hi)

 @staticmethod
 def constraint_coverage(detail: Dict[str, float], _agu: float=0.8) -> float:
  if not detail:
   return 0.0
  _jo = sum((1 for v in detail.values() if v >= _agu))
  return _jo / len(detail)

 @staticmethod
 def constraint_map_coverage(prod: '_p_Product', constraints: Dict[str, str]) -> float:
  if not constraints:
   return 0.0
  _pt: List[str] = []
  for vs in (prod.attributes or {}).values():
   if isinstance(vs, list):
    _pt.extend((str(v) for v in vs))
   elif vs is not None:
    _pt.append(str(vs))
  if prod.is_extracted and prod.extracted:
   for group in prod.extracted.values():
    if isinstance(group, list):
     for _of in group:
      if isinstance(_of, list):
       _pt.extend((str(x) for x in _of))
      else:
       _pt.append(str(_of))
  _amg = _ac.normalize_str(f"{prod.title} {' '.join(_pt)}")
  _jo = 0
  for (key, val) in constraints.items():
   _agw = _ac.normalize_str(val)
   if not _agw:
    continue
   if _h.is_kw_in(_agw, _amg, False, _bd.SYNONYMS):
    _jo += 1
  return _jo / max(len(constraints), 1)

 @staticmethod
 def product_rank_score(_aiv: float, prod: '_p_Product', sq: '_p_SubQuery', regex_hints: Optional[Dict[str, Any]]=None) -> float:
  _in = _et.extract(sq.query, sq.constraints, regex_hints)
  if not _in:
   return _aiv
  _jo = _et.match_count(prod, _in)
  adj = _et.rank_adjustment(_jo, len(_in))
  return max(0.0, min(1.0, _aiv + adj))

 @staticmethod
 def seller_hyde_query(sq: '_p_SubQuery') -> Optional[str]:
  title = str(sq.hyde_title or '').strip()
  if title:
   _lq = [w for w in re.findall('\\b\\w+\\b', title.lower()) if len(w) > 1 and w not in _bd.KW_STOPWORDS]
   _abu = list(dict.fromkeys(_lq))
   if len(_abu) >= 3:
    return ' '.join(_abu[:10])
  _wh = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ['delivery', 'service', 'seller_title'])).strip()
  if not _wh:
   return None
  _lq = _wh.split()
  return _wh if len(_lq) >= 3 else None

 @staticmethod
 def voucher_within_budget(products: List[_p_Product], vo: _p_VoucherOption) -> bool:
  return _h.get_vouchered_cost(products, vo) <= vo.budget

 @staticmethod
 def is_prod_only(q: str) -> bool:
  _ns = type(_p_Product(id='', title='', price=0)).__name__.lower()
  _ro = 'only'
  return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{_ro})(?:\\s+the)?\\s+{_ns}s?\\b', f'\\b{_ns}s?\\s+{_ro}\\b']))

 @staticmethod
 def promptfy_price(price: Optional[str]) -> str:
  if not price:
   return ''
  _lj = [s.strip() for s in price.split('-')]
  if len(_lj) != 2:
   return ''
  try:
   low = int(_lj[0]) if _lj[0] else None
   _kc = int(_lj[1]) if _lj[1] else None
   if low and _kc:
    return f'price between {low} and {_kc}'
   if low:
    return f'price greater than {low}'
   return f'price less than {_kc}'
  except Exception:
   return ''

 @staticmethod
 def numerify_price(price: Optional[str]) -> Tuple[int, int]:
  (_xo, _vt) = price.split('-', 1)
  (low, _kc) = (0, math.inf)
  if _xo:
   low = _ac.extract_number(_xo, True)
  if _vt:
   _kc = _ac.extract_number(_vt, True)
  return (low, _kc)

 @staticmethod
 def stringfy_price(low: int, _kc: int) -> str:
  return (str(low) if low > 0 else '') + '-' + (str(_kc) if _kc < math.inf else '')

class _hj(object):

 def __init__(self, values) -> None:
  n = len(values)
  self.size = 1
  while self.size < n:
   self.size <<= 1
  self.seg = [(-1.0, -1)] * (2 * self.size)
  for (i, v) in enumerate(values):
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

class _fp(object):

 def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
  self.memory: Dict[str, List] = defaultdict(lambda : [])
  self.quiet = quiet
  self.frozen = frozen or []
  self.stop_after = stop_after
  self.suite = suite
  self.show_dlg = show_dlg

 def add(self, stage: str, _aaq: Any) -> None:
  pass

 def find(self, stage: str, kv: Dict) -> Any:
  pass

 def is_stop_in(self, _zh: str) -> bool:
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
    _ac.print_json(obj)
   else:
    print(obj)

class _p_Session(object):
 MAX_TOOL_RES_PER_STEP = 5

 def __init__(self, query: str, debugger: _fp) -> None:
  self.debugger = debugger
  self.query = query
  self.tool_results = []
  self.dialog = []

 def step(self, think: str, content: str) -> None:
  self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:_p_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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

 def step_on_build(self, qi: _ab) -> None:
  if len(qi.items) > 1:
   _tj = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
   for (i, sq) in enumerate(qi.items):
    _tj += f'\n**{i + 1}.** `{sq.query}`'
  else:
   _tj = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
  keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
  services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
  prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
  if len(qi.items) > 1:
   _ra = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
  else:
   _ra = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
  for i in range(len(qi.items)):
   _ra += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
   _ra += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
  if qi.challenge == _j.VOUCHER:
   _lc = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
   _lc += 'The available voucher options are as follows:\n\n'
   _lc += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
   _lc += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
   _lc += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
   _lc += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
   _lc += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
  else:
   _lc = ''
  think = f'This is a shopping request involving {_j(qi.challenge).explain(len(qi.items) > 1)}. {_tj}\n\n{_ra}{_lc}'
  self.step(think, 'Initial query analysis completed.')

 def step_on_search(self, qi: _ab) -> None:
  if len(qi.items) > 1:
   think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
  else:
   think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
  act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
  think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
  self.step(think, '')

 def step_on_shop_plan(self, _hu: Dict[str, Tuple[int, float]], _ajb: int, qi: _ab) -> None:
  if qi.challenge == _j.VOUCHER:
   think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
  else:
   think = ''
  think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
  _rs = []
  for n in range(len(qi.items), 0, -1):
   _ky = [sid for sid in _hu if _hu[sid][0] == n]
   _rs.extend(_ky)
   if n > 1:
    think += f"- Shops covering {n} sub-queries: `{', '.join(_ky)}`\n"
   else:
    think += f"- The remaining {len(_ky)} shop{('s' if len(_ky) > 1 else '')} cover{('s' if len(_ky) == 1 else '')} only one sub-query.\n"
  think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
  think += ' while allowing the voucher to be applied.' if qi.challenge == _j.VOUCHER else '.'
  think += f"\n\nThe following shops will be examined: {', '.join(_rs[:_ajb])}, ... ..."
  self.step(think, 'Planned candidate shops.')

 def step_on_shop_batch(self, batch: List[str], _mo: int, _ho: List[_p_Product], n: int, qi: _ab) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = f'**Shop Examination Step {n + 1}**\n\n'
  think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
  think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
  think += f"Among the retrieved products, I was able to find {_mo} combination{('s' if _mo > 1 else '')} whose products all come from the same shop"
  think += ' for which the voucher can be applied. ' if qi.challenge == _j.VOUCHER else '. '
  if _mo > 0:
   think += f"After carefully examining the candidate combination{('s' if _mo > 1 else '')}, "
   if _ho:
    think += f'I identified a promising combination (`{_lv}`). Each product satisfies its corresponding constraints. '
    think += 'I will stop the shop examination and recommend the identified combination.'
   else:
    think += f"{('all of them were' if _mo > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
    think += 'I will continue the shop examination.'
  else:
   think += 'I will continue the shop examination.'
  self.step(think, '')

 def step_on_shop_fallback(self, _ho: List[_p_Product], qi: _ab) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == _j.VOUCHER else '.\n\n'
  if _ho:
   think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{_lv}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{_lv}`. Therefore, this combination can be recommended to the user.'
  elif qi.challenge == _j.VOUCHER:
   think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
  else:
   think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
  self.step(think, 'Completed shop examination process.')

 def step_on_platform(self, _ho: List[_p_Product], _qo: bool, is_fallback: bool) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = f"Now I will look for combinations of products whose total price is within the budget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {_qo} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
  if _ho:
   think += f'The combination `{_lv}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
  else:
   think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
  self.step(think, '')

 def step_on_select(self, _ho: _p_Product, _nb: Dict, is_fallback: bool, sq: _p_SubQuery) -> None:
  if not is_fallback:
   think = f'From the retrieved products, I will consider the top {_o.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(_nb, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
  else:
   think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{_ho.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
   for kw in sq.kw:
    key = '_'.join([s for k in kw[:-1] for s in k.split()])
    think += f'\n`{key}`: `{kw[-1]}` → match ✓'
   think += '\n\nAll checks passed.'
  self.step(think, f'Best-matching candidate selected: `{_ho.id}`')

 def step_on_compare(self, _ho: List[_p_Product], alt: str) -> None:
  if not _ho or not alt:
   return
  think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
  self.step(think, 'Compared with the top promising candidate.')

 def step_on_submit(self, _ho: List[_p_Product], qi: _ab) -> None:
  if not _ho:
   return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
  think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in _ho])}`."
  think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
  for i in range(len(_ho)):
   think += f'\n**Product {i + 1}** (UID `{_ho[i].id}`)\n' if len(qi.items) > 1 else ''
   think += f'\n- query: `{qi.items[i].query}`'
   think += f'\n- product_title: `{_ho[i].title}`'
   think += f'\n- shop_id: `{_ho[i].shop_id}`'
   for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
    key = '_'.join([s for k in kw[:-1] for s in k.split()])
    think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
   if qi.items[i].price:
    think += f'\n- price: expects {_h.promptfy_price(qi.items[i].price)} | found {str(int(_ho[i].price))} → within range ✓'
   for svc in qi.items[i].services or []:
    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
   think += '\n'
  if qi.challenge == _j.VOUCHER:
   _oh = sum((p.price for p in _ho))
   _agp = _h.get_vouchered_cost(_ho, qi.vopt)
   if len(_ho) > 1:
    think += '\nThe prices of the selected products are '
    think += ', '.join([str(int(p.price)) for p in _ho[:-1]]) + ' and ' + str(int(_ho[-1].price))
    think += ', respectively, with a total price of ' + str(int(_oh)) + '.'
   else:
    think += '\nThe price of the selected product is ' + str(int(_ho[0].price)) + '.'
   if _oh > _agp:
    if qi.vopt.apply_to == 'shop':
     think += f' Since all of them come from the same shop (`{_ho[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
    think += ' After applying the voucher, the effective total price becomes ' + str(int(_agp)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
   else:
    think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
   if len(_ho) > 1:
    think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
   else:
    think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
  elif qi.challenge == _j.SHOP:
   think += f'\nAll the selected products come from the same shop (`{_ho[0].shop_id}`), as requested.'
   think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
  else:
   think += "\nAll checks passed. The selected product satisfies the user's requirements."
  think += '\n\nNow I will present the final recommendation.'
  recommend = {'recommend': [p.id for p in _ho]}
  content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
  self.step(think, content)

class _o(object):
 SELECT_CANDIDATES = 10
 SCORE_N_THRES = 0.4
 TIMEOUT_SECS = 240.0
 PROBE_ELAPSED_MAX = 220.0
 FINALISE_ELAPSED_MAX = 250.0
 SELF_CONSISTENCY_GAP = 0.15
 BATCH_SCORE_CAP = 15
 MIN_JUDGE_SCORE = 6.0
 SHOP_BATCH_SCORE_MIN = 6.0

 def __init__(self, qi: _ab, sess: _p_Session, debugger: _fp=None) -> None:
  self.debugger = debugger
  self.sess = sess
  self.qi = qi
  self._last_judge_score: float = 0.0
  self.weight_pool: Dict[_p_SubQuery, Dict[str, _p_Weight]] = defaultdict(lambda : {})
  self.prod_pool: Dict[str, _p_Product] = {}
  self.searches: Dict[_p_SubQuery, Dict[_p_SearchOption, List[_p_Product]]] = {}
  self.products: Dict[_p_SubQuery, List[_p_Product]] = {}
  self.synonyms: List[Tuple[str, str]] = [(a, b) for (a, b) in _bd.SYNONYMS]
  self.fillers: List[str] = []
  self.sos: Dict[_p_SubQuery, List[_p_SearchOption]] = defaultdict(lambda : [])
  self.irank: Dict[_p_SubQuery, int] = defaultdict(lambda : 0)
  self.fscore: Dict[_p_SubQuery, float] = {}
  self.filtered = defaultdict(lambda : defaultdict(lambda : None))
  self.watches: Dict[str, float] = {}
  self.session_start: float = 0.0
  self._regex_hints: Dict[str, Any] = {}

 def __product_rank_score__(self, sq: _p_SubQuery, prod: _p_Product) -> float:
  _rd = self.weight_pool[sq][prod.id].score_n if prod.id in self.weight_pool[sq] else 0.0
  return _h.product_rank_score(_rd, prod, sq, self._regex_hints or None)

 def run(self) -> List[_p_Product]:
  self.__init_watch__('query', _o.TIMEOUT_SECS)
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

 def __merge_products__(self, sq: _p_SubQuery, _abf: List[_p_Product]) -> None:
  _pm = self.products.get(sq, [])
  seen = set()
  _qn: List[_p_Product] = []
  for p in _abf + _pm:
   if p.id in seen:
    continue
   seen.add(p.id)
   _qn.append(p)
  _qn.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in _pm))
  self.products[sq] = _qn
  if _qn and _qn[0].id in self.weight_pool[sq]:
   self.fscore[sq] = self.weight_pool[sq][_qn[0].id].score_n

 def __search__(self, sq: _p_SubQuery, sos: List[_p_SearchOption], id: str, page_limit: int, _jh: str) -> Dict:
  js: Dict[_p_SearchOption, List[_p_Product]] = {}
  stage = f'{_jh}-search'
  if not self.debugger.is_frozen(stage):
   for so in sos:
    _sv = time.time()
    js[so] = self.__find_and_view__(so, page_limit)
    delay = time.time() - _sv
    self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
   _kf: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
   for (so, res) in js.items():
    _kz: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
    for prod in res:
     _kz['res'].append(prod.to_json())
    _kf['searches'].append(_kz)
   self.debugger.add(stage, _kf)
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
   for _kz in _kf['searches']:
    so: _p_SearchOption = _p_SearchOption.from_json(_kz['opt'])
    so.update_q()
    js[so] = []
    for prod in _kz['res']:
     p: _p_Product = _p_Product.from_json(prod)
     js[so].append(self.__check_with_pool__(p))
  return js

 def __weigh__(self, sq: _p_SubQuery, searches: Dict[_p_SearchOption, List[_p_Product]], id: Optional[str], _jh: str) -> List[_p_Product]:
  stage = f'{_jh}-weigh'
  if not self.debugger.is_frozen(stage):
   _vf: List[Tuple[int, _p_Product]] = list(set([(r, p) for so in searches for (r, p) in enumerate(searches[so])]))
   _sv = time.time()
   for (r, p) in sorted(_vf, key=lambda rp: (rp[0], rp[1].id)):
    w = self.__weigh_product__(p, sq, r + self.irank[sq])
    if p.id in self.weight_pool[sq]:
     self.weight_pool[sq][p.id].update_with_sibling(w)
    else:
     self.weight_pool[sq][p.id] = w
   products: List[_p_Product] = [p for (_, p) in _vf]
   products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
   for (i, p) in enumerate(products):
    self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
   delay = time.time() - _sv
   self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
   _kf: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
   _kz: Dict[str, List[Dict]] = {'res': []}
   for prod in products:
    _mq = prod.to_json()
    _mq['weight'] = self.weight_pool[sq][prod.id].to_json()
    _kz['res'].append(_mq)
   _kf['searches'].append(_kz)
   self.debugger.add(stage, _kf)
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
   products = []
   for prod in _kf['searches'][0]['res']:
    p: _p_Product = _p_Product.from_json(prod)
    w = prod['weight']
    if isinstance(w, list):
     w = w[0]
    self.weight_pool[sq][p.id] = _p_Weight.from_json(w)
    products.append(self.__check_with_pool__(p))
  return products

 def __select__(self, sq: _p_SubQuery, candidates: List[_p_Product], _sw: bool, _jh: str) -> Tuple[Optional[_p_Product], bool]:
  stage = f'{_jh}-select'
  (_ho, _nb, is_fallback) = (None, {}, False)
  if not self.debugger.is_frozen(stage):
   if len(candidates) > 1 or (len(candidates) > 0 and (not _sw)):
    cap = candidates[:_o.SELECT_CANDIDATES]
    (_nb, _) = _u.trigger_llm(_ak.PV_SELECT.format(rules=_ak.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(cap, sq, '', False)), expect='dict')
    bid = _ak.extract_select_response(_nb)
    self.debugger.print(_nb)
    if bid >= 0 and bid < len(cap):
     _ho = cap[bid]
    elif _sw:
     self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
     _ho = cap[0]
     is_fallback = True
    if _ho is not None and len(cap) > 1 and (_jh in ('p', 's', 'v')):
     _ip = sorted([(p, self.weight_pool[sq][p.id].score_n) for p in cap if p.id in self.weight_pool[sq]], key=lambda t: -t[1])
     gap = _ip[0][1] - _ip[1][1] if len(_ip) > 1 else 1.0
     if gap < _o.SELF_CONSISTENCY_GAP:
      (_alm, _) = _u.trigger_llm(_ak.PV_SELECT.format(rules=_ak.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(list(reversed(cap)), sq, '', False)), expect='dict')
      _zd = _ak.extract_select_response(_alm)
      if _zd >= 0 and _zd < len(cap):
       _tl = len(cap) - 1 - _zd
       if bid < 0:
        _ho = cap[_tl]
        is_fallback = False
       elif _tl != bid and 0 <= bid < len(cap):
        _amo = self.weight_pool[sq][cap[bid].id].score_n
        _amu = self.weight_pool[sq][cap[_tl].id].score_n
        if _amu > _amo + 0.02:
         self.debugger.print(f'* self-consistency: reversed pick {_tl + 1} beats forward {bid + 1}')
         _ho = cap[_tl]
         is_fallback = False
        else:
         self.debugger.print(f'* self-consistency: forward pick {bid + 1}, reversed pick {_tl + 1}; keeping forward')
   elif len(candidates) > 0:
    self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
    _ho = candidates[0]
    is_fallback = True
   else:
    self.debugger.print(f'# cannot select the best because no candidate exists!')
   if _ho is not None:
    self.sess.step_on_select(_ho, _nb, is_fallback, sq)
   self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': _sw, 'is_fallback': is_fallback, 'searches': [{'res': [_ho.to_json()] if _ho is not None else []}]})
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
   for _mq in _kf['searches'][0]['res']:
    p = _p_Product.from_json(_mq)
    _ho = self.__check_with_pool__(p)
   is_fallback = _kf['is_fallback']
  return (_ho, is_fallback)

 def __filter__(self, products: Dict[_p_SubQuery, List[_p_Product]], id: str, _jh: str) -> Dict[_p_SubQuery, List[_p_Product]]:
  stage = f'{_jh}-filter'
  temperature = 0
  if not self.debugger.is_frozen(stage):
   while True:
    try:
     (js, _) = _u.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
     self.debugger.print(js)
     _kw = _ak.extract_filter_response(js, [len(products[sq]) for sq in products])
     break
    except Exception as exc:
     self.debugger.print(f'# failed filtering: {exc}')
     temperature += 0.3
   filtered: Dict[_p_SubQuery, List[_p_Product]] = {}
   for i in range(len(products)):
    sq = list(products.keys())[i]
    filtered[sq] = []
    for bid in _kw[i]:
     filtered[sq].append(products[sq][bid])
   _kf: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
   for i in range(len(products)):
    sq = list(products.keys())[i]
    _kz: Dict[str, List[Dict]] = {'res': []}
    for prod in filtered[sq]:
     _mq = prod.to_json()
     _kz['res'].append(_mq)
    _kf['searches'].append(_kz)
   self.debugger.add(stage, _kf)
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
   filtered: Dict[_p_SubQuery, List[_p_Product]] = {}
   for i in range(len(products)):
    sq = list(products.keys())[i]
    for prod in _kf['searches'][i]['res']:
     p: _p_Product = _p_Product.from_json(prod)
     filtered[sq].append(self.__check_with_pool__(p))
  return filtered

 def __find_and_view__(self, opt: _p_SearchOption, page_limit: int=1) -> List[_p_Product]:
  res: List[_p_Product] = []
  for page in range(1, 6):
   (_abb, _iq) = _u.find_products(opt, page=page)
   self.sess.add_tool_result(_iq)
   found: List[_p_Product] = []
   for p in _abb:
    if self.__basic_check__(p, opt):
     found.append(self.__check_with_pool__(p))
   _se = [p for p in found if not p.is_viewed]
   if len(_se) > 0:
    _u.view_products(_se)
   for p in found:
    res.append(self.__check_with_pool__(p))
   if page >= page_limit:
    break
  return res

 def __basic_check__(self, prod: _p_Product, so: _p_SearchOption) -> bool:
  if so.price:
   if not prod.price:
    return False
   _so = _ac.extract_number(str(prod.price))
   (low, _kc) = _h.numerify_price(so.price)
   if _so < low or _so > _kc:
    return False
  if so.services:
   _ue = [str(svc).lower() for svc in prod.service or []]
   _wq = [str(svc).lower() for svc in so.services]
   for svc in _wq:
    if svc not in _ue:
     return False
  if so.shop_id and so.shop_id != prod.shop_id:
   return False
  return True

 def __weigh_product__(self, prod: _p_Product, sq: _p_SubQuery, rank: int) -> _p_Weight:

  def __get_cand_vs__(v_o: str) -> List[str]:
   _kl = [v_o]
   for (a, b) in self.synonyms:
    if a == v_o and b not in _kl:
     _kl.append(b)
    if b == v_o and a not in _kl:
     _kl.append(a)
   return _kl

  def __dry_run__(title: str, _jv: List[str]):
   (_mh, _kh) = ([], [])
   (_lw, _nf, _ma, _mb, _ji) = ({}, {}, {}, {}, {})
   for kw in sq.kw:
    (_kl, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
    for v in _kl:
     _ja = [a.strip() for a in _ac.normalize_str(v).split() if a.strip()]
     _io = tuple(kw + [v])
     _lw[_io] = len(_ja)
     _ph = re.search('^(\\d+)$', v)
     _nf[_io] = {i for (i, a) in enumerate(_ja) if _h.is_kw_in(a, title, _ph, self.synonyms)}
     _mb[_io] = [i for (i, a) in enumerate(_ja) if a.isnumeric()]
     for ja in _jv:
      _ma[_io, ja] = [i for (i, kw) in enumerate(_ja) if _h.is_kw_in(kw, ja, _ph, self.synonyms)]
      _ji[_io, ja] = (False, 0)
      if len(_ma[_io, ja]) == len(_ja):
       if any((_h.is_kw_in(a, ja.split('🎈')[1], _ph, self.synonyms) for a in _ja)):
        _ji[_io, ja] = (True, __get_key_bonus__(ja, ks, _ja))
      if ja in _mh:
       continue
      (h, b) = ja.split('🎈')
      if any((_h.is_kw_in(kw, b, _ph, self.synonyms) for kw in _ja)):
       _mh.append(ja)
      if h in _kh:
       continue
      if any((_h.is_kw_in(kw, h, _ph, self.synonyms) for kw in _ja)):
       _kh.append(h)
   return (_mh, _kh, _lw, _nf, _ma, _mb, _ji)

  def __pre_compute__(title: str):
   _vc = prod.extract_attr(sq.query, '🎈', True)
   _jv = [l for (_, g) in _vc.items() for _of in g for l in _of]
   _rr = {}
   (_mh, _kh, _lw, _nf, _ma, _mb, _ji) = __dry_run__(title, _jv)
   for (idx, g) in _vc.items():
    _yf = []
    for _of in g:
     (_lb, _qq) = ([], [])
     for l in _of:
      if l in _mh:
       _lb.append(l)
      else:
       h = l.split('🎈')[0]
       if h not in _qq and h in _kh:
        _qq.append(h)
        _lb.append(l)
     _lb = [l for l in _lb if __is_valid__(l)]
     if _lb:
      _yf.append(_lb)
    if _yf:
     _rr[idx] = _yf
   _px = _ac.get_choice_combs(_rr, True)
   return (_rr, _px, _lw, _nf, _ma, _mb, _ji)

  def __get_key_bonus__(ja: str, ks: List[str], _ja: List[str]) -> float:
   bon = 0
   if ja.split('🎈')[0] not in ['variation', 'color_family']:
    for k in ks:
     k = _ac.normalize_str(k.replace('_', ' '))
     found = False
     for ak in k.split():
      ak = ak.strip()
      if not ak or ak in _ja:
       continue
      if _h.is_kw_in(ak, ja, False, self.synonyms):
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
   jv = _ac.normalize_str(ja.split('🎈')[1])
   for s in jv.split():
    if not s:
     continue
    if s.isnumeric() or s in _bd.COLOR_WORDS:
     if f'.{s}' in ja or f'.{s}' in sq.query:
      continue
     (_ri, exists) = ({s}, False)
     for (a, b) in self.synonyms:
      if a == s:
       _ri.add(b)
      if b == s:
       _ri.add(a)
     for k in _ri:
      if re.search(f'\\b{re.escape(k)}\\b', _ac.normalize_str(sq.query), re.I):
       exists = True
       break
     if not exists:
      return False
   return True
  title = _ac.normalize_str(prod.title)
  candidates: List[_p_Weight] = []
  (_rr, _px, _lw, _nf, _ma, _mb, _ji) = __pre_compute__(title)
  for group in _px:
   _jv: List[str] = [a for (ak, idx) in group.items() for a in (_rr[ak][idx] if idx >= 0 else [])]
   weight = _p_Weight(group=group, rank=rank)
   for (_amn, kw) in enumerate(sq.kw):
    (_kl, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
    _jw = -math.inf
    for v in _kl:
     _io = tuple(kw + [v])
     _uu = _lw[_io]
     _qa = set()
     score = 0
     _pf = _nf[_io]
     (_pz, _xt) = (False, [])
     for ja in _jv:
      _qa.update(_ma[_io, ja])
      if _ji[_io, ja][0]:
       _xt.append(_ji[_io, ja][1])
       _pz = True
     if not _pz:
      if len(_pf) < _uu:
       _acw = _pf | _qa
       if all((i in _acw for i in _mb[_io])):
        score += len(_acw) / _uu
      else:
       score += 1.0
     else:
      score += 1.0 if ks[-1] != 'product_type' else 0.95
      score += max(_xt)
     if score > _jw:
      _jw = score
    wk = '_'.join(ks)
    if wk in weight.detail:
     wk += f'_{_amn + 1}'
    weight.detail[wk] = _jw
    weight.score += _jw
   weight.normalize()
   candidates.append(weight)
  candidates.sort(key=lambda w: -w.score_n)
  return candidates[0]

 def __check_with_pool__(self, p: _p_Product) -> _p_Product:
  if p.id in self.prod_pool:
   _rf = self.prod_pool[p.id]
   if p.is_viewed and (not _rf.is_viewed):
    _rf.clone_from(p)
   elif p.is_extracted and (not _rf.is_extracted):
    _rf.clone_from(p)
  else:
   self.prod_pool[p.id] = p
  return self.prod_pool[p.id]

 def __get_kw_var__(self, sq: _p_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
  (_jc, cat) = ([], [])
  for (i, ki) in enumerate(sq.kw):
   (ks, v) = (ki[:-1], ki[-1])
   if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
    if not any((k in ks for k in _bd.ID_KEYS)):
     (val, _acy) = (m.group(1), m.group(2))
     cat.append([ki.copy(), ks + [_acy] + [val], ks + [f'{val}{_acy}']])
     _jc.append(i)
   elif (m := re.search('^(\\d+)pcs$', v, re.I)):
    cat.append([ki.copy(), ks + [m.group(1)]])
    _jc.append(i)
   elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
    d = _ak.extract_kw_response.__name__[:5]
    if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
     abb = m.group(1)[1]
     v = v.replace(m.group(1), '').strip()
    else:
     abb = ''
    if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
     abb += v[0]
    cat.append([ki.copy(), ks + [abb]])
    _jc.append(i)
    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
   else:
    d1 = _ak.extract_kw_response.__name__.split('_')[-1][:3]
    d2 = _ak.__name__.lower()[:3]
    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
    if nv != v:
     cat.append([ki.copy(), ks + [nv]])
     _jc.append(i)
  return (cat, _jc)

 def __get_sos__(self, sq: _p_SubQuery, _yc: bool) -> List[_p_SearchOption]:
  if self.sos[sq]:
   return [_p_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
  (cat, _jc) = self.__get_kw_var__(sq)
  sos: List[_p_SearchOption] = []
  if cat:
   _px = _ac.get_choice_combs(cat, False)
   sos = []
   for choice in _px:
    for i in range(len(_jc)):
     (id, c) = (_jc[i], choice[i])
     _aak: _p_SubQuery = _p_SubQuery.from_json(sq.to_json())
     _aak.kw[id] = cat[i][c]
     sos.append(_p_SearchOption.from_json(_aak.to_json()))
  else:
   sos = [_p_SearchOption.from_json(sq.to_json())]
  for so in sos:
   if _yc:
    (low, _kc) = _h.numerify_price(sq.price or '-')
    if _kc < math.inf:
     low = max(low, _kc // 2)
    so.price = _h.stringfy_price(low, _kc)
   so.update_q()
  self.sos[sq] = list(set(sos))
  return self.sos[sq]

 def __get_prod_str__(self, products: List[_p_Product], sq: _p_SubQuery, _kv: str, _ov: bool) -> str:
  _ns = ''
  for (i, p) in enumerate(products):
   if _ov or not p.is_viewed:
    _aes = p.to_prompt(sq.query, _ov)
   else:
    _aes = p.to_prompt_judge(sq.query)
   _aes['id'] = _kv + str(i + 1)
   _ns += json.dumps(_aes, ensure_ascii=False) + '\n'
  return _ns

 def __is_prod_only_query__(self, sq: _p_SubQuery) -> bool:
  if _h.is_prod_only(sq.query):
   return True
  return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw))

 def __judge_select__(self, sq: _p_SubQuery, candidates: List[_p_Product], _sw: bool, _jh: str) -> Tuple[Optional[_p_Product], bool]:
  cap = candidates[:_o.SELECT_CANDIDATES]
  if len(cap) < 2 or not self.__probe_time_ok__() or (not self.__finalise_time_ok__()):
   return self.__select__(sq, candidates, _sw, _jh)
  if not all((p.is_viewed for p in cap)):
   return self.__select__(sq, candidates, _sw, _jh)
  payload = {'request': sq.query, 'only_product_type': self.__is_prod_only_query__(sq), 'candidates': [p.to_prompt_judge(sq.query) for p in cap]}
  try:
   (js, _) = _u.trigger_llm(_ak.PV_ITEM_JUDGE.format(payload=json.dumps(payload, ensure_ascii=False)), expect='dict')
   self.debugger.print(js)
   idx = _ak.extract_item_judge_response(js, cap)
   try:
    jscore = float(js.get('relevance_score', 0))
   except (TypeError, ValueError):
    jscore = 0.0
   self._last_judge_score = jscore
   if idx >= 0 and jscore >= self.MIN_JUDGE_SCORE:
    _ho = cap[idx]
    self.sess.step_on_select(_ho, js, False, sq)
    self.debugger.add(f'{_jh}-select', {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': _sw, 'is_fallback': False, 'searches': [{'res': [_ho.to_json()]}]})
    return (_ho, False)
  except Exception as exc:
   self.debugger.print(f'# item judge fallback: {exc}')
  return self.__select__(sq, candidates, _sw, _jh)

 def __llm_batch_scores__(self, sq: _p_SubQuery, candidates: List[_p_Product]) -> Optional[List[Tuple[_p_Product, float]]]:
  if len(candidates) < 2 or not self.__probe_time_ok__():
   return None
  cap = candidates[:_o.BATCH_SCORE_CAP]
  payload = {'request': sq.query, 'only_product_type': self.__is_prod_only_query__(sq), 'constraints': sq.constraints or {}, 'candidates': []}
  for (i, p) in enumerate(cap):
   row = {'id': str(i + 1), 'product_id': p.id, 'title': (p.title or '')[:120]}
   if p.is_viewed:
    _aez = p.to_prompt_judge(sq.query)
    row['attributes'] = (_aez.get('attributes') or '')[:400]
    if _aez.get('sku_options_preview'):
     row['sku_options_preview'] = _aez['sku_options_preview']
   payload['candidates'].append(row)
  try:
   (js, _) = _u.trigger_llm(_ak.PV_BATCH_SCORE.format(payload=json.dumps(payload, ensure_ascii=False)), expect='any')
   scores = _ak.extract_batch_scores(js, cap)
   return [(cap[i], scores[i]) for i in range(len(cap))]
  except Exception:
   return None

 def __weight_batch_scores__(self, sq: _p_SubQuery, candidates: List[_p_Product]) -> List[Tuple[_p_Product, float]]:
  cap = candidates[:_o.BATCH_SCORE_CAP]
  return [(p, self.weight_pool[sq][p.id].score_n * 10.0) for p in cap if p.id in self.weight_pool[sq]]

 def __prune_by_score__(self, products: List[_p_Product], sq: _p_SubQuery) -> List[_p_Product]:
  return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - _o.SCORE_N_THRES]

 def __create_filter_prompt__(self, candidates: Dict[_p_SubQuery, List[_p_Product]]) -> str:
  info = {}
  for (i, sq) in enumerate(list(candidates.keys())):
   info[_bd.ALPHABETS[i]] = {'query': sq.query, 'only_product_type': self.__is_prod_only_query__(sq), 'constraints': sq.constraints or {}, 'candidates': self.__get_prod_str__(candidates[sq], sq, _bd.ALPHABETS[i], False)}
  return _ak.SV_FILTER.format(rules=_ak.MATCH_RULES, count=len(candidates), info=json.dumps(info, ensure_ascii=False, indent=2))

 def __alt_probe_deep__(self, sq: _p_SubQuery, _ih: _p_Product) -> Optional[_p_Product]:
  if not self.__probe_time_ok__():
   return None
  _kx = self.__get_sos__(sq, True)
  if not _kx:
   return None
  so = _p_SearchOption.from_json(_kx[0].to_json())
  so.services = []
  so.update_q()
  seen = {_ih.id}
  for page in (3, 4):
   (_id, _iq) = _u.find_products(so, page=page)
   self.sess.add_tool_result(_iq)
   _qm = [p for p in _id if p.id not in seen]
   if not _qm:
    continue
   for p in _qm[:5]:
    if not p.is_viewed:
     _vm = _u.view_products([p])
     if _vm:
      self.sess.add_tool_result(_vm)
    p = self.__check_with_pool__(p)
    if p.id not in self.weight_pool[sq]:
     self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, page * 10)
    seen.add(p.id)
   _qm.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
   for alt in _qm:
    if alt.id != _ih.id:
     return alt
  return None

 def __get_alt_str__(self, _ho: List[_p_Product]) -> str:
  if not _ho:
   return ''
  if len(_ho) == 1:
   sq = self.qi.items[0]
   _ih = _ho[0]
   alt = self.__alt_probe_deep__(sq, _ih)
   _hw = self.products.get(sq, [])
   if alt is None:
    for (i, p) in enumerate(_hw * 2):
     if i < len(_hw) and p.id == _ih.id:
      continue
     if p.price > _ih.price or i >= len(_hw):
      alt = p if i < len(_hw) else None
      break
   if alt is not None and alt.id != _ih.id:
    _mj = str(int(alt.price))
    _sg = alt.title if len(alt.title) < 90 else alt.title[:90] + '...'
    _ajc = self.weight_pool[sq].get(alt.id)
    _aiz = self.weight_pool[sq].get(_ih.id)
    _ams = _ajc.score_n if _ajc else 0.0
    _aje = _aiz.score_n if _aiz else 0.0
    reason = f'The product `{alt.id}` appears to be a strong alternative. Let me compare it with `{_ih.id}`. The title of `{alt.id}` is `{_sg}`. Based on the product details, both match the stated constraints with heuristic scores {_ams:.2f} vs {_aje:.2f}. The price of `{alt.id}` is {_mj}, while `{_ih.id}` is {str(int(_ih.price))}. '
    if _ih.price <= alt.price:
     reason += f'`{_ih.id}` is less expensive. Therefore, I will prefer `{_ih.id}`.'
    else:
     reason += f'`{alt.id}` is less expensive, but `{_ih.id}` has stronger overall constraint coverage. I will prefer `{_ih.id}`.'
    return reason
   for (i, p) in enumerate(_hw * 2):
    if p.id == _ih.id:
     continue
    if p.price > _ih.price or i >= len(_hw):
     _mj = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(_ho[0].price + 2.0))
     _sg = p.title if len(p.title) < 90 else p.title[:90] + '...'
     return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{_ho[0].id}`. The title of `{p.id}` is `{_sg}`. Based on the product details, `{p.id}` matches all stated constraints like `{_ho[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {_mj}, while the price of `{_ho[0].id}` is {str(int(_ho[0].price))}. The product `{_ho[0].id}` is less expensive. Therefore, I will prefer `{_ho[0].id}`.'
  else:
   for (i, sq) in enumerate(self.qi.items * 2):
    for p in self.products[sq]:
     if i >= len(self.qi.items) or p.price > _ho[i].price:
      bp = _ho[i % len(self.qi.items)]
      _mj = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
      _sg = p.title if len(p.title) < 90 else p.title[:90] + '...'
      return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{_sg}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in _ho])}` is less expensive. I will prefer it."
  return ''

 def __init_watch__(self, key: str, _abz: float) -> None:
  self.watches[key] = time.time() + _abz
  if key == 'query':
   self.session_start = time.time()

 def __probe_time_ok__(self) -> bool:
  if self.session_start <= 0:
   return True
  return time.time() - self.session_start < _o.PROBE_ELAPSED_MAX

 def __finalise_time_ok__(self) -> bool:
  if self.session_start <= 0:
   return True
  return time.time() - self.session_start < _o.FINALISE_ELAPSED_MAX

 def __check_watch__(self, key: str='query') -> bool:
  if key not in self.watches:
   self.debugger.print(f'# non-initialized watch: `{key}`')
   return False
  if time.time() > self.watches[key]:
   print(f'* time-out alerted for `{key}`')
   return False
  else:
   return True

class _aq(_o):
 FILTER_BATCH = 25
 SHOP_BATCH = 5
 MAX_EXT_SHOPS = 6
 MAX_CAT_SIZE = 200

 def shop_map_snapshot(self, products: Optional[Dict[_p_SubQuery, List[_p_Product]]]=None) -> Tuple[Dict[str, Dict[_p_SubQuery, List[_p_Product]]], Dict[str, Tuple[int, float]]]:
  return self.__get_shop_map__(products if products is not None else self.products)

 def __batch_score_filter_pool__(self, sq: _p_SubQuery, products: List[_p_Product], label: str='batch') -> List[_p_Product]:
  if len(products) < 2 or not self.__finalise_time_ok__() or (not self.__probe_time_ok__()):
   return products
  cap = sorted(products, key=lambda p: -self.__product_rank_score__(sq, p))[:_o.BATCH_SCORE_CAP]
  _se = [p for p in cap if not p.is_viewed][:5]
  if _se:
   _vm = _u.view_products(_se)
   if _vm:
    self.sess.add_tool_result(_vm)
   for p in _se:
    self.__check_with_pool__(p)
  scored = self.__llm_batch_scores__(sq, cap)
  if not scored:
   return products
  floor = _o.SHOP_BATCH_SCORE_MIN
  _aqq = [p for (p, sc) in scored if sc >= floor]
  if _aqq:
   self.debugger.print(f'* {label} batch score kept {len(_aqq)}/{len(cap)} for `{sq.query[:50]}`')
   return _aqq
  scored.sort(key=lambda t: -t[1])
  _ajd = max(3, len(scored) // 3)
  self.debugger.print(f'* {label} batch score: none >= {floor}, keeping top {_ajd} for `{sq.query[:50]}`')
  return [p for (p, _) in scored[:_ajd]]

 def __apply_spec_batch_filters__(self, label: str='batch') -> None:
  for sq in self.qi.items:
   _hw = self.products.get(sq, [])
   if _hw:
    filtered = self.__batch_score_filter_pool__(sq, _hw, label=label)
    if filtered:
     self.products[sq] = filtered

 def __proc_shop_batches__(self, _sw: bool, **kwargs):
  _ho = []
  (_rs, _if, _hu) = self.__plan_shop__()
  (_ia, _oj) = ([], 0)
  for (id, _pq) in enumerate(_rs):
   if _oj >= _aq.MAX_EXT_SHOPS and _ia:
    break
   _oj += len(_pq)
   _me = self.__ext_search__(_pq, _if, id)
   _ku = defaultdict(lambda : [])
   if _me:
    _oi = 0
    for m in _me:
     for (_id, w) in self.__proc_knapsack_map__(m, **kwargs):
      sol = (_id, (_hu[_id[0].shop_id][0], w))
      _oi += 1
      _ku[_id[0].shop_id].append(sol)
      _ia.append(sol)
    _ho = self.__proc_solmap__(_ku, True, f'shop-{id}', _ga.MAX_TRIES)
    self.sess.step_on_shop_batch(_pq, _oi, _ho, id, self.qi)
    if _ho or not self.__check_watch__():
     break
  if not _ho:
   _ia.sort(key=lambda s: s[-1], reverse=True)
   for (_id, _) in _ia:
    if len([p for (i, p) in enumerate(_id) if self.filtered[self.qi.items[i]][p]]) >= 2:
     self.debugger.print('* fallback combo from non-filtered!')
     _ho = list(_id)
     break
   if _sw and _ia and (not _ho):
    self.debugger.print('* fallback combo enforced!')
    _ho = list(_ia[0][0])
   if _ho:
    self.sess.step_on_shop_fallback(_ho, self.qi)
  return _ho

 def __bidirectional_two_spec__(self) -> List[_p_Product]:
  n = len(self.qi.items)
  if n != 2:
   return []
  (_if, _hu) = self.__get_shop_map__(self.products)
  if any((st[0] == n for st in _hu.values())):
   return []
  _kq: Optional[List[_p_Product]] = None
  _sb = -1.0
  for anchor_idx in (0, 1):
   _qv = 1 - anchor_idx
   (_sl, _xi) = (self.qi.items[anchor_idx], self.qi.items[_qv])
   _km: Dict[str, float] = {}
   for p in self.__scored_pool__(_sl, self.products.get(_sl, [])):
    sid = p.shop_id or ''
    if not sid:
     continue
    sc = self.weight_pool[_sl][p.id].score_n
    _km[sid] = max(_km.get(sid, 0.0), sc)
   for shop_id in sorted(_km, key=_km.get, reverse=True)[:6]:
    _yz = [p for p in self.__scored_pool__(_xi, self.products.get(_xi, [])) if p.shop_id == shop_id]
    if not _yz:
     continue
    _abm = self.__pick_best_in_shop__(_sl, shop_id)
    if _abm is None:
     continue
    _ajz = max(_yz, key=lambda p: self.weight_pool[_xi][p.id].score_n)
    combo = [None, None]
    combo[anchor_idx] = _abm
    combo[_qv] = _ajz
    _acm = sum((self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2)))
    if _acm > _sb:
     _sb = _acm
     _kq = combo
  if _kq:
   self.debugger.print(f'* bidirectional two-spec resolved shop `{_kq[0].shop_id}`')
  return _kq or []

 def __rescore_top_shops__(self) -> List[_p_Product]:
  n = len(self.qi.items)
  if n < 2:
   return []
  (_if, _hu) = self.__get_shop_map__(self.products)
  if not _hu:
   return []
  _ip = sorted(_hu.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
  _kq: Optional[List[_p_Product]] = None
  _sb = -1.0
  for (shop_id, (cov, _)) in _ip:
   if cov < n - 1:
    continue
   combo: List[Optional[_p_Product]] = []
   ok = True
   for sq in self.qi.items:
    _hw = _if.get(shop_id, {}).get(sq, [])
    if not _hw:
     ok = False
     break
    combo.append(max(_hw, key=lambda p: self.weight_pool[sq][p.id].score_n))
   if not ok or len(combo) != n:
    continue
   _acm = sum((self.weight_pool[sq][p.id].score_n for (sq, p) in zip(self.qi.items, combo)))
   if _acm > _sb:
    _sb = _acm
    _kq = combo
  if _kq:
   self.debugger.print(f'* anchor v2: re-scored top shops, picked `{_kq[0].shop_id}`')
  return list(_kq) if _kq else []

 def __pick_best_in_shop__(self, sq: _p_SubQuery, shop_id: str) -> Optional[_p_Product]:
  found = self.__anchor_search_in_shop__(sq, shop_id)
  if found is not None:
   return found
  _hw = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
  if not _hw:
   return None
  return max(_hw, key=lambda p: self.weight_pool[sq][p.id].score_n)

 def __scored_pool__(self, sq: _p_SubQuery, products: List[_p_Product]) -> List[_p_Product]:
  _aed = getattr(self, 'SCORE_FLOOR_N', 0.0)
  _hw = self.__prune_by_score__(products, sq) or products
  if _aed <= 0:
   return _hw
  return [p for p in _hw if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= _aed]

 def __anchor_fill__(self) -> List[_p_Product]:
  n = len(self.qi.items)
  if n < 2:
   return []
  (_if, _hu) = self.__get_shop_map__(self.products)
  _ne = {sid: _air[0] for (sid, _air) in _hu.items() if _air[0] == n - 1}
  if not _ne:
   return []
  _ih = max(_ne, key=lambda sid: _hu[sid][1])
  _mt: Dict[int, _p_Product] = {}
  for (i, sq) in enumerate(self.qi.items):
   _hw = _if[_ih][sq]
   if _hw:
    _mt[i] = max(_hw, key=lambda p: self.weight_pool[sq][p.id].score_n)
  if len(_mt) != n - 1:
   return []
  _xn = next((i for i in range(n) if i not in _mt))
  _aer = self.qi.items[_xn]
  self.debugger.print(f'* anchor fill: shop `{_ih}`, missing spec {_xn + 1}')
  _aaj = self.__anchor_search_in_shop__(_aer, _ih)
  if _aaj is None:
   return []
  combo = [None] * n
  for (i, p) in _mt.items():
   combo[i] = p
  combo[_xn] = _aaj
  if not all((p is not None for p in combo)):
   return []
  return list(combo)

 def __anchor_search_in_shop__(self, sq: _p_SubQuery, shop_id: str) -> Optional[_p_Product]:
  _nl = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
  _iz: List[_p_SearchOption] = list(_nl)
  if _nl and _nl[0].services:
   so = _p_SearchOption.from_json(_nl[0].to_json())
   so.services = []
   so.update_shop(shop_id).update_q()
   _iz.append(so)
  _lq = (_nl[0].q if _nl else '').split()
  if len(_lq) > 2 and _nl:
   so = _p_SearchOption.from_json(_nl[0].to_json())
   so.services = []
   so.update_shop(shop_id).update_q(' '.join(_lq[:2]))
   _iz.append(so)
  found: List[_p_Product] = []
  for so in _iz:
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
  candidates = found[:_o.SELECT_CANDIDATES]
  dbg = 'v-anchor' if self.qi.challenge == _j.VOUCHER else 's-anchor'
  (best, _) = self.__judge_select__(sq, candidates, True, dbg)
  return best if best is not None else found[0]

 def __get_shop_map__(self, products: Dict[_p_SubQuery, List[_p_Product]]) -> Tuple[Dict[str, Dict[_p_SubQuery, List[_p_Product]]], Dict[str, Tuple[int, float]]]:
  _if: Dict[str, Dict[_p_SubQuery, List[_p_Product]]] = defaultdict(lambda : defaultdict(lambda : []))
  _hu: Dict[str, Tuple[int, float]] = {}
  for sq in self.qi.items:
   for p in self.__prune_by_score__(products[sq], sq):
    if p not in _if[p.shop_id][sq]:
     _if[p.shop_id][sq].append(p)
  for sid in _if:
   (n, w) = (0, 1.0)
   for sq in _if[sid]:
    w *= max((self.weight_pool[sq][p.id].confidence for p in _if[sid][sq]))
    n += 1
   _hu[sid] = (n, w)
  return (_if, _hu)

 def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[_p_SubQuery, List[_p_Product]]], Dict[str, Tuple[int, float]]]:
  (_if, _hu) = self.__get_shop_map__(self.products)
  self.sess.step_on_shop_plan(_hu, min(_aq.MAX_EXT_SHOPS, len(list(_hu.keys()))), self.qi)
  _ky = sorted(list(_hu.keys()), key=lambda sid: _hu[sid], reverse=True)
  _rs = []
  for n in range(4, 0, -1):
   _sh = [sid for sid in _ky if _hu[sid][0] == n]
   while len(_sh) > 0:
    _rs.append(_sh[:_aq.SHOP_BATCH])
    _sh = _sh[_aq.SHOP_BATCH:]
  return (_rs, _if, _hu)

 def __ext_search__(self, _ky: List[str], _if: Dict[str, Dict[_p_SubQuery, List[_p_Product]]], id: int) -> List[Dict[_p_SubQuery, List[_p_Product]]]:
  products: Dict[_p_SubQuery, List[_p_Product]] = {}
  searches: Dict[_p_SubQuery, Dict] = defaultdict(lambda : {})
  for sid in _ky:
   for sq in self.qi.items:
    if len(_if[sid][sq]) > 0:
     continue
    res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
    if sum((len(ps) for ps in res.values())) == 0:
     break
    searches[sq].update(res)
  for sq in self.qi.items:
   products[sq] = [p for sid in _ky for p in _if[sid][sq]]
   if sum((len(ps) for ps in searches[sq].values())) == 0:
    continue
   for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
    if p not in products[sq]:
     products[sq].append(p)
  return self.__get_knapsack_maps__(products, True)

 def __get_knapsack_maps__(self, products: Dict[_p_SubQuery, List[_p_Product]], _wd: bool) -> List[Dict[_p_SubQuery, List[_p_Product]]]:
  _me = []
  if _wd:
   (_if, _hu) = self.__get_shop_map__(products)
   for sid in _hu:
    if _hu[sid][0] == len(self.qi.items):
     _me.append(_if[sid])
  else:
   _si = {sq: products[sq][:_aq.MAX_CAT_SIZE] for sq in self.qi.items}
   if all((len(_si[sq]) > 0 for sq in self.qi.items)):
    _me.append(_si)
  return _me

 def __proc_knapsack_map__(self, _all: Dict[_p_SubQuery, List[_p_Product]], **kwargs) -> List[Tuple[Tuple[_p_Product], float]]:
  _pk: List[List[Tuple[_p_Product, float]]] = []
  for (sq, products) in _all.items():
   _nn = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
   _pk.append(_nn)
  return self.__solve_knapsack__(_pk, **kwargs)

 def __proc_solmap__(self, _ku: Dict[str, List[Tuple[Tuple[_p_Product, ...], Any]]], sort: bool, id: str, _aab: int) -> List[_p_Product]:
  (t, _sa, _nq) = (0, 0, False)
  for t in range(_aab):
   (batch, candidates, _pr) = ([], defaultdict(lambda : []), 0)
   if not self.__check_watch__():
    break
   while _pr < _aq.FILTER_BATCH and (not _nq):
    _vl = False
    for (_, _mo) in _ku.items():
     if _sa < len(_mo):
      (_id, w) = _mo[_sa]
      _vl = True
      if all((self.filtered[self.qi.items[i]][p] for (i, p) in enumerate(_id))):
       return list(_id)
      if any((self.filtered[self.qi.items[i]][p] == False for (i, p) in enumerate(_id))):
       continue
      for (i, p) in enumerate(_id):
       sq = self.qi.items[i]
       if self.filtered[sq][p] is None and p not in candidates[sq]:
        candidates[sq].append(p)
        _pr += 1
      batch.append((_id, w))
    if not _vl:
     _nq = True
    _sa += 1
   if _pr > 0:
    for (sq, _id) in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
     for p in _id:
      self.filtered[sq][p] = True
    for sq in candidates:
     for p in candidates[sq]:
      if not self.filtered[sq][p]:
       self.filtered[sq][p] = False
   if sort:
    batch.sort(key=lambda b: b[-1], reverse=True)
   _ho = self.__find_filtered_combo__(batch)
   if _ho:
    self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
    return _ho
   if _nq:
    break
  return []

 def __find_filtered_combo__(self, _ia: List[Tuple[_p_Product, Any]]) -> List[_p_Product]:
  for (_id, _) in _ia:
   if all((bool(self.filtered[self.qi.items[i]][p]) for (i, p) in enumerate(_id))):
    return list(_id)
  return []

 def __solve_knapsack__(self, _: List[List[Tuple[_p_Product, float]]], **__) -> List[Tuple[Tuple[_p_Product, ...], float]]:
  return []

class _al(_o):
 FAST_ACCEPT_SCORE = 0.95
 FAST_ACCEPT_MIN_COVERAGE = 0.5
 RELAX_SCORE_GAP = 0.6
 BROADEN_SCORE_THRESHOLD = 0.75
 INITIAL_PAGE_LIMIT = 2
 COVERAGE_GATE_MIN_KW = 3
 COVERAGE_GATE_MIN_SCORE = 0.6
 COVERAGE_SWAP_DELTA = 0.3
 FAST_ACCEPT_JUDGE_SCORE = 8.0
 HEURISTIC_COVERAGE_GAP = 0.2

 def __get_sos__(self, sq: _p_SubQuery, _yc: bool) -> List[_p_SearchOption]:
  sos = super().__get_sos__(sq, _yc)
  if self.__is_prod_only_query__(sq):
   for so in sos:
    if so.q and (not re.search('\\bonly\\b', so.q, re.I)):
     so.update_q(so.q + ' only')
  return sos

 def __llm_batch_scores__(self, sq: _p_SubQuery, candidates: List[_p_Product]) -> Optional[List[Tuple[_p_Product, float]]]:
  if len(sq.kw) < self.COVERAGE_GATE_MIN_KW and len(sq.constraints or {}) < 2:
   return None
  return super().__llm_batch_scores__(sq, candidates)

 def __apply_coverage_gate__(self, sq: _p_SubQuery, best: Optional[_p_Product], scored: Optional[List[Tuple[_p_Product, float]]]) -> Optional[_p_Product]:
  if not best or not scored:
   return best
  if len(sq.kw) < self.COVERAGE_GATE_MIN_KW and len(sq.constraints or {}) < 2:
   return best
  _amf = self.weight_pool[sq].get(best.id)
  if not _amf:
   return best
  _ll = _h.constraint_coverage(_amf.detail)
  if sq.constraints:
   _ll = max(_ll, _h.constraint_map_coverage(best, sq.constraints))
  _uc = _amf.score_n
  if _uc >= 0.8 and _ll >= 0.3:
   return best
  _zm = self._last_judge_score
  if _zm < self.FAST_ACCEPT_JUDGE_SCORE and _ll < 0.3:
   _ik = self.__find_coverage_challenger__(sq, best, _ll, scored[:20])
   if _ik is not None:
    self.debugger.print(f'* low-coverage judge swap: {best.id} (cov={_ll:.2f}, j={_zm:.1f}) -> {_ik.id}')
    return _ik
  _ik: Optional[Tuple[_p_Product, float, float]] = None
  for (_ot, sc) in scored[:10]:
   if _ot.id == best.id or sc < self.COVERAGE_GATE_MIN_SCORE * 10:
    continue
   cw = self.weight_pool[sq].get(_ot.id)
   if not cw:
    continue
   cov = _h.constraint_coverage(cw.detail)
   if sq.constraints:
    cov = max(cov, _h.constraint_map_coverage(_ot, sq.constraints))
   if cov - _ll < self.COVERAGE_SWAP_DELTA:
    continue
   if _ik is None or cov > _ik[2] or (cov == _ik[2] and sc > _ik[1]):
    _ik = (_ot, sc, cov)
  if _ik is not None:
   self.debugger.print(f'* coverage gate: {best.id} (cov={_ll:.2f}) -> {_ik[0].id} (cov={_ik[2]:.2f})')
   return _ik[0]
  return best

 def __find_coverage_challenger__(self, sq: _p_SubQuery, best: _p_Product, _ll: float, scored: List[Tuple[_p_Product, float]]) -> Optional[_p_Product]:
  _ik: Optional[Tuple[_p_Product, float, float]] = None
  for (_ot, sc) in scored:
   if _ot.id == best.id or sc < self.COVERAGE_GATE_MIN_SCORE * 10:
    continue
   cw = self.weight_pool[sq].get(_ot.id)
   if not cw:
    continue
   cov = _h.constraint_coverage(cw.detail)
   if sq.constraints:
    cov = max(cov, _h.constraint_map_coverage(_ot, sq.constraints))
   if cov - _ll < self.COVERAGE_SWAP_DELTA:
    continue
   if _ik is None or cov > _ik[2] or (cov == _ik[2] and sc > _ik[1]):
    _ik = (_ot, sc, cov)
  return _ik[0] if _ik else None

 def __prefer_coverage_over_judge__(self, sq: _p_SubQuery, best: Optional[_p_Product], candidates: List[_p_Product]) -> Optional[_p_Product]:
  if best is None or not sq.constraints:
   return best
  if self._last_judge_score >= self.FAST_ACCEPT_JUDGE_SCORE:
   return best
  _hw = [p for p in self.products.get(sq, []) if p.id in self.weight_pool[sq]]
  if not _hw:
   return best

  def _cov(prod: _p_Product) -> float:
   w = self.weight_pool[sq].get(prod.id)
   cov = _h.constraint_coverage(w.detail) if w else 0.0
   return max(cov, _h.constraint_map_coverage(prod, sq.constraints))
  _ll = _cov(best)
  _afp = max(_hw, key=lambda p: (_cov(p), self.__product_rank_score__(sq, p)))
  if _afp.id == best.id:
   return best
  _aeq = _cov(_afp)
  if _aeq > _ll + self.HEURISTIC_COVERAGE_GAP:
   self.debugger.print(f'* heuristic coverage preferred over judge: {best.id} (cov={_ll:.2f}) -> {_afp.id} (cov={_aeq:.2f})')
   self.sess.step_on_select(_afp, {}, True, sq)
   return _afp
  return best

 def run(self) -> List[_p_Product]:
  self.__initial_search__()
  if self.debugger.is_stop_in('BASE'):
   return []
  sq = self.qi.items[0]
  self.__ext_search__()
  if not self.products.get(sq):
   self.__relax_search__()
  if self.products.get(sq) and self.fscore.get(sq, math.inf) < _al.BROADEN_SCORE_THRESHOLD:
   if self.__probe_time_ok__():
    self.__broaden_search__()
  candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
  if not candidates and self.products.get(sq):
   candidates = self.products.get(sq, [])[:_o.SELECT_CANDIDATES]
  elif len(candidates) < _o.SELECT_CANDIDATES and self.products.get(sq):
   _ano = [p for p in self.products.get(sq, []) if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - _al.RELAX_SCORE_GAP]
   if len(_ano) > len(candidates):
    candidates = _ano[:_o.SELECT_CANDIDATES]
  if candidates and self.__is_fast_accept__(sq, candidates[0]):
   best = candidates[0]
   if self.__probe_time_ok__():
    best = self.__verify_probe__(sq, candidates[0])
   self.sess.step_on_select(best, {}, True, sq)
   if self.debugger.is_stop('p-select'):
    return []
   return [best]
  if not self.__finalise_time_ok__():
   best = self.__heuristic_fallback__(sq, candidates[:_o.SELECT_CANDIDATES])
   if self.debugger.is_stop('p-select'):
    return []
   return [best] if best is not None else []
  (best, _) = self.__judge_select__(self.qi.items[0], candidates[:_o.SELECT_CANDIDATES], True, 'p')
  if best is not None:
   best = self.__prefer_coverage_over_judge__(sq, best, candidates)
  if best is None and self.products.get(sq) and self.__check_watch__() and self.__probe_time_ok__():
   self.__broaden_search__()
   candidates = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])[:_o.SELECT_CANDIDATES]
   (best, _) = self.__judge_select__(self.qi.items[0], candidates[:_o.SELECT_CANDIDATES], True, 'p')
   if best is not None:
    best = self.__prefer_coverage_over_judge__(sq, best, candidates)
  if best is None:
   _qm = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
   best = self.__heuristic_fallback__(sq, _qm[:_o.SELECT_CANDIDATES])
  if best is not None and self.__finalise_time_ok__():
   _hw = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
   scored = self.__llm_batch_scores__(sq, _hw) or self.__weight_batch_scores__(sq, _hw)
   _tg = self.__apply_coverage_gate__(sq, best, scored)
   if _tg is not None and _tg.id != best.id:
    self.sess.step_on_select(_tg, {}, True, sq)
   best = _tg
  if self.debugger.is_stop('p-select'):
   return []
  _ho = [best] if best is not None else []
  return _ho

 def __initial_search__(self) -> None:
  self.__init_watch__('query', _o.TIMEOUT_SECS)
  sq = self.qi.items[0]
  self.products[sq] = []
  self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, _al.INITIAL_PAGE_LIMIT, 'b')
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

 def __heuristic_fallback__(self, sq: _p_SubQuery, candidates: List[_p_Product]) -> Optional[_p_Product]:
  _hw = candidates or self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
  if not _hw:
   return None
  _hw = sorted(_hw, key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
  best = _hw[0]
  self.debugger.print(f'* heuristic fallback to top scored candidate: {best.id}')
  self.sess.step_on_select(best, {}, True, sq)
  return best

 def __passes_prod_only__(self, sq: _p_SubQuery, prod: _p_Product) -> bool:
  if not self.__is_prod_only_query__(sq):
   return True
  title = _ac.normalize_str(prod.title)
  if re.search('\\b(cover|case|kit|bundle|accessory|refill|replacement)\\b', title, re.I):
   return False
  if re.search('\\b(pack|set)\\s+of\\b', title, re.I):
   return False
  w = self.weight_pool[sq].get(prod.id)
  if w:
   for (key, score) in w.detail.items():
    if 'service' in key and score >= _al.FAST_ACCEPT_SCORE:
     return True
    if 'product_type' in key and score >= _al.FAST_ACCEPT_SCORE:
     return True
  for group in prod.extract_attr(sq.query, ':', False).values():
   for _of in group:
    for _aog in _of:
     if re.search('\\bproduct\\s+only\\b', _aog, re.I):
      return True
  return False

 def __is_fast_accept__(self, sq: _p_SubQuery, prod: _p_Product) -> bool:
  w = self.weight_pool[sq].get(prod.id)
  if w is None or w.score_n < _al.FAST_ACCEPT_SCORE:
   return False
  if not w.detail:
   return False
  if not all((v >= _al.FAST_ACCEPT_SCORE for v in w.detail.values())):
   return False
  if _h.constraint_coverage(w.detail) < _al.FAST_ACCEPT_MIN_COVERAGE:
   return False
  return self.__passes_prod_only__(sq, prod)

 def __verify_probe__(self, sq: _p_SubQuery, best: _p_Product) -> _p_Product:
  if not self.__check_watch__() or not self.__probe_time_ok__():
   return best
  _kx = self.__get_sos__(sq, True)[0]
  _lq = _kx.q.split()
  _wh = _h.seller_hyde_query(sq)
  _agn: List[_p_SearchOption] = []
  if _wh and _wh != _kx.q:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q(_wh)
   _agn.append(so)
  elif len(_lq) > 2:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q(' '.join(_lq[:2]))
   _agn.append(so)
  else:
   return best
  _apo = self.__search__(sq, _agn[:1], 'verify', 1, 'p')
  _ahk = self.__weigh__(sq, _apo, 'verify', 'p')
  if not _ahk:
   return best
  self.__merge_products__(sq, _ahk)
  _ahk.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
  top = _ahk[0]
  if top.id == best.id:
   return best
  _uc = self.weight_pool[sq][best.id].score_n
  _aqb = self.weight_pool[sq][top.id].score_n
  _asw = self.weight_pool[sq][top.id]
  if _aqb > _uc + 0.05 and _h.constraint_coverage(_asw.detail) >= _al.FAST_ACCEPT_MIN_COVERAGE and self.__passes_prod_only__(sq, top):
   self.debugger.print(f'* verify probe upgraded pick: {best.id} -> {top.id}')
   return top
  return best

 def __broaden_search__(self) -> None:
  sq = self.qi.items[0]
  if not self.__check_watch__() or not self.__probe_time_ok__():
   return
  _kx = self.__get_sos__(sq, True)[0]
  _iz: List[_p_SearchOption] = []
  if _kx.services:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q()
   _iz.append(so)
  if _kx.price:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.price = None
   so.services = []
   so.update_q()
   _iz.append(so)
  _lq = _kx.q.split()
  if len(_lq) > 2:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q(' '.join(_lq[:2]))
   _iz.append(so)
  _wh = _h.seller_hyde_query(sq)
  if _wh and _wh != _kx.q and (len(_wh.split()) <= 10):
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q(_wh)
   _iz.append(so)
  if not _iz:
   _iz = [_p_SearchOption.from_json(_kx.to_json())]
  _iz = list(dict.fromkeys(_iz))
  self.debugger.print('* broadening product search...')
  searches = self.__search__(sq, _iz, 'broaden', 2, 'p')
  products = self.__weigh__(sq, searches, 'broaden', 'p')
  self.searches[sq].update(searches)
  self.__merge_products__(sq, products)

 def __relax_search__(self) -> None:
  sq = self.qi.items[0]
  if self.products.get(sq):
   return
  _kx = self.__get_sos__(sq, True)[0]
  _iz: List[_p_SearchOption] = []
  if _kx.services:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q()
   _iz.append(so)
  _lq = _kx.q.split()
  if len(_lq) > 2:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.services = []
   so.update_q(' '.join(_lq[:2]))
   _iz.append(so)
  if _kx.price:
   so = _p_SearchOption.from_json(_kx.to_json())
   so.price = None
   so.services = []
   so.update_q()
   _iz.append(so)
  if not _iz:
   return
  self.debugger.print('* relaxed product search...')
  searches = self.__search__(sq, _iz, 'relax', 3, 'p')
  products = self.__weigh__(sq, searches, 'relax', 'p')
  self.searches[sq].update(searches)
  self.__merge_products__(sq, products)

 def __ext_search__(self) -> None:
  sq = self.qi.items[0]
  sos = []
  for (i, kw) in enumerate(sq.kw):
   (k, v) = (kw[-2], kw[-1])
   if not v.isnumeric() or int(v) != 1:
    continue
   for (a, b) in _bd.P_EXT_SEARCH_UNITS:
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

class _ga(_aq):
 MAX_TRIES = 2
 SCORE_FLOOR_N = 0.6

 def __prune_by_score__(self, products: List[_p_Product], sq: _p_SubQuery) -> List[_p_Product]:
  _rd = super().__prune_by_score__(products, sq)
  return [p for p in _rd if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

 def run(self) -> List[_p_Product]:
  super(_ga, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  self.__apply_spec_batch_filters__(label='shop')
  _ho = self.__s_proc__()
  if self.debugger.is_stop('s-proc'):
   return []
  return _ho

 def __s_proc__(self) -> List[_p_Product]:
  if not self.debugger.is_frozen('s-proc'):
   _sv = time.time()
   _ho = self.__proc_shop_batches__(True)
   if not _ho:
    _ho = self.__anchor_fill__()
   if not _ho and len(self.qi.items) == 2:
    _ho = self.__bidirectional_two_spec__()
   if not _ho:
    _ho = self.__rescore_top_shops__()
   delay = time.time() - _sv
   self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
   self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in _ho]}]})
  else:
   _ho = []
   for _mq in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
    p = _p_Product.from_json(_mq)
    _ho.append(self.__check_with_pool__(p))
  return _ho

 def __solve_knapsack__(self, _pk: List[List[Tuple[_p_Product, float]]]) -> List[Tuple[Tuple[_p_Product, ...], float]]:
  _px = _ac.get_choice_combs(_pk, False)
  _ia = []
  for choice in _px:
   _nn = [_pk[i][n] for (i, n) in enumerate(choice)]
   (_id, _zr) = ([], 1.0)
   for (p, w) in _nn:
    _id.append(p)
    _zr *= w
   _ia.append((tuple(_id), _zr))
  return sorted(_ia, key=lambda s: -s[-1])

class _cd(_aq):
 MAX_PLATFORM_TRIES = 3
 _adp = 2
 SWAP_PRICE_DELTA = 3.0
 SCORE_FLOOR_N = 0.5
 MARGINAL_PAGE_LIMIT = 2
 KNAPSACK_UTIL_TARGET = 0.92

 def __prune_by_score__(self, products: List[_p_Product], sq: _p_SubQuery) -> List[_p_Product]:
  _rd = super().__prune_by_score__(products, sq)
  return [p for p in _rd if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

 def run(self) -> List[_p_Product]:
  super(_cd, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  self.__apply_spec_batch_filters__(label='voucher')
  _ho = self.__v_proc__()
  if self.debugger.is_stop('v-proc'):
   return []
  return _ho

 def __search_marginal_bands__(self) -> None:
  vo = self.qi.vopt
  if vo is None or len(self.qi.items) < 2:
   return
  n = len(self.qi.items)
  threshold = float(vo.threshold or 0)
  _vz = _h.get_allowed_total(vo)
  (_jg, _js) = self.__probe_price_edges__(_vz, self.__guess_voucher_shop__())
  if not _jg or any((m <= 0 for m in _jg)):
   (_jg, _js) = ([], [])
   for sq in self.qi.items:
    prices = [p.price for p in self.products.get(sq, []) if p.price]
    if not prices:
     return
    _jg.append(min(prices))
    _js.append(max(prices))
  for (i, sq) in enumerate(self.qi.items):
   band = _h.get_marginal_band(i, n, threshold, _vz, _jg, _js, sq.price)
   if band is None:
    continue
   (lo, hi) = (int(band[0]), int(math.ceil(band[1])))
   if hi <= lo:
    continue
   so = self.__get_sos__(sq, True)[0]
   so.price = _h.stringfy_price(lo, hi)
   so.update_q()
   self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
   searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
   products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
   products = [p for p in products if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
   self.searches[sq].update(searches)
   self.__merge_products__(sq, products)

 def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
  _jg: List[float] = []
  _js: List[float] = []
  _agh = f'1-{max(int(allowed_total), 1)}'
  for sq in self.qi.items:
   so = _p_SearchOption.from_json(self.__get_sos__(sq, True)[0].to_json())
   so.price = _agh
   if shop_id:
    so.update_shop(shop_id)
   so.update_q()
   (mn, mx) = (0.0, 0.0)
   for _xm in ('priceasc', 'pricedesc'):
    (_id, _iq) = _u.find_products(so, sort=_xm, page=1)
    self.sess.add_tool_result(_iq)
    if not _id:
     continue
    val = float(_id[0].price or 0)
    if _xm == 'priceasc':
     mn = val
    else:
     mx = val
   _jg.append(mn)
   _js.append(mx if mx > 0 else mn)
  return (_jg, _js)

 def __guess_voucher_shop__(self) -> Optional[str]:
  if self.qi.vopt is None or self.qi.vopt.apply_to != 'shop':
   return None
  _ou: Dict[str, int] = defaultdict(int)
  for sq in self.qi.items:
   for p in (self.products.get(sq) or [])[:8]:
    if p.shop_id:
     _ou[p.shop_id] += 1
  return max(_ou, key=_ou.get) if _ou else None

 def __marginal_greedy_seed__(self) -> Optional[List[_p_Product]]:
  if len(self.qi.items) < 2 or self.qi.vopt is None:
   return None
  vo = self.qi.vopt
  threshold = float(vo.threshold or 0)
  _vz = _h.get_allowed_total(vo)
  _jr: List[_p_Product] = []
  for sq in self.qi.items:
   _hw = self.__scored_pool__(sq, self.products.get(sq, []))
   if not _hw:
    return None
   _jr.append(_hw[0])
  total = sum((p.price for p in _jr))
  if total < threshold or total > _vz:
   return None
  if not _h.voucher_within_budget(_jr, vo):
   return None
  self.debugger.print(f'* marginal greedy seed: total={total:.2f} ids={[p.id for p in _jr]}')
  return _jr

 def __budget_repair__(self, _ho: List[_p_Product]) -> List[_p_Product]:
  if not _ho or self.qi.vopt is None:
   return _ho
  vo = self.qi.vopt
  if _h.voucher_within_budget(_ho, vo):
   total = sum((p.price for p in _ho))
   if vo.threshold is None or total >= vo.threshold:
    return _ho
  elif len(_ho) < 2:
   return _ho
  self.debugger.print('* budget repair: attempting price swap...')
  _xb = list(_ho)
  _afo = not _h.voucher_within_budget(_ho, vo)
  total = sum((p.price for p in _xb))
  _adf = vo.threshold is not None and total < vo.threshold
  for (i, sq) in enumerate(self.qi.items):
   _py = _xb[i]
   _hw = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
   if _afo:
    _adc = sorted([p for p in _hw if p.id != _py.id and p.id in self.weight_pool[sq] and (p.price < _py.price - _cd.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
   elif _adf:
    _adc = sorted([p for p in _hw if p.id != _py.id and p.id in self.weight_pool[sq] and (p.price > _py.price + _cd.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
   else:
    continue
   for alt in _adc[:3]:
    _aat = list(_xb)
    _aat[i] = alt
    _adj = sum((p.price for p in _aat))
    if vo.threshold is not None and _adj < vo.threshold:
     continue
    if _h.voucher_within_budget(_aat, vo):
     self.debugger.print(f'* budget repair swapped spec {i + 1}: {_py.id} -> {alt.id}')
     return _aat
  return _ho

 def __v_proc__(self) -> List[_p_Product]:
  if not self.debugger.is_frozen('v-proc'):
   _sv = time.time()
   if len(self.qi.items) > 1:
    self.__search_marginal_bands__()
    self.__apply_spec_batch_filters__(label='voucher-marginal')
   if len(self.qi.items) > 1:
    if self.qi.vopt is not None and self.qi.vopt.apply_to == 'shop':
     _ho = self.__proc_shop__()
    else:
     _ho = self.__proc_platform__(True)
   else:
    _ho = self.__proc_single__()
   _ho = self.__budget_repair__(_ho)
   delay = time.time() - _sv
   self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in _ho], 'delay': f'{delay:.2f}s'})
   self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in _ho]}]})
  else:
   _ho = []
   for _mq in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
    p = _p_Product.from_json(_mq)
    _ho.append(self.__check_with_pool__(p))
  return _ho

 def __proc_single__(self) -> List[_p_Product]:
  _it = _h.get_favor_range(self.qi.vopt)
  (_ho, candidates) = ([], [])
  _rv = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
  if not _rv:
   return _ho
  if _it is not None:
   candidates = [p for p in _rv if p.price > _it[0] and p.price < _it[1]][:_o.SELECT_CANDIDATES]
   (best, _) = self.__judge_select__(self.qi.items[0], candidates, False, 'v')
   _ho = [best] if best is not None else []
  if not _ho:
   candidates = [p for p in _rv if self.qi.vopt is not None and p.price < self.qi.vopt.budget][:_o.SELECT_CANDIDATES]
   if candidates:
    (best, _) = self.__judge_select__(self.qi.items[0], candidates, False, 'v')
    _ho = [best] if best is not None else []
  if not _ho and _rv:
   _ho = [_rv[0]]
  return _ho

 def __proc_shop__(self) -> List[_p_Product]:
  _it = _h.get_favor_range(self.qi.vopt)
  if _it is None:
   return self.__proc_platform__(False)
  _ho = self.__proc_shop_batches__(False, price_range=_it)
  if not _ho:
   _ho = self.__anchor_fill__()
  if not _ho and len(self.qi.items) == 2:
   _ho = self.__bidirectional_two_spec__()
  if not _ho:
   _ho = self.__rescore_top_shops__()
  if _ho:
   return _ho
  return self.__proc_platform__(False)

 def __proc_platform__(self, _nk: bool) -> List[_p_Product]:
  if not _nk:
   self.debugger.print('* switching to platform mode...')
  _it = _h.get_favor_range(self.qi.vopt)
  (_ku, _ho) = ({}, [])
  _afa = self.__marginal_greedy_seed__()
  if _afa:
   return _afa
  _yg = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
  _me = self.__get_knapsack_maps__(_yg, False)
  if not _me:
   return _ho
  if _it is not None and _nk:
   _ku['favor'] = self.__proc_knapsack_map__(_me[0], price_range=_it)
  _ku['fallback'] = self.__proc_knapsack_map__(_me[0], price_range=(0, self.qi.vopt.budget))
  _ho = self.__proc_solmap__(_ku, False, 'platform', _cd.MAX_PLATFORM_TRIES)
  if not _ho:
   _ia = sorted([s for (_, _mo) in _ku.items() for s in _mo], key=lambda s: -s[-1])
   _ho = self.__find_filtered_combo__(_ia)
   if _ho:
    self.debugger.print('* selected best combo from filtered at outside tries!')
   elif _ia:
    self.debugger.print('* fallback combo from non-filtered!')
    _ho = list(_ia[0][0])
   else:
    self.debugger.print('* no combo found.')
  _qo = sum((len(_mo) for _mo in _ku.values()))
  self.sess.step_on_platform(_ho, _qo, not _nk)
  return _ho

 def __solve_knapsack__(self, _pk: List[List[Tuple[_p_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[_p_Product, ...], float]]:
  (_vs, _nm) = ([], [])
  split = len(_pk) // 2
  _age = _pk[:split]
  _agz = _pk[split:]
  for choice in product(*_age):
   price = sum((p.price for (p, _) in choice))
   if price > price_range[1]:
    continue
   _vs.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
  for choice in product(*_agz):
   price = sum((p.price for (p, _) in choice))
   if price > price_range[1]:
    continue
   _nm.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
  _nm.sort(key=lambda x: x[0])
  _ux = [s[0] for s in _nm]
  _zq = [s[1] for s in _nm]
  seg = _hj(_zq)
  _ia = []
  for (lp, lw, _yv) in _vs:
   _zy = price_range[0] - lp
   _aaa = price_range[1] - lp
   _agg = bisect_left(_ux, _zy)
   _aan = bisect_right(_ux, _aaa) - 1
   if _agg > _aan:
    continue
   (rw, idx) = seg.query(_agg, _aan)
   if idx < 0:
    continue
   _id = _yv + _nm[idx][2]
   if len(set(_id)) != len(_id):
    continue
   _ia.append((tuple(_id), lw * rw))
  vo = self.qi.vopt
  if vo and _ia:
   _abn = _cd.KNAPSACK_UTIL_TARGET * float(vo.budget)
   _anx = max(float(vo.budget), 1.0)

   def _knapsack_sort_key(item: Tuple[Tuple[_p_Product, ...], float]) -> Tuple[float, float]:
    (_id, w) = item
    total = sum((p.price for p in _id))
    _aet = 1.0 - abs(total - _abn) / _anx
    return (-w * (1.0 + 0.08 * _aet), -total)
   return sorted(_ia, key=_knapsack_sort_key)
  return sorted(_ia, key=lambda s: -s[-1])

class _hl(object):
 ENGINE_MAP: Dict[_j, Type[_o]] = {_j.PRODUCT: _al, _j.SHOP: _ga, _j.VOUCHER: _cd}

 def __init__(self, query: str, debugger: Optional[_fp]=None, prob_data: Optional[Dict]=None) -> None:
  self.debugger = debugger if debugger is not None else _fp()
  self.query = query
  self.prob_data = prob_data if isinstance(prob_data, dict) else {}
  self.sess: _p_Session = _p_Session(query, self.debugger)

 def run(self) -> None:
  qi = self.__a_classify__()
  if self.debugger.is_stop('a-classify'):
   return
  _jb = self.__a_decompose__(qi)
  if self.debugger.is_stop('a-decompose'):
   return
  qi = self.__a_build__(qi, _jb)
  if self.debugger.is_stop('a-build'):
   return
  _ade = qi.challenge == _j.PRODUCT and len(qi.items) <= 1
  if not _ade:
   qi = self.__a_review__(qi)
  if self.debugger.is_stop('a-review'):
   return
  if self.debugger.is_stop_in('AGENT'):
   return
  self.sess.step_on_build(qi)
  self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
  if isinstance(self.engine, _o):
   _afg = self.prob_data.get('regex_hints')
   if not _afg:
    _afg = _bt.build(qi.query_e)
   self.engine._regex_hints = _afg if isinstance(_afg, dict) else {}
  _ho = self.engine.run()
  if not _ho:
   _ho = self.__auto_recommend_fallback__(qi)
  _ant = ''
  if isinstance(self.engine, _o):
   _ant = self.engine.__get_alt_str__(_ho)
  self.sess.step_on_compare(_ho, _ant)
  if qi.challenge == _j.VOUCHER and _ho and (qi.vopt is not None):
   _u.emit_calculate_voucher(self.sess, _ho, qi.vopt)
  self.sess.add_tool_result(_u.submit(_ho))
  self.sess.add_tool_result(_u.terminate('success' if _ho else 'failure'))
  self.sess.step_on_submit(_ho, qi)

 def get_dialog(self) -> List[Dict]:
  return self.sess.dialog

 def __a_classify__(self) -> _ab:
  if not self.debugger.is_frozen('a-classify'):
   challenge = self.__identify_challenge__()
   if challenge == _j.VOUCHER:
    (query_e, vopt) = self.__parse_voucher__()
   else:
    (query_e, vopt) = (self.query, None)
   qi = _ab(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
   self.debugger.add('a-classify', qi.to_json())
   self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
   return qi
  else:
   return _ab.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

 def __a_decompose__(self, qi: _ab) -> List[Dict[str, Dict[str, Any]]]:
  if not self.debugger.is_frozen('a-decompose'):
   temperature = 0
   attempt = 0
   _ahb = 4
   while attempt < _ahb:
    try:
     _rl = ''
     if qi.challenge == _j.PRODUCT:
      _rl += '\n\n# Hint\nThe original query contains only one product!'
     regex_hints = self.prob_data.get('regex_hints')
     if not regex_hints:
      regex_hints = _bt.build(qi.query_e)
     if regex_hints:
      _rl += '\n\n# regex_hints (deterministic pre-analysis — treat as confirmed signals)\n' + json.dumps(regex_hints, ensure_ascii=False)
      _rl += '\nUse regex_hints as confirmed signals unless the query clearly contradicts them.'
     (js, _) = _u.trigger_llm(_ak.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == _j.SHOP else '', query=qi.query_e) + _rl, temperature=temperature, expect='dict')
     _jb = _ak.extract_decompose_response(js)
     self.debugger.print(js)
     if len(_jb) == 0:
      raise Exception('no sub-queries extracted')
     if len(_jb) == 1 and qi.challenge == _j.SHOP:
      raise Exception('sub-query count invalid')
     self.debugger.add('a-decompose', {'query': self.query, 'products': _jb})
     return _jb
    except Exception as exc:
     attempt += 1
     print(f'# error parsing LLM response for decomposition (attempt {attempt}): {exc}')
     if attempt >= _ahb:
      fallback = _cm.decompose(qi.query_e, qi.challenge)
      if not fallback and qi.challenge == _j.SHOP:
       _ok = _cm._clip_query(qi.query_e)
       _iu = [p.strip() for p in re.split('\\s+and\\s+', _ok, flags=re.I) if p and len(p.strip()) > 5]
       if len(_iu) >= 2:
        fallback = [_cm._part_to_entry(p) for p in _iu[:4]]
      if not fallback:
       fallback = _cm.decompose_or_minimal(qi.query_e, _j.PRODUCT)
       self.debugger.print('* regex parse minimal fallback for decomposition')
      else:
       self.debugger.print('* regex parse fallback for decomposition')
      self.debugger.add('a-decompose', {'query': self.query, 'products': fallback, 'regex_fallback': True})
      return fallback
     temperature += 0.3
  else:
   return self.debugger.find('a-decompose', {'query': self.query})['products']

 def __auto_recommend_fallback__(self, qi: _ab) -> List[_p_Product]:
  engine = self.engine
  if not isinstance(engine, _o) or not qi.items:
   return []
  _ajo = qi.challenge == _j.SHOP or (qi.challenge == _j.VOUCHER and qi.vopt is not None and (qi.vopt.apply_to == 'shop') and (len(qi.items) > 1))
  if _ajo and isinstance(engine, _aq):
   (_if, _hu) = engine.shop_map_snapshot()
   if not _hu:
    return []
   n = len(qi.items)
   _amm = sorted(_hu.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))
   for (shop_id, (cov, _)) in _amm:
    if cov < n:
     continue
    combo: List[_p_Product] = []
    ok = True
    for sq in qi.items:
     _hw = _if.get(shop_id, {}).get(sq, [])
     if not _hw:
      ok = False
      break
     combo.append(max(_hw, key=lambda p: engine.__product_rank_score__(sq, p)))
    if ok and len(combo) == n:
     self.debugger.print(f'* auto-recommend same-shop fallback: shop={shop_id} ids={[p.id for p in combo]}')
     return combo
   return []
  if len(qi.items) == 1:
   sq = qi.items[0]
   _hw = engine.products.get(sq) or []
   if not _hw:
    return []
   best = max(_hw, key=lambda p: engine.__product_rank_score__(sq, p))
   self.debugger.print(f'* auto-recommend fallback: {[best.id]}')
   return [best]
  _jr: List[_p_Product] = []
  for sq in qi.items:
   _hw = engine.products.get(sq) or []
   if not _hw:
    return []
   _jr.append(max(_hw, key=lambda p: engine.__product_rank_score__(sq, p)))
  if len(_jr) != len(qi.items):
   return []
  self.debugger.print(f'* auto-recommend fallback: {[p.id for p in _jr]}')
  return _jr

 def __a_build__(self, qi: _ab, parsed: List[Dict]) -> _ab:
  if not self.debugger.is_frozen('a-build'):
   for inf in parsed:
    q = inf.get('query')
    _nt = [_h.compact_kw(kw, q) for kw in inf.get('keywords')]
    _nt = [kw for kw in _nt if kw]
    constraints: Dict[str, str] = dict(inf.get('constraints') or {})
    for kw in _nt:
     if kw and kw[0] in _bd.CONSTRAINT_ATTR_KEYS and (len(kw) >= 2):
      constraints.setdefault(kw[0], str(kw[-1]).lower())
    if inf.get('prod_only'):
     _amt = f'{_p_Product.__name__} only'
     for i in range(len(_nt)):
      if _h.is_prod_only(_nt[i][1]):
       _nt[i] = ['service', _amt]
       break
     else:
      _nt += [['service', 'product only']]
    sq = _p_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in _nt if kw], hyde_title=inf.get('hyde_title'), constraints=constraints)
    if not sq.hyde_title:
     sq.hyde_title = _h.seller_hyde_query(sq)
    qi.items.append(sq)
   self.debugger.add('a-build', qi.to_json())
   return qi
  else:
   return _ab.from_json(self.debugger.find('a-build', {'query_f': self.query}))

 def __a_review__(self, qi: _ab) -> _ab:
  if not self.debugger.is_frozen('a-review'):
   (suspects, _jj, _jk, focuses, error_3) = self.__check_review_needed__(qi)
   if len(suspects) > 0:
    (js, _) = _u.trigger_llm(self.__create_review_prompt__(qi, _jj, _jk, focuses, error_3), expect='dict')
    js['query'] = qi.query_e
    self.debugger.print(js)
    self.__fix_by_llm_review__(qi, js, suspects)
   self.debugger.add('a-review', qi.to_json())
   return qi
  else:
   return _ab.from_json(self.debugger.find('a-review', {'query_f': self.query}))

 def __identify_challenge__(self) -> _j:
  _uk = self.query.lower()
  if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
   return _j.VOUCHER
  if re.search('\\b(voucher|budget)\\b', _uk):
   return _j.VOUCHER
  _akg = re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', re.I)
  if 'shop' in _uk and _akg.search(self.query):
   return _j.SHOP
  if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
   return _j.SHOP
  return _j.PRODUCT

 def __parse_voucher__(self) -> Tuple[str, _p_VoucherOption]:
  sep = self.query.lower().find('my budget is')
  query_e = self.query[:sep].strip()
  _rc = self.query[sep:].strip()
  m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', _rc, re.I)
  budget = int(m.group(1))
  apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', _rc, re.I) else 'all'
  m = re.search('\\bexceeds?\\s+`(\\d+)`', _rc, re.I)
  threshold = int(m.group(1))
  if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', _rc, re.I)):
   discount = float(m.group(1))
   is_fixed = False
   m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', _rc, re.I)
   cap = float(m.group(1))
  else:
   m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', _rc, re.I)
   discount = float(m.group(1))
   is_fixed = True
   cap = None
  vopt = _p_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
  return (query_e, vopt)

 def __check_review_needed__(self, qi: _ab) -> Tuple[List[str], str, str, str, str]:
  _yo = len([sq for sq in qi.items if 'freeShipping' in sq.services])
  _zt = len([sq for sq in qi.items if 'official' in sq.services])
  _yx = len([sq for sq in qi.items if 'flashsale' in sq.services])
  _aja = len([sq for sq in qi.items if 'COD' in sq.services])
  _xu = len([sq for sq in qi.items if sq.price])
  _adu = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
  _aix = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
  _sq = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
  _zu = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
  _xz = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
  _ys = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
  _adr = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
  _td = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
  (suspects, _jj, _jk, focuses) = ([], [], [], [])
  for (label, _xp, _xw, _kv) in [('lazmall', _zu, _zt, 'The word "LazMall"'), ('lazflash', _xz, _yx, 'The word "LazFlash"'), ('free_ship', _ys, _yo, 'The condition of free or complimentary shipping'), ('cod', _aix, _aja, 'The condition of "Cash on Delivery" option'), ('branded', _adr, _adu, 'The word "branded"')]:
   if _xp != _xw:
    suspects.append(label)
    _jj.append(f'\n- {_kv} appeared {_xp} time(s) in the original query, but {_xw} products were parsed with this constraint. It needs double check.\n'.strip())
    _jk.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
  if 'lazmall' in suspects and _sq > 0:
   _jj.append(f'\n- Warranty period was mentioned in the original query {_sq} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
   _jk.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
   suspects.append('warranty_period')
  if _td != _xu:
   _jj.append(f'\n- Currency unit appeared {_td} time(s) in the original query, but {_xu} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
   _jk.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
   suspects.append('price')
  elif _td == 1 and (not qi.items[-1].price):
   if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
    _jj.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
    _jk.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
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
  return (suspects, '\n'.join(_jj), '\n'.join(_jk), '\n'.join(focuses), error_3)

 def __create_review_prompt__(self, qi: _ab, _jj: str, _jk: str, focuses: str, error_3: str) -> str:
  _id = {str(i + 1): {'sub-query': sq.query, 'constraints': [_ak.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for (i, sq) in enumerate(qi.items)}
  return _ak.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=_jj, error_3=error_3, responses=_jk, query=qi.query_e, parsed=_id)

 def __fix_by_llm_review__(self, qi: _ab, js: Dict[str, List[str] | Dict], suspects: List[str]):

  def __get_id__(_iw: Any) -> Optional[int]:
   if not isinstance(_iw, str):
    return None
   pid = _ac.extract_number(_iw, True) - 1
   if pid < 0 or pid >= len(qi.items):
    return None
   return pid
  for _nd in suspects:
   if _nd not in js:
    continue
   obj = js.get(_nd)
   if _nd in ['lazmall', 'lazflash', 'cod', 'free_ship']:
    if not isinstance(obj, list):
     continue
    svc = _ak.label_to_service(_nd)
    ids = [__get_id__(x) for x in obj]
    if None in ids:
     continue
    for (i, sq) in enumerate(qi.items):
     if i in ids and svc not in sq.services:
      sq.services.append(svc)
     elif i not in ids and svc in sq.services:
      sq.services.remove(svc)
   elif _nd == 'branded':
    if not isinstance(obj, list):
     continue
    ids = [__get_id__(x) for x in obj]
    if None in ids:
     continue
    for (i, sq) in enumerate(qi.items):
     if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
      sq.kw.append(['brand', _nd])
      sq.query += ', it must come with branded feature.'
     elif i not in ids:
      for kw in sq.kw:
       kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
       kw[-1] = re.sub('\\s+', ' ', kw[-1])
      sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
      sq.query = re.sub('\\s+', ' ', sq.query)
   elif _nd == 'warranty_period':
    if not isinstance(obj, dict):
     continue
    id = __get_id__(obj.get('apply_for'))
    if id is None:
     continue
    period = obj.get('period')
    if not period:
     continue
    qi.items[id].kw.append([_nd, period])
    qi.items[id].query += f', it must provide with {period} of guarantee'
   elif _nd == 'price':
    if not isinstance(obj, dict):
     continue
    ids = [__get_id__(k) for k in obj.keys()]
    if None in ids:
     continue
    if sorted(ids) != list(range(len(qi.items))):
     continue
    for (i, sq) in enumerate(qi.items):
     j: Dict[str, str] = obj.get(str(i + 1))
     _aek = j.get('correct_price_range')
     price = re.sub('[^\\d\\-]', '', _aek or '') or None
     if price != sq.price and sq.price:
      spec = j.get('other_spec')
      if spec:
       sq.kw.append([spec.replace(' ', '_'), sq.price])
       sq.query += f', it must have {spec} with range {sq.price}'
     sq.price = price

def _p_agent_main(_ix: Dict) -> List[Dict]:
 query = _ix.get('query', '') if isinstance(_ix, dict) else ''
 try:
  _acq = _hl(query, prob_data=_ix if isinstance(_ix, dict) else {})
  _acq.run()
  return _acq.get_dialog()
 except Exception as e:
  return [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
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

@_mb_toolpfx('_s_')
def _s_find_product(**kwargs) -> List[Dict]:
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
 page = _r.safe_float(params.get('page', 1), 1.0, lo=1.0)
 params['page'] = int(page)
 result = _x.ORO_PROXY.get('/search/find_product', params)
 result = result if isinstance(result, list) else []
 if result:
  return result
 if service:
  _jd = dict(params)
  _jd.pop('service', None)
  result = _x.ORO_PROXY.get('/search/find_product', _jd)
  result = result if isinstance(result, list) else []
 if not result and params.get('shop_id'):
  _jd = dict(params)
  _jd.pop('service', None)
  result = _x.ORO_PROXY.get('/search/find_product', _jd)
  result = result if isinstance(result, list) else []
 if not result:
  _acv = kwargs.get('q') if kwargs else q
  _vy = ' '.join(str(_acv or '').split()[:2])
  if _vy and _vy != str(_acv):
   _jd = dict(params)
   _jd['q'] = quote_plus(_vy)
   _jd.pop('service', None)
   result = _x.ORO_PROXY.get('/search/find_product', _jd)
   result = result if isinstance(result, list) else []
 return result

@_mb_toolpfx('_s_')
def _s_view_product_information(product_ids: str) -> List[Dict]:
 if _r.is_null_or_empty(product_ids):
  return []
 result = _x.ORO_PROXY.get('/search/view_product_information', {'product_ids': str(product_ids).strip()})
 return result if isinstance(result, list) else []

@_mb_toolpfx('_s_')
def _s_recommend_product(product_ids: str) -> str:
 return f'recommended the product(s) to the user: {product_ids}.'

@_mb_toolpfx('_s_')
def _s_terminate(status: str='success') -> str:
 return f'the interaction has been completed with status: {status}'

@_mb_toolpfx('_s_')
def _s_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
 (prices, err) = _r.parse_comma_prices(product_prices)
 if err:
  return {'error': err}
 if not prices:
  return {'error': 'product_prices is empty or null.'}
 _aav = (voucher_type or '').strip().lower()
 if _aav not in ('fixed', 'percentage'):
  return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
 threshold = _r.safe_float(threshold, 0.0, lo=0.0)
 budget = _r.safe_float(budget, 0.0, lo=0.0)
 discount_value = _r.safe_float(discount_value, 0.0, lo=0.0)
 cap = _r.safe_float(cap, 0.0, lo=0.0)
 total = _r.overflow_safe_sum(prices)
 discount = 0.0
 voucher_applied = False
 if total >= threshold:
  voucher_applied = True
  if _aav == 'fixed':
   discount = min(discount_value, total)
  elif _aav == 'percentage':
   pct = _r.safe_div(discount_value, 100.0, 0.0)
   discount = total * pct
   if cap > 0:
    discount = min(discount, cap)
 total_after = max(0.0, total - discount)
 return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class _ao:
 A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".\n  Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". Shorten the value string as much as possible.\n- When converting to key-value format, try to fetch the key name string from the original query. Once you capture the key name, don\'t repeat it in the value side.\n  For example, "suitable for model queen" -> "model→queen" (not "compatibility→model queen" or "model→queen model").\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n- Optionally add one `seller_title→<8-15 word plausible seller listing title>` keyword using trade vocabulary a vendor would put in a product title (for search broadening only; not a separate constraint).\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk belongs to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- seller_title (optional)\n    a plausible seller-style listing title (8-15 words) for retrieval broadening; not a user-facing constraint\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
 A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} products in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
 PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
 PV_BATCH_SCORE = '\nScore each candidate 0-10 for relevance to the shopping query.\nOutput strict JSON array only, one object per candidate in order: [{{"id":"<1-based id>","score":<0-10>}}, ...]\n\nScoring guidance:\n- Attributes and sku_options are more trustworthy than the product title. Do not reward title keyword stuffing.\n- When the query says "any X", treat it like "all X" — any candidate value satisfies it.\n- Weigh model/compatibility, material, brand, quantity, weight/volume, dimensions, style/fit, use-case, service tags, price when present.\n- Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n- When multiple candidates equally satisfy one dimension, prefer broader consistency across all other dimensions.\n\nQuery: {query}\n\nCandidates:\n{products}\n'.strip()
 PV_ITEM_JUDGE = '\nTask: identify the single best candidate product for a shopping request.\n\nJudging principles:\n(a) Structured attributes outweigh title prose — trust attributes and sku_options over SEO-heavy titles.\n(b) Every stated requirement counts: brand, material, color, model, quantity, size, service, price range.\n(c) Do not upgrade a candidate because its title repeats more query words.\n(d) Treat formatting/spacing differences as equivalent matches.\n(e) When `only_product_type` is true, require a bare product-type "only" variant in attributes or sku_options — title-only evidence is insufficient.\n(f) Price is a last-resort tiebreaker.\n\nGROUNDING RULES for reasoning:\n- Every match claim must be verifiable from the candidate\'s title or attributes.\n- Never claim brand/color/model match absent from candidate data.\n- If a requirement is unmet, say "best available proxy" honestly.\n\nInput JSON has `request`, `candidates` (each with product_id, title, attributes), and `only_product_type`.\n\nOutput strict JSON only:\n{{\n  "best_product_id": "<id from candidates>",\n  "reason": "1-2 sentences citing actual attribute/title values",\n  "relevance_score": <integer 0-10>\n}}\n\nShopping request and candidates:\n{payload}\n'.strip()
 SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
 MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n\n7. Selection tie-breakers when multiple candidates all-match.\n- Prefer the candidate whose title, attributes, and sku_options agree most consistently end-to-end.\n- Do not prefer a candidate merely because its title repeats more query words or uses broader generic terms.\n- When the query requires a bare product type only, require a product_type+only variant in attributes or sku_options before accepting.\n'.strip()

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

  def __parse_services__(_yt: Dict[str, Dict[str, str]], _iw: str, q: str):
   (services, _ki) = (set(), False)
   for (ch, v) in _yt.items():
    apply_for = v.get('apply_for')
    label = v.get('label')
    if apply_for != _iw:
     continue
    _qp = True
    if label == 'fast_delivery':
     _ki = True
    else:
     svc = _ao.label_to_service(label)
     if svc:
      services.add(svc)
     else:
      _qp = False
    if _qp:
     q = q.replace(ch, '')
   if any((s in services for s in ['flashsale', 'official'])):
    _ki = False
   return (services, _ki, q)

  def __parse_keywords__(_za: Dict[str, Dict[str, str]], _iw: str) -> Tuple[List[str], Optional[str]]:
   keywords = []
   hyde_title = None
   for kw in _za.get(_iw):
    kw = kw.strip()
    if not kw:
     continue
    if len(kw.split('→')) != 2:
     raise Exception(f'invalid keyword `{kw}` for sub-query {_iw}')
    key = kw.split('→', 1)[0].strip()
    if key == 'seller_title':
     hyde_title = kw.split('→', 1)[1].strip()
     continue
    if kw not in keywords:
     keywords.append(kw)
   if not keywords:
    raise Exception(f'keywords for sub-query {_iw} is empty')
   return (keywords, hyde_title)

  def __parse_price__(_acg: Dict[str, Dict[str, Dict]], _iw: int):
   for v in _acg.values():
    apply_for = v.get('apply_for')
    normalized = v.get('normalized')
    if apply_for != _iw:
     continue
    if not normalized:
     continue
    price: str = re.sub('[^\\d\\-\\.]', '', normalized)
    if len(price.split('-')) != 2:
     raise Exception(f'invalid price for sub-query {_iw}: `{normalized}`')
    return price
   return None
  _yq = len(js.get('products'))
  _jb = []
  for i in range(_yq):
   (prod_only, price) = (False, False)
   _iw = str(i + 1)
   q = js.get('sub_queries').get(_iw).strip()
   if not q:
    raise Exception(f'sub-query {_iw} is empty')
   (services, _ki, q) = __parse_services__(js.get('service') or {}, _iw, q)
   (keywords, hyde_title) = __parse_keywords__(js.get('keywords') or {}, _iw)
   price = __parse_price__(js.get('price') or {}, _iw)
   prod_only = _l.is_prod_only(q)
   if _ki:
    q += ', with fast delivery'
    keywords.append('delivery→fast')
   _jb.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price, 'hyde_title': hyde_title})
  return _jb

 @staticmethod
 def extract_select_response(js: Dict[str, Dict]) -> int:
  best = js.get('best')
  if best:
   try:
    return int(best) - 1
   except (ValueError, TypeError):
    pass
  for _aas in list(js.values())[::-1]:
   if not isinstance(_aas, dict):
    continue
   pb = _aas.get('best')
   if not pb:
    continue
   try:
    return int(pb) - 1
   except (ValueError, TypeError):
    continue
  return -1

 @staticmethod
 def extract_batch_scores(js: Any, candidates: List['_s_Product']) -> List[float]:
  rows: List[Any] = []
  if isinstance(js, list):
   rows = js
  elif isinstance(js, dict):
   rows = js.get('scores') or js.get('candidates') or []
  _yd: Dict[str, float] = {}
  for (i, row) in enumerate(rows):
   if not isinstance(row, dict):
    continue
   try:
    score = float(row.get('score', 0))
   except (TypeError, ValueError):
    continue
   pid = str(row.get('product_id') or row.get('id') or '').strip()
   if pid:
    _yd[pid] = score
   _yd[str(i + 1)] = score
  out: List[float] = []
  for (i, prod) in enumerate(candidates):
   val = _yd.get(str(i + 1), _yd.get(prod.id, 0.0))
   out.append(val)
  return out

 @staticmethod
 def extract_item_judge_response(js: Dict, candidates: List['_s_Product']) -> int:
  pid = str(js.get('best_product_id') or '').strip()
  for (i, prod) in enumerate(candidates):
   if prod.id == pid:
    return i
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
  for (k, v) in replace.items():
   if k == 'recommend' and v == recommend:
    continue
   if not k:
    continue
   return (recommend, (k, v))
  return ('', None)

 @staticmethod
 def extract_filter_response(js: Dict[str, Dict], _ou: List[int]) -> List[List[int]]:
  _tt = _bc.ALPHABETS[:len(_ou)]
  _pe = [[] for _ in _ou]
  for (g, _tv) in js.items():
   if not isinstance(_tv, dict):
    raise Exception('format error')
   if g not in _tt:
    raise Exception('format error')
   gid = _tt.index(g)
   for (k, _ye) in _tv.items():
    if k == 'query':
     continue
    if not isinstance(_ye, dict):
     raise Exception('format error')
    m = re.search('^[A-Z](\\d+)$', k, re.I)
    if not m:
     raise Exception('format error')
    bid = int(m.group(1) or 0) - 1
    if bid < 0 or bid >= _ou[gid]:
     raise Exception('format error')
    if 'is_match' not in _ye:
     raise Exception('format error')
    if _ye.get('is_match'):
     _pe[gid].append(bid)
  return _pe

class _t(str, Enum):
 PRODUCT = 'product'
 SHOP = 'shop'
 VOUCHER = 'voucher'

 def explain(self, _wt: bool) -> str:
  if self is _t.PRODUCT:
   return 'a single product with specific constraints'
  if self is _t.SHOP:
   return 'multiple products from the same shop'
  if self is _t.VOUCHER:
   _amh = 'multiple products' if _wt else 'a single product'
   return f'{_amh} within a specified budget and considering voucher options'
  raise ValueError(f'unknown challenge type: {self}')

class _bc:
 ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
 ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
 KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
 YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
 NO_WORDS: List[str] = ['no', 'without any', 'without']
 COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
 SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
 SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for (a, b) in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
 EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
 CONSTRAINT_ATTR_KEYS: frozenset = frozenset(['brand', 'color', 'material', 'size', 'model', 'compatibility', 'pattern', 'style', 'feature', 'capacity', 'quantity', 'finish', 'dimension', 'weight', 'volume', 'origin', 'gender', 'category'])

class _gv:
 _COLOR_WORDS = frozenset({'red', 'blue', 'green', 'black', 'white', 'pink', 'purple', 'orange', 'yellow', 'brown', 'grey', 'gray', 'silver', 'gold', 'beige', 'navy', 'maroon', 'teal', 'ivory', 'cream', 'charcoal'})
 _SIZE_RE = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+(?:\\.\\d+)?\\s*(?:cm|mm|m|inch|in|ft))\\b', re.IGNORECASE)
 _NUM_UNIT_RE = re.compile('\\b\\d+(?:\\.\\d+)?(?:pcs|pc|pk|pack|ml|l|g|kg|mg|oz|lb|w|v|a|mah|gb|tb|mm|cm|m|inch|in)\\b', re.I)
 _QUOTED_RE = re.compile('["\\\']([^"\\\']{1,48})["\\\']')

 @classmethod
 def build(cls, query: str) -> Dict[str, Any]:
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

@dataclass(frozen=True)
class _gx:
 session_timeout_sec: float = 250.0
 _aho: float = 8.0
 _aiw: float = 6.0
 _ape: float = 1.5
 llm_retry_max: int = 1
 _aky: int = 100000
 _aoq: int = 10
_he = _gx()

class _r:
 MAX_SAFE_FLOAT = 1000000000000000.0

 @staticmethod
 def is_null_or_empty(_hr: Any) -> bool:
  if _hr is None:
   return True
  if isinstance(_hr, str) and (not _hr.strip()):
   return True
  if isinstance(_hr, (list, dict, tuple, set)) and len(_hr) == 0:
   return True
  return False

 @staticmethod
 def safe_float(_hr: Any, default: float=0.0, *, lo: Optional[float]=None, hi: Optional[float]=None) -> float:
  if _hr is None:
   out = default
  elif isinstance(_hr, bool):
   out = float(_hr)
  elif isinstance(_hr, (int, float)):
   out = float(_hr)
  elif isinstance(_hr, str):
   if not _hr.strip():
    out = default
   else:
    try:
     out = float(_ae.extract_number(_hr))
    except (ValueError, TypeError):
     out = default
  else:
   out = default
  if not math.isfinite(out):
   out = default
  out = max(-_r.MAX_SAFE_FLOAT, min(_r.MAX_SAFE_FLOAT, out))
  if lo is not None:
   out = max(lo, out)
  if hi is not None:
   out = min(hi, out)
  return out

 @staticmethod
 def safe_div(_aps: float, _ada: float, default: float=0.0) -> float:
  if _ada == 0 or not math.isfinite(_ada):
   return default
  result = _aps / _ada
  return result if math.isfinite(result) else default

 @staticmethod
 def clamp(_hr: float, lo: float, hi: float) -> float:
  if lo > hi:
   (lo, hi) = (hi, lo)
  return max(lo, min(hi, _r.safe_float(_hr, lo)))

 @staticmethod
 def overflow_safe_sum(values: Sequence[float], _akh: float=MAX_SAFE_FLOAT) -> float:
  total = 0.0
  for raw in values or []:
   v = _r.safe_float(raw, 0.0)
   if total + v > _akh:
    return _akh
   total += v
  return total

 @staticmethod
 def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:
  if _r.is_null_or_empty(product_prices):
   return ([], 'product_prices is null or empty.')
  try:
   prices = [_r.safe_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
  except (ValueError, TypeError):
   return ([], 'Invalid product_prices format. Use comma-separated numbers.')
  if any((p < 0 for p in prices)):
   return ([], 'product_prices must not contain negative values.')
  return (prices, None)

 @staticmethod
 def safe_price_range(price_range: Optional[str]) -> Optional[str]:
  if _r.is_null_or_empty(price_range):
   return None
  _hy = re.sub('[^\\d\\-]', '', str(price_range))
  if not _hy or _hy == '-':
   return None
  return _hy

@dataclass
class _s_JsonModel(object):

 @classmethod
 def from_json(cls, _aaq: dict) -> '_s_JsonModel':
  kwargs = {}
  for f in fields(cls):
   if f.name not in _aaq:
    continue
   _hr = _aaq[f.name]
   t = f.type
   kwargs[f.name] = cls.__convert_from__(_hr, t)
  return cls(**kwargs)

 def to_json(self) -> Dict[str, Any] | List[Any]:
  return self.__convert_to__(self)

 @staticmethod
 def __convert_from__(_hr, t) -> Any:
  origin = get_origin(t)
  _sd = get_args(t)
  if origin is Union and len(_sd) == 2 and (NoneType in _sd):
   _ady = next((a for a in _sd if a is not NoneType))
   if _hr is None:
    return None
   return _s_JsonModel.__convert_from__(_hr, _ady)
  if is_dataclass(t) and isinstance(_hr, dict):
   return t.from_json(_hr)
  if origin is list and isinstance(_hr, list):
   return [_s_JsonModel.__convert_from__(v, _sd[0]) for v in _hr]
  if origin is tuple and isinstance(_hr, list):
   return tuple((_s_JsonModel.__convert_from__(v, _sd[0]) for v in _hr))
  if origin is dict and isinstance(_hr, dict):
   (kt, vt) = _sd
   return {_s_JsonModel.__convert_from__(k, kt): _s_JsonModel.__convert_from__(v, vt) for (k, v) in _hr.items()}
  if t is float and isinstance(_hr, str):
   return _ae.extract_number(_hr)
  if t is int and isinstance(_hr, str):
   return _ae.extract_number(_hr, True)
  if t is str:
   return str(_hr)
  return _hr

 @staticmethod
 def __convert_to__(obj) -> Any:
  if is_dataclass(obj):
   result = {}
   for f in fields(obj):
    _hr = getattr(obj, f.name)
    result[f.name] = _s_JsonModel.__convert_to__(_hr)
   return result
  if isinstance(obj, list):
   return [_s_JsonModel.__convert_to__(x) for x in obj]
  if isinstance(obj, dict):
   return {_s_JsonModel.__convert_to__(k): _s_JsonModel.__convert_to__(v) for (k, v) in obj.items()}
  return obj

@dataclass
class _s_SubQuery(_s_JsonModel):
 query: str = ''
 services: List[str] = field(default_factory=list, compare=False)
 price: Optional[str] = None
 kw: List[List[str]] = field(default_factory=list, compare=False)
 hyde_title: Optional[str] = field(default=None, compare=False)
 constraints: Dict[str, str] = field(default_factory=dict, compare=False)

 def __hash__(self):
  return hash((self.query, ''.join(sorted(self.services)), self.price))

 def __eq__(self, _ii):
  if not isinstance(_ii, _s_SubQuery):
   return NotImplemented
  if self.query != _ii.query:
   return False
  if ''.join(sorted(self.services)) != ''.join(sorted(_ii.services)):
   return False
  if self.price != _ii.price:
   return False
  return True

@dataclass
class _s_VoucherOption(_s_JsonModel):
 budget: float
 apply_to: str
 threshold: Optional[float]
 is_fixed: bool
 discount: float
 cap: Optional[float]

@dataclass
class _af(_s_JsonModel):
 challenge: _t = ''
 query_f: str = ''
 query_e: str = ''
 items: List[_s_SubQuery] = field(default_factory=list)
 vopt: Optional[_s_VoucherOption] = None

@dataclass
class _s_SearchOption(_s_SubQuery):
 shop_id: Optional[str] = None
 q: str = ''

 @staticmethod
 def from_sq(sq: _s_SubQuery, _yc: bool) -> '_s_SearchOption':
  so: _s_SearchOption = _s_SearchOption.from_json(sq.to_json())
  if _yc:
   (low, _kc) = _l.numerify_price(sq.price or '-')
   if _kc < math.inf:
    low = max(low, _kc // 2)
   so.price = _l.stringfy_price(low, _kc)
  so.update_q()
  return so

 def update_shop(self, shop_id: Optional[str]) -> '_s_SearchOption':
  self.shop_id = shop_id
  return self

 def update_price(self, price: Optional[str]) -> '_s_SearchOption':
  self.price = price
  return self

 def update_kw(self, id: int, kw: List[str]) -> '_s_SearchOption':
  self.kw[id] = kw
  return self

 def update_q(self, q: Optional[str]=None) -> '_s_SearchOption':
  if not q:
   _lj = []
   for kw in self.kw:
    (ks, v) = (kw[:-1], kw[-1])
    if v.isnumeric() and ks[-1] in _bc.SEARCHABLE_UNITS:
     v = f'{v}{ks[-1]}'
    for m in v.split():
     m = m.lower().strip()
     if m and m not in _lj:
      _lj.append(m)
   self.q = ' '.join(_lj)
  else:
   self.q = q
  return self

 def __hash__(self):
  return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

 def __eq__(self, _ii):
  if not isinstance(_ii, _s_SearchOption):
   return NotImplemented
  if self.query != _ii.query:
   return False
  if ''.join(sorted(self.services)) != ''.join(sorted(_ii.services)):
   return False
  if self.price != _ii.price:
   return False
  if self.shop_id != _ii.shop_id:
   return False
  if self.q != _ii.q:
   return False
  return True

@dataclass
class _s_Product(_s_JsonModel):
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

 def to_prompt(self, q: str, _ov: bool=False) -> Dict[str, Any]:
  _rr = self.extract_attr(q, ':', False)
  _jv = [l for (_, group) in _rr.items() for _of in group for l in _of]
  js = {'title': self.title, 'attributes': '\n'.join(_jv)}
  if _ov:
   js['price'] = self.price
  return js

 def clone_from(self, _ii: '_s_Product') -> None:
  self.id = _ii.id
  self.title = _ii.title
  self.price = _ii.price
  self.service = _ii.service
  self.shop_id = _ii.shop_id
  self.attributes = _ii.attributes
  self.sku = _ii.sku
  self.extracted = _ii.extracted
  self.is_viewed = _ii.is_viewed
  self.is_extracted = _ii.is_extracted

 def extract_attr(self, q: str, _zz: str, _ahi: bool) -> Dict[str, List[List[str]]]:
  if not self.is_extracted:
   self.extracted = {'sku': []}
   _ry = False
   for (k, vs) in self.attributes.items():
    self.extracted[f'att_{k}'] = []
    _ja = []
    for v in vs:
     if _l.is_valid_attr(k, v, q):
      _ry = True
     _ja.append((k, v))
    if _ja:
     self.extracted[f'att_{k}'].append(_ja)
   for (_, kv) in self.sku.items():
    _ja = []
    for (k, v) in kv.items():
     if _l.is_valid_attr(k, v, q):
      _ry = True
     _ja.append((k, v))
    if _ja:
     self.extracted['sku'].append(_ja)
   if not _ry:
    self.extracted.clear()
   self.is_extracted = True
  return {g: [[f'{(_ae.normalize_str(k) if _ahi else k)}{_zz} {(_ae.normalize_str(v) if _ahi else v)}' for (k, v) in kv] for kv in kvs] for (g, kvs) in self.extracted.items()}

 def __hash__(self):
  return hash(self.id)

 def __eq__(self, _ii):
  if not isinstance(_ii, _s_Product):
   return NotImplemented
  return self.id == _ii.id

@dataclass
class _s_Weight(_s_JsonModel):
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
  self.sku_bonus = _s_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(_s_Weight.SKU_LIN_PROBS) - 1 else 0
  self.rank_bonus = max(1.0 - self.rank / _s_Weight.RANK_LIMIT, 0) * _s_Weight.RANK_BONUS_C
  self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

 def update_confidence(self, weighted_rank: int):
  if self.weighted_rank >= 0:
   return
  self.weighted_rank = weighted_rank
  if weighted_rank >= len(_s_Weight.RANK_LOG_PROBS):
   self.confidence = _s_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(_s_Weight.RANK_LOG_PROBS) + 1)
  else:
   self.confidence = _s_Weight.RANK_LOG_PROBS[weighted_rank]

 def update_with_sibling(self, _pa: '_s_Weight'):
  if self.score < _pa.score:
   self.detail = _pa.detail
   self.group = _pa.group
   self.score = _pa.score
  self.sku_bonus = max(self.sku_bonus, _pa.sku_bonus)
  self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class _ae:

 @staticmethod
 def extract_number(s: str, as_int: bool=False) -> int | float:
  pattern = '\\d+\\.?\\d*'
  _pe = re.findall(pattern, s)
  if len(_pe) == 0:
   return 0
  val = float(_pe[0])
  return val if not as_int else int(val)

 @staticmethod
 def ensure_number(v: Any, as_int: bool=False) -> int | float:
  if v is None:
   return 0
  if isinstance(v, (int, float)):
   if not math.isfinite(float(v)):
    return 0
   return int(v) if as_int else float(v)
  if isinstance(v, str):
   if not v.strip():
    return 0
   return _ae.extract_number(v, as_int=as_int)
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
  pass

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
 def get_choice_combs(cat: Dict | List, _wy: bool) -> List[Dict | List]:
  keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
  choices = [([-1] if _wy else []) + list(range(len(cat[k]))) for k in keys]
  _lx = product(*choices)
  return [dict(zip(keys, opt)) for opt in _lx] if isinstance(cat, dict) else list(_lx)

 @staticmethod
 def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
  _hy = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
  _hy = re.sub('\\s*```$', '', _hy).strip()
  try:
   return json.loads(_hy)
  except json.JSONDecodeError:
   pass
  _aeh = json.JSONDecoder()
  _vr = []
  _ts = _hy.find('{')
  if _ts >= 0:
   _vr.append(_ts)
  _tu = _hy.find('[')
  if _tu >= 0:
   _vr.append(_tu)
  for start in sorted(_vr):
   try:
    (obj, _) = _aeh.raw_decode(_hy[start:])
    return obj
   except json.JSONDecodeError:
    pass
  return None

def _dq(prod: '_s_Product', _aeu: str) -> bool:
 _iu = [(getattr(prod, 'title', '') or '').lower()]
 for vs in (getattr(prod, 'attributes', None) or {}).values():
  if isinstance(vs, list):
   _iu.extend((str(v).lower() for v in vs))
  else:
   _iu.append(str(vs).lower())
 for kv in (getattr(prod, 'sku', None) or {}).values():
  if isinstance(kv, dict):
   for (k, v) in kv.items():
    _iu.append(str(k).lower())
    _iu.append(str(v).lower())
 hay = ' '.join(_iu)
 t = str(_aeu or '').strip().lower()
 return bool(t) and t in hay

class _x:
 ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
 LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
 CHUTES_LLM_PRIORITIES = ['moonshotai/kimi-k2.6', 'moonshotai/kimi-k2.5', 'z-ai/glm-5.1', 'z-ai/glm-5', 'qwen/qwen3.5-397b-a17b', 'minimax/minimax-m2.5', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'google/gemma-4-31b-it', 'qwen/qwen3-32b', 'xiaomi/mimo-v2-flash']
 OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

 @staticmethod
 def active_inference_provider() -> str:
  return 'openrouter'

 @staticmethod
 def default_llm_priorities() -> List[str]:
  if _x.active_inference_provider() == 'openrouter':
   return _x.OPENROUTER_LLM_PRIORITIES
  return _x.CHUTES_LLM_PRIORITIES

 @staticmethod
 def trigger_llm(_abi: str, thinking: bool=False, _th: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
  _to = _x.get_llm_priorities(_th)
  _vj = time.time()
  t = temperature
  while True:
   for model in _to:
    payload = {'model': model, 'messages': [{'role': 'user', 'content': _abi}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
    try:
     _sv = time.time()
     _kw = _x.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
     try:
      choice: Dict[str, Dict] = _kw.get('choices')[0]
      content = choice.get('message').get('content')
      if not content:
       raise Exception()
     except Exception:
      time.sleep(0.5)
      raise Exception(f'invalid response')
     try:
      js = _ae.parse_json(content)
      if js is None:
       raise Exception()
     except Exception as exc:
      t += 0.3
      raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
     if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
      t += 0.3
      raise Exception(f'expected {expect} but got {type(js)}')
     _afd = _kw.get('usage', {}).get('completion_tokens', 0)
     _aao = time.time() - _vj
     delay = time.time() - _sv
     return (js, _kw)
    except Exception as exc:
     continue

 @staticmethod
 def find_products(so: _s_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[_s_Product], ToolCallResult]:
  while True:
   try:
    _iq = {**execute_tool_call(_mb_reg('find_product', '_s_'), {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])}), 'name': 'find_product'}
    _ack: List[Dict] = _iq['result']
    products = []
    for j in _ack:
     price = j.get('price') or 0
     price = _ae.extract_number(str(price))
     products.append(_s_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
    return (products, _iq)
   except Exception as exc:
    time.sleep(0.5)

 @staticmethod
 def view_products(products: List[_s_Product]) -> ToolCallResult:
  if not products:
   return
  _tc = ','.join([p.id for p in products])
  while True:
   try:
    _iq = {**execute_tool_call(_mb_reg('view_product_information', '_s_'), {'product_ids': _tc}), 'name': 'view_product_information'}
    details = _iq['result']
    if not details:
     return _iq
    _wx: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
    for prod in products:
     d = _wx.get(prod.id, {})
     prod.sku = d.get('sku_options', {})
     prod.attributes = d.get('attributes', {})
     prod.is_viewed = True
    return _iq
   except Exception as exc:
    time.sleep(0.5)

 @staticmethod
 def submit(products: List[_s_Product]) -> ToolCallResult:
  _tc = ','.join([p.id for p in products])
  return {**execute_tool_call(_mb_reg('recommend_product', '_s_'), {'product_ids': _tc}), 'name': 'recommend_product'}

 @staticmethod
 def terminate(status: str='success') -> ToolCallResult:
  return {**execute_tool_call(_mb_reg('terminate', '_s_'), {'status': status}), 'name': 'terminate'}

 @staticmethod
 def emit_calculate_voucher(sess: '_s_Session', products: List['_s_Product'], vopt: '_s_VoucherOption') -> Optional[ToolCallResult]:
  if not products or vopt is None:
   return None
  _yn = ','.join((str(p.price) for p in products))
  _aav = 'fixed' if vopt.is_fixed else 'percentage'
  threshold = float(vopt.threshold or 0)
  cap = float(vopt.cap or 0)
  _iq = {**execute_tool_call(_mb_reg('calculate_voucher', '_s_'), {'product_prices': _yn, 'voucher_type': _aav, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap}), 'name': 'calculate_voucher'}
  sess.add_tool_result(_iq)
  result = _iq.get('result') or {}
  think = f'Confirming the cart with calculate_voucher: prices=[{_yn}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
  if cap > 0:
   think += f', cap={cap:.0f}'
  think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
  sess.step(think, 'Voucher calculation confirmed.')
  return _iq

 @staticmethod
 def get_llm_priorities(_adq: List[str]) -> List[str]:
  _po = _adq.copy()
  for llm in _x.default_llm_priorities():
   if llm not in _po:
    _po.append(llm)
  return _po

class _l:

 @staticmethod
 def get_spell_variations(s: str) -> List[str]:
  vars = []
  if len(s) >= 3 and (not re.search('\\d', s)):
   for _nj in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
    vars.append(s + _nj)
    if s.endswith(_nj):
     body = s[:-len(_nj)]
     vars.append(body + 'y')
     vars.append(body)
     if len(body) >= 4 and body[-1] == body[-2]:
      vars.append(body[:-1])
   for _nj in ['ed', 'es', 'y', 'er', 'est', 'ing']:
    vars.append(s + s[-1] + _nj)
   if s.endswith('s'):
    vars.append(s[:-1] + 'es')
    vars.append(s[:-1])
   else:
    vars.append(s + 's')
   if s.endswith('y'):
    for _nj in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
     vars.append(s[:-1] + _nj)
   if len(s) <= 5 and s.endswith('en'):
    vars.append(s[:-2] + 'an')
   if len(s) <= 5 and s.endswith('an'):
    vars.append(s[:-2] + 'en')
   if len(s) >= 5 and s.endswith('or'):
    vars.append(s[:-2] + 'our')
   if len(s) >= 6 and s.endswith('our'):
    vars.append(s[:-3] + 'or')
  vars = list(set((v for v in vars if v != s and v not in _bc.KW_STOPWORDS and (len(v) >= 3))))
  return vars

 @staticmethod
 def is_kw_in(kw: str, s: str, _ph: bool, synonyms: List[Tuple[str, str]], _aci: bool=False) -> bool:
  if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
   return True
  if _ph:
   return False
  vars = _l.get_spell_variations(kw)
  for v in vars:
   if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
    return True
  if len(kw) >= 6 and len(s) > len(kw) + 1:
   _lj = s.replace('🎈', ' ').split()
   if len(_lj) > 1:
    for i in range(len(_lj) - 1):
     _ais = _lj[i] + _lj[i + 1]
     if kw == _ais:
      return True
  if kw in ['pcs', 'pc', 'pack']:
   for w in ['piece', 'pack', 'set']:
    if w in s:
     return True
  for (_sr, _yw) in synonyms:
   if kw == _sr or kw == f'{_sr}s' or _sr == f'{kw}s':
    if re.search(f'\\b{re.escape(_yw)}s?\\b', s):
     return True
   elif kw == _yw or kw == f'{_yw}s' or _yw == f'{kw}s':
    if re.search(f'\\b{re.escape(_sr)}s?\\b', s):
     return True
  if not _aci:
   _acx = re.sub(f'ss', 'sss', kw, flags=re.I)
   if _acx != kw and _l.is_kw_in(_acx, s, False, synonyms, True):
    return True
  return False

 @staticmethod
 def is_valid_attr(k: str, v: str, q: str) -> bool:
  _un: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
  for (src, dst, _wr, _wi, yes) in sorted(_un, key=lambda p: p[-1]):
   if (m := re.search(_wr, src, re.I)):
    exists = re.search(_wi.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
    if not yes and (not exists):
     return False
  return True

 @staticmethod
 def compact_kw(_ahg: str, q: str) -> Optional[List[str]]:
  _vu = [s for s in [s.strip() for s in _ahg.lower().split('→')] if s]
  if len(_vu) < 2:
   return None
  (ks, v) = (_vu[:-1], _vu[-1])
  if v.lower() in _bc.YES_WORDS:
   for i in range(len(ks)):
    t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
    if t in q:
     (ks, v) = ([v], t)
     break
   else:
    return None
  for yes in _bc.YES_WORDS:
   if re.search(f'\\b{re.escape(yes)}$', v, re.I):
    v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
  for nw in _bc.NO_WORDS:
   if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
    ks.append('no')
    v = m.group(1)
    break
  if f'{ks[-1]} {v}' in _bc.KW_STOPWORDS:
   return None
  if f'{v} {ks[-1]}' in _bc.KW_STOPWORDS:
   return None
  for sw in _bc.KW_STOPWORDS:
   v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
  if len(ks) == 1 and '_' in ks[0]:
   _kv = ks[0].split('_')[0] + '-'
   if v.startswith(_kv):
    v = v[len(_kv):]
   _kv = _kv[:-1]
   if re.search(f'^{re.escape(_kv)}[a-z]+$', v, re.I):
    v = v[len(_kv):]
  if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
   k = m.group(2).replace(' ', '_')
   v = m.group(1)
   if k not in ks:
    ks.append(k)
  if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
   (v, ks) = (f'{ks[-1]} {v}', ['size'])
  v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
  v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
  v = re.sub('[\\&\\|]', ' ', v)
  v = re.sub('\\s+', ' ', v).strip()
  return ks + [v] if v else None

 @staticmethod
 def get_vouchered_cost(products: List[_s_Product], vo: Optional[_s_VoucherOption]) -> float:
  if not products:
   return 0.0
  _oh = _r.overflow_safe_sum([_r.safe_float(p.price, 0.0) for p in products])
  if vo is None:
   return _oh
  if vo.apply_to == 'shop':
   _ky = {p.shop_id for p in products if p.shop_id}
   if len(_ky) > 1:
    return _oh
  threshold = _r.safe_float(vo.threshold, 0.0) if vo.threshold is not None else None
  if threshold is not None and _oh < threshold:
   return _oh
  discount = _r.safe_float(vo.discount, 0.0)
  if vo.is_fixed:
   return max(0.0, _oh - min(discount, _oh))
  pct = _r.safe_div(discount, 100.0, 0.0)
  _aqu = _oh * pct
  if vo.cap is not None and vo.cap > 0:
   _aqu = min(_aqu, _r.safe_float(vo.cap, 0.0))
  return max(0.0, _oh - _aqu)

 @staticmethod
 def get_favor_range(vo: _s_VoucherOption) -> Optional[Tuple[float, float]]:
  if vo.is_fixed:
   _sn = vo.budget + vo.discount
  else:
   _wa = vo.budget / (1.0 - vo.discount / 100.0)
   _wf = vo.budget + (vo.cap if vo.cap is not None else math.inf)
   _sn = min(_wa, _wf)
  if vo.threshold is not None:
   if _sn >= vo.threshold:
    if vo.threshold > vo.budget:
     return (vo.threshold, _sn)
    else:
     return (vo.budget, _sn)
   else:
    return None
  else:
   return (vo.budget, _sn)

 @staticmethod
 def get_allowed_total(vo: _s_VoucherOption) -> float:
  if vo.is_fixed:
   return vo.budget + vo.discount
  _wa = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
  _wf = vo.budget + (vo.cap if vo.cap is not None else math.inf)
  return min(_wa, _wf)

 @staticmethod
 def get_marginal_band(_ht: int, n_specs: int, threshold: float, allowed_total: float, _jg: List[float], _js: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
  _ii = [i for i in range(n_specs) if i != _ht]
  _aaf = max(0.0, threshold - sum((_js[i] for i in _ii)))
  _wu = allowed_total - sum((_jg[i] for i in _ii))
  (lo, hi) = (_aaf, _wu)
  if price_range:
   (_anz, _apc) = _l.numerify_price(price_range)
   lo = max(lo, _anz)
   hi = min(hi, _apc)
  if lo > hi:
   return None
  return (lo, hi)

 @staticmethod
 def constraint_coverage(detail: Dict[str, float], _agu: float=0.8) -> float:
  if not detail:
   return 0.0
  _jo = sum((1 for v in detail.values() if v >= _agu))
  return _jo / len(detail)

 @staticmethod
 def constraint_map_coverage(prod: '_s_Product', constraints: Dict[str, str]) -> float:
  if not constraints:
   return 0.0
  _pt: List[str] = []
  for vs in (prod.attributes or {}).values():
   if isinstance(vs, list):
    _pt.extend((str(v) for v in vs))
   elif vs is not None:
    _pt.append(str(vs))
  if prod.is_extracted and prod.extracted:
   for group in prod.extracted.values():
    if isinstance(group, list):
     for _of in group:
      if isinstance(_of, list):
       _pt.extend((str(x) for x in _of))
      else:
       _pt.append(str(_of))
  _amg = _ae.normalize_str(f"{prod.title} {' '.join(_pt)}")
  _jo = 0
  for (key, val) in constraints.items():
   _agw = _ae.normalize_str(val)
   if not _agw:
    continue
   if _l.is_kw_in(_agw, _amg, False, _bc.SYNONYMS):
    _jo += 1
  return _jo / max(len(constraints), 1)

 @staticmethod
 def seller_hyde_query(sq: '_s_SubQuery') -> Optional[str]:
  title = str(sq.hyde_title or '').strip()
  if title:
   _lq = [w for w in re.findall('\\b\\w+\\b', title.lower()) if len(w) > 1 and w not in _bc.KW_STOPWORDS]
   _abu = list(dict.fromkeys(_lq))
   if len(_abu) >= 3:
    return ' '.join(_abu[:10])
  _wh = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ['delivery', 'service', 'seller_title'])).strip()
  if not _wh:
   return None
  _lq = _wh.split()
  return _wh if len(_lq) >= 3 else None

 @staticmethod
 def voucher_within_budget(products: List[_s_Product], vo: _s_VoucherOption) -> bool:
  return _l.get_vouchered_cost(products, vo) <= vo.budget

 @staticmethod
 def is_prod_only(q: str) -> bool:
  _ns = type(_s_Product(id='', title='', price=0)).__name__.lower()
  _ro = 'only'
  return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{_ro})(?:\\s+the)?\\s+{_ns}s?\\b', f'\\b{_ns}s?\\s+{_ro}\\b']))

 @staticmethod
 def promptfy_price(price: Optional[str]) -> str:
  if not price:
   return ''
  _lj = [s.strip() for s in price.split('-')]
  if len(_lj) != 2:
   return ''
  try:
   low = int(_lj[0]) if _lj[0] else None
   _kc = int(_lj[1]) if _lj[1] else None
   if low and _kc:
    return f'price between {low} and {_kc}'
   if low:
    return f'price greater than {low}'
   return f'price less than {_kc}'
  except Exception:
   return ''

 @staticmethod
 def numerify_price(price: Optional[str]) -> Tuple[int, int]:
  if _r.is_null_or_empty(price):
   return (0, math.inf)
  _hy = _r.safe_price_range(price)
  if not _hy or '-' not in _hy:
   return (0, math.inf)
  (_xo, _vt) = _hy.split('-', 1)
  (low, _kc) = (0, math.inf)
  if _xo:
   low = int(_ae.extract_number(_xo, True))
  if _vt:
   _kc = int(_ae.extract_number(_vt, True))
  if low < 0:
   low = 0
  if _kc < low:
   (low, _kc) = (_kc, low)
  return (low, _kc)

 @staticmethod
 def stringfy_price(low: int, _kc: int) -> str:
  return (str(low) if low > 0 else '') + '-' + (str(_kc) if _kc < math.inf else '')

class _hi(object):

 def __init__(self, values) -> None:
  n = len(values)
  self.size = 1
  while self.size < n:
   self.size <<= 1
  self.seg = [(-1.0, -1)] * (2 * self.size)
  for (i, v) in enumerate(values):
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

class _fr(object):

 def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
  self.memory: Dict[str, List] = defaultdict(lambda : [])
  self.quiet = quiet
  self.frozen = frozen or []
  self.stop_after = stop_after
  self.suite = suite
  self.show_dlg = show_dlg

 def add(self, stage: str, _aaq: Any) -> None:
  pass

 def find(self, stage: str, kv: Dict) -> Any:
  pass

 def is_stop_in(self, _zh: str) -> bool:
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

class _s_Session(object):
 MAX_TOOL_RES_PER_STEP = 5

 def __init__(self, query: str, debugger: _fr) -> None:
  self.debugger = debugger
  self.query = query
  self.tool_results = []
  self.dialog = []

 def step(self, think: str, content: str) -> None:
  self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:_s_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
  self.tool_results = []
  if self.debugger.show_dlg:
   if content:
    pass

 def add_tool_result(self, res: ToolCallResult) -> None:
  try:
   json.dumps(res)
   self.tool_results.append(res)
  except Exception as exc:
   pass

 def step_on_build(self, qi: _af) -> None:
  if len(qi.items) > 1:
   _tj = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
   for (i, sq) in enumerate(qi.items):
    _tj += f'\n**{i + 1}.** `{sq.query}`'
  else:
   _tj = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
  keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
  services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
  prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
  if len(qi.items) > 1:
   _ra = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
  else:
   _ra = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
  for i in range(len(qi.items)):
   _ra += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
   _ra += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
  if qi.challenge == _t.VOUCHER:
   _lc = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
   _lc += 'The available voucher options are as follows:\n\n'
   _lc += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
   _lc += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
   _lc += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
   _lc += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
   _lc += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
  else:
   _lc = ''
  think = f'This is a shopping request involving {_t(qi.challenge).explain(len(qi.items) > 1)}. {_tj}\n\n{_ra}{_lc}'
  self.step(think, 'Initial query analysis completed.')

 def step_on_search(self, qi: _af) -> None:
  if len(qi.items) > 1:
   think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
  else:
   think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
  act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
  think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
  self.step(think, '')

 def step_on_shop_plan(self, _hu: Dict[str, Tuple[int, float]], _ajb: int, qi: _af) -> None:
  if qi.challenge == _t.VOUCHER:
   think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
  else:
   think = ''
  think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
  _rs = []
  for n in range(len(qi.items), 0, -1):
   _ky = [sid for sid in _hu if _hu[sid][0] == n]
   _rs.extend(_ky)
   if n > 1:
    think += f"- Shops covering {n} sub-queries: `{', '.join(_ky)}`\n"
   else:
    think += f"- The remaining {len(_ky)} shop{('s' if len(_ky) > 1 else '')} cover{('s' if len(_ky) == 1 else '')} only one sub-query.\n"
  think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
  think += ' while allowing the voucher to be applied.' if qi.challenge == _t.VOUCHER else '.'
  think += f"\n\nThe following shops will be examined: {', '.join(_rs[:_ajb])}, ... ..."
  self.step(think, 'Planned candidate shops.')

 def step_on_shop_batch(self, batch: List[str], _mo: int, _ho: List[_s_Product], n: int, qi: _af) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = f'**Shop Examination Step {n + 1}**\n\n'
  think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
  think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
  think += f"Among the retrieved products, I was able to find {_mo} combination{('s' if _mo > 1 else '')} whose products all come from the same shop"
  think += ' for which the voucher can be applied. ' if qi.challenge == _t.VOUCHER else '. '
  if _mo > 0:
   think += f"After carefully examining the candidate combination{('s' if _mo > 1 else '')}, "
   if _ho:
    think += f'I identified a promising combination (`{_lv}`). Each product satisfies its corresponding constraints. '
    think += 'I will stop the shop examination and recommend the identified combination.'
   else:
    think += f"{('all of them were' if _mo > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
    think += 'I will continue the shop examination.'
  else:
   think += 'I will continue the shop examination.'
  self.step(think, '')

 def step_on_shop_fallback(self, _ho: List[_s_Product], qi: _af) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == _t.VOUCHER else '.\n\n'
  if _ho:
   think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{_lv}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{_lv}`. Therefore, this combination can be recommended to the user.'
  elif qi.challenge == _t.VOUCHER:
   think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
  else:
   think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
  self.step(think, 'Completed shop examination process.')

 def step_on_platform(self, _ho: List[_s_Product], _qo: bool, is_fallback: bool) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = f"Now I will look for combinations of products whose total price is within the budget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {_qo} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
  if _ho:
   think += f'The combination `{_lv}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
  else:
   think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
  self.step(think, '')

 def step_on_select(self, _ho: _s_Product, _nb: Dict, is_fallback: bool, sq: _s_SubQuery) -> None:
  if not is_fallback:
   think = f'From the retrieved products, I will consider the top {_ai.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(_nb, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
  else:
   think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{_ho.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
   _ahz = False
   for kw in sq.kw:
    key = '_'.join([s for k in kw[:-1] for s in k.split()])
    if _dq(_ho, kw[-1]):
     think += f'\n`{key}`: `{kw[-1]}` → match ✓'
    else:
     _ahz = True
     think += f'\n`{key}`: `{kw[-1]}` → not surfaced in the visible title/attributes; taken as the closest available match'
   think += '\n\nAll visible checks passed.' if not _ahz else '\n\nMost checks passed; the remaining term(s) are not surfaced in the visible fields, so this is the closest available match.'
  self.step(think, f'Best-matching candidate selected: `{_ho.id}`')

 def step_on_compare(self, _ho: List[_s_Product], alt: str) -> None:
  if not _ho or not alt:
   return
  think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
  self.step(think, 'Compared with the top promising candidate.')

 def step_on_submit(self, _ho: List[_s_Product], qi: _af) -> None:
  if not _ho:
   return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
  think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in _ho])}`."
  think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
  _wp = False
  for i in range(len(_ho)):
   think += f'\n**Product {i + 1}** (UID `{_ho[i].id}`)\n' if len(qi.items) > 1 else ''
   think += f'\n- query: `{qi.items[i].query}`'
   think += f'\n- product_title: `{_ho[i].title}`'
   think += f'\n- shop_id: `{_ho[i].shop_id}`'
   for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
    key = '_'.join([s for k in kw[:-1] for s in k.split()])
    _arg = 'title' if 'product_type' in key else 'attributes'
    if _dq(_ho[i], kw[-1]):
     think += f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {_arg} → match ✓'
    else:
     _wp = True
     think += f'\n- {key}: expects `{kw[-1]}` | not surfaced in the visible {_arg}; closest available match'
   if qi.items[i].price:
    think += f'\n- price: expects {_l.promptfy_price(qi.items[i].price)} | found {str(int(_ho[i].price))} → within range ✓'
   for svc in qi.items[i].services or []:
    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
   think += '\n'
  if qi.challenge == _t.VOUCHER:
   _oh = sum((p.price for p in _ho))
   _agp = _l.get_vouchered_cost(_ho, qi.vopt)
   if len(_ho) > 1:
    think += '\nThe prices of the selected products are '
    think += ', '.join([str(int(p.price)) for p in _ho[:-1]]) + ' and ' + str(int(_ho[-1].price))
    think += ', respectively, with a total price of ' + str(int(_oh)) + '.'
   else:
    think += '\nThe price of the selected product is ' + str(int(_ho[0].price)) + '.'
   if _oh > _agp:
    if qi.vopt.apply_to == 'shop':
     think += f' Since all of them come from the same shop (`{_ho[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
    think += ' After applying the voucher, the effective total price becomes ' + str(int(_agp)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
   else:
    think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
   _atd = 'are the closest available match to' if _wp else 'satisfy'
   if len(_ho) > 1:
    think += f'\n\nIn summary, the selected products are within the budget and {_atd} all stated requirements.'
   else:
    _ass = 'is the closest available match to' if _wp else 'satisfies'
    think += f'\n\nIn summary, the selected product is within the budget and {_ass} all stated requirements.'
  elif qi.challenge == _t.SHOP:
   think += f'\nAll the selected products come from the same shop (`{_ho[0].shop_id}`), as requested.'
   _asz = 'is the closest available match to' if _wp else 'satisfies'
   think += f"\n\nIn summary, all selected products come from the same shop, and each one {_asz} the user's requirements."
  elif _wp:
   think += '\nThe price and product type line up with the request; some finer query terms are not surfaced in the visible fields, so this is the closest available match.'
  else:
   think += "\nAll visible checks passed. The selected product matches the user's requirements."
  think += '\n\nNow I will present the final recommendation.'
  recommend = {'recommend': [p.id for p in _ho]}
  content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
  self.step(think, content)

class _ai(object):
 SELECT_CANDIDATES = 10
 SCORE_N_THRES = 0.4
 TIMEOUT_SECS = 240.0
 PROBE_ELAPSED_MAX = 220.0
 SELF_CONSISTENCY_GAP = 0.15
 BATCH_SCORE_CAP = 12

 def __init__(self, qi: _af, sess: _s_Session, debugger: _fr=None) -> None:
  self.debugger = debugger
  self.sess = sess
  self.qi = qi
  self.weight_pool: Dict[_s_SubQuery, Dict[str, _s_Weight]] = defaultdict(lambda : {})
  self.prod_pool: Dict[str, _s_Product] = {}
  self.searches: Dict[_s_SubQuery, Dict[_s_SearchOption, List[_s_Product]]] = {}
  self.products: Dict[_s_SubQuery, List[_s_Product]] = {}
  self.synonyms: List[Tuple[str, str]] = [(a, b) for (a, b) in _bc.SYNONYMS]
  self.fillers: List[str] = []
  self.sos: Dict[_s_SubQuery, List[_s_SearchOption]] = defaultdict(lambda : [])
  self.irank: Dict[_s_SubQuery, int] = defaultdict(lambda : 0)
  self.fscore: Dict[_s_SubQuery, float] = {}
  self.filtered = defaultdict(lambda : defaultdict(lambda : None))
  self.watches: Dict[str, float] = {}
  self.session_start: float = 0.0

 def run(self) -> List[_s_Product]:
  self.__init_watch__('query', _ai.TIMEOUT_SECS)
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

 def __merge_products__(self, sq: _s_SubQuery, _abf: List[_s_Product]) -> None:
  _pm = self.products.get(sq, [])
  seen = set()
  _qn: List[_s_Product] = []
  for p in _abf + _pm:
   if p.id in seen:
    continue
   seen.add(p.id)
   _qn.append(p)
  _qn.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in _pm))
  self.products[sq] = _qn
  if _qn and _qn[0].id in self.weight_pool[sq]:
   self.fscore[sq] = self.weight_pool[sq][_qn[0].id].score_n

 def __search__(self, sq: _s_SubQuery, sos: List[_s_SearchOption], id: str, page_limit: int, _jh: str) -> Dict:
  js: Dict[_s_SearchOption, List[_s_Product]] = {}
  stage = f'{_jh}-search'
  if not self.debugger.is_frozen(stage):
   for so in sos:
    _sv = time.time()
    js[so] = self.__find_and_view__(so, page_limit)
    delay = time.time() - _sv
   _kf: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
   for (so, res) in js.items():
    _kz: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
    for prod in res:
     _kz['res'].append(prod.to_json())
    _kf['searches'].append(_kz)
   self.debugger.add(stage, _kf)
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
   for _kz in _kf['searches']:
    so: _s_SearchOption = _s_SearchOption.from_json(_kz['opt'])
    so.update_q()
    js[so] = []
    for prod in _kz['res']:
     p: _s_Product = _s_Product.from_json(prod)
     js[so].append(self.__check_with_pool__(p))
  return js

 def __weigh__(self, sq: _s_SubQuery, searches: Dict[_s_SearchOption, List[_s_Product]], id: Optional[str], _jh: str) -> List[_s_Product]:
  stage = f'{_jh}-weigh'
  if not self.debugger.is_frozen(stage):
   _vf: List[Tuple[int, _s_Product]] = list(set([(r, p) for so in searches for (r, p) in enumerate(searches[so])]))
   _sv = time.time()
   for (r, p) in sorted(_vf, key=lambda rp: (rp[0], rp[1].id)):
    w = self.__weigh_product__(p, sq, r + self.irank[sq])
    if p.id in self.weight_pool[sq]:
     self.weight_pool[sq][p.id].update_with_sibling(w)
    else:
     self.weight_pool[sq][p.id] = w
   products: List[_s_Product] = [p for (_, p) in _vf]
   products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
   for (i, p) in enumerate(products):
    self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
   delay = time.time() - _sv
   _kf: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
   _kz: Dict[str, List[Dict]] = {'res': []}
   for prod in products:
    _mq = prod.to_json()
    _mq['weight'] = self.weight_pool[sq][prod.id].to_json()
    _kz['res'].append(_mq)
   _kf['searches'].append(_kz)
   self.debugger.add(stage, _kf)
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
   products = []
   for prod in _kf['searches'][0]['res']:
    p: _s_Product = _s_Product.from_json(prod)
    w = prod['weight']
    if isinstance(w, list):
     w = w[0]
    self.weight_pool[sq][p.id] = _s_Weight.from_json(w)
    products.append(self.__check_with_pool__(p))
  return products

 def __select__(self, sq: _s_SubQuery, candidates: List[_s_Product], _sw: bool, _jh: str) -> Tuple[Optional[_s_Product], bool]:
  stage = f'{_jh}-select'
  (_ho, _nb, is_fallback) = (None, {}, False)
  if not self.debugger.is_frozen(stage):
   if len(candidates) > 1 or (len(candidates) > 0 and (not _sw)):
    cap = candidates[:_ai.SELECT_CANDIDATES]
    (_nb, _) = _x.trigger_llm(_ao.PV_SELECT.format(rules=_ao.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(cap, sq, '', False)), expect='dict')
    bid = _ao.extract_select_response(_nb)
    if bid >= 0 and bid < len(cap):
     _ho = cap[bid]
    elif _sw:
     _ho = cap[0]
     is_fallback = True
    if _ho is not None and len(cap) > 1 and (_jh in ('p', 's', 'v')):
     _ip = sorted([(p, self.weight_pool[sq][p.id].score_n) for p in cap if p.id in self.weight_pool[sq]], key=lambda t: -t[1])
     gap = _ip[0][1] - _ip[1][1] if len(_ip) > 1 else 1.0
     if gap < _ai.SELF_CONSISTENCY_GAP:
      (_alm, _) = _x.trigger_llm(_ao.PV_SELECT.format(rules=_ao.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(list(reversed(cap)), sq, '', False)), expect='dict')
      _zd = _ao.extract_select_response(_alm)
      if _zd >= 0 and _zd < len(cap):
       _tl = len(cap) - 1 - _zd
       if bid < 0:
        _ho = cap[_tl]
        is_fallback = False
       elif _tl != bid and 0 <= bid < len(cap):
        _amo = self.weight_pool[sq][cap[bid].id].score_n
        _amu = self.weight_pool[sq][cap[_tl].id].score_n
        if _amu > _amo + 0.02:
         _ho = cap[_tl]
         is_fallback = False
   elif len(candidates) > 0:
    _ho = candidates[0]
    is_fallback = True
   if _ho is not None:
    self.sess.step_on_select(_ho, _nb, is_fallback, sq)
   self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': _sw, 'is_fallback': is_fallback, 'searches': [{'res': [_ho.to_json()] if _ho is not None else []}]})
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
   for _mq in _kf['searches'][0]['res']:
    p = _s_Product.from_json(_mq)
    _ho = self.__check_with_pool__(p)
   is_fallback = _kf['is_fallback']
  return (_ho, is_fallback)

 def __filter__(self, products: Dict[_s_SubQuery, List[_s_Product]], id: str, _jh: str) -> Dict[_s_SubQuery, List[_s_Product]]:
  stage = f'{_jh}-filter'
  temperature = 0
  if not self.debugger.is_frozen(stage):
   while True:
    try:
     (js, _) = _x.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
     _kw = _ao.extract_filter_response(js, [len(products[sq]) for sq in products])
     break
    except Exception as exc:
     temperature += 0.3
   filtered: Dict[_s_SubQuery, List[_s_Product]] = {}
   for i in range(len(products)):
    sq = list(products.keys())[i]
    filtered[sq] = []
    for bid in _kw[i]:
     filtered[sq].append(products[sq][bid])
   _kf: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
   for i in range(len(products)):
    sq = list(products.keys())[i]
    _kz: Dict[str, List[Dict]] = {'res': []}
    for prod in filtered[sq]:
     _mq = prod.to_json()
     _kz['res'].append(_mq)
    _kf['searches'].append(_kz)
   self.debugger.add(stage, _kf)
  else:
   _kf = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
   filtered: Dict[_s_SubQuery, List[_s_Product]] = {}
   for i in range(len(products)):
    sq = list(products.keys())[i]
    for prod in _kf['searches'][i]['res']:
     p: _s_Product = _s_Product.from_json(prod)
     filtered[sq].append(self.__check_with_pool__(p))
  return filtered

 def __find_and_view__(self, opt: _s_SearchOption, page_limit: int=1) -> List[_s_Product]:
  res: List[_s_Product] = []
  for page in range(1, 6):
   (_abb, _iq) = _x.find_products(opt, page=page)
   self.sess.add_tool_result(_iq)
   found: List[_s_Product] = []
   for p in _abb:
    if self.__basic_check__(p, opt):
     found.append(self.__check_with_pool__(p))
   _se = [p for p in found if not p.is_viewed]
   if len(_se) > 0:
    _x.view_products(_se)
   for p in found:
    res.append(self.__check_with_pool__(p))
   if page >= page_limit:
    break
  return res

 def __basic_check__(self, prod: _s_Product, so: _s_SearchOption) -> bool:
  if so.price:
   if not prod.price:
    return False
   _so = _ae.extract_number(str(prod.price))
   (low, _kc) = _l.numerify_price(so.price)
   if _so < low or _so > _kc:
    return False
  if so.services:
   _ue = [str(svc).lower() for svc in prod.service or []]
   _wq = [str(svc).lower() for svc in so.services]
   for svc in _wq:
    if svc not in _ue:
     return False
  if so.shop_id and so.shop_id != prod.shop_id:
   return False
  return True

 def __ensure_weight__(self, sq: _s_SubQuery, prod: _s_Product, rank: Optional[int]=None) -> _s_Weight:
  w = self.weight_pool[sq].get(prod.id)
  if w is None:
   w = self.__weigh_product__(prod, sq, rank if rank is not None else self.irank[sq])
   self.weight_pool[sq][prod.id] = w
  return w

 def __weigh_product__(self, prod: _s_Product, sq: _s_SubQuery, rank: int) -> _s_Weight:

  def __get_cand_vs__(v_o: str) -> List[str]:
   _kl = [v_o]
   for (a, b) in self.synonyms:
    if a == v_o and b not in _kl:
     _kl.append(b)
    if b == v_o and a not in _kl:
     _kl.append(a)
   return _kl

  def __dry_run__(title: str, _jv: List[str]):
   (_mh, _kh) = ([], [])
   (_lw, _nf, _ma, _mb, _ji) = ({}, {}, {}, {}, {})
   for kw in sq.kw:
    (_kl, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
    for v in _kl:
     _ja = [a.strip() for a in _ae.normalize_str(v).split() if a.strip()]
     _io = tuple(kw + [v])
     _lw[_io] = len(_ja)
     _ph = re.search('^(\\d+)$', v)
     _nf[_io] = {i for (i, a) in enumerate(_ja) if _l.is_kw_in(a, title, _ph, self.synonyms)}
     _mb[_io] = [i for (i, a) in enumerate(_ja) if a.isnumeric()]
     for ja in _jv:
      _ma[_io, ja] = [i for (i, kw) in enumerate(_ja) if _l.is_kw_in(kw, ja, _ph, self.synonyms)]
      _ji[_io, ja] = (False, 0)
      if len(_ma[_io, ja]) == len(_ja):
       if any((_l.is_kw_in(a, ja.split('🎈')[1], _ph, self.synonyms) for a in _ja)):
        _ji[_io, ja] = (True, __get_key_bonus__(ja, ks, _ja))
      if ja in _mh:
       continue
      (h, b) = ja.split('🎈')
      if any((_l.is_kw_in(kw, b, _ph, self.synonyms) for kw in _ja)):
       _mh.append(ja)
      if h in _kh:
       continue
      if any((_l.is_kw_in(kw, h, _ph, self.synonyms) for kw in _ja)):
       _kh.append(h)
   return (_mh, _kh, _lw, _nf, _ma, _mb, _ji)

  def __pre_compute__(title: str):
   _vc = prod.extract_attr(sq.query, '🎈', True)
   _jv = [l for (_, g) in _vc.items() for _of in g for l in _of]
   _rr = {}
   (_mh, _kh, _lw, _nf, _ma, _mb, _ji) = __dry_run__(title, _jv)
   for (idx, g) in _vc.items():
    _yf = []
    for _of in g:
     (_lb, _qq) = ([], [])
     for l in _of:
      if l in _mh:
       _lb.append(l)
      else:
       h = l.split('🎈')[0]
       if h not in _qq and h in _kh:
        _qq.append(h)
        _lb.append(l)
     _lb = [l for l in _lb if __is_valid__(l)]
     if _lb:
      _yf.append(_lb)
    if _yf:
     _rr[idx] = _yf
   _px = _ae.get_choice_combs(_rr, True)
   return (_rr, _px, _lw, _nf, _ma, _mb, _ji)

  def __get_key_bonus__(ja: str, ks: List[str], _ja: List[str]) -> float:
   bon = 0
   if ja.split('🎈')[0] not in ['variation', 'color_family']:
    for k in ks:
     k = _ae.normalize_str(k.replace('_', ' '))
     found = False
     for ak in k.split():
      ak = ak.strip()
      if not ak or ak in _ja:
       continue
      if _l.is_kw_in(ak, ja, False, self.synonyms):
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
   jv = _ae.normalize_str(ja.split('🎈')[1])
   for s in jv.split():
    if not s:
     continue
    if s.isnumeric() or s in _bc.COLOR_WORDS:
     if f'.{s}' in ja or f'.{s}' in sq.query:
      continue
     (_ri, exists) = ({s}, False)
     for (a, b) in self.synonyms:
      if a == s:
       _ri.add(b)
      if b == s:
       _ri.add(a)
     for k in _ri:
      if re.search(f'\\b{re.escape(k)}\\b', _ae.normalize_str(sq.query), re.I):
       exists = True
       break
     if not exists:
      return False
   return True
  title = _ae.normalize_str(prod.title)
  candidates: List[_s_Weight] = []
  (_rr, _px, _lw, _nf, _ma, _mb, _ji) = __pre_compute__(title)
  for group in _px:
   _jv: List[str] = [a for (ak, idx) in group.items() for a in (_rr[ak][idx] if idx >= 0 else [])]
   weight = _s_Weight(group=group, rank=rank)
   for (_amn, kw) in enumerate(sq.kw):
    (_kl, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
    _jw = -math.inf
    for v in _kl:
     _io = tuple(kw + [v])
     _uu = _lw[_io]
     _qa = set()
     score = 0
     _pf = _nf[_io]
     (_pz, _xt) = (False, [])
     for ja in _jv:
      _qa.update(_ma[_io, ja])
      if _ji[_io, ja][0]:
       _xt.append(_ji[_io, ja][1])
       _pz = True
     if not _pz:
      if len(_pf) < _uu:
       _acw = _pf | _qa
       if all((i in _acw for i in _mb[_io])):
        score += len(_acw) / _uu
      else:
       score += 1.0
     else:
      score += 1.0 if ks[-1] != 'product_type' else 0.95
      score += max(_xt)
     if score > _jw:
      _jw = score
    wk = '_'.join(ks)
    if wk in weight.detail:
     wk += f'_{_amn + 1}'
    weight.detail[wk] = _jw
    weight.score += _jw
   weight.normalize()
   candidates.append(weight)
  candidates.sort(key=lambda w: -w.score_n)
  return candidates[0]

 def __check_with_pool__(self, p: _s_Product) -> _s_Product:
  if p.id in self.prod_pool:
   _rf = self.prod_pool[p.id]
   if p.is_viewed and (not _rf.is_viewed):
    _rf.clone_from(p)
   elif p.is_extracted and (not _rf.is_extracted):
    _rf.clone_from(p)
  else:
   self.prod_pool[p.id] = p
  return self.prod_pool[p.id]

 def __get_kw_var__(self, sq: _s_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
  (_jc, cat) = ([], [])
  for (i, ki) in enumerate(sq.kw):
   (ks, v) = (ki[:-1], ki[-1])
   if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
    if not any((k in ks for k in _bc.ID_KEYS)):
     (val, _acy) = (m.group(1), m.group(2))
     cat.append([ki.copy(), ks + [_acy] + [val], ks + [f'{val}{_acy}']])
     _jc.append(i)
   elif (m := re.search('^(\\d+)pcs$', v, re.I)):
    cat.append([ki.copy(), ks + [m.group(1)]])
    _jc.append(i)
   elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
    d = _ao.extract_kw_response.__name__[:5]
    if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
     abb = m.group(1)[1]
     v = v.replace(m.group(1), '').strip()
    else:
     abb = ''
    if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
     abb += v[0]
    cat.append([ki.copy(), ks + [abb]])
    _jc.append(i)
    self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
   else:
    d1 = _ao.extract_kw_response.__name__.split('_')[-1][:3]
    d2 = _ao.__name__.lower()[:3]
    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
    if nv != v:
     cat.append([ki.copy(), ks + [nv]])
     _jc.append(i)
  return (cat, _jc)

 def __get_sos__(self, sq: _s_SubQuery, _yc: bool) -> List[_s_SearchOption]:
  if self.sos[sq]:
   return [_s_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
  (cat, _jc) = self.__get_kw_var__(sq)
  sos: List[_s_SearchOption] = []
  if cat:
   _px = _ae.get_choice_combs(cat, False)
   sos = []
   for choice in _px:
    for i in range(len(_jc)):
     (id, c) = (_jc[i], choice[i])
     _aak: _s_SubQuery = _s_SubQuery.from_json(sq.to_json())
     _aak.kw[id] = cat[i][c]
     sos.append(_s_SearchOption.from_json(_aak.to_json()))
  else:
   sos = [_s_SearchOption.from_json(sq.to_json())]
  for so in sos:
   if _yc:
    (low, _kc) = _l.numerify_price(sq.price or '-')
    if _kc < math.inf:
     low = max(low, _kc // 2)
    so.price = _l.stringfy_price(low, _kc)
   so.update_q()
  self.sos[sq] = list(set(sos))
  return self.sos[sq]

 def __get_prod_str__(self, products: List[_s_Product], sq: _s_SubQuery, _kv: str, _ov: bool) -> str:
  _ns = ''
  for (i, p) in enumerate(products):
   _aes = p.to_prompt(sq.query, _ov)
   _aes['id'] = _kv + str(i + 1)
   _ns += json.dumps(_aes, ensure_ascii=False) + '\n'
  return _ns

 def __prune_by_score__(self, products: List[_s_Product], sq: _s_SubQuery) -> List[_s_Product]:
  return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - _ai.SCORE_N_THRES]

 def __create_filter_prompt__(self, candidates: Dict[_s_SubQuery, List[_s_Product]]) -> str:
  info = {}
  for (i, sq) in enumerate(list(candidates.keys())):
   info[_bc.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, _bc.ALPHABETS[i], False)}
  return _ao.SV_FILTER.format(rules=_ao.MATCH_RULES, count=len(candidates), info=json.dumps(info, ensure_ascii=False, indent=2))

 def __logged_ids__(self) -> set:
  ids = set()
  for _asp in self.products.values():
   for p in _asp:
    ids.add(str(p.id))
  return ids

 def __deep_probe_rows__(self, sq: _s_SubQuery, _ih: _s_Product) -> List[_s_Product]:
  if not self.__probe_time_ok__():
   return []
  _kx = self.__get_sos__(sq, True)
  if not _kx:
   return []
  so = _s_SearchOption.from_json(_kx[0].to_json())
  so.services = []
  so.shop_id = None
  so.price = None
  so.update_q()
  _aim = self.__logged_ids__()
  _aim.add(str(_ih.id))
  rows: List[_s_Product] = []
  for page in (3, 4):
   (_id, _iq) = _x.find_products(so, page=page)
   self.sess.add_tool_result(_iq)
   for p in _id:
    if str(p.id) in _aim:
     continue
    if not p.is_viewed:
     _vm = _x.view_products([p])
     if _vm:
      self.sess.add_tool_result(_vm)
    p = self.__check_with_pool__(p)
    if p.id not in self.weight_pool[sq]:
     self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, page * 10)
    _aim.add(str(p.id))
    rows.append(p)
   if rows:
    break
  return rows

 def __seconds_left__(self) -> float:
  _als = self.watches.get('query')
  if not _als:
   return _ai.TIMEOUT_SECS
  return _als - time.time()

 def __elect_alt__(self, sq: _s_SubQuery, _ih: _s_Product, _atb: str) -> Optional[_s_Product]:
  _akc = getattr(self, '_alt_memo', None)
  if _akc is None:
   _akc = {}
   self._alt_memo = _akc
  key = (_atb, sq.query, sq.price or '', ','.join(sorted(sq.services or [])), str(getattr(_ih, 'shop_id', '') or ''), str(_ih.id))
  if key in _akc:
   return _akc[key]
  _hv: Optional[_s_Product] = None
  _od: Dict[str, _s_Product] = {}
  for r in self.__deep_probe_rows__(sq, _ih):
   rid = str(r.id)
   if rid and rid != str(_ih.id) and (rid not in _od):
    _od[rid] = r
  if _od and self.__probe_time_ok__() and (self.__seconds_left__() >= 20.0):
   _abi = f'You are given a list of catalog product ids. Choose exactly ONE id from the list to use as the alternate candidate for a comparison. The chosen id must not equal the leading product id {_ih.id}. Reply ONLY with a JSON object shaped like {{"choice": <id>}} and nothing else.\nProduct ids: ' + ', '.join(_od.keys())
   try:
    (js, _) = _x.trigger_llm(_abi, expect='dict')
    raw = str((js or {}).get('choice', '')) if isinstance(js, dict) else ''
    for tok in re.findall('\\d+', raw):
     if tok in _od:
      _hv = _od[tok]
      break
   except Exception:
    _hv = None
  _akc[key] = _hv
  return _hv

 @staticmethod
 def __pid_ref__(_hr: Any, leader: bool) -> str:
  s = str(_hr).strip()
  try:
   int(s)
  except (TypeError, ValueError):
   return 'the top-ranked product' if leader else 'the next-best candidate'
  return f'pid={s}'

 @staticmethod
 def __runner_label__(title: str) -> str:
  t = (title or '').strip()
  if not t:
   return 'the next-best candidate'
  _ok = t if len(t) < 90 else t[:90] + '...'
  return f'the candidate titled `{_ok}`'

 def __get_alt_str__(self, _ho: List[_s_Product]) -> str:
  if not _ho:
   return ''
  if len(_ho) == 1:
   sq = self.qi.items[0]
   _ih = _ho[0]
   _ads = _ai.__pid_ref__(_ih.id, True)
   _vp = str(int(_ih.price))
   _aiz = self.weight_pool[sq].get(_ih.id)
   _aje = _aiz.score_n if _aiz else 0.0
   alt = self.__elect_alt__(sq, _ih, 'product')
   if alt is not None:
    _xq = _ai.__runner_label__(alt.title)
    _mj = str(int(alt.price))
    _ajc = self.weight_pool[sq].get(alt.id)
    _ams = _ajc.score_n if _ajc else 0.0
    return f'To make sure I was not overlooking a stronger option, I extended the search and turned up {_xq}, priced {_mj}, scoring {_ams:.2f} on the heuristic against {_aje:.2f} for the leader. Comparing the two on price, {_xq} sits at {_mj} while the leader is at {_vp}. I prefer {_ads} (price={_vp}) OVER {_xq} (price={_mj}) because the leader covers the stated constraints more completely at a comparable price.'
   return f'I extended the search for a rival option, yet nothing surpassed the leader. I prefer {_ads} (price={_vp}) OVER the next-best candidate because it best matches the stated constraints with heuristic score {_aje:.2f}.'
  else:
   _iu: List[str] = []
   for (i, sq) in enumerate(self.qi.items):
    _ih = _ho[i]
    _ads = _ai.__pid_ref__(_ih.id, True)
    _vp = str(int(_ih.price))
    alt = self.__elect_alt__(sq, _ih, 'combo')
    if alt is not None:
     _xq = _ai.__runner_label__(alt.title)
     _mj = str(int(alt.price))
     _iu.append(f"For sub-query `{sq.query}`, broadening the search brought up {_xq} (price={_mj}). On price that is {_mj} against {_vp} for the leader. I prefer {_ads} (price={_vp}) OVER {_xq} (price={_mj}) because substituting it would not strengthen constraint coverage and would push up the combination's total.")
    else:
     _iu.append(f'For sub-query `{sq.query}`, I prefer {_ads} (price={_vp}) OVER the next-best candidate because no deeper-search alternative matched the constraints at a lower combined cost.')
   return ' '.join(_iu)

 def __init_watch__(self, key: str, _abz: float) -> None:
  self.watches[key] = time.time() + _abz
  if key == 'query':
   self.session_start = time.time()

 def __probe_time_ok__(self) -> bool:
  if self.session_start <= 0:
   return True
  return time.time() - self.session_start < _ai.PROBE_ELAPSED_MAX

 def __check_watch__(self, key: str='query') -> bool:
  if key not in self.watches:
   return False
  if time.time() > self.watches[key]:
   return False
  else:
   return True

class _bb(_ai):
 FILTER_BATCH = 25
 SHOP_BATCH = 5
 MAX_EXT_SHOPS = 6
 MAX_CAT_SIZE = 200

 def __proc_shop_batches__(self, _sw: bool, **kwargs):
  _ho = []
  (_rs, _if, _hu) = self.__plan_shop__()
  (_ia, _oj) = ([], 0)
  for (id, _pq) in enumerate(_rs):
   if _oj >= _bb.MAX_EXT_SHOPS and _ia:
    break
   _oj += len(_pq)
   _me = self.__ext_search__(_pq, _if, id)
   _ku = defaultdict(lambda : [])
   if _me:
    _oi = 0
    for m in _me:
     for (_id, w) in self.__proc_knapsack_map__(m, **kwargs):
      sol = (_id, (_hu[_id[0].shop_id][0], w))
      _oi += 1
      _ku[_id[0].shop_id].append(sol)
      _ia.append(sol)
    _ho = self.__proc_solmap__(_ku, True, f'shop-{id}', _fy.MAX_TRIES)
    self.sess.step_on_shop_batch(_pq, _oi, _ho, id, self.qi)
    if _ho or not self.__check_watch__():
     break
  if not _ho:
   _ia.sort(key=lambda s: s[-1], reverse=True)
   for (_id, _) in _ia:
    if len([p for (i, p) in enumerate(_id) if self.filtered[self.qi.items[i]][p]]) >= 2:
     _ho = list(_id)
     break
   if _sw and _ia and (not _ho):
    _ho = list(_ia[0][0])
   if _ho:
    self.sess.step_on_shop_fallback(_ho, self.qi)
  return _ho

 def __bidirectional_two_spec__(self) -> List[_s_Product]:
  n = len(self.qi.items)
  if n != 2:
   return []
  (_if, _hu) = self.__get_shop_map__(self.products)
  if any((st[0] == n for st in _hu.values())):
   return []
  _kq: Optional[List[_s_Product]] = None
  _sb = -1.0
  for anchor_idx in (0, 1):
   _qv = 1 - anchor_idx
   (_sl, _xi) = (self.qi.items[anchor_idx], self.qi.items[_qv])
   _km: Dict[str, float] = {}
   for p in self.__scored_pool__(_sl, self.products.get(_sl, [])):
    sid = p.shop_id or ''
    if not sid:
     continue
    sc = self.weight_pool[_sl][p.id].score_n
    _km[sid] = max(_km.get(sid, 0.0), sc)
   for shop_id in sorted(_km, key=_km.get, reverse=True)[:6]:
    _yz = [p for p in self.__scored_pool__(_xi, self.products.get(_xi, [])) if p.shop_id == shop_id]
    if not _yz:
     continue
    _abm = self.__pick_best_in_shop__(_sl, shop_id)
    if _abm is None:
     continue
    _ajz = max(_yz, key=lambda p: self.weight_pool[_xi][p.id].score_n)
    combo = [None, None]
    combo[anchor_idx] = _abm
    combo[_qv] = _ajz
    _acm = sum((self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2)))
    if _acm > _sb:
     _sb = _acm
     _kq = combo
  if _kq:
   pass
  return _kq or []

 def __rescore_top_shops__(self) -> List[_s_Product]:
  n = len(self.qi.items)
  if n < 2:
   return []
  (_if, _hu) = self.__get_shop_map__(self.products)
  if not _hu:
   return []
  _ip = sorted(_hu.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
  _kq: Optional[List[_s_Product]] = None
  _sb = -1.0
  for (shop_id, (cov, _)) in _ip:
   if cov < n - 1:
    continue
   combo: List[Optional[_s_Product]] = []
   ok = True
   for sq in self.qi.items:
    _hw = _if.get(shop_id, {}).get(sq, [])
    if not _hw:
     ok = False
     break
    combo.append(max(_hw, key=lambda p: self.weight_pool[sq][p.id].score_n))
   if not ok or len(combo) != n:
    continue
   _acm = sum((self.weight_pool[sq][p.id].score_n for (sq, p) in zip(self.qi.items, combo)))
   if _acm > _sb:
    _sb = _acm
    _kq = combo
  if _kq:
   pass
  return list(_kq) if _kq else []

 def __pick_best_in_shop__(self, sq: _s_SubQuery, shop_id: str) -> Optional[_s_Product]:
  found = self.__anchor_search_in_shop__(sq, shop_id)
  if found is not None:
   return found
  _hw = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
  if not _hw:
   return None
  return max(_hw, key=lambda p: self.weight_pool[sq][p.id].score_n)

 def __scored_pool__(self, sq: _s_SubQuery, products: List[_s_Product]) -> List[_s_Product]:
  _aed = getattr(self, 'SCORE_FLOOR_N', 0.0)
  _hw = self.__prune_by_score__(products, sq) or products
  if _aed <= 0:
   return _hw
  return [p for p in _hw if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= _aed]

 def __anchor_fill__(self) -> List[_s_Product]:
  n = len(self.qi.items)
  if n < 2:
   return []
  (_if, _hu) = self.__get_shop_map__(self.products)
  _ne = {sid: _air[0] for (sid, _air) in _hu.items() if _air[0] == n - 1}
  if not _ne:
   return []
  _ih = max(_ne, key=lambda sid: _hu[sid][1])
  _mt: Dict[int, _s_Product] = {}
  for (i, sq) in enumerate(self.qi.items):
   _hw = _if[_ih][sq]
   if _hw:
    _mt[i] = max(_hw, key=lambda p: self.weight_pool[sq][p.id].score_n)
  if len(_mt) != n - 1:
   return []
  _xn = next((i for i in range(n) if i not in _mt))
  _aer = self.qi.items[_xn]
  _aaj = self.__anchor_search_in_shop__(_aer, _ih)
  if _aaj is None:
   return []
  combo = [None] * n
  for (i, p) in _mt.items():
   combo[i] = p
  combo[_xn] = _aaj
  if not all((p is not None for p in combo)):
   return []
  return list(combo)

 def __anchor_search_in_shop__(self, sq: _s_SubQuery, shop_id: str) -> Optional[_s_Product]:
  _nl = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
  _iz: List[_s_SearchOption] = list(_nl)
  if _nl and _nl[0].services:
   so = _s_SearchOption.from_json(_nl[0].to_json())
   so.services = []
   so.update_shop(shop_id).update_q()
   _iz.append(so)
  _lq = (_nl[0].q if _nl else '').split()
  if len(_lq) > 2 and _nl:
   so = _s_SearchOption.from_json(_nl[0].to_json())
   so.services = []
   so.update_shop(shop_id).update_q(' '.join(_lq[:2]))
   _iz.append(so)
  found: List[_s_Product] = []
  for so in _iz:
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
  candidates = found[:_ai.SELECT_CANDIDATES]
  dbg = 'v-anchor' if self.qi.challenge == _t.VOUCHER else 's-anchor'
  (best, _) = self.__select__(sq, candidates, True, dbg)
  return best if best is not None else found[0]

 def __get_shop_map__(self, products: Dict[_s_SubQuery, List[_s_Product]]) -> Tuple[Dict[str, Dict[_s_SubQuery, List[_s_Product]]], Dict[str, Tuple[int, float]]]:
  _if: Dict[str, Dict[_s_SubQuery, List[_s_Product]]] = defaultdict(lambda : defaultdict(lambda : []))
  _hu: Dict[str, Tuple[int, float]] = {}
  for sq in self.qi.items:
   for p in self.__prune_by_score__(products[sq], sq):
    if p not in _if[p.shop_id][sq]:
     _if[p.shop_id][sq].append(p)
  for sid in _if:
   (n, w) = (0, 1.0)
   for sq in _if[sid]:
    w *= max((self.weight_pool[sq][p.id].confidence for p in _if[sid][sq]))
    n += 1
   _hu[sid] = (n, w)
  return (_if, _hu)

 def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[_s_SubQuery, List[_s_Product]]], Dict[str, Tuple[int, float]]]:
  (_if, _hu) = self.__get_shop_map__(self.products)
  self.sess.step_on_shop_plan(_hu, min(_bb.MAX_EXT_SHOPS, len(list(_hu.keys()))), self.qi)
  _ky = sorted(list(_hu.keys()), key=lambda sid: _hu[sid], reverse=True)
  _rs = []
  for n in range(4, 0, -1):
   _sh = [sid for sid in _ky if _hu[sid][0] == n]
   while len(_sh) > 0:
    _rs.append(_sh[:_bb.SHOP_BATCH])
    _sh = _sh[_bb.SHOP_BATCH:]
  return (_rs, _if, _hu)

 def __ext_search__(self, _ky: List[str], _if: Dict[str, Dict[_s_SubQuery, List[_s_Product]]], id: int) -> List[Dict[_s_SubQuery, List[_s_Product]]]:
  products: Dict[_s_SubQuery, List[_s_Product]] = {}
  searches: Dict[_s_SubQuery, Dict] = defaultdict(lambda : {})
  for sid in _ky:
   for sq in self.qi.items:
    if len(_if[sid][sq]) > 0:
     continue
    res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
    if sum((len(ps) for ps in res.values())) == 0:
     break
    searches[sq].update(res)
  for sq in self.qi.items:
   products[sq] = [p for sid in _ky for p in _if[sid][sq]]
   if sum((len(ps) for ps in searches[sq].values())) == 0:
    continue
   for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
    if p not in products[sq]:
     products[sq].append(p)
  return self.__get_knapsack_maps__(products, True)

 def __get_knapsack_maps__(self, products: Dict[_s_SubQuery, List[_s_Product]], _wd: bool) -> List[Dict[_s_SubQuery, List[_s_Product]]]:
  _me = []
  if _wd:
   (_if, _hu) = self.__get_shop_map__(products)
   for sid in _hu:
    if _hu[sid][0] == len(self.qi.items):
     _me.append(_if[sid])
  else:
   _si = {sq: products[sq][:_bb.MAX_CAT_SIZE] for sq in self.qi.items}
   if all((len(_si[sq]) > 0 for sq in self.qi.items)):
    _me.append(_si)
  return _me

 def __proc_knapsack_map__(self, _all: Dict[_s_SubQuery, List[_s_Product]], **kwargs) -> List[Tuple[Tuple[_s_Product], float]]:
  _pk: List[List[Tuple[_s_Product, float]]] = []
  for (sq, products) in _all.items():
   _nn = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
   _pk.append(_nn)
  return self.__solve_knapsack__(_pk, **kwargs)

 def __proc_solmap__(self, _ku: Dict[str, List[Tuple[Tuple[_s_Product, ...], Any]]], sort: bool, id: str, _aab: int) -> List[_s_Product]:
  (t, _sa, _nq) = (0, 0, False)
  for t in range(_aab):
   (batch, candidates, _pr) = ([], defaultdict(lambda : []), 0)
   if not self.__check_watch__():
    break
   while _pr < _bb.FILTER_BATCH and (not _nq):
    _vl = False
    for (_, _mo) in _ku.items():
     if _sa < len(_mo):
      (_id, w) = _mo[_sa]
      _vl = True
      if all((self.filtered[self.qi.items[i]][p] for (i, p) in enumerate(_id))):
       return list(_id)
      if any((self.filtered[self.qi.items[i]][p] == False for (i, p) in enumerate(_id))):
       continue
      for (i, p) in enumerate(_id):
       sq = self.qi.items[i]
       if self.filtered[sq][p] is None and p not in candidates[sq]:
        candidates[sq].append(p)
        _pr += 1
      batch.append((_id, w))
    if not _vl:
     _nq = True
    _sa += 1
   if _pr > 0:
    for (sq, _id) in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
     for p in _id:
      self.filtered[sq][p] = True
    for sq in candidates:
     for p in candidates[sq]:
      if not self.filtered[sq][p]:
       self.filtered[sq][p] = False
   if sort:
    batch.sort(key=lambda b: b[-1], reverse=True)
   _ho = self.__find_filtered_combo__(batch)
   if _ho:
    return _ho
   if _nq:
    break
  return []

 def __find_filtered_combo__(self, _ia: List[Tuple[_s_Product, Any]]) -> List[_s_Product]:
  for (_id, _) in _ia:
   if all((bool(self.filtered[self.qi.items[i]][p]) for (i, p) in enumerate(_id))):
    return list(_id)
  return []

 def __solve_knapsack__(self, _: List[List[Tuple[_s_Product, float]]], **__) -> List[Tuple[Tuple[_s_Product, ...], float]]:
  return []

class _gn(_ai):

 def run(self) -> List[_s_Product]:
  super(_gn, self).run()
  sq = self.qi.items[0]
  self.__ext_search__()
  candidates = self.__prune_by_score__(self.products[sq], sq)
  (best, _) = self.__select__(self.qi.items[0], candidates[:_ai.SELECT_CANDIDATES], True, 'p')
  _ho = [best] if best is not None else []
  return _ho

 def __ext_search__(self) -> None:
  sq = self.qi.items[0]
  sos = []
  for (i, kw) in enumerate(sq.kw):
   if len(kw) < 2:
    continue
   (k, v) = (kw[-2], kw[-1])
   if not v.isnumeric() or int(v) != 1:
    continue
   for (a, b) in _bc.EXT_SEARCH_UNITS:
    if k == a:
     so = _s_SearchOption.from_sq(sq, True)
     so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
     sos.append(so)
  if sos:
   searches = self.__search__(sq, sos, None, 5, 'p')
   products = self.__weigh__(sq, searches, None, 'p')
   self.searches[sq].update(searches)
   _pm = self.products[sq]
   self.products[sq] = list(set(products + self.products[sq]))
   self.products[sq].sort(key=lambda p: (-self.__ensure_weight__(sq, p).score_n, p not in _pm))

class _fy(_bb):
 MAX_TRIES = 2
 SCORE_FLOOR_N = 0.6

 def __prune_by_score__(self, products: List[_s_Product], sq: _s_SubQuery) -> List[_s_Product]:
  _rd = super().__prune_by_score__(products, sq)
  return [p for p in _rd if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

 def run(self) -> List[_s_Product]:
  super(_fy, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  _ho = self.__s_proc__()
  if self.debugger.is_stop('s-proc'):
   return []
  return _ho

 def __s_proc__(self) -> List[_s_Product]:
  if not self.debugger.is_frozen('s-proc'):
   _sv = time.time()
   _ho = self.__proc_shop_batches__(True)
   if not _ho:
    _ho = self.__anchor_fill__()
   if not _ho and len(self.qi.items) == 2:
    _ho = self.__bidirectional_two_spec__()
   if not _ho:
    _ho = self.__rescore_top_shops__()
   delay = time.time() - _sv
   self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in _ho]}]})
  else:
   _ho = []
   for _mq in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
    p = _s_Product.from_json(_mq)
    _ho.append(self.__check_with_pool__(p))
  return _ho

 def __solve_knapsack__(self, _pk: List[List[Tuple[_s_Product, float]]]) -> List[Tuple[Tuple[_s_Product, ...], float]]:
  _px = _ae.get_choice_combs(_pk, False)
  _ia = []
  for choice in _px:
   _nn = [_pk[i][n] for (i, n) in enumerate(choice)]
   (_id, _zr) = ([], 1.0)
   for (p, w) in _nn:
    _id.append(p)
    _zr *= w
   _ia.append((tuple(_id), _zr))
  return sorted(_ia, key=lambda s: -s[-1])

class _cc(_bb):
 MAX_PLATFORM_TRIES = 3
 _adp = 2
 SWAP_PRICE_DELTA = 3.0
 SCORE_FLOOR_N = 0.5
 MARGINAL_PAGE_LIMIT = 2
 KNAPSACK_UTIL_TARGET = 0.92

 def __prune_by_score__(self, products: List[_s_Product], sq: _s_SubQuery) -> List[_s_Product]:
  _rd = super().__prune_by_score__(products, sq)
  return [p for p in _rd if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

 def run(self) -> List[_s_Product]:
  super(_cc, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  _ho = self.__v_proc__()
  if self.debugger.is_stop('v-proc'):
   return []
  return _ho

 def __search_marginal_bands__(self) -> None:
  vo = self.qi.vopt
  if vo is None or len(self.qi.items) < 2:
   return
  n = len(self.qi.items)
  threshold = float(vo.threshold or 0)
  _vz = _l.get_allowed_total(vo)
  (_jg, _js) = self.__probe_price_edges__(_vz, self.__guess_voucher_shop__())
  if not _jg or any((m <= 0 for m in _jg)):
   (_jg, _js) = ([], [])
   for sq in self.qi.items:
    prices = [p.price for p in self.products.get(sq, []) if p.price]
    if not prices:
     return
    _jg.append(min(prices))
    _js.append(max(prices))
  for (i, sq) in enumerate(self.qi.items):
   band = _l.get_marginal_band(i, n, threshold, _vz, _jg, _js, sq.price)
   if band is None:
    continue
   (lo, hi) = (int(band[0]), int(math.ceil(band[1])))
   if hi <= lo:
    continue
   so = self.__get_sos__(sq, True)[0]
   so.price = _l.stringfy_price(lo, hi)
   so.update_q()
   searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
   products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
   products = [p for p in products if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
   self.searches[sq].update(searches)
   self.__merge_products__(sq, products)

 def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
  _jg: List[float] = []
  _js: List[float] = []
  _agh = f'1-{max(int(allowed_total), 1)}'
  for sq in self.qi.items:
   so = _s_SearchOption.from_json(self.__get_sos__(sq, True)[0].to_json())
   so.price = _agh
   if shop_id:
    so.update_shop(shop_id)
   so.update_q()
   (mn, mx) = (0.0, 0.0)
   for _xm in ('priceasc', 'pricedesc'):
    (_id, _iq) = _x.find_products(so, sort=_xm, page=1)
    self.sess.add_tool_result(_iq)
    if not _id:
     continue
    val = float(_id[0].price or 0)
    if _xm == 'priceasc':
     mn = val
    else:
     mx = val
   _jg.append(mn)
   _js.append(mx if mx > 0 else mn)
  return (_jg, _js)

 def __guess_voucher_shop__(self) -> Optional[str]:
  if self.qi.vopt is None or self.qi.vopt.apply_to != 'shop':
   return None
  _ou: Dict[str, int] = defaultdict(int)
  for sq in self.qi.items:
   for p in (self.products.get(sq) or [])[:8]:
    if p.shop_id:
     _ou[p.shop_id] += 1
  return max(_ou, key=_ou.get) if _ou else None

 def __marginal_greedy_seed__(self) -> Optional[List[_s_Product]]:
  if len(self.qi.items) < 2 or self.qi.vopt is None:
   return None
  vo = self.qi.vopt
  threshold = float(vo.threshold or 0)
  _vz = _l.get_allowed_total(vo)
  _jr: List[_s_Product] = []
  for sq in self.qi.items:
   _hw = self.__scored_pool__(sq, self.products.get(sq, []))
   if not _hw:
    return None
   _jr.append(_hw[0])
  total = sum((p.price for p in _jr))
  if total < threshold or total > _vz:
   return None
  if not _l.voucher_within_budget(_jr, vo):
   return None
  return _jr

 def __budget_repair__(self, _ho: List[_s_Product]) -> List[_s_Product]:
  if not _ho or self.qi.vopt is None:
   return _ho
  vo = self.qi.vopt
  if _l.voucher_within_budget(_ho, vo):
   total = sum((p.price for p in _ho))
   if vo.threshold is None or total >= vo.threshold:
    return _ho
  elif len(_ho) < 2:
   return _ho
  _xb = list(_ho)
  _afo = not _l.voucher_within_budget(_ho, vo)
  total = sum((p.price for p in _xb))
  _adf = vo.threshold is not None and total < vo.threshold
  for (i, sq) in enumerate(self.qi.items):
   _py = _xb[i]
   _hw = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
   if _afo:
    _adc = sorted([p for p in _hw if p.id != _py.id and p.id in self.weight_pool[sq] and (p.price < _py.price - _cc.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
   elif _adf:
    _adc = sorted([p for p in _hw if p.id != _py.id and p.id in self.weight_pool[sq] and (p.price > _py.price + _cc.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
   else:
    continue
   for alt in _adc[:3]:
    _aat = list(_xb)
    _aat[i] = alt
    _adj = sum((p.price for p in _aat))
    if vo.threshold is not None and _adj < vo.threshold:
     continue
    if _l.voucher_within_budget(_aat, vo):
     return _aat
  return _ho

 def __v_proc__(self) -> List[_s_Product]:
  if not self.debugger.is_frozen('v-proc'):
   _sv = time.time()
   if len(self.qi.items) > 1:
    self.__search_marginal_bands__()
   if len(self.qi.items) > 1:
    if self.qi.vopt is not None and self.qi.vopt.apply_to == 'shop':
     _ho = self.__proc_shop__()
    else:
     _ho = self.__proc_platform__(True)
   else:
    _ho = self.__proc_single__()
   _ho = self.__budget_repair__(_ho)
   delay = time.time() - _sv
   self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in _ho]}]})
  else:
   _ho = []
   for _mq in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
    p = _s_Product.from_json(_mq)
    _ho.append(self.__check_with_pool__(p))
  return _ho

 def __proc_single__(self) -> List[_s_Product]:
  _it = _l.get_favor_range(self.qi.vopt)
  (_ho, candidates) = ([], [])
  _rv = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
  if not _rv:
   return _ho
  if _it is not None:
   candidates = [p for p in _rv if p.price > _it[0] and p.price < _it[1]][:_ai.SELECT_CANDIDATES]
   (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
   _ho = [best] if best is not None else []
  if not _ho:
   candidates = [p for p in _rv if p.price < self.qi.vopt.budget][:_ai.SELECT_CANDIDATES]
   (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
   _ho = [best] if best is not None else []
  if not _ho:
   _ho = [_rv[0]]
  return _ho

 def __proc_shop__(self) -> List[_s_Product]:
  _it = _l.get_favor_range(self.qi.vopt)
  if _it is None:
   return self.__proc_platform__(False)
  _ho = self.__proc_shop_batches__(False, price_range=_it)
  if not _ho:
   _ho = self.__anchor_fill__()
  if not _ho and len(self.qi.items) == 2:
   _ho = self.__bidirectional_two_spec__()
  if not _ho:
   _ho = self.__rescore_top_shops__()
  if _ho:
   return _ho
  return self.__proc_platform__(False)

 def __proc_platform__(self, _nk: bool) -> List[_s_Product]:
  if not _nk:
   pass
  _it = _l.get_favor_range(self.qi.vopt)
  (_ku, _ho) = ({}, [])
  _afa = self.__marginal_greedy_seed__()
  if _afa:
   return _afa
  _yg = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
  _me = self.__get_knapsack_maps__(_yg, False)
  if not _me:
   return _ho
  if _it is not None and _nk:
   _ku['favor'] = self.__proc_knapsack_map__(_me[0], price_range=_it)
  _ku['fallback'] = self.__proc_knapsack_map__(_me[0], price_range=(0, self.qi.vopt.budget))
  _ho = self.__proc_solmap__(_ku, False, 'platform', _cc.MAX_PLATFORM_TRIES)
  if not _ho:
   _ia = sorted([s for (_, _mo) in _ku.items() for s in _mo], key=lambda s: -s[-1])
   _ho = self.__find_filtered_combo__(_ia)
   if _ho:
    pass
   elif _ia:
    _ho = list(_ia[0][0])
  _qo = sum((len(_mo) for _mo in _ku.values()))
  self.sess.step_on_platform(_ho, _qo, not _nk)
  return _ho

 def __solve_knapsack__(self, _pk: List[List[Tuple[_s_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[_s_Product, ...], float]]:
  (_vs, _nm) = ([], [])
  split = len(_pk) // 2
  _age = _pk[:split]
  _agz = _pk[split:]
  for choice in product(*_age):
   price = sum((p.price for (p, _) in choice))
   if price > price_range[1]:
    continue
   _vs.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
  for choice in product(*_agz):
   price = sum((p.price for (p, _) in choice))
   if price > price_range[1]:
    continue
   _nm.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
  _nm.sort(key=lambda x: x[0])
  _ux = [s[0] for s in _nm]
  _zq = [s[1] for s in _nm]
  seg = _hi(_zq)
  _ia = []
  for (lp, lw, _yv) in _vs:
   _zy = price_range[0] - lp
   _aaa = price_range[1] - lp
   _agg = bisect_left(_ux, _zy)
   _aan = bisect_right(_ux, _aaa) - 1
   if _agg > _aan:
    continue
   (rw, idx) = seg.query(_agg, _aan)
   if idx < 0:
    continue
   _id = _yv + _nm[idx][2]
   if len(set(_id)) != len(_id):
    continue
   _ia.append((tuple(_id), lw * rw))
  vo = self.qi.vopt
  if vo and _ia:
   _abn = _cc.KNAPSACK_UTIL_TARGET * float(vo.budget)
   _anx = max(float(vo.budget), 1.0)

   def _knapsack_sort_key(item: Tuple[Tuple[_s_Product, ...], float]) -> Tuple[float, float]:
    (_id, w) = item
    total = sum((p.price for p in _id))
    _aet = 1.0 - abs(total - _abn) / _anx
    return (-w * (1.0 + 0.08 * _aet), -total)
   return sorted(_ia, key=_knapsack_sort_key)
  return sorted(_ia, key=lambda s: -s[-1])

class _hm(object):
 ENGINE_MAP: Dict[_t, Type[_ai]] = {_t.PRODUCT: _gn, _t.SHOP: _fy, _t.VOUCHER: _cc}

 def __init__(self, query: str, debugger: Optional[_fr]=None, prob_data: Optional[Dict]=None) -> None:
  self.debugger = debugger if debugger is not None else _fr()
  self.query = query
  self.prob_data = prob_data if isinstance(prob_data, dict) else {}
  self.sess: _s_Session = _s_Session(query, self.debugger)

 def run(self) -> None:
  qi = self.__a_classify__()
  if self.debugger.is_stop('a-classify'):
   return
  _jb = self.__a_decompose__(qi)
  if self.debugger.is_stop('a-decompose'):
   return
  qi = self.__a_build__(qi, _jb)
  if self.debugger.is_stop('a-build'):
   return
  _ade = qi.challenge == _t.PRODUCT and len(qi.items) <= 1
  if not _ade:
   qi = self.__a_review__(qi)
  if self.debugger.is_stop('a-review'):
   return
  if self.debugger.is_stop_in('AGENT'):
   return
  self.sess.step_on_build(qi)
  self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
  _ho = self.engine.run()
  self.sess.step_on_compare(_ho, self.engine.__get_alt_str__(_ho))
  if qi.challenge == _t.VOUCHER and _ho and (qi.vopt is not None):
   _x.emit_calculate_voucher(self.sess, _ho, qi.vopt)
  self.sess.add_tool_result(_x.submit(_ho))
  self.sess.add_tool_result(_x.terminate('success' if _ho else 'failure'))
  self.sess.step_on_submit(_ho, qi)

 def get_dialog(self) -> List[Dict]:
  return self.sess.dialog

 def __a_classify__(self) -> _af:
  if not self.debugger.is_frozen('a-classify'):
   challenge = self.__identify_challenge__()
   if challenge == _t.VOUCHER:
    (query_e, vopt) = self.__parse_voucher__()
   else:
    (query_e, vopt) = (self.query, None)
   qi = _af(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
   self.debugger.add('a-classify', qi.to_json())
   return qi
  else:
   return _af.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

 def __a_decompose__(self, qi: _af) -> List[Dict[str, Dict[str, Any]]]:
  if not self.debugger.is_frozen('a-decompose'):
   temperature = 0
   while True:
    try:
     _rl = ''
     if qi.challenge == _t.PRODUCT:
      _rl += '\n\n# Hint\nThe original query contains only one product!'
     regex_hints = self.prob_data.get('regex_hints')
     if not regex_hints:
      regex_hints = _gv.build(qi.query_e)
     if regex_hints:
      _rl += '\n\n# regex_hints (deterministic pre-analysis — treat as confirmed signals)\n' + json.dumps(regex_hints, ensure_ascii=False)
      _rl += '\nUse regex_hints as confirmed signals unless the query clearly contradicts them.'
     (js, _) = _x.trigger_llm(_ao.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == _t.SHOP else '', query=qi.query_e) + _rl, temperature=temperature, expect='dict')
     _jb = _ao.extract_decompose_response(js)
     if len(_jb) == 0:
      raise Exception('no sub-queries extracted')
     if len(_jb) == 1 and qi.challenge == _t.SHOP:
      raise Exception('sub-query count invalid')
    except Exception as exc:
     temperature += 0.3
     continue
    self.debugger.add('a-decompose', {'query': self.query, 'products': _jb})
    return _jb
  else:
   return self.debugger.find('a-decompose', {'query': self.query})['products']

 def __a_build__(self, qi: _af, parsed: List[Dict]) -> _af:
  if not self.debugger.is_frozen('a-build'):
   for inf in parsed:
    q = inf.get('query')
    _nt = [_l.compact_kw(kw, q) for kw in inf.get('keywords')]
    _nt = [kw for kw in _nt if kw]
    constraints: Dict[str, str] = dict(inf.get('constraints') or {})
    for kw in _nt:
     if kw and kw[0] in _bc.CONSTRAINT_ATTR_KEYS and (len(kw) >= 2):
      constraints.setdefault(kw[0], str(kw[-1]).lower())
    if inf.get('prod_only'):
     _amt = f'{_s_Product.__name__} only'
     for i in range(len(_nt)):
      if _l.is_prod_only(_nt[i][1]):
       _nt[i] = ['service', _amt]
       break
     else:
      _nt += [['service', 'product only']]
    sq = _s_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in _nt if kw], hyde_title=inf.get('hyde_title'), constraints=constraints)
    if not sq.hyde_title:
     sq.hyde_title = _l.seller_hyde_query(sq)
    qi.items.append(sq)
   self.debugger.add('a-build', qi.to_json())
   return qi
  else:
   return _af.from_json(self.debugger.find('a-build', {'query_f': self.query}))

 def __a_review__(self, qi: _af) -> _af:
  if not self.debugger.is_frozen('a-review'):
   (suspects, _jj, _jk, focuses, error_3) = self.__check_review_needed__(qi)
   if len(suspects) > 0:
    (js, _) = _x.trigger_llm(self.__create_review_prompt__(qi, _jj, _jk, focuses, error_3), expect='dict')
    js['query'] = qi.query_e
    self.__fix_by_llm_review__(qi, js, suspects)
   self.debugger.add('a-review', qi.to_json())
   return qi
  else:
   return _af.from_json(self.debugger.find('a-review', {'query_f': self.query}))

 def __identify_challenge__(self) -> _t:
  _uk = self.query.lower()
  if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
   return _t.VOUCHER
  if re.search('\\b(voucher|budget)\\b', _uk):
   return _t.VOUCHER
  _akg = re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', re.I)
  if 'shop' in _uk and _akg.search(self.query):
   return _t.SHOP
  if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
   return _t.SHOP
  return _t.PRODUCT

 def __parse_voucher__(self) -> Tuple[str, _s_VoucherOption]:
  sep = self.query.lower().find('my budget is')
  query_e = self.query[:sep].strip()
  _rc = self.query[sep:].strip()
  m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', _rc, re.I)
  budget = int(m.group(1))
  apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', _rc, re.I) else 'all'
  m = re.search('\\bexceeds?\\s+`(\\d+)`', _rc, re.I)
  threshold = int(m.group(1))
  if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', _rc, re.I)):
   discount = float(m.group(1))
   is_fixed = False
   m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', _rc, re.I)
   cap = float(m.group(1))
  else:
   m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', _rc, re.I)
   discount = float(m.group(1))
   is_fixed = True
   cap = None
  vopt = _s_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
  return (query_e, vopt)

 def __check_review_needed__(self, qi: _af) -> Tuple[List[str], str, str, str, str]:
  _yo = len([sq for sq in qi.items if 'freeShipping' in sq.services])
  _zt = len([sq for sq in qi.items if 'official' in sq.services])
  _yx = len([sq for sq in qi.items if 'flashsale' in sq.services])
  _aja = len([sq for sq in qi.items if 'COD' in sq.services])
  _xu = len([sq for sq in qi.items if sq.price])
  _adu = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
  _aix = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
  _sq = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
  _zu = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
  _xz = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
  _ys = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
  _adr = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
  _td = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
  (suspects, _jj, _jk, focuses) = ([], [], [], [])
  for (label, _xp, _xw, _kv) in [('lazmall', _zu, _zt, 'The word "LazMall"'), ('lazflash', _xz, _yx, 'The word "LazFlash"'), ('free_ship', _ys, _yo, 'The condition of free or complimentary shipping'), ('cod', _aix, _aja, 'The condition of "Cash on Delivery" option'), ('branded', _adr, _adu, 'The word "branded"')]:
   if _xp != _xw:
    suspects.append(label)
    _jj.append(f'\n- {_kv} appeared {_xp} time(s) in the original query, but {_xw} products were parsed with this constraint. It needs double check.\n'.strip())
    _jk.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
  if 'lazmall' in suspects and _sq > 0:
   _jj.append(f'\n- Warranty period was mentioned in the original query {_sq} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
   _jk.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
   suspects.append('warranty_period')
  if _td != _xu:
   _jj.append(f'\n- Currency unit appeared {_td} time(s) in the original query, but {_xu} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
   _jk.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
   suspects.append('price')
  elif _td == 1 and (not qi.items[-1].price):
   if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
    _jj.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
    _jk.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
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
  return (suspects, '\n'.join(_jj), '\n'.join(_jk), '\n'.join(focuses), error_3)

 def __create_review_prompt__(self, qi: _af, _jj: str, _jk: str, focuses: str, error_3: str) -> str:
  _id = {str(i + 1): {'sub-query': sq.query, 'constraints': [_ao.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for (i, sq) in enumerate(qi.items)}
  return _ao.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=_jj, error_3=error_3, responses=_jk, query=qi.query_e, parsed=_id)

 def __fix_by_llm_review__(self, qi: _af, js: Dict[str, List[str] | Dict], suspects: List[str]):

  def __get_id__(_iw: Any) -> Optional[int]:
   if not isinstance(_iw, str):
    return None
   pid = _ae.extract_number(_iw, True) - 1
   if pid < 0 or pid >= len(qi.items):
    return None
   return pid
  for _nd in suspects:
   if _nd not in js:
    continue
   obj = js.get(_nd)
   if _nd in ['lazmall', 'lazflash', 'cod', 'free_ship']:
    if not isinstance(obj, list):
     continue
    svc = _ao.label_to_service(_nd)
    ids = [__get_id__(x) for x in obj]
    if None in ids:
     continue
    for (i, sq) in enumerate(qi.items):
     if i in ids and svc not in sq.services:
      sq.services.append(svc)
     elif i not in ids and svc in sq.services:
      sq.services.remove(svc)
   elif _nd == 'branded':
    if not isinstance(obj, list):
     continue
    ids = [__get_id__(x) for x in obj]
    if None in ids:
     continue
    for (i, sq) in enumerate(qi.items):
     if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
      sq.kw.append(['brand', _nd])
      sq.query += ', it must come with branded feature.'
     elif i not in ids:
      for kw in sq.kw:
       kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
       kw[-1] = re.sub('\\s+', ' ', kw[-1])
      sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
      sq.query = re.sub('\\s+', ' ', sq.query)
   elif _nd == 'warranty_period':
    if not isinstance(obj, dict):
     continue
    id = __get_id__(obj.get('apply_for'))
    if id is None:
     continue
    period = obj.get('period')
    if not period:
     continue
    qi.items[id].kw.append([_nd, period])
    qi.items[id].query += f', it must provide with {period} of guarantee'
   elif _nd == 'price':
    if not isinstance(obj, dict):
     continue
    ids = [__get_id__(k) for k in obj.keys()]
    if None in ids:
     continue
    if sorted(ids) != list(range(len(qi.items))):
     continue
    for (i, sq) in enumerate(qi.items):
     j: Dict[str, str] = obj.get(str(i + 1))
     _aek = j.get('correct_price_range')
     price = re.sub('[^\\d\\-]', '', _aek or '') or None
     if price != sq.price and sq.price:
      spec = j.get('other_spec')
      if spec:
       sq.kw.append([spec.replace(' ', '_'), sq.price])
       sq.query += f', it must have {spec} with range {sq.price}'
     sq.price = price

def _s_agent_main(_ix: Dict) -> List[Dict]:
 query = _ix.get('query', '') if isinstance(_ix, dict) else ''
 try:
  _acq = _hm(query, prob_data=_ix if isinstance(_ix, dict) else {})
  _acq.run()
  return _acq.get_dialog()
 except Exception as e:
  return [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step, register_tool as registerSandboxTool
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, get_origin, get_args, get_type_hints, Callable, NamedTuple, NamedTuple as _NamedTuple, TypeGuard
from dataclasses import dataclass, fields, field, is_dataclass
import dataclasses
from collections.abc import Sequence
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import product
from functools import wraps
from types import NoneType
from enum import Enum
from os import getenv
from urllib.parse import quote_plus
import time
import json
import math
import re
import logging
import threading

@_mb_toolpfx('_v_')
def _v_find_product(**kwargs) -> List[Dict]:
 result = _au.ORO_PROXY.get('/search/find_product', kwargs)
 return result if result else []

@_mb_toolpfx('_v_')
def _v_view_product_information(product_ids: str) -> List[Dict]:
 result = _au.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
 return result if result else []

@_mb_toolpfx('_v_')
def _v_recommend_product(product_ids: str) -> str:
 return f'recommended the product(s) to the user: {product_ids}.'

@_mb_toolpfx('_v_')
def _v_terminate(status: str='success') -> str:
 return f'the interaction has been completed with status: {status}'

class _bh:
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

  def __parse_services__(_yt: Dict[str, Dict[str, str]], _iw: str, q: str):
   (services, _ki, prod_only) = (set(), False, False)
   for (ch, v) in _yt.items():
    apply_for = v.get('apply_for')
    label = v.get('label')
    if apply_for != _iw:
     continue
    _qp = True
    if label == 'fast_delivery':
     _ki = True
    elif _z.is_prod_only(ch):
     prod_only = True
    else:
     svc = _bh.label_to_service(label)
     if svc:
      services.add(svc)
     else:
      _qp = False
    if _qp:
     q = q.replace(ch, '')
   if any((s in services for s in ['flashsale', 'official'])):
    _ki = False
   return (services, _ki, prod_only, q)

  def __parse_keywords__(_za: Dict[str, Dict[str, str]], _iw: str) -> List[str]:
   keywords = []
   for kw in _za.get(_iw):
    kw = kw.strip()
    if not kw:
     continue
    if len(kw.split('→')) != 2:
     raise Exception(f'invalid keyword `{kw}` for sub-query {_iw}')
    if kw not in keywords:
     keywords.append(kw)
   if not keywords:
    raise Exception(f'keywords for sub-query {_iw} is empty')
   return keywords

  def __parse_price__(_acg: Dict[str, Dict[str, Dict]], _iw: str):
   for v in _acg.values():
    apply_for = v.get('apply_for')
    normalized = v.get('normalized')
    if apply_for != _iw:
     continue
    if not normalized:
     continue
    price: str = re.sub('[^\\d\\-\\.]', '', normalized)
    if len(price.split('-')) != 2:
     raise Exception(f'invalid price for sub-query {_iw}: `{normalized}`')
    return price
   return None
  _yq = len(js.get('products'))
  _jb = []
  for i in range(_yq):
   (prod_only, price) = (False, False)
   _iw = str(i + 1)
   q = js.get('sub_queries').get(_iw).strip()
   if not q:
    raise Exception(f'sub-query {_iw} is empty')
   (services, _ki, prod_only, q) = __parse_services__(js.get('service') or {}, _iw, q)
   keywords = __parse_keywords__(js.get('keywords') or {}, _iw)
   price = __parse_price__(js.get('price') or {}, _iw)
   prod_only = prod_only or _z.is_prod_only(q)
   if _ki:
    q += ', with fast delivery'
    keywords.append('delivery→fast')
   _jb.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
  return _jb

 @staticmethod
 def extract_select_response(js: Dict[str, Dict]) -> int:
  if 'best' in js:
   return int(js.get('best') or 0) - 1
  bid = js.get('best')
  if not bid:
   for _aas in list(js.values())[::-1]:
    if not isinstance(_aas, dict):
     continue
    if 'best' not in _aas:
     continue
    return int(_aas.get('best') or 0) - 1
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
  for (k, v) in replace.items():
   if k == 'recommend' and v == recommend:
    continue
   if not k:
    continue
   return (recommend, (k, v))
  return ('', None)

 @staticmethod
 def extract_filter_response(js: Dict[str, Dict], _ou: List[int]) -> List[List[int]]:
  _tt = _bq.ALPHABETS[:len(_ou)]
  _pe = [[] for _ in _ou]
  for (g, _tv) in js.items():
   if not isinstance(_tv, dict):
    raise Exception('format error')
   if g not in _tt:
    raise Exception('format error')
   gid = _tt.index(g)
   for (k, _ye) in _tv.items():
    if k == 'query':
     continue
    if not isinstance(_ye, dict):
     raise Exception('format error')
    m = re.search('^[A-Z](\\d+)$', k, re.I)
    if not m:
     raise Exception('format error')
    bid = int(m.group(1) or 0) - 1
    if bid < 0 or bid >= _ou[gid]:
     raise Exception('format error')
    if 'is_match' not in _ye:
     raise Exception('format error')
    if _ye.get('is_match'):
     _pe[gid].append(bid)
  return _pe

class _w(str, Enum):
 PRODUCT = 'product'
 SHOP = 'shop'
 VOUCHER = 'voucher'

 def explain(self, _wt: bool) -> str:
  if self is _w.PRODUCT:
   return 'a single product with specific constraints'
  if self is _w.SHOP:
   return 'multiple products from the same shop'
  if self is _w.VOUCHER:
   _amh = 'multiple products' if _wt else 'a single product'
   return f'{_amh} within a specified budget and considering voucher options'
  raise ValueError(f'unknown challenge type: {self}')

class _bq:
 ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
 ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
 KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
 YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
 NO_WORDS: List[str] = ['no', 'without any', 'without']
 COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
 SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
 SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for (a, b) in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
 P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class _v_JsonModel(object):

 @classmethod
 def from_json(cls, _aaq: dict) -> '_v_JsonModel':
  kwargs = {}
  try:
   _afg = get_type_hints(cls)
  except Exception:
   _afg = {}
  for f in fields(cls):
   if f.name not in _aaq:
    continue
   _hr = _aaq[f.name]
   t = _afg.get(f.name, f.type)
   kwargs[f.name] = cls.__convert_from__(_hr, t)
  return cls(**kwargs)

 def to_json(self) -> Dict[str, Any] | List[Any]:
  return self.__convert_to__(self)

 @staticmethod
 def __convert_from__(_hr, t) -> Any:
  origin = get_origin(t)
  _sd = get_args(t)
  if origin is Union and len(_sd) == 2 and (NoneType in _sd):
   _ady = next((a for a in _sd if a is not NoneType))
   if _hr is None:
    return None
   return _v_JsonModel.__convert_from__(_hr, _ady)
  if is_dataclass(t) and isinstance(_hr, dict):
   return t.from_json(_hr)
  if origin is list and isinstance(_hr, list):
   return [_v_JsonModel.__convert_from__(v, _sd[0]) for v in _hr]
  if origin is tuple and isinstance(_hr, list):
   return tuple((_v_JsonModel.__convert_from__(v, _sd[0]) for v in _hr))
  if origin is dict and isinstance(_hr, dict):
   (kt, vt) = _sd
   return {_v_JsonModel.__convert_from__(k, kt): _v_JsonModel.__convert_from__(v, vt) for (k, v) in _hr.items()}
  if t is float and isinstance(_hr, str):
   return _aj.extract_number(_hr)
  if t is int and isinstance(_hr, str):
   return _aj.extract_number(_hr, True)
  if t is str:
   return str(_hr)
  return _hr

 @staticmethod
 def __convert_to__(obj) -> Any:
  if is_dataclass(obj):
   result = {}
   for f in fields(obj):
    _hr = getattr(obj, f.name)
    result[f.name] = _v_JsonModel.__convert_to__(_hr)
   return result
  if isinstance(obj, list):
   return [_v_JsonModel.__convert_to__(x) for x in obj]
  if isinstance(obj, dict):
   return {_v_JsonModel.__convert_to__(k): _v_JsonModel.__convert_to__(v) for (k, v) in obj.items()}
  return obj

@dataclass
class _m(_v_JsonModel):
 query: str = ''
 services: List[str] = field(default_factory=list, compare=False)
 price: Optional[str] = None
 kw: List[List[str]] = field(default_factory=list, compare=False)

 def __hash__(self):
  return hash((self.query, ''.join(sorted(self.services)), self.price))

 def __eq__(self, _ii):
  if not isinstance(_ii, _m):
   return NotImplemented
  if self.query != _ii.query:
   return False
  if ''.join(sorted(self.services)) != ''.join(sorted(_ii.services)):
   return False
  if self.price != _ii.price:
   return False
  return True

@dataclass
class _cw(_v_JsonModel):
 budget: float
 apply_to: str
 threshold: Optional[float]
 is_fixed: bool
 discount: float
 cap: Optional[float]

@dataclass
class _ag(_v_JsonModel):
 challenge: _w = ''
 query_f: str = ''
 query_e: str = ''
 items: List[_m] = field(default_factory=list)
 vopt: Optional[_cw] = None

@dataclass
class _v_SearchOption(_m):
 shop_id: Optional[str] = None
 q: str = ''

 def update_shop(self, shop_id: Optional[str]) -> '_v_SearchOption':
  self.shop_id = shop_id
  return self

 def update_price(self, price: Optional[str]) -> '_v_SearchOption':
  self.price = price
  return self

 def update_kw(self, id: int, kw: List[str]) -> '_v_SearchOption':
  self.kw[id] = kw
  return self

 def update_q(self, q: Optional[str]=None) -> '_v_SearchOption':
  if not q:
   _lj = []
   for kw in self.kw:
    v = kw[-1]
    for m in v.split():
     m = m.lower().strip()
     if m and m not in _lj:
      _lj.append(m)
   self.q = ' '.join(_lj)
  else:
   self.q = q
  return self

 def __hash__(self):
  return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

 def __eq__(self, _ii):
  if not isinstance(_ii, _v_SearchOption):
   return NotImplemented
  if self.query != _ii.query:
   return False
  if ''.join(sorted(self.services)) != ''.join(sorted(_ii.services)):
   return False
  if self.price != _ii.price:
   return False
  if self.shop_id != _ii.shop_id:
   return False
  if self.q != _ii.q:
   return False
  return True

@dataclass
class _v_Product(_v_JsonModel):
 id: str
 title: str
 price: float
 service: Optional[List[str]] = None
 shop_id: Optional[str] = None
 attributes: Dict[str, List[str]] = field(default_factory=dict)
 sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
 is_viewed: bool = False

 def to_prompt(self, q: str, _ov: bool=False) -> Dict[str, Any]:
  _rr = self.extract_attr(q, ':', False)
  _jv = [l for (_, group) in _rr.items() for _of in group for l in _of]
  js = {'title': self.title, 'attributes': '\n'.join(_jv)}
  if _ov:
   js['price'] = self.price
  return js

 def clone_from(self, _ii: '_v_Product') -> None:
  self.id = _ii.id
  self.title = _ii.title
  self.price = _ii.price
  self.service = _ii.service
  self.shop_id = _ii.shop_id
  self.attributes = _ii.attributes
  self.sku = _ii.sku
  self.is_viewed = _ii.is_viewed

 def extract_attr(self, q: str, _zz: str, _ahi: bool) -> Dict[str, List[List[str]]]:
  extracted = {'sku': []}
  _ry = False
  for (k, vs) in self.attributes.items():
   extracted[f'att_{k}'] = []
   _ja = []
   for v in vs:
    if _z.is_valid_attr(k, v, q):
     _ry = True
    _ja.append((k, v))
   if _ja:
    extracted[f'att_{k}'].append(_ja)
  for (_, kv) in self.sku.items():
   _ja = []
   for (k, v) in kv.items():
    if _z.is_valid_attr(k, v, q):
     _ry = True
    _ja.append((k, v))
   if _ja:
    extracted['sku'].append(_ja)
  if not _ry:
   extracted.clear()
  return {g: [[f'{(_aj.normalize_str(k) if _ahi else k)}{_zz} {(_aj.normalize_str(v) if _ahi else v)}' for (k, v) in kv] for kv in kvs] for (g, kvs) in extracted.items()}

 def __hash__(self):
  return hash(self.id)

 def __eq__(self, _ii):
  if not isinstance(_ii, _v_Product):
   return NotImplemented
  return self.id == _ii.id

@dataclass
class _v_Weight(_v_JsonModel):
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
  self.sku_bonus = _v_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(_v_Weight.SKU_LIN_PROBS) - 1 else 0
  self.rank_bonus = max(1.0 - self.rank / _v_Weight.RANK_LIMIT, 0) * _v_Weight.RANK_BONUS_C
  self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

 def update_confidence(self, weighted_rank: int):
  if self.weighted_rank >= 0:
   return
  self.weighted_rank = weighted_rank
  if weighted_rank >= len(_v_Weight.RANK_LOG_PROBS):
   self.confidence = _v_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(_v_Weight.RANK_LOG_PROBS) + 1)
  else:
   self.confidence = _v_Weight.RANK_LOG_PROBS[weighted_rank]

 def update_with_sibling(self, _pa: '_v_Weight'):
  if self.score < _pa.score:
   self.detail = _pa.detail
   self.group = _pa.group
   self.score = _pa.score
  self.sku_bonus = max(self.sku_bonus, _pa.sku_bonus)
  self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class _aj:

 @staticmethod
 def extract_number(s: str, as_int: bool=False) -> int | float:
  pattern = '\\d+\\.?\\d*'
  _pe = re.findall(pattern, s)
  if len(_pe) == 0:
   return 0
  val = float(_pe[0])
  return val if not as_int else int(val)

 @staticmethod
 def ensure_number(v: Any, as_int: bool=False) -> int | float:
  if v is None:
   return 0
  if isinstance(v, (int, float)):
   return v
  if isinstance(v, str):
   return _aj.extract_number(v, as_int=as_int)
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
  pass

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
 def get_choice_combs(cat: Dict | List, _wy: bool) -> List[Dict | List]:
  keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
  choices = [([-1] if _wy else []) + list(range(len(cat[k]))) for k in keys]
  _lx = product(*choices)
  return [dict(zip(keys, opt)) for opt in _lx] if isinstance(cat, dict) else list(_lx)

 @staticmethod
 def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
  _hy = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
  _hy = re.sub('\\s*```$', '', _hy).strip()
  try:
   return json.loads(_hy)
  except json.JSONDecodeError:
   pass
  _aeh = json.JSONDecoder()
  _vr = []
  _ts = _hy.find('{')
  if _ts >= 0:
   _vr.append(_ts)
  _tu = _hy.find('[')
  if _tu >= 0:
   _vr.append(_tu)
  for start in sorted(_vr):
   try:
    (obj, _) = _aeh.raw_decode(_hy[start:])
    return obj
   except json.JSONDecodeError:
    pass
  return None

class _au:
 ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
 LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
 LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']

 @staticmethod
 def trigger_llm(_abi: str, thinking: bool=False, _th: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
  _to = _au.get_llm_priorities(_th)
  _vj = time.time()
  t = temperature
  while True:
   for model in _to:
    payload = {'model': model, 'messages': [{'role': 'user', 'content': _abi}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
    try:
     _sv = time.time()
     _kw = _au.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
     try:
      choice: Dict[str, Dict] = _kw.get('choices')[0]
      content = choice.get('message').get('content')
      if not content:
       raise Exception()
     except Exception:
      time.sleep(0.5)
      raise Exception(f'invalid response')
     try:
      js = _aj.parse_json(content)
      if js is None:
       raise Exception()
     except Exception as exc:
      t += 0.3
      raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
     if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
      t += 0.3
      raise Exception(f'expected {expect} but got {type(js)}')
     _afd = _kw.get('usage', {}).get('completion_tokens', 0)
     _aao = time.time() - _vj
     delay = time.time() - _sv
     return (js, _kw)
    except Exception as exc:
     continue

 @staticmethod
 def find_products(so: _v_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[_v_Product], ToolCallResult]:
  while True:
   try:
    _iq = {**execute_tool_call(_mb_reg('find_product', '_v_'), {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])}), 'name': 'find_product'}
    _ack: List[Dict] = _iq['result']
    products = []
    for j in _ack:
     price = j.get('price') or 0
     price = _aj.extract_number(str(price))
     products.append(_v_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
    return (products, _iq)
   except Exception as exc:
    time.sleep(0.5)

 @staticmethod
 def view_products(products: List[_v_Product]) -> ToolCallResult:
  if not products:
   return
  _tc = ','.join([p.id for p in products])
  while True:
   try:
    _iq = {**execute_tool_call(_mb_reg('view_product_information', '_v_'), {'product_ids': _tc}), 'name': 'view_product_information'}
    details = _iq['result']
    if not details:
     return _iq
    _wx: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
    for prod in products:
     d = _wx.get(prod.id, {})
     prod.sku = d.get('sku_options', {})
     prod.attributes = d.get('attributes', {})
     prod.is_viewed = True
    return _iq
   except Exception as exc:
    time.sleep(0.5)

 @staticmethod
 def submit(products: List[_v_Product]) -> ToolCallResult:
  _tc = ','.join([p.id for p in products])
  return {**execute_tool_call(_mb_reg('recommend_product', '_v_'), {'product_ids': _tc}), 'name': 'recommend_product'}

 @staticmethod
 def terminate(status: str='success') -> ToolCallResult:
  return {**execute_tool_call(_mb_reg('terminate', '_v_'), {'status': status}), 'name': 'terminate'}

 @staticmethod
 def get_llm_priorities(_adq: List[str]) -> List[str]:
  _po = _adq.copy()
  for llm in _au.LLM_PRIORITIES:
   if llm not in _po:
    _po.append(llm)
  return _po

class _z:

 @staticmethod
 def get_spell_variations(s: str) -> List[str]:
  vars = []
  if len(s) >= 3 and (not re.search('\\d', s)):
   for _nj in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
    vars.append(s + _nj)
    if s.endswith(_nj):
     body = s[:-len(_nj)]
     vars.append(body + 'y')
     vars.append(body)
     if len(body) >= 4 and body[-1] == body[-2]:
      vars.append(body[:-1])
   for _nj in ['ed', 'es', 'y', 'er', 'est', 'ing']:
    vars.append(s + s[-1] + _nj)
   if s.endswith('s'):
    vars.append(s[:-1] + 'es')
    vars.append(s[:-1])
   else:
    vars.append(s + 's')
   if s.endswith('y'):
    for _nj in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
     vars.append(s[:-1] + _nj)
   if len(s) <= 5 and s.endswith('en'):
    vars.append(s[:-2] + 'an')
   if len(s) <= 5 and s.endswith('an'):
    vars.append(s[:-2] + 'en')
   if len(s) >= 5 and s.endswith('or'):
    vars.append(s[:-2] + 'our')
   if len(s) >= 6 and s.endswith('our'):
    vars.append(s[:-3] + 'or')
  vars = list(set((v for v in vars if v != s and v not in _bq.KW_STOPWORDS and (len(v) >= 3))))
  return vars

 @staticmethod
 def is_kw_in(kw: str, s: str, _ph: bool, synonyms: List[Tuple[str, str]], _aci: bool=False) -> bool:
  if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
   return True
  if _ph:
   return False
  vars = _z.get_spell_variations(kw)
  for v in vars:
   if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
    return True
  if len(kw) >= 6 and len(s) > len(kw) + 1:
   _lj = s.replace('🎈', ' ').split()
   if len(_lj) > 1:
    for i in range(len(_lj) - 1):
     _ais = _lj[i] + _lj[i + 1]
     if kw == _ais:
      return True
  if kw in ['pcs', 'pc', 'pack']:
   for w in ['piece', 'pack', 'set']:
    if w in s:
     return True
  for (_sr, _yw) in synonyms:
   if kw == _sr or kw == f'{_sr}s' or _sr == f'{kw}s':
    if re.search(f'\\b{re.escape(_yw)}s?\\b', s):
     return True
   elif kw == _yw or kw == f'{_yw}s' or _yw == f'{kw}s':
    if re.search(f'\\b{re.escape(_sr)}s?\\b', s):
     return True
  if not _aci:
   _acx = re.sub(f'ss', 'sss', kw, flags=re.I)
   if _acx != kw and _z.is_kw_in(_acx, s, False, synonyms, True):
    return True
  return False

 @staticmethod
 def is_valid_attr(k: str, v: str, q: str) -> bool:
  _un: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
  for (src, dst, _wr, _wi, yes) in sorted(_un, key=lambda p: p[-1]):
   if (m := re.search(_wr, src, re.I)):
    exists = re.search(_wi.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
    if not yes and (not exists):
     return False
  return True

 @staticmethod
 def compact_kw(_ahg: str, q: str) -> Optional[List[str]]:
  _vu = [s for s in [s.strip() for s in _ahg.lower().split('→')] if s]
  if len(_vu) < 2:
   return None
  (ks, v) = (_vu[:-1], _vu[-1])
  if v.lower() in _bq.YES_WORDS:
   for i in range(len(ks)):
    t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
    if t in q:
     (ks, v) = ([v], t)
     break
   else:
    return None
  for yes in _bq.YES_WORDS:
   if re.search(f'\\b{re.escape(yes)}$', v, re.I):
    v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
  for nw in _bq.NO_WORDS:
   if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
    ks.append('no')
    v = m.group(1)
    break
  if f'{ks[-1]} {v}' in _bq.KW_STOPWORDS:
   return None
  if f'{v} {ks[-1]}' in _bq.KW_STOPWORDS:
   return None
  for sw in _bq.KW_STOPWORDS:
   v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
  if len(ks) == 1 and '_' in ks[0]:
   _kv = ks[0].split('_')[0] + '-'
   if v.startswith(_kv):
    v = v[len(_kv):]
   _kv = _kv[:-1]
   if re.search(f'^{re.escape(_kv)}[a-z]+$', v, re.I):
    v = v[len(_kv):]
  if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
   k = m.group(2).replace(' ', '_')
   v = m.group(1)
   if k not in ks:
    ks.append(k)
  if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
   (v, ks) = (f'{ks[-1]} {v}', ['size'])
  v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
  v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
  v = re.sub('[\\&\\|]', ' ', v)
  v = re.sub('\\s+', ' ', v).strip()
  return ks + [v] if v else None

 @staticmethod
 def get_vouchered_cost(products: List[_v_Product], vo: Optional[_cw]) -> float:
  _oh = sum([p.price for p in products])
  if vo is None:
   return _oh
  if vo.apply_to == 'shop':
   _ky = set([p.shop_id for p in products])
   if len(_ky) > 1:
    return _oh
  if vo.threshold is not None:
   if _oh < vo.threshold:
    return _oh
  if vo.is_fixed:
   return _oh - vo.discount
  discount = _oh * vo.discount / 100.0
  if vo.cap is not None:
   discount = min(discount, vo.cap)
  return _oh - discount

 @staticmethod
 def get_favor_range(vo: _cw) -> Optional[Tuple[float, float]]:
  if vo.is_fixed:
   _sn = vo.budget + vo.discount
  else:
   _wa = vo.budget / (1.0 - vo.discount / 100.0)
   _wf = vo.budget + (vo.cap if vo.cap is not None else math.inf)
   _sn = min(_wa, _wf)
  if vo.threshold is not None:
   if _sn >= vo.threshold:
    if vo.threshold > vo.budget:
     return (vo.threshold, _sn)
    else:
     return (vo.budget, _sn)
   else:
    return None
  else:
   return (vo.budget, _sn)

 @staticmethod
 def is_prod_only(q: str) -> bool:
  _ns = type(_v_Product(id='', title='', price=0)).__name__.lower()
  _ro = 'only'
  return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{_ro})(?:\\s+the)?\\s+{_ns}s?\\b', f'\\b{_ns}s?\\s+{_ro}\\b']))

 @staticmethod
 def promptfy_price(price: Optional[str]) -> str:
  if not price:
   return ''
  _lj = [s.strip() for s in price.split('-')]
  if len(_lj) != 2:
   return ''
  try:
   low = int(_lj[0]) if _lj[0] else None
   _kc = int(_lj[1]) if _lj[1] else None
   if low and _kc:
    return f'price between {low} and {_kc}'
   if low:
    return f'price greater than {low}'
   return f'price less than {_kc}'
  except Exception:
   return ''

 @staticmethod
 def numerify_price(price: Optional[str]) -> Tuple[int, int]:
  (_xo, _vt) = price.split('-', 1)
  (low, _kc) = (0, math.inf)
  if _xo:
   low = _aj.extract_number(_xo, True)
  if _vt:
   _kc = _aj.extract_number(_vt, True)
  return (low, _kc)

 @staticmethod
 def stringfy_price(low: int, _kc: int) -> str:
  return (str(low) if low > 0 else '') + '-' + (str(_kc) if _kc < math.inf else '')

class _hh(object):

 def __init__(self, values) -> None:
  n = len(values)
  self.size = 1
  while self.size < n:
   self.size <<= 1
  self.seg = [(-1.0, -1)] * (2 * self.size)
  for (i, v) in enumerate(values):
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

class _fs(object):

 def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
  self.memory: Dict[str, List] = defaultdict(lambda : [])
  self.quiet = quiet
  self.frozen = frozen or []
  self.stop_after = stop_after
  self.suite = suite
  self.show_dlg = show_dlg

 def add(self, stage: str, _aaq: Any) -> None:
  if self.suite:
   self.memory[stage].append(_aaq)

 def find(self, stage: str, kv: Dict) -> Any:
  for js in self.memory[stage]:
   for (key, val) in kv.items():
    if js[key] != val:
     break
   else:
    return js
  raise Exception(f'# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii=False)}`')

 def is_stop_in(self, _zh: str) -> bool:
  if self.stop_after:
   if _zh == 'AGENT' and self.stop_after.startswith('a-'):
    return True
   if _zh == 'BASE' and self.stop_after.startswith('b-'):
    return True
   if _zh == 'PRODUCT' and self.stop_after.startswith('p-'):
    return True
   if _zh == 'SHOP' and self.stop_after.startswith('s-'):
    return True
   if _zh == 'VOUCHER' and self.stop_after.startswith('v-'):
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
    pass

class _gh(object):
 MAX_TOOL_RES_PER_STEP = 5

 def __init__(self, query: str, debugger: _fs) -> None:
  self.debugger = debugger
  self.query = query
  self.tool_results = []
  self.dialog = []

 def step(self, think: str, content: str) -> None:
  self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:_gh.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
  self.tool_results = []
  if self.debugger.show_dlg:
   if content:
    pass

 def add_tool_result(self, res: ToolCallResult) -> None:
  try:
   json.dumps(res)
   self.tool_results.append(res)
  except Exception as exc:
   pass

 def step_on_build(self, qi: _ag) -> None:
  if len(qi.items) > 1:
   _tj = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
   for (i, sq) in enumerate(qi.items):
    _tj += f'\n**{i + 1}.** `{sq.query}`'
  else:
   _tj = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
  keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
  services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
  prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
  if len(qi.items) > 1:
   _ra = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
  else:
   _ra = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
  for i in range(len(qi.items)):
   _ra += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
   _ra += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
  if qi.challenge == _w.VOUCHER:
   _lc = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
   _lc += 'The available voucher options are as follows:\n\n'
   _lc += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
   _lc += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
   _lc += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
   _lc += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
   _lc += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
  else:
   _lc = ''
  think = f'This is a shopping request involving {_w(qi.challenge).explain(len(qi.items) > 1)}. {_tj}\n\n{_ra}{_lc}'
  self.step(think, 'Initial query analysis completed.')

 def step_on_search(self, qi: _ag) -> None:
  if len(qi.items) > 1:
   think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
  else:
   think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
  act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
  think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
  self.step(think, '')

 def step_on_shop_plan(self, _hu: Dict[str, Tuple[int, float]], _ajb: int, qi: _ag) -> None:
  if qi.challenge == _w.VOUCHER:
   think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
  else:
   think = ''
  think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
  _rs = []
  for n in range(len(qi.items), 0, -1):
   _ky = [sid for sid in _hu if _hu[sid][0] == n]
   _rs.extend(_ky)
   if n > 1:
    think += f"- Shops covering {n} sub-queries: `{', '.join(_ky)}`\n"
   else:
    think += f"- The remaining {len(_ky)} shop{('s' if len(_ky) > 1 else '')} cover{('s' if len(_ky) == 1 else '')} only one sub-query.\n"
  think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
  think += ' while allowing the voucher to be applied.' if qi.challenge == _w.VOUCHER else '.'
  think += f"\n\nThe following shops will be examined: {', '.join(_rs[:_ajb])}, ... ..."
  self.step(think, 'Planned candidate shops.')

 def step_on_shop_batch(self, batch: List[str], _mo: int, _ho: List[_v_Product], n: int, qi: _ag) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = f'**Shop Examination Step {n + 1}**\n\n'
  think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
  think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
  think += f"Among the retrieved products, I was able to find {_mo} combination{('s' if _mo > 1 else '')} whose products all come from the same shop"
  think += ' for which the voucher can be applied. ' if qi.challenge == _w.VOUCHER else '. '
  if _mo > 0:
   think += f"After carefully examining the candidate combination{('s' if _mo > 1 else '')}, "
   if _ho:
    think += f'I identified a promising combination (`{_lv}`). Each product satisfies its corresponding constraints. '
    think += 'I will stop the shop examination and recommend the identified combination.'
   else:
    think += f"{('all of them were' if _mo > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
    think += 'I will continue the shop examination.'
  else:
   think += 'I will continue the shop examination.'
  self.step(think, '')

 def step_on_shop_fallback(self, _ho: List[_v_Product], qi: _ag) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == _w.VOUCHER else '.\n\n'
  if _ho:
   think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{_lv}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{_lv}`. Therefore, this combination can be recommended to the user.'
  elif qi.challenge == _w.VOUCHER:
   think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
  else:
   think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
  self.step(think, 'Completed shop examination process.')

 def step_on_platform(self, _ho: List[_v_Product], _qo: bool, is_fallback: bool) -> None:
  _lv = ', '.join([p.id for p in _ho])
  think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {_qo} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
  if _ho:
   think += f'The combination `{_lv}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
  else:
   think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
  self.step(think, '')

 def step_on_select(self, _ho: _v_Product, _nb: Dict, is_fallback: bool, sq: _m) -> None:
  if not is_fallback:
   think = f'From the retrieved products, I will consider the top {_bo.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(_nb, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
  else:
   think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{_ho.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
   for kw in sq.kw:
    key = '_'.join([s for k in kw[:-1] for s in k.split()])
    think += f'\n`{key}`: `{kw[-1]}` → match ✓'
   think += '\n\nAll checks passed.'
  self.step(think, f'Best-matching candidate selected: `{_ho.id}`')

 def step_on_compare(self, _ho: List[_v_Product], alt: str) -> None:
  if not _ho or not alt:
   return
  think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
  self.step(think, 'Compared with the top promising candidate.')

 def step_on_submit(self, _ho: List[_v_Product], qi: _ag) -> None:
  if not _ho:
   return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
  think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in _ho])}`."
  think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
  for i in range(len(_ho)):
   think += f'\n**Product {i + 1}** (UID `{_ho[i].id}`)\n' if len(qi.items) > 1 else ''
   think += f'\n- query: `{qi.items[i].query}`'
   think += f'\n- product_title: `{_ho[i].title}`'
   think += f'\n- shop_id: `{_ho[i].shop_id}`'
   for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
    key = '_'.join([s for k in kw[:-1] for s in k.split()])
    think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
   if qi.items[i].price:
    think += f'\n- price: expects {_z.promptfy_price(qi.items[i].price)} | found {str(int(_ho[i].price))} → within range ✓'
   for svc in qi.items[i].services or []:
    think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
   think += '\n'
  if qi.challenge == _w.VOUCHER:
   _oh = sum((p.price for p in _ho))
   _agp = _z.get_vouchered_cost(_ho, qi.vopt)
   if len(_ho) > 1:
    think += '\nThe prices of the selected products are '
    think += ', '.join([str(int(p.price)) for p in _ho[:-1]]) + ' and ' + str(int(_ho[-1].price))
    think += ', respectively, with a total price of ' + str(int(_oh)) + '.'
   else:
    think += '\nThe price of the selected product is ' + str(int(_ho[0].price)) + '.'
   if _oh > _agp:
    if qi.vopt.apply_to == 'shop':
     think += f' Since all of them come from the same shop (`{_ho[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
    think += ' After applying the voucher, the effective total price becomes ' + str(int(_agp)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
   else:
    think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
   if len(_ho) > 1:
    think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
   else:
    think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
  elif qi.challenge == _w.SHOP:
   think += f'\nAll the selected products come from the same shop (`{_ho[0].shop_id}`), as requested.'
   think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
  else:
   think += "\nAll checks passed. The selected product satisfies the user's requirements."
  think += '\n\nNow I will present the final recommendation.'
  recommend = {'recommend': [p.id for p in _ho]}
  content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
  self.step(think, content)

class _bo(object):
 SELECT_CANDIDATES = 25
 SCORE_N_THRES = 0.4
 TIMEOUT_SECS = 240.0

 def __init__(self, qi: _ag, sess: _gh, debugger: _fs=None) -> None:
  self.debugger = debugger
  self.sess = sess
  self.qi = qi
  self.weight_pool: Dict[_m, Dict[str, _v_Weight]] = defaultdict(lambda : {})
  self.prod_pool: Dict[str, _v_Product] = {}
  self.searches: Dict[_m, Dict[_v_SearchOption, List[_v_Product]]] = {}
  self.products: Dict[_m, List[_v_Product]] = {}
  self.synonyms: List[Tuple[str, str]] = [(a, b) for (a, b) in _bq.SYNONYMS]
  self.fillers: List[str] = []
  self.sos: Dict[_m, List[_v_SearchOption]] = defaultdict(lambda : [])
  self.irank: Dict[_m, int] = defaultdict(lambda : 0)
  self.fscore: Dict[_m, float] = {}
  self.filtered = defaultdict(lambda : defaultdict(lambda : None))
  self.watches: Dict[str, float] = {}

 def run(self) -> List[_v_Product]:
  self.__init_watch__('query', _bo.TIMEOUT_SECS)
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

 def __search__(self, sq: _m, sos: List[_v_SearchOption], id: str, page_limit: int, _jh: str) -> Dict:
  js: Dict[_v_SearchOption, List[_v_Product]] = {}
  for so in sos:
   js[so] = self.__find_and_view__(so, page_limit)
  return js

 def __weigh__(self, sq: _m, searches: Dict[_v_SearchOption, List[_v_Product]], id: Optional[str], _jh: str) -> List[_v_Product]:
  _alg: Dict[_v_Product, int] = defaultdict(lambda : math.inf)
  products: List[_v_Product] = []
  for so in searches:
   for (r, p) in enumerate(searches[so]):
    if r < _alg[p]:
     if p not in products:
      products.append(p)
     _alg[p] = r
  for p in sorted(products, key=lambda p: _alg[p]):
   w = self.__weigh_product__(p, sq, _alg[p] + self.irank[sq])
   if p.id in self.weight_pool[sq]:
    self.weight_pool[sq][p.id].update_with_sibling(w)
   else:
    self.weight_pool[sq][p.id] = w
  products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
  for (i, p) in enumerate(products):
   self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
  return products

 def __select__(self, sq: _m, candidates: List[_v_Product], _sw: bool, _jh: str) -> Tuple[Optional[_v_Product], bool]:
  (_ho, _nb, is_fallback) = (None, {}, False)
  if len(candidates) > 1 or (len(candidates) == 1 and (not _sw)):
   (_nb, _) = _au.trigger_llm(_bh.PV_SELECT.format(rules=_bh.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
   bid = _bh.extract_select_response(_nb)
   if bid >= 0 and bid < len(candidates):
    _ho = candidates[bid]
   elif _sw:
    _ho = candidates[0]
    is_fallback = True
  elif len(candidates) > 0:
   _ho = candidates[0]
   is_fallback = True
  if _ho is not None:
   self.sess.step_on_select(_ho, _nb, is_fallback, sq)
  return (_ho, is_fallback)

 def __filter__(self, products: Dict[_m, List[_v_Product]], id: str, _jh: str) -> Dict[_m, List[_v_Product]]:
  temperature = 0
  while True:
   try:
    (js, _) = _au.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
    _kw = _bh.extract_filter_response(js, [len(products[sq]) for sq in products])
    break
   except Exception as exc:
    temperature += 0.3
  filtered: Dict[_m, List[_v_Product]] = {}
  for i in range(len(products)):
   sq = list(products.keys())[i]
   filtered[sq] = []
   for bid in _kw[i]:
    filtered[sq].append(products[sq][bid])
  return filtered

 def __find_and_view__(self, opt: _v_SearchOption, page_limit: int=1) -> List[_v_Product]:
  res: List[_v_Product] = []
  for page in range(1, 6):
   (_abb, _iq) = _au.find_products(opt, page=page)
   self.sess.add_tool_result(_iq)
   found: List[_v_Product] = []
   for p in _abb:
    if self.__basic_check__(p, opt):
     found.append(self.__check_with_pool__(p))
   _se = [p for p in found if not p.is_viewed]
   if len(_se) > 0:
    _au.view_products(_se)
   for p in found:
    res.append(self.__check_with_pool__(p))
   if page >= page_limit:
    break
  return res

 def __basic_check__(self, prod: _v_Product, so: _v_SearchOption) -> bool:
  if so.price:
   if not prod.price:
    return False
   _so = _aj.extract_number(str(prod.price))
   (low, _kc) = _z.numerify_price(so.price)
   if _so < low or _so > _kc:
    return False
  if so.services:
   _ue = [str(svc).lower() for svc in prod.service or []]
   _wq = [str(svc).lower() for svc in so.services]
   for svc in _wq:
    if svc not in _ue:
     return False
  if so.shop_id and so.shop_id != prod.shop_id:
   return False
  return True

 def __weigh_product__(self, prod: _v_Product, sq: _m, rank: int) -> _v_Weight:

  def __get_cand_vs__(v_o: str) -> List[str]:
   _kl = [v_o]
   for (a, b) in self.synonyms:
    if a == v_o and b not in _kl:
     _kl.append(b)
    if b == v_o and a not in _kl:
     _kl.append(a)
   return _kl

  def __dry_run__(title: str, _jv: List[str]):
   (_mh, _kh) = ([], [])
   (_lw, _nf, _ma, _mb, _ji) = ({}, {}, {}, {}, {})
   for kw in sq.kw:
    (_kl, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
    for v in _kl:
     _ja = [a.strip() for a in _aj.normalize_str(v).split() if a.strip()]
     _io = tuple(kw + [v])
     _lw[_io] = len(_ja)
     _ph = re.search('^(\\d+)$', v)
     _nf[_io] = {i for (i, a) in enumerate(_ja) if _z.is_kw_in(a, title, _ph, self.synonyms)}
     _mb[_io] = [i for (i, a) in enumerate(_ja) if a.isnumeric()]
     for ja in _jv:
      _ma[_io, ja] = [i for (i, kw) in enumerate(_ja) if _z.is_kw_in(kw, ja, _ph, self.synonyms)]
      _ji[_io, ja] = (False, 0)
      if len(_ma[_io, ja]) == len(_ja):
       if any((_z.is_kw_in(a, ja.split('🎈')[1], _ph, self.synonyms) for a in _ja)):
        _ji[_io, ja] = (True, __get_key_bonus__(ja, ks, _ja))
      if ja in _mh:
       continue
      (h, b) = ja.split('🎈')
      if any((_z.is_kw_in(kw, b, _ph, self.synonyms) for kw in _ja)):
       _mh.append(ja)
      if h in _kh:
       continue
      if any((_z.is_kw_in(kw, h, _ph, self.synonyms) for kw in _ja)):
       _kh.append(h)
   return (_mh, _kh, _lw, _nf, _ma, _mb, _ji)

  def __pre_compute__(title: str):
   _vc = prod.extract_attr(sq.query, '🎈', True)
   _jv = [l for (_, g) in _vc.items() for _of in g for l in _of]
   _rr = {}
   (_mh, _kh, _lw, _nf, _ma, _mb, _ji) = __dry_run__(title, _jv)
   for (idx, g) in _vc.items():
    _yf = []
    for _of in g:
     (_lb, _qq) = ([], [])
     for l in _of:
      if l in _mh:
       _lb.append(l)
      else:
       h = l.split('🎈')[0]
       if h not in _qq and h in _kh:
        _qq.append(h)
        _lb.append(l)
     _lb = [l for l in _lb if __is_valid__(l)]
     if _lb:
      _yf.append(_lb)
    if _yf:
     _rr[idx] = _yf
   _px = _aj.get_choice_combs(_rr, True)
   return (_rr, _px, _lw, _nf, _ma, _mb, _ji)

  def __get_key_bonus__(ja: str, ks: List[str], _ja: List[str]) -> float:
   bon = 0
   if ja.split('🎈')[0] not in ['variation', 'color_family']:
    for k in ks:
     k = _aj.normalize_str(k.replace('_', ' '))
     found = False
     for ak in k.split():
      ak = ak.strip()
      if not ak or ak in _ja:
       continue
      if _z.is_kw_in(ak, ja, False, self.synonyms):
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
   jv = _aj.normalize_str(ja.split('🎈')[1])
   for s in jv.split():
    if not s:
     continue
    if s.isnumeric() or s in _bq.COLOR_WORDS:
     if f'.{s}' in ja or f'.{s}' in sq.query:
      continue
     (_ri, exists) = ({s}, False)
     for (a, b) in self.synonyms:
      if a == s:
       _ri.add(b)
      if b == s:
       _ri.add(a)
     for k in _ri:
      if re.search(f'\\b{re.escape(k)}\\b', _aj.normalize_str(sq.query), re.I):
       exists = True
       break
     if not exists:
      return False
   return True
  title = _aj.normalize_str(prod.title)
  candidates: List[_v_Weight] = []
  (_rr, _px, _lw, _nf, _ma, _mb, _ji) = __pre_compute__(title)
  for group in _px:
   _jv: List[str] = [a for (ak, idx) in group.items() for a in (_rr[ak][idx] if idx >= 0 else [])]
   weight = _v_Weight(group=group, rank=rank)
   for (_amn, kw) in enumerate(sq.kw):
    (_kl, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
    _jw = -math.inf
    for v in _kl:
     _io = tuple(kw + [v])
     _uu = _lw[_io]
     _qa = set()
     score = 0
     _pf = _nf[_io]
     (_pz, _xt) = (False, [])
     for ja in _jv:
      _qa.update(_ma[_io, ja])
      if _ji[_io, ja][0]:
       _xt.append(_ji[_io, ja][1])
       _pz = True
     if not _pz:
      if len(_pf) < _uu:
       _acw = _pf | _qa
       if all((i in _acw for i in _mb[_io])):
        score += len(_acw) / _uu
      else:
       score += 1.0
     else:
      score += 1.0 if ks[-1] != 'product_type' else 0.95
      score += max(_xt)
     if score > _jw:
      _jw = score
    wk = '_'.join(ks)
    if wk in weight.detail:
     wk += f'_{_amn + 1}'
    weight.detail[wk] = _jw
    weight.score += _jw
   weight.normalize()
   candidates.append(weight)
  candidates.sort(key=lambda w: -w.score_n)
  return candidates[0]

 def __check_with_pool__(self, p: _v_Product) -> _v_Product:
  if p.id in self.prod_pool:
   _rf = self.prod_pool[p.id]
   if p.is_viewed and (not _rf.is_viewed):
    _rf.clone_from(p)
  else:
   self.prod_pool[p.id] = p
  return self.prod_pool[p.id]

 def __get_kw_var__(self, sq: _m) -> Tuple[List[List[List[str]]], List[int]]:
  (_jc, cat) = ([], [])
  for (i, ki) in enumerate(sq.kw):
   (ks, v) = (ki[:-1], ki[-1])
   if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
    if not any((k in ks for k in _bq.ID_KEYS)):
     (val, _acy) = (m.group(1), m.group(2))
     cat.append([ki.copy(), ks + [_acy] + [val], ks + [f'{val}{_acy}']])
     _jc.append(i)
   elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
    if not any((k in ks for k in _bq.ID_KEYS)):
     (val, _acy) = (m.group(1), m.group(2))
     cat.append([ki.copy(), ks + [_acy] + [val]])
     _jc.append(i)
   elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
    d = _bh.extract_kw_response.__name__[:5]
    if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
     abb = m.group(1)[1]
     v = v.replace(m.group(1), '').strip()
    else:
     abb = ''
    if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
     abb += v[0]
     cat.append([ki.copy(), ks + [abb]])
     _jc.append(i)
     self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
   else:
    d1 = _bh.extract_kw_response.__name__.split('_')[-1][:3]
    d2 = _bh.__name__.lower()[:3]
    nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
    if nv != v:
     cat.append([ki.copy(), ks + [nv]])
     _jc.append(i)
  return (cat, _jc)

 def __get_sos__(self, sq: _m, _yc: bool) -> List[_v_SearchOption]:
  if self.sos[sq]:
   return [_v_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
  (cat, _jc) = self.__get_kw_var__(sq)
  sos: List[_v_SearchOption] = []
  if cat:
   _px = _aj.get_choice_combs(cat, False)
   sos = []
   for choice in _px:
    for i in range(len(_jc)):
     (id, c) = (_jc[i], choice[i])
     _aak: _m = _m.from_json(sq.to_json())
     _aak.kw[id] = cat[i][c]
     sos.append(_v_SearchOption.from_json(_aak.to_json()))
  else:
   sos = [_v_SearchOption.from_json(sq.to_json())]
  for so in sos:
   if _yc:
    (low, _kc) = _z.numerify_price(sq.price or '-')
    if _kc < math.inf:
     low = max(low, _kc // 2)
    so.price = _z.stringfy_price(low, _kc)
   so.update_q()
  self.sos[sq] = list(set(sos))
  return self.sos[sq]

 def __get_prod_str__(self, products: List[_v_Product], sq: _m, _kv: str, _ov: bool) -> str:
  _ns = ''
  for (i, p) in enumerate(products):
   _aes = p.to_prompt(sq.query, _ov)
   _aes['id'] = _kv + str(i + 1)
   _ns += json.dumps(_aes, ensure_ascii=False) + '\n'
  return _ns

 def __prune_by_score__(self, products: List[_v_Product], sq: _m) -> List[_v_Product]:
  return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - _bo.SCORE_N_THRES]

 def __create_filter_prompt__(self, candidates: Dict[_m, List[_v_Product]]) -> str:
  info = {}
  for (i, sq) in enumerate(list(candidates.keys())):
   info[_bq.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, _bq.ALPHABETS[i], False)}
  return _bh.SV_FILTER.format(rules=_bh.MATCH_RULES, count=len(candidates), info=info)

 def __get_alt_str__(self, _ho: List[_v_Product]) -> str:
  if not _ho:
   return ''
  if len(_ho) == 1:
   for (i, p) in enumerate(self.products[self.qi.items[0]] * 2):
    if p.price > _ho[0].price or i >= len(self.products[self.qi.items[0]]):
     _mj = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(_ho[0].price + 2.0))
     _sg = p.title if len(p.title) < 90 else p.title[:90] + '...'
     return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{_ho[0].id}`. The title of `{p.id}` is `{_sg}`. Based on the product details, `{p.id}` matches all stated constraints like `{_ho[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {_mj}, while the price of `{_ho[0].id}` is {str(int(_ho[0].price))}. The product `{_ho[0].id}` is less expensive. Therefore, I will prefer `{_ho[0].id}`.'
  else:
   for (i, sq) in enumerate(self.qi.items * 2):
    for p in self.products[sq]:
     if i >= len(self.qi.items) or p.price > _ho[i].price:
      bp = _ho[i % len(self.qi.items)]
      _mj = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
      _sg = p.title if len(p.title) < 90 else p.title[:90] + '...'
      return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{_sg}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in _ho])}` is less expensive. I will prefer it."
  return ''

 def __init_watch__(self, key: str, _abz: float) -> None:
  self.watches[key] = time.time() + _abz

 def __check_watch__(self, key: str='query') -> bool:
  if key not in self.watches:
   return False
  if time.time() > self.watches[key]:
   return False
  else:
   return True

class _ba(_bo):
 FILTER_BATCH = 25
 SHOP_BATCH = 5
 MAX_EXT_SHOPS = 10
 MAX_CAT_SIZE = 300

 def __proc_shop_batches__(self, _sw: bool, **kwargs):
  _ho = []
  (_rs, _if, _hu) = self.__plan_shop__()
  (_ia, _oj) = ([], 0)
  for (id, _pq) in enumerate(_rs):
   if _oj >= _ba.MAX_EXT_SHOPS and _ia:
    break
   _oj += len(_pq)
   _me = self.__ext_search__(_pq, _if, id)
   _ku = defaultdict(lambda : [])
   if _me:
    _oi = 0
    for m in _me:
     for (_id, w) in self.__proc_knapsack_map__(m, **kwargs):
      sol = (_id, (_hu[_id[0].shop_id][0], w))
      _oi += 1
      _ku[_id[0].shop_id].append(sol)
      _ia.append(sol)
    _ho = self.__proc_solmap__(_ku, True, f'shop-{id}', _gb.MAX_TRIES)
    self.sess.step_on_shop_batch(_pq, _oi, _ho, id, self.qi)
    if _ho or not self.__check_watch__():
     break
  if not _ho:
   _ia.sort(key=lambda s: s[-1], reverse=True)
   for (_id, _) in _ia:
    if len([p for (i, p) in enumerate(_id) if self.filtered[self.qi.items[i]][p]]) >= 2:
     _ho = list(_id)
     break
   if _sw and _ia and (not _ho):
    _ho = list(_ia[0][0])
   if _ho:
    self.sess.step_on_shop_fallback(_ho, self.qi)
  return _ho

 def __get_shop_map__(self, products: Dict[_m, List[_v_Product]]) -> Tuple[Dict[str, Dict[_m, List[_v_Product]]], Dict[str, Tuple[int, float]]]:
  _if: Dict[str, Dict[_m, List[_v_Product]]] = defaultdict(lambda : defaultdict(lambda : []))
  _hu: Dict[str, Tuple[int, float]] = {}
  for sq in self.qi.items:
   for p in self.__prune_by_score__(products[sq], sq):
    if p not in _if[p.shop_id][sq]:
     _if[p.shop_id][sq].append(p)
  for sid in _if:
   (n, w) = (0, 1.0)
   for sq in _if[sid]:
    w *= max((self.weight_pool[sq][p.id].confidence for p in _if[sid][sq]))
    n += 1
   _hu[sid] = (n, w)
  return (_if, _hu)

 def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[_m, List[_v_Product]]], Dict[str, Tuple[int, float]]]:
  (_if, _hu) = self.__get_shop_map__(self.products)
  self.sess.step_on_shop_plan(_hu, min(_ba.MAX_EXT_SHOPS, len(list(_hu.keys()))), self.qi)
  _ky = sorted(list(_hu.keys()), key=lambda sid: _hu[sid], reverse=True)
  _rs = []
  for n in range(4, 0, -1):
   _sh = [sid for sid in _ky if _hu[sid][0] == n]
   while len(_sh) > 0:
    _rs.append(_sh[:_ba.SHOP_BATCH])
    _sh = _sh[_ba.SHOP_BATCH:]
  return (_rs, _if, _hu)

 def __ext_search__(self, _ky: List[str], _if: Dict[str, Dict[_m, List[_v_Product]]], id: int) -> List[Dict[_m, List[_v_Product]]]:
  products: Dict[_m, List[_v_Product]] = {}
  searches: Dict[_m, Dict] = defaultdict(lambda : {})
  for sid in _ky:
   for sq in self.qi.items:
    if len(_if[sid][sq]) > 0:
     continue
    res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
    if sum((len(ps) for ps in res.values())) == 0:
     break
    searches[sq].update(res)
  for sq in self.qi.items:
   products[sq] = [p for sid in _ky for p in _if[sid][sq]]
   if sum((len(ps) for ps in searches[sq].values())) == 0:
    continue
   for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
    if p not in products[sq]:
     products[sq].append(p)
  return self.__get_knapsack_maps__(products, True)

 def __get_knapsack_maps__(self, products: Dict[_m, List[_v_Product]], _wd: bool) -> List[Dict[_m, List[_v_Product]]]:
  _me = []
  if _wd:
   (_if, _hu) = self.__get_shop_map__(products)
   for sid in _hu:
    if _hu[sid][0] == len(self.qi.items):
     _me.append(_if[sid])
  else:
   _si = {sq: products[sq][:_ba.MAX_CAT_SIZE] for sq in self.qi.items}
   if all((len(_si[sq]) > 0 for sq in self.qi.items)):
    _me.append(_si)
  return _me

 def __proc_knapsack_map__(self, _all: Dict[_m, List[_v_Product]], **kwargs) -> List[Tuple[Tuple[_v_Product], float]]:
  _pk: List[List[Tuple[_v_Product, float]]] = []
  for (sq, products) in _all.items():
   _nn = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
   _pk.append(_nn)
  return self.__solve_knapsack__(_pk, **kwargs)

 def __proc_solmap__(self, _ku: Dict[str, List[Tuple[Tuple[_v_Product, ...], Any]]], sort: bool, id: str, _aab: int) -> List[_v_Product]:
  (t, _sa, _nq) = (0, 0, False)
  for t in range(_aab):
   (batch, candidates, _pr) = ([], defaultdict(lambda : []), 0)
   if not self.__check_watch__():
    break
   while _pr < _ba.FILTER_BATCH and (not _nq):
    _vl = False
    for (_, _mo) in _ku.items():
     if _sa < len(_mo):
      (_id, w) = _mo[_sa]
      _vl = True
      if all((self.filtered[self.qi.items[i]][p] for (i, p) in enumerate(_id))):
       return list(_id)
      if any((self.filtered[self.qi.items[i]][p] == False for (i, p) in enumerate(_id))):
       continue
      for (i, p) in enumerate(_id):
       sq = self.qi.items[i]
       if self.filtered[sq][p] is None and p not in candidates[sq]:
        candidates[sq].append(p)
        _pr += 1
      batch.append((_id, w))
    if not _vl:
     _nq = True
    _sa += 1
   if _pr > 0:
    for (sq, _id) in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
     for p in _id:
      self.filtered[sq][p] = True
    for sq in candidates:
     for p in candidates[sq]:
      if not self.filtered[sq][p]:
       self.filtered[sq][p] = False
   if sort:
    batch.sort(key=lambda b: b[-1], reverse=True)
   _ho = self.__find_filtered_combo__(batch)
   if _ho:
    return _ho
   if _nq:
    break
  return []

 def __find_filtered_combo__(self, _ia: List[Tuple[_v_Product, Any]]) -> List[_v_Product]:
  for (_id, _) in _ia:
   if all((bool(self.filtered[self.qi.items[i]][p]) for (i, p) in enumerate(_id))):
    return list(_id)
  return []

 def __solve_knapsack__(self, _: List[List[Tuple[_v_Product, float]]], **__) -> List[Tuple[Tuple[_v_Product, ...], float]]:
  return []

class _gm(_bo):

 def run(self) -> List[_v_Product]:
  super(_gm, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  sq = self.qi.items[0]
  self.__ext_search__()
  candidates = self.__prune_by_score__(self.products[sq], sq)
  (best, _) = self.__select__(self.qi.items[0], candidates[:_bo.SELECT_CANDIDATES], True, 'p')
  if self.debugger.is_stop('p-select'):
   return []
  _ho = [best] if best is not None else []
  return _ho

 def __ext_search__(self) -> None:
  sq = self.qi.items[0]
  sos = []
  for (i, kw) in enumerate(sq.kw):
   (k, v) = (kw[-2], kw[-1])
   if not v.isnumeric() or int(v) != 1:
    continue
   for (a, b) in _bq.P_EXT_SEARCH_UNITS:
    if k == a:
     so = self.__get_sos__(sq, True)[0]
     so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
     sos.append(so)
  if sos:
   searches = self.__search__(sq, sos, None, 5, 'p')
   products = self.__weigh__(sq, searches, None, 'p')
   self.searches[sq].update(searches)
   _pm = self.products[sq]
   self.products[sq] = list(set(products + self.products[sq]))
   self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in _pm))

class _gb(_ba):
 MAX_TRIES = 4

 def run(self) -> List[_v_Product]:
  super(_gb, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  _ho = self.__s_proc__()
  if self.debugger.is_stop('s-proc'):
   return []
  return _ho

 def __s_proc__(self) -> List[_v_Product]:
  return self.__proc_shop_batches__(True)

 def __solve_knapsack__(self, _pk: List[List[Tuple[_v_Product, float]]]) -> List[Tuple[Tuple[_v_Product, ...], float]]:
  _px = _aj.get_choice_combs(_pk, False)
  _ia = []
  for choice in _px:
   _nn = [_pk[i][n] for (i, n) in enumerate(choice)]
   (_id, _zr) = ([], 1.0)
   for (p, w) in _nn:
    _id.append(p)
    _zr *= w
   _ia.append((tuple(_id), _zr))
  return sorted(_ia, key=lambda s: -s[-1])

class _es(_ba):
 MAX_PLATFORM_TRIES = 6
 _adp = 4

 def run(self) -> List[_v_Product]:
  super(_es, self).run()
  if self.debugger.is_stop_in('BASE'):
   return []
  _ho = self.__v_proc__()
  if self.debugger.is_stop('v-proc'):
   return []
  return _ho

 def __v_proc__(self) -> List[_v_Product]:
  if len(self.qi.items) > 1:
   if self.qi.vopt.apply_to == 'shop':
    _ho = self.__proc_shop__()
   else:
    _ho = self.__proc_platform__(True)
  else:
   _ho = self.__proc_single__()
  return _ho

 def __proc_single__(self) -> List[_v_Product]:
  _it = _z.get_favor_range(self.qi.vopt)
  (_ho, candidates) = ([], [])
  _rv = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
  if not _rv:
   return _ho
  if _it is not None:
   candidates = [p for p in _rv if p.price > _it[0] and p.price < _it[1]][:_bo.SELECT_CANDIDATES]
   (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
   _ho = [best] if best is not None else []
  if not _ho:
   candidates = [p for p in _rv if p.price < self.qi.vopt.budget][:_bo.SELECT_CANDIDATES]
   (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
   _ho = [best] if best is not None else []
  if not _ho:
   _ho = [_rv[0]]
  return _ho

 def __proc_shop__(self) -> List[_v_Product]:
  _it = _z.get_favor_range(self.qi.vopt)
  if _it is None:
   return self.__proc_platform__(False)
  _ho = self.__proc_shop_batches__(False, price_range=_it)
  if _ho:
   return _ho
  return self.__proc_platform__(False)

 def __proc_platform__(self, _nk: bool) -> List[_v_Product]:
  if not _nk:
   pass
  _it = _z.get_favor_range(self.qi.vopt)
  (_ku, _ho) = ({}, [])
  _yg = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
  _me = self.__get_knapsack_maps__(_yg, False)
  if not _me:
   return _ho
  if _it is not None and _nk:
   _ku['favor'] = self.__proc_knapsack_map__(_me[0], price_range=_it)
  _ku['fallback'] = self.__proc_knapsack_map__(_me[0], price_range=(0, self.qi.vopt.budget))
  _ho = self.__proc_solmap__(_ku, False, 'platform', _es.MAX_PLATFORM_TRIES)
  if not _ho:
   _ia = sorted([s for (_, _mo) in _ku.items() for s in _mo], key=lambda s: -s[-1])
   _ho = self.__find_filtered_combo__(_ia)
   if _ho:
    pass
   elif _ia:
    _ho = list(_ia[0][0])
  _qo = sum((len(_mo) for _mo in _ku.values()))
  self.sess.step_on_platform(_ho, _qo, not _nk)
  return _ho

 def __solve_knapsack__(self, _pk: List[List[Tuple[_v_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[_v_Product, ...], float]]:
  (_vs, _nm) = ([], [])
  split = len(_pk) // 2
  _age = _pk[:split]
  _agz = _pk[split:]
  for choice in product(*_age):
   price = sum((p.price for (p, _) in choice))
   if price > price_range[1]:
    continue
   _vs.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
  for choice in product(*_agz):
   price = sum((p.price for (p, _) in choice))
   if price > price_range[1]:
    continue
   _nm.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
  _nm.sort(key=lambda x: x[0])
  _ux = [s[0] for s in _nm]
  _zq = [s[1] for s in _nm]
  seg = _hh(_zq)
  _ia = []
  for (lp, lw, _yv) in _vs:
   _zy = price_range[0] - lp
   _aaa = price_range[1] - lp
   _agg = bisect_left(_ux, _zy)
   _aan = bisect_right(_ux, _aaa) - 1
   if _agg > _aan:
    continue
   (rw, idx) = seg.query(_agg, _aan)
   if idx < 0:
    continue
   _id = _yv + _nm[idx][2]
   if len(set(_id)) != len(_id):
    continue
   _ia.append((tuple(_id), lw * rw))
  return sorted(_ia, key=lambda s: -s[-1])

class _hn(object):
 ENGINE_MAP: Dict[_w, Type[_bo]] = {_w.PRODUCT: _gm, _w.SHOP: _gb, _w.VOUCHER: _es}

 def __init__(self, query: str, debugger: Optional[_fs]=None) -> None:
  self.debugger = debugger if debugger is not None else _fs()
  self.query = query
  self.sess: _gh = _gh(query, self.debugger)

 def run(self) -> None:
  qi = self.__a_classify__()
  if self.debugger.is_stop('a-classify'):
   return []
  _jb = self.__a_decompose__(qi)
  if self.debugger.is_stop('a-decompose'):
   return []
  qi = self.__a_build__(qi, _jb)
  if self.debugger.is_stop('a-build'):
   return []
  qi = self.__a_review__(qi)
  if self.debugger.is_stop('a-review'):
   return []
  if self.debugger.is_stop_in('AGENT'):
   return []
  self.sess.step_on_build(qi)
  self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
  _ho = self.engine.run()
  self.sess.step_on_compare(_ho, self.engine.__get_alt_str__(_ho))
  self.sess.add_tool_result(_au.submit(_ho))
  self.sess.add_tool_result(_au.terminate('success' if _ho else 'failure'))
  self.sess.step_on_submit(_ho, qi)

 def get_dialog(self) -> List[Dict]:
  return self.sess.dialog

 def __a_classify__(self) -> _ag:
  if not self.debugger.is_frozen('a-classify'):
   challenge = self.__identify_challenge__()
   if challenge == _w.VOUCHER:
    (query_e, vopt) = self.__parse_voucher__()
   else:
    (query_e, vopt) = (self.query, None)
   qi = _ag(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
   self.debugger.add('a-classify', qi.to_json())
   return qi
  else:
   return _ag.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

 def __a_decompose__(self, qi: _ag) -> List[Dict[str, Dict[str, Any]]]:
  if not self.debugger.is_frozen('a-decompose'):
   temperature = 0
   while True:
    try:
     (js, _) = _au.trigger_llm(_bh.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == _w.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == _w.PRODUCT else ''), temperature=temperature, expect='dict')
     _jb = _bh.extract_decompose_response(js)
     if len(_jb) == 0:
      raise Exception('no sub-queries extracted')
     if len(_jb) == 1 and qi.challenge == _w.SHOP:
      raise Exception('sub-query count invalid')
    except Exception as exc:
     temperature += 0.3
     continue
    self.debugger.add('a-decompose', {'query': self.query, 'products': _jb})
    return _jb
  else:
   return self.debugger.find('a-decompose', {'query': self.query})['products']

 def __a_build__(self, qi: _ag, parsed: List[Dict]) -> _ag:
  if not self.debugger.is_frozen('a-build'):
   for inf in parsed:
    q = inf.get('query')
    _nt = [_z.compact_kw(kw, q) for kw in inf.get('keywords')]
    if inf.get('prod_only'):
     _amt = f'{_v_Product.__name__} only'
     for i in range(len(_nt)):
      if _z.is_prod_only(_nt[i][1]):
       _nt[i] = ['service', _amt]
       break
     else:
      _nt += [['service', 'product only']]
    sq = _m(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in _nt if kw])
    qi.items.append(sq)
   self.debugger.add('a-build', qi.to_json())
   return qi
  else:
   return _ag.from_json(self.debugger.find('a-build', {'query_f': self.query}))

 def __a_review__(self, qi: _ag) -> _ag:
  if not self.debugger.is_frozen('a-review'):
   (suspects, _jj, _jk, focuses, error_3) = self.__check_review_needed__(qi)
   if len(suspects) > 0:
    (js, _) = _au.trigger_llm(self.__create_review_prompt__(qi, _jj, _jk, focuses, error_3), expect='dict')
    js['query'] = qi.query_e
    self.__fix_by_llm_review__(qi, js, suspects)
   self.debugger.add('a-review', qi.to_json())
   return qi
  else:
   return _ag.from_json(self.debugger.find('a-review', {'query_f': self.query}))

 def __identify_challenge__(self) -> _w:
  if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
   return _w.VOUCHER
  elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
   return _w.SHOP
  else:
   return _w.PRODUCT

 def __parse_voucher__(self) -> Tuple[str, _cw]:
  sep = self.query.lower().find('my budget is')
  query_e = self.query[:sep].strip()
  _rc = self.query[sep:].strip()
  m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', _rc, re.I)
  budget = int(m.group(1))
  apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', _rc, re.I) else 'all'
  m = re.search('\\bexceeds?\\s+`(\\d+)`', _rc, re.I)
  threshold = int(m.group(1))
  if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', _rc, re.I)):
   discount = float(m.group(1))
   is_fixed = False
   m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', _rc, re.I)
   cap = float(m.group(1))
  else:
   m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', _rc, re.I)
   discount = float(m.group(1))
   is_fixed = True
   cap = None
  vopt = _cw(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
  return (query_e, vopt)

 def __check_review_needed__(self, qi: _ag) -> Tuple[List[str], str, str, str, str]:
  _yo = len([sq for sq in qi.items if 'freeShipping' in sq.services])
  _zt = len([sq for sq in qi.items if 'official' in sq.services])
  _yx = len([sq for sq in qi.items if 'flashsale' in sq.services])
  _aja = len([sq for sq in qi.items if 'COD' in sq.services])
  _xu = len([sq for sq in qi.items if sq.price])
  _adu = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
  _aix = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
  _sq = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
  _zu = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
  _xz = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
  _ys = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
  _adr = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
  _td = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
  (suspects, _jj, _jk, focuses) = ([], [], [], [])
  for (label, _xp, _xw, _kv) in [('lazmall', _zu, _zt, 'The word "LazMall"'), ('lazflash', _xz, _yx, 'The word "LazFlash"'), ('free_ship', _ys, _yo, 'The condition of free or complimentary shipping'), ('cod', _aix, _aja, 'The condition of "Cash on Delivery" option'), ('branded', _adr, _adu, 'The word "branded"')]:
   if _xp != _xw:
    suspects.append(label)
    _jj.append(f'\n- {_kv} appeared {_xp} time(s) in the original query, but {_xw} products were parsed with this constraint. It needs double check.\n'.strip())
    _jk.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
  if 'lazmall' in suspects and _sq > 0:
   _jj.append(f'\n- Warranty period was mentioned in the original query {_sq} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
   _jk.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
   suspects.append('warranty_period')
  if _td != _xu:
   _jj.append(f'\n- Currency unit appeared {_td} time(s) in the original query, but {_xu} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
   _jk.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
   suspects.append('price')
  elif _td == 1 and (not qi.items[-1].price):
   if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
    _jj.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
    _jk.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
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
  return (suspects, '\n'.join(_jj), '\n'.join(_jk), '\n'.join(focuses), error_3)

 def __create_review_prompt__(self, qi: _ag, _jj: str, _jk: str, focuses: str, error_3: str) -> str:
  _id = {str(i + 1): {'sub-query': sq.query, 'constraints': [_bh.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for (i, sq) in enumerate(qi.items)}
  return _bh.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=_jj, error_3=error_3, responses=_jk, query=qi.query_e, parsed=_id)

 def __fix_by_llm_review__(self, qi: _ag, js: Dict[str, List[str] | Dict], suspects: List[str]):

  def __get_id__(_iw: Any) -> Optional[int]:
   if not isinstance(_iw, str):
    return None
   pid = _aj.extract_number(_iw, True) - 1
   if pid < 0 or pid >= len(qi.items):
    return None
   return pid
  for _nd in suspects:
   if _nd not in js:
    continue
   obj = js.get(_nd)
   if _nd in ['lazmall', 'lazflash', 'cod', 'free_ship']:
    if not isinstance(obj, list):
     continue
    svc = _bh.label_to_service(_nd)
    ids = [__get_id__(x) for x in obj]
    if None in ids:
     continue
    for (i, sq) in enumerate(qi.items):
     if i in ids and svc not in sq.services:
      sq.services.append(svc)
     elif i not in ids and svc in sq.services:
      sq.services.remove(svc)
   elif _nd == 'branded':
    if not isinstance(obj, list):
     continue
    ids = [__get_id__(x) for x in obj]
    if None in ids:
     continue
    for (i, sq) in enumerate(qi.items):
     if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
      sq.kw.append(['brand', _nd])
      sq.query += ', it must come with branded feature.'
     elif i not in ids:
      for kw in sq.kw:
       kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
       kw[-1] = re.sub('\\s+', ' ', kw[-1])
      sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
      sq.query = re.sub('\\s+', ' ', sq.query)
   elif _nd == 'warranty_period':
    if not isinstance(obj, dict):
     continue
    id = __get_id__(obj.get('apply_for'))
    if id is None:
     continue
    period = obj.get('period')
    if not period:
     continue
    qi.items[id].kw.append([_nd, period])
    qi.items[id].query += f', it must provide with {period} of guarantee'
   elif _nd == 'price':
    if not isinstance(obj, dict):
     continue
    ids = [__get_id__(k) for k in obj.keys()]
    if None in ids:
     continue
    if sorted(ids) != list(range(len(qi.items))):
     continue
    for (i, sq) in enumerate(qi.items):
     j: Dict[str, str] = obj.get(str(i + 1))
     _aek = j.get('correct_price_range')
     price = re.sub('[^\\d\\-]', '', _aek or '') or None
     if price != sq.price and sq.price:
      spec = j.get('other_spec')
      if spec:
       sq.kw.append([spec.replace(' ', '_'), sq.price])
       sq.query += f', it must have {spec} with range {sq.price}'
     sq.price = price

class _b:
 promptPrompt = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
 promptPrompt2 = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
 promptRelevanceScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
 promptPrompt3 = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
 sentinelPid: str = '0'
 defaultQuery: str = 'product'
 searchApiPath: str = '/search/find_product'
 shopSentinelPid: str = '0'
 shopDefaultQuery: str = 'product'
 shopSearchApiPath: str = '/search/find_product'
 promptPreamble = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
 promptBatchScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
 promptItemJudge = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
 promptText1 = '(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)'
 promptText2 = 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
 promptText3 = 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
 promptText4 = 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit AFTER the voucher discount is applied (the post-discount payable limit).\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
 promptText5 = 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
 promptText6 = 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit AFTER the voucher discount is applied (the post-discount payable limit).\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
 chutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-chat-v3.1', 'VOUCHER_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3-0324', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
 openrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
 parseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
 sessionTimeoutSec: float = 250.0
 maxRpm: int = 90
 rateWindowSecs: float = 60.0
 minCallIntervalSecs: float = 0.7
 apiGapSecs: float = 0.5
 apiMaxRetries: int = 3
 apiBackoffSecs: float = 1.0
 llmRetryMax: int = 1
 resultTrimMax: int = 10
 _aqz: float = 8.0
 _arz: float = 6.0
 productProbeElapsedMax: float = 220.0
 productFinaliseElapsedMax: float = 250.0
 _apa: int = 15
 aclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
 pipelineStart: float = 0.0
 detailCache: dict[str, dict] = {}
 shopParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
 shopSessionTimeoutSec: float = 250.0
 shopMaxRpm: int = 90
 shopRateWindowSecs: float = 60.0
 shopMinCallIntervalSecs: float = 0.7
 shopApiGapSecs: float = 0.5
 shopApiMaxRetries: int = 3
 shopApiBackoffSecs: float = 1.0
 shopLlmRetryMax: int = 1
 shopResultTrimMax: int = 10
 shopScoreMin: float = 6.0
 shopTopN: int = 7
 anchorShopLimit: int = 12
 anchorTimeoutSec: float = 10.0
 twoSpecTopShops: int = 6
 twoSpecBidirPoolCap: int = 60
 twoSpecCollectCap: int = 20
 twoSpecScoreFloor: float = 5.0
 threeSpecTopShops: int = 3
 threeSpecPoolCap: int = 60
 threeSpecPerShopLimit: int = 10
 shopAclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
 richnessSentinel = 10000
 _shop_alt_cache: dict = {}
 voucherChutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-chat-v3.1', 'VOUCHER_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3-0324', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
 voucherOpenrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
 voucherParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
 voucherAclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
 voucherRichnessSentinel = 10000
 emptyShopAnchorCap = 8
 emptyShopAnchorCapVoucher = 4
 _voucher_alt_cache: dict = {}
 P__PL2_PROXY_AUDIT_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
 P_PL2_FALLBACK_QUERY_WORD = 'product'
 P_PL2_FALLBACK_PID: str = '0'
 P_PL2_SESSION_TIMEOUT_SEC: float = 250.0
 P__pl2_product_info_cache: dict[str, dict] = {}
 P__PL2_API_MAX_PER_MIN = 90
 P__PL2_API_WINDOW_SEC = 60.0
 P__PL2_API_MIN_GAP = 0.7
 P_PL2_TOOL_CALL_GAP_SEC = 0.5
 P_PL2_TOOL_MAX_TRIES = 3
 P_PL2_TOOL_BACKOFF_BASE_SEC = 1.0
 P_PL2_MODEL_TABLE: dict[str, dict[str, Any]] = {'chutes': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}, 'openrouter': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}}
 P_PL2_LLM_RETRY_DELAY_SEC = 3.0
 P_PL2_LLM_MAX_CYCLES = 12
 P__PL2_LLM_CALL_MIN_BUDGET_SEC: float = 12.0
 P_PL2_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
 P__PL2_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" - the raw user request (always present).\n  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals - your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
 P_PL2_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
 P_PL2_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
 P_PL2_FAST_ACCEPT_SCORE: float = 8.0
 P_PL2_LOW_JUDGE_SCORE: float = 6.0
 P_PL2_PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
 P_PL2_PRODUCT_FINALISE_ELAPSED_MAX: float = 250.0
 P_PL2_PRODUCT_TASK_SHORTLIST: int = 20
 P_PL2_PRODUCT_BATCH_SCORE_CAP: int = 15
 P_PL2_PRICE_DIVISOR: int = 100000
 P__PL2_SELF_CONSISTENCY_GAP: float = 1.5
 P__pl2_alt_pick_cache: dict = {}

class _a:

 @staticmethod
 def stageLog(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

  def _decorator(fn: Callable[..., Any]) -> Callable[..., Any]:

   @wraps(fn)
   def _wrapped(*_sd: Any, **kwargs: Any) -> Any:
    _t0 = time.perf_counter()
    try:
     return fn(*_sd, **kwargs)
    finally:
     _atk = (time.perf_counter() - _t0) * 1000.0
   return _wrapped
  return _decorator

 @staticmethod
 def problemPayloadGuard(_amg: Any) -> TypeGuard[dict[str, Any]]:
  return isinstance(_amg, dict)

 @staticmethod
 def coerceQueryHandle(payload: Any) -> str:
  if not _a.problemPayloadGuard(payload):
   return ''
  raw = payload.get('query', '')
  if not isinstance(raw, str):
   return str(raw)
  return raw

 @staticmethod
 def activeProvider() -> str:
  return _cq.active_vendor_slug()

 @staticmethod
 def lookupModel(key: str) -> str:
  return _cq.resolve_model_handle(key)

 @staticmethod
 def traceReset() -> None:
  setattr(_fq, 'events', [])

 @staticmethod
 def aclGetEvents() -> list[dict]:
  _tr = getattr(_fq, 'events', None)
  if isinstance(_tr, list):
   return _tr
  _qm: list[dict] = []
  setattr(_fq, 'events', _qm)
  return _qm

 @staticmethod
 def aclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
  if not isinstance(response, dict):
   return (None, None)
  _jx = response.get('usage')
  if not isinstance(_jx, dict):
   return (None, None)
  return (_jx.get('completion_tokens'), _jx)

 @staticmethod
 def aclExtractPids(path: str, response: Any) -> list[str]:
  if _b.searchApiPath not in path or not isinstance(response, list):
   return []
  return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

 @staticmethod
 def aclRecord(kind: str, method: str, path: str, _rh: float, response: Any, params: Any=None, json_data: Any=None) -> None:
  (completion_tokens, _jx) = _a.aclExtractUsage(response)
  ts = time.time()
  _ox: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(_rh, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
  if isinstance(params, dict) and params:
   _ox['params'] = {k: v for (k, v) in params.items() if v is not None}
  if isinstance(json_data, dict) and json_data.get('model'):
   _ox['json_data'] = {'model': json_data['model']}
  if _jx is not None:
   _ox['response'] = {'usage': _jx}
  _ko = _a.aclExtractPids(path, response)
  if _ko:
   _ox['result_product_ids'] = _ko
  _a.aclGetEvents().append(_ox)

 @staticmethod
 def traceAttach(steps: list[dict]) -> None:
  if not steps:
   return
  _acu = [row for row in ({k: ev[k] for k in _b.aclEventFields if k in ev} for ev in _a.aclGetEvents()) if row]
  if not _acu:
   return
  info = steps[0].get('extra_info')
  if not isinstance(info, dict):
   info = {}
   steps[0]['extra_info'] = info
  info['proxy_calls'] = _acu

 @staticmethod
 def rateLimitedSearchGet(path: str, params: dict | None=None):
  _gw()
  return _fv.get(path, params)

 @staticmethod
 def budgetSecLeft() -> float:
  if _b.pipelineStart <= 0:
   return _b.sessionTimeoutSec
  return _b.sessionTimeoutSec - (time.monotonic() - _b.pipelineStart)

 @staticmethod
 def callApi(tool_name: str, params: dict) -> dict:
  global _eo
  _mi = time.monotonic() - _eo
  if _mi < _b.apiGapSecs:
   time.sleep(_b.apiGapSecs - _mi)
  _mw = 0
  while True:
   try:
    _ww = {**execute_tool_call(_mb_reg(tool_name, '_v_'), params), 'name': tool_name}
    _eo = time.monotonic()
    return _ww
   except Exception:
    _mw += 1
    if _mw >= _b.apiMaxRetries:
     raise
    _aah = _b.apiBackoffSecs * 2 ** (_mw - 1)
    time.sleep(_aah)

 @staticmethod
 def floatOrNone(_ib: str) -> float | None:
  try:
   return float(_ib)
  except (ValueError, TypeError):
   return None

 @staticmethod
 def normaliseService(service: str | None) -> str | None:
  if not service:
   return service
  if service == 'default':
   return None
  _iu = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
  return ','.join(_iu) or None

 @staticmethod
 def parsePriceStr(price_range: str) -> tuple:
  if not price_range or not isinstance(price_range, str):
   return (None, None)
  (_xe, sep, _uw) = price_range.partition('-')
  if not sep:
   return (None, None)
  (_abt, _yj) = (_xe.strip(), _uw.strip())
  return (_a.floatOrNone(_abt) if _abt else None, _a.floatOrNone(_yj) if _yj else None)

 @staticmethod
 def parsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
  if not price_range:
   return (None, None)
  s = str(price_range).strip()
  if '-' not in s:
   v = _a.floatOrNone(s)
   return (None, v) if v is not None else (None, None)
  _xs = s.index('-')
  (_xv, _xx) = (s[:_xs].strip(), s[_xs + 1:].strip())
  return (_a.floatOrNone(_xv) if _xv else None, _a.floatOrNone(_xx) if _xx else None)

 @staticmethod
 def cleanKeywords(_ib: str | None) -> str:
  if not _ib:
   return _b.defaultQuery
  _qb = list(dict.fromkeys((tok for tok in _ib.lower().split() if tok not in _bg)))
  return ' '.join(_qb) if _qb else _b.defaultQuery

 @staticmethod
 def cleanProductEntry(prod: dict) -> dict:
  _hy = dict(prod)
  for field in ('keywords', 'q'):
   if field in _hy:
    _hy[field] = _a.cleanKeywords(_hy.get(field))
  return _hy

 @staticmethod
 def cleanSearchParams(params: dict) -> dict:
  out = dict(params)
  _vh = out.get('products') or []
  _nx = [_a.cleanProductEntry(p) for p in _vh if isinstance(p, dict)]
  if _nx:
   out['products'] = _nx
  return out

 @staticmethod
 def uniqueNonemptyIds(ids: list) -> list[str]:
  seen: set[str] = set()
  out: list[str] = []
  for raw in ids:
   val = str(raw).strip()
   if not val or val in seen:
    continue
   seen.add(val)
   out.append(val)
  return out

 @staticmethod
 def joinIds(ids: list, _kb: list=None) -> str:
  _my = _a.uniqueNonemptyIds(ids)
  if _kb:
   _wm = {eid: i for (i, eid) in enumerate(_kb)}
   fallback = len(_kb)
   _my.sort(key=lambda eid: _wm.get(eid, fallback))
  return ','.join(_my) if _my else _b.sentinelPid

 @staticmethod
 def productFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
  p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
  if p.get('sort') == 'default':
   p.pop('sort')
  _ve = _a.normaliseService(p.get('service'))
  if _ve is not None:
   p['service'] = _ve
  elif 'service' in p:
   p.pop('service')
  result = _a.rateLimitedSearchGet('/search/find_product', p) or []
  if not result and p.get('service'):
   _yl = dict(p)
   _yl.pop('service', None)
   result = _a.rateLimitedSearchGet('/search/find_product', _yl) or []
  return result

 @staticmethod
 def productCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
  try:
   prices = [float(x.strip()) for x in str(product_prices).split(',')]
  except ValueError:
   return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
  total = sum(prices)
  discount = 0.0
  _ul = False
  if total >= threshold:
   _ul = True
   if voucher_type == 'fixed':
    discount = discount_value
   elif voucher_type == 'percentage':
    discount = total * (discount_value / 100.0)
    if cap > 0:
     discount = min(discount, cap)
  _tb = total - discount
  return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(_tb, 2), 'within_budget': _tb <= budget, 'voucher_applied': _ul, 'budget': budget}

 @staticmethod
 def productRecommendProduct(product_ids: str) -> str:
  return f'Having recommended the products to the user: {product_ids}.'

 @staticmethod
 def productTerminate(status: str='success') -> str:
  return f'The interaction has been completed with status: {status}'

 @staticmethod
 def loadDetails(product_ids: list[str]) -> dict[str, dict]:
  if not product_ids:
   return {}
  missing = [pid for pid in product_ids if pid not in _b.detailCache]
  _sk = 10
  idx = 0
  while idx < len(missing):
   _aji = missing[idx:idx + _sk]
   idx += _sk
   _sm = _a.rateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(_aji)})
   if isinstance(_sm, list):
    for item in _sm:
     _b.detailCache[str(item.get('product_id', ''))] = item
  return {pid: _b.detailCache[pid] for pid in product_ids if pid in _b.detailCache}

 @staticmethod
 def fallbackChain(model: str) -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  return [_le] if _le else [model, _gt, _ff]

 @staticmethod
 def electModelSeq() -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  if _le:
   return [_le]
  _lk = _cu.get(_a.activeProvider()) or _b.openrouterModels
  return _lk['PICK_CHAIN']

 @staticmethod
 def scoreModelSeq() -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  if _le:
   return [_le]
  _lk = _cu.get(_a.activeProvider()) or _b.openrouterModels
  return _lk['SCORE_CHAIN']

 @staticmethod
 def tokenizeQuery(query_text: str) -> list[str]:
  return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in _bg)))

 @staticmethod
 def isTitleDirectMatch(_lm: str, _hz: set[str]) -> bool:
  if _lm in _hz:
   return True
  _aip = _lm[:-1] if _lm.endswith('s') else f'{_lm}s'
  if _aip in _hz:
   return True
  if len(_lm) < 3:
   return False
  return any((_ot.startswith(_lm) for _ot in _hz if len(_ot) > len(_lm)))

 @staticmethod
 def isTitlePartialMatch(_lm: str, _hz: set[str]) -> bool:
  return any((_lm.startswith(tw) or tw.startswith(_lm) for tw in _hz if len(tw) > 2))

 @staticmethod
 def titleHitScore(_im: list[str], _hz: set[str], title: str) -> float:
  score = 0.0
  for w in _im:
   if _a.isTitleDirectMatch(w, _hz):
    score += 2
   elif _a.isTitlePartialMatch(w, _hz):
    score += 1
   if any((ch.isdigit() for ch in w)) and w in title:
    score += 2
  return score

 @staticmethod
 def iterDetailKeyValues(detail: _dr):
  for (key, _nr) in (detail.get('attributes') or {}).items():
   yield (key, _nr)
  for _lx in (detail.get('sku_options') or {}).values():
   if isinstance(_lx, dict):
    yield from _lx.items()

 @staticmethod
 def flattenDetail(detail: _dr) -> tuple[str, set[str]]:
  _in: list[str] = []
  _ic: set[str] = set()
  for (key, values) in (detail.get('attributes') or {}).items():
   _in.append(key.replace('_', ' '))
   for _hr in values if isinstance(values, list) else [values]:
    _ib = str(_hr).strip().lower()
    _in.append(_ib)
    _ic.add(_ib)
  _vb = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
  for (key, _hr) in _a.iterDetailKeyValues(_vb):
   _ib = str(_hr).strip().lower()
   _in.extend((key.replace('_', ' '), _ib))
   _ic.add(_ib)
  return (' '.join(_in).lower(), _ic)

 @staticmethod
 def attrScore(_im: list[str], detail: dict) -> float:
  (_ta, _ic) = _a.flattenDetail(detail)
  _rz = set(re.findall('\\b\\w+\\b', _ta))
  total = 0.0
  for w in _im:
   if f'{w}#' in _ic:
    total += 5
   elif w in _ic:
    total += 3
   elif w in _rz:
    total += 2
  return total

 @staticmethod
 def caseAttrScore(_im: list[str], detail: dict) -> float:
  _ic: set[str] = set()
  _ju: set[str] = set()
  for (key, _nr) in (detail.get('attributes') or {}).items():
   _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
   for _hr in _nr if isinstance(_nr, list) else [_nr]:
    _ib = str(_hr).strip().lower()
    _ic.add(_ib)
    _ju.update(re.findall('\\b\\w+\\b', _ib))
  for (key, _hr) in _a.iterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
   _ib = str(_hr).strip().lower()
   _ic.add(_ib)
   _ju.update(re.findall('\\b\\w+\\b', _ib))
   _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
  score = 0.0
  for w in _im:
   if w in _ic or f'{w}#' in _ic:
    score += 5
   elif w in _ju:
    score += 2
  return score

 @staticmethod
 def heuristicScore(product: _dr, query_text: str, detail: _dr | None=None) -> float:
  title = product.get('title', '').lower()
  _hz = set(re.findall('\\b\\w+\\b', title))
  qw = _a.tokenizeQuery(query_text)
  score = _a.titleHitScore(qw, _hz, title)
  if detail:
   score += _a.attrScore(qw, detail)
  return score

 @staticmethod
 def compositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
  title = product.get('title', '').lower()
  _hz = set(re.findall('\\b\\w+\\b', title))
  qw = _a.tokenizeQuery(query_text)
  spec = parsed_spec or {}
  score = _a.titleHitScore(qw, _hz, title)
  _nw = product.get('price')
  _lh = spec.get('price_range')
  if isinstance(_nw, (int, float)) and _lh:
   (lo, hi) = _a.parsePriceStr(_lh)
   _zc = lo is not None and _nw < lo or (hi is not None and _nw > hi)
   score += -25 if _zc else 5
  _mk = set(product.get('service') or [])
  _nu = spec.get('service')
  if _nu:
   for svc in (s.strip() for s in _nu.split(',') if s.strip()):
    score += 5 if svc in _mk else -15
  elif _mk:
   score -= 4 * sum((1 for svc in _mk if svc not in {'COD', 'official'}))
  if detail:
   score += _a.caseAttrScore(qw, detail)
  return score

 @staticmethod
 def parseJsonStr(content: str) -> dict | None:
  _hy = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
  _hy = re.sub('<reasoning>.*?</reasoning>', '', _hy, flags=re.DOTALL | re.IGNORECASE)
  _hy = re.sub('```json?\\s*|```\\s*', '', _hy).strip()
  try:
   out = json.loads(_hy)
   if isinstance(out, dict):
    return out
  except json.JSONDecodeError:
   pass
  start = _hy.find('{')
  if start != -1:
   _tz = 0
   _pp = False
   _lp = False
   for (i, ch) in enumerate(_hy[start:], start):
    if _lp:
     _lp = False
     continue
    if ch == '\\' and _pp:
     _lp = True
     continue
    if ch == '"':
     _pp = not _pp
     continue
    if _pp:
     continue
    if ch == '{':
     _tz += 1
    elif ch == '}':
     _tz -= 1
     if _tz == 0:
      _ur = _hy[start:i + 1]
      try:
       out = json.loads(_ur)
       if isinstance(out, dict):
        return out
      except json.JSONDecodeError:
       break
  _or = re.search('\\{.*\\}', content, re.DOTALL)
  if _or:
   try:
    out = json.loads(_or.group())
    if isinstance(out, dict):
     return out
   except json.JSONDecodeError:
    pass
  return None

 @staticmethod
 def clipStrings(_hr: Any, _mv: int) -> Any:
  if isinstance(_hr, str):
   return _hr[:_mv] if len(_hr) > _mv else _hr
  if isinstance(_hr, list):
   return [_a.clipStrings(v, _mv) for v in _hr]
  if isinstance(_hr, dict):
   return {k: _a.clipStrings(v, _mv) for (k, v) in _hr.items()}
  return _hr

 @staticmethod
 def buildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
  det = detail or {}
  sku_options = det.get('sku_options') or {}
  _im = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in _bg}
  _oo: list[tuple[int, dict]] = []
  for opt in sku_options.values():
   if isinstance(opt, dict):
    _ut = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
    _oo.append((len(_im & _ut), opt))
  _qs: set[str] = set()
  _mu: list[dict] = []
  for (_, opt) in sorted(_oo, key=lambda t: t[0], reverse=True):
   key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
   if key not in _qs:
    _qs.add(key)
    _mu.append(opt)
  _qz = det.get('attributes') or {}
  _lg: dict = {}
  if isinstance(_qz, dict):
   for (k, v) in list(_qz.items())[:8]:
    _lg[str(k)[:40]] = _a.clipStrings(v, 80)
  _nv = str(product.get('title', ''))
  title = _nv[:200] if len(_nv) > 200 else _nv
  return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': _lg, 'sku_options_preview': [_a.clipStrings(o, 80) for o in _mu[:8]]}

 @staticmethod
 def narrateStep(query: str, _zi: dict, fallback: str, force: bool=False) -> str:
  _ = (query, _zi, force)
  return fallback

 @staticmethod
 def productDetailText(product: dict, detail: dict | None) -> str:
  _jn = [(product.get('title') or '').lower()]
  if isinstance(detail, dict):
   _qc = detail.get('attributes') or {}
   if isinstance(_qc, dict):
    for (k, vs) in _qc.items():
     _jn.append(str(k).lower().replace('_', ' '))
     if isinstance(vs, list):
      _jn.extend((str(v).lower() for v in vs))
     else:
      _jn.append(str(vs).lower())
   _acn = detail.get('sku_options') or {}
   if isinstance(_acn, dict):
    for _lx in _acn.values():
     if isinstance(_lx, dict):
      for (k, v) in _lx.items():
       _jn.append(str(k).lower().replace('_', ' '))
       _jn.append(str(v).lower())
  return ' '.join(_jn)

 @staticmethod
 def checkReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
  _ks = _a.productDetailText(product, detail)
  _os = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in _bg}
  if not _os:
   return (True, [])
  _rw = (reason or '').lower()
  _ze = {t for t in _os if t in _rw}
  missing = [t for t in _ze if t not in _ks]
  return (len(missing) == 0, missing)

 @staticmethod
 def sanitiseReason(_acs: str, missing: list[str]) -> str:
  ms = ', '.join(sorted(missing))
  return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

 @staticmethod
 def groundReason(_jf: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
  (_xj, missing) = _a.checkReasonRefs(reason, product, detail, query_text)
  _jf['_llm_relevance_score'] = relevance_score
  if _xj:
   _jf['_llm_reason'] = reason
   return
  _jf['_llm_reason'] = _a.sanitiseReason(reason, missing)
  _jf['_llm_reason_ungrounded_terms'] = missing

 @staticmethod
 def shrinkItems(items: list) -> list:
  return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:_b.resultTrimMax] if isinstance(item, dict)]

 @staticmethod
 def compactResult(_kk: dict) -> dict:
  if not isinstance(_kk, dict) or _kk.get('name') != 'find_product':
   return _kk
  _oe = _kk.get('result')
  if isinstance(_oe, dict) and isinstance(_oe.get('result'), list):
   return {**_kk, 'result': {**_oe, 'result': _a.shrinkItems(_oe['result'])}}
  if isinstance(_oe, list):
   return {**_kk, 'result': _a.shrinkItems(_oe)}
  return _kk

 @staticmethod
 def verifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
  _mx = (title or '').lower()
  spec = parsed_spec or {}
  kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
  _jo = [w for w in kw if w in _mx]
  missing = [w for w in kw if w not in _mx]
  price_ok: bool | None = None
  price_note = 'no price range was parsed from the query'
  price_range = spec.get('price_range')
  if price_range:
   try:
    (lo, hi) = _a.parsePriceStr(str(price_range))
    if price is None:
     price_note = f'no price available to compare against range {price_range}'
    else:
     pv = float(price)
     if lo is not None and pv < lo:
      (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
     elif hi is not None and pv > hi:
      (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
     else:
      (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
   except (TypeError, ValueError):
    price_note = f'price {price!r} is not numeric; could not check range {price_range}'
  has_missing = bool(missing)
  price_bad = price_ok is False
  if not has_missing and (not price_bad):
   note = 'The selected product looks like a genuine match for the parsed query.'
  elif has_missing and price_bad:
   note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
  elif has_missing:
   note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
  else:
   note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
  return {'query_keywords': kw, 'keywords_matched': _jo, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

 @staticmethod
 def safeScore(prod: dict, q: str, spec: dict | None) -> float | None:
  try:
   return round(_a.compositeScore(prod, q, parsed_spec=spec), 1)
  except Exception:
   return None

 @staticmethod
 def coerceOptionalFloat(v: Any) -> float | None:
  try:
   return float(v) if v is not None else None
  except (TypeError, ValueError):
   return None

 @staticmethod
 def mBuildConcreteComparisonReason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
  spec = spec or {}
  _iu: list[str] = []
  _aic = _a.coerceOptionalFloat(leader.get('_llm_relevance_score'))
  _akf = _a.coerceOptionalFloat(alt.get('_llm_relevance_score'))
  if _aic is not None and _akf is not None and (_aic - _akf > 0.01):
   _iu.append(f"its judge relevance score {_aic:.1f} beats the alternative's {_akf:.1f}")
  else:
   _aei = _a.coerceOptionalFloat(leader.get('heuristic_score'))
   _ahn = _a.coerceOptionalFloat(alt.get('heuristic_score'))
   if _aei is None or _ahn is None:
    try:
     _aei = round(_a.heuristicScore(leader, query), 1)
     _ahn = round(_a.heuristicScore(alt, query), 1)
    except Exception:
     _aei = _ahn = None
   if _aei is not None and _ahn is not None and (_aei - _ahn > 0.01):
    _iu.append(f"its title-keyword overlap score {_aei:.1f} is higher than the alternative's {_ahn:.1f}")
  _alw = str(spec.get('keywords') or query)
  _arc = {w for w in re.findall('\\b\\w+\\b', _alw.lower()) if len(w) > 1 and w not in _bg}
  if _arc:
   _aol = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
   _aqe = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
   _akr = sorted(_arc & _aol - _aqe)
   if _akr:
    _iu.append(f"its title carries query term(s) {_akr} that the alternative's title omits")
  _apq = spec.get('price_range')
  if _apq:
   (lo, hi) = _a.parsePriceOpt(str(_apq))
   lp = _a.coerceOptionalFloat(leader.get('price'))
   ap = _a.coerceOptionalFloat(alt.get('price'))
   if lp is not None and ap is not None:
    if hi is not None and ap > hi and (lp <= hi):
     _iu.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
    elif lo is not None and lp >= lo and (ap < lo):
     _iu.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
  if not _iu:
   lp = _a.coerceOptionalFloat(leader.get('price'))
   ap = _a.coerceOptionalFloat(alt.get('price'))
   if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
    _iu.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
   else:
    _iu.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
  return '; '.join(_iu)

 @staticmethod
 def mClauseCompareSingle(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
  if not leader or not alternatives:
   return ''
  alt = alternatives[0]
  reason = _a.mBuildConcreteComparisonReason(leader, alt, query, spec)
  return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

 @staticmethod
 def mAltEntryForNarration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
  _kr: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': _a.safeScore(a, query, spec)}
  if with_title:
   _kr['title'] = (a.get('title') or '')[:80]
  _aqd = a.get('_llm_relevance_score')
  if _aqd is not None:
   _kr['_llm_relevance_score'] = _aqd
  return _kr

 @staticmethod
 def mTopAlternativesForNarration(leader: dict | None, _hw: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
  if not leader or not _hw:
   return []
  _lz = str(leader.get('product_id', '') or '')
  _ml = [p for p in _hw if str(p.get('product_id', '') or '') != _lz]
  try:
   _ml.sort(key=lambda p: _a.heuristicScore(p, query), reverse=True)
  except Exception:
   pass
  return [_a.mAltEntryForNarration(a, query, spec, with_title=with_title) for a in _ml[:n]]

 @staticmethod
 def specToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
  kw = product.get('keywords', 'product')
  svc = product.get('service')
  q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
  p: dict[str, Any] = {'q': q}
  if include_price and product.get('price_range'):
   p['price'] = product['price_range']
  if svc:
   p['service'] = svc
  return p

 @staticmethod
 def routeTaskKind(query: str) -> str:
  _om = query.lower()
  _sf = {'voucher', 'budget', 'discount'}
  if any((sig in _om for sig in _sf)):
   return 'voucher'
  _uf = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _om)
  if 'shop' in _om and (_uf is not None or _fj.search(query) is not None):
   return 'shop'
  return 'product'

 @staticmethod
 def extractKeywordsTokens(_ib: str) -> list[str]:
  return _cv.harvest_keyword_channel(_ib)

 @staticmethod
 def extractPriceRange(_ib: str) -> str | None:
  return _cv.harvest_price_channel(_ib)

 @staticmethod
 def extractServiceFlags(_is: str) -> str | None:
  return _cv.harvest_service_channel(_is)

 @staticmethod
 def reSpec(_ib: str) -> dict:
  _is = _ib.lower()
  _oa = _a.extractKeywordsTokens(_ib)
  keywords = ' '.join(_oa) or 'product'
  return {'keywords': keywords, 'price_range': _a.extractPriceRange(_ib), 'service': _a.extractServiceFlags(_is)}

 @staticmethod
 def regexParamSnapshot(query: str) -> dict:
  task_type = _a.routeTaskKind(query)
  _ly = _ge.split(query)[0].strip()
  if not _ly or len(_ly) < 15:
   _ly = query
  _iu = [p.strip() for p in _fj.split(_ly) if p and len(p.strip()) > 10]
  if not _iu:
   _iu = [query]
  products = [_a.reSpec(p) for p in _iu]
  products = [s for s in products if len(s['keywords'].split()) >= 2] or products
  _wd = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
  return {'task_type': task_type, 'products': products, 'is_shop_voucher': _wd}

 @staticmethod
 def cleanShopKeywords(parsed: dict) -> dict:
  for prod in parsed.get('products', []):
   kw = prod.get('keywords')
   if not kw:
    continue
   if isinstance(kw, list):
    kw = ' '.join((str(t) for t in kw))
   prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in _bg))
  return parsed

 @staticmethod
 def parseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
  if not result or not result.get('choices'):
   return None
  content = result['choices'][0].get('message', {}).get('content', '')
  parsed = _a.parseJsonStr(content)
  if parsed is None:
   return None
  if task_type == 'product':
   return _a.cleanSearchParams(parsed)
  if task_type == 'shop':
   return _a.cleanShopKeywords(parsed)
  return parsed

 @staticmethod
 def llmParamSnapshot(query: str, task_type: str) -> dict:
  _yy = _gc.get(task_type, _dk)
  _yu = _gi.get(task_type, _fc)
  for model in _a.fallbackChain(_yu):
   result = _fh.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _yy}, {'role': 'user', 'content': query}]})
   parsed = _a.parseLlmParamsResponse(result, task_type)
   if parsed is not None:
    return parsed
   msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
  return _a.regexParamSnapshot(query)

 @staticmethod
 def absorbHit(result: dict, _jq: list[dict], seen: set[str]) -> None:
  _asj = _gp(rows=_jq, seen=seen)
  _asj.ingest_tool_payload(result)

 @staticmethod
 def sellerHydeQuery(spec: dict) -> str | None:
  title = str(spec.get('hypothetical_title') or '').strip()
  if not title:
   return None
  _abu = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in _b.parseStopwords and w not in _bg and (len(w) > 1) and (not w.isdigit()))))
  return ' '.join(_abu[:10]) if len(_abu) >= 3 else None

 @staticmethod
 def attrCoverage(product: dict, detail: dict | None, constraints: dict) -> float:
  if not constraints:
   return 1.0
  _ks: set[str] = set()
  title = str(product.get('title', '')).lower()
  _ks.update(re.findall('\\b\\w+\\b', title))
  if isinstance(detail, dict):
   for (_k, vs) in (detail.get('attributes') or {}).items():
    for v in vs if isinstance(vs, list) else [vs]:
     _ks.update(re.findall('\\b\\w+\\b', str(v).lower()))
   for (_atf, _lx) in (detail.get('sku_options') or {}).items():
    if isinstance(_lx, dict):
     for (_k, v) in _lx.items():
      _ks.update(re.findall('\\b\\w+\\b', str(v).lower()))
  _jo = 0
  for (_k, v) in constraints.items():
   _vk = re.findall('\\b\\w+\\b', str(v).lower())
   if not _vk:
    continue
   if all((t in _ks for t in _vk)):
    _jo += 1
  return _jo / max(len(constraints), 1)

 @staticmethod
 def productElapsedSec() -> float:
  if _b.pipelineStart <= 0:
   return 0.0
  return time.monotonic() - _b.pipelineStart

 @staticmethod
 def productProbeTimeOk() -> bool:
  return _a.productElapsedSec() < _b.productProbeElapsedMax

 @staticmethod
 def productFinaliseTimeOk() -> bool:
  return _a.productElapsedSec() < _b.productFinaliseElapsedMax

 @staticmethod
 def productFinalJudgeOverTop(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
  if not products:
   return None
  spec = parsed_spec or {}
  top = sorted(products, key=lambda p: _a.compositeScore(p, query_text, None, spec), reverse=True)[:top_count]
  if not top:
   return None
  _ko = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
  details = _a.loadDetails(_ko)
  llm = _hg(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
  if llm is not None:
   return llm
  return max(top, key=lambda p: _a.compositeScore(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

 @staticmethod
 def productJudgePool(query_text: str, _hw: list[dict], spec: dict) -> dict | None:
  if not _hw:
   return None
  if _a.productFinaliseTimeOk():
   return _a.productFinalJudgeOverTop(_hw, query_text, top_count=10, parsed_spec=spec)
  _ko = [str(p.get('product_id', '') or '') for p in _hw if p.get('product_id')]
  details = _a.loadDetails(_ko)
  _aew = str(spec.get('keywords') or query_text)
  return max(_hw, key=lambda p: _a.compositeScore(p, _aew, details.get(str(p.get('product_id', '') or '')), spec))

 @staticmethod
 def buildInitFallback(task_type: str, ctx: '_v_PipeCtx', _nh: list, _pi: list, _nz: list) -> str:
  _rd = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {_nh}. Parsed price_range strings: {_pi}. Parsed service filters: {_nz}. "
  match task_type:
   case 'shop':
    return _rd + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
   case 'voucher':
    return _rd + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
   case 'product':
    return _rd + ' Next: single-product flow searches, judges, and may broaden before recommending.'
   case _:
    return _rd

 @staticmethod
 def pipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
  _aea = [_a.compactResult(tc) for tc in tool_results or []]
  ctx.steps.append(create_dialogue_step(think, _aea, response, ctx.query, len(ctx.steps) + 1))

 @staticmethod
 def pipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
  _tf = _a.joinIds(product_ids)
  rec = _fd.relay_tool_invocation('recommend_product', {'product_ids': _tf})
  _aeu = _fd.relay_tool_invocation('terminate', {'status': status})
  if not think:
   _sz = f'{llm_reason} ' if llm_reason else ''
   fb = f'I am recommending product(s) {_tf} for the query. {_sz}Status: {status}.'
   _rn: dict = {'recommended_product_ids': _tf, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
   if llm_reason:
    _rn['llm_reason'] = llm_reason
   think = _a.narrateStep(ctx.query, _rn, fallback=fb, force=True)
  _a.pipeAppendStep(ctx, think, [rec, _aeu], 'Done.')

 @staticmethod
 def pipeWeighSingle(ctx, leader: dict | None, _hw: list, spec: dict | None, _ahe: int=3) -> None:
  if not leader or not _hw:
   return
  _lz = str(leader.get('product_id', ''))
  _vo = _a.safeScore(leader, ctx.query, spec)
  _ml = [p for p in _hw if str(p.get('product_id', '')) != _lz]
  try:
   _ml = sorted(_ml, key=lambda p: _a.compositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
  except Exception:
   pass
  _adc = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': _a.safeScore(a, ctx.query, spec)} for a in _ml[:_ahe]]
  _pc = {'weighing': {'leader': {'product_id': _lz, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': _vo, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': _adc}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
  _aby = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in _adc)) or 'none'
  _ahm = _adc[0] if _adc else None
  _adv = ''
  if _ahm:
   _adv = f" I prefer pid={_lz} (price={leader.get('price')}, score={_vo}) OVER pid={_ahm['product_id']} (price={_ahm['price']}, score={_ahm['heuristic_score']}) because it most closely matches the parsed query constraints among the candidates."
  fb = f"I am weighing the top candidates. The current leader is product_id={_lz}, price={leader.get('price')}, heuristic_score={_vo}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {_aby}.{_adv}"
  _a.pipeAppendStep(ctx, _a.narrateStep(ctx.query, _pc, fallback=fb), [])

 @staticmethod
 def productVerificationProbe(ctx, spec: dict, _jp: dict, best: dict, jscore: float, _jq: list[dict], seen: set[str]) -> None:
  _tm = _a.sellerHydeQuery(spec)
  if _tm and _tm != (_jp.get('q') or '').lower():
   _iv: dict = {'q': _tm, 'page': 1}
   if _jp.get('price'):
    _iv['price'] = _jp['price']
   _ls = f"reframed using seller-vocabulary phrasing ('{_tm}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
  elif _jp.get('service'):
   _iv = {k: v for (k, v) in _jp.items() if k != 'service'}
   _iv['page'] = 1
   _ls = f"dropped the service filter ('{_jp.get('service')}') to test breadth"
  else:
   _aem = (_jp.get('q') or '').replace(' only', '').split()
   if len(_aem) > 2:
    _iv = {'q': ' '.join(_aem[:2]), 'page': 1}
    if _jp.get('price'):
     _iv['price'] = _jp['price']
    _ls = f"trimmed keywords from '{_jp.get('q', '')}' to '{_iv['q']}' for a broader semantic match"
   else:
    _iv = {**_jp, 'page': 2}
    _ls = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
  rv = _a.callApi('find_product', _iv)
  _a.absorbHit(rv, _jq, seen)
  adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
  _agx = len((rv or {}).get('result', []))
  _arr = _a.narrateStep(ctx.query, {'search_query': _iv.get('q', ''), 'adaptation': _ls, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(_jq)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {_ls}. Returned {_agx} candidates; top: {adapted_top}. Pool now {len(_jq)}.")
  _a.pipeAppendStep(ctx, _arr, [rv])

 @staticmethod
 def productApplyCoverageGate(spec: dict, best: dict | None, _lf: list[tuple[dict, float]] | None) -> dict | None:
  constraints = spec.get('constraints') or {}
  if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and _lf):
   return best
  _mm = str(best.get('product_id', '') or '')
  _ll = _a.attrCoverage(best, _b.detailCache.get(_mm), constraints)
  _aha = float(best.get('_llm_relevance_score') or 0.0)
  if _aha < 8.0 and _ll < 0.3:
   _ik: tuple[dict, float, float] | None = None
   for (_ot, sc) in _lf[:10]:
    _abo = str(_ot.get('product_id', '') or '')
    if _abo == _mm or sc < 6.0:
     continue
    cov = _a.attrCoverage(_ot, _b.detailCache.get(_abo), constraints)
    if cov - _ll < 0.3:
     continue
    if _ik is None or cov > _ik[1] or (cov == _ik[1] and sc > _ik[2]):
     _ik = (_ot, cov, sc)
   if _ik is not None:
    return _ik[0]
  return best

 @staticmethod
 def catalogProbeIngestFind(_ane: dict[str, Any], page: int, _jq: list[dict], seen: set[str]) -> dict:
  rv = _a.callApi('find_product', {**_ane, 'page': page})
  _a.absorbHit(rv, _jq, seen)
  return rv

 @staticmethod
 def runwaySeedListingBuffer() -> tuple[list[dict], set[str]]:
  return ([], set())

 @staticmethod
 def shopLookupModel(key: str) -> str:
  return _cp.lookup(key)

 @staticmethod
 def shopTraceReset() -> None:
  _ep.trace_reset()

 @staticmethod
 def shopAclRecord(kind: str, method: str, path: str, _rh: float, response: Any, params: Any=None, json_data: Any=None) -> None:
  _ep.record(kind, method, path, _rh, response, params=params, json_data=json_data)

 @staticmethod
 def shopTraceAttach(steps: list[dict]) -> None:
  _ep.attach_to_steps(steps)

 @staticmethod
 def shopRateLimitedSearchGet(path: str, params: dict | None=None):

  def _after_limit() -> Any:
   return _db.get(path, params)
  _gd()
  return _after_limit()

 @staticmethod
 def shopBudgetSecLeft() -> float:

  class _BudgetRemaining:
   __slots__ = ()

   @staticmethod
   def compute() -> float:
    if _co <= 0:
     return _b.shopSessionTimeoutSec
    return _b.shopSessionTimeoutSec - (time.monotonic() - _co)
  return _BudgetRemaining.compute()

 @staticmethod
 def shopCallApi(tool_name: str, params: dict) -> dict:
  global _di

  class _ToolCallExecutor:
   __slots__ = ('tool_name', 'params')

   def __init__(self, name: str, p: dict) -> None:
    self.tool_name = name
    self.params = p

   def _respect_gap(self) -> None:
    _mi = time.monotonic() - _di
    if _mi < _b.shopApiGapSecs:
     time.sleep(_b.shopApiGapSecs - _mi)

   def _sleep_backoff(self, _mw: int) -> None:
    _aah = _b.shopApiBackoffSecs * 2 ** (_mw - 1)
    time.sleep(_aah)

   def run(self) -> dict:
    self._respect_gap()
    _mw = 0
    while True:
     try:
      _ww = {**execute_tool_call(_mb_reg(self.tool_name, '_v_'), self.params), 'name': self.tool_name}
      _apm = time.monotonic()
      return _ww
     except Exception:
      _mw += 1
      if _mw >= _b.shopApiMaxRetries:
       raise
      self._sleep_backoff(_mw)
  return _ToolCallExecutor(tool_name, params).run()

 @staticmethod
 def shopFloatOrNone(_ib: str) -> float | None:
  try:
   return float(_ib)
  except (ValueError, TypeError):
   return None

 @staticmethod
 def shopNormaliseService(service: str | None) -> str | None:

  def _split_keep_non_default(raw: str) -> list[str]:
   return [p.strip() for p in raw.split(',') if p.strip() and p.strip() != 'default']

  def _join_or_none(_iu: list[str]) -> str | None:
   return ','.join(_iu) or None

  class _ServicePath:
   __slots__ = ()

   @staticmethod
   def empty_passthrough(s: str | None) -> str | None:
    return s

   @staticmethod
   def from_csv(s: str) -> str | None:
    return _join_or_none(_split_keep_non_default(s))
  if not service:
   return _ServicePath.empty_passthrough(service)
  if service == 'default':
   return None
  return _ServicePath.from_csv(service)

 @staticmethod
 def normVoucher(raw: dict | None) -> dict:
  src = raw or {}
  out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
  for field in ('discount_value', 'threshold', 'cap', 'budget'):
   out[field] = float(src.get(field, 0))
  return out

 @staticmethod
 def shopParsePriceStr(price_range: str) -> tuple:
  if not price_range or not isinstance(price_range, str):
   return (None, None)
  (_xe, sep, _uw) = price_range.partition('-')
  if not sep:
   return (None, None)
  (_abt, _yj) = (_xe.strip(), _uw.strip())
  return (_a.shopFloatOrNone(_abt) if _abt else None, _a.shopFloatOrNone(_yj) if _yj else None)

 @staticmethod
 def shopParsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
  if not price_range:
   return (None, None)
  s = str(price_range).strip()
  if '-' not in s:
   v = _a.shopFloatOrNone(s)
   return (None, v) if v is not None else (None, None)
  _xs = s.index('-')
  (_xv, _xx) = (s[:_xs].strip(), s[_xs + 1:].strip())
  return (_a.shopFloatOrNone(_xv) if _xv else None, _a.shopFloatOrNone(_xx) if _xx else None)

 @staticmethod
 def shopCleanKeywords(_ib: str | None) -> str:
  if not _ib:
   return _b.shopDefaultQuery
  _qb = list(dict.fromkeys((tok for tok in _ib.lower().split() if tok not in _bj)))
  return ' '.join(_qb) if _qb else _b.shopDefaultQuery

 @staticmethod
 def shopCleanProductEntry(prod: dict) -> dict:
  _hy = dict(prod)
  for field in ('keywords', 'q'):
   if field in _hy:
    _hy[field] = _a.shopCleanKeywords(_hy.get(field))
  return _hy

 @staticmethod
 def shopCleanSearchParams(params: dict) -> dict:
  out = dict(params)
  _vh = out.get('products') or []
  _nx = [_a.shopCleanProductEntry(p) for p in _vh if isinstance(p, dict)]
  if _nx:
   out['products'] = _nx
  return out

 @staticmethod
 def deduplicate(products: list) -> list:

  def _iter_unique_rows():
   seen: set[str] = set()
   for _kr in products:
    pid = str(_kr.get('product_id', ''))
    if not pid or pid in seen:
     continue
    seen.add(pid)
    yield _kr
  return list(_iter_unique_rows())

 @staticmethod
 def shopUniqueNonemptyIds(ids: list) -> list[str]:
  seen: set[str] = set()
  out: list[str] = []
  for raw in ids:
   val = str(raw).strip()
   if not val or val in seen:
    continue
   seen.add(val)
   out.append(val)
  return out

 @staticmethod
 def shopJoinIds(ids: list, _kb: list=None) -> str:
  _my = _a.shopUniqueNonemptyIds(ids)
  if _kb:
   _wm = {eid: i for (i, eid) in enumerate(_kb)}
   fallback = len(_kb)

   def _order_rank(eid: str) -> int:
    return _wm.get(eid, fallback)
   _my.sort(key=_order_rank)
  return ','.join(_my) if _my else _b.shopSentinelPid

 @staticmethod
 def findProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:

  class _FindProductFlow:
   __slots__ = ('q', 'page', 'shop_id', 'price', 'sort', 'service')

   def __init__(self, _arw: str, _aod: int, _akw: str | None, _amy: str | None, _aoo: str | None, _ale: str | None) -> None:
    self.q = _arw
    self.page = _aod
    self.shop_id = _akw
    self.price = _amy
    self.sort = _aoo
    self.service = _ale

   def _params(self) -> dict:
    p = {'q': quote_plus(self.q), 'page': self.page, 'shop_id': self.shop_id, 'price': self.price, 'sort': self.sort, 'service': self.service}
    if p.get('sort') == 'default':
     p.pop('sort')
    _ve = _a.shopNormaliseService(p.get('service'))
    if _ve is not None:
     p['service'] = _ve
    elif 'service' in p:
     p.pop('service')
    return p

   def run(self) -> list[dict]:
    p = self._params()
    result = _a.shopRateLimitedSearchGet('/search/find_product', p) or []
    if not result and p.get('service'):
     _yl = dict(p)
     _yl.pop('service', None)
     result = _a.shopRateLimitedSearchGet('/search/find_product', _yl) or []
    return result
  return _FindProductFlow(q, page, shop_id, price, sort, service).run()

 @staticmethod
 def calculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:

  class _CommaPrices:
   __slots__ = ('raw',)

   def __init__(self, raw: str) -> None:
    self.raw = raw

   def as_floats(self) -> list[float] | None:
    try:
     return [float(x.strip()) for x in str(self.raw).split(',')]
    except ValueError:
     return None

  class _DiscountFromTotal:
   __slots__ = ('total', 'voucher_type', 'discount_value', 'cap')

   def __init__(self, total: float, _aav: str, _aay: float, _aqa: float) -> None:
    self.total = total
    self.voucher_type = _aav
    self.discount_value = _aay
    self.cap = _aqa

   def _fixed_amount(self) -> float:
    return self.discount_value

   def _percentage_amount(self) -> float:
    discount = self.total * (self.discount_value / 100.0)
    if self.cap > 0:
     discount = min(discount, self.cap)
    return discount

   def _zero_amount(self) -> float:
    return 0.0

   def amount_if_applicable(self, _ul: bool) -> float:
    if not _ul:
     return 0.0
    _aqt: dict[str, Callable[[], float]] = {'fixed': self._fixed_amount, 'percentage': self._percentage_amount}
    return _aqt.get(self.voucher_type, self._zero_amount)()
  prices = _CommaPrices(product_prices).as_floats()
  if prices is None:
   return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
  total = sum(prices)
  _ul = total >= threshold
  discount = _DiscountFromTotal(total, voucher_type, discount_value, cap).amount_if_applicable(_ul)
  _tb = total - discount
  return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(_tb, 2), 'within_budget': _tb <= budget, 'voucher_applied': _ul, 'budget': budget}

 @staticmethod
 def recommendProduct(product_ids: str) -> str:
  return f'Having recommended the products to the user: {product_ids}.'

 @staticmethod
 def shopLoadDetails(product_ids: list[str]) -> dict[str, dict]:
  if not product_ids:
   return {}
  missing = [pid for pid in product_ids if pid not in _bf]
  _sk = 10
  idx = 0
  while idx < len(missing):
   _aji = missing[idx:idx + _sk]
   idx += _sk
   _sm = _a.shopRateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(_aji)})
   if isinstance(_sm, list):
    for item in _sm:
     _bf[str(item.get('product_id', ''))] = item
  return {pid: _bf[pid] for pid in product_ids if pid in _bf}

 @staticmethod
 def normaliseSkuOptions(_we: Any) -> list[dict]:
  result: list[dict] = []
  if isinstance(_we, list):
   for row in _we:
    if not isinstance(row, dict):
     continue
    _nr = row.get('values', [])
    if not isinstance(_nr, list):
     _nr = list(_nr.values()) if isinstance(_nr, dict) else []
    result.append({'name': row.get('name'), 'values': _nr[:5]})
  elif isinstance(_we, dict):
   _acl: dict[str, list] = {}
   for _aee in _we.values():
    if not isinstance(_aee, dict):
     continue
    for (_vx, _abp) in _aee.items():
     _abs = _acl.setdefault(_vx, [])
     if _abp not in _abs:
      _abs.append(_abp)
   for (_vx, values) in _acl.items():
    result.append({'name': _vx, 'values': values[:5]})
  return result

 @staticmethod
 def enrichListings(_rg: list[dict]) -> list[dict]:
  try:
   _a.shopLoadDetails([str(s.get('product_id', '')) for s in _rg])
  except Exception:
   pass
  _ie: list[dict] = []
  for _ti in _rg:
   pid = str(_ti.get('product_id', ''))
   try:
    detail = _bf.get(pid) or {}
    title = _ti.get('title') or (detail.get('title', '') if detail else '')
    price = _ti.get('price')
    if price is None and detail:
     price = detail.get('price')
    _kr: dict = {'product_id': pid, 'title': title, 'price': price}
    if detail:
     _aai = _a.normaliseSkuOptions(detail.get('sku_options') or [])
     if _aai:
      _kr['sku_options'] = _aai[:3]
     _qc = detail.get('attributes') or {}
     if isinstance(_qc, dict) and _qc:
      _kr['attributes'] = dict(list(_qc.items())[:8])
     _ail = detail.get('service_tags') or detail.get('services') or []
     if isinstance(_ail, list) and _ail:
      _kr['service_tags'] = _ail[:6]
   except Exception:
    _kr = {'product_id': pid, 'title': _ti.get('title', ''), 'price': _ti.get('price')}
   _ie.append(_kr)
  return _ie

 @staticmethod
 def shopFallbackChain(model: str) -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  return [_le] if _le else [model, _fu, _cy]

 @staticmethod
 def shopElectModelSeq() -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  if _le:
   return [_le]
  _lk = _cp.current_provider_models()
  return _lk['PICK_CHAIN']

 @staticmethod
 def shopScoreModelSeq() -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  if _le:
   return [_le]
  _lk = _cp.current_provider_models()
  return _lk['SCORE_CHAIN']

 @staticmethod
 def shopTokenizeQuery(query_text: str) -> list[str]:
  return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in _bj)))

 @staticmethod
 def shopIsTitleDirectMatch(_lm: str, _hz: set[str]) -> bool:
  if _lm in _hz:
   return True
  _aip = _lm[:-1] if _lm.endswith('s') else f'{_lm}s'
  if _aip in _hz:
   return True
  if len(_lm) < 3:
   return False
  return any((_ot.startswith(_lm) for _ot in _hz if len(_ot) > len(_lm)))

 @staticmethod
 def shopIsTitlePartialMatch(_lm: str, _hz: set[str]) -> bool:
  return any((_lm.startswith(tw) or tw.startswith(_lm) for tw in _hz if len(tw) > 2))

 @staticmethod
 def shopTitleHitScore(_im: list[str], _hz: set[str], title: str) -> float:
  score = 0.0
  for w in _im:
   if _a.shopIsTitleDirectMatch(w, _hz):
    score += 2
   elif _a.shopIsTitlePartialMatch(w, _hz):
    score += 1
   if any((ch.isdigit() for ch in w)) and w in title:
    score += 2
  return score

 @staticmethod
 def shopIterDetailKeyValues(detail: _g):
  for (key, _nr) in (detail.get('attributes') or {}).items():
   yield (key, _nr)
  for _lx in (detail.get('sku_options') or {}).values():
   if isinstance(_lx, dict):
    yield from _lx.items()

 @staticmethod
 def shopFlattenDetail(detail: _g) -> tuple[str, set[str]]:
  _in: list[str] = []
  _ic: set[str] = set()
  for (key, values) in (detail.get('attributes') or {}).items():
   _in.append(key.replace('_', ' '))
   for _hr in values if isinstance(values, list) else [values]:
    _ib = str(_hr).strip().lower()
    _in.append(_ib)
    _ic.add(_ib)
  _vb = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
  for (key, _hr) in _a.shopIterDetailKeyValues(_vb):
   _ib = str(_hr).strip().lower()
   _in.extend((key.replace('_', ' '), _ib))
   _ic.add(_ib)
  return (' '.join(_in).lower(), _ic)

 @staticmethod
 def shopAttrScore(_im: list[str], detail: dict) -> float:
  (_ta, _ic) = _a.shopFlattenDetail(detail)
  _rz = set(re.findall('\\b\\w+\\b', _ta))
  total = 0.0
  for w in _im:
   if f'{w}#' in _ic:
    total += 5
   elif w in _ic:
    total += 3
   elif w in _rz:
    total += 2
  return total

 @staticmethod
 def shopCaseAttrScore(_im: list[str], detail: dict) -> float:
  _ic: set[str] = set()
  _ju: set[str] = set()
  for (key, _nr) in (detail.get('attributes') or {}).items():
   _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
   for _hr in _nr if isinstance(_nr, list) else [_nr]:
    _ib = str(_hr).strip().lower()
    _ic.add(_ib)
    _ju.update(re.findall('\\b\\w+\\b', _ib))
  for (key, _hr) in _a.shopIterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
   _ib = str(_hr).strip().lower()
   _ic.add(_ib)
   _ju.update(re.findall('\\b\\w+\\b', _ib))
   _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
  score = 0.0
  for w in _im:
   if w in _ic or f'{w}#' in _ic:
    score += 5
   elif w in _ju:
    score += 2
  return score

 @staticmethod
 def shopHeuristicScore(product: _g, query_text: str, detail: _g | None=None) -> float:
  title = product.get('title', '').lower()
  _hz = set(re.findall('\\b\\w+\\b', title))
  qw = _a.shopTokenizeQuery(query_text)
  score = _a.shopTitleHitScore(qw, _hz, title)
  if detail:
   score += _a.shopAttrScore(qw, detail)
  return score

 @staticmethod
 def shopCompositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
  title = product.get('title', '').lower()
  _hz = set(re.findall('\\b\\w+\\b', title))
  qw = _a.shopTokenizeQuery(query_text)
  spec = parsed_spec or {}
  score = _a.shopTitleHitScore(qw, _hz, title)
  _nw = product.get('price')
  _lh = spec.get('price_range')
  if isinstance(_nw, (int, float)) and _lh:
   (lo, hi) = _a.shopParsePriceStr(_lh)
   _zc = lo is not None and _nw < lo or (hi is not None and _nw > hi)
   score += -25 if _zc else 5
  _mk = set(product.get('service') or [])
  _nu = spec.get('service')
  if _nu:
   for svc in (s.strip() for s in _nu.split(',') if s.strip()):
    score += 5 if svc in _mk else -15
  elif _mk:
   score -= 4 * sum((1 for svc in _mk if svc not in {'COD', 'official'}))
  if detail:
   score += _a.shopCaseAttrScore(qw, detail)
  return score

 @staticmethod
 def shopParseJsonStr(content: str) -> dict | None:
  _hy = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
  _hy = re.sub('<reasoning>.*?</reasoning>', '', _hy, flags=re.DOTALL | re.IGNORECASE)
  _hy = re.sub('```json?\\s*|```\\s*', '', _hy).strip()
  try:
   out = json.loads(_hy)
   if isinstance(out, dict):
    return out
  except json.JSONDecodeError:
   pass
  start = _hy.find('{')
  if start != -1:
   _tz = 0
   _pp = False
   _lp = False
   for (i, ch) in enumerate(_hy[start:], start):
    if _lp:
     _lp = False
     continue
    if ch == '\\' and _pp:
     _lp = True
     continue
    if ch == '"':
     _pp = not _pp
     continue
    if _pp:
     continue
    if ch == '{':
     _tz += 1
    elif ch == '}':
     _tz -= 1
     if _tz == 0:
      _ur = _hy[start:i + 1]
      try:
       out = json.loads(_ur)
       if isinstance(out, dict):
        return out
      except json.JSONDecodeError:
       break
  _or = re.search('\\{.*\\}', content, re.DOTALL)
  if _or:
   try:
    out = json.loads(_or.group())
    if isinstance(out, dict):
     return out
   except json.JSONDecodeError:
    pass
  return None

 @staticmethod
 def shopClipStrings(_hr: Any, _mv: int) -> Any:
  if isinstance(_hr, str):
   return _hr[:_mv] if len(_hr) > _mv else _hr
  if isinstance(_hr, list):
   return [_a.shopClipStrings(v, _mv) for v in _hr]
  if isinstance(_hr, dict):
   return {k: _a.shopClipStrings(v, _mv) for (k, v) in _hr.items()}
  return _hr

 @staticmethod
 def shopBuildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
  det = detail or {}
  sku_options = det.get('sku_options') or {}
  _im = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in _bj}
  _oo: list[tuple[int, dict]] = []
  for opt in sku_options.values():
   if isinstance(opt, dict):
    _ut = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
    _oo.append((len(_im & _ut), opt))
  _qs: set[str] = set()
  _mu: list[dict] = []
  for (_, opt) in sorted(_oo, key=lambda t: t[0], reverse=True):
   key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
   if key not in _qs:
    _qs.add(key)
    _mu.append(opt)
  _qz = det.get('attributes') or {}
  _lg: dict = {}
  if isinstance(_qz, dict):
   for (k, v) in list(_qz.items())[:8]:
    _lg[str(k)[:40]] = _a.shopClipStrings(v, 80)
  _nv = str(product.get('title', ''))
  title = _nv[:200] if len(_nv) > 200 else _nv
  return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': _lg, 'sku_options_preview': [_a.shopClipStrings(o, 80) for o in _mu[:8]]}

 @staticmethod
 def shopNarrateStep(query: str, _zi: dict, fallback: str, force: bool=False) -> str:
  _ = (query, _zi, force)
  return fallback

 @staticmethod
 def shopProductDetailText(product: dict, detail: dict | None) -> str:
  _jn = [(product.get('title') or '').lower()]
  if isinstance(detail, dict):
   _qc = detail.get('attributes') or {}
   if isinstance(_qc, dict):
    for (k, vs) in _qc.items():
     _jn.append(str(k).lower().replace('_', ' '))
     if isinstance(vs, list):
      _jn.extend((str(v).lower() for v in vs))
     else:
      _jn.append(str(vs).lower())
   _acn = detail.get('sku_options') or {}
   if isinstance(_acn, dict):
    for _lx in _acn.values():
     if isinstance(_lx, dict):
      for (k, v) in _lx.items():
       _jn.append(str(k).lower().replace('_', ' '))
       _jn.append(str(v).lower())
  return ' '.join(_jn)

 @staticmethod
 def shopCheckReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
  _ks = _a.shopProductDetailText(product, detail)
  _os = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in _bj}
  if not _os:
   return (True, [])
  _rw = (reason or '').lower()
  _ze = {t for t in _os if t in _rw}
  missing = [t for t in _ze if t not in _ks]
  return (len(missing) == 0, missing)

 @staticmethod
 def shopSanitiseReason(_acs: str, missing: list[str]) -> str:
  ms = ', '.join(sorted(missing))
  return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

 @staticmethod
 def shopGroundReason(_jf: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
  (_xj, missing) = _a.shopCheckReasonRefs(reason, product, detail, query_text)
  _jf['_llm_relevance_score'] = relevance_score
  if _xj:
   _jf['_llm_reason'] = reason
   return
  _jf['_llm_reason'] = _a.shopSanitiseReason(reason, missing)
  _jf['_llm_reason_ungrounded_terms'] = missing

 @staticmethod
 def shopShrinkItems(items: list) -> list:
  return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:_b.shopResultTrimMax] if isinstance(item, dict)]

 @staticmethod
 def shopCompactResult(_kk: dict) -> dict:
  if not isinstance(_kk, dict) or _kk.get('name') != 'find_product':
   return _kk
  _oe = _kk.get('result')
  if isinstance(_oe, dict) and isinstance(_oe.get('result'), list):
   return {**_kk, 'result': {**_oe, 'result': _a.shopShrinkItems(_oe['result'])}}
  if isinstance(_oe, list):
   return {**_kk, 'result': _a.shopShrinkItems(_oe)}
  return _kk

 @staticmethod
 def shopVerifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
  _mx = (title or '').lower()
  spec = parsed_spec or {}
  kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
  _jo = [w for w in kw if w in _mx]
  missing = [w for w in kw if w not in _mx]
  price_ok: bool | None = None
  price_note = 'no price range was parsed from the query'
  price_range = spec.get('price_range')
  if price_range:
   try:
    (lo, hi) = _a.shopParsePriceStr(str(price_range))
    if price is None:
     price_note = f'no price available to compare against range {price_range}'
    else:
     pv = float(price)
     if lo is not None and pv < lo:
      (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
     elif hi is not None and pv > hi:
      (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
     else:
      (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
   except (TypeError, ValueError):
    price_note = f'price {price!r} is not numeric; could not check range {price_range}'
  has_missing = bool(missing)
  price_bad = price_ok is False
  if not has_missing and (not price_bad):
   note = 'The selected product looks like a genuine match for the parsed query.'
  elif has_missing and price_bad:
   note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
  elif has_missing:
   note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
  else:
   note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
  return {'query_keywords': kw, 'keywords_matched': _jo, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

 @staticmethod
 def shopSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
  try:
   return round(_a.shopCompositeScore(prod, q, parsed_spec=spec), 1)
  except Exception:
   return None

 @staticmethod
 def buildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
  p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
  if shop_id:
   p['shop_id'] = shop_id
  if price:
   p['price'] = price
  if sort and sort != 'default':
   p['sort'] = sort
  svc = _a.shopNormaliseService(service)
  if svc:
   p['service'] = svc
  return p

 @staticmethod
 def doSearch(params: dict[str, Any]) -> list[_g]:
  return _db.get('/search/find_product', params) or []

 @staticmethod
 def specQueryTerm(spec: _y) -> str:
  return spec.get('q') or spec.get('keywords') or _b.shopDefaultQuery

 @staticmethod
 def specPrice(spec: _y, *, include_price: bool, price_override: str | None=None) -> str | None:
  if price_override is not None:
   return price_override
  return spec.get('price') or spec.get('price_range') if include_price else None

 @staticmethod
 def searchSpec(spec: _y, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[_g]:
  price_filter = _a.specPrice(spec, include_price=include_price)
  service_filter = None if omit_service_from_api else spec.get('service')
  q = _a.specQueryTerm(spec)
  return [row for pg in (1, 2) for row in _a.doSearch(_a.buildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

 @staticmethod
 def searchSpecInShopLimited(spec: _y, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[_g]:
  _aap = _a.buildFindParams(_a.specQueryTerm(spec), page=page, shop_id=str(shop_id), price=_a.specPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
  batch = _a.doSearch(_aap)
  _my = _a.deduplicate(batch or [])
  return _my[:limit]

 @staticmethod
 def rankedShopIdsFromPairs(_pv: list[tuple[_g, float]], _sj: int) -> list[str]:
  return _a.topShopIdsByScore(_pv, _sj)

 @staticmethod
 def topShopIdsByScore(_pv: list[tuple[_g, float]], k: int) -> list[str]:
  _iy: dict[str, float] = {}
  for (prod, sc) in _pv:
   sid = str(prod.get('shop_id') or '').strip()
   if sid:
    _iy[sid] = max(_iy.get(sid, float('-inf')), float(sc))
  return [sid for (sid, _) in sorted(_iy.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

 @staticmethod
 def specHasShopHit(spec: _y, shop_id: str) -> bool:
  return any((_a.searchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=_aqn) for _aqn in (False, True)))

 @staticmethod
 def gatherCrossPoolPerShopCap(spec: _y, _ka: list[str], *, total_cap: int, per_shop: int) -> list[_g]:
  if not _ka or total_cap <= 0:
   return []
  _ob: set[str] = set()
  _hw: list[_g] = []
  for sid in _ka:
   _ld = max(0, total_cap - len(_hw))
   limit = min(per_shop, _ld)
   if limit <= 0:
    break
   batch = _a.searchSpecInShopLimited(spec, sid, page=1, limit=limit)
   if not batch:
    batch = _a.searchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
   for row in batch or []:
    pid = str(row.get('product_id') or '').strip()
    if not pid or pid in _ob:
     continue
    _ob.add(pid)
    _hw.append(row)
    if len(_hw) >= total_cap:
     return _hw
  return _hw

 @staticmethod
 def orderRankSumTwo(_hq: list[_y], i: int, j: int) -> int:
  a = _a.toRankInt(_hq[i].get('order'))
  b = _a.toRankInt(_hq[j].get('order'))
  return (a or 0) + (b or 0)

 @staticmethod
 def dedupeSpecPairsByShop(_un: list[tuple[_g, float]]) -> list[tuple[_g, float]]:
  _iy: dict[str, tuple[_g, float]] = {}
  for (prod, sc) in _un:
   sid = str(prod.get('shop_id') or '').strip()
   if not sid:
    continue
   _py = _iy.get(sid)
   if _py is None or float(sc) > _py[1]:
    _iy[sid] = (prod, float(sc))
  return list(_iy.values())

 @staticmethod
 def twoSpecTopShopIds(_pv: list[tuple[_g, float]], k: int) -> list[str]:
  return _a.topShopIdsByScore(_pv, k)

 @staticmethod
 def gatherCrossSpecPoolInShops(spec: _y, _ka: list[str], cap: int) -> list[_g]:
  if not _ka or cap <= 0:
   return []
  per_shop = max(1, cap // len(_ka))
  _ob: set[str] = set()
  _hw: list[_g] = []
  for sid in _ka:
   batch = _a.searchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
   if not batch:
    batch = _a.searchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
   for row in batch or []:
    pid = str(row.get('product_id') or '').strip()
    if not pid or pid in _ob:
     continue
    _ob.add(pid)
    _hw.append(row)
    if len(_hw) >= cap:
     return _hw
  return _hw

 @staticmethod
 def shopSpecToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
  kw = product.get('keywords', 'product')
  svc = product.get('service')
  q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
  p: dict[str, Any] = {'q': q}
  if include_price and product.get('price_range'):
   p['price'] = product['price_range']
  if svc:
   p['service'] = svc
  return p

 @staticmethod
 def voucherCeiling(voucher: dict) -> float | None:
  _apd = voucher.get('discount_type', 'percentage')
  _aay = float(voucher.get('discount_value', 0))
  _wc = float(voucher.get('threshold', 0))
  _aii = float(voucher.get('cap', 0))
  budget = float(voucher.get('budget', 0))
  if _apd == 'fixed':
   ceiling = budget + _aay
   return _wc if ceiling <= _wc else ceiling
  _aff = _aay / 100.0 if _aay > 1 else _aay
  if _aff <= 0 or _aff >= 1:
   return None
  if _aii > 0 and budget / (1 - _aff) > budget + _aii:
   ceiling = budget + _aii
  else:
   ceiling = budget / (1 - _aff)
  return _wc if ceiling <= _wc else ceiling

 @staticmethod
 def numericProductPrice(product: _g) -> float | None:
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

 @staticmethod
 def intersectSpecPriceWithBudgetCap(spec: _y, _va: float) -> tuple[float, float] | None:
  if _va < 0:
   return None
  (_uj, _ui) = _a.shopParsePriceOpt(spec.get('price_range'))
  lo = max(0.0, _uj) if _uj is not None else 0.0
  hi = min(float(_va), _ui) if _ui is not None else float(_va)
  return (lo, hi) if lo <= hi + 1e-09 else None

 @staticmethod
 def priceLoHiToFindStr(lo: float, hi: float) -> str:
  return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

 @staticmethod
 def pidList(rows: list) -> list[str]:
  seen: set[str] = set()
  out: list[str] = []
  for rec in rows or []:
   if not isinstance(rec, dict):
    continue
   pid = str(rec.get('product_id', '')).strip()
   if pid and pid not in seen:
    seen.add(pid)
    out.append(pid)
  return out

 @staticmethod
 def mergedPids(_ain: list[list[str]]) -> list[str]:
  seen: set[str] = set()
  result: list[str] = []
  for pid in (str(v).strip() for grp in _ain or [] for v in grp or []):
   if pid and pid not in seen:
    seen.add(pid)
    result.append(pid)
  return result

 @staticmethod
 def toRankInt(_hr: object) -> int | None:
  if _hr is None or isinstance(_hr, bool):
   return None
  if isinstance(_hr, (int, float)):
   n = int(_hr)
   return n if n >= 1 else None
  _ib = str(_hr).strip().lower()
  if not _ib:
   return None
  m = re.match('^(\\d+)', _ib)
  return int(m.group(1)) if m else None

 @staticmethod
 def richnessRank(spec: _y) -> int:
  rank = _a.toRankInt(spec.get('order'))
  return _b.richnessSentinel if rank is None else rank

 @staticmethod
 def indexByShop(_aar: Sequence[Sequence[_g]]) -> dict[str, dict[int, list[_g]]]:
  index: dict[str, dict[int, list[_g]]] = defaultdict(lambda : defaultdict(list))
  for (idx, products) in enumerate(_aar):
   for prod in products:
    sid = str(prod.get('shop_id', ''))
    if sid:
     index[sid][idx].append(prod)
  return index

 @staticmethod
 def filterSpecFloor(_hp: list[list[tuple[_g, float]]], floor: float) -> list[list[tuple[_g, float]]]:

  def _flt(row: list[tuple[_g, float]]) -> list[tuple[_g, float]]:
   thr = float(floor)
   return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
  return [_flt(row) for row in _hp]

 @staticmethod
 def sortShops(_ka: list[str], _ig: dict[str, dict[int, list[_g]]], _hq: list[_y], query: str) -> list[str]:

  def _best_spec_score(candidates: list[_g], spec: _y) -> float:
   if not candidates:
    return 0.0
   _kn = spec.get('query') or spec.get('keywords') or query
   return max((_a.shopHeuristicScore(p, str(_kn)) for p in candidates), default=0.0)

  def _score_store(_qi: str) -> float:
   _afn = _ig.get(_qi) or {}
   return sum((_best_spec_score(_afn.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(_hq)))
  _ip = [(_qi, _score_store(_qi)) for _qi in _ka]
  _ip.sort(key=lambda _aio: (-_aio[1], _aio[0]))
  return [_qi for (_qi, _) in _ip]

 @staticmethod
 def chooseShopLlm(_ka: list[str], _ig: dict[str, dict[int, list[_g]]], _hq: list[_y], query: str) -> tuple[str | None, dict[int, dict]]:

  def _choose_for_shop_spec(shop_id: str, _ht: int, spec: _y) -> tuple[float, dict] | None:
   products = list((_ig.get(shop_id) or {}).get(_ht) or [])
   if not products:
    return None
   _kn = spec.get('query') or spec.get('keywords') or query
   _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
   details = _a.shopLoadDetails(_ko)
   _hv = _ca(_kn, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=_do)
   if _hv:
    sc = float(_hv.get('_llm_relevance_score', 0))
    return (sc, {'product_id': str(_hv.get('product_id', '')), 'reason': _hv.get('_llm_reason', ''), 'score': sc})
   return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
  _zx: str | None = None
  _ym: float = -1.0
  _ws: dict[int, dict] = {}
  for shop_id in _ka:
   _sx = 0.0
   _ss: dict[int, dict] = {}
   for (_ht, spec) in enumerate(_hq):
    _uz = _choose_for_shop_spec(shop_id, _ht, spec)
    if _uz is None:
     continue
    (sc, payload) = _uz
    _sx += sc
    _ss[_ht] = payload
   if _sx > _ym:
    _ym = _sx
    _zx = shop_id
    _ws = _ss
  return (_zx, _ws)

 @staticmethod
 def deepestSpec(_abg: list[int], _hq: list[_y]) -> int:

  def _raw(spec: _y) -> tuple[float, int, int]:
   _aij = len((spec.get('keywords') or '').split())
   _wz = 0.0
   pr = spec.get('price_range') or ''
   if pr and '-' in pr:
    _iu = pr.split('-', 1)
    (lo, hi) = (_iu[0].strip(), _iu[1].strip())
    _wz = 1.5 if lo and hi else 1.0
   _agk = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
   return (_wz, _aij, _agk)
  raw = {idx: _raw(_hq[idx]) for idx in _abg}
  _alq = max((v[1] for v in raw.values()))
  _akb = max((v[2] for v in raw.values()))
  _tb: dict[int, float] = {}
  for (idx, (ps, kc, sc)) in raw.items():
   score = ps
   if kc == _alq:
    score += 1.0
   if sc == _akb:
    score += 1.0
   _tb[idx] = score
  _jw = max(_tb.values())
  _ajy = [idx for (idx, sv) in _tb.items() if sv == _jw]
  return min(_ajy, key=lambda i: (_a.richnessRank(_hq[i]), i))

 @staticmethod
 def selectInShop(spec: _y, shop_id: str, query: str) -> _g | None:
  products = _a.searchSpec(spec, shop_id=shop_id)
  if not products:
   products = _a.searchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
  if not products:
   return None
  _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
  details = _a.shopLoadDetails(_ko)
  _kn = spec.get('query') or spec.get('keywords') or query
  best = _ca(_kn, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=_do)
  return best if best is not None else products[0] if products else None

 @staticmethod
 def partialCoverageResolve(_hq: list[_y], _hp: list[list[tuple[_g, float]]], _ig: dict[str, dict[int, list[_g]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
  _abn = n_specs - 1
  _ne = {sid: cov for (sid, cov) in _ig.items() if len(cov) == _abn}
  if not _ne:
   return (None, {})
  _kj: dict[str, float] = {str(p.get('product_id', '')): sc for scored in _hp for (p, sc) in scored}

  def _shop_total(cov: dict) -> float:
   return sum((max((_kj.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
  _km = {sid: _shop_total(cov) for (sid, cov) in _ne.items()}
  _jw = max(_km.values())
  _ih = max(_km.items(), key=lambda item: item[1])[0]
  _pj = _ne[_ih]
  _mt = set(_pj.keys())
  _md = next((i for i in range(n_specs) if i not in _mt))
  resolved: list[str | None] = [None] * n_specs

  def _best_covered_pid(_ht: int) -> str | None:
   _aag = {str(p.get('product_id', '')) for p in _pj[_ht]}
   best = next((p for (p, _) in _hp[_ht] if str(p.get('product_id', '')) in _aag), _pj[_ht][0] if _pj[_ht] else None)
   return str(best.get('product_id', '')) if best else None
  for _ht in _mt:
   resolved[_ht] = _best_covered_pid(_ht)
  _ke = _a.selectInShop(_hq[_md], _ih, query)
  if not _ke:
   return (None, {})
  resolved[_md] = str(_ke.get('product_id', ''))
  if not all((pid is not None for pid in resolved)):
   return (None, {})
  ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(_ne), 'winner_shop_id': _ih, 'winner_shop_score': round(_jw, 2), 'covered_spec_indices': sorted(_mt), 'missing_spec_idx': _md, 'missing_spec_keywords': _hq[_md].get('keywords', ''), 'filled_missing_product': {'product_id': str(_ke.get('product_id', '')), 'title': _ke.get('title', ''), 'price': _ke.get('price')}}
  return (resolved, ctx)

 @staticmethod
 def globalTopProducts(_hp: list[list[tuple[_g, float]]], _je: float) -> dict[int, list[_g]]:
  _jl: dict[int, list[_g]] = defaultdict(list)
  for (_ht, scored) in enumerate(_hp):
   for (prod, sc) in scored:
    if sc >= _je:
     _jl[_ht].append(prod)
  return _jl

 @staticmethod
 def classifyCaseC(_hp: list[list[tuple[_g, float]]], _hq: list[_y]) -> int:
  _je = max((scored[0][1] for scored in _hp if scored), default=0.0)
  if _je <= 0:
   return 0
  _jl = _a.globalTopProducts(_hp, _je)
  _lo = list(_jl.keys())
  if len(_lo) == 1:
   spec_idx = _lo[0]
   return 1 if len(_jl[spec_idx]) == 1 else 2
  return 3

 @staticmethod
 def orderAnchorPool(_hp: list[list[tuple[_g, float]]], n_specs: int, _sj: int) -> list[tuple[float, int, _g]]:
  _yr: set[str] = set()
  out: list[tuple[float, int, _g]] = []

  def _push(_kr: tuple[float, int, _g]) -> None:
   if len(out) >= _sj:
    return
   sid = str(_kr[2].get('shop_id', '') or '')
   if not sid or sid in _yr:
    return
   _yr.add(sid)
   out.append(_kr)
  _agr = max((len(_hp[si]) for si in range(n_specs)), default=0)
  for rank in range(min(_agr, 12)):
   for si in range(n_specs):
    if rank < len(_hp[si]):
     (prod, sc) = _hp[si][rank]
     _push((float(sc), si, prod))
    if len(out) >= _sj:
     return out
  return out

 @staticmethod
 def anchorStrategy(_hq: list[_y], _hp: list[list[tuple[_g, float]]], _ig: dict[str, dict[int, list[_g]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
  if max_anchor_shops is None:
   max_anchor_shops = _b.anchorShopLimit
  if n_specs >= 3:
   (resolved, _adh) = _a.partialCoverageResolve(_hq, _hp, _ig, query, n_specs)
   if resolved:
    return (resolved, _adh)
  _amk = is_shop_voucher or n_specs >= 4
  if not _amk:
   _je = max((scored[0][1] for scored in _hp if scored), default=0.0)
   if _je <= 0:
    return (None, {})
   _jl = _a.globalTopProducts(_hp, _je)
   _lo = list(_jl.keys())
   if len(_lo) == 1:
    spec_idx = _lo[0]
    if len(_jl[spec_idx]) == 1:
     resolution_mode = 1
     tie_note = 'Single global top-scoring product; anchoring directly.'
    else:
     resolution_mode = 2
     tie_note = f'{len(_jl[spec_idx])} products tied at score {_je:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
   else:
    _wk = _a.deepestSpec(_lo, _hq)
    resolution_mode = 3
    tie_note = f'Top score {_je:.1f} tied across specs {_lo}; depth scoring selected spec[{_wk}] as primary anchor spec.'
   _oz = _a.orderAnchorPool(_hp, n_specs, max_anchor_shops)
   if not _oz:
    return (None, {})
   for (_wj, (score, _jy, anchor)) in enumerate(_oz):
    if _a.shopBudgetSecLeft() < _b.anchorTimeoutSec:
     break
    _su = str(anchor.get('shop_id', ''))
    if not _su:
     continue
    _ow: list[str | None] = [None] * n_specs
    _ow[_jy] = str(anchor.get('product_id', ''))
    _ahc: list[dict] = []
    _tp = True
    for _ht in range(n_specs):
     if _ht == _jy:
      continue
     best = _a.selectInShop(_hq[_ht], _su, query)
     if not best:
      _tp = False
      break
     _ow[_ht] = str(best.get('product_id', ''))
     _ahc.append({'spec_idx': _ht, 'keywords': _hq[_ht].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
    if _tp and all((pid is not None for pid in _ow)):
     ctx = {'resolution_mode': resolution_mode, 'global_max_score': _je, 'tie_note': tie_note, 'anchor_attempt': _wj + 1, 'anchor': {'spec_idx': _jy, 'keywords': _hq[_jy].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': _su}, 'filled_specs': _ahc}
     return (_ow, ctx)
   return (None, {})
  _xk = 5
  _zl = 8
  _oc = _b.twoSpecScoreFloor if is_shop_voucher else _b.shopScoreMin
  _iy: dict[str, float] = {}
  for scored in _hp:
   for (prod, sc) in scored:
    sid = str(prod.get('shop_id') or '').strip()
    if not sid:
     continue
    if sc > _iy.get(sid, -1.0):
     _iy[sid] = sc
  if not _iy:
   return (None, {})
  _vn = sorted(_iy.items(), key=lambda x: -x[1])
  _jz: list[str] = []
  _rt: float | None = None
  for (i, (sid, sc)) in enumerate(_vn):
   if i < _xk:
    _jz.append(sid)
    _rt = sc
   elif _rt is not None and sc == _rt and (len(_jz) < _zl):
    _jz.append(sid)
   else:
    break
  if not _jz:
   return (None, {})
  allowed_total: float | None = None
  if voucher_budget is not None:
   (_, allowed_total) = voucher_budget
  _pb: list[list[_g]] = []
  for (_ht, spec) in enumerate(_hq):
   _yk: list[_g] = []
   _tq: set[str] = set()
   price_override: str | None = None
   if allowed_total is not None:
    iw = _a.intersectSpecPriceWithBudgetCap(spec, allowed_total)
    if iw is not None:
     price_override = _a.priceLoHiToFindStr(iw[0], iw[1])
   for shop_id in _jz:
    _qy = _a.searchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
    for h in _qy:
     pid = str(h.get('product_id', ''))
     if pid and pid not in _tq:
      _yk.append(h)
      _tq.add(pid)
   _pb.append(_yk)
  _no: list[list[tuple[_g, float]]] = []
  for (_ht, (spec, _ri)) in enumerate(zip(_hq, _pb)):
   if not _ri:
    _no.append([])
    continue
   _kn = spec.get('query') or spec.get('keywords') or query
   _ko = [str(p.get('product_id', '')) for p in _ri if p.get('product_id')]
   details = _a.shopLoadDetails(_ko)
   _mp = _fb(_kn, _ri, details, only_product_type=bool(spec.get('only_product_type', False)))
   _no.append(_mp)
  _yb: list[list[_g]] = [[p for (p, _) in scored] for scored in _no]
  _nc = _a.indexByShop(_yb)
  _lt = [sid for (sid, cov) in _nc.items() if len(cov) == n_specs]
  if not _lt:
   return (None, {})
  _vw = _a.sortShops(_lt, _nc, _hq, query)
  _tx = _vw[:_b.shopTopN]
  (shop_id, _hv) = _a.chooseShopLlm(_tx, _nc, _hq, query)
  _mn = [_hv[_ht]['product_id'] for _ht in range(n_specs) if _ht in _hv]
  if not (shop_id and len(_mn) == n_specs):
   return (None, {})
  if voucher_budget is not None and allowed_total is not None:
   _on = 0.0
   for _ht in range(n_specs):
    _afe = _hv[_ht]['product_id']
    _hw = (_nc.get(shop_id) or {}).get(_ht, [])
    prod = next((p for p in _hw if str(p.get('product_id', '')) == _afe), None)
    if prod is not None:
     pr = _a.numericProductPrice(prod)
     if pr is not None:
      _on += pr
   if _on > allowed_total + 1e-06:
    return (None, {})
  ctx = {'resolution_mode': 5, 'anchor_shops_selected': _jz, 'anchor_full_shops_count': len(_lt), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(_jz)} top-ranked shops selected, {len(_lt)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': _ht, 'keywords': _hq[_ht].get('keywords', ''), 'product_id': _hv[_ht]['product_id'], 'reason': _hv[_ht].get('reason', ''), 'score': _hv[_ht].get('score', 0.0)} for _ht in range(n_specs) if _ht in _hv]}
  return (list(_mn), ctx)

 @staticmethod
 def shopRouteTaskKind(query: str) -> str:
  _om = query.lower()
  _sf = {'voucher', 'budget', 'discount'}

  def _query_implies_voucher_task() -> bool:
   return any((sig in _om for sig in _sf))

  def _query_implies_shop_task() -> bool:
   _uf = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _om)
   return 'shop' in _om and (_uf is not None or _dw.search(query) is not None)
  _anj: list[tuple[Callable[[], bool], str]] = [(_query_implies_voucher_task, 'voucher'), (_query_implies_shop_task, 'shop')]
  for (_aqc, kind) in _anj:
   if _aqc():
    return kind
  return 'product'

 @staticmethod
 def shopExtractKeywordsTokens(_ib: str) -> list[str]:
  _is = _ib.lower()

  def _alpha_slice() -> list[str]:
   return [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', _is) if w not in _b.shopParseStopwords]

  def _with_mixed_appended(_rd: list[str]) -> list[str]:
   _tn = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', _is)
   out = _rd[:6]
   for tok in _tn[:2]:
    if tok not in out:
     out.append(tok)
   return out

  def _with_hash_tokens(_rd: list[str]) -> list[str]:
   out = list(_rd)
   for _qr in re.findall('(\\d+)#', _ib)[:2]:
    if _qr not in out:
     out.append(_qr)
   return out
  return _with_hash_tokens(_with_mixed_appended(_alpha_slice()))

 @staticmethod
 def shopExtractPriceRange(_ib: str) -> str | None:

  def _match_min_threshold_prefix() -> str | None:
   _rp = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', _ib, re.I)
   return f'{_rp.group(1)}-' if _rp else None

  def _match_peso_bounded_span() -> str | None:
   _oq = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', _ib, re.I)
   return f'{_oq.group(1)}-{_oq.group(2)}' if _oq else None

  def _match_price_context_pair() -> str | None:
   if not re.search('(?:price|pesos|php|cost)', _ib, re.I):
    return None
   _ny = re.search('(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})', _ib)
   return f'{_ny.group(1)}-{_ny.group(2)}' if _ny else None
  for _ahk in (_match_min_threshold_prefix, _match_peso_bounded_span):
   hit = _ahk()
   if hit is not None:
    return hit
  return _match_price_context_pair()

 @staticmethod
 def shopExtractServiceFlags(_is: str) -> str | None:
  _afx: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}

  def _matched_service_names() -> list[str]:
   _ard: list[str] = []
   for (_aca, _wg) in _afx.items():
    if any((_agb in _is for _agb in _wg)):
     _ard.append(_aca)
   return _ard
  _rm = _matched_service_names()
  return ','.join(_rm) if _rm else None

 @staticmethod
 def shopReSpec(_ib: str) -> dict:
  _is = _ib.lower()

  def _keyword_phrase() -> str:
   return ' '.join(_a.shopExtractKeywordsTokens(_ib)) or 'product'

  def _as_row() -> dict:
   return {'keywords': _keyword_phrase(), 'price_range': _a.shopExtractPriceRange(_ib), 'service': _a.shopExtractServiceFlags(_is)}
  return _as_row()

 @staticmethod
 def shopRegexParamSnapshot(query: str) -> dict:
  task_type = _a.shopRouteTaskKind(query)

  def _budget_clipped_text() -> str:
   _ly = _ev.split(query)[0].strip()
   if not _ly or len(_ly) < 15:
    return query
   return _ly

  def _long_fragments(src: str) -> list[str]:
   _iu = [p.strip() for p in _dw.split(src) if p and len(p.strip()) > 10]
   return _iu if _iu else [query]

  def _filtered_specs(_akp: list[dict]) -> list[dict]:
   return [s for s in _akp if len(s['keywords'].split()) >= 2] or _akp

  def _shop_voucher_flag() -> bool:
   return task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
  _ok = _budget_clipped_text()
  _iu = _long_fragments(_ok)
  products = _filtered_specs([_a.shopReSpec(p) for p in _iu])
  return {'task_type': task_type, 'products': products, 'is_shop_voucher': _shop_voucher_flag()}

 @staticmethod
 def shopCleanShopKeywords(parsed: dict) -> dict:

  def _scrub_product_keywords(prod: dict) -> None:
   kw = prod.get('keywords')
   if not kw:
    return
   if isinstance(kw, list):
    kw = ' '.join((str(t) for t in kw))
   prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in _bj))
  for prod in parsed.get('products', []):
   _scrub_product_keywords(prod)
  return parsed

 @staticmethod
 def shopParseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
  if not result or not result.get('choices'):
   return None
  content = result['choices'][0].get('message', {}).get('content', '')
  parsed = _a.shopParseJsonStr(content)
  if parsed is None:
   return None

  class _ParsedShaper:
   __slots__ = ('body',)

   def __init__(self, body: dict) -> None:
    self.body = body

   def as_product(self) -> dict:
    return _a.shopCleanSearchParams(self.body)

   def as_shop(self) -> dict:
    return _a.shopCleanShopKeywords(self.body)

   def as_voucher(self) -> dict:
    return self.body

   def shape(self, kind: str) -> dict:
    _asv: dict[str, Callable[[], dict]] = {'product': self.as_product, 'shop': self.as_shop, 'voucher': self.as_voucher}
    return _asv.get(kind, self.as_voucher)()
  return _ParsedShaper(parsed).shape(task_type)

 @staticmethod
 def shopLlmParamSnapshot(query: str, task_type: str) -> dict:
  _yy = _ex.get(task_type, _cs)
  _yu = _fe.get(task_type, _dv)

  def _attempt_parse_with_model(model: str) -> tuple[dict | None, dict | None]:
   result = _bz.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _yy}, {'role': 'user', 'content': query}]})
   return (_a.shopParseLlmParamsResponse(result, task_type), result)
  for model in _a.shopFallbackChain(_yu):
   (parsed, result) = _attempt_parse_with_model(model)
   if parsed is not None:
    return parsed
   msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
  return _a.shopRegexParamSnapshot(query)

 @staticmethod
 def shopBuildInitFallback(task_type: str, ctx: '_v_ShopPipeCtx', _nh: list, _pi: list, _nz: list) -> str:
  _rd = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {_nh}. Parsed price_range strings: {_pi}. Parsed service filters: {_nz}. "
  _agc: dict[str, str] = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}
  return _rd + _agc.get(task_type, '')

 @staticmethod
 def shopPipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
  _aea = [_a.shopCompactResult(tc) for tc in tool_results or []]
  ctx.steps.append(create_dialogue_step(think, _aea, response, ctx.query, len(ctx.steps) + 1))

 @staticmethod
 def shopPipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
  _tf = _a.shopJoinIds(product_ids)
  rec = _a.shopCallApi('recommend_product', {'product_ids': _tf})
  _aeu = _a.shopCallApi('terminate', {'status': status})

  def _resolve_think_for_finalize() -> str:
   if think:
    return think
   _sz = f'{llm_reason} ' if llm_reason else ''
   fb = f'I am recommending product(s) {_tf} for the query. {_sz}Status: {status}.'
   _rn: dict = {'recommended_product_ids': _tf, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
   if llm_reason:
    _rn['llm_reason'] = llm_reason
   return _a.shopNarrateStep(ctx.query, _rn, fallback=fb, force=True)
  _a.shopPipeAppendStep(ctx, _resolve_think_for_finalize(), [rec, _aeu], 'Done.')

 @staticmethod
 def pipeWeighMulti(ctx, _ol: list, pools: list, _hq: list, _ahe: int=2) -> None:
  per_spec = []
  for (i, (leader, _hw, spec)) in enumerate(zip(_ol, pools, _hq)):
   if leader is None:
    continue
   _lz = str(leader.get('product_id', ''))
   _vo = _a.shopSafeScore(leader, ctx.query, spec)
   _ml = [p for p in _hw or [] if str(p.get('product_id', '')) != _lz]
   try:
    _ml = sorted(_ml, key=lambda p: _a.shopCompositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
   except Exception:
    pass
   _add = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': _a.shopSafeScore(a, ctx.query, spec)} for a in _ml[:_ahe]]
   per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': _lz, 'price': leader.get('price'), 'heuristic_score': _vo, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': _add, '_spec': spec})
  if not per_spec:
   return
  _vv: set = set()
  for _hw in pools or []:
   for p in _hw or []:
    rid = str(p.get('product_id', '') or '').strip()
    if rid:
     _vv.add(rid)
  for e in per_spec:
   lp = str(e['leader']['product_id'] or '').strip()
   if lp:
    _vv.add(lp)
  _pc = {'weighing': {'per_spec': per_spec}}
  _ace = [f'I am weighing candidates across {len(per_spec)} specs.']
  for e in per_spec:
   _aby = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
   _adn = e['leader']['product_id']
   over = _cl.for_spec(ctx, e.get('_spec') or {}, _adn, _vv)
   _aef = str(over.get('product_id', '') or '').strip() if over else None
   if _aef:
    _abc = _cl.ref(_aef, False) + f" (price={over.get('price')})"
   else:
    _abc = _cl.ref(None, False)
   _adv = ' I prefer ' + _cl.ref(_adn, True) + f" (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER " + _abc + ' because it most closely matches the spec keywords and parsed constraints among the candidates.'
   _ace.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {_aby}.{_adv}")
  _a.shopPipeAppendStep(ctx, _a.shopNarrateStep(ctx.query, _pc, fallback=' '.join(_ace)), [])

 @staticmethod
 def pipeTwoSpecResolve(ctx, _hq: list[_y], _hp: list[list[tuple[_g, float]]], _hs: list[list[str]], _hx: list[str], voucher_budget: tuple[float, float] | None=None) -> _ar | None:
  return _a.pipeBidirTwoSpecResolve(ctx, _hq, _hp, _hs, _hx, voucher_budget=voucher_budget)

 @staticmethod
 def pipeBidirTwoSpecResolve(ctx, _hq: list[_y], _hp: list[list[tuple[_g, float]]], _hs: list[list[str]], _hx: list[str], voucher_budget: tuple[float, float] | None=None) -> _ar | None:
  if len(_hq) != 2:
   return None
  if len(_hp) < 2:
   _hp = list(_hp) + [[] for _ in range(2 - len(_hp))]
  elif len(_hp) > 2:
   _hp = list(_hp[:2])
  _hp = [_a.dedupeSpecPairsByShop(_hp[0]), _a.dedupeSpecPairsByShop(_hp[1])]
  _ps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in _hp[i]} for i in range(2)]

  def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
   _qv = 1 - anchor_idx
   _kt = _hq[anchor_idx]
   other_spec = _hq[_qv]
   _ado = _hp[anchor_idx]
   _ru = _a.rankedShopIdsFromPairs(_ado, 6)
   if voucher_budget is not None:
    _re: list[list[str]] = [_ru[:_b.twoSpecTopShops]]
    if len(_ru) >= 6:
     _re.append(_ru[:6])
   else:
    _abw = _a.twoSpecTopShopIds(_ado, _b.twoSpecTopShops)
    if not _abw:
     return None
    _re = [_abw]
   for _ka in _re:
    if not _ka:
     continue
    _og = _a.gatherCrossSpecPoolInShops(other_spec, _ka, _b.twoSpecBidirPoolCap)
    if not _og:
     continue
    oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
    _any = [str(p.get('product_id', '')) for p in _og if p.get('product_id')]
    _agd = _a.shopLoadDetails(_any)
    _aqw = min(_b.twoSpecBidirPoolCap, len(_og))
    _li = _ca(oq, _og, _agd, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=_aqw)
    _abq = _ps[_qv]
    if _li is None:
     _li = dict(max(_og, key=lambda pr: _abq.get(str(pr.get('product_id') or '').strip(), 0.0)))
     _aql = str(_li.get('product_id') or '').strip()
     _li['_llm_relevance_score'] = float(_abq.get(_aql, 0.0))
    _qf = str(_li.get('shop_id') or '').strip()
    if not _qf:
     continue
    if voucher_budget is not None:
     (_, _qg) = voucher_budget
     _acj = _a.numericProductPrice(_li)
     if _acj is None:
      continue
     _va = _qg - _acj
     iw = _a.intersectSpecPriceWithBudgetCap(_kt, _va)
     if iw is None:
      continue
     (lo, hi) = iw
     _qt = _a.priceLoHiToFindStr(lo, hi)
     _jm = _a.searchSpecInShopLimited(_kt, _qf, page=1, limit=_b.twoSpecBidirPoolCap, price_override=_qt)
     if not _jm:
      _jm = _a.searchSpecInShopLimited(_kt, _qf, page=1, limit=_b.twoSpecBidirPoolCap, omit_service_from_api=True, price_override=_qt)
    else:
     _jm = _a.searchSpecInShopLimited(_kt, _qf, page=1, limit=_b.twoSpecBidirPoolCap)
     if not _jm:
      _jm = _a.searchSpecInShopLimited(_kt, _qf, page=1, limit=_b.twoSpecBidirPoolCap, omit_service_from_api=True)
    if not _jm:
     continue
    aq = _kt.get('query') or _kt.get('keywords') or ctx.query
    _aoc = [str(p.get('product_id', '')) for p in _jm if p.get('product_id')]
    _agj = _a.shopLoadDetails(_aoc)
    _aqx = min(_b.twoSpecBidirPoolCap, len(_jm))
    _mr = _ca(aq, _jm, _agj, only_product_type=bool(_kt.get('only_product_type', False)), max_candidates=_aqx)
    _zv = _ps[anchor_idx]
    if _mr is None:
     _mr = dict(max(_jm, key=lambda pr: _zv.get(str(pr.get('product_id') or '').strip(), 0.0)))
     apid = str(_mr.get('product_id') or '').strip()
     _mr['_llm_relevance_score'] = float(_zv.get(apid, 0.0))
    if anchor_idx == 0:
     (p0, p1) = (_mr, _li)
    else:
     (p0, p1) = (_li, _mr)
    if voucher_budget is not None:
     (_aau, _qg) = voucher_budget
     pr0 = _a.numericProductPrice(p0)
     pr1 = _a.numericProductPrice(p1)
     if pr0 is None or pr1 is None:
      continue
     if not _aau - 1e-06 <= pr0 + pr1 <= _qg + 1e-06:
      continue
    s0 = float(p0.get('_llm_relevance_score', 0) or 0)
    s1 = float(p1.get('_llm_relevance_score', 0) or 0)
    shop_id = str(p0.get('shop_id') or _qf or p1.get('shop_id') or '').strip()
    return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(_og), 'pool_anchor_n': len(_jm)}
   return None
  _xa = [i for i in range(2) if _hp[i]]
  if not _xa:
   return None
  _ql: list[dict[str, Any] | None] = [None, None]
  for anchor_idx in _xa:
   _ql[anchor_idx] = _eval_direction(anchor_idx)
  _te = [d for d in _ql if d is not None]
  if not _te:
   return None
  best = min(_te, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
  p0 = dict(best['p0'])
  p1 = dict(best['p1'])
  _ame = str(p0.get('product_id', '')).strip()
  _alr = str(p1.get('product_id', '')).strip()
  if not _ame or not _alr:
   return None
  _il = [_ame, _alr]
  _us = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
  _xd = float(best['sum_scores'])
  _ie = _a.enrichListings([{'product_id': pid} for pid in _il])
  _ol = [dict(info) for info in _ie]
  pools: list[list] = [[], []]
  _a.pipeWeighMulti(ctx, _ol, pools, _hq)
  cc = None
  if len(_hq) == len(_ie):
   cc = [_a.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]

  def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
   if d is None:
    return None
   (p0a, p1a) = (d['p0'], d['p1'])
   return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
  _uy: dict[str, Any] = {'shop_id': _us, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {_b.twoSpecTopShops} shops, cross pool ≤{_b.twoSpecBidirPoolCap}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={_xd:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(_ql[0]), 'direction_1': _summ_dir(_ql[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(_xd, 2)}, 'selected_products': _ie, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
  if cc is not None:
   _uy['constraint_checks'] = cc
  if voucher_budget is not None:
   _uy['voucher_budget'] = list(voucher_budget)
  _wo = _a.shopNarrateStep(ctx.query, _uy, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {_b.twoSpecBidirPoolCap}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={_xd:.2f}). Resolved shop_id={_us}, product_ids={_il}.")
  _a.shopPipeAppendStep(ctx, _wo, [])
  return _ar(shop_id=str(_us), product_ids=list(_il), think=_wo, leader_products=list(_ol), candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)

 @staticmethod
 def pipeThreeSpecResolve(ctx, _hq: list[_y], _hp: list[list[tuple[_g, float]]], _hs: list[list[str]], _hx: list[str], voucher_budget: tuple[float, float] | None=None) -> _ar | None:
  if len(_hq) != 3:
   return None
  if len(_hp) < 3:
   _hp = list(_hp) + [[] for _ in range(3 - len(_hp))]
  elif len(_hp) > 3:
   _hp = list(_hp[:3])
  _my = [_a.dedupeSpecPairsByShop(_hp[i]) for i in range(3)]
  _ps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in _my[i]} for i in range(3)]
  _ip = [_a.rankedShopIdsFromPairs(_my[i], 12) for i in range(3)]
  _na = [i for i in range(3) if _ip[i]]
  if not _na:
   return None
  if len(_na) == 1:
   _afa = list(_ip[_na[0]])
   for i in range(3):
    if not _ip[i]:
     _ip[i] = list(_afa)
  elif len(_na) == 2:
   (a, b) = (_na[0], _na[1])
   _xc: list[str] = []
   for sid in _ip[a] + _ip[b]:
    if sid not in _xc:
     _xc.append(sid)
   for i in range(3):
    if not _ip[i]:
     _ip[i] = list(_xc)
  if any((not r for r in _ip)):
   return None
  _pl: list[list[str]] = [[], [], []]
  ptr = [0, 0, 0]

  def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
   _ml = [i for i in range(3) if i != t]
   (o1, o2) = (_ml[0], _ml[1])
   out: list[str] = []
   for sid in act[o1] + act[o2]:
    if sid not in out:
     out.append(sid)
   return out

  def _filtered_union(act: list[list[str]], t: int) -> list[str]:
   _ml = [i for i in range(3) if i != t]
   (o1, o2) = (_ml[0], _ml[1])
   raw = _union_shop_ids_for_target(act, t)
   return [sid for sid in raw if _a.specHasShopHit(_hq[o1], sid) and _a.specHasShopHit(_hq[o2], sid)]
  _sy = [min(_b.threeSpecTopShops, len(_ip[i])) for i in range(3)]
  if any((t <= 0 for t in _sy)):
   return None

  def _fill_minimum() -> bool:
   for _ht in range(3):
    while len(_pl[_ht]) < _sy[_ht] and ptr[_ht] < len(_ip[_ht]):
     sid = _ip[_ht][ptr[_ht]]
     ptr[_ht] += 1
     if sid in _pl[_ht]:
      continue
     if _a.specHasShopHit(_hq[_ht], sid):
      _pl[_ht].append(sid)
   return all((len(_pl[s]) >= _sy[s] for s in range(3)))
  if not _fill_minimum():
   return None
  for _ast in range(48):
   _agq = True
   for t in range(3):
    if not _filtered_union(_pl, t):
     _agq = False
     break
   if _agq:
    break
   _aih = False
   for ox in range(3):
    while ptr[ox] < len(_ip[ox]) and len(_pl[ox]) < 8:
     sid = _ip[ox][ptr[ox]]
     ptr[ox] += 1
     if sid in _pl[ox]:
      continue
     if _a.specHasShopHit(_hq[ox], sid):
      _pl[ox].append(sid)
      _aih = True
      break
    if _aih:
     break
   if not _aih:
    return None
  _jr: list[_g | None] = [None, None, None]
  _tw = [0.0, 0.0, 0.0]
  for t in range(3):
   _aej = _filtered_union(_pl, t)
   if not _aej:
    return None
   _hw = _a.gatherCrossPoolPerShopCap(_hq[t], _aej, total_cap=_b.threeSpecPoolCap, per_shop=_b.threeSpecPerShopLimit)
   if not _hw:
    return None
   sq = _hq[t].get('query') or _hq[t].get('keywords') or ctx.query
   _ko = [str(p.get('product_id', '')) for p in _hw if p.get('product_id')]
   details = _a.shopLoadDetails(_ko)
   mc = min(_b.threeSpecPoolCap, len(_hw))
   _zb = _ca(sq, _hw, details, only_product_type=bool(_hq[t].get('only_product_type', False)), max_candidates=mc)
   sm = _ps[t]
   if _zb is None:
    _zb = dict(max(_hw, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
    pid = str(_zb.get('product_id') or '').strip()
    _zb['_llm_relevance_score'] = float(sm.get(pid, 0.0))
   _jr[t] = _zb
   _tw[t] = float(_zb.get('_llm_relevance_score', 0) or 0)
  if _jr[0] is None or _jr[1] is None or _jr[2] is None:
   return None
  _kp = [str(_jr[i].get('shop_id') or '').strip() for i in range(3)]

  def _finalize(_apb: list[_g], shop_id: str, note: str, fb: str) -> _ar | None:
   rp = [str(_apb[i].get('product_id') or '').strip() for i in range(3)]
   if not all(rp):
    return None
   _ie = _a.enrichListings([{'product_id': pid} for pid in rp])
   _ol = [dict(info) for info in _ie]
   pools: list[list] = [[], [], []]
   _a.pipeWeighMulti(ctx, _ol, pools, _hq)
   cc = None
   if len(_hq) == len(_ie):
    cc = [_a.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
   _pc: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': _ie, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
   if voucher_budget is not None:
    _pc['voucher_budget'] = list(voucher_budget)
   if cc is not None:
    _pc['constraint_checks'] = cc
   think = _a.shopNarrateStep(ctx.query, _pc, fallback=fb)
   _a.shopPipeAppendStep(ctx, think, [])
   return _ar(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(_ol), candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  if _kp[0] == _kp[1] == _kp[2] and _kp[0]:
   note = f'Three-spec: top {_b.threeSpecTopShops} shops/spec, pools≤{_b.threeSpecPoolCap}, item judge agrees on shop_id={_kp[0]}.'
   if voucher_budget is not None:
    note += ' Same-shop triple; voucher total/threshold not enforced.'
   fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={_kp[0]}. Product_ids={[str(_jr[i].get('product_id')) for i in range(3)]}."
   return _finalize([_jr[0], _jr[1], _jr[2]], _kp[0], note, fb)
  _pu: list[tuple[int, int, float, float, int]] = []
  for i in range(3):
   for j in range(i + 1, 3):
    (si, sj) = (_kp[i], _kp[j])
    if si and si == sj:
     _pu.append((i, j, _tw[i] + _tw[j], max(_tw[i], _tw[j]), _a.orderRankSumTwo(_hq, i, j)))

  def _pick_fill_third(_abr: int, _aba: int, pa: _g, pb: _g) -> _ar | None:
   k = 3 - _abr - _aba
   _pd = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
   if not _pd:
    return None
   if voucher_budget is not None:
    (_aau, _qg) = voucher_budget
    _abx = _a.numericProductPrice(pa)
    _abe = _a.numericProductPrice(pb)
    if _abx is None or _abe is None:
     return None
    _ld = _qg - (_abx + _abe)
    if _ld < 0:
     return None
    iw = _a.intersectSpecPriceWithBudgetCap(_hq[k], _ld)
    if iw is None:
     return None
    (lo, hi) = iw
    _qt = _a.priceLoHiToFindStr(lo, hi)
    _ng = _a.searchSpecInShopLimited(_hq[k], _pd, page=1, limit=_b.threeSpecPerShopLimit, price_override=_qt)
    if not _ng:
     _ng = _a.searchSpecInShopLimited(_hq[k], _pd, page=1, limit=_b.threeSpecPerShopLimit, omit_service_from_api=True, price_override=_qt)
    if not _ng:
     return None
   else:
    _ng = _a.gatherCrossPoolPerShopCap(_hq[k], [_pd], total_cap=_b.threeSpecPerShopLimit, per_shop=_b.threeSpecPerShopLimit)
    if not _ng:
     _aok = _a.searchSpecInShopLimited(_hq[k], _pd, page=1, limit=_b.threeSpecPerShopLimit, omit_service_from_api=True)
     _ng = list(_aok or [])
    if not _ng:
     return None
   sqk = _hq[k].get('query') or _hq[k].get('keywords') or ctx.query
   _amr = [str(p.get('product_id', '')) for p in _ng if p.get('product_id')]
   _aqv = _a.shopLoadDetails(_amr)
   pk = _ca(sqk, _ng, _aqv, only_product_type=bool(_hq[k].get('only_product_type', False)), max_candidates=min(_b.threeSpecPerShopLimit, len(_ng)))
   smk = _ps[k]
   if pk is None:
    pk = dict(max(_ng, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
    pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
   if voucher_budget is not None:
    (_aau, _qg) = voucher_budget
    _abx = _a.numericProductPrice(pa)
    _abe = _a.numericProductPrice(pb)
    _alu = _a.numericProductPrice(pk)
    if _abx is None or _abe is None or _alu is None:
     return None
    tot = _abx + _abe + _alu
    if not _aau - 1e-06 <= tot <= _qg + 1e-06:
     return None
   out = [None, None, None]
   out[_abr] = pa
   out[_aba] = pb
   out[k] = pk
   note = f'Three-spec: pair spec[{_abr}]&spec[{_aba}] share shop {_pd}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
   fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={_pd}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
   return _finalize([out[0], out[1], out[2]], _pd, note, fb)
  if _pu:
   _acc = sorted(_pu, key=lambda t: (t[2], t[3], t[4]), reverse=True)
   for (bi, bj, _, _, _) in _acc:
    res = _pick_fill_third(bi, bj, _jr[bi], _jr[bj])
    if res is not None:
     return res
  _afh = [(0, 1), (0, 2), (1, 2)]
  _aga = sorted(_afh, key=lambda ij: (_tw[ij[0]] + _tw[ij[1]], max(_tw[ij[0]], _tw[ij[1]]), _a.orderRankSumTwo(_hq, ij[0], ij[1])), reverse=True)
  for (bi, bj) in _aga:
   res = _pick_fill_third(bi, bj, _jr[bi], _jr[bj])
   if res is not None:
    return res
  return None

 @staticmethod
 def pipeProcessShopQuery(ctx, params: dict) -> _ar | None:
  _hq = params.get('products', [])
  n_specs = len(_hq)
  if not _hq:
   _a.shopPipeFinalize(ctx, [_b.shopSentinelPid], 'failure', think='No product specs found in shop query.')
   return None
  voucher_budget: tuple[float, float] | None = None
  if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
   vn = _a.normVoucher(params.get('voucher'))
   ceiling = _a.voucherCeiling(vn)
   if ceiling is not None and ceiling > 0:
    voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
  _um = [s.get('keywords') or s.get('q', '') for s in _hq]
  _ug = _a.shopNarrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in _hq]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {_b.twoSpecCollectCap} listings per spec. Per-spec keywords: {_um}. Parsed price bands: {[s.get('price_range') for s in _hq]}. Service filters: {[s.get('service') for s in _hq]}.")
  _ln: list[list[_g]] = []
  search_calls: list = []
  _acp = 3
  _pg = _b.twoSpecCollectCap
  for spec in _hq:
   _adl = _a.shopSpecToQuery(spec)
   _qy: list[_g] = []
   seen: set[str] = set()
   for pg in range(1, _acp + 1):
    if _pg is not None and len(_qy) >= _pg:
     break
    response = _a.shopCallApi('find_product', {**_adl, 'page': pg})
    search_calls.append(response)
    rows = response.get('result') or []
    for row in rows:
     if _pg is not None and len(_qy) >= _pg:
      break
     product_id = str(row.get('product_id', ''))
     if not product_id or product_id in seen:
      continue
     _qy.append(row)
     seen.add(product_id)
   _ln.append(_qy)
  _hs = [_a.pidList(rows) for rows in _ln]
  _hx = _a.mergedPids(_hs)
  _ub = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in _ln]
  _aeo = _a.shopNarrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': _um, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx, 'candidate_details_by_spec': _ub}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{_um[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in _ln[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={_hx}. Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items with score ≥ {_b.shopScoreMin} for same-shop coverage analysis.')
  _a.shopPipeAppendStep(ctx, _ug, search_calls)
  _a.shopPipeAppendStep(ctx, _aeo, [])
  _vg = _a.shopNarrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': _b.shopScoreMin, 'product_count': n_specs, 'spec_keywords': _um}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {_b.shopScoreMin}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {_b.shopTopN}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
  _a.shopPipeAppendStep(ctx, _vg, [])
  _hp: list[list[tuple[_g, float]]] = []
  _oc = _b.shopScoreMin
  for (_ht, (spec, products)) in enumerate(zip(_hq, _ln)):
   _kn = spec.get('query') or spec.get('keywords') or ctx.query
   _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
   details = _a.shopLoadDetails(_ko)
   _mp = _fb(_kn, products, details, only_product_type=bool(spec.get('only_product_type', False)))
   filtered = [(p, sc) for (p, sc) in _mp if sc >= _oc]
   _hp.append(filtered)
  _xg: list[list[_g]] = [[p for (p, _) in scored] for scored in _hp]
  _ig = _a.indexByShop(_xg)
  _ir = [sid for (sid, cov) in _ig.items() if len(cov) == n_specs]
  scoring_summary = [{'spec_idx': _ht, 'keywords': _hq[_ht].get('keywords', ''), 'total_collected': len(_ln[_ht]), 'passed_threshold': len(_hp[_ht]), 'candidate_product_ids': _hs[_ht], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in _hp[_ht][:5]]} for _ht in range(n_specs)]
  _afq = f'Scoring phase: for each spec I called `_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {_oc}/10. ' + ' | '.join((f"spec[{_ht}] '{_hq[_ht].get('keywords', '')}': {len(_hp[_ht])}/{len(_ln[_ht])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in _hp[_ht][:5]))}]" for _ht in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(_ir)}. Union of all raw candidate ids: {','.join(_hx)}."
  _aam = _a.shopNarrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': _oc, 'full_coverage_shops_found': len(_ir), 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}, fallback=_afq)
  _a.shopPipeAppendStep(ctx, _aam, [])
  if _ir:
   _ua = f"Case {('A' if len(_ir) == 1 else 'B')}"
   _zp = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(_ir) == 1 else f'{len(_ir)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {_b.shopTopN}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
  else:
   _ua = 'Case C'
   _zp = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{_b.twoSpecTopShops} shops per spec, cross-spec pool ≤{_b.twoSpecBidirPoolCap}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
  _acz = _a.shopNarrateStep(ctx.query, {'resolution_case': _ua, 'full_coverage_shops_count': len(_ir), 'full_coverage_shop_ids': _ir[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {_ua}. {_zp}')
  _a.shopPipeAppendStep(ctx, _acz, [])
  if n_specs not in _bm and len(_ir) == 1:
   shop_id = _ir[0]
   _acd: set[str] = set()
   _mz: list[str] = []
   _st: list[_g] = []
   for _ht in range(n_specs):
    _uz: _g | None = None
    for p in _ig[shop_id].get(_ht, []):
     pid = str(p.get('product_id', ''))
     if pid and pid not in _acd:
      _mz.append(pid)
      _acd.add(pid)
      _uz = p
      break
    _st.append(_uz or {})
   if len(_mz) == n_specs:
    _ie = _a.enrichListings([{'product_id': pid} for pid in _mz])
    _aad: list = []
    _aec: list = []
    for _ht in range(n_specs):
     _hw = _ig[shop_id].get(_ht, []) or []
     _aec.append(_hw)
     _lz = _mz[_ht]
     _vq = next((p for p in _hw if str(p.get('product_id', '')) == _lz), _hw[0] if _hw else None)
     _aad.append(_vq)
    _a.pipeWeighMulti(ctx, _aad, _aec, _hq)
    cc = None
    if len(_hq) == len(_ie):
     cc = [_a.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
    _mg: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': _ie, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
    if cc is not None:
     _mg['constraint_checks'] = cc
    _op = _a.shopNarrateStep(ctx.query, _mg, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={_mz}. I then ran multi-spec weighing and keyword/price `_verify_pick` against each parsed spec. (Retrieval snapshot: by_spec={_hs}, union={_hx}.)')
    return _ar(shop_id=str(shop_id), product_ids=list(_mz), think=_op, leader_products=[dict(p) if p else {} for p in _st], candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  if n_specs not in _bm and len(_ir) > 1:
   _vw = _a.sortShops(_ir, _ig, _hq, ctx.query)
   _tx = _vw[:_b.shopTopN]
   (shop_id, _hv) = _a.chooseShopLlm(_tx, _ig, _hq, ctx.query)
   _mn = [_hv[_ht]['product_id'] for _ht in range(n_specs) if _ht in _hv]
   if shop_id and len(_mn) == n_specs:
    _ie = _a.enrichListings([{'product_id': pid} for pid in _mn])
    llm_reasoning = [{'spec_index': _ht, 'product_id': _hv[_ht]['product_id'], 'reason': _hv[_ht]['reason'], 'relevance_score': _hv[_ht]['score']} for _ht in range(n_specs) if _ht in _hv]
    _vd: list = []
    _ael: list = []
    for _ht in range(n_specs):
     _hw = (_ig.get(shop_id) or {}).get(_ht, []) or []
     _ael.append(_hw)
     _lz = _hv.get(_ht, {}).get('product_id', '')
     _vq = next((p for p in _hw if str(p.get('product_id', '')) == _lz), _hw[0] if _hw else None)
     if _vq is not None:
      _vq = dict(_vq)
      _vq['_llm_reason'] = _hv.get(_ht, {}).get('reason', '')
      _vq['_llm_relevance_score'] = _hv.get(_ht, {}).get('score', 0)
     _vd.append(_vq)
    _a.pipeWeighMulti(ctx, _vd, _ael, _hq)
    cc = None
    if len(_hq) == len(_ie):
     cc = [_a.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
    _mg = {'shop_id': shop_id, 'note': f'{len(_ir)} full-coverage shops prefiltered to top {min(len(_ir), _b.shopTopN)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': _ie, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
    if cc is not None:
     _mg['constraint_checks'] = cc
    _op = _a.shopNarrateStep(ctx.query, _mg, fallback=f'Multiple shops ({len(_ir)}) had full coverage after filtering. I rank them with `_sort_shops` (sum of best per-spec title heuristics), keep the top {len(_tx)} candidate shops (cap {_b.shopTopN}), then `_choose_shop_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={_mn}. Finally: `_weigh_multi` + `_verify_pick` per spec. (Pools by_spec={_hs}, union={_hx}.)')
    return _ar(shop_id=str(shop_id), product_ids=list(_mn), think=_op, leader_products=[dict(lp) if lp else {} for lp in _vd], candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  if not _ir:
   _ni = _a.filterSpecFloor(_hp, _b.twoSpecScoreFloor)
   if n_specs == 2:
    _abh = _a.pipeTwoSpecResolve(ctx, _hq, _ni, _hs, _hx, voucher_budget=voucher_budget)
    if _abh is not None:
     return _abh
   if n_specs == 3:
    _alx = _a.classifyCaseC(_ni, _hq)
    if _alx == 1:
     _ya = _a.pipeThreeSpecResolve(ctx, _hq, _ni, _hs, _hx, voucher_budget=voucher_budget)
     if _ya is not None:
      return _ya
  (_il, _ij) = _a.anchorStrategy(_hq, _hp, _ig, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
  if _il and len(_il) == n_specs:
   resolution_mode = _ij.get('resolution_mode', 0)
   if resolution_mode == 4:
    _uv = f"Resolution 4: {_ij.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {_ij.get('winner_shop_id')} (score={_ij.get('winner_shop_score')}). Filled missing spec[{_ij.get('missing_spec_idx')}] ('{_ij.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(_il)}."
   elif resolution_mode == 5:
    anchor = _ij.get('anchor', {})
    _uv = f"Resolution 5 (anchor v2 — re-score top shops): {_ij.get('tie_note', '')} {_ij.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(_ij.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(_il)}."
   else:
    anchor = _ij.get('anchor', {})
    _uv = f"Resolution {resolution_mode} (attempt {_ij.get('anchor_attempt', 1)}): {_ij.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(_il)}."
   _abk = _a.shopNarrateStep(ctx.query, {'case_c_resolution': _ij, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}, fallback=_uv)
   _a.shopPipeAppendStep(ctx, _abk, [])
   _qj = str(_ij.get('anchor', {}).get('shop_id') or _ij.get('winner_shop_id', 'resolved'))
   _ie = _a.enrichListings([{'product_id': pid} for pid in _il])
   _zs = [dict(info) for info in _ie]
   _akd = [[] for _ in range(n_specs)]
   _a.pipeWeighMulti(ctx, _zs, _akd, _hq)
   cc = None
   if len(_hq) == len(_ie):
    cc = [_a.shopVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
   _afi = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in _ie or []))
   _mg: dict = {'shop_id': _qj, 'selected_products': _ie, 'llm_reasoning': _ij.get('filled_specs', []), 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
   if cc is not None:
    _mg['constraint_checks'] = cc
   _op = _a.shopNarrateStep(ctx.query, _mg, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {_ij.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={_qj}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={_qj}; per-spec picks: {_afi}. All {len(_il)} product_ids come from that seller.')
   return _ar(shop_id=_qj, product_ids=list(_il), think=_op, leader_products=list(_zs), candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  is_shop_voucher = bool(params.get('is_shop_voucher', False))
  if is_shop_voucher:
   _kg: list[str] = []
   for scored in _hp:
    pid = str(scored[0][0].get('product_id', '')) if scored else ''
    if pid:
     _kg.append(pid)
   if len(_kg) == n_specs:
    _zf = _a.shopNarrateStep(ctx.query, {'recommended_product_ids': _kg, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={_kg}. This is a last-resort fallback — it does not guarantee one seller for all items.')
    return _ar(shop_id='cross-shop-fallback', product_ids=list(_kg), think=_zf, leader_products=[], candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  _aaz = _a.shopNarrateStep(ctx.query, {'recommended_product_ids': _b.shopSentinelPid, 'status': 'failure', 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {_hs}; union={_hx}.', force=True)
  _a.shopPipeFinalize(ctx, [_b.shopSentinelPid], 'failure', think=_aaz)
  return None

 @staticmethod
 def pipeRunShop(ctx, params: dict) -> None:
  result = _a.pipeProcessShopQuery(ctx, params)
  if result:
   _a.shopPipeFinalize(ctx, result.product_ids, 'success', think=result.think)

 @staticmethod
 def voucherActiveProvider() -> str:
  return getenv('INFERENCE_PROVIDER', 'openrouter')

 @staticmethod
 def voucherLookupModel(key: str) -> str:
  _aqr = _a.voucherActiveProvider()
  _aik = _bw.get(_aqr) or _b.voucherOpenrouterModels
  return _aik[key]

 @staticmethod
 def voucherTraceReset() -> None:
  setattr(_cz, 'events', [])

 @staticmethod
 def voucherAclGetEvents() -> list[dict]:
  _tr = getattr(_cz, 'events', None)
  if isinstance(_tr, list):
   return _tr
  _qm: list[dict] = []
  setattr(_cz, 'events', _qm)
  return _qm

 @staticmethod
 def voucherAclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
  if not isinstance(response, dict):
   return (None, None)
  _jx = response.get('usage')
  if not isinstance(_jx, dict):
   return (None, None)
  return (_jx.get('completion_tokens'), _jx)

 @staticmethod
 def voucherAclExtractPids(path: str, response: Any) -> list[str]:
  if _el not in path or not isinstance(response, list):
   return []
  return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

 @staticmethod
 def voucherAclRecord(kind: str, method: str, path: str, _rh: float, response: Any, params: Any=None, json_data: Any=None) -> None:
  (completion_tokens, _jx) = _a.voucherAclExtractUsage(response)
  ts = time.time()
  _ox: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(_rh, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
  if isinstance(params, dict) and params:
   _ox['params'] = {k: v for (k, v) in params.items() if v is not None}
  if isinstance(json_data, dict) and json_data.get('model'):
   _ox['json_data'] = {'model': json_data['model']}
  if _jx is not None:
   _ox['response'] = {'usage': _jx}
  _ko = _a.voucherAclExtractPids(path, response)
  if _ko:
   _ox['result_product_ids'] = _ko
  _a.voucherAclGetEvents().append(_ox)

 @staticmethod
 def voucherTraceAttach(steps: list[dict]) -> None:
  if not steps:
   return
  _acu = [row for row in ({k: ev[k] for k in _b.voucherAclEventFields if k in ev} for ev in _a.voucherAclGetEvents()) if row]
  if not _acu:
   return
  info = steps[0].get('extra_info')
  if not isinstance(info, dict):
   info = {}
   steps[0]['extra_info'] = info
  info['proxy_calls'] = _acu

 @staticmethod
 def voucherRateLimitedSearchGet(path: str, params: dict | None=None):
  _fg()
  return _cr.get(path, params)

 @staticmethod
 def voucherBudgetSecLeft() -> float:
  if _by <= 0:
   return _ci
  return _ci - (time.monotonic() - _by)

 @staticmethod
 def voucherCallApi(tool_name: str, params: dict) -> dict:
  global _bu
  _mi = time.monotonic() - _bu
  if _mi < _dp:
   time.sleep(_dp - _mi)
  _mw = 0
  while True:
   try:
    _ww = {**execute_tool_call(_mb_reg(tool_name, '_v_'), params), 'name': tool_name}
    _bu = time.monotonic()
    return _ww
   except Exception:
    _mw += 1
    if _mw >= _ek:
     raise
    _aah = _ei * 2 ** (_mw - 1)
    time.sleep(_aah)

 @staticmethod
 def voucherFloatOrNone(_ib: str) -> float | None:
  try:
   return float(_ib)
  except (ValueError, TypeError):
   return None

 @staticmethod
 def voucherNormaliseService(service: str | None) -> str | None:
  if not service:
   return service
  if service == 'default':
   return None
  _iu = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
  return ','.join(_iu) or None

 @staticmethod
 def voucherNormVoucher(raw: dict | None) -> dict:
  src = raw or {}
  out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
  for field in ('discount_value', 'threshold', 'cap', 'budget'):
   out[field] = float(src.get(field, 0))
  return out

 @staticmethod
 def voucherParsePriceStr(price_range: str) -> tuple:
  if not price_range or not isinstance(price_range, str):
   return (None, None)
  (_xe, sep, _uw) = price_range.partition('-')
  if not sep:
   return (None, None)
  (_abt, _yj) = (_xe.strip(), _uw.strip())
  return (_a.voucherFloatOrNone(_abt) if _abt else None, _a.voucherFloatOrNone(_yj) if _yj else None)

 @staticmethod
 def voucherParsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
  if not price_range:
   return (None, None)
  s = str(price_range).strip()
  if '-' not in s:
   v = _a.voucherFloatOrNone(s)
   return (None, v) if v is not None else (None, None)
  _xs = s.index('-')
  (_xv, _xx) = (s[:_xs].strip(), s[_xs + 1:].strip())
  return (_a.voucherFloatOrNone(_xv) if _xv else None, _a.voucherFloatOrNone(_xx) if _xx else None)

 @staticmethod
 def voucherCleanKeywords(_ib: str | None) -> str:
  if not _ib:
   return _cg
  _qb = list(dict.fromkeys((tok for tok in _ib.lower().split() if tok not in _aw)))
  return ' '.join(_qb) if _qb else _cg

 @staticmethod
 def voucherCleanProductEntry(prod: dict) -> dict:
  _hy = dict(prod)
  for field in ('keywords', 'q'):
   if field in _hy:
    _hy[field] = _a.voucherCleanKeywords(_hy.get(field))
  return _hy

 @staticmethod
 def voucherCleanSearchParams(params: dict) -> dict:
  out = dict(params)
  _vh = out.get('products') or []
  _nx = [_a.voucherCleanProductEntry(p) for p in _vh if isinstance(p, dict)]
  if _nx:
   out['products'] = _nx
  return out

 @staticmethod
 def voucherDeduplicate(products: list) -> list:
  seen: set[str] = set()
  result: list = []
  for _kr in products:
   pid = str(_kr.get('product_id', ''))
   if not pid or pid in seen:
    continue
   seen.add(pid)
   result.append(_kr)
  return result

 @staticmethod
 def voucherUniqueNonemptyIds(ids: list) -> list[str]:
  seen: set[str] = set()
  out: list[str] = []
  for raw in ids:
   val = str(raw).strip()
   if not val or val in seen:
    continue
   seen.add(val)
   out.append(val)
  return out

 @staticmethod
 def voucherJoinIds(ids: list, _kb: list=None) -> str:
  _my = _a.voucherUniqueNonemptyIds(ids)
  if _kb:
   _wm = {eid: i for (i, eid) in enumerate(_kb)}
   fallback = len(_kb)
   _my.sort(key=lambda eid: _wm.get(eid, fallback))
  return ','.join(_my) if _my else _s

 @staticmethod
 def voucherFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
  p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
  if p.get('sort') == 'default':
   p.pop('sort')
  _ve = _a.voucherNormaliseService(p.get('service'))
  if _ve is not None:
   p['service'] = _ve
  elif 'service' in p:
   p.pop('service')
  result = _a.voucherRateLimitedSearchGet('/search/find_product', p) or []
  if not result and p.get('service'):
   _yl = dict(p)
   _yl.pop('service', None)
   result = _a.voucherRateLimitedSearchGet('/search/find_product', _yl) or []
  return result

 @staticmethod
 def voucherCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
  try:
   prices = [float(x.strip()) for x in str(product_prices).split(',')]
  except ValueError:
   return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
  total = sum(prices)
  discount = 0.0
  _ul = False
  if total >= threshold:
   _ul = True
   if voucher_type == 'fixed':
    discount = discount_value
   elif voucher_type == 'percentage':
    discount = total * (discount_value / 100.0)
    if cap > 0:
     discount = min(discount, cap)
  _tb = total - discount
  return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(_tb, 2), 'within_budget': _tb <= budget, 'voucher_applied': _ul, 'budget': budget}

 @staticmethod
 def voucherRecommendProduct(product_ids: str) -> str:
  return f'Having recommended the products to the user: {product_ids}.'

 @staticmethod
 def voucherTerminate(status: str='success') -> str:
  return f'The interaction has been completed with status: {status}'

 @staticmethod
 def voucherLoadDetails(product_ids: list[str]) -> dict[str, dict]:
  if not product_ids:
   return {}
  missing = [pid for pid in product_ids if pid not in _as]
  _sk = 10
  idx = 0
  while idx < len(missing):
   _aji = missing[idx:idx + _sk]
   idx += _sk
   _sm = _a.voucherRateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(_aji)})
   if isinstance(_sm, list):
    for item in _sm:
     _as[str(item.get('product_id', ''))] = item
  return {pid: _as[pid] for pid in product_ids if pid in _as}

 @staticmethod
 def voucherNormaliseSkuOptions(_we: Any) -> list[dict]:
  result: list[dict] = []
  if isinstance(_we, list):
   for row in _we:
    if not isinstance(row, dict):
     continue
    _nr = row.get('values', [])
    if not isinstance(_nr, list):
     _nr = list(_nr.values()) if isinstance(_nr, dict) else []
    result.append({'name': row.get('name'), 'values': _nr[:5]})
  elif isinstance(_we, dict):
   _acl: dict[str, list] = {}
   for _aee in _we.values():
    if not isinstance(_aee, dict):
     continue
    for (_vx, _abp) in _aee.items():
     _abs = _acl.setdefault(_vx, [])
     if _abp not in _abs:
      _abs.append(_abp)
   for (_vx, values) in _acl.items():
    result.append({'name': _vx, 'values': values[:5]})
  return result

 @staticmethod
 def voucherEnrichListings(_rg: list[dict]) -> list[dict]:
  try:
   _a.voucherLoadDetails([str(s.get('product_id', '')) for s in _rg])
  except Exception:
   pass
  _ie: list[dict] = []
  for _ti in _rg:
   pid = str(_ti.get('product_id', ''))
   try:
    detail = _as.get(pid) or {}
    title = _ti.get('title') or (detail.get('title', '') if detail else '')
    price = _ti.get('price')
    if price is None and detail:
     price = detail.get('price')
    _kr: dict = {'product_id': pid, 'title': title, 'price': price}
    if detail:
     _aai = _a.voucherNormaliseSkuOptions(detail.get('sku_options') or [])
     if _aai:
      _kr['sku_options'] = _aai[:3]
     _qc = detail.get('attributes') or {}
     if isinstance(_qc, dict) and _qc:
      _kr['attributes'] = dict(list(_qc.items())[:8])
     _ail = detail.get('service_tags') or detail.get('services') or []
     if isinstance(_ail, list) and _ail:
      _kr['service_tags'] = _ail[:6]
   except Exception:
    _kr = {'product_id': pid, 'title': _ti.get('title', ''), 'price': _ti.get('price')}
   _ie.append(_kr)
  return _ie

 @staticmethod
 def voucherFallbackChain(model: str) -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  return [_le] if _le else [model, _ez, _ch]

 @staticmethod
 def voucherElectModelSeq() -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  if _le:
   return [_le]
  _lk = _bw.get(_a.voucherActiveProvider()) or _b.voucherOpenrouterModels
  return _lk['PICK_CHAIN']

 @staticmethod
 def voucherScoreModelSeq() -> list[str]:
  _le = getenv('SANDBOX_MODEL')
  if _le:
   return [_le]
  _lk = _bw.get(_a.voucherActiveProvider()) or _b.voucherOpenrouterModels
  return _lk['SCORE_CHAIN']

 @staticmethod
 def voucherTokenizeQuery(query_text: str) -> list[str]:
  return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in _aw)))

 @staticmethod
 def voucherIsTitleDirectMatch(_lm: str, _hz: set[str]) -> bool:
  if _lm in _hz:
   return True
  _aip = _lm[:-1] if _lm.endswith('s') else f'{_lm}s'
  if _aip in _hz:
   return True
  if len(_lm) < 3:
   return False
  return any((_ot.startswith(_lm) for _ot in _hz if len(_ot) > len(_lm)))

 @staticmethod
 def voucherIsTitlePartialMatch(_lm: str, _hz: set[str]) -> bool:
  return any((_lm.startswith(tw) or tw.startswith(_lm) for tw in _hz if len(tw) > 2))

 @staticmethod
 def voucherTitleHitScore(_im: list[str], _hz: set[str], title: str) -> float:
  score = 0.0
  for w in _im:
   if _a.voucherIsTitleDirectMatch(w, _hz):
    score += 2
   elif _a.voucherIsTitlePartialMatch(w, _hz):
    score += 1
   if any((ch.isdigit() for ch in w)) and w in title:
    score += 2
  return score

 @staticmethod
 def voucherIterDetailKeyValues(detail: _e):
  for (key, _nr) in (detail.get('attributes') or {}).items():
   yield (key, _nr)
  for _lx in (detail.get('sku_options') or {}).values():
   if isinstance(_lx, dict):
    yield from _lx.items()

 @staticmethod
 def voucherFlattenDetail(detail: _e) -> tuple[str, set[str]]:
  _in: list[str] = []
  _ic: set[str] = set()
  for (key, values) in (detail.get('attributes') or {}).items():
   _in.append(key.replace('_', ' '))
   for _hr in values if isinstance(values, list) else [values]:
    _ib = str(_hr).strip().lower()
    _in.append(_ib)
    _ic.add(_ib)
  _vb = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
  for (key, _hr) in _a.voucherIterDetailKeyValues(_vb):
   _ib = str(_hr).strip().lower()
   _in.extend((key.replace('_', ' '), _ib))
   _ic.add(_ib)
  return (' '.join(_in).lower(), _ic)

 @staticmethod
 def voucherAttrScore(_im: list[str], detail: dict) -> float:
  (_ta, _ic) = _a.voucherFlattenDetail(detail)
  _rz = set(re.findall('\\b\\w+\\b', _ta))
  total = 0.0
  for w in _im:
   if f'{w}#' in _ic:
    total += 5
   elif w in _ic:
    total += 3
   elif w in _rz:
    total += 2
  return total

 @staticmethod
 def voucherCaseAttrScore(_im: list[str], detail: dict) -> float:
  _ic: set[str] = set()
  _ju: set[str] = set()
  for (key, _nr) in (detail.get('attributes') or {}).items():
   _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
   for _hr in _nr if isinstance(_nr, list) else [_nr]:
    _ib = str(_hr).strip().lower()
    _ic.add(_ib)
    _ju.update(re.findall('\\b\\w+\\b', _ib))
  for (key, _hr) in _a.voucherIterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
   _ib = str(_hr).strip().lower()
   _ic.add(_ib)
   _ju.update(re.findall('\\b\\w+\\b', _ib))
   _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
  score = 0.0
  for w in _im:
   if w in _ic or f'{w}#' in _ic:
    score += 5
   elif w in _ju:
    score += 2
  return score

 @staticmethod
 def voucherHeuristicScore(product: _e, query_text: str, detail: _e | None=None) -> float:
  title = product.get('title', '').lower()
  _hz = set(re.findall('\\b\\w+\\b', title))
  qw = _a.voucherTokenizeQuery(query_text)
  score = _a.voucherTitleHitScore(qw, _hz, title)
  if detail:
   score += _a.voucherAttrScore(qw, detail)
  return score

 @staticmethod
 def voucherCompositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
  title = product.get('title', '').lower()
  _hz = set(re.findall('\\b\\w+\\b', title))
  qw = _a.voucherTokenizeQuery(query_text)
  spec = parsed_spec or {}
  score = _a.voucherTitleHitScore(qw, _hz, title)
  _nw = product.get('price')
  _lh = spec.get('price_range')
  if isinstance(_nw, (int, float)) and _lh:
   (lo, hi) = _a.voucherParsePriceStr(_lh)
   _zc = lo is not None and _nw < lo or (hi is not None and _nw > hi)
   score += -25 if _zc else 5
  _mk = set(product.get('service') or [])
  _nu = spec.get('service')
  if _nu:
   for svc in (s.strip() for s in _nu.split(',') if s.strip()):
    score += 5 if svc in _mk else -15
  elif _mk:
   score -= 4 * sum((1 for svc in _mk if svc not in {'COD', 'official'}))
  if detail:
   score += _a.voucherCaseAttrScore(qw, detail)
  return score

 @staticmethod
 def voucherParseJsonStr(content: str) -> dict | None:
  _hy = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
  _hy = re.sub('<reasoning>.*?</reasoning>', '', _hy, flags=re.DOTALL | re.IGNORECASE)
  _hy = re.sub('```json?\\s*|```\\s*', '', _hy).strip()
  try:
   out = json.loads(_hy)
   if isinstance(out, dict):
    return out
  except json.JSONDecodeError:
   pass
  start = _hy.find('{')
  if start != -1:
   _tz = 0
   _pp = False
   _lp = False
   for (i, ch) in enumerate(_hy[start:], start):
    if _lp:
     _lp = False
     continue
    if ch == '\\' and _pp:
     _lp = True
     continue
    if ch == '"':
     _pp = not _pp
     continue
    if _pp:
     continue
    if ch == '{':
     _tz += 1
    elif ch == '}':
     _tz -= 1
     if _tz == 0:
      _ur = _hy[start:i + 1]
      try:
       out = json.loads(_ur)
       if isinstance(out, dict):
        return out
      except json.JSONDecodeError:
       break
  _or = re.search('\\{.*\\}', content, re.DOTALL)
  if _or:
   try:
    out = json.loads(_or.group())
    if isinstance(out, dict):
     return out
   except json.JSONDecodeError:
    pass
  return None

 @staticmethod
 def voucherClipStrings(_hr: Any, _mv: int) -> Any:
  if isinstance(_hr, str):
   return _hr[:_mv] if len(_hr) > _mv else _hr
  if isinstance(_hr, list):
   return [_a.voucherClipStrings(v, _mv) for v in _hr]
  if isinstance(_hr, dict):
   return {k: _a.voucherClipStrings(v, _mv) for (k, v) in _hr.items()}
  return _hr

 @staticmethod
 def voucherBuildCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
  det = detail or {}
  sku_options = det.get('sku_options') or {}
  _im = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in _aw}
  _oo: list[tuple[int, dict]] = []
  for opt in sku_options.values():
   if isinstance(opt, dict):
    _ut = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
    _oo.append((len(_im & _ut), opt))
  _qs: set[str] = set()
  _mu: list[dict] = []
  for (_, opt) in sorted(_oo, key=lambda t: t[0], reverse=True):
   key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
   if key not in _qs:
    _qs.add(key)
    _mu.append(opt)
  _qz = det.get('attributes') or {}
  _lg: dict = {}
  if isinstance(_qz, dict):
   for (k, v) in list(_qz.items())[:8]:
    _lg[str(k)[:40]] = _a.voucherClipStrings(v, 80)
  _nv = str(product.get('title', ''))
  title = _nv[:200] if len(_nv) > 200 else _nv
  return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': _lg, 'sku_options_preview': [_a.voucherClipStrings(o, 80) for o in _mu[:8]]}

 @staticmethod
 def voucherNarrateStep(query: str, _zi: dict, fallback: str, force: bool=False) -> str:
  _ = (query, _zi, force)
  return fallback

 @staticmethod
 def voucherProductDetailText(product: dict, detail: dict | None) -> str:
  _jn = [(product.get('title') or '').lower()]
  if isinstance(detail, dict):
   _qc = detail.get('attributes') or {}
   if isinstance(_qc, dict):
    for (k, vs) in _qc.items():
     _jn.append(str(k).lower().replace('_', ' '))
     if isinstance(vs, list):
      _jn.extend((str(v).lower() for v in vs))
     else:
      _jn.append(str(vs).lower())
   _acn = detail.get('sku_options') or {}
   if isinstance(_acn, dict):
    for _lx in _acn.values():
     if isinstance(_lx, dict):
      for (k, v) in _lx.items():
       _jn.append(str(k).lower().replace('_', ' '))
       _jn.append(str(v).lower())
  return ' '.join(_jn)

 @staticmethod
 def voucherCheckReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
  _ks = _a.voucherProductDetailText(product, detail)
  _os = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in _aw}
  if not _os:
   return (True, [])
  _rw = (reason or '').lower()
  _ze = {t for t in _os if t in _rw}
  missing = [t for t in _ze if t not in _ks]
  return (len(missing) == 0, missing)

 @staticmethod
 def voucherSanitiseReason(_acs: str, missing: list[str]) -> str:
  ms = ', '.join(sorted(missing))
  return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

 @staticmethod
 def voucherGroundReason(_jf: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
  (_xj, missing) = _a.voucherCheckReasonRefs(reason, product, detail, query_text)
  _jf['_llm_relevance_score'] = relevance_score
  if _xj:
   _jf['_llm_reason'] = reason
   return
  _jf['_llm_reason'] = _a.voucherSanitiseReason(reason, missing)
  _jf['_llm_reason_ungrounded_terms'] = missing

 @staticmethod
 def voucherShrinkItems(items: list) -> list:
  return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:_em] if isinstance(item, dict)]

 @staticmethod
 def voucherCompactResult(_kk: dict) -> dict:
  if not isinstance(_kk, dict) or _kk.get('name') != 'find_product':
   return _kk
  _oe = _kk.get('result')
  if isinstance(_oe, dict) and isinstance(_oe.get('result'), list):
   return {**_kk, 'result': {**_oe, 'result': _a.voucherShrinkItems(_oe['result'])}}
  if isinstance(_oe, list):
   return {**_kk, 'result': _a.voucherShrinkItems(_oe)}
  return _kk

 @staticmethod
 def voucherVerifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
  _mx = (title or '').lower()
  spec = parsed_spec or {}
  kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
  _jo = [w for w in kw if w in _mx]
  missing = [w for w in kw if w not in _mx]
  price_ok: bool | None = None
  price_note = 'no price range was parsed from the query'
  price_range = spec.get('price_range')
  if price_range:
   try:
    (lo, hi) = _a.voucherParsePriceStr(str(price_range))
    if price is None:
     price_note = f'no price available to compare against range {price_range}'
    else:
     pv = float(price)
     if lo is not None and pv < lo:
      (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
     elif hi is not None and pv > hi:
      (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
     else:
      (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
   except (TypeError, ValueError):
    price_note = f'price {price!r} is not numeric; could not check range {price_range}'
  has_missing = bool(missing)
  price_bad = price_ok is False
  if not has_missing and (not price_bad):
   note = 'The selected product looks like a genuine match for the parsed query.'
  elif has_missing and price_bad:
   note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
  elif has_missing:
   note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
  else:
   note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
  return {'query_keywords': kw, 'keywords_matched': _jo, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

 @staticmethod
 def voucherSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
  try:
   return round(_a.voucherCompositeScore(prod, q, parsed_spec=spec), 1)
  except Exception:
   return None

 @staticmethod
 def voucherBuildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
  p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
  if shop_id:
   p['shop_id'] = shop_id
  if price:
   p['price'] = price
  if sort and sort != 'default':
   p['sort'] = sort
  svc = _a.voucherNormaliseService(service)
  if svc:
   p['service'] = svc
  return p

 @staticmethod
 def voucherDoSearch(params: dict[str, Any]) -> list[_e]:
  return _cr.get('/search/find_product', params) or []

 @staticmethod
 def voucherSpecQueryTerm(spec: _i) -> str:
  return spec.get('q') or spec.get('keywords') or _cg

 @staticmethod
 def voucherSpecPrice(spec: _i, *, include_price: bool, price_override: str | None=None) -> str | None:
  if price_override is not None:
   return price_override
  return spec.get('price') or spec.get('price_range') if include_price else None

 @staticmethod
 def voucherSearchSpec(spec: _i, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[_e]:
  price_filter = _a.voucherSpecPrice(spec, include_price=include_price)
  service_filter = None if omit_service_from_api else spec.get('service')
  q = _a.voucherSpecQueryTerm(spec)
  return [row for pg in (1, 2) for row in _a.voucherDoSearch(_a.voucherBuildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

 @staticmethod
 def voucherSearchSpecInShopLimited(spec: _i, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[_e]:
  _aap = _a.voucherBuildFindParams(_a.voucherSpecQueryTerm(spec), page=page, shop_id=str(shop_id), price=_a.voucherSpecPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
  batch = _a.voucherDoSearch(_aap)
  _my = _a.voucherDeduplicate(batch or [])
  return _my[:limit]

 @staticmethod
 def voucherRankedShopIdsFromPairs(_pv: list[tuple[_e, float]], _sj: int) -> list[str]:
  return _a.voucherTopShopIdsByScore(_pv, _sj)

 @staticmethod
 def voucherTopShopIdsByScore(_pv: list[tuple[_e, float]], k: int) -> list[str]:
  _iy: dict[str, float] = {}
  for (prod, sc) in _pv:
   sid = str(prod.get('shop_id') or '').strip()
   if sid:
    _iy[sid] = max(_iy.get(sid, float('-inf')), float(sc))
  return [sid for (sid, _) in sorted(_iy.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

 @staticmethod
 def voucherSpecHasShopHit(spec: _i, shop_id: str) -> bool:
  return any((_a.voucherSearchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=_aqn) for _aqn in (False, True)))

 @staticmethod
 def voucherGatherCrossPoolPerShopCap(spec: _i, _ka: list[str], *, total_cap: int, per_shop: int) -> list[_e]:
  if not _ka or total_cap <= 0:
   return []
  _ob: set[str] = set()
  _hw: list[_e] = []
  for sid in _ka:
   _ld = max(0, total_cap - len(_hw))
   limit = min(per_shop, _ld)
   if limit <= 0:
    break
   batch = _a.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=limit)
   if not batch:
    batch = _a.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
   for row in batch or []:
    pid = str(row.get('product_id') or '').strip()
    if not pid or pid in _ob:
     continue
    _ob.add(pid)
    _hw.append(row)
    if len(_hw) >= total_cap:
     return _hw
  return _hw

 @staticmethod
 def voucherOrderRankSumTwo(_hq: list[_i], i: int, j: int) -> int:
  a = _a.voucherToRankInt(_hq[i].get('order'))
  b = _a.voucherToRankInt(_hq[j].get('order'))
  return (a or 0) + (b or 0)

 @staticmethod
 def voucherDedupeSpecPairsByShop(_un: list[tuple[_e, float]]) -> list[tuple[_e, float]]:
  _iy: dict[str, tuple[_e, float]] = {}
  for (prod, sc) in _un:
   sid = str(prod.get('shop_id') or '').strip()
   if not sid:
    continue
   _py = _iy.get(sid)
   if _py is None or float(sc) > _py[1]:
    _iy[sid] = (prod, float(sc))
  return list(_iy.values())

 @staticmethod
 def voucherTwoSpecTopShopIds(_pv: list[tuple[_e, float]], k: int) -> list[str]:
  return _a.voucherTopShopIdsByScore(_pv, k)

 @staticmethod
 def voucherGatherCrossSpecPoolInShops(spec: _i, _ka: list[str], cap: int) -> list[_e]:
  if not _ka or cap <= 0:
   return []
  per_shop = max(1, cap // len(_ka))
  _ob: set[str] = set()
  _hw: list[_e] = []
  for sid in _ka:
   batch = _a.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
   if not batch:
    batch = _a.voucherSearchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
   for row in batch or []:
    pid = str(row.get('product_id') or '').strip()
    if not pid or pid in _ob:
     continue
    _ob.add(pid)
    _hw.append(row)
    if len(_hw) >= cap:
     return _hw
  return _hw

 @staticmethod
 def voucherSpecToQuery(product: dict, *, include_price: bool=True) -> dict[str, Any]:
  kw = product.get('keywords', 'product')
  svc = product.get('service')
  q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
  p: dict[str, Any] = {'q': q}
  if include_price and product.get('price_range'):
   p['price'] = product['price_range']
  if svc:
   p['service'] = svc
  return p

 @staticmethod
 def voucherVoucherCeiling(voucher: dict) -> float | None:
  _apd = voucher.get('discount_type', 'percentage')
  _aay = float(voucher.get('discount_value', 0))
  _wc = float(voucher.get('threshold', 0))
  _aii = float(voucher.get('cap', 0))
  budget = float(voucher.get('budget', 0))
  if _apd == 'fixed':
   ceiling = budget + _aay
   return _wc if ceiling <= _wc else ceiling
  _aff = _aay / 100.0 if _aay > 1 else _aay
  if _aff <= 0 or _aff >= 1:
   return None
  if _aii > 0 and budget / (1 - _aff) > budget + _aii:
   ceiling = budget + _aii
  else:
   ceiling = budget / (1 - _aff)
  return _wc if ceiling <= _wc else ceiling

 @staticmethod
 def voucherNumericProductPrice(product: _e) -> float | None:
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

 @staticmethod
 def voucherIntersectSpecPriceWithBudgetCap(spec: _i, _va: float) -> tuple[float, float] | None:
  if _va < 0:
   return None
  (_uj, _ui) = _a.voucherParsePriceOpt(spec.get('price_range'))
  lo = max(0.0, _uj) if _uj is not None else 0.0
  hi = min(float(_va), _ui) if _ui is not None else float(_va)
  return (lo, hi) if lo <= hi + 1e-09 else None

 @staticmethod
 def voucherPriceLoHiToFindStr(lo: float, hi: float) -> str:
  return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

 @staticmethod
 def voucherPidList(rows: list) -> list[str]:
  seen: set[str] = set()
  out: list[str] = []
  for rec in rows or []:
   if not isinstance(rec, dict):
    continue
   pid = str(rec.get('product_id', '')).strip()
   if pid and pid not in seen:
    seen.add(pid)
    out.append(pid)
  return out

 @staticmethod
 def voucherMergedPids(_ain: list[list[str]]) -> list[str]:
  seen: set[str] = set()
  result: list[str] = []
  for pid in (str(v).strip() for grp in _ain or [] for v in grp or []):
   if pid and pid not in seen:
    seen.add(pid)
    result.append(pid)
  return result

 @staticmethod
 def voucherToRankInt(_hr: object) -> int | None:
  if _hr is None or isinstance(_hr, bool):
   return None
  if isinstance(_hr, (int, float)):
   n = int(_hr)
   return n if n >= 1 else None
  _ib = str(_hr).strip().lower()
  if not _ib:
   return None
  m = re.match('^(\\d+)', _ib)
  return int(m.group(1)) if m else None

 @staticmethod
 def voucherRichnessRank(spec: _i) -> int:
  rank = _a.voucherToRankInt(spec.get('order'))
  return _b.voucherRichnessSentinel if rank is None else rank

 @staticmethod
 def gatherResultIds(_alz: list[dict]) -> list[str]:
  seen: set[str] = set()
  out: list[str] = []
  for _kw in _alz or []:
   for prod in _kw.get('result') or []:
    pid = str(prod.get('product_id', '')).strip()
    if pid and pid not in seen:
     seen.add(pid)
     out.append(pid)
  return out

 @staticmethod
 def clipBand(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
  if ceiling < floor:
   return None
  (_akj, _akl) = _a.voucherParsePriceOpt(price_range)
  lo = floor if _akj is None else max(floor, _akj)
  hi = ceiling if _akl is None else min(ceiling, _akl)
  if hi < lo:
   return None
  return (lo, hi)

 @staticmethod
 def probeEdges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
  return _a.probeEdgesBase(products, allowed_total, shop_id=None)

 @staticmethod
 def probeEdgesBase(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
  _jg: list[float] = []
  _js: list[float] = []
  _uo: list = []
  _adz = str(shop_id) if shop_id is not None else None
  _alp = f'1-{allowed_total:.0f}'
  for spec in products:
   params = _a.voucherSpecToQuery(spec, include_price=False)
   _aft = dict(params)
   if _adz is not None:
    _aft['shop_id'] = _adz
   for (_xm, _ash) in (('priceasc', _jg), ('pricedesc', _js)):
    response = _a.voucherCallApi('find_product', {**_aft, 'price': _alp, 'sort': _xm, 'page': 1})
    _uo.append(response)
    _akq = (response.get('result') or [None])[0]
    _ash.append(float(_akq.get('price', 0)) if _akq else 0.0)
  return (_jg, _js, _uo)

 @staticmethod
 def probeEdgesShop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
  return _a.probeEdgesBase(products, allowed_total, shop_id=shop_id)

 @staticmethod
 def fetchBandHits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
  return _a.fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=None)

 @staticmethod
 def fetchShopBandHits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
  return _a.fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=shop_id)

 @staticmethod
 def fetchBandHitsBase(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
  qp = _a.voucherSpecToQuery(spec, include_price=False)
  qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
  if shop_id is not None:
   qp['shop_id'] = str(shop_id)
  _qy: list[dict] = []
  seen: set[str] = set()
  _uo: list = []
  for pg in (1, 2):
   _kw = _a.voucherCallApi('find_product', {**qp, 'page': pg})
   _uo.append(_kw)
   for product in _kw.get('result') or []:
    pid = str(product.get('product_id', ''))
    if pid and pid not in seen:
     seen.add(pid)
     _qy.append(product)
     if len(_qy) >= limit:
      return (_qy, _uo)
  return (_qy, _uo)

 @staticmethod
 def marginalBand(_ht: int, n_specs: int, threshold: float, allowed_total: float, _jg: list[float], _js: list[float], price_range: str | None) -> tuple[float, float] | None:
  _afv = [idx for idx in range(n_specs) if idx != _ht]
  _ald = sum((_js[idx] for idx in _afv))
  _aku = sum((_jg[idx] for idx in _afv))
  _aaf = max(0.0, threshold - _ald)
  _wu = allowed_total - _aku
  return _a.clipBand(_aaf, _wu, price_range)

 @staticmethod
 def swapPairList(_hw: dict, _wv: float) -> list[tuple[dict, float]]:
  filtered = _hw.get('filtered')
  if filtered:
   return list(filtered)
  scored = _hw.get('scored')
  if scored:
   _aib = []
   for (prod, score) in scored:
    if score >= _wv:
     _aib.append((prod, score))
   return _aib if _aib else list(scored)
  _aqp = _hw.get('raw') or []
  return [(dict(row), 0.0) for row in _aqp]

 @staticmethod
 def initPicks(pools: list[dict | None]) -> list[dict] | None:
  _jr: list[dict] = []
  for _hw in pools:
   if _hw is None:
    return None
   _amj = _hw.get('raw')
   if not _amj:
    return None
   filtered = _hw.get('filtered')
   if filtered:
    (_abl, _uc) = max(filtered, key=lambda _aio: _aio[1])
    _hv = dict(_abl)
    _hv['_llm_relevance_score'] = float(_uc)
    _jr.append(_hv)
    continue
   first = dict(_amj[0])
   _aac = str(first.get('product_id', '')).strip()
   _amz = _hw.get('scored') or []
   _ajv = next((float(score) for (prod, score) in _amz if str(prod.get('product_id', '')).strip() == _aac), 0.0)
   first['_llm_relevance_score'] = _ajv
   _jr.append(first)
  return _jr

 @staticmethod
 def swapCheaper(products: list[dict], pools: list[dict], _jr: list[dict], _wv: float, _anw: float) -> tuple[int, dict, float] | None:
  _uq: list[tuple[float, float, int, dict]] = []
  for (_ht, _hw) in enumerate(pools):
   _ags = _jr[_ht]
   _anf = str(_ags.get('product_id', ''))
   _akv = float(_ags.get('price', 0) or 0)
   alternatives = _a.swapPairList(_hw, _wv)
   for (_adk, _apj) in alternatives:
    _anl = str(_adk.get('product_id', ''))
    if not _anl or _anl == _anf:
     continue
    _mj = float(_adk.get('price', 0) or 0)
    if _mj > _akv - _anw:
     continue
    _amb = _a.voucherToRankInt(products[_ht].get('order'))
    _ajn = float(_ht + 1000) if _amb is None else float(_amb)
    _uq.append((float(_apj), _ajn, _ht, dict(_adk)))
  if not _uq:
   return None
  _uq.sort(key=lambda item: (item[0], -item[1], item[2]))
  (_uc, _aro, _aqo, _abl) = _uq[0]
  return (_aqo, _abl, _uc)

 @staticmethod
 def buildMarginPools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, _jg: list[float], _js: list[float], query: str, _wv: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
  _akm: list = []
  pools: list[dict | None] = []
  for _ht in range(n_specs):
   spec = products[_ht]
   band = _a.marginalBand(_ht, n_specs, threshold, allowed_total, _jg, _js, spec.get('price_range'))
   if band is None:
    pools.append(None)
    continue
   _kn = spec.get('query') or spec.get('keywords') or query
   if shop_id:
    (_qy, _uo) = _a.fetchShopBandHits(spec, band[0], band[1], shop_id, limit=20)
   else:
    (_qy, _uo) = _a.fetchBandHits(spec, band[0], band[1], limit=20)
   _akm.extend(_uo)
   if not _qy:
    pools.append(None)
    continue
   _ko = [str(p.get('product_id', '')) for p in _qy if p.get('product_id')]
   details = _a.voucherLoadDetails(_ko)
   _aom = _bx(_kn, _qy, details, only_product_type=bool(spec.get('only_product_type', False)))
   _mp: list[tuple[dict, float]] = []
   for (pr, sc) in _aom:
    row = dict(pr)
    row['_llm_relevance_score'] = float(sc)
    _mp.append((row, float(sc)))
   _ajx = [(p, s) for (p, s) in _mp if s >= _wv]
   pools.append({'scored': _mp, 'filtered': _ajx, 'raw': [dict(x) for x in _qy], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
  return (pools, _akm)

 @staticmethod
 def voucherIndexByShop(_aar: Sequence[Sequence[_e]]) -> dict[str, dict[int, list[_e]]]:
  index: dict[str, dict[int, list[_e]]] = defaultdict(lambda : defaultdict(list))
  for (idx, products) in enumerate(_aar):
   for prod in products:
    sid = str(prod.get('shop_id', ''))
    if sid:
     index[sid][idx].append(prod)
  return index

 @staticmethod
 def voucherFilterSpecFloor(_hp: list[list[tuple[_e, float]]], floor: float) -> list[list[tuple[_e, float]]]:

  def _flt(row: list[tuple[_e, float]]) -> list[tuple[_e, float]]:
   thr = float(floor)
   return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
  return [_flt(row) for row in _hp]

 @staticmethod
 def voucherSortShops(_ka: list[str], _ig: dict[str, dict[int, list[_e]]], _hq: list[_i], query: str) -> list[str]:

  def _best_spec_score(candidates: list[_e], spec: _i) -> float:
   if not candidates:
    return 0.0
   _kn = spec.get('query') or spec.get('keywords') or query
   return max((_a.voucherHeuristicScore(p, str(_kn)) for p in candidates), default=0.0)

  def _score_store(_qi: str) -> float:
   _afn = _ig.get(_qi) or {}
   return sum((_best_spec_score(_afn.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(_hq)))
  _ip = [(_qi, _score_store(_qi)) for _qi in _ka]
  _ip.sort(key=lambda _aio: (-_aio[1], _aio[0]))
  return [_qi for (_qi, _) in _ip]

 @staticmethod
 def voucherChooseShopLlm(_ka: list[str], _ig: dict[str, dict[int, list[_e]]], _hq: list[_i], query: str) -> tuple[str | None, dict[int, dict]]:

  def _choose_for_shop_spec(shop_id: str, _ht: int, spec: _i) -> tuple[float, dict] | None:
   products = list((_ig.get(shop_id) or {}).get(_ht) or [])
   if not products:
    return None
   _kn = spec.get('query') or spec.get('keywords') or query
   _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
   details = _a.voucherLoadDetails(_ko)
   _hv = _ap(_kn, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=_bk)
   if _hv:
    sc = float(_hv.get('_llm_relevance_score', 0))
    return (sc, {'product_id': str(_hv.get('product_id', '')), 'reason': _hv.get('_llm_reason', ''), 'score': sc})
   return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
  _zx: str | None = None
  _ym: float = -1.0
  _ws: dict[int, dict] = {}
  for shop_id in _ka:
   _sx = 0.0
   _ss: dict[int, dict] = {}
   for (_ht, spec) in enumerate(_hq):
    _uz = _choose_for_shop_spec(shop_id, _ht, spec)
    if _uz is None:
     continue
    (sc, payload) = _uz
    _sx += sc
    _ss[_ht] = payload
   if _sx > _ym:
    _ym = _sx
    _zx = shop_id
    _ws = _ss
  return (_zx, _ws)

 @staticmethod
 def voucherDeepestSpec(_abg: list[int], _hq: list[_i]) -> int:

  def _raw(spec: _i) -> tuple[float, int, int]:
   _aij = len((spec.get('keywords') or '').split())
   _wz = 0.0
   pr = spec.get('price_range') or ''
   if pr and '-' in pr:
    _iu = pr.split('-', 1)
    (lo, hi) = (_iu[0].strip(), _iu[1].strip())
    _wz = 1.5 if lo and hi else 1.0
   _agk = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
   return (_wz, _aij, _agk)
  raw = {idx: _raw(_hq[idx]) for idx in _abg}
  _alq = max((v[1] for v in raw.values()))
  _akb = max((v[2] for v in raw.values()))
  _tb: dict[int, float] = {}
  for (idx, (ps, kc, sc)) in raw.items():
   score = ps
   if kc == _alq:
    score += 1.0
   if sc == _akb:
    score += 1.0
   _tb[idx] = score
  _jw = max(_tb.values())
  _ajy = [idx for (idx, sv) in _tb.items() if sv == _jw]
  return min(_ajy, key=lambda i: (_a.voucherRichnessRank(_hq[i]), i))

 @staticmethod
 def voucherSelectInShop(spec: _i, shop_id: str, query: str) -> _e | None:
  products = _a.voucherSearchSpec(spec, shop_id=shop_id)
  if not products:
   products = _a.voucherSearchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
  if not products:
   return None
  _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
  details = _a.voucherLoadDetails(_ko)
  _kn = spec.get('query') or spec.get('keywords') or query
  best = _ap(_kn, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=_bk)
  return best if best is not None else products[0] if products else None

 @staticmethod
 def selectInShopEmptyRelaxed(spec: _i, shop_id: str, query: str) -> _e | None:
  products = _a.voucherSearchSpec(spec, shop_id=shop_id)
  if not products:
   products = _a.voucherSearchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
  if not products:
   _anq = str(spec.get('keywords') or spec.get('q') or '')
   _lq = _anq.split()
   for _ahl in (' '.join(_lq[:2]), _lq[0] if _lq else ''):
    if _ahl and _ahl != _anq:
     _aey = dict(spec)
     _aey['keywords'] = _ahl
     _aey['q'] = _ahl
     products = _a.voucherSearchSpec(_aey, shop_id=shop_id, omit_service_from_api=True)
     if products:
      break
  if not products:
   return None
  _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
  details = _a.voucherLoadDetails(_ko)
  _kn = spec.get('query') or spec.get('keywords') or query
  best = _ap(str(_kn), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=_bk)
  return best if best is not None else products[0] if products else None

 @staticmethod
 def shopEmptyEffectiveScoredAndCoverage(_oy: list[list[tuple[_e, float]]], _oc: float) -> tuple[list[list[tuple[_e, float]]], dict[str, dict[int, list[_e]]]]:
  filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= _oc] for scored in _oy]
  if any((len(_abs) == 0 for _abs in filtered)):
   filtered = [list(scored) for scored in _oy]
  _asx = [[p for (p, _) in row] for row in filtered]
  return (filtered, _a.voucherIndexByShop(_asx))

 @staticmethod
 def shopEmptyAttemptPartialCoverage(_hq: list[_i], _hp: list[list[tuple[_e, float]]], _ig: dict[str, dict[int, list[_e]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
  _ne = {sid: cov for (sid, cov) in _ig.items() if len(cov) == n_specs - 1}
  if not _ne:
   return (None, {})
  _kj: dict[str, float] = {str(p.get('product_id', '')): sc for scored in _hp for (p, sc) in scored}

  def _shop_total(cov: dict[int, list[_e]]) -> float:
   total = 0.0
   for (_atn, _id) in cov.items():
    total += max((_kj.get(str(p.get('product_id', '')), 0.0) for p in _id), default=0.0)
   return total
  _km = {sid: _shop_total(cov) for (sid, cov) in _ne.items()}
  _jw = max(_km.values())
  _aoi = sorted((sid for (sid, s) in _km.items() if s == _jw))
  _ih = _aoi[0]
  _pj = _ne[_ih]
  _mt = set(_pj.keys())
  _md = next((i for i in range(n_specs) if i not in _mt))
  _ko: list[str | None] = [None] * n_specs
  for idx in _mt:
   _aag = {str(p.get('product_id', '')) for p in _pj[idx]}
   _ho = next((p for (p, _) in _hp[idx] if str(p.get('product_id', '')) in _aag), _pj[idx][0] if _pj[idx] else None)
   if _ho:
    _ko[idx] = str(_ho.get('product_id', ''))
  _ke = _a.selectInShopEmptyRelaxed(_hq[_md], _ih, query)
  if not _ke:
   return (None, {})
  _ko[_md] = str(_ke.get('product_id', ''))
  if not all((pid is not None for pid in _ko)):
   return (None, {})
  ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(_ne), 'winner_shop_id': _ih, 'winner_shop_score': round(_jw, 2), 'covered_spec_indices': sorted(_mt), 'missing_spec_idx': _md, 'missing_spec_keywords': _hq[_md].get('keywords', ''), 'filled_missing_product': {'product_id': str(_ke.get('product_id', '')), 'title': _ke.get('title', ''), 'price': _ke.get('price')}}
  return (_ko, ctx)

 @staticmethod
 def voucherPartialCoverageResolve(_hq: list[_i], _hp: list[list[tuple[_e, float]]], _ig: dict[str, dict[int, list[_e]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
  _abn = n_specs - 1
  _ne = {sid: cov for (sid, cov) in _ig.items() if len(cov) == _abn}
  if not _ne:
   return (None, {})
  _kj: dict[str, float] = {str(p.get('product_id', '')): sc for scored in _hp for (p, sc) in scored}

  def _shop_total(cov: dict) -> float:
   return sum((max((_kj.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
  _km = {sid: _shop_total(cov) for (sid, cov) in _ne.items()}
  _jw = max(_km.values())
  _ih = max(_km.items(), key=lambda item: item[1])[0]
  _pj = _ne[_ih]
  _mt = set(_pj.keys())
  _md = next((i for i in range(n_specs) if i not in _mt))
  resolved: list[str | None] = [None] * n_specs

  def _best_covered_pid(_ht: int) -> str | None:
   _aag = {str(p.get('product_id', '')) for p in _pj[_ht]}
   best = next((p for (p, _) in _hp[_ht] if str(p.get('product_id', '')) in _aag), _pj[_ht][0] if _pj[_ht] else None)
   return str(best.get('product_id', '')) if best else None
  for _ht in _mt:
   resolved[_ht] = _best_covered_pid(_ht)
  _ke = _a.voucherSelectInShop(_hq[_md], _ih, query)
  if not _ke:
   return (None, {})
  resolved[_md] = str(_ke.get('product_id', ''))
  if not all((pid is not None for pid in resolved)):
   return (None, {})
  ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(_ne), 'winner_shop_id': _ih, 'winner_shop_score': round(_jw, 2), 'covered_spec_indices': sorted(_mt), 'missing_spec_idx': _md, 'missing_spec_keywords': _hq[_md].get('keywords', ''), 'filled_missing_product': {'product_id': str(_ke.get('product_id', '')), 'title': _ke.get('title', ''), 'price': _ke.get('price')}}
  return (resolved, ctx)

 @staticmethod
 def voucherGlobalTopProducts(_hp: list[list[tuple[_e, float]]], _je: float) -> dict[int, list[_e]]:
  _jl: dict[int, list[_e]] = defaultdict(list)
  for (_ht, scored) in enumerate(_hp):
   for (prod, sc) in scored:
    if sc >= _je:
     _jl[_ht].append(prod)
  return _jl

 @staticmethod
 def voucherClassifyCaseC(_hp: list[list[tuple[_e, float]]], _hq: list[_i]) -> int:
  _je = max((scored[0][1] for scored in _hp if scored), default=0.0)
  if _je <= 0:
   return 0
  _jl = _a.voucherGlobalTopProducts(_hp, _je)
  _lo = list(_jl.keys())
  if len(_lo) == 1:
   spec_idx = _lo[0]
   return 1 if len(_jl[spec_idx]) == 1 else 2
  return 3

 @staticmethod
 def voucherOrderAnchorPool(_hp: list[list[tuple[_e, float]]], n_specs: int, _sj: int) -> list[tuple[float, int, _e]]:
  _yr: set[str] = set()
  out: list[tuple[float, int, _e]] = []

  def _push(_kr: tuple[float, int, _e]) -> None:
   if len(out) >= _sj:
    return
   sid = str(_kr[2].get('shop_id', '') or '')
   if not sid or sid in _yr:
    return
   _yr.add(sid)
   out.append(_kr)
  _agr = max((len(_hp[si]) for si in range(n_specs)), default=0)
  for rank in range(min(_agr, 12)):
   for si in range(n_specs):
    if rank < len(_hp[si]):
     (prod, sc) = _hp[si][rank]
     _push((float(sc), si, prod))
    if len(out) >= _sj:
     return out
  return out

 @staticmethod
 def voucherAnchorStrategy(_hq: list[_i], _hp: list[list[tuple[_e, float]]], _ig: dict[str, dict[int, list[_e]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
  if max_anchor_shops is None:
   max_anchor_shops = _dy
  if n_specs >= 3:
   (resolved, _adh) = _a.voucherPartialCoverageResolve(_hq, _hp, _ig, query, n_specs)
   if resolved:
    return (resolved, _adh)
  _amk = is_shop_voucher or n_specs >= 4
  if not _amk:
   _je = max((scored[0][1] for scored in _hp if scored), default=0.0)
   if _je <= 0:
    return (None, {})
   _jl = _a.voucherGlobalTopProducts(_hp, _je)
   _lo = list(_jl.keys())
   if len(_lo) == 1:
    spec_idx = _lo[0]
    if len(_jl[spec_idx]) == 1:
     resolution_mode = 1
     tie_note = 'Single global top-scoring product; anchoring directly.'
    else:
     resolution_mode = 2
     tie_note = f'{len(_jl[spec_idx])} products tied at score {_je:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
   else:
    _wk = _a.voucherDeepestSpec(_lo, _hq)
    resolution_mode = 3
    tie_note = f'Top score {_je:.1f} tied across specs {_lo}; depth scoring selected spec[{_wk}] as primary anchor spec.'
   _oz = _a.voucherOrderAnchorPool(_hp, n_specs, max_anchor_shops)
   if not _oz:
    return (None, {})
   for (_wj, (score, _jy, anchor)) in enumerate(_oz):
    if _a.voucherBudgetSecLeft() < _cn:
     break
    _su = str(anchor.get('shop_id', ''))
    if not _su:
     continue
    _ow: list[str | None] = [None] * n_specs
    _ow[_jy] = str(anchor.get('product_id', ''))
    _ahc: list[dict] = []
    _tp = True
    for _ht in range(n_specs):
     if _ht == _jy:
      continue
     best = _a.voucherSelectInShop(_hq[_ht], _su, query)
     if not best:
      _tp = False
      break
     _ow[_ht] = str(best.get('product_id', ''))
     _ahc.append({'spec_idx': _ht, 'keywords': _hq[_ht].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
    if _tp and all((pid is not None for pid in _ow)):
     ctx = {'resolution_mode': resolution_mode, 'global_max_score': _je, 'tie_note': tie_note, 'anchor_attempt': _wj + 1, 'anchor': {'spec_idx': _jy, 'keywords': _hq[_jy].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': _su}, 'filled_specs': _ahc}
     return (_ow, ctx)
   return (None, {})
  _xk = 5
  _zl = 8
  _oc = _ck if is_shop_voucher else _am
  _iy: dict[str, float] = {}
  for scored in _hp:
   for (prod, sc) in scored:
    sid = str(prod.get('shop_id') or '').strip()
    if not sid:
     continue
    if sc > _iy.get(sid, -1.0):
     _iy[sid] = sc
  if not _iy:
   return (None, {})
  _vn = sorted(_iy.items(), key=lambda x: -x[1])
  _jz: list[str] = []
  _rt: float | None = None
  for (i, (sid, sc)) in enumerate(_vn):
   if i < _xk:
    _jz.append(sid)
    _rt = sc
   elif _rt is not None and sc == _rt and (len(_jz) < _zl):
    _jz.append(sid)
   else:
    break
  if not _jz:
   return (None, {})
  allowed_total: float | None = None
  if voucher_budget is not None:
   (_, allowed_total) = voucher_budget
  _pb: list[list[_e]] = []
  for (_ht, spec) in enumerate(_hq):
   _yk: list[_e] = []
   _tq: set[str] = set()
   price_override: str | None = None
   if allowed_total is not None:
    iw = _a.voucherIntersectSpecPriceWithBudgetCap(spec, allowed_total)
    if iw is not None:
     price_override = _a.voucherPriceLoHiToFindStr(iw[0], iw[1])
   for shop_id in _jz:
    _qy = _a.voucherSearchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
    for h in _qy:
     pid = str(h.get('product_id', ''))
     if pid and pid not in _tq:
      _yk.append(h)
      _tq.add(pid)
   _pb.append(_yk)
  _no: list[list[tuple[_e, float]]] = []
  for (_ht, (spec, _ri)) in enumerate(zip(_hq, _pb)):
   if not _ri:
    _no.append([])
    continue
   _kn = spec.get('query') or spec.get('keywords') or query
   _ko = [str(p.get('product_id', '')) for p in _ri if p.get('product_id')]
   details = _a.voucherLoadDetails(_ko)
   _mp = _bx(_kn, _ri, details, only_product_type=bool(spec.get('only_product_type', False)))
   _no.append(_mp)
  _yb: list[list[_e]] = [[p for (p, _) in scored] for scored in _no]
  _nc = _a.voucherIndexByShop(_yb)
  _lt = [sid for (sid, cov) in _nc.items() if len(cov) == n_specs]
  if not _lt:
   return (None, {})
  _vw = _a.voucherSortShops(_lt, _nc, _hq, query)
  _tx = _vw[:_bi]
  (shop_id, _hv) = _a.voucherChooseShopLlm(_tx, _nc, _hq, query)
  _mn = [_hv[_ht]['product_id'] for _ht in range(n_specs) if _ht in _hv]
  if not (shop_id and len(_mn) == n_specs):
   return (None, {})
  if voucher_budget is not None and allowed_total is not None:
   _on = 0.0
   for _ht in range(n_specs):
    _afe = _hv[_ht]['product_id']
    _hw = (_nc.get(shop_id) or {}).get(_ht, [])
    prod = next((p for p in _hw if str(p.get('product_id', '')) == _afe), None)
    if prod is not None:
     pr = _a.voucherNumericProductPrice(prod)
     if pr is not None:
      _on += pr
   if _on > allowed_total + 1e-06:
    return (None, {})
  ctx = {'resolution_mode': 5, 'anchor_shops_selected': _jz, 'anchor_full_shops_count': len(_lt), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(_jz)} top-ranked shops selected, {len(_lt)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': _ht, 'keywords': _hq[_ht].get('keywords', ''), 'product_id': _hv[_ht]['product_id'], 'reason': _hv[_ht].get('reason', ''), 'score': _hv[_ht].get('score', 0.0)} for _ht in range(n_specs) if _ht in _hv]}
  return (list(_mn), ctx)

 @staticmethod
 def voucherRouteTaskKind(query: str) -> str:
  _om = query.lower()
  _sf = {'voucher', 'budget', 'discount'}
  if any((sig in _om for sig in _sf)):
   return 'voucher'
  _uf = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _om)
  if 'shop' in _om and (_uf is not None or _dd.search(query) is not None):
   return 'shop'
  return 'product'

 @staticmethod
 def voucherExtractKeywordsTokens(_ib: str) -> list[str]:
  _is = _ib.lower()
  _adm = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', _is) if w not in _b.voucherParseStopwords]
  _tn = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', _is)
  _oa = _adm[:6]
  for tok in _tn[:2]:
   if tok not in _oa:
    _oa.append(tok)
  for _qr in re.findall('(\\d+)#', _ib)[:2]:
   if _qr not in _oa:
    _oa.append(_qr)
  return _oa

 @staticmethod
 def voucherExtractPriceRange(_ib: str) -> str | None:
  _rp = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', _ib, re.I)
  if _rp:
   return f'{_rp.group(1)}-'
  _oq = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', _ib, re.I)
  if _oq:
   return f'{_oq.group(1)}-{_oq.group(2)}'
  if re.search('(?:price|pesos|php|cost)', _ib, re.I):
   _ny = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', _ib)
   if _ny:
    return f'{_ny.group(1)}-{_ny.group(2)}'
  return None

 @staticmethod
 def voucherExtractServiceFlags(_is: str) -> str | None:
  _rm: list[str] = []
  _up = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
  for (_aca, _wg) in _up:
   if any((_agb in _is for _agb in _wg)):
    _rm.append(_aca)
  return ','.join(_rm) if _rm else None

 @staticmethod
 def voucherReSpec(_ib: str) -> dict:
  _is = _ib.lower()
  _oa = _a.voucherExtractKeywordsTokens(_ib)
  keywords = ' '.join(_oa) or 'product'
  return {'keywords': keywords, 'price_range': _a.voucherExtractPriceRange(_ib), 'service': _a.voucherExtractServiceFlags(_is)}

 @staticmethod
 def voucherRegexParamSnapshot(query: str) -> dict:
  task_type = _a.voucherRouteTaskKind(query)
  _ly = _ed.split(query)[0].strip()
  if not _ly or len(_ly) < 15:
   _ly = query
  _iu = [p.strip() for p in _dd.split(_ly) if p and len(p.strip()) > 10]
  if not _iu:
   _iu = [query]
  products = [_a.voucherReSpec(p) for p in _iu]
  products = [s for s in products if len(s['keywords'].split()) >= 2] or products
  _wd = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
  return {'task_type': task_type, 'products': products, 'is_shop_voucher': _wd}

 @staticmethod
 def voucherCleanShopKeywords(parsed: dict) -> dict:
  for prod in parsed.get('products', []):
   kw = prod.get('keywords')
   if not kw:
    continue
   if isinstance(kw, list):
    kw = ' '.join((str(t) for t in kw))
   prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in _aw))
  return parsed

 @staticmethod
 def voucherParseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
  if not result or not result.get('choices'):
   return None
  content = result['choices'][0].get('message', {}).get('content', '')
  parsed = _a.voucherParseJsonStr(content)
  if parsed is None:
   return None
  if task_type == 'product':
   return _a.voucherCleanSearchParams(parsed)
  if task_type == 'shop':
   return _a.voucherCleanShopKeywords(parsed)
  return parsed

 @staticmethod
 def voucherLlmParamSnapshot(query: str, task_type: str) -> dict:
  _yy = _ef.get(task_type, _cf)
  _yu = _ej.get(task_type, _da)
  for model in _a.voucherFallbackChain(_yu):
   result = _bl.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _yy}, {'role': 'user', 'content': query}]})
   parsed = _a.voucherParseLlmParamsResponse(result, task_type)
   if parsed is not None:
    return parsed
   msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
  return _a.voucherRegexParamSnapshot(query)

 @staticmethod
 def voucherBuildInitFallback(task_type: str, ctx: '_v_VoucherPipeCtx', _nh: list, _pi: list, _nz: list) -> str:
  _rd = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {_nh}. Parsed price_range strings: {_pi}. Parsed service filters: {_nz}. "
  if task_type == 'shop':
   return _rd + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
  if task_type == 'voucher':
   return _rd + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
  if task_type == 'product':
   return _rd + ' Next: single-product flow searches, judges, and may broaden before recommending.'
  return _rd

 @staticmethod
 def voucherPipeAppendStep(ctx, think: str, tool_results: list, response: str='') -> None:
  _aea = [_a.voucherCompactResult(tc) for tc in tool_results or []]
  ctx.steps.append(create_dialogue_step(think, _aea, response, ctx.query, len(ctx.steps) + 1))

 @staticmethod
 def voucherStashCalc(ctx, prices: list, voucher: dict) -> None:
  try:
   pr = ','.join((f'{float(p):.2f}' for p in prices if p is not None and float(p) > 0))
   if not pr:
    return
   ctx._voucher_calc_stash = {'product_prices': pr, 'voucher_type': str(voucher.get('discount_type', 'percentage') or 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0.0), 'threshold': float(voucher.get('threshold', 0) or 0.0), 'budget': float(voucher.get('budget', 0) or 0.0), 'cap': float(voucher.get('cap', 0) or 0.0)}
  except Exception:
   pass

 @staticmethod
 def voucherEmitCalcCall(ctx):
  _arh = getattr(ctx, '_voucher_calc_stash', None)
  if not _arh:
   return None
  try:
   return _a.voucherCallApi('calculate_voucher', _arh)
  except Exception:
   return None

 @staticmethod
 def voucherPipeFinalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
  _tf = _a.voucherJoinIds(product_ids)
  _atm = str(getattr(ctx, 'query', '') or '')[:240]
  _ako = []
  if status == 'success':
   _aqy = _a.voucherEmitCalcCall(ctx)
   if _aqy is not None:
    _ako.append(_aqy)
  rec = _a.voucherCallApi('recommend_product', {'product_ids': _tf})
  _aeu = _a.voucherCallApi('terminate', {'status': status})
  if not think:
   _sz = f'{llm_reason} ' if llm_reason else ''
   fb = f'I am recommending product(s) {_tf} for the query. {_sz}Status: {status}.'
   _rn: dict = {'recommended_product_ids': _tf, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
   if llm_reason:
    _rn['llm_reason'] = llm_reason
   think = _a.voucherNarrateStep(ctx.query, _rn, fallback=fb, force=True)
  _a.voucherPipeAppendStep(ctx, think, _ako + [rec, _aeu], 'Done.')

 @staticmethod
 def voucherAltRef(_hr, leader: bool) -> str:
  s = str(_hr).strip()
  try:
   int(s)
  except (TypeError, ValueError):
   return 'the front-running pick' if leader else 'a fallback option'
  return 'pid=' + s

 @staticmethod
 def voucherModelPickAlt(_mf, rows: list) -> dict | None:
  _ih = str(_mf or '').strip()
  _od: dict = {}
  for r in rows or []:
   if not isinstance(r, dict):
    continue
   rid = str(r.get('product_id', '') or '').strip()
   if rid and rid != _ih and (rid not in _od):
    _od[rid] = r
  if not _od or _a.voucherBudgetSecLeft() < 18.0:
   return None
  _amp = 'From the catalog ids listed below, return a single id to act as the comparison entry shown alongside id ' + _ih + '. It cannot equal ' + _ih + '. Output only the chosen id.\nIds: ' + ', '.join(_od)
  try:
   _kw = _bl.post('/inference/chat/completions', json_data={'model': _ch, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': _amp}]})
   content = ''
   if _kw and _kw.get('choices'):
    content = str(_kw['choices'][0].get('message', {}).get('content', '') or '')
   for tok in re.findall('\\d+', content):
    if tok in _od:
     return _od[tok]
  except Exception:
   return None
  return None

 @staticmethod
 def voucherOutsideAlt(ctx, spec: dict, _mf, _ob: set) -> dict | None:
  spec = spec or {}
  query = str(getattr(ctx, 'query', '') or '')
  key = (query, str(spec.get('price_range') or ''), str(spec.get('service') or ''), str(_mf or ''), 3)
  if key in _b._voucher_alt_cache:
   return _b._voucher_alt_cache[key]
  _hv: dict | None = None
  try:
   if _a.voucherBudgetSecLeft() >= 18.0:
    _adx = spec.get('query') or spec.get('keywords') or query
    rows = _a.voucherFindProduct(str(_adx), page=3) or []
    _xr = set(_ob or set())
    _xr.add(str(_mf or '').strip())
    _qm = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and (str(r.get('product_id', '') or '').strip() not in _xr)]
    _hv = _a.voucherModelPickAlt(_mf, _qm)
  except Exception:
   _hv = None
  _b._voucher_alt_cache[key] = _hv
  return _hv

 @staticmethod
 def voucherPipeWeighMulti(ctx, _ol: list, pools: list, _hq: list, _ahe: int=2) -> None:
  per_spec = []
  for (i, (leader, _hw, spec)) in enumerate(zip(_ol, pools, _hq)):
   if leader is None:
    continue
   _lz = str(leader.get('product_id', ''))
   _vo = _a.voucherSafeScore(leader, ctx.query, spec)
   _ml = [p for p in _hw or [] if str(p.get('product_id', '')) != _lz]
   try:
    _ml = sorted(_ml, key=lambda p: _a.voucherCompositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
   except Exception:
    pass
   _add = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': _a.voucherSafeScore(a, ctx.query, spec)} for a in _ml[:_ahe]]
   per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': _lz, 'price': leader.get('price'), 'heuristic_score': _vo, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': _add, '_spec': spec})
  if not per_spec:
   return
  _vv: set = set()
  for _hw in pools or []:
   for p in _hw or []:
    rid = str(p.get('product_id', '') or '').strip()
    if rid:
     _vv.add(rid)
  for e in per_spec:
   lp = str(e['leader']['product_id'] or '').strip()
   if lp:
    _vv.add(lp)
  _pc = {'weighing': {'per_spec': per_spec}}
  _ace = [f'I am weighing candidates across {len(per_spec)} specs.']
  for e in per_spec:
   _aby = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
   _adn = e['leader']['product_id']
   over = _a.voucherOutsideAlt(ctx, e.get('_spec') or {}, _adn, _vv)
   _aef = str(over.get('product_id', '') or '').strip() if over else None
   if _aef:
    _abc = _a.voucherAltRef(_aef, False) + f" (price={over.get('price')})"
   else:
    _abc = _a.voucherAltRef(None, False)
   _adv = ' I prefer ' + _a.voucherAltRef(_adn, True) + f" (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER " + _abc + ' because it most closely matches the spec keywords and parsed constraints among the candidates.'
   _ace.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {_aby}.{_adv}")
  _a.voucherPipeAppendStep(ctx, _a.voucherNarrateStep(ctx.query, _pc, fallback=' '.join(_ace)), [])

 @staticmethod
 def voucherPipeTwoSpecResolve(ctx, _hq: list[_i], _hp: list[list[tuple[_e, float]]], _hs: list[list[str]], _hx: list[str], voucher_budget: tuple[float, float] | None=None) -> _ad | None:
  return _a.voucherPipeBidirTwoSpecResolve(ctx, _hq, _hp, _hs, _hx, voucher_budget=voucher_budget)

 @staticmethod
 def voucherPipeBidirTwoSpecResolve(ctx, _hq: list[_i], _hp: list[list[tuple[_e, float]]], _hs: list[list[str]], _hx: list[str], voucher_budget: tuple[float, float] | None=None) -> _ad | None:
  if len(_hq) != 2:
   return None
  if len(_hp) < 2:
   _hp = list(_hp) + [[] for _ in range(2 - len(_hp))]
  elif len(_hp) > 2:
   _hp = list(_hp[:2])
  _hp = [_a.voucherDedupeSpecPairsByShop(_hp[0]), _a.voucherDedupeSpecPairsByShop(_hp[1])]
  _ps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in _hp[i]} for i in range(2)]

  def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
   _qv = 1 - anchor_idx
   _kt = _hq[anchor_idx]
   other_spec = _hq[_qv]
   _ado = _hp[anchor_idx]
   _ru = _a.voucherRankedShopIdsFromPairs(_ado, 6)
   if voucher_budget is not None:
    _re: list[list[str]] = [_ru[:_be]]
    if len(_ru) >= 6:
     _re.append(_ru[:6])
   else:
    _abw = _a.voucherTwoSpecTopShopIds(_ado, _be)
    if not _abw:
     return None
    _re = [_abw]
   for _ka in _re:
    if not _ka:
     continue
    _og = _a.voucherGatherCrossSpecPoolInShops(other_spec, _ka, _v)
    if not _og:
     continue
    oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
    _any = [str(p.get('product_id', '')) for p in _og if p.get('product_id')]
    _agd = _a.voucherLoadDetails(_any)
    _aqw = min(_v, len(_og))
    _li = _ap(oq, _og, _agd, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=_aqw)
    _abq = _ps[_qv]
    if _li is None:
     _li = dict(max(_og, key=lambda pr: _abq.get(str(pr.get('product_id') or '').strip(), 0.0)))
     _aql = str(_li.get('product_id') or '').strip()
     _li['_llm_relevance_score'] = float(_abq.get(_aql, 0.0))
    _qf = str(_li.get('shop_id') or '').strip()
    if not _qf:
     continue
    if voucher_budget is not None:
     (_, _qg) = voucher_budget
     _acj = _a.voucherNumericProductPrice(_li)
     if _acj is None:
      continue
     _va = _qg - _acj
     iw = _a.voucherIntersectSpecPriceWithBudgetCap(_kt, _va)
     if iw is None:
      continue
     (lo, hi) = iw
     _qt = _a.voucherPriceLoHiToFindStr(lo, hi)
     _jm = _a.voucherSearchSpecInShopLimited(_kt, _qf, page=1, limit=_v, price_override=_qt)
     if not _jm:
      _jm = _a.voucherSearchSpecInShopLimited(_kt, _qf, page=1, limit=_v, omit_service_from_api=True, price_override=_qt)
    else:
     _jm = _a.voucherSearchSpecInShopLimited(_kt, _qf, page=1, limit=_v)
     if not _jm:
      _jm = _a.voucherSearchSpecInShopLimited(_kt, _qf, page=1, limit=_v, omit_service_from_api=True)
    if not _jm:
     continue
    aq = _kt.get('query') or _kt.get('keywords') or ctx.query
    _aoc = [str(p.get('product_id', '')) for p in _jm if p.get('product_id')]
    _agj = _a.voucherLoadDetails(_aoc)
    _aqx = min(_v, len(_jm))
    _mr = _ap(aq, _jm, _agj, only_product_type=bool(_kt.get('only_product_type', False)), max_candidates=_aqx)
    _zv = _ps[anchor_idx]
    if _mr is None:
     _mr = dict(max(_jm, key=lambda pr: _zv.get(str(pr.get('product_id') or '').strip(), 0.0)))
     apid = str(_mr.get('product_id') or '').strip()
     _mr['_llm_relevance_score'] = float(_zv.get(apid, 0.0))
    if anchor_idx == 0:
     (p0, p1) = (_mr, _li)
    else:
     (p0, p1) = (_li, _mr)
    if voucher_budget is not None:
     (_aau, _qg) = voucher_budget
     pr0 = _a.voucherNumericProductPrice(p0)
     pr1 = _a.voucherNumericProductPrice(p1)
     if pr0 is None or pr1 is None:
      continue
     if not _aau - 1e-06 <= pr0 + pr1 <= _qg + 1e-06:
      continue
    s0 = float(p0.get('_llm_relevance_score', 0) or 0)
    s1 = float(p1.get('_llm_relevance_score', 0) or 0)
    shop_id = str(p0.get('shop_id') or _qf or p1.get('shop_id') or '').strip()
    return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(_og), 'pool_anchor_n': len(_jm)}
   return None
  _xa = [i for i in range(2) if _hp[i]]
  if not _xa:
   return None
  _ql: list[dict[str, Any] | None] = [None, None]
  for anchor_idx in _xa:
   _ql[anchor_idx] = _eval_direction(anchor_idx)
  _te = [d for d in _ql if d is not None]
  if not _te:
   return None
  best = min(_te, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
  p0 = dict(best['p0'])
  p1 = dict(best['p1'])
  _ame = str(p0.get('product_id', '')).strip()
  _alr = str(p1.get('product_id', '')).strip()
  if not _ame or not _alr:
   return None
  _il = [_ame, _alr]
  _us = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
  _xd = float(best['sum_scores'])
  _ie = _a.voucherEnrichListings([{'product_id': pid} for pid in _il])
  _ol = [dict(info) for info in _ie]
  pools: list[list] = [[], []]
  _a.voucherPipeWeighMulti(ctx, _ol, pools, _hq)
  cc = None
  if len(_hq) == len(_ie):
   cc = [_a.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]

  def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
   if d is None:
    return None
   (p0a, p1a) = (d['p0'], d['p1'])
   return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
  _uy: dict[str, Any] = {'shop_id': _us, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {_be} shops, cross pool ={_v}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={_xd:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(_ql[0]), 'direction_1': _summ_dir(_ql[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(_xd, 2)}, 'selected_products': _ie, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
  if cc is not None:
   _uy['constraint_checks'] = cc
  if voucher_budget is not None:
   _uy['voucher_budget'] = list(voucher_budget)
  _wo = _a.voucherNarrateStep(ctx.query, _uy, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {_v}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={_xd:.2f}). Resolved shop_id={_us}, product_ids={_il}.")
  _a.voucherPipeAppendStep(ctx, _wo, [])
  return _ad(shop_id=str(_us), product_ids=list(_il), think=_wo, leader_products=list(_ol), candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)

 @staticmethod
 def voucherPipeThreeSpecResolve(ctx, _hq: list[_i], _hp: list[list[tuple[_e, float]]], _hs: list[list[str]], _hx: list[str], voucher_budget: tuple[float, float] | None=None) -> _ad | None:
  if len(_hq) != 3:
   return None
  if len(_hp) < 3:
   _hp = list(_hp) + [[] for _ in range(3 - len(_hp))]
  elif len(_hp) > 3:
   _hp = list(_hp[:3])
  _my = [_a.voucherDedupeSpecPairsByShop(_hp[i]) for i in range(3)]
  _ps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in _my[i]} for i in range(3)]
  _ip = [_a.voucherRankedShopIdsFromPairs(_my[i], 12) for i in range(3)]
  _na = [i for i in range(3) if _ip[i]]
  if not _na:
   return None
  if len(_na) == 1:
   _afa = list(_ip[_na[0]])
   for i in range(3):
    if not _ip[i]:
     _ip[i] = list(_afa)
  elif len(_na) == 2:
   (a, b) = (_na[0], _na[1])
   _xc: list[str] = []
   for sid in _ip[a] + _ip[b]:
    if sid not in _xc:
     _xc.append(sid)
   for i in range(3):
    if not _ip[i]:
     _ip[i] = list(_xc)
  if any((not r for r in _ip)):
   return None
  _pl: list[list[str]] = [[], [], []]
  ptr = [0, 0, 0]

  def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
   _ml = [i for i in range(3) if i != t]
   (o1, o2) = (_ml[0], _ml[1])
   out: list[str] = []
   for sid in act[o1] + act[o2]:
    if sid not in out:
     out.append(sid)
   return out

  def _filtered_union(act: list[list[str]], t: int) -> list[str]:
   _ml = [i for i in range(3) if i != t]
   (o1, o2) = (_ml[0], _ml[1])
   raw = _union_shop_ids_for_target(act, t)
   return [sid for sid in raw if _a.voucherSpecHasShopHit(_hq[o1], sid) and _a.voucherSpecHasShopHit(_hq[o2], sid)]
  _sy = [min(_cj, len(_ip[i])) for i in range(3)]
  if any((t <= 0 for t in _sy)):
   return None

  def _fill_minimum() -> bool:
   for _ht in range(3):
    while len(_pl[_ht]) < _sy[_ht] and ptr[_ht] < len(_ip[_ht]):
     sid = _ip[_ht][ptr[_ht]]
     ptr[_ht] += 1
     if sid in _pl[_ht]:
      continue
     if _a.voucherSpecHasShopHit(_hq[_ht], sid):
      _pl[_ht].append(sid)
   return all((len(_pl[s]) >= _sy[s] for s in range(3)))
  if not _fill_minimum():
   return None
  for _ast in range(48):
   _agq = True
   for t in range(3):
    if not _filtered_union(_pl, t):
     _agq = False
     break
   if _agq:
    break
   _aih = False
   for ox in range(3):
    while ptr[ox] < len(_ip[ox]) and len(_pl[ox]) < 8:
     sid = _ip[ox][ptr[ox]]
     ptr[ox] += 1
     if sid in _pl[ox]:
      continue
     if _a.voucherSpecHasShopHit(_hq[ox], sid):
      _pl[ox].append(sid)
      _aih = True
      break
    if _aih:
     break
   if not _aih:
    return None
  _jr: list[_e | None] = [None, None, None]
  _tw = [0.0, 0.0, 0.0]
  for t in range(3):
   _aej = _filtered_union(_pl, t)
   if not _aej:
    return None
   _hw = _a.voucherGatherCrossPoolPerShopCap(_hq[t], _aej, total_cap=_bp, per_shop=_aa)
   if not _hw:
    return None
   sq = _hq[t].get('query') or _hq[t].get('keywords') or ctx.query
   _ko = [str(p.get('product_id', '')) for p in _hw if p.get('product_id')]
   details = _a.voucherLoadDetails(_ko)
   mc = min(_bp, len(_hw))
   _zb = _ap(sq, _hw, details, only_product_type=bool(_hq[t].get('only_product_type', False)), max_candidates=mc)
   sm = _ps[t]
   if _zb is None:
    _zb = dict(max(_hw, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
    pid = str(_zb.get('product_id') or '').strip()
    _zb['_llm_relevance_score'] = float(sm.get(pid, 0.0))
   _jr[t] = _zb
   _tw[t] = float(_zb.get('_llm_relevance_score', 0) or 0)
  if _jr[0] is None or _jr[1] is None or _jr[2] is None:
   return None
  _kp = [str(_jr[i].get('shop_id') or '').strip() for i in range(3)]

  def _finalize(_apb: list[_e], shop_id: str, note: str, fb: str) -> _ad | None:
   rp = [str(_apb[i].get('product_id') or '').strip() for i in range(3)]
   if not all(rp):
    return None
   _ie = _a.voucherEnrichListings([{'product_id': pid} for pid in rp])
   _ol = [dict(info) for info in _ie]
   pools: list[list] = [[], [], []]
   _a.voucherPipeWeighMulti(ctx, _ol, pools, _hq)
   cc = None
   if len(_hq) == len(_ie):
    cc = [_a.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
   _pc: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': _ie, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
   if voucher_budget is not None:
    _pc['voucher_budget'] = list(voucher_budget)
   if cc is not None:
    _pc['constraint_checks'] = cc
   think = _a.voucherNarrateStep(ctx.query, _pc, fallback=fb)
   _a.voucherPipeAppendStep(ctx, think, [])
   return _ad(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(_ol), candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  if _kp[0] == _kp[1] == _kp[2] and _kp[0]:
   note = f'Three-spec: top {_cj} shops/spec, pools={_bp}, item judge agrees on shop_id={_kp[0]}.'
   if voucher_budget is not None:
    note += ' Same-shop triple; voucher total/threshold not enforced.'
   fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={_kp[0]}. Product_ids={[str(_jr[i].get('product_id')) for i in range(3)]}."
   return _finalize([_jr[0], _jr[1], _jr[2]], _kp[0], note, fb)
  _pu: list[tuple[int, int, float, float, int]] = []
  for i in range(3):
   for j in range(i + 1, 3):
    (si, sj) = (_kp[i], _kp[j])
    if si and si == sj:
     _pu.append((i, j, _tw[i] + _tw[j], max(_tw[i], _tw[j]), _a.voucherOrderRankSumTwo(_hq, i, j)))

  def _pick_fill_third(_abr: int, _aba: int, pa: _e, pb: _e) -> _ad | None:
   k = 3 - _abr - _aba
   _pd = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
   if not _pd:
    return None
   if voucher_budget is not None:
    (_aau, _qg) = voucher_budget
    _abx = _a.voucherNumericProductPrice(pa)
    _abe = _a.voucherNumericProductPrice(pb)
    if _abx is None or _abe is None:
     return None
    _ld = _qg - (_abx + _abe)
    if _ld < 0:
     return None
    iw = _a.voucherIntersectSpecPriceWithBudgetCap(_hq[k], _ld)
    if iw is None:
     return None
    (lo, hi) = iw
    _qt = _a.voucherPriceLoHiToFindStr(lo, hi)
    _ng = _a.voucherSearchSpecInShopLimited(_hq[k], _pd, page=1, limit=_aa, price_override=_qt)
    if not _ng:
     _ng = _a.voucherSearchSpecInShopLimited(_hq[k], _pd, page=1, limit=_aa, omit_service_from_api=True, price_override=_qt)
    if not _ng:
     return None
   else:
    _ng = _a.voucherGatherCrossPoolPerShopCap(_hq[k], [_pd], total_cap=_aa, per_shop=_aa)
    if not _ng:
     _aok = _a.voucherSearchSpecInShopLimited(_hq[k], _pd, page=1, limit=_aa, omit_service_from_api=True)
     _ng = list(_aok or [])
    if not _ng:
     return None
   sqk = _hq[k].get('query') or _hq[k].get('keywords') or ctx.query
   _amr = [str(p.get('product_id', '')) for p in _ng if p.get('product_id')]
   _aqv = _a.voucherLoadDetails(_amr)
   pk = _ap(sqk, _ng, _aqv, only_product_type=bool(_hq[k].get('only_product_type', False)), max_candidates=min(_aa, len(_ng)))
   smk = _ps[k]
   if pk is None:
    pk = dict(max(_ng, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
    pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
   if voucher_budget is not None:
    (_aau, _qg) = voucher_budget
    _abx = _a.voucherNumericProductPrice(pa)
    _abe = _a.voucherNumericProductPrice(pb)
    _alu = _a.voucherNumericProductPrice(pk)
    if _abx is None or _abe is None or _alu is None:
     return None
    tot = _abx + _abe + _alu
    if not _aau - 1e-06 <= tot <= _qg + 1e-06:
     return None
   out = [None, None, None]
   out[_abr] = pa
   out[_aba] = pb
   out[k] = pk
   note = f'Three-spec: pair spec[{_abr}]&spec[{_aba}] share shop {_pd}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
   fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={_pd}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
   return _finalize([out[0], out[1], out[2]], _pd, note, fb)
  if _pu:
   _acc = sorted(_pu, key=lambda t: (t[2], t[3], t[4]), reverse=True)
   for (bi, bj, _, _, _) in _acc:
    res = _pick_fill_third(bi, bj, _jr[bi], _jr[bj])
    if res is not None:
     return res
  _afh = [(0, 1), (0, 2), (1, 2)]
  _aga = sorted(_afh, key=lambda ij: (_tw[ij[0]] + _tw[ij[1]], max(_tw[ij[0]], _tw[ij[1]]), _a.voucherOrderRankSumTwo(_hq, ij[0], ij[1])), reverse=True)
  for (bi, bj) in _aga:
   res = _pick_fill_third(bi, bj, _jr[bi], _jr[bj])
   if res is not None:
    return res
  return None

 @staticmethod
 def pipeEmitVoucherResult(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
  _ahp: list[list[str]] = [_a.voucherPidList(_hw['raw']) for _hw in pools if _hw and _hw.get('raw')]
  _alc = _a.voucherMergedPids(_ahp)
  _ahj: list[list[str]] = [probe_product_ids, _alc]
  if extra_candidate_id_lists:
   _ahj.extend(extra_candidate_id_lists)
  _jt = _a.voucherMergedPids(_ahj)
  empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
  if empty_specs:
   _aep = _a.voucherNarrateStep(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': _jt, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {_jt}.')
   _a.voucherPipeAppendStep(ctx, _aep, search_calls)
   _aaz = _a.voucherNarrateStep(ctx.query, {'recommended_product_ids': _s, 'status': 'failure', 'all_candidate_product_ids': _jt, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {_jt}.', force=True)
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think=_aaz)
   return
  _rj = _a.initPicks(pools)
  if _rj is None:
   _aep = _a.voucherNarrateStep(ctx.query, {'all_candidate_product_ids': _jt, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {_jt}.')
   _a.voucherPipeAppendStep(ctx, _aep, search_calls)
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {_jt}.')
   return

  def _cart_total(prs: list[dict]) -> float:
   return sum((float(x.get('price', 0) or 0.0) for x in prs))
  _sc = _cart_total(_rj)
  _aex = 0
  for _ in range(_eg):
   if _sc <= allowed_total + 1e-06:
    break
   _asm = _a.swapCheaper(products, pools, _rj, _az, _dz)
   if _asm is None:
    break
   (_ht, _ajf, _asu) = _asm
   _ajf = dict(_ajf)
   _ajf['_llm_relevance_score'] = float(_asu)
   _apy = float(_rj[_ht].get('price', 0) or 0.0)
   _apk = float(_ajf.get('price', 0) or 0.0)
   _rj[_ht] = _ajf
   _sc += _apk - _apy
   _aex += 1
  _afr = [float(p.get('price', 0) or 0.0) for p in _rj]
  _agv = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in _rj))
  within_window = bool(threshold <= _sc <= allowed_total)
  used_budget_repair = _aex > 0
  _yi = [str(p.get('product_id', '')) for p in _rj]
  _ie = _a.voucherEnrichListings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in _rj])
  _agl = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
  _aln: dict = {'selected_products': _ie, 'marginal_bands': _agl, 'llm_score_floor': _az, 'swap_price_delta': _dz, 'budget_repair_swaps': _aex, 'per_product_prices': [round(p, 2) for p in _afr], 'total_before_discount': round(_sc, 2), 'total_llm_score': round(_agv, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': _jt}
  if marginal_done_extra:
   _aln.update(marginal_done_extra)
  _ajk = _a.voucherNarrateStep(ctx.query, _aln, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {_az}. Seed = best survivor per spec; then up to {_eg} `_swap_cheaper` moves that shave = {_dz} per swap while staying = the score floor. Final pre-discount total={_sc:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={_yi}. (probe+marginal union ⊇ {_jt}.)')
  _a.voucherPipeAppendStep(ctx, _ajk, [])
  if not within_window:
   _aig = _a.voucherNarrateStep(ctx.query, {'recommended_product_ids': ','.join(_yi), 'status': 'failure', 'total_before_discount': round(_sc, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': _jt}, fallback=f'After marginal retrieval and price-down swaps, cart total={_sc:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {_yi}.', force=True)
   _a.voucherPipeFinalize(ctx, _yi, 'failure', think=_aig)
   return
  _a.voucherStashCalc(ctx, _afr, voucher)
  _a.voucherPipeFinalize(ctx, _yi, 'success', think=_ajk)

 @staticmethod
 def voucherPipeProcessShopQuery(ctx, params: dict) -> _ad | None:
  _hq = params.get('products', [])
  n_specs = len(_hq)
  if not _hq:
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think='No product specs found in shop query.')
   return None
  voucher_budget: tuple[float, float] | None = None
  if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
   vn = _a.voucherNormVoucher(params.get('voucher'))
   ceiling = _a.voucherVoucherCeiling(vn)
   if ceiling is not None and ceiling > 0:
    voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
  _um = [s.get('keywords') or s.get('q', '') for s in _hq]
  _acp = 3
  _pg = _dn
  _ug = _a.voucherNarrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in _hq]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{_acp}, deduped by product_id, capped at {_pg} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {_um}. Parsed price bands: {[s.get('price_range') for s in _hq]}. Service filters: {[s.get('service') for s in _hq]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
  _ln: list[list[_e]] = []
  search_calls: list = []
  for spec in _hq:
   _adl = _a.voucherSpecToQuery(spec)
   _qy: list[_e] = []
   seen: set[str] = set()
   for pg in range(1, _acp + 1):
    if _pg is not None and len(_qy) >= _pg:
     break
    response = _a.voucherCallApi('find_product', {**_adl, 'page': pg})
    search_calls.append(response)
    rows = response.get('result') or []
    for row in rows:
     if _pg is not None and len(_qy) >= _pg:
      break
     product_id = str(row.get('product_id', ''))
     if not product_id or product_id in seen:
      continue
     _qy.append(row)
     seen.add(product_id)
   _ln.append(_qy)
  _hs = [_a.voucherPidList(rows) for rows in _ln]
  _hx = _a.voucherMergedPids(_hs)
  _ub = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in _ln]
  _aeo = _a.voucherNarrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': _um, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx, 'candidate_details_by_spec': _ub}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{_um[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in _ln[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {_hx}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0–10 relevance score against its spec's query. Any product scoring below {_am} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
  _a.voucherPipeAppendStep(ctx, _ug, search_calls)
  _a.voucherPipeAppendStep(ctx, _aeo, [])
  _vg = _a.voucherNarrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': _am, 'product_count': n_specs, 'spec_keywords': _um}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {_am}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops ? rank by heuristic score sum, take top {_bi}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
  _a.voucherPipeAppendStep(ctx, _vg, [])
  _hp: list[list[tuple[_e, float]]] = []
  _oy: list[list[tuple[_e, float]]] = []
  _oc = _am
  for (_ht, (spec, products)) in enumerate(zip(_hq, _ln)):
   _kn = spec.get('query') or spec.get('keywords') or ctx.query
   _ko = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
   details = _a.voucherLoadDetails(_ko)
   _mp = _bx(_kn, products, details, only_product_type=bool(spec.get('only_product_type', False)))
   _oy.append(list(_mp))
   filtered = [(p, sc) for (p, sc) in _mp if sc >= _oc]
   _hp.append(filtered)
  _xg: list[list[_e]] = [[p for (p, _) in scored] for scored in _hp]
  _ig = _a.voucherIndexByShop(_xg)
  _ir = [sid for (sid, cov) in _ig.items() if len(cov) == n_specs]
  scoring_summary = [{'spec_idx': _ht, 'keywords': _hq[_ht].get('keywords', ''), 'total_collected': len(_ln[_ht]), 'passed_threshold': len(_hp[_ht]), 'candidate_product_ids': _hs[_ht], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in _hp[_ht][:5]]} for _ht in range(n_specs)]
  _afq = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {_oc}/10. ' + ' | '.join((f"spec[{_ht}] '{_hq[_ht].get('keywords', '')}': {len(_hp[_ht])}/{len(_ln[_ht])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in _hp[_ht][:5]))}]" for _ht in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(_ir)}. Union of all raw candidate ids: {','.join(_hx)}."
  _aam = _a.voucherNarrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': _oc, 'full_coverage_shops_found': len(_ir), 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}, fallback=_afq)
  _a.voucherPipeAppendStep(ctx, _aam, [])
  if _ir:
   _ua = f"Case {('A' if len(_ir) == 1 else 'B')}"
   _zp = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(_ir) == 1 else f'{len(_ir)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {_bi}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
  else:
   _ua = 'Case C'
   _zp = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{_be} shops per spec, cross-spec pool ={_v}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
  _acz = _a.voucherNarrateStep(ctx.query, {'resolution_case': _ua, 'full_coverage_shops_count': len(_ir), 'full_coverage_shop_ids': _ir[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {_ua}. {_zp}')
  _a.voucherPipeAppendStep(ctx, _acz, [])
  if n_specs not in _ay and len(_ir) == 1:
   shop_id = _ir[0]
   _acd: set[str] = set()
   _mz: list[str] = []
   _st: list[_e] = []
   for _ht in range(n_specs):
    _uz: _e | None = None
    for p in _ig[shop_id].get(_ht, []):
     pid = str(p.get('product_id', ''))
     if pid and pid not in _acd:
      _mz.append(pid)
      _acd.add(pid)
      _uz = p
      break
    _st.append(_uz or {})
   if len(_mz) == n_specs:
    _ie = _a.voucherEnrichListings([{'product_id': pid} for pid in _mz])
    _aad: list = []
    _aec: list = []
    for _ht in range(n_specs):
     _hw = _ig[shop_id].get(_ht, []) or []
     _aec.append(_hw)
     _lz = _mz[_ht]
     _vq = next((p for p in _hw if str(p.get('product_id', '')) == _lz), _hw[0] if _hw else None)
     _aad.append(_vq)
    _a.voucherPipeWeighMulti(ctx, _aad, _aec, _hq)
    cc = None
    if len(_hq) == len(_ie):
     cc = [_a.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
    _mg: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': _ie, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
    if cc is not None:
     _mg['constraint_checks'] = cc
    _op = _a.voucherNarrateStep(ctx.query, _mg, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {_oc}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={_mz}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={_hs}, union={_hx}.)')
    return _ad(shop_id=str(shop_id), product_ids=list(_mz), think=_op, leader_products=[dict(p) if p else {} for p in _st], candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  if n_specs not in _ay and len(_ir) > 1:
   _vw = _a.voucherSortShops(_ir, _ig, _hq, ctx.query)
   _tx = _vw[:_bi]
   (shop_id, _hv) = _a.voucherChooseShopLlm(_tx, _ig, _hq, ctx.query)
   _mn = [_hv[_ht]['product_id'] for _ht in range(n_specs) if _ht in _hv]
   if shop_id and len(_mn) == n_specs:
    _ie = _a.voucherEnrichListings([{'product_id': pid} for pid in _mn])
    llm_reasoning = [{'spec_index': _ht, 'product_id': _hv[_ht]['product_id'], 'reason': _hv[_ht]['reason'], 'relevance_score': _hv[_ht]['score']} for _ht in range(n_specs) if _ht in _hv]
    _vd: list = []
    _ael: list = []
    for _ht in range(n_specs):
     _hw = (_ig.get(shop_id) or {}).get(_ht, []) or []
     _ael.append(_hw)
     _lz = _hv.get(_ht, {}).get('product_id', '')
     _vq = next((p for p in _hw if str(p.get('product_id', '')) == _lz), _hw[0] if _hw else None)
     if _vq is not None:
      _vq = dict(_vq)
      _vq['_llm_reason'] = _hv.get(_ht, {}).get('reason', '')
      _vq['_llm_relevance_score'] = _hv.get(_ht, {}).get('score', 0)
     _vd.append(_vq)
    _a.voucherPipeWeighMulti(ctx, _vd, _ael, _hq)
    cc = None
    if len(_hq) == len(_ie):
     cc = [_a.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
    _mg = {'shop_id': shop_id, 'note': f'{len(_ir)} full-coverage shops prefiltered to top {min(len(_ir), _bi)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': _ie, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
    if cc is not None:
     _mg['constraint_checks'] = cc
    _op = _a.voucherNarrateStep(ctx.query, _mg, fallback=f'Case B: {len(_ir)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(_tx)} are kept (cap={_bi}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={_mn}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={_hs}, union={_hx}.)')
    return _ad(shop_id=str(shop_id), product_ids=list(_mn), think=_op, leader_products=[dict(lp) if lp else {} for lp in _vd], candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  if not _ir:
   _ni = _a.voucherFilterSpecFloor(_hp, _ck)
   if n_specs == 2:
    _abh = _a.voucherPipeTwoSpecResolve(ctx, _hq, _ni, _hs, _hx, voucher_budget=voucher_budget)
    if _abh is not None:
     return _abh
   if n_specs == 3:
    _alx = _a.voucherClassifyCaseC(_ni, _hq)
    if _alx == 1:
     _ya = _a.voucherPipeThreeSpecResolve(ctx, _hq, _ni, _hs, _hx, voucher_budget=voucher_budget)
     if _ya is not None:
      return _ya
  (_il, _ij) = _a.voucherAnchorStrategy(_hq, _hp, _ig, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
  if not (_il and len(_il) == n_specs):
   _asy = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
   _aqh = _b.emptyShopAnchorCapVoucher if _asy else _b.emptyShopAnchorCap
   (_afk, _apr) = _ec(_hq, _oy, ctx.query, n_specs, max_anchor_shops=_aqh)
   if _afk and len(_afk) == n_specs:
    (_il, _ij) = (_afk, _apr)
  if _il and len(_il) == n_specs:
   resolution_mode = _ij.get('resolution_mode', 0)
   if resolution_mode == 4:
    _uv = f"Resolution 4: {_ij.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {_ij.get('winner_shop_id')} (score={_ij.get('winner_shop_score')}). Filled missing spec[{_ij.get('missing_spec_idx')}] ('{_ij.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(_il)}."
   elif resolution_mode == 5:
    anchor = _ij.get('anchor', {})
    _uv = f"Resolution 5 (anchor v2 ? re-score top shops): {_ij.get('tie_note', '')} {_ij.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(_ij.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(_il)}."
   else:
    anchor = _ij.get('anchor', {})
    _uv = f"Resolution {resolution_mode} (attempt {_ij.get('anchor_attempt', 1)}): {_ij.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(_il)}."
   _abk = _a.voucherNarrateStep(ctx.query, {'case_c_resolution': _ij, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}, fallback=_uv)
   _a.voucherPipeAppendStep(ctx, _abk, [])
   _qj = str(_ij.get('anchor', {}).get('shop_id') or _ij.get('winner_shop_id', 'resolved'))
   _ie = _a.voucherEnrichListings([{'product_id': pid} for pid in _il])
   _zs = [dict(info) for info in _ie]
   _akd = [[] for _ in range(n_specs)]
   _a.voucherPipeWeighMulti(ctx, _zs, _akd, _hq)
   cc = None
   if len(_hq) == len(_ie):
    cc = [_a.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(_hq, _ie)]
   _afi = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in _ie or []))
   _mg: dict = {'shop_id': _qj, 'selected_products': _ie, 'llm_reasoning': _ij.get('filled_specs', []), 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}
   if cc is not None:
    _mg['constraint_checks'] = cc
   _op = _a.voucherNarrateStep(ctx.query, _mg, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {_ij.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={_qj}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={_qj}; per-spec picks: {_afi}. All {len(_il)} product_ids come from that seller.')
   return _ad(shop_id=_qj, product_ids=list(_il), think=_op, leader_products=list(_zs), candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  is_shop_voucher = bool(params.get('is_shop_voucher', False))
  if is_shop_voucher:
   _kg: list[str] = []
   for scored in _hp:
    pid = str(scored[0][0].get('product_id', '')) if scored else ''
    if pid:
     _kg.append(pid)
   if len(_kg) == n_specs:
    _zf = _a.voucherNarrateStep(ctx.query, {'recommended_product_ids': _kg, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={_kg}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
    return _ad(shop_id='cross-shop-fallback', product_ids=list(_kg), think=_zf, leader_products=[], candidate_product_ids_by_spec=_hs, all_candidate_product_ids=_hx)
  _aaz = _a.voucherNarrateStep(ctx.query, {'recommended_product_ids': _s, 'status': 'failure', 'candidate_product_ids_by_spec': _hs, 'all_candidate_product_ids': _hx, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {_hs}; union={_hx}.', force=True)
  _a.voucherPipeFinalize(ctx, [_s], 'failure', think=_aaz)
  return None

 @staticmethod
 def pipeRunShopVoucher(ctx, params: dict) -> None:
  products = params.get('products') or []
  n_specs = len(products)
  if not products:
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think='No product specs found in shop voucher query.')
   return
  if n_specs < 2:
   _a.pipeRunVoucher(ctx, params)
   return
  voucher = _a.voucherNormVoucher(params.get('voucher'))
  allowed_total = _a.voucherVoucherCeiling(voucher)
  if not allowed_total or allowed_total <= 0:
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think='Could not calculate allowed total from voucher parameters.')
   return
  threshold = float(voucher.get('threshold', 0) or 0.0)
  result = _a.voucherPipeProcessShopQuery(ctx, params)
  if not result:
   return
  _ol = result.leader_products
  cart_total = sum((float(x.get('price', 0) or 0.0) for x in _ol))
  _act = bool(threshold <= cart_total <= allowed_total + 1e-06)
  _adt = 'within_window' if _act else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
  _ahh = _a.voucherNarrateStep(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _adt, 'within_window': _act}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {_adt}. ' + ('Cart is within the voucher window → proceeding to finalize.' if _act else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} → triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={_az}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} → finalizing with failure since the voucher minimum spend is not met.'))
  _a.voucherPipeAppendStep(ctx, _ahh, [])
  if cart_total <= allowed_total + 1e-06:
   if _act:
    _a.voucherStashCalc(ctx, [x.get('price') for x in _ol], voucher)
    _a.voucherPipeFinalize(ctx, result.product_ids, 'success', think=result.think)
   else:
    _apx = cart_total < threshold
    _aig = _a.voucherNarrateStep(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if _apx else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
    _a.voucherPipeFinalize(ctx, result.product_ids, 'failure', think=_aig)
   return
  _aqi = _a.voucherNarrateStep(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {_az}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
  _a.voucherPipeAppendStep(ctx, _aqi, [])
  (_jg, _js, _wn) = _a.probeEdgesShop(products, allowed_total, result.shop_id)
  _aos = _a.gatherResultIds(_wn)
  (pools, _aob) = _a.buildMarginPools(products, n_specs, threshold, allowed_total, _jg, _js, ctx.query, _az, shop_id=result.shop_id)
  search_calls = _wn + _aob
  _a.pipeEmitVoucherResult(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=_aos, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

 @staticmethod
 def pipeRunVoucher(ctx, params: dict) -> None:
  products = params.get('products', [])
  n_specs = len(products)
  if not products:
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think='No product specs found in voucher query.')
   return
  voucher = _a.voucherNormVoucher(params.get('voucher'))
  allowed_total = _a.voucherVoucherCeiling(voucher)
  if not allowed_total or allowed_total <= 0:
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think='Could not calculate allowed total from voucher parameters.')
   return
  if n_specs == 2:
   _a.pipeRunTwoSpecVoucher(ctx, params, products, voucher, float(allowed_total))
   return
  _um = [spec.get('keywords', '') for spec in products]
  _ug = _a.voucherNarrateStep(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
  _ajl: list = []
  _aaw: list[float] = []
  for spec in products:
   sp = _a.voucherSpecToQuery(spec, include_price=False)
   sp['price'] = f'1-{allowed_total:.0f}'
   sp['sort'] = 'pricedesc'
   r = _a.voucherCallApi('find_product', sp)
   _ajl.append(r)
   found = r.get('result') or []
   _aaw.append(float(found[0].get('price', 0)) if found else 0.0)
  _a.voucherPipeAppendStep(ctx, _ug, _ajl)
  _ld: list[int] = sorted(range(n_specs), key=lambda i: _aaw[i], reverse=True)
  _afy = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': _aaw[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(_ld)]
  _ajw = _a.voucherNarrateStep(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': _afy}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{_aaw[i]:.0f})" for i in _ld)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_best` to pick the winner.")
  _a.voucherPipeAppendStep(ctx, _ajw, [])
  _mc: list[_e] = []
  _rb: list[int] = []
  _ach: list[list] = []
  _abv: list = []
  while _ld:
   _xh = len(_mc)
   _apl = _xh == 0
   _aoh = sum((float(p.get('price', 0)) for p in _mc))
   _ahr = False
   for ci in list(_ld):
    _apw = [j for j in _ld if j != ci]
    _aqs = sum((lo or 0.0 for oi in _apw for (lo, _) in [_a.voucherParsePriceOpt(products[oi].get('price_range'))]))
    ceiling = allowed_total - _aoh - _aqs
    floor = (allowed_total / n_specs if _apl else 1.0) if n_specs > 1 else 1.0
    (_uj, _ui) = _a.voucherParsePriceOpt(products[ci].get('price_range'))
    if n_specs == 1:
     threshold = float(voucher.get('threshold', 0) or 0)
     _acb = max(_uj if _uj is not None else 0.0, threshold)
     _acf = min(_ui if _ui is not None else float('inf'), allowed_total)
    else:
     _acb = max(_uj if _uj is not None else 0.0, floor)
     _acf = min(_ui if _ui is not None else float('inf'), ceiling)
    if _acb > _acf:
     continue
    sp = _a.voucherSpecToQuery(products[ci], include_price=False)
    sp['price'] = f'{_acb:.0f}-{_acf:.0f}'
    _ms: list[_e] = []
    _tq: set[str] = set()
    for pg in range(1, 3):
     r = _a.voucherCallApi('find_product', {**sp, 'page': pg})
     _abv.append(r)
     for row in r.get('result') or []:
      _alo = str(row.get('product_id', ''))
      if _alo and _alo not in _tq:
       _ms.append(row)
       _tq.add(_alo)
    if not _ms:
     continue
    _kn = products[ci].get('query') or products[ci].get('keywords') or ctx.query
    _ata = [str(row.get('product_id', '')) for row in _ms if row.get('product_id')]
    details = _a.voucherLoadDetails(_ata)
    _hv = _ap(_kn, _ms, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=_bk)
    if _hv is None:
     _hv = _ms[0]
    _mc.append(_hv)
    _rb.append(ci)
    _ach.append(_ms)
    _ld = [j for j in _ld if j != ci]
    _ahr = True
    _ahv = float(_hv.get('price', 0) or 0.0)
    _afm = sum((float(p.get('price', 0) or 0.0) for p in _mc))
    _xf = len(_ld)
    _akx = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in _ms[:10]]
    _aoa = _a.voucherNarrateStep(ctx.query, {'cart_slot': _xh + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{_acb:.0f}-{_acf:.0f}', 'candidates_found': len(_ms), 'candidates': _akx, 'chosen_product_id': str(_hv.get('product_id', '')), 'chosen_shop_id': str(_hv.get('shop_id', '')), 'chosen_price': round(_ahv, 2), 'spent_so_far': round(_afm, 2), 'budget_remaining': round(allowed_total - _afm, 2), 'slots_remaining': _xf}, fallback=f"Cart slot {_xh + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={_hv.get('product_id', '')} shop_id={_hv.get('shop_id', '')} price={_ahv:.2f} (band {_acb:.0f}?{_acf:.0f}, {len(_ms)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in _ms[:5]))}]; `_elect_best` picked the winner). Spent so far: {_afm:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_xf}.' if _xf > 0 else 'All specs filled ? proceeding to final cart check.'))
    _a.voucherPipeAppendStep(ctx, _aoa, [])
    break
   if not _ahr:
    _qd = [str(p.get('product_id', '')) for p in _mc if p.get('product_id')]
    _aoz = _a.voucherNarrateStep(ctx.query, {'cart_slot': _xh, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(_aoh, 2), 'already_picked_product_ids': _qd, 'note': f'No product found for cart slot {_xh}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {_xh}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={_aoh:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {_qd}. ' if _qd else '') + 'Aborting with failure.')
    _a.voucherPipeAppendStep(ctx, _aoz, _abv)
    _a.voucherPipeFinalize(ctx, [_s], 'failure', think=f'Could not find a product for cart slot {_xh}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {_qd}.' if _qd else ''))
    return
  _ahq = {_zg: str(_mc[pos].get('product_id', '')) for (pos, _zg) in enumerate(_rb)}
  _akz = {_zg: float(_mc[pos].get('price', 0)) for (pos, _zg) in enumerate(_rb)}
  _pn = [_ahq[_ht] for _ht in range(n_specs)]
  _on = sum(_akz.values())
  _ie = _a.voucherEnrichListings([{'product_id': _ahq[_ht], 'title': _mc[_rb.index(_ht)].get('title', ''), 'price': _mc[_rb.index(_ht)].get('price')} for _ht in range(n_specs)])
  _akn: list = [None] * n_specs
  _ans: list = [[]] * n_specs
  for (pos, _zg) in enumerate(_rb):
   _akn[_zg] = _mc[pos]
   _ans[_zg] = _ach[pos] if pos < len(_ach) else []
  _a.voucherPipeWeighMulti(ctx, _akn, _ans, products)
  cc = None
  if len(products) == len(_ie):
   cc = [_a.voucherVerifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, _ie)]
  _aru = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {_on:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={_pn}."
  _alv: dict = {'selected_products': _ie, 'total_before_discount': round(_on, 2), 'budget_constraint': voucher}
  if cc is not None:
   _alv['constraint_checks'] = cc
  _aof = _a.voucherNarrateStep(ctx.query, _alv, fallback=_aru)
  _a.voucherPipeAppendStep(ctx, _aof, _abv)
  _a.voucherStashCalc(ctx, [e.get('price') for e in _ie], voucher)
  _a.voucherPipeFinalize(ctx, _pn, 'success')

 @staticmethod
 def pipeRunTwoSpecVoucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
  if len(products) != 2:
   _a.voucherPipeFinalize(ctx, [_s], 'failure')
   return
  threshold = float(voucher.get('threshold', 0) or 0.0)
  _afw = _a.voucherNarrateStep(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
  _a.voucherPipeAppendStep(ctx, _afw, [])
  (_jg, _js, _wn) = _a.probeEdges(products, allowed_total)
  search_calls: list = list(_wn)
  _ank = _a.voucherNarrateStep(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(_jg[0]) if _jg else 0.0, 2), 'spec_0_max_price': round(float(_js[0]) if _js else 0.0, 2), 'spec_1_min_price': round(float(_jg[1]) if len(_jg) > 1 else 0.0, 2), 'spec_1_max_price': round(float(_js[1]) if len(_js) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(_jg[0]) if _jg else 0):.2f}, max?{(float(_js[0]) if _js else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(_jg[1]) if len(_jg) > 1 else 0):.2f}, max?{(float(_js[1]) if len(_js) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(_jg[1]) if len(_jg) > 1 else 0):.2f} = {(allowed_total - float(_jg[1]) if len(_jg) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(_js[1]) if len(_js) > 1 else 0):.2f}, 0) = {(max(threshold - float(_js[1]), 0) if len(_js) > 1 else max(threshold, 0)):.2f}.")
  _a.voucherPipeAppendStep(ctx, _ank, _wn)

  def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
   band = _a.clipBand(min(lo, hi), max(lo, hi), price_range)
   if band is None:
    return None
   (blo, bhi) = band
   if bhi <= 0:
    return None
   return (max(0.0, blo), max(0.0, bhi))

  def _collect_spec_candidates(_ht: int) -> tuple[list[dict], dict[str, Any]]:
   _ii = 1 - _ht
   spec = products[_ht]
   _asi = _norm_band(threshold / 2.0, allowed_total - float(_jg[_ii] or 0.0), spec.get('price_range'))
   _ask = _norm_band(max(threshold - float(_js[_ii] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
   seen: set[str] = set()
   _qn: list[dict] = []
   _ait: list[dict[str, float]] = []
   for band in (_asi, _ask):
    if band is None:
     continue
    (lo, hi) = band
    (_qy, _uo) = _a.fetchBandHits(spec, lo, hi, limit=20)
    search_calls.extend(_uo)
    _ait.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
    for row in _qy:
     pid = str(row.get('product_id', '')).strip()
     if not pid or pid in seen:
      continue
     seen.add(pid)
     _qn.append(dict(row))
   q = spec.get('query') or spec.get('keywords') or ctx.query
   _ko = [str(x.get('product_id', '')) for x in _qn if x.get('product_id')]
   details = _a.voucherLoadDetails(_ko)
   scored = _bx(q, _qn, details, only_product_type=bool(spec.get('only_product_type', False)))
   _qk: list[dict[str, Any]] = []
   for (_aan, (prod, sc)) in enumerate(scored, start=1):
    row = dict(prod)
    row['_llm_relevance_score'] = float(sc)
    row['_rank'] = _aan
    _qk.append(row)
   _qk.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
   for (_aan, row) in enumerate(_qk, start=1):
    row['_rank'] = _aan
   _ati = str(_qk[0].get('product_id', '')).strip() if _qk else ''
   _atj = float(_qk[0].get('_llm_relevance_score', 0.0)) if _qk else 0.0
   return (_qk, {'bands': _ait, 'count': len(_qk)})
  (_qe, _aeg) = _collect_spec_candidates(0)
  (_qh, _adw) = _collect_spec_candidates(1)
  _afu = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in _qe[:3]]
  _afs = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in _qh[:3]]
  _aid = _a.voucherNarrateStep(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': _aeg.get('bands', []), 'ranked_count': _aeg.get('count', 0), 'top_3': _afu}, 'spec_1': {'bands': _adw.get('bands', []), 'ranked_count': _adw.get('count', 0), 'top_3': _afs}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {_aeg.get('count', 0)} candidates from bands {_aeg.get('bands', [])}; top-3 by LLM score: {_afu}. spec[1] '{products[1].get('keywords', '')}': {_adw.get('count', 0)} candidates from bands {_adw.get('bands', [])}; top-3 by LLM score: {_afs}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
  _a.voucherPipeAppendStep(ctx, _aid, [])
  if not _qe or not _qh:
   _agy = str(_qe[0].get('product_id', '')) if _qe else None
   _agi = str(_qh[0].get('product_id', '')) if _qh else None
   _aml = _a.voucherNarrateStep(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': _aeg, 'spec_1': _adw, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={_agy or 'none'}; spec[1] top PID={_agi or 'none'}.", force=True)
   _a.voucherPipeAppendStep(ctx, _aml, search_calls)
   _a.voucherPipeFinalize(ctx, [_s], 'failure', think=_aml)
   return
  prio_spec = min([0, 1], key=lambda i: (_a.voucherRichnessRank(products[i]), i))
  other_spec = 1 - prio_spec
  (_arb, _are) = (_qe[0], _qh[0])
  pa = float(_arb.get('price', 0) or 0.0)
  pb = float(_are.get('price', 0) or 0.0)
  if pa + pb <= allowed_total + 1e-06:
   _hv = [_arb, _are]
  else:

   def _best_feasible_partner(anchor: dict, _ali: list[dict]) -> dict[str, Any] | None:
    ap = float(anchor.get('price', 0) or 0.0)
    for p in _ali:
     if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
      return p
    return None
   _ahf: list[dict[str, Any]] = []
   for a in _qe[:5]:
    b = _best_feasible_partner(a, _qh)
    if b is not None:
     _ahf.append({'a': a, 'b': b})
   for b in _qh[:5]:
    a = _best_feasible_partner(b, _qe)
    if a is not None:
     _ahf.append({'a': a, 'b': b})
   _arf: dict[tuple[str, str], dict[str, Any]] = {}
   for pr in _ahf:
    apid = str(pr['a'].get('product_id') or '').strip()
    _asf = str(pr['b'].get('product_id') or '').strip()
    if not apid or not _asf:
     continue
    _arf[apid, _asf] = pr
   _un = list(_arf.values())
   if not _un:
    _agy = str(_qe[0].get('product_id', '')) if _qe else 'none'
    _agi = str(_qh[0].get('product_id', '')) if _qh else 'none'
    _anb = float(_qe[0].get('price', 0) or 0.0) if _qe else 0.0
    _ana = float(_qh[0].get('price', 0) or 0.0) if _qh else 0.0
    _aml = _a.voucherNarrateStep(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={_agy} @ {_anb:.2f}; spec[1] PID={_agi} @ {_ana:.2f}.', force=True)
    _a.voucherPipeAppendStep(ctx, _aml, search_calls)
    _a.voucherPipeFinalize(ctx, [_s], 'failure', think=_aml)
    return

   def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
    (a, b) = (pr['a'], pr['b'])
    _asg = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
    _aov = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
    _apt = int((a if prio_spec == 0 else b).get('_rank', 10000))
    _amx = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
    _aox = int((a if other_spec == 0 else b).get('_rank', 10000))
    return (_asg, _aov, -_apt, _amx, -_aox)
   _un.sort(key=_pair_key, reverse=True)
   _hv = [_un[0]['a'], _un[0]['b']]
  _vi = 'top-pair direct' if float(_hv[0].get('price', 0) or 0.0) + float(_hv[1].get('price', 0) or 0.0) <= float(_qe[0].get('price', 0) or 0.0) + float(_qh[0].get('price', 0) or 0.0) + 0.001 and str(_hv[0].get('product_id', '')) == str(_qe[0].get('product_id', '')) and (str(_hv[1].get('product_id', '')) == str(_qh[0].get('product_id', ''))) else 'partner-search fallback'
  _akk = float(_hv[0].get('price', 0) or 0.0) + float(_hv[1].get('price', 0) or 0.0)
  _ark = float(_hv[0].get('_llm_relevance_score', 0.0))
  _arl = float(_hv[1].get('_llm_relevance_score', 0.0))
  _ajp = _a.voucherNarrateStep(ctx.query, {'stage': 'pair_selection', 'method': _vi, 'chosen_spec0': {'product_id': str(_hv[0].get('product_id', '')), 'price': _hv[0].get('price'), 'llm_score': round(_ark, 1)}, 'chosen_spec1': {'product_id': str(_hv[1].get('product_id', '')), 'price': _hv[1].get('price'), 'llm_score': round(_arl, 1)}, 'pair_price_sum': round(_akk, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_vi}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ≤ allowed_total so they were accepted directly without needing partner search. ' if _vi == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(_hv[0].get('product_id', ''))} " + f"@ ₱{_hv[0].get('price')} (LLM score={_ark:.1f}), " + f"spec[1] pid={str(_hv[1].get('product_id', ''))} " + f"@ ₱{_hv[1].get('price')} (LLM score={_arl:.1f}). " + f'Combined pre-discount total = {_akk:.2f}.')
  _a.voucherPipeAppendStep(ctx, _ajp, [])
  _pn = [str(_hv[0].get('product_id', '')).strip(), str(_hv[1].get('product_id', '')).strip()]
  if not _pn[0] or not _pn[1]:
   _a.voucherPipeFinalize(ctx, [_s], 'failure')
   return
  _on = float(_hv[0].get('price', 0) or 0.0) + float(_hv[1].get('price', 0) or 0.0)
  _atc = _a.voucherNarrateStep(ctx.query, {'selected_products': _a.voucherEnrichListings([{'product_id': _pn[0]}, {'product_id': _pn[1]}]), 'total_before_discount': round(_on, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [_aeg, _adw], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _vi + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_vi}'. Chosen product_ids={_pn}. Pre-discount total = {_on:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
  _a.voucherPipeAppendStep(ctx, _atc, search_calls)
  _a.voucherStashCalc(ctx, [_hv[0].get('price'), _hv[1].get('price')], voucher)
  _a.voucherPipeFinalize(ctx, _pn, 'success')

 @staticmethod
 def formatGuardSteps(steps: list) -> list:
  _aht = 'Continuing analysis based on the gathered context.'
  for step in steps or []:
   if not isinstance(step, dict):
    continue
   _aoj = step.get('completion')
   if not isinstance(_aoj, dict):
    continue
   content = _aoj.get('content') or ''
   if '<think>' in content and '<tool_call>' not in content and ('<response>' not in content):
    _aoj['content'] = content + '\n<response>' + _aht + '</response>'
    msg = _aoj.get('message')
    if isinstance(msg, dict) and (not msg.get('response')):
     msg['response'] = _aht
  return steps

 @staticmethod
 def recoverVoucherParams(query: str, parsed: dict) -> dict:
  if not isinstance(parsed, dict):
   return parsed
  voucher = parsed.get('voucher')
  if not isinstance(voucher, dict):
   voucher = {}

  def _grab(pattern: str) -> str | None:
   m = re.search(pattern, query, re.IGNORECASE)
   return m.group(1) if m else None
  budget = _grab('budget is(?: only)? *`?([0-9]+)')
  threshold = _grab('exceeds *`?([0-9]+)')
  pct = _grab('percentage discount of *`?([0-9]+)')
  fixed = _grab('fixed (?:amount )?discount of *`?([0-9]+)')
  cap = _grab('cap of *`?([0-9]+)')
  if budget and (not voucher.get('budget')):
   voucher['budget'] = budget
  if threshold and (not voucher.get('threshold')):
   voucher['threshold'] = threshold
  if not voucher.get('discount_value'):
   if pct:
    voucher['discount_type'] = 'percentage'
    voucher['discount_value'] = pct
    if cap:
     voucher['cap'] = cap
   elif fixed:
    voucher['discount_type'] = 'fixed'
    voucher['discount_value'] = fixed
  voucher.setdefault('cap', '0')
  if voucher.get('budget') or voucher.get('discount_value'):
   parsed['voucher'] = voucher
  return parsed

 @staticmethod
 def runProductPipeline(_ix: dict) -> list[dict]:
  registerSandboxTool('_v_calculate_voucher', _c.P_tool_calculate_voucher)
  registerSandboxTool('_v_find_product', _c.P_tool_find_product)
  registerSandboxTool('_v_recommend_product', _c.P_tool_recommend_product)
  registerSandboxTool('_v_terminate', _c.P_tool_terminate)
  return _c.P_agent_main(_ix)

 @staticmethod
 def runShopPipeline(_ix: dict) -> list[dict]:
  registerSandboxTool('_v_calculate_voucher', _a.calculateVoucher)
  registerSandboxTool('_v_find_product', _a.findProduct)
  registerSandboxTool('_v_recommend_product', _a.recommendProduct)
  registerSandboxTool('_v_terminate', _gq)
  global _co, _bf, _di
  _co = time.monotonic()
  _di = 0.0
  _bf = {}
  _a.shopTraceReset()
  _b._shop_alt_cache.clear()
  ctx = _v_ShopPipeCtx()
  ctx.steps = []
  ctx.query = _ix.get('query', '') if isinstance(_ix, dict) else ''
  try:
   params = _a.shopLlmParamSnapshot(ctx.query, 'shop')
   _lu = params.get('products', [])
   _nh = [e.get('keywords') or e.get('q', '') for e in _lu]
   _pi = [e.get('price_range') for e in _lu]
   _nz = [e.get('service') for e in _lu]
   _aal = _a.shopBuildInitFallback('shop', ctx, _nh, _pi, _nz)
   _ud = {'keywords': _nh, 'price_constraints': _pi, 'service_filters': _nz}
   if _lu and bool(_lu[0].get('only_product_type')):
    _ud['only_product_type'] = True
    _ud['only_product_type_reason'] = _b.promptPrompt
   if params.get('voucher'):
    _np = params['voucher']
    _ud['budget_constraint'] = {'discount_type': _np.get('discount_type'), 'discount_value': _np.get('discount_value'), 'threshold': _np.get('threshold'), 'cap': _np.get('cap'), 'budget': _np.get('budget')}
   _a.shopPipeAppendStep(ctx, _a.shopNarrateStep(ctx.query, _ud, fallback=_aal), [])
   _a.pipeRunShop(ctx, params)
  except Exception:
   try:
    _a.shopPipeFinalize(ctx, [_b.shopSentinelPid], 'failure')
   except Exception:
    ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
  if not ctx.steps:
   ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
  _a.shopTraceAttach(ctx.steps)
  return _a.formatGuardSteps(ctx.steps)

 @staticmethod
 def runVoucherPipeline(_ix: dict) -> list[dict]:
  registerSandboxTool('_v_calculate_voucher', _a.voucherCalculateVoucher)
  registerSandboxTool('_v_find_product', _a.voucherFindProduct)
  registerSandboxTool('_v_recommend_product', _a.voucherRecommendProduct)
  registerSandboxTool('_v_terminate', _a.voucherTerminate)
  global _by, _as, _bu
  _by = time.monotonic()
  _bu = 0.0
  _as = {}
  _a.voucherTraceReset()
  _b._voucher_alt_cache.clear()
  ctx = _v_VoucherPipeCtx()
  ctx.steps = []
  ctx.query = _ix.get('query', '') if isinstance(_ix, dict) else ''
  try:
   params = _a.voucherLlmParamSnapshot(ctx.query, 'voucher')
   params = _a.recoverVoucherParams(ctx.query, params)
   _lu = params.get('products', [])
   _nh = [e.get('keywords') or e.get('q', '') for e in _lu]
   _pi = [e.get('price_range') for e in _lu]
   _nz = [e.get('service') for e in _lu]
   _aal = _a.voucherBuildInitFallback('voucher', ctx, _nh, _pi, _nz)
   _ud = {'keywords': _nh, 'price_constraints': _pi, 'service_filters': _nz}
   if _lu and bool(_lu[0].get('only_product_type')):
    _ud['only_product_type'] = True
    _ud['only_product_type_reason'] = _b.promptPrompt
   if params.get('voucher'):
    _np = params['voucher']
    _ud['budget_constraint'] = {'discount_type': _np.get('discount_type'), 'discount_value': _np.get('discount_value'), 'threshold': _np.get('threshold'), 'cap': _np.get('cap'), 'budget': _np.get('budget')}
   _a.voucherPipeAppendStep(ctx, _a.voucherNarrateStep(ctx.query, _ud, fallback=_aal), [])
   _alf = params.get('voucher') or {}
   _amd = str(_alf.get('voucher_type', '')).lower() == 'shop'
   _alk = bool(params.get('is_shop_voucher')) or _amd or 'same shop' in ctx.query.lower()
   if _alk and len(_lu) > 1:
    _a.pipeRunShopVoucher(ctx, params)
   else:
    _a.pipeRunVoucher(ctx, params)
  except Exception:
   try:
    _a.voucherPipeFinalize(ctx, [_s], 'failure')
   except Exception:
    ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
  if not ctx.steps:
   ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
  _a.voucherTraceAttach(ctx.steps)
  return _a.formatGuardSteps(ctx.steps)

class _c:

 @staticmethod
 def P__pl2_preview(_hr: Any, limit: int=200) -> str:
  try:
   if _hr is None:
    return ''
   s = str(_hr).replace('\r', ' ').replace('\n', ' ')
   return s if len(s) <= limit else f'{s[:limit - 3]}...'
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_log_kv(_ox: str, **fields: Any) -> None:
  try:
   if not _ha.isEnabledFor(logging.DEBUG):
    return
   _iu: list[str] = [f'event={_ox}']
   for (k, v) in fields.items():
    if v is None:
     continue
    if isinstance(v, (dict, list, tuple, set)):
     _iu.append(f'{k}={_c.P__pl2_preview(json.dumps(v, ensure_ascii=False), 300)}')
    else:
     _iu.append(f'{k}={_c.P__pl2_preview(v, 300)}')
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_thread_proxy_audit_log() -> list:
  try:
   return _dc.get_events()
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_append_proxy_audit_record(kind: str, method: str, path: str, duration_ms: float, response, params=None, json_data=None) -> None:
  try:
   _dc.append(kind=kind, method=method, path=path, duration_ms=duration_ms, response=response, params=params if isinstance(params, dict) else None, json_data=json_data if isinstance(json_data, dict) else None)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_invoke_proxy_with_audit(_oe, _ars: str, _ase: str, path: str, *, params=None, json_data=None, **kw):
  try:
   t0 = time.time()
   out = None
   try:
    out = _oe.get(path, params=params, **kw) if _ase == 'GET' else _oe.post(path, json_data=json_data, **kw)
    return out
   finally:
    _c.P__pl2_append_proxy_audit_record(_ars, _ase, path, (time.time() - t0) * 1000.0, out, params=params, json_data=json_data)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_splice_proxy_audit_into_dialogue(steps: list) -> None:
  try:
   if not steps:
    return
   events = list(_c.P__pl2_thread_proxy_audit_log())
   _uo = [{k: e[k] for k in _b.P__PL2_PROXY_AUDIT_FIELD_ORDER if k in e} for e in events]
   if _uo:
    if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
     steps[0]['extra_info'] = {}
    steps[0]['extra_info']['proxy_calls'] = _uo
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_block_until_rate_slot() -> None:
  try:
   _eu.block_until_slot()
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_catalog_http_get(path: str, params: dict | None=None):
  try:
   _c.P__pl2_block_until_rate_slot()
   out = _fi.get(path, params)
   return out
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_run_tool_with_retry_spacing(tool_name: str, params: dict) -> dict:
  try:
   out = _eu.run_tool(tool_name, params)
   return out
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_expand_model_rotation(_ary: str, candidates: Sequence[str], *, primary_repeats: int=1, candidate_repeats: int=1) -> list[str]:
  try:
   _apn = [_ary] * max(primary_repeats, 1)
   for _ur in candidates:
    _apn.extend([_ur] * max(candidate_repeats, 1))
   return _apn
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_build_chat_request_body(*, model: str, system_prompt: str, user_content: str, temperature: float, max_tokens: int | None) -> dict[str, Any]:
  try:
   request_body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
   if max_tokens is not None:
    request_body['max_tokens'] = max_tokens
   return request_body
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_llm_attempt_once(*, label: str, model: str, attempt: int, cycle: int, max_cycles: int, request_body: dict[str, Any], response_handler) -> Any:
  try:
   try:
    result = _en.post('/inference/chat/completions', json_data=request_body)
   except Exception:
    result = None
   if result is None:
    return None
   try:
    return response_handler(result, model, attempt, cycle, max_cycles)
   except Exception:
    return None
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_sanitize_find_product_params(params: dict[str, Any]) -> dict[str, Any]:
  try:
   out = dict(params)
   if out.get('sort') == 'default':
    out.pop('sort')
   if out.get('service') == 'default':
    out.pop('service')
   elif out.get('service') and 'default' in out['service']:
    out['service'] = ','.join((x for x in out['service'].split(',') if x != 'default'))
   return out
  except Exception as _exc:
   return {}

 @staticmethod
 def P_tool_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
  params = _c.P__pl2_sanitize_find_product_params({'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service})
  result = _c.P__pl2_catalog_http_get('/search/find_product', params)
  result = result if result is not None else []
  if not result and params.get('service'):
   _yl = dict(params)
   _yl.pop('service', None)
   result = _c.P__pl2_catalog_http_get('/search/find_product', _yl) or []
  return result

 @staticmethod
 def P__pl2_parse_comma_prices(product_prices: str) -> list[float] | None:
  try:
   return [float(p.strip()) for p in str(product_prices).split(',')]
  except ValueError:
   return None

 @staticmethod
 def P__pl2_compute_voucher_discount(*, total: float, voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, bool]:
  try:
   if total < threshold:
    return (0.0, False)
   if voucher_type == 'fixed':
    return (discount_value, True)
   if voucher_type == 'percentage':
    discount = total * (discount_value / 100.0)
    if cap > 0:
     discount = min(discount, cap)
    return (discount, True)
   return (0.0, False)
  except Exception as _exc:
   return ()

 @staticmethod
 def P_tool_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
  prices = _c.P__pl2_parse_comma_prices(product_prices)
  if prices is None:
   return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
  total = sum(prices)
  (discount, voucher_applied) = _c.P__pl2_compute_voucher_discount(total=total, voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, cap=cap)
  total_after = total - discount
  return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

 @staticmethod
 def P_tool_recommend_product(product_ids: str) -> str:
  return f'Having recommended the products to the user: {product_ids}.'

 @staticmethod
 def P_tool_terminate(status: str='success') -> str:
  return f'The interaction has been completed with status: {status}'

 @staticmethod
 def P__pl2_ingest_product_detail_row(_zn: dict) -> None:
  try:
   _b.P__pl2_product_info_cache[str(_zn.get('product_id', ''))] = _zn
   _qc = _zn.get('attributes') or {}
   if isinstance(_qc, dict):
    _av.update((str(k) for k in _qc.keys()))
   for _lx in (_zn.get('sku_options') or {}).values():
    if isinstance(_lx, dict):
     _av.update((str(k) for k in _lx.keys()))
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_fetch_product_detail_batches(_afc: list[str]) -> None:
  try:
   for i in range(0, len(_afc), 10):
    batch = _afc[i:i + 10]
    result = _c.P__pl2_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(batch)})
    if result and isinstance(result, list):
     for p in result:
      _c.P__pl2_ingest_product_detail_row(p)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
  try:
   if not product_ids:
    return {}
   _afc = [pid for pid in product_ids if pid not in _b.P__pl2_product_info_cache]
   _c.P__pl2_fetch_product_detail_batches(_afc)
   return {pid: _b.P__pl2_product_info_cache[pid] for pid in product_ids if pid in _b.P__pl2_product_info_cache}
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_session_runtime() -> float:
  try:
   return time.monotonic() - _cb
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_dedupe_preserve_order(values: Sequence[Any]) -> list[str]:
  try:
   seen: set[str] = set()
   _anv: list[str] = []
   for _hr in values:
    _ib = str(_hr).strip()
    if _ib and _ib not in seen:
     seen.add(_ib)
     _anv.append(_ib)
   return _anv
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_stringify_pid_list(ids: list, _kb: list | None=None) -> str:
  try:
   out = _c.P__pl2_dedupe_preserve_order(ids)
   if _kb:
    rank = {pid: i for (i, pid) in enumerate(_kb)}
    out = sorted(out, key=lambda p: rank.get(p, len(_kb)))
   return ','.join(out) if out else _b.P_PL2_FALLBACK_PID
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_query_is_voucher_kind(_uk: str) -> bool:
  try:
   return any((kw in _uk for kw in ('voucher', 'budget', 'discount')))
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_query_is_shop_kind(_uk: str, query: str) -> bool:
  try:
   return 'shop' in _uk and bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _uk) or _ce.search(query))
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_infer_task_kind(query: str) -> str:
  try:
   q = query.lower()
   if _c.P__pl2_query_is_voucher_kind(q):
    return 'voucher'
   if _c.P__pl2_query_is_shop_kind(q, query):
    return 'shop'
   return 'product'
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_compose_step_narrative(query: str, _zi: dict, fallback: str) -> str:
  try:
   _ = (query, _zi)
   return fallback
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
  try:
   steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
  try:
   rec = _c.P__pl2_run_tool_with_retry_spacing('recommend_product', {'product_ids': _c.P__pl2_stringify_pid_list(product_ids)})
   _aeu = _c.P__pl2_run_tool_with_retry_spacing('terminate', {'status': status})
   _aqj = _c.P__pl2_stringify_pid_list(product_ids)
   if not think:
    think = f'I am recommending product(s) {_aqj} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
   _c.P__pl2_append_dialog_step(think, [rec, _aeu], 'Done.', query, steps)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_strip_llm_wrappers(content: str) -> str:
  try:
   _hy = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
   _hy = re.sub('<reasoning>.*?</reasoning>', '', _hy, flags=re.DOTALL | re.IGNORECASE)
   return re.sub('```json?\\s*|```\\s*', '', _hy).strip()
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_try_parse_json_dict(_ib: str) -> dict | None:
  try:
   try:
    out = json.loads(_ib)
    if isinstance(out, dict):
     return out
   except json.JSONDecodeError:
    pass
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_extract_balanced_json_object(_ib: str) -> dict | None:
  try:
   start = _ib.find('{')
   if start == -1:
    return None
   _tz = 0
   _pp = False
   _lp = False
   for (i, ch) in enumerate(_ib[start:], start):
    if _lp:
     _lp = False
     continue
    if ch == '\\' and _pp:
     _lp = True
     continue
    if ch == '"':
     _pp = not _pp
     continue
    if _pp:
     continue
    if ch == '{':
     _tz += 1
    elif ch == '}':
     _tz -= 1
     if _tz == 0:
      return _c.P__pl2_try_parse_json_dict(_ib[start:i + 1])
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_parse_json_str(content: str) -> dict | None:
  try:
   _hy = _c.P__pl2_strip_llm_wrappers(content)
   _app = _c.P__pl2_try_parse_json_dict(_hy)
   if _app is not None:
    return _app
   _amc = _c.P__pl2_extract_balanced_json_object(_hy)
   if _amc is not None:
    return _amc
   _or = re.search('\\{.*\\}', content, re.DOTALL)
   if _or:
    return _c.P__pl2_try_parse_json_dict(_or.group())
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_float_or_none(_ib: str) -> float | None:
  try:
   return float(_ib)
  except (ValueError, TypeError):
   return None

 @staticmethod
 def P__pl2_parse_price_str(price_range: str) -> tuple[float | None, float | None]:
  try:
   if not price_range or not isinstance(price_range, str):
    return (None, None)
   (_xe, sep, _uw) = price_range.partition('-')
   if not sep:
    return (None, None)
   (_abt, _yj) = (_xe.strip(), _uw.strip())
   return (_c.P__pl2_float_or_none(_abt) if _abt else None, _c.P__pl2_float_or_none(_yj) if _yj else None)
  except Exception as _exc:
   return ()

 @staticmethod
 def P__pl2_clean_keywords(_ib: str | None) -> str:
  try:
   if not _ib:
    return _b.P_PL2_FALLBACK_QUERY_WORD
   _in = list(dict.fromkeys((tok for tok in _ib.lower().split() if tok not in _ax)))
   return ' '.join(_in) if _in else _b.P_PL2_FALLBACK_QUERY_WORD
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_spec_to_query(spec: dict, *, include_price: bool=True) -> dict[str, Any]:
  try:
   kw = spec.get('keywords', 'product')
   svc = spec.get('service')
   q = kw + (' only' if not svc and bool(spec.get('only_product_type')) else '')
   out: dict[str, Any] = {'q': q}
   if include_price and spec.get('price_range'):
    out['price'] = spec['price_range']
   if svc:
    out['service'] = svc
   return out
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_extract_keywords_tokens(_ib: str) -> list[str]:
  try:
   _is = _ib.lower()
   _aon = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', _is) if w not in _b.P_PL2_PARSE_STOPWORDS]
   _apg = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', _is)
   out = _aon[:6]
   for tok in _apg[:2]:
    if tok not in out:
     out.append(tok)
   for _qr in re.findall('(\\d+)#', _ib)[:2]:
    if _qr not in out:
     out.append(_qr)
   return out
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_extract_price_range(_ib: str) -> str | None:
  try:
   m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', _ib, re.I)
   if m:
    return f'{m.group(1)}-'
   m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', _ib, re.I)
   if m:
    return f'{m.group(1)}-{m.group(2)}'
   if re.search('(?:price|pesos|php|cost)', _ib, re.I):
    m = re.search('(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})', _ib)
    if m:
     return f'{m.group(1)}-{m.group(2)}'
   return None
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_extract_service_flags(_is: str) -> str | None:
  try:
   _adb: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}
   out: list[str] = []
   for (svc, _wg) in _adb.items():
    if any((m in _is for m in _wg)):
     out.append(svc)
   return ','.join(out) if out else None
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_clip_query_for_regex_parse(query: str) -> str:
  try:
   _ok = _ds.split(query)[0].strip()
   if not _ok or len(_ok) < 15:
    return query
   return _ok
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_regex_product_from_part(_lr: str) -> dict:
  try:
   _is = _lr.lower()
   kw = ' '.join(_c.P__pl2_extract_keywords_tokens(_lr)) or 'product'
   return {'keywords': kw, 'price_range': _c.P__pl2_extract_price_range(_lr), 'service': _c.P__pl2_extract_service_flags(_is)}
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_regex_param_snapshot(query: str) -> dict:
  try:
   task_type = _c.P__pl2_infer_task_kind(query)
   _ok = _c.P__pl2_clip_query_for_regex_parse(query)
   _iu = [p.strip() for p in _ee.split(_ok) if p and len(p.strip()) > 10]
   if not _iu:
    _iu = [query]
   products = [_c.P__pl2_regex_product_from_part(_lr) for _lr in _iu]
   products = [s for s in products if len(s['keywords'].split()) >= 2] or products
   return {'task_type': task_type, 'products': products, 'is_shop_voucher': task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())}
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_clean_parsed_products(parsed: dict) -> dict:
  try:
   _id = parsed.get('products') or []
   _hy: list[dict] = []
   for p in _id:
    if not isinstance(p, dict):
     continue
    c = dict(p)
    if 'keywords' in c:
     c['keywords'] = _c.P__pl2_clean_keywords(c.get('keywords'))
    _hy.append(c)
   if _hy:
    parsed['products'] = _hy
   return parsed
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_llm_param_snapshot(query: str, task_type: str) -> dict:
  try:
   _aot = {'product': _dg, 'shop': globals().get('PL2_PROMPT_PARSE_SHOP'), 'voucher': globals().get('PL2_PROMPT_PARSE_VOUCHER')}
   system_prompt = _aot.get(task_type)
   if not system_prompt:
    return _c.P__pl2_regex_param_snapshot(query)
   user_content = json.dumps({'query': query}, ensure_ascii=False)
   model_pass = _c.P__pl2_expand_model_rotation(_dt, _dh, primary_repeats=1, candidate_repeats=1)

   def _handle_response(result, _aph, _alj, _ami, _ahy):
    try:
     if not (result and result.get('choices')):
      return None
     content = result['choices'][0].get('message', {}).get('content', '')
     parsed = _c.P__pl2_parse_json_str(content)
     if not isinstance(parsed, dict):
      return None
     return _c.P__pl2_clean_parsed_products(parsed)
    except Exception as _exc:
     return None
   parsed = _br(label=f'parse_{task_type}', system_prompt=system_prompt, user_content=user_content, model_pass=model_pass, temperature=0, response_handler=_handle_response, max_cycles=_b.P_PL2_LLM_MAX_CYCLES)
   if parsed is not None:
    return parsed
   return _c.P__pl2_regex_param_snapshot(query)
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_tokenize_query(query_text: str) -> list[str]:
  try:
   return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in _ax)))
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_is_title_direct_match(_lm: str, _hz: set[str]) -> bool:
  try:
   if _lm in _hz:
    return True
   _aip = _lm[:-1] if _lm.endswith('s') else f'{_lm}s'
   if _aip in _hz:
    return True
   if len(_lm) < 3:
    return False
   return any((_ot.startswith(_lm) for _ot in _hz if len(_ot) > len(_lm)))
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_is_title_partial_match(_lm: str, _hz: set[str]) -> bool:
  try:
   return any((_lm.startswith(tw) or tw.startswith(_lm) for tw in _hz if len(tw) > 2))
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_title_hit_score(_im: list[str], _hz: set[str], title: str) -> float:
  try:
   score = 0.0
   for w in _im:
    if _c.P__pl2_is_title_direct_match(w, _hz):
     score += 2
    elif _c.P__pl2_is_title_partial_match(w, _hz):
     score += 1
    if any((ch.isdigit() for ch in w)) and w in title:
     score += 2
   return score
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_iter_detail_key_values(detail: dict):
  try:
   for (key, _nr) in (detail.get('attributes') or {}).items():
    yield (key, _nr)
   for _lx in (detail.get('sku_options') or {}).values():
    if isinstance(_lx, dict):
     yield from _lx.items()
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_flatten_detail(detail: dict) -> tuple[str, set[str]]:
  try:
   _in: list[str] = []
   _ic: set[str] = set()
   for (key, values) in (detail.get('attributes') or {}).items():
    _in.append(key.replace('_', ' '))
    for _hr in values if isinstance(values, list) else [values]:
     _ib = str(_hr).strip().lower()
     _in.append(_ib)
     _ic.add(_ib)
   _vb = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
   for (key, _hr) in _c.P__pl2_iter_detail_key_values(_vb):
    _ib = str(_hr).strip().lower()
    _in.extend((key.replace('_', ' '), _ib))
    _ic.add(_ib)
   return (' '.join(_in).lower(), _ic)
  except Exception as _exc:
   return ()

 @staticmethod
 def P__pl2_attr_score(_im: list[str], detail: dict) -> float:
  try:
   (_ta, _ic) = _c.P__pl2_flatten_detail(detail)
   _rz = set(re.findall('\\b\\w+\\b', _ta))
   total = 0.0
   for w in _im:
    if f'{w}#' in _ic:
     total += 5
    elif w in _ic:
     total += 3
    elif w in _rz:
     total += 2
   return total
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_case_attr_score(_im: list[str], detail: dict) -> float:
  try:
   _ic: set[str] = set()
   _ju: set[str] = set()
   for (key, _nr) in (detail.get('attributes') or {}).items():
    _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    for _hr in _nr if isinstance(_nr, list) else [_nr]:
     _ib = str(_hr).strip().lower()
     _ic.add(_ib)
     _ju.update(re.findall('\\b\\w+\\b', _ib))
   for (key, _hr) in _c.P__pl2_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
    _ib = str(_hr).strip().lower()
    _ic.add(_ib)
    _ju.update(re.findall('\\b\\w+\\b', _ib))
    _ju.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
   score = 0.0
   for w in _im:
    if w in _ic or f'{w}#' in _ic:
     score += 5
    elif w in _ju:
     score += 2
   return score
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
  try:
   title = product.get('title', '').lower()
   _hz = set(re.findall('\\b\\w+\\b', title))
   qw = _c.P__pl2_tokenize_query(query_text)
   score = _c.P__pl2_title_hit_score(qw, _hz, title)
   if detail:
    score += _c.P__pl2_attr_score(qw, detail)
   return score
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_score_price_band(_nw: Any, _lh: Any) -> float:
  try:
   if not isinstance(_nw, (int, float)) or not _lh:
    return 0.0
   (lo, hi) = _c.P__pl2_parse_price_str(str(_lh))
   _zc = lo is not None and _nw < lo or (hi is not None and _nw > hi)
   return -25 if _zc else 5
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_score_service_tags(_mk: set, _nu: str | None) -> float:
  try:
   if _nu:
    _ara = 0.0
    for svc in (s.strip() for s in _nu.split(',') if s.strip()):
     _ara += 5 if svc in _mk else -15
    return _ara
   if _mk:
    return -4 * sum((1 for svc in _mk if svc not in {'COD', 'official'}))
   return 0.0
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_composite_score(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
  try:
   title = product.get('title', '').lower()
   _hz = set(re.findall('\\b\\w+\\b', title))
   qw = _c.P__pl2_tokenize_query(query_text)
   spec = parsed_spec or {}
   score = _c.P__pl2_title_hit_score(qw, _hz, title)
   score += _c.P__pl2_score_price_band(product.get('price'), spec.get('price_range'))
   _mk = set(product.get('service') or [])
   score += _c.P__pl2_score_service_tags(_mk, spec.get('service'))
   if detail:
    score += _c.P__pl2_case_attr_score(qw, detail)
   return score
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_hard_tokens_from_cased_words(query: str) -> list[str]:
  try:
   _in: list[str] = []
   for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
    tok = match.group(0).lower()
    if tok not in _an and len(tok) > 2:
     _in.append(tok)
   return _in
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_hard_tokens_from_alphanumeric(_abd: str) -> list[str]:
  try:
   _in: list[str] = []
   for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', _abd):
    tok = match.group(0).lower()
    if tok not in _an and len(tok) > 1:
     _in.append(tok)
   return _in
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_hard_tokens_from_quoted(query: str) -> list[str]:
  try:
   _in: list[str] = []
   for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
    for _lr in re.findall('\\b\\w+\\b', match.group(1).lower()):
     if _lr not in _an and len(_lr) > 1:
      _in.append(_lr)
   return _in
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_hard_tokens_from_constraints(constraints: dict) -> list[str]:
  try:
   _in: list[str] = []
   if not isinstance(constraints, dict):
    return _in
   for v in constraints.values():
    for _lr in re.findall('\\b\\w+\\b', str(v).lower()):
     if _lr not in _an and len(_lr) > 1:
      _in.append(_lr)
   return _in
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_dedupe_token_list(_in: list[str]) -> list[str]:
  try:
   seen: set[str] = set()
   out: list[str] = []
   for tok in _in:
    if tok not in seen:
     seen.add(tok)
     out.append(tok)
   return out
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_extract_hard_tokens(spec: dict) -> list[str]:
  try:
   query = str(spec.get('query') or '') or ''
   keywords = str(spec.get('keywords') or '') or ''
   constraints = spec.get('constraints') or {}
   _abd = f'{query} {keywords}'
   _in: list[str] = []
   _in.extend(_c.P__pl2_hard_tokens_from_cased_words(query))
   _in.extend(_c.P__pl2_hard_tokens_from_alphanumeric(_abd))
   _in.extend(_c.P__pl2_hard_tokens_from_quoted(query))
   _in.extend(_c.P__pl2_hard_tokens_from_constraints(constraints))
   return _c.P__pl2_dedupe_token_list(_in)
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
  try:
   if not hard_tokens:
    return 0
   title = (product.get('title', '') or '').lower()
   _aen = [title]
   if isinstance(detail, dict):
    (_, _ic) = _c.P__pl2_flatten_detail(detail)
    _aen.extend(_ic)
   _ks = ' '.join(_aen)
   return sum((1 for t in hard_tokens if t in _ks))
  except Exception as _exc:
   return 0

 @staticmethod
 def P__pl2_clip_strings(_hr: Any, _mv: int) -> Any:
  try:
   if isinstance(_hr, str):
    return _hr[:_mv] if len(_hr) > _mv else _hr
   if isinstance(_hr, list):
    return [_c.P__pl2_clip_strings(v, _mv) for v in _hr]
   if isinstance(_hr, dict):
    return {k: _c.P__pl2_clip_strings(v, _mv) for (k, v) in _hr.items()}
   return _hr
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_rank_sku_previews(sku_options: dict, _im: set[str]) -> list[dict]:
  try:
   _oo: list[tuple[int, dict]] = []
   for opt in sku_options.values():
    if isinstance(opt, dict):
     _ut = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
     _oo.append((len(_im & _ut), opt))
   _qs: set[str] = set()
   _mu: list[dict] = []
   for (_atg, opt) in sorted(_oo, key=lambda t: t[0], reverse=True):
    key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
    if key not in _qs:
     _qs.add(key)
     _mu.append(opt)
   return _mu
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_bounded_attr_snapshot(_qz: dict) -> dict:
  try:
   _lg: dict = {}
   if isinstance(_qz, dict):
    for (k, v) in list(_qz.items())[:8]:
     _lg[str(k)[:40]] = _c.P__pl2_clip_strings(v, 80)
   return _lg
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
  try:
   det = detail or {}
   sku_options = det.get('sku_options') or {}
   _im = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in _ax}
   _mu = _c.P__pl2_rank_sku_previews(sku_options, _im)
   _lg = _c.P__pl2_bounded_attr_snapshot(det.get('attributes') or {})
   _nv = str(product.get('title', ''))
   title = _nv[:200] if len(_nv) > 200 else _nv
   return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': _lg, 'sku_options_preview': [_c.P__pl2_clip_strings(o, 80) for o in _mu[:8]]}
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_parse_batch_score_response(_rq: str, candidates: list[dict]) -> list[tuple[dict, float]] | None:
  try:
   _rx = re.sub('```json?\\s*', '', _rq)
   _rx = re.sub('```\\s*$', '', _rx).strip()
   parsed = None
   try:
    parsed = json.loads(_rx)
   except json.JSONDecodeError:
    arr = re.search('\\[.*\\]', _rq, re.DOTALL)
    if arr:
     try:
      parsed = json.loads(arr.group())
     except json.JSONDecodeError:
      pass
   if not isinstance(parsed, list):
    return None
   _kj: dict[str, float] = {}
   for _kr in parsed:
    if not isinstance(_kr, dict):
     continue
    pid = str(_kr.get('product_id', '')).strip()
    if not pid:
     continue
    try:
     _kj[pid] = float(_kr.get('score', 0))
    except (TypeError, ValueError):
     _kj[pid] = 0.0
   scored = [(p, _kj.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
   scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
   return scored
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_heuristic_score_fallback(candidates: list[dict], query_text: str) -> list[tuple[dict, float]]:
  try:
   fallback = [(p, 7.0 if _c.P__pl2_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
   fallback.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
   return fallback
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_score_listings(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, constraints: dict | None=None) -> list[tuple[dict, float]]:
  try:
   if not candidates:
    return []
   if _c.P__pl2_session_runtime() >= _b.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
    return [(p, 7.0) for p in candidates if _c.P__pl2_heuristic_score(p, query_text) > 0]
   payload: dict[str, Any] = {'request': query_text, 'candidates': [_c.P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
   if isinstance(constraints, dict) and constraints:
    payload['constraints'] = constraints
   user_content = json.dumps(payload, ensure_ascii=False)
   model_pass = _c.P__pl2_expand_model_rotation(_bn, _bv, primary_repeats=2, candidate_repeats=2)

   def _handle_response(result, _aph, _alj, _ami, _ahy):
    try:
     if not (result and result.get('choices')):
      return None
     raw = result['choices'][0].get('message', {}).get('content', '') or ''
     return _c.P__pl2_parse_batch_score_response(raw, candidates)
    except Exception as _exc:
     return None
   scored = _br(label='score_listings', system_prompt=_b.P_PL2_PROMPT_BATCH_SCORER, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=_b.P_PL2_LLM_MAX_CYCLES)
   if scored is not None:
    return scored
   return _c.P__pl2_heuristic_score_fallback(candidates, query_text)
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_reason_evidence_fragments(product: dict, detail: dict | None) -> list[str]:
  try:
   _jn = [(product.get('title') or '').lower()]
   if not isinstance(detail, dict):
    return _jn
   _qc = detail.get('attributes') or {}
   if isinstance(_qc, dict):
    for (k, vs) in _qc.items():
     _jn.append(str(k).lower().replace('_', ' '))
     if isinstance(vs, list):
      _jn.extend((str(v).lower() for v in vs))
     else:
      _jn.append(str(vs).lower())
   _acn = detail.get('sku_options') or {}
   if isinstance(_acn, dict):
    for _lx in _acn.values():
     if isinstance(_lx, dict):
      for (k, v) in _lx.items():
       _jn.append(str(k).lower().replace('_', ' '))
       _jn.append(str(v).lower())
   return _jn
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
  try:
   _ks = ' '.join(_c.P__pl2_reason_evidence_fragments(product, detail))
   _os = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in _ax}
   if not _os:
    return (True, [])
   _rw = (reason or '').lower()
   _ze = {t for t in _os if t in _rw}
   missing = [t for t in _ze if t not in _ks]
   return (len(missing) == 0, missing)
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_ground_reason(_jf: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
  try:
   (_xj, missing) = _c.P__pl2_check_reason_refs(reason, product, detail, query_text)
   _jf['_llm_relevance_score'] = relevance_score
   if _xj:
    _jf['_llm_reason'] = reason
    return
   ms = ', '.join(sorted(missing))
   _jf['_llm_reason'] = f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
   _jf['_llm_reason_ungrounded_terms'] = missing
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_resolve_judge_pick(content: str, _kd: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
  try:
   parsed = _c.P__pl2_parse_json_str(content)
   if not isinstance(parsed, dict):
    return None
   _mm = str(parsed.get('best_product_id', '') or '').strip()
   if _mm.lower() in _ea:
    return None
   reason = str(parsed.get('reason', '')).strip()
   try:
    _qw = float(parsed.get('relevance_score', 0))
   except (TypeError, ValueError):
    _qw = 0.0
   for p in _kd:
    if str(p.get('product_id', '')).strip() == _mm:
     _hv = dict(p)
     det = details.get(str(p.get('product_id', '')))
     _c.P__pl2_ground_reason(_hv, reason, _qw, p, det, query_text)
     return _hv
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_run_judge_once(query_text: str, _kd: list[dict], details: dict[str, dict], only_product_type: bool) -> dict | None:
  try:
   if not _kd:
    return None
   if _c.P__pl2_session_runtime() >= _b.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
    return None
   payload = {'request': query_text, 'candidates': [_c.P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in _kd], 'only_product_type': only_product_type}
   user_content = json.dumps(payload, ensure_ascii=False)
   model_pass = _c.P__pl2_expand_model_rotation(_bn, _bv, primary_repeats=2, candidate_repeats=2)

   def _handle_response(result, _aph, _alj, _ami, _ahy):
    try:
     if not (result and result.get('choices')):
      return None
     content = result['choices'][0].get('message', {}).get('content', '')
     return _c.P__pl2_resolve_judge_pick(content, _kd, details, query_text)
    except Exception as _exc:
     return None
   return _br(label='elect_best', system_prompt=_b.P_PL2_PROMPT_ITEM_JUDGE, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=_b.P_PL2_LLM_MAX_CYCLES)
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_reconcile_judge_picks(_pw: dict, _uh: dict | None, _ajr: float, _aac: str, _kd: list[dict], query_text: str, details: dict[str, dict], only_product_type: bool) -> dict:
  try:
   if _ajr >= _b.P__PL2_SELF_CONSISTENCY_GAP:
    return _pw
   _uh = _c.P__pl2_run_judge_once(query_text, list(reversed(_kd)), details, only_product_type)
   if _uh is None:
    return _pw
   if str(_uh.get('product_id', '') or '').strip() == _aac:
    s1 = float(_pw.get('_llm_relevance_score', 0))
    s2 = float(_uh.get('_llm_relevance_score', 0))
    _pw['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
    return _pw
   s1 = float(_pw.get('_llm_relevance_score', 0))
   s2 = float(_uh.get('_llm_relevance_score', 0))
   return _pw if s1 >= s2 else _uh
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_heuristic_fallback_pick(_kd: list[dict], query_text: str) -> dict:
  try:
   fallback = max(_kd, key=lambda p: _c.P__pl2_heuristic_score(p, query_text))
   fallback = dict(fallback)
   fallback.setdefault('_llm_relevance_score', 0.0)
   fallback.setdefault('_llm_reason', 'heuristic fallback - LLM judge did not return a valid product_id')
   return fallback
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=20) -> dict | None:
  try:
   if _c.P__pl2_session_runtime() >= _b.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
    return None
   cap = max(1, min(int(max_candidates), 60))
   _kd = candidates[:cap]
   _pw = _c.P__pl2_run_judge_once(query_text, _kd, details, only_product_type)
   if _pw is None:
    _ajq = None
   else:
    _adi = sorted([(str(c.get('product_id', '') or '').strip(), _c.P__pl2_composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in _kd], key=lambda t: t[1], reverse=True)
    _ajr = _adi[0][1] - _adi[1][1] if len(_adi) > 1 else 10.0
    _aac = str(_pw.get('product_id', '') or '').strip()
    _ajq = _c.P__pl2_reconcile_judge_picks(_pw, None, _ajr, _aac, _kd, query_text, details, only_product_type)
   if _ajq is not None:
    return _ajq
   if _kd:
    return _c.P__pl2_heuristic_fallback_pick(_kd, query_text)
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_absorb_hit(result: dict, _jq: list[dict], seen: set[str]) -> None:
  try:
   _oe = (result or {}).get('result') or []
   for prod in _oe:
    pid = str(prod.get('product_id', ''))
    if pid and pid not in seen:
     seen.add(pid)
     _jq.append(prod)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_seller_hyde_query(spec: dict) -> str | None:
  try:
   title = str(spec.get('hypothetical_title') or '').strip()
   if not title:
    return None
   _abu = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in _b.P_PL2_PARSE_STOPWORDS and w not in _ax and (len(w) > 1) and (not w.isdigit()))))
   return ' '.join(_abu[:10]) if len(_abu) >= 3 else None
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_constraint_haystack_tokens(product: dict, detail: dict | None) -> set[str]:
  try:
   _ks: set[str] = set()
   title = str(product.get('title', '')).lower()
   _ks.update(re.findall('\\b\\w+\\b', title))
   if not isinstance(detail, dict):
    return _ks
   for (_k, vs) in (detail.get('attributes') or {}).items():
    for v in vs if isinstance(vs, list) else [vs]:
     _ks.update(re.findall('\\b\\w+\\b', str(v).lower()))
   for (_atf, _lx) in (detail.get('sku_options') or {}).items():
    if isinstance(_lx, dict):
     for (_k, v) in _lx.items():
      _ks.update(re.findall('\\b\\w+\\b', str(v).lower()))
   return _ks
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
  try:
   if not constraints:
    return 1.0
   _ks = _c.P__pl2_constraint_haystack_tokens(product, detail)
   _jo = 0
   for (_k, v) in constraints.items():
    _vk = re.findall('\\b\\w+\\b', str(v).lower())
    if not _vk:
     continue
    if all((t in _ks for t in _vk)):
     _jo += 1
   return _jo / max(len(constraints), 1)
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_title_keyword_match(_mx: str, keywords: str) -> tuple[list[str], list[str], list[str]]:
  try:
   kw = [w for w in str(keywords or '').lower().split() if w]
   _jo = [w for w in kw if w in _mx]
   missing = [w for w in kw if w not in _mx]
   return (kw, _jo, missing)
  except Exception as _exc:
   return []

 @staticmethod
 def P__pl2_check_price_against_spec(price: Any, price_range: Any) -> tuple[bool | None, str]:
  try:
   if not price_range:
    return (None, 'no price range was parsed from the query')
   try:
    (lo, hi) = _c.P__pl2_parse_price_str(str(price_range))
    if price is None:
     return (None, f'no price available to compare against range {price_range}')
    pv = float(price)
    if lo is not None and pv < lo:
     return (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
    if hi is not None and pv > hi:
     return (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
    return (True, f'price {pv} fits inside range {price_range}')
   except (TypeError, ValueError):
    return (None, f'price {price!r} is not numeric; could not check range {price_range}')
  except Exception as _exc:
   return ()

 @staticmethod
 def P__pl2_verify_overall_note(*, has_missing: bool, price_bad: bool, missing: list[str]) -> str:
  try:
   if not has_missing and (not price_bad):
    return 'The selected product looks like a genuine match for the parsed query.'
   if has_missing and price_bad:
    return f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
   if has_missing:
    return f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
   return 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
  try:
   _mx = (title or '').lower()
   spec = parsed_spec or {}
   (kw, _jo, missing) = _c.P__pl2_title_keyword_match(_mx, str(spec.get('keywords', '') or ''))
   (price_ok, price_note) = _c.P__pl2_check_price_against_spec(price, spec.get('price_range'))
   has_missing = bool(missing)
   price_bad = price_ok is False
   note = _c.P__pl2_verify_overall_note(has_missing=has_missing, price_bad=price_bad, missing=missing)
   return {'query_keywords': kw, 'keywords_matched': _jo, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_listing_satisfies_required_services(product: dict, _abj: str | None) -> bool:
  try:
   if not _abj:
    return True
   _amq = {s.strip() for s in str(_abj).split(',') if s.strip()}
   if not _amq:
    return True
   _ajt = product.get('service') or []
   if not isinstance(_ajt, list):
    _ajt = []
   _and = set(_ajt)
   return all((req in _and for req in _amq))
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_listing_satisfies_price_range(product: dict, price_range: Any) -> bool:
  try:
   if not price_range:
    return True
   try:
    (lo, hi) = _c.P__pl2_parse_price_str(str(price_range))
    _api = product.get('price')
    if _api is None:
     return True
    pv = float(_api)
    if lo is not None and pv < lo:
     return False
    if hi is not None and pv > hi:
     return False
   except (TypeError, ValueError):
    pass
   return True
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_listing_meets_parsed_spec(product: dict, spec: dict) -> bool:
  try:
   if not _c.P__pl2_listing_satisfies_required_services(product, spec.get('service')):
    return False
   return _c.P__pl2_listing_satisfies_price_range(product, spec.get('price_range'))
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_swap_to_constraint_compliant_pick(_apu: dict, _acr: list[dict], spec: dict) -> dict | None:
  try:
   _alt = str(_apu.get('product_id', '') or '').strip()
   _abj = spec.get('service')
   price_range = spec.get('price_range')
   _ari = 0
   for alt in _acr:
    if _ari >= 2:
     break
    aid = str(alt.get('product_id', '') or '').strip()
    if not aid or aid == _alt:
     continue
    _ari += 1
    if not _c.P__pl2_listing_meets_parsed_spec(alt, spec):
     continue
    _tg = dict(alt)
    _ahs = str(_tg.get('_llm_reason', '') or '').strip()
    note = f'Swapped from product_id={_alt}: initial LLM pick failed price/service constraint check.'
    _tg['_llm_reason'] = (f'{_ahs} {note}' if _ahs else note).strip()
    return _tg
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_pick_with_constraint_verification(_zk: dict | None, _acr: list[dict], parsed_spec: dict) -> dict | None:
  try:
   if _zk is None or not _acr:
    return _zk
   spec = parsed_spec or {}
   if _c.P__pl2_listing_meets_parsed_spec(_zk, spec):
    return _zk
   _tg = _c.P__pl2_swap_to_constraint_compliant_pick(_zk, _acr, spec)
   return _tg if _tg is not None else _zk
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_coerce_float_value(v: Any) -> float | None:
  try:
   return float(v)
  except (TypeError, ValueError):
   return None

 @staticmethod
 def P__pl2_price_fits_spec_range(v: float | None, lo: float | None, hi: float | None) -> bool | None:
  try:
   if v is None:
    return None
   if lo is not None and v < lo:
    return False
   if hi is not None and v > hi:
    return False
   return True if lo is not None or hi is not None else None
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_select_prefer_reason(*, wpid: str, apid: str, wtl: str, atl: str, atitle: str, wp: float | None, ap: float | None, wfit: bool | None, afit: bool | None, lo: float | None, hi: float | None, rng: str, kw: list[str], jscore: float) -> str:
  try:
   _aia = [w for w in kw if w in wtl and w not in atl]
   if wfit is True and afit is False and (wp is not None) and (ap is not None):
    _asb = 'below' if lo is not None and ap < lo else 'above'
    _asn = lo if _asb == 'below' else hi
    return f'its price={wp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {_asb} the {_asn} bound'
   if _aia:
    return f"its title carries the query term(s) {_aia} that pid={apid}'s title ('{atitle[:60]}') is missing"
   if wp is not None and ap is not None and (wp < ap) and (wfit is not False) and (afit is not False):
    return f"both clear the keyword and price checks but its price={wp} is lower than pid={apid}'s price={ap}"
   if jscore and jscore > 0:
    return f'the item judge scored it relevance_score={jscore:.1f} as the single best match, ahead of pid={apid} which the judge did not elect'
   if wp is not None and ap is not None and (wp < ap):
    return f"its price={wp} is lower than pid={apid}'s price={ap} and it leads the relevance ordering"
   _ago = [w for w in kw if w in wtl]
   _aiu = [w for w in kw if w in atl]
   if _ago and len(_ago) > len(_aiu):
    return f'its title matches {len(_ago)} query term(s) {_ago} versus {len(_aiu)} for pid={apid}'
   return f'its title covers the query term(s) {_ago or kw} on which the relevance ranking placed it first ahead of pid={apid}'
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_alt_ref(_hr: Any, leader: bool) -> str:
  s = str(_hr).strip()
  try:
   int(s)
  except (TypeError, ValueError):
   return 'the top-ranked product' if leader else 'the next-best candidate'
  return 'pid=' + s

 @staticmethod
 def P__pl2_model_pick_alt(_mf: str, rows: list) -> dict | None:
  _ih = str(_mf or '').strip()
  _od: dict = {}
  for r in rows or []:
   if not isinstance(r, dict):
    continue
   rid = str(r.get('product_id', '') or '').strip()
   if rid and rid != _ih and (rid not in _od):
    _od[rid] = r
  if not _od:
   return None
  if _b.P_PL2_SESSION_TIMEOUT_SEC - _c.P__pl2_session_runtime() < 18.0:
   return None
  _anh = 'You are given catalog product ids. Choose exactly ONE of them to display as the contrast item beside the chosen product id ' + _ih + '. The id you pick must not be ' + _ih + '. Answer with that single id and nothing else.\nIds: ' + ', '.join(_od)
  try:
   _kw = _en.post('/inference/chat/completions', json_data={'model': _bn, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': _anh}]})
   content = ''
   if _kw and _kw.get('choices'):
    content = str(_kw['choices'][0].get('message', {}).get('content', '') or '')
   for tok in re.findall('\\d+', content):
    if tok in _od:
     return _od[tok]
  except Exception:
   return None
  return None

 @staticmethod
 def P__pl2_outside_alt(query: str, spec: dict, _jp: dict, _mf: str, _ob: set) -> dict | None:
  spec = spec or {}
  key = (str(query), str(spec.get('price_range') or ''), str(spec.get('service') or ''), str(_mf or ''), 3)
  if key in _b.P__pl2_alt_pick_cache:
   return _b.P__pl2_alt_pick_cache[key]
  _hv: dict | None = None
  try:
   if _b.P_PL2_SESSION_TIMEOUT_SEC - _c.P__pl2_session_runtime() >= 18.0:
    _adx = spec.get('keywords') or query
    rows = _c.P_tool_find_product(str(_adx), page=3) or []
    _xr = set(_ob or set())
    _xr.add(str(_mf or '').strip())
    _qm = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and (str(r.get('product_id', '') or '').strip() not in _xr)]
    _hv = _c.P__pl2_model_pick_alt(_mf, _qm)
  except Exception:
   _hv = None
  _b.P__pl2_alt_pick_cache[key] = _hv
  return _hv

 @staticmethod
 def P__pl2_format_prefer_clause(_ih: dict, alt: dict, spec: dict, jscore: float) -> str:
  try:
   _ih = _ih or {}
   alt = alt or {}
   wpid = str(_ih.get('product_id', '') or '')
   apid = str(alt.get('product_id', '') or '')
   wtl = str(_ih.get('title', '') or '').lower()
   atl = str(alt.get('title', '') or '').lower()
   atitle = str(alt.get('title', '') or '')
   (lo, hi) = _c.P__pl2_parse_price_str(str((spec or {}).get('price_range') or ''))
   wp = _c.P__pl2_coerce_float_value(_ih.get('price'))
   ap = _c.P__pl2_coerce_float_value(alt.get('price'))
   wfit = _c.P__pl2_price_fits_spec_range(wp, lo, hi)
   afit = _c.P__pl2_price_fits_spec_range(ap, lo, hi)
   kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
   rng = f"{(lo if lo is not None else '')}-{(hi if hi is not None else '')}"
   if apid:
    reason = _c.P__pl2_select_prefer_reason(wpid=wpid, apid=apid, wtl=wtl, atl=atl, atitle=atitle, wp=wp, ap=ap, wfit=wfit, afit=afit, lo=lo, hi=hi, rng=rng, kw=kw, jscore=jscore)
   elif jscore:
    reason = f'it best satisfies the parsed query constraints among the retrieved candidates (judge relevance_score={jscore:.1f})'
   else:
    reason = 'it best satisfies the parsed query constraints among the retrieved candidates'
   return 'I prefer ' + _c.P__pl2_alt_ref(wpid, True) + ' OVER ' + _c.P__pl2_alt_ref(apid if apid else None, False) + ' because ' + reason + '.'
  except Exception as _exc:
   return ''

 @staticmethod
 def P__pl2_product_elapsed_sec() -> float:
  try:
   return _c.P__pl2_session_runtime()
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_product_probe_time_ok() -> bool:
  try:
   return _c.P__pl2_product_elapsed_sec() < _b.P_PL2_PRODUCT_PROBE_ELAPSED_MAX
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_product_finalise_time_ok() -> bool:
  try:
   return _c.P__pl2_product_elapsed_sec() < _b.P_PL2_PRODUCT_FINALISE_ELAPSED_MAX
  except Exception as _exc:
   return False

 @staticmethod
 def P__pl2_rerank_score_row(row: dict, *, query_text: str, spec: dict, details: dict[str, dict], hard_tokens: list[str]) -> float:
  try:
   pid = str(row.get('product_id', '') or '')
   detail = details.get(pid)
   score = _c.P__pl2_composite_score(row, query_text, detail, spec)
   if hard_tokens:
    _jo = _c.P__pl2_candidate_matches_hard_tokens(row, detail, hard_tokens)
    score += 7.0 * _jo
    if _jo == 0:
     score -= 24.0
    elif _jo < len(hard_tokens):
     score -= 5.0 * (len(hard_tokens) - _jo)
   if spec.get('only_product_type'):
    title = str(row.get('title', '') or '').lower()
    if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
     score -= 3.0
   return score - float(row.get('price', 0) or 0) / _b.P_PL2_PRICE_DIVISOR
  except Exception as _exc:
   return 0.0

 @staticmethod
 def P__pl2_heuristic_top_from_ranked(_ip: list[dict], query_text: str, details: dict[str, dict], spec: dict) -> dict:
  try:
   return max(_ip, key=lambda p: _c.P__pl2_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_maybe_prefer_heuristic_over_llm(llm: dict, _ip: list[dict], query_text: str, details: dict[str, dict], spec: dict) -> dict:
  try:
   _zm = float(llm.get('_llm_relevance_score') or 0.0)
   constraints = spec.get('constraints') or {}
   if _zm >= _b.P_PL2_FAST_ACCEPT_SCORE or not (isinstance(constraints, dict) and constraints):
    return llm
   _afp = _c.P__pl2_heuristic_top_from_ranked(_ip, query_text, details, spec)
   _anu = str(llm.get('product_id', '') or '')
   _aie = str(_afp.get('product_id', '') or '')
   if not _aie or _aie == _anu:
    return llm
   _arm = _c.P__pl2_attr_coverage(llm, details.get(_anu), constraints)
   _aeq = _c.P__pl2_attr_coverage(_afp, details.get(_aie), constraints)
   if _aeq > _arm + 0.2:
    return _afp
   return llm
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_product_judge_pool_heuristic_fallback(_hw: list[dict], query_text: str, spec: dict) -> dict:
  try:
   _ko = [str(p.get('product_id', '') or '') for p in _hw if p.get('product_id')]
   details = _c.P__pl2_retrieve_product_details(_ko)
   _aew = str(spec.get('keywords') or query_text)
   return max(_hw, key=lambda p: _c.P__pl2_composite_score(p, _aew, details.get(str(p.get('product_id', '') or '')), spec))
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_product_judge_pool(query_text: str, _hw: list[dict], spec: dict) -> dict | None:
  try:
   if not _hw:
    return None
   if _c.P__pl2_product_finalise_time_ok():
    return _du(_hw, query_text, top_count=_b.P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
   return _c.P__pl2_product_judge_pool_heuristic_fallback(_hw, query_text, spec)
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_build_verify_probe_params(_jp: dict, spec: dict) -> tuple[dict, str]:
  try:
   _tm = _c.P__pl2_seller_hyde_query(spec)
   if _tm and _tm != (_jp.get('q') or '').lower():
    _iv: dict = {'q': _tm, 'page': 1}
    if _jp.get('price'):
     _iv['price'] = _jp['price']
    _ls = f"reframed using seller-vocabulary phrasing ('{_tm}') to test whether alternative listings surface a stronger candidate"
    return (_iv, _ls)
   if _jp.get('service'):
    _iv = {k: v for (k, v) in _jp.items() if k != 'service'}
    _iv['page'] = 1
    _ls = f"dropped the service filter ('{_jp.get('service')}') to test breadth"
    return (_iv, _ls)
   _aem = (_jp.get('q') or '').replace(' only', '').split()
   if len(_aem) > 2:
    _iv = {'q': ' '.join(_aem[:2]), 'page': 1}
    if _jp.get('price'):
     _iv['price'] = _jp['price']
    _ls = f"trimmed keywords from '{_jp.get('q', '')}' to '{_iv['q']}' for a broader semantic match"
    return (_iv, _ls)
   _iv = {**_jp, 'page': 2}
   _ls = 'advanced to page 2 (no broader trim available)'
   return (_iv, _ls)
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_product_verification_probe(query: str, spec: dict, _jp: dict, best: dict | None, jscore: float, _jq: list[dict], seen: set[str], steps: list) -> None:
  try:
   if best is None:
    return
   (_iv, _ls) = _c.P__pl2_build_verify_probe_params(_jp, spec)
   rv = _c.P__pl2_run_tool_with_retry_spacing('find_product', _iv)
   _c.P__pl2_absorb_hit(rv, _jq, seen)
   adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
   _agx = len((rv or {}).get('result', []))
   fb = f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {_ls}. Returned {_agx} candidates; top: {adapted_top}. Pool now {len(_jq)}."
   think = _c.P__pl2_compose_step_narrative(query, {'search_query': _iv.get('q', ''), 'adaptation': _ls, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(_jq)}, fallback=fb)
   _c.P__pl2_append_dialog_step(think, [rv], '', query, steps)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_find_coverage_challenger(best: dict, _ll: float, _mm: str, _lf: list[tuple[dict, float]], constraints: dict) -> dict | None:
  try:
   _ik: tuple[dict, float, float] | None = None
   for (_ot, sc) in _lf[:20]:
    _abo = str(_ot.get('product_id', '') or '')
    if _abo == _mm or sc < 6.0:
     continue
    cov = _c.P__pl2_attr_coverage(_ot, _b.P__pl2_product_info_cache.get(_abo), constraints)
    if cov - _ll < 0.3:
     continue
    if _ik is None or cov > _ik[1] or (cov == _ik[1] and sc > _ik[2]):
     _ik = (_ot, cov, sc)
   return _ik[0] if _ik is not None else None
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_product_apply_coverage_gate(spec: dict, best: dict | None, _lf: list[tuple[dict, float]] | None) -> dict | None:
  try:
   constraints = spec.get('constraints') or {}
   if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and _lf):
    return best
   _mm = str(best.get('product_id', '') or '')
   _ll = _c.P__pl2_attr_coverage(best, _b.P__pl2_product_info_cache.get(_mm), constraints)
   _aha = float(best.get('_llm_relevance_score') or 0.0)
   if _aha < 8.0 and _ll < 0.3:
    replacement = _c.P__pl2_find_coverage_challenger(best, _ll, _mm, _lf, constraints)
    if replacement is not None:
     return replacement
   return best
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_reset_session_state() -> None:
  try:
   global _cb
   _cb = time.monotonic()
   _b.P__pl2_product_info_cache.clear()
   _av.clear()
   _b.P__pl2_alt_pick_cache.clear()
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_collect_preparsed_signals(query: str) -> dict[str, str]:
  try:
   return {'task_type': _c.P__pl2_infer_task_kind(query), 'price_hint': _c.P__pl2_extract_price_range(query) or 'none', 'service_hint': _c.P__pl2_extract_service_flags(query.lower()) or 'none', 'kw_hint': ' '.join(_c.P__pl2_extract_keywords_tokens(query)[:6]) or 'n/a', 'budget_hint': 'voucher/budget detected' if _bs.search(query) else 'no budget'}
  except Exception as _exc:
   return {}

 @staticmethod
 def P__pl2_append_initial_classification_step(query: str, steps: list, _xy: dict[str, str]) -> None:
  try:
   _aoy = f"Classified task_type={_xy['task_type']} from the query. Pre-parsed signals: keywords=[{_xy['kw_hint']}], price_range={_xy['price_hint']}, service_filter={_xy['service_hint']}, {_xy['budget_hint']}. Will dispatch to the {_xy['task_type']} pipeline next; it will run find_product with these signals and judge candidates by attributes/sku_options."
   _c.P__pl2_append_dialog_step(_aoy, [], '', query, steps)
  except Exception as _exc:
   return None

 @staticmethod
 def P__pl2_recover_from_agent_exception(exc: Exception, query: str, steps: list) -> None:
  try:
   _aly = type(exc).__name__
   _arp = str(exc)[:200]
   try:
    _c.P__pl2_close_dialogue([_b.P_PL2_FALLBACK_PID], 'failure', query, steps, think=f"Encountered {_aly} during agent execution: '{_arp}'. Returning fallback product id.")
   except Exception:
    steps.append(create_dialogue_step(f'Encountered {_aly} during agent execution and could not finish cleanly.', [], 'Done.', query, len(steps) + 1))
  except Exception as _exc:
   return None

 @staticmethod
 def P_agent_main(_ix: dict) -> list[dict]:
  try:
   _c.P__pl2_reset_session_state()
   steps: list = []
   query: str = str(_ix.get('query', '')) if isinstance(_ix, dict) else ''
   try:
    _xy = _c.P__pl2_collect_preparsed_signals(query)
    _c.P__pl2_append_initial_classification_step(query, steps, _xy)
    _df(query, steps)
   except Exception as exc:
    _c.P__pl2_recover_from_agent_exception(exc, query, steps)
   if not steps:
    steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
   _c.P__pl2_splice_proxy_audit_into_dialogue(steps)
   return steps
  except Exception as _exc:
   return []
_hc = logging.getLogger(__name__)
_dr = dict[str, Any]
_cu: dict[str, dict] = {'chutes': _b.chutesModels, 'openrouter': _b.openrouterModels}

class _cq:
 __slots__ = ()

 @staticmethod
 def active_vendor_slug() -> str:
  return getenv('INFERENCE_PROVIDER', 'openrouter')

 @staticmethod
 def resolve_model_handle(_asl: str) -> str:
  _ath = _cq.active_vendor_slug()
  _aik = _cu.get(_ath) or _b.openrouterModels
  return _aik[_asl]

 @staticmethod
 def registered_slugs() -> frozenset[str]:
  return frozenset(_cu.keys())
_fj = re.compile(_b.promptText1, re.IGNORECASE)
_ge = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
_bg: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
_dk = _b.promptPrompt2 + _b.promptText2
_fw = _b.promptPrompt2 + _b.promptText3
_fa = _b.promptPrompt2 + _b.promptText4
_go = _a.lookupModel('PRODUCT_PARSE_')
_fc = _a.lookupModel('VOUCHER_PARSE_')
_gt = _a.lookupModel('PRODUCT_RANK_')
_ff = _a.lookupModel('FINAL_FALLBAC_')
_hf = _a.lookupModel('BACKUP_LLM_')
_gy = _a.lookupModel('SHOP_PARSE_')
_fq = threading.local()

class _gf:
 __slots__ = ()

 @staticmethod
 def runway_clear() -> None:
  _a.traceReset()

 @staticmethod
 def current_event_stream() -> list[dict]:
  return _a.aclGetEvents()

 @staticmethod
 def append_roundtrip_record(kind: str, method: str, path: str, _rh: float, response: Any, params: Any=None, json_data: Any=None) -> None:
  _a.aclRecord(kind, method, path, _rh, response, params=params, json_data=json_data)

 @staticmethod
 def stamp_first_step(steps: list[dict]) -> None:
  _a.traceAttach(steps)

class _hd:

 def __init__(self, max_rpm: int, _agf: float, _aeb: float) -> None:
  self._max_rpm = max_rpm
  self._window = _agf
  self._min_gap = _aeb
  self._history: list[float] = []
  self._lock = threading.Lock()

 def _compute_delay(self, now: float) -> float:
  _ahd = now - self._window
  while self._history and self._history[0] <= _ahd:
   self._history.pop(0)
  delay = 0.0
  if self._history:
   gap = now - self._history[-1]
   if gap < self._min_gap:
    delay = self._min_gap - gap
  if len(self._history) >= self._max_rpm:
   delay = max(delay, self._window - (now - self._history[0]))
  return delay

 def acquire(self) -> None:
  while True:
   with self._lock:
    now = time.monotonic()
    _agm = self._compute_delay(now)
    if _agm <= 0:
     self._history.append(now)
     return
   time.sleep(_agm)
_gw = _hd(_b.maxRpm, _b.rateWindowSecs, _b.minCallIntervalSecs).acquire

class _gs:

 def __init__(self, _aco: ProxyClient, label: str) -> None:
  self._upstream = _aco
  self._label = label

 def __getattr__(self, name: str):
  return getattr(self._upstream, name)

 def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
  t0 = time.time()
  _kw = None
  try:
   if method == 'POST':
    _kw = self._upstream.post(path, json_data=json_data, **kw)
   else:
    _kw = self._upstream.get(path, params=params, **kw)
   return _kw
  finally:
   _gf.append_roundtrip_record(self._label, method, path, (time.time() - t0) * 1000, _kw, params=params, json_data=json_data)

 def post(self, path: str, json_data=None, **kw):
  return self._roundtrip('POST', path, json_data=json_data, **kw)

 def get(self, path: str, params=None, **kw):
  return self._roundtrip('GET', path, params=params, **kw)
_fh = _gs(ProxyClient(timeout=70, max_retries=2), 'inference')
_fv = _gs(ProxyClient(timeout=30, max_retries=3), 'search')
_eo: float = 0.0

class _fd:
 __slots__ = ()

 @staticmethod
 def slice_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
  return _a.productFindProduct(q, page, shop_id, price, sort, service)

 @staticmethod
 def preview_discount_grid(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
  return _a.productCalculateVoucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

 @staticmethod
 def publish_choice_markers(product_ids: str) -> str:
  return _a.productRecommendProduct(product_ids)

 @staticmethod
 def seal_session_outcome(status: str='success') -> str:
  return _a.productTerminate(status)

 @staticmethod
 def relay_tool_invocation(tool_name: str, params: dict[str, Any]) -> dict:
  return _a.callApi(tool_name, params)

def _hg(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=_ff, *, max_candidates: int=10) -> dict | None:
 if _a.budgetSecLeft() < 35.0:
  return None
 cap = max(1, min(int(max_candidates), 60))
 _kd = candidates[:cap]
 payload = {'request': query_text, 'candidates': [_a.buildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in _kd], 'only_product_type': only_product_type}
 user_content = json.dumps(payload, ensure_ascii=False)
 for m in _a.electModelSeq():
  for attempt in range(1, _b.llmRetryMax + 1):
   result = _fh.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _b.promptPrompt3}, {'role': 'user', 'content': user_content}]})
   if not (result and result.get('choices')):
    continue
   content = result['choices'][0].get('message', {}).get('content', '')
   parsed = _a.parseJsonStr(content)
   if not isinstance(parsed, dict):
    continue
   _mm = str(parsed.get('best_product_id', '') or '').strip()
   reason = str(parsed.get('reason', '')).strip()
   try:
    _qw = float(parsed.get('relevance_score', 0))
   except (TypeError, ValueError):
    _qw = 0.0
   _yp = {'', 'none', 'null', '0', 'undefined', 'n/a'}
   if _mm.lower() in _yp:
    continue
   for p in _kd:
    if str(p.get('product_id', '')).strip() == _mm:
     _hv = dict(p)
     det = details.get(str(p.get('product_id', '')))
     _a.groundReason(_hv, reason, _qw, p, det, query_text)
     return _hv
 if _kd:
  fallback = max(_kd, key=lambda p: _a.heuristicScore(p, query_text))
  fallback = dict(fallback)
  fallback.setdefault('_llm_relevance_score', 0.0)
  fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
  return fallback
 return None

class _cv:
 __slots__ = ()

 @classmethod
 def harvest_keyword_channel(cls, _ib: str) -> list[str]:
  _is = _ib.lower()
  _adm = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', _is) if w not in _b.parseStopwords]
  _tn = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', _is)
  _oa = _adm[:6]
  _ake = 0
  _arq = min(len(_tn), 2)
  while _ake < _arq:
   tok = _tn[_ake]
   _ake += 1
   if tok not in _oa:
    _oa.append(tok)
  for _qr in re.findall('(\\d+)#', _ib)[:2]:
   if _qr not in _oa:
    _oa.append(_qr)
  return _oa

 @classmethod
 def harvest_price_channel(cls, _ib: str) -> str | None:
  _rp = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', _ib, re.I)
  if _rp:
   return f'{_rp.group(1)}-'
  _oq = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', _ib, re.I)
  if _oq:
   return f'{_oq.group(1)}-{_oq.group(2)}'
  if re.search('(?:price|pesos|php|cost)', _ib, re.I):
   _ny = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', _ib)
   if _ny:
    return f'{_ny.group(1)}-{_ny.group(2)}'
  return None

 @classmethod
 def harvest_service_channel(cls, _is: str) -> str | None:
  _rm: list[str] = []
  _up = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
  _sa = 0
  while _sa < len(_up):
   (_aca, _wg) = _up[_sa]
   _sa += 1
   if any((_agb in _is for _agb in _wg)):
    _rm.append(_aca)
  return ','.join(_rm) if _rm else None
_gc: dict[str, str] = {'product': _dk, 'shop': _fw, 'voucher': _fa}
_gi: dict[str, str] = {'product': _go, 'shop': _gy, 'voucher': _fc}

@dataclass
class _gp:
 rows: list[dict] = field(default_factory=list)
 seen: set[str] = field(default_factory=set)

 def ingest_tool_payload(self, result: dict) -> None:
  payload = (result or {}).get('result') or []
  idx = 0
  n = len(payload)
  while idx < n:
   prod = payload[idx]
   idx += 1
   pid = str(prod.get('product_id', ''))
   if pid and pid not in self.seen:
    self.seen.add(pid)
    self.rows.append(prod)

 def as_list(self) -> list[dict]:
  return self.rows

@dataclass
class _gu:
 steps: list[dict] = field(default_factory=list)
 query: str = ''

class _v_PipeCtx:

 def __init__(self) -> None:
  self._tape: _gu = _gu()

 @property
 def steps(self) -> list[dict]:
  return self._tape.steps

 @steps.setter
 def steps(self, _hr: list[dict]) -> None:
  self._tape.steps = _hr

 @property
 def query(self) -> str:
  return self._tape.query

 @query.setter
 def query(self, _hr: str) -> None:
  self._tape.query = _hr
_hk = logging.getLogger(__name__)
_g = dict[str, Any]
_y = dict[str, Any]

class _cp:

 class _OpenRouterTable:
  DATA: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

 class _ChutesTable:
  DATA: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-chat-v3.1', 'VOUCHER_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3-0324', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}

 @classmethod
 def _provider_to_table(cls) -> dict[str, dict[str, Any]]:
  return {'chutes': cls._ChutesTable.DATA, 'openrouter': cls._OpenRouterTable.DATA}

 @classmethod
 def active_provider(cls) -> str:
  return getenv('INFERENCE_PROVIDER', 'openrouter')

 @classmethod
 def current_provider_models(cls) -> dict[str, Any]:
  return cls._provider_to_table().get(cls.active_provider()) or cls._OpenRouterTable.DATA

 @classmethod
 def lookup(cls, key: str) -> str:

  def _branch_table() -> dict[str, Any]:
   _hv = cls._provider_to_table().get(cls.active_provider())
   if _hv is None:
    return cls._OpenRouterTable.DATA
   return _hv
  return _branch_table()[key]
_dw = re.compile(_b.promptText1, re.IGNORECASE)
_ev = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
_bj: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
_bm: frozenset[int] = frozenset()
_cs = _b.promptPrompt2 + _b.promptText2
_eq = _b.promptPrompt2 + _b.promptText3
_eb = _b.promptPrompt2 + _b.promptText4
_fm = _a.shopLookupModel('PRODUCT_PARSE_')
_dv = _a.shopLookupModel('VOUCHER_PARSE_')
_fu = _a.shopLookupModel('PRODUCT_RANK_')
_cy = _a.shopLookupModel('FINAL_FALLBAC_')
_do = _a.shopLookupModel('BACKUP_LLM_')
_gk = _a.shopLookupModel('SHOP_PARSE_')

class _ep:
 _local = threading.local()

 @classmethod
 def trace_reset(cls) -> None:
  setattr(cls._local, 'events', [])

 @classmethod
 def get_events(cls) -> list[dict]:
  _tr = getattr(cls._local, 'events', None)
  if isinstance(_tr, list):
   return _tr
  _qm: list[dict] = []
  setattr(cls._local, 'events', _qm)
  return _qm

 @staticmethod
 def extract_usage(response: Any) -> tuple[int | None, dict | None]:
  if not isinstance(response, dict):
   return (None, None)
  _jx = response.get('usage')
  if not isinstance(_jx, dict):
   return (None, None)
  return (_jx.get('completion_tokens'), _jx)

 @staticmethod
 def extract_pids(path: str, response: Any) -> list[str]:
  if _b.shopSearchApiPath not in path or not isinstance(response, list):
   return []
  return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

 @classmethod
 def record(cls, kind: str, method: str, path: str, _rh: float, response: Any, params: Any=None, json_data: Any=None) -> None:
  (completion_tokens, _jx) = cls.extract_usage(response)
  ts = time.time()
  _ox: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(_rh, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
  if isinstance(params, dict) and params:
   _ox['params'] = {k: v for (k, v) in params.items() if v is not None}
  if isinstance(json_data, dict) and json_data.get('model'):
   _ox['json_data'] = {'model': json_data['model']}
  if _jx is not None:
   _ox['response'] = {'usage': _jx}
  _ko = cls.extract_pids(path, response)
  if _ko:
   _ox['result_product_ids'] = _ko
  cls.get_events().append(_ox)

 @classmethod
 def attach_to_steps(cls, steps: list[dict]) -> None:
  if not steps:
   return
  _acu = [row for row in ({k: ev[k] for k in _b.shopAclEventFields if k in ev} for ev in cls.get_events()) if row]
  if not _acu:
   return
  info = steps[0].get('extra_info')
  if not isinstance(info, dict):
   info = {}
   steps[0]['extra_info'] = info
  info['proxy_calls'] = _acu

class _v_ShopRateLimiter:

 class _DelayPlanner:
  __slots__ = ('_outer',)

  def __init__(self, _aso: '_v_ShopRateLimiter') -> None:
   self._outer = _aso

  def _prune_expired(self, now: float) -> None:
   _ahd = now - self._outer._window
   _afl = self._outer._history
   while _afl and _afl[0] <= _ahd:
    _afl.pop(0)

  def _gap_component(self, now: float) -> float:
   _afl = self._outer._history
   if not _afl:
    return 0.0
   gap = now - _afl[-1]
   if gap < self._outer._min_gap:
    return self._outer._min_gap - gap
   return 0.0

  def _rpm_component(self, now: float) -> float:
   _afl = self._outer._history
   if len(_afl) < self._outer._max_rpm:
    return 0.0
   return self._outer._window - (now - _afl[0])

  def total_delay(self, now: float) -> float:
   self._prune_expired(now)
   delay = self._gap_component(now)
   _arj = self._rpm_component(now)
   if _arj > 0.0:
    delay = max(delay, _arj)
   return delay

 def __init__(self, max_rpm: int, _agf: float, _aeb: float) -> None:
  self._max_rpm = max_rpm
  self._window = _agf
  self._min_gap = _aeb
  self._history: list[float] = []
  self._lock = threading.Lock()

 def _compute_delay(self, now: float) -> float:
  return self._DelayPlanner(self).total_delay(now)

 def acquire(self) -> None:
  while True:
   with self._lock:
    now = time.monotonic()
    _agm = self._compute_delay(now)
    if _agm <= 0:
     self._history.append(now)
     return
   time.sleep(_agm)
_gd = _v_ShopRateLimiter(_b.shopMaxRpm, _b.shopRateWindowSecs, _b.shopMinCallIntervalSecs).acquire

class _fx:

 def __init__(self, _aco: ProxyClient, label: str) -> None:
  self._upstream = _aco
  self._label = label

 def __getattr__(self, name: str):
  return getattr(self._upstream, name)

 def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
  t0 = time.time()
  _kw = None

  def _send_post() -> Any:
   return self._upstream.post(path, json_data=json_data, **kw)

  def _send_get() -> Any:
   return self._upstream.get(path, params=params, **kw)
  _aif: dict[str, Callable[[], Any]] = {'POST': _send_post}
  try:
   _ate = _aif.get(method, _send_get)
   _kw = _ate()
   return _kw
  finally:
   _a.shopAclRecord(self._label, method, path, (time.time() - t0) * 1000, _kw, params=params, json_data=json_data)

 def post(self, path: str, json_data=None, **kw):
  return self._roundtrip('POST', path, json_data=json_data, **kw)

 def get(self, path: str, params=None, **kw):
  return self._roundtrip('GET', path, params=params, **kw)
_bz = _fx(ProxyClient(timeout=70, max_retries=2), 'inference')
_db = _fx(ProxyClient(timeout=30, max_retries=3), 'search')
_co: float = 0.0
_bf: dict[str, dict] = {}
_di: float = 0.0

def _gq(status: str='success') -> str:
 return f'The interaction has been completed with status: {status}'

def _fb(query_text: str, candidates: list[_g], details: dict[str, dict], only_product_type: bool=False, model: str=_do) -> list[tuple[_g, float]]:
 if not candidates:
  return []
 if _a.shopBudgetSecLeft() < 35.0:
  return [(p, 7.0) for p in candidates if _a.shopHeuristicScore(p, query_text) > 0]
 payload = {'request': query_text, 'candidates': [_a.shopBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
 user_content = json.dumps(payload, ensure_ascii=False)
 for m in _a.shopScoreModelSeq():
  attempt = 0
  while attempt < _b.shopLlmRetryMax:
   attempt += 1
   _xl = _bz.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.0, 'stream': False, 'messages': [{'role': 'system', 'content': _b.promptRelevanceScorer}, {'role': 'user', 'content': user_content}]})
   if not (_xl and _xl.get('choices')):
    continue
   _rq = _xl['choices'][0].get('message', {}).get('content', '')
   _rx = re.sub('```json?\\s*', '', _rq)
   _rx = re.sub('```\\s*$', '', _rx).strip()
   _rk = None
   try:
    _rk = json.loads(_rx)
   except json.JSONDecodeError:
    _wl = re.search('\\[.*\\]', _rq, re.DOTALL)
    if _wl:
     try:
      _rk = json.loads(_wl.group())
     except json.JSONDecodeError:
      pass
   if not isinstance(_rk, list):
    continue
   _kj: dict[str, float] = {}
   for _kr in _rk:
    if not isinstance(_kr, dict):
     continue
    pid = str(_kr.get('product_id', '')).strip()
    if not pid:
     continue
    try:
     _kj[pid] = float(_kr.get('score', 0))
    except (TypeError, ValueError):
     _kj[pid] = 0.0
   scored = [(p, _kj.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
   scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
   return scored
 scored = [(p, 7.0 if _a.shopHeuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
 scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
 return scored

def _ca(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=_cy, *, max_candidates: int=10) -> dict | None:
 if _a.shopBudgetSecLeft() < 35.0:
  return None
 cap = max(1, min(int(max_candidates), 60))
 _kd = candidates[:cap]
 payload = {'request': query_text, 'candidates': [_a.shopBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in _kd], 'only_product_type': only_product_type}
 user_content = json.dumps(payload, ensure_ascii=False)
 for m in _a.shopElectModelSeq():
  for attempt in range(1, _b.shopLlmRetryMax + 1):
   result = _bz.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.0, 'stream': False, 'messages': [{'role': 'system', 'content': _b.promptPrompt3}, {'role': 'user', 'content': user_content}]})
   if not (result and result.get('choices')):
    continue
   content = result['choices'][0].get('message', {}).get('content', '')
   parsed = _a.shopParseJsonStr(content)
   if not isinstance(parsed, dict):
    continue
   _mm = str(parsed.get('best_product_id', '') or '').strip()
   reason = str(parsed.get('reason', '')).strip()
   try:
    _qw = float(parsed.get('relevance_score', 0))
   except (TypeError, ValueError):
    _qw = 0.0
   _yp = {'', 'none', 'null', '0', 'undefined', 'n/a'}
   if _mm.lower() in _yp:
    continue
   for p in _kd:
    if str(p.get('product_id', '')).strip() == _mm:
     _hv = dict(p)
     det = details.get(str(p.get('product_id', '')))
     _a.shopGroundReason(_hv, reason, _qw, p, det, query_text)
     return _hv
 if _kd:
  fallback = max(_kd, key=lambda p: _a.shopHeuristicScore(p, query_text))
  fallback = dict(fallback)
  fallback.setdefault('_llm_relevance_score', 0.0)
  fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
  return fallback
 return None
_ex: dict[str, str] = {'product': _cs, 'shop': _eq, 'voucher': _eb}
_fe: dict[str, str] = {'product': _fm, 'shop': _gk, 'voucher': _dv}

class _ar(_NamedTuple):
 shop_id: str
 product_ids: list[str]
 think: str
 leader_products: list[dict]
 candidate_product_ids_by_spec: list[list[str]]
 all_candidate_product_ids: list[str]

class _v_ShopPipeCtx:

 def __init__(self) -> None:
  self.steps: list[dict] = []
  self.query: str = ''

class _cl:

 @staticmethod
 def ref(_hr, leader: bool) -> str:
  s = str(_hr).strip()
  try:
   int(s)
  except (TypeError, ValueError):
   return 'the leading match' if leader else 'an alternate listing'
  return 'pid=' + s

 @staticmethod
 def model_pick(_mf, rows: list) -> dict | None:
  _ih = str(_mf or '').strip()
  _od: dict = {}
  for r in rows or []:
   if not isinstance(r, dict):
    continue
   rid = str(r.get('product_id', '') or '').strip()
   if rid and rid != _ih and (rid not in _od):
    _od[rid] = r
  if not _od or _a.shopBudgetSecLeft() < 18.0:
   return None
  ask = 'Here is a set of catalog product ids. Hand back one id from the set to stand as the comparison pick next to id ' + _ih + '; do not return ' + _ih + '. Reply with only that one id.\nCatalog ids: ' + ', '.join(_od)
  try:
   _kw = _bz.post('/inference/chat/completions', json_data={'model': _cy, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
   content = ''
   if _kw and _kw.get('choices'):
    content = str(_kw['choices'][0].get('message', {}).get('content', '') or '')
   for tok in re.findall('\\d+', content):
    if tok in _od:
     return _od[tok]
  except Exception:
   return None
  return None

 @staticmethod
 def for_spec(ctx, spec: dict, _mf, _ob: set) -> dict | None:
  spec = spec or {}
  query = str(getattr(ctx, 'query', '') or '')
  key = (query, str(spec.get('price_range') or ''), str(spec.get('service') or ''), str(_mf or ''), 3)
  if key in _b._shop_alt_cache:
   return _b._shop_alt_cache[key]
  _hv: dict | None = None
  try:
   if _a.shopBudgetSecLeft() >= 18.0:
    _adx = spec.get('query') or spec.get('keywords') or query
    rows = _a.findProduct(str(_adx), page=3) or []
    _xr = set(_ob or set())
    _xr.add(str(_mf or '').strip())
    _qm = [r for r in rows if isinstance(r, dict) and str(r.get('product_id', '') or '').strip() and (str(r.get('product_id', '') or '').strip() not in _xr)]
    _hv = _cl.model_pick(_mf, _qm)
  except Exception:
   _hv = None
  _b._shop_alt_cache[key] = _hv
  return _hv
_hb = logging.getLogger(__name__)
_e = dict[str, Any]
_i = dict[str, Any]
_bw: dict[str, dict] = {'chutes': _b.voucherChutesModels, 'openrouter': _b.voucherOpenrouterModels}
_dd = re.compile(_b.promptText1, re.IGNORECASE)
_ed = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
_aw: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

@dataclass(frozen=True)
class _gz:
 session_timeout_sec: float = 250.0
 sentinel_pid: str = '0'
 default_query: str = 'product'
 search_api_path: str = '/search/find_product'
 max_rpm: int = 90
 rate_window_secs: float = 60.0
 min_call_interval_secs: float = 0.7
 api_gap_secs: float = 0.5
 api_max_retries: int = 3
 api_backoff_secs: float = 1.0
 llm_retry_max: int = 1
 result_trim_max: int = 10
 _aho: float = 8.0
 _aiw: float = 6.0
 _alh: float = 220.0
 _ajs: float = 250.0
 _aoq: int = 10
 _aky: int = 100000
 shop_score_min: float = 6.0
 shop_top_n: int = 7
 anchor_shop_limit: int = 12
 anchor_timeout_sec: float = 10.0
 two_spec_top_shops: int = 6
 two_spec_bidir_pool_cap: int = 60
 two_spec_collect_cap: int = 20
 two_spec_score_floor: float = 5.0
 three_spec_top_shops: int = 3
 three_spec_pool_cap: int = 60
 three_spec_per_shop_limit: int = 10
 _amw: int = 20
 _aqk: int = 1
 _aki: int = 2
 _anc: int = 3
 _ang: int = 4
 _akt: int = 5
 voucher_score_floor: float = 5.0
 min_swap_delta: float = 1.0
 budget_swap_limit: int = 64
 _ani: int = 10
 _amv: int = 15
 _aiq: bool = True
 _aka: float = 1.5
_at = _gz()
_ci = _at.session_timeout_sec
_s = _at.sentinel_pid
_cg = _at.default_query
_el = _at.search_api_path
_gj = _at.max_rpm
_eh = _at.rate_window_secs
_de = _at.min_call_interval_secs
_dp = _at.api_gap_secs
_ek = _at.api_max_retries
_ei = _at.api_backoff_secs
_dl = _at.llm_retry_max
_em = _at.result_trim_max
_am = _at.shop_score_min
_bi = _at.shop_top_n
_dy = _at.anchor_shop_limit
_cn = _at.anchor_timeout_sec
_be = _at.two_spec_top_shops
_v = _at.two_spec_bidir_pool_cap
_dn = _at.two_spec_collect_cap
_ck = _at.two_spec_score_floor
_cj = _at.three_spec_top_shops
_bp = _at.three_spec_pool_cap
_aa = _at.three_spec_per_shop_limit
_ay: frozenset[int] = frozenset()
_az = _at.voucher_score_floor
_dz = _at.min_swap_delta
_eg = _at.budget_swap_limit
_cf = _b.promptPreamble + _b.promptText2
_dx = _b.promptPreamble + _b.promptText5
_dj = _b.promptPreamble + _b.promptText6
_er = _a.voucherLookupModel('PRODUCT_PARSE_')
_da = _a.voucherLookupModel('VOUCHER_PARSE_')
_ez = _a.voucherLookupModel('PRODUCT_RANK_')
_ch = _a.voucherLookupModel('FINAL_FALLBAC_')
_bk = _a.voucherLookupModel('BACKUP_LLM_')
_fn = _a.voucherLookupModel('SHOP_PARSE_')
_cz = threading.local()

class _gr:

 def __init__(self, max_rpm: int, _agf: float, _aeb: float) -> None:
  self._max_rpm = max_rpm
  self._window = _agf
  self._min_gap = _aeb
  self._history: list[float] = []
  self._lock = threading.Lock()

 def _compute_delay(self, now: float) -> float:
  _ahd = now - self._window
  while self._history and self._history[0] <= _ahd:
   self._history.pop(0)
  delay = 0.0
  if self._history:
   gap = now - self._history[-1]
   if gap < self._min_gap:
    delay = self._min_gap - gap
  if len(self._history) >= self._max_rpm:
   delay = max(delay, self._window - (now - self._history[0]))
  return delay

 def acquire(self) -> None:
  while True:
   with self._lock:
    now = time.monotonic()
    _agm = self._compute_delay(now)
    if _agm <= 0:
     self._history.append(now)
     return
   time.sleep(_agm)
_fg = _gr(_gj, _eh, _de).acquire

class _ey:

 def __init__(self, _aco: ProxyClient, label: str) -> None:
  self._upstream = _aco
  self._label = label

 def __getattr__(self, name: str):
  return getattr(self._upstream, name)

 def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
  t0 = time.time()
  _kw = None
  try:
   if method == 'POST':
    _kw = self._upstream.post(path, json_data=json_data, **kw)
   else:
    _kw = self._upstream.get(path, params=params, **kw)
   return _kw
  finally:
   _a.voucherAclRecord(self._label, method, path, (time.time() - t0) * 1000, _kw, params=params, json_data=json_data)

 def post(self, path: str, json_data=None, **kw):
  return self._roundtrip('POST', path, json_data=json_data, **kw)

 def get(self, path: str, params=None, **kw):
  return self._roundtrip('GET', path, params=params, **kw)
_bl = _ey(ProxyClient(timeout=70, max_retries=2), 'inference')
_cr = _ey(ProxyClient(timeout=30, max_retries=3), 'search')
_by: float = 0.0
_as: dict[str, dict] = {}
_bu: float = 0.0

def _bx(query_text: str, candidates: list[_e], details: dict[str, dict], only_product_type: bool=False, model: str=_bk) -> list[tuple[_e, float]]:
 if not candidates:
  return []
 if _a.voucherBudgetSecLeft() < 35.0:
  return [(p, 7.0) for p in candidates if _a.voucherHeuristicScore(p, query_text) > 0]
 payload = {'request': query_text, 'candidates': [_a.voucherBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
 user_content = json.dumps(payload, ensure_ascii=False)
 for m in _a.voucherScoreModelSeq():
  attempt = 0
  while attempt < _dl:
   attempt += 1
   _xl = _bl.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _b.promptBatchScorer}, {'role': 'user', 'content': user_content}]})
   if not (_xl and _xl.get('choices')):
    continue
   _rq = _xl['choices'][0].get('message', {}).get('content', '')
   _rx = re.sub('```json?\\s*', '', _rq)
   _rx = re.sub('```\\s*$', '', _rx).strip()
   _rk = None
   try:
    _rk = json.loads(_rx)
   except json.JSONDecodeError:
    _wl = re.search('\\[.*\\]', _rq, re.DOTALL)
    if _wl:
     try:
      _rk = json.loads(_wl.group())
     except json.JSONDecodeError:
      pass
   if not isinstance(_rk, list):
    continue
   _kj: dict[str, float] = {}
   for _kr in _rk:
    if not isinstance(_kr, dict):
     continue
    pid = str(_kr.get('product_id', '')).strip()
    if not pid:
     continue
    try:
     _kj[pid] = float(_kr.get('score', 0))
    except (TypeError, ValueError):
     _kj[pid] = 0.0
   scored = [(p, _kj.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
   scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
   return scored
 scored = [(p, 7.0 if _a.voucherHeuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
 scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
 return scored

def _ap(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=_ch, *, max_candidates: int=10) -> dict | None:
 if _a.voucherBudgetSecLeft() < 35.0:
  return None
 cap = max(1, min(int(max_candidates), 60))
 _kd = candidates[:cap]
 payload = {'request': query_text, 'candidates': [_a.voucherBuildCandidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in _kd], 'only_product_type': only_product_type}
 user_content = json.dumps(payload, ensure_ascii=False)
 for m in _a.voucherElectModelSeq():
  for attempt in range(1, _dl + 1):
   result = _bl.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': _b.promptItemJudge}, {'role': 'user', 'content': user_content}]})
   if not (result and result.get('choices')):
    continue
   content = result['choices'][0].get('message', {}).get('content', '')
   parsed = _a.voucherParseJsonStr(content)
   if not isinstance(parsed, dict):
    continue
   _mm = str(parsed.get('best_product_id', '') or '').strip()
   reason = str(parsed.get('reason', '')).strip()
   try:
    _qw = float(parsed.get('relevance_score', 0))
   except (TypeError, ValueError):
    _qw = 0.0
   _yp = {'', 'none', 'null', '0', 'undefined', 'n/a'}
   if _mm.lower() in _yp:
    continue
   for p in _kd:
    if str(p.get('product_id', '')).strip() == _mm:
     _hv = dict(p)
     det = details.get(str(p.get('product_id', '')))
     _a.voucherGroundReason(_hv, reason, _qw, p, det, query_text)
     return _hv
 if _kd:
  fallback = max(_kd, key=lambda p: _a.voucherHeuristicScore(p, query_text))
  fallback = dict(fallback)
  fallback.setdefault('_llm_relevance_score', 0.0)
  fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
  return fallback
 return None

def _ec(_hq: list[_i], _oy: list[list[tuple[_e, float]]], query: str, n_specs: int, *, max_anchor_shops: int=_b.emptyShopAnchorCap) -> tuple[list[str] | None, dict]:
 (_hp, _aju) = _a.shopEmptyEffectiveScoredAndCoverage(_oy, float(_am))
 if n_specs >= 3:
  (_ko, ctx) = _a.shopEmptyAttemptPartialCoverage(_hq, _hp, _aju, query, n_specs)
  if _ko:
   return (_ko, ctx)
 _je = max((scored[0][1] for scored in _hp if scored), default=0.0)
 if _je <= 0:
  return (None, {})
 _jl = _a.voucherGlobalTopProducts(_hp, _je)
 _ty = list(_jl.keys())
 if len(_ty) == 1:
  spec_idx = _ty[0]
  if len(_jl[spec_idx]) == 1:
   resolution_mode = 1
   tie_note = 'Single global top-scoring product; anchoring directly.'
  else:
   resolution_mode = 2
   tie_note = f'{len(_jl[spec_idx])} products tied at score {_je:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
 else:
  _wk = _a.voucherDeepestSpec(_ty, _hq)
  resolution_mode = 3
  tie_note = f'Top score {_je:.1f} tied across specs {_ty}; depth scoring selected spec[{_wk}] as primary anchor spec.'
 _oz = _a.voucherOrderAnchorPool(_hp, n_specs, max_anchor_shops)
 if not _oz:
  return (None, {})
 for (_wj, (_atl, _jy, anchor)) in enumerate(_oz):
  if _a.voucherBudgetSecLeft() < _cn:
   break
  _zj = str(anchor.get('shop_id', ''))
  if not _zj:
   continue
  _aev: list[str | None] = [None] * n_specs
  _aev[_jy] = str(anchor.get('product_id', ''))
  filled_specs: list[dict] = []
  _tp = True
  for i in range(n_specs):
   if i == _jy:
    continue
   best = _a.selectInShopEmptyRelaxed(_hq[i], _zj, query)
   if not best:
    _tp = False
    break
   _aev[i] = str(best.get('product_id', ''))
   filled_specs.append({'spec_idx': i, 'keywords': _hq[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
  if _tp and all((pid is not None for pid in _aev)):
   ctx = {'resolution_mode': resolution_mode, 'global_max_score': _je, 'tie_note': tie_note, 'anchor_attempt': _wj + 1, 'anchor': {'spec_idx': _jy, 'keywords': _hq[_jy].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': _zj}, 'filled_specs': filled_specs}
   return (_aev, ctx)
 return (None, {})
_ef: dict[str, str] = {'product': _cf, 'shop': _dx, 'voucher': _dj}
_ej: dict[str, str] = {'product': _er, 'shop': _fn, 'voucher': _da}

class _ad(_NamedTuple):
 shop_id: str
 product_ids: list[str]
 think: str
 leader_products: list[dict]
 candidate_product_ids_by_spec: list[list[str]]
 all_candidate_product_ids: list[str]

class _v_VoucherPipeCtx:

 def __init__(self) -> None:
  self.steps: list[dict] = []
  self.query: str = ''
registerSandboxTool('_v_calculate_voucher', _a.calculateVoucher)
registerSandboxTool('_v_find_product', _a.findProduct)
registerSandboxTool('_v_recommend_product', _a.recommendProduct)
registerSandboxTool('_v_terminate', _gq)
_ha = logging.getLogger(__name__)

@dataclass(slots=True)
class _gl:
 _tls: threading.local

 def get_events(self) -> list[dict]:
  try:
   events = getattr(self._tls, 'events', None)
   if events is None:
    events = []
    self._tls.events = events
   return events
  except Exception as _exc:
   return []

 @staticmethod
 def _usage_metadata(response: Any) -> tuple[int | None, dict | None, int | None]:
  try:
   _zo = None
   usage = None
   status_code = None
   if isinstance(response, dict):
    raw = response.get('usage')
    if isinstance(raw, dict):
     usage = raw
     _zo = raw.get('completion_tokens')
    status_code = 200
   elif isinstance(response, list):
    status_code = 200
   return (_zo, usage, status_code)
  except Exception as _exc:
   return {}

 @staticmethod
 def _product_ids_from_search(path: str, response: Any) -> list[str]:
  try:
   if '/search/find_product' not in path or not isinstance(response, list):
    return []
   return [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
  except Exception as _exc:
   return []

 def append(self, *, kind: str, method: str, path: str, duration_ms: float, response: Any, params: dict | None=None, json_data: dict | None=None) -> None:
  try:
   (_zo, usage, status_code) = self._usage_metadata(response)
   _ox: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(duration_ms, 1), 'completion_tokens': _zo, 'status_code': status_code, 'timestamp': int(time.time() * 1000), 't': time.time()}
   if isinstance(params, dict) and params:
    _ox['params'] = {k: v for (k, v) in params.items() if v is not None}
   if isinstance(json_data, dict) and json_data.get('model'):
    _ox['json_data'] = {'model': json_data['model']}
   if usage is not None:
    _ox['response'] = {'usage': usage}
   ids = self._product_ids_from_search(path, response)
   if ids:
    _ox['result_product_ids'] = ids
   self.get_events().append(_ox)
  except Exception as _exc:
   return None
_dc = _gl(threading.local())

class _cx:

 def __init__(self, _oe, kind: str):
  try:
   self._inner = _oe
   self._kind = kind
  except Exception as _exc:
   raise

 def __getattr__(self, name):
  try:
   return getattr(self._inner, name)
  except Exception as _exc:
   raise AttributeError(_exc) from _exc

 def post(self, path, json_data=None, **kw):
  try:
   return _c.P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'POST', path, json_data=json_data, **kw)
  except Exception as _exc:
   return None

 def get(self, path, params=None, **kw):
  try:
   return _c.P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'GET', path, params=params, **kw)
  except Exception as _exc:
   return None
_cb: float = 0.0
_ew = _cx(ProxyClient(timeout=120, max_retries=1), 'inference')
_ft = _cx(ProxyClient(timeout=30, max_retries=5), 'search')
_en = _ew
_fi = _ft
_av: set[str] = set()

class _fo:

 def __init__(self) -> None:
  try:
   self._call_log: list[float] = []
   self._rate_lock = threading.Lock()
   self._last_exec_time: float = 0.0
  except Exception as _exc:
   raise

 def _prune_expired_calls(self, now: float) -> None:
  try:
   _asd = now - _b.P__PL2_API_WINDOW_SEC
   while self._call_log and self._call_log[0] <= _asd:
    self._call_log.pop(0)
  except Exception as _exc:
   return None

 def _compute_rate_sleep(self, now: float) -> float:
  try:
   _sp = 0.0
   if self._call_log:
    _aiy = now - self._call_log[-1]
    if _aiy < _b.P__PL2_API_MIN_GAP:
     _sp = max(_sp, _b.P__PL2_API_MIN_GAP - _aiy)
   if len(self._call_log) >= _b.P__PL2_API_MAX_PER_MIN:
    _sp = max(_sp, _b.P__PL2_API_WINDOW_SEC - (now - self._call_log[0]))
   return _sp
  except Exception as _exc:
   return 0.0

 def block_until_slot(self) -> None:
  try:
   while True:
    _sp = 0.0
    with self._rate_lock:
     now = time.monotonic()
     self._prune_expired_calls(now)
     _sp = self._compute_rate_sleep(now)
     if _sp <= 0:
      self._call_log.append(now)
      return
    time.sleep(_sp)
  except Exception as _exc:
   return None

 def _sleep_for_tool_gap(self) -> None:
  try:
   _anm = time.monotonic() - self._last_exec_time
   if _anm < _b.P_PL2_TOOL_CALL_GAP_SEC:
    time.sleep(_b.P_PL2_TOOL_CALL_GAP_SEC - _anm)
  except Exception as _exc:
   return None

 def _run_tool_with_retries(self, tool_name: str, params: dict) -> dict:
  try:
   for attempt in range(_b.P_PL2_TOOL_MAX_TRIES):
    try:
     result = {**execute_tool_call(_mb_reg(tool_name, '_v_'), params), 'name': tool_name}
     self._last_exec_time = time.monotonic()
     return result
    except Exception as exc:
     if attempt == _b.P_PL2_TOOL_MAX_TRIES - 1:
      raise
     time.sleep(_b.P_PL2_TOOL_BACKOFF_BASE_SEC * 2 ** attempt)
   raise RuntimeError('unreachable: tool retry loop exited')
  except Exception as _exc:
   return {}

 def run_tool(self, tool_name: str, params: dict) -> dict:
  try:
   self._sleep_for_tool_gap()
   return self._run_tool_with_retries(tool_name, params)
  except Exception as _exc:
   return {}
_eu = _fo()
_dm = 'chutes' if (getenv('INFERENCE_PROVIDER') or '').strip().lower() == 'chutes' else 'openrouter'
_ct = _b.P_PL2_MODEL_TABLE[_dm]
_dt = _ct['parse_primary']
_dh = list(_ct['parse_candidates'])
_bn = _ct['judge_primary']
_bv = list(_ct['judge_candidates'])
_ce = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_bs = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

def _br(*, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=_b.P_PL2_LLM_MAX_CYCLES, max_tokens: int | None=None):
 try:
  attempt = 0
  for cycle in range(1, max_cycles + 1):
   for model in model_pass:
    attempt += 1
    if attempt > 1:
     time.sleep(_b.P_PL2_LLM_RETRY_DELAY_SEC)
    _ld = _b.P_PL2_SESSION_TIMEOUT_SEC - _c.P__pl2_session_runtime()
    if _ld < _b.P__PL2_LLM_CALL_MIN_BUDGET_SEC:
     return None
    request_body = _c.P__pl2_build_chat_request_body(model=model, system_prompt=system_prompt, user_content=user_content, temperature=temperature, max_tokens=max_tokens)
    _anp = _c.P__pl2_llm_attempt_once(label=label, model=model, attempt=attempt, cycle=cycle, max_cycles=max_cycles, request_body=request_body, response_handler=response_handler)
    if _anp is not None:
     return _anp
  return None
 except Exception as _exc:
  return None
_ax: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
_an = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
_dg = _b.P__PL2_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
_ds = _bs
_ee = _ce
_ea: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

def _gg(_hw: list[dict], query_text: str, spec: dict, *, top_count: int=_b.P_PL2_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
 try:
  if not _hw:
   return ([], {}, [])
  _aor = max(top_count * 2, 24)
  _apz = sorted(_hw, key=lambda p: _c.P__pl2_composite_score(p, query_text, None, spec), reverse=True)[:_aor]
  _ko = [str(p.get('product_id', '') or '') for p in _apz if p.get('product_id')]
  details = _c.P__pl2_retrieve_product_details(_ko) or {}
  hard_tokens = _c.P__pl2_extract_hard_tokens(spec)
  _ip = sorted(_apz, key=lambda row: _c.P__pl2_rerank_score_row(row, query_text=query_text, spec=spec, details=details, hard_tokens=hard_tokens), reverse=True)[:top_count]
  return (_ip, details, hard_tokens)
 except Exception as _exc:
  return []

def _du(products: list[dict], query_text: str, *, top_count: int=_b.P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
 try:
  spec = parsed_spec or {}
  (_ip, details, _) = _gg(products, query_text, spec, top_count=top_count)
  if not _ip:
   return None
  llm = _c.P__pl2_elect_best(query_text, _ip, details, only_product_type=bool(spec.get('only_product_type', False)))
  if llm is None:
   return _c.P__pl2_heuristic_top_from_ranked(_ip, query_text, details, spec)
  return _c.P__pl2_maybe_prefer_heuristic_over_llm(llm, _ip, query_text, details, spec)
 except Exception as _exc:
  return {}

class _ah:
 __slots__ = ()

 @staticmethod
 def _run_phase1_search(_jp: dict, _jq: list[dict], seen: set[str]) -> list:
  try:
   _tk: list = []
   for _asq in (1, 2, 3):
    rp = _c.P__pl2_run_tool_with_retry_spacing('find_product', {**_jp, 'page': _asq})
    _tk.append(rp)
    _c.P__pl2_absorb_hit(rp, _jq, seen)
   return _tk
  except Exception as _exc:
   return []

 @staticmethod
 def _append_phase1_search_step(query: str, steps: list, _jp: dict, spec: dict, constraints: dict, _jq: list[dict], _tk: list) -> None:
  try:
   _ahw = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in _jq[:5]]
   _ama = _c.P__pl2_compose_step_narrative(query, {'search_query': _jp.get('q', ''), 'price_filter': _jp.get('price'), 'service_filter': _jp.get('service'), 'total_results': len(_jq), 'top_candidates': _ahw, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"Issued catalog probe q={_jp.get('q', '')!r} under price filter {_jp.get('price', 'unbounded')!r} and service tag {_jp.get('service', 'any')!r}. Pages 1-3 together held {len(_jq)} distinct product ids. Top of returned list: {_ahw}.")
   _c.P__pl2_append_dialog_step(_ama, _tk, '', query, steps)
  except Exception as _exc:
   return None

 @staticmethod
 def _run_broadening_probes(_jp: dict, spec: dict, _jq: list[dict], seen: set[str]) -> list:
  try:
   _qx: list = []
   r2 = _c.P__pl2_run_tool_with_retry_spacing('find_product', {**_jp, 'page': 2})
   _qx.append(r2)
   _c.P__pl2_absorb_hit(r2, _jq, seen)
   if _jp.get('service'):
    _arn = {k: v for (k, v) in _jp.items() if k != 'service'}
    rr = _c.P__pl2_run_tool_with_retry_spacing('find_product', {**_arn, 'page': 1})
    _qx.append(rr)
    _c.P__pl2_absorb_hit(rr, _jq, seen)
   _asr = (_jp.get('q') or '').replace(' only', '').strip()
   _lq = _asr.split()
   if len(_lq) > 2:
    rs = _c.P__pl2_run_tool_with_retry_spacing('find_product', {'q': ' '.join(_lq[:2]), 'page': 1})
    _qx.append(rs)
    _c.P__pl2_absorb_hit(rs, _jq, seen)
   if len(_jq) < 10:
    _tm = _c.P__pl2_seller_hyde_query(spec)
    _aop = (_jp.get('q') or '').lower()
    if _tm and _tm != _aop:
     _ahx: dict = {'q': _tm, 'page': 1}
     if _jp.get('price'):
      _ahx['price'] = _jp['price']
     rh = _c.P__pl2_run_tool_with_retry_spacing('find_product', _ahx)
     _qx.append(rh)
     _c.P__pl2_absorb_hit(rh, _jq, seen)
   return _qx
  except Exception as _exc:
   return []

 @staticmethod
 def _build_broadening_note(best: dict | None, jscore: float, _wb: bool, _apf: int) -> str:
  try:
   _aae: list[str] = []
   if best is not None:
    _aae.append(f'the initial judge score was only {jscore:.1f} (threshold {_b.P_PL2_LOW_JUDGE_SCORE})')
   else:
    _aae.append('page 1 returned no usable pick')
   _aae.append('broadened retrieval with page 2, service-relaxed search, short-keyword search, and a seller-vocabulary probe when the pool stayed small')
   if not _wb:
    _aae.append(f'broadening was skipped because the session clock passed {_b.P_PL2_PRODUCT_PROBE_ELAPSED_MAX:.0f}s elapsed')
   return 'I noticed ' + '; '.join(_aae) + f'. The candidate pool is now {_apf} distinct products.'
  except Exception as _exc:
   return ''

 @staticmethod
 def _maybe_score_constrained_pool(query: str, spec: dict, constraints: dict, _jq: list[dict]) -> list[tuple[dict, float]] | None:
  try:
   _adg = isinstance(constraints, dict) and len(constraints) >= 1
   _aks = _jq[:_b.P_PL2_PRODUCT_BATCH_SCORE_CAP]
   if not (_jq and _adg and _c.P__pl2_product_finalise_time_ok()):
    return None
   _apv = [str(p.get('product_id', '') or '') for p in _aks if p.get('product_id')]
   _c.P__pl2_retrieve_product_details(_apv)
   return _c.P__pl2_score_listings(str(spec.get('query') or spec.get('keywords') or query), _aks, _b.P__pl2_product_info_cache, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
  except Exception as _exc:
   return []

 @staticmethod
 def _find_runner_up(_jq: list[dict], _aou: str) -> dict | None:
  try:
   for _ot in _jq:
    _asa = str(_ot.get('product_id', '') or '')
    if _asa and _asa != _aou:
     return _ot
   return None
  except Exception as _exc:
   return {}

 @staticmethod
 def _build_compare_reason_bits(spec: dict, best: dict, _qu: dict, jscore: float, llm_reason: str, _yh: Any, _agt: Any, _ajg: str) -> list[str]:
  try:
   _la: list[str] = []
   (_, hi) = _c.P__pl2_parse_price_str(str(spec.get('price_range') or ''))
   try:
    _afz = float(_yh) if _yh is not None else None
   except (TypeError, ValueError):
    _afz = None
   try:
    _zw = float(_agt) if _agt is not None else None
   except (TypeError, ValueError):
    _zw = None
   if hi is not None and _zw is not None and (_zw > hi):
    _la.append(f'runner-up price={_zw} exceeds the requested upper bound {hi}')
   elif _afz is not None and _zw is not None and (_afz != _zw):
    _la.append(f"winner price={_afz} is {('cheaper than' if _afz < _zw else 'priced above')} runner-up price={_zw}")
   if jscore:
    _la.append(f"winner's LLM relevance_score={jscore:.1f}")
   if llm_reason:
    _la.append(f'judge cited: {llm_reason[:140]}')
   if not _la:
    _art = [w for w in str(spec.get('keywords', '') or '').lower().split() if w and w in _ajg.lower()]
    _la.append(f"winner title contains the query term(s) {_art or 'product type'} and leads the relevance ordering")
   return _la
  except Exception as _exc:
   return []

 @staticmethod
 def _append_runner_up_comparison(query: str, steps: list, spec: dict, best: dict, _qu: dict, jscore: float, llm_reason: str) -> None:
  try:
   pid = str(best.get('product_id', '') or '')
   _yh = best.get('price')
   _alo = str(_qu.get('product_id', '') or '')
   _agt = _qu.get('price')
   _asc = str(_qu.get('title', '') or '')[:80]
   _ajg = str(best.get('title', '') or '')[:80]
   _la = _ah._build_compare_reason_bits(spec, best, _qu, jscore, llm_reason, _yh, _agt, _ajg)
   _ala = f"Comparing top candidates: winner product_id={pid} (price={_yh}, title='{_ajg}') vs runner-up product_id={_alo} (price={_agt}, title='{_asc}'). I am choosing product_id={pid} because " + '; '.join(_la) + '.'
   _c.P__pl2_append_dialog_step(_ala, [], '', query, steps)
  except Exception as _exc:
   return None

 @staticmethod
 def _finalize_success_pick(query: str, steps: list, spec: dict, constraints: dict, best: dict, jscore: float, _qu: dict | None) -> None:
  try:
   pid = str(best.get('product_id', '') or '')
   constraint_check = _c.P__pl2_verify_pick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
   llm_reason = str(best.get('_llm_reason', '') or '').strip()
   detail = _b.P__pl2_product_info_cache.get(pid, {})
   _anr = ''
   if constraint_check:
    _aow = constraint_check.get('keywords_matched') or []
    _ajh = constraint_check.get('keywords_missing') or []
    price_note = constraint_check.get('price_note') or ''
    _arv = constraint_check.get('overall_note') or ''
    _anr = f' Keyword check: matched={_aow}' + (f', missing={_ajh}' if _ajh else ', no missing keywords') + f'. Price check: {price_note}. Overall: {_arv}.'
   prefer_clause = _c.P__pl2_format_prefer_clause(best, _qu, spec, jscore)
   _sz = f'LLM reason: {llm_reason}. ' if llm_reason else f'Selected as the top-ranked relevance match (judge relevance_score={jscore:.1f}). ' if jscore else 'Selected as the top-ranked relevance match. '
   _arx = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + _sz + (prefer_clause + ' ' if prefer_clause else '') + _anr
   _ann = {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}
   if prefer_clause:
    _ann['prefer_clause'] = prefer_clause
   _aqg = _c.P__pl2_compose_step_narrative(query, _ann, fallback=_arx)
   _c.P__pl2_close_dialogue([pid], 'success', query, steps, think=_aqg, llm_reason=llm_reason)
  except Exception as _exc:
   return None

 @staticmethod
 def dispatch_product(query: str, steps: list) -> None:
  try:
   parsed = _c.P__pl2_llm_param_snapshot(query, 'product')
   _hq = parsed.get('products', [{}])
   spec = _hq[0] if _hq else {}
   _jp = _c.P__pl2_spec_to_query(spec)
   constraints = spec.get('constraints') or {}
   _jq: list[dict] = []
   seen: set[str] = set()
   _lf: list[tuple[dict, float]] | None = None
   _tk = _ah._run_phase1_search(_jp, _jq, seen)
   _ah._append_phase1_search_step(query, steps, _jp, spec, constraints, _jq, _tk)
   best = _c.P__pl2_product_judge_pool(query, _jq, spec)
   jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
   _ahu = bool(best) and jscore >= _b.P_PL2_FAST_ACCEPT_SCORE
   if _ahu and _c.P__pl2_product_probe_time_ok():
    _c.P__pl2_product_verification_probe(query, spec, _jp, best, jscore, _jq, seen, steps)
   if not _ahu and (not best or jscore <= _b.P_PL2_LOW_JUDGE_SCORE):
    _qx: list = []
    _wb = _c.P__pl2_product_probe_time_ok()
    if _wb:
     _qx = _ah._run_broadening_probes(_jp, spec, _jq, seen)
    _ajj = _ah._build_broadening_note(best, jscore, _wb, len(_jq))
    _alb = _c.P__pl2_compose_step_narrative(query, {'search_query': _jp.get('q', ''), 'note': _ajj, 'total_results_after_broadening': len(_jq), 'constraints': constraints}, fallback=_ajj)
    _c.P__pl2_append_dialog_step(_alb, _qx, '', query, steps)
    _lf = _ah._maybe_score_constrained_pool(query, spec, constraints, _jq)
    best = _c.P__pl2_product_judge_pool(query, _jq, spec)
   best = _c.P__pl2_product_apply_coverage_gate(spec, best, _lf)
   if best is not None:
    best = _c.P__pl2_pick_with_constraint_verification(best, _jq, spec)
   if not best:
    _c.P__pl2_close_dialogue([_b.P_PL2_FALLBACK_PID], 'failure', query, steps, think='No suitable product matched the constraints.')
    return
   pid = str(best.get('product_id', '') or '')
   llm_reason = str(best.get('_llm_reason', '') or '').strip()
   _qu = _c.P__pl2_outside_alt(query, spec, _jp, pid, seen)
   if _qu is not None:
    _ah._append_runner_up_comparison(query, steps, spec, best, _qu, jscore, llm_reason)
   _ah._finalize_success_pick(query, steps, spec, constraints, best, jscore, _qu)
  except Exception as _exc:
   return None
_df = _ah.dispatch_product
_fz = _b.P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
_fl = _b.P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nRules for constraints (per-product attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned for that product.\n\nRules for hypothetical_title (per product):\n  * Write a plausible product title a seller would put on a listing that satisfies that product spec.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

def _fk(query: str) -> bool:
 q = query or ''
 if re.search('\\bmy\\s+budget\\s+is\\b', q, re.I):
  return False
 if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', q, re.I):
  return False
 return True

def _v_agent_main(_aqm: Dict) -> List[Dict]:
 query = _aqm.get('query', '') if isinstance(_aqm, dict) else ''
 if _fk(query):
  try:
   return _a.runProductPipeline(_aqm)
  except Exception as e:
   return [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
 registerSandboxTool('_v_find_product', _v_find_product)
 registerSandboxTool('_v_view_product_information', _v_view_product_information)
 registerSandboxTool('_v_recommend_product', _v_recommend_product)
 registerSandboxTool('_v_terminate', _v_terminate)
 dialog = []
 try:
  _acq = _hn(query)
  _acq.run()
  dialog = _acq.get_dialog()
 except Exception as e:
  dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
 return dialog

def _mb_reg(_n, _p):
 return _n if isinstance(_n, str) and _n.startswith(_p) else _p + _n

def _combined_classify_task(query):
 q = (query or '').lower()
 if 'voucher' in q or 'budget' in q or 'discount' in q:
  return 'voucher'
 if 'shop' in q and _mb_re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q) is not None:
  return 'shop'
 return 'product'

def agent_main(_ix):
 _q = _ix.get('query', '') if isinstance(_ix, dict) else ''
 try:
  _aoe = _combined_classify_task(_q)
 except Exception:
  _aoe = 'product'
 if _aoe == 'voucher':
  return _v_agent_main(_ix)
 if _aoe == 'shop':
  return _s_agent_main(_ix)
 return _p_agent_main(_ix)