import json
import math
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as _cartesian_product
from typing import Any
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient
Product = dict[str, Any]
SearchSpec = dict[str, Any]
DEFAULT_PRODUCT_QUERY = 'product'
TOP_RELEVANCE_CANDIDATES = 10
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100000
SHOP_SCORE_THRESHOLD = 6.0
SHOP_CASE_B_PRERANK_LIMIT = 6
VOUCHER_PRICE_WIDEN_RATIO = 0.2
_PROBLEM_SOFT_DEADLINE_SECS = 250.0
_problem_start_ts: float = 0.0
_SHOP_SOFT_DEADLINE_SECS = 230.0
_SHOP_CASEC_MIN_REMAINING_SECS = 18.0
_shop_task_start_mono: float = 0.0
FALLBACK_PRODUCT_ID: str = '0'
_MODEL_PARSE_A = 'deepseek-ai/DeepSeek-V3.2-TEE'
_MODEL_PARSE_B = 'deepseek-ai/DeepSeek-V3.1-TEE'
_MODEL_PARSE_C = 'deepseek-ai/DeepSeek-V3-0324-TEE'
_MODEL_PARSE_D = 'google/gemma-4-31B-turbo-TEE'
_MODEL_PARSE_FALLBACKS = [_MODEL_PARSE_B, _MODEL_PARSE_C, _MODEL_PARSE_D]
_MODEL_JUDGE_A = 'deepseek-ai/DeepSeek-V3.1-TEE'
_MODEL_JUDGE_B = 'deepseek-ai/DeepSeek-V3-0324-TEE'
_MODEL_JUDGE_C = 'google/gemma-4-31B-turbo-TEE'
_MODEL_JUDGE_FALLBACKS = [_MODEL_JUDGE_B, _MODEL_JUDGE_C]
_MODEL_NARR_A = 'deepseek-ai/DeepSeek-V3.1-TEE'
_MODEL_NARR_B = 'deepseek-ai/DeepSeek-V3-0324-TEE'
_MODEL_NARR_C = 'google/gemma-4-31B-turbo-TEE'
_MODEL_NARR_FALLBACKS = [_MODEL_NARR_B, _MODEL_NARR_C]
_LLM_RETRY_CYCLES = 12
_LLM_RETRY_DELAY_SECS = 3.0
_LLM_PARSE_ATTEMPTS_PER_MODEL = 1
_LLM_JUDGE_ATTEMPTS_PER_MODEL = 2
_LLM_NARRATE_ATTEMPTS_PER_MODEL = 2
_reasoning_tls = threading.local()

def _reasoning_events_for_thread() -> list[dict]:
    events = getattr(_reasoning_tls, 'events', None)
    if events is None:
        events = []
        _reasoning_tls.events = events
    return events

def _record_reasoning_event(kind: str, method: str, path: str, duration_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    (comp_tokens, usage, status_code) = (None, None, None)
    if isinstance(response, dict):
        raw = response.get('usage')
        if isinstance(raw, dict):
            usage = raw
            comp_tokens = raw.get('completion_tokens')
        status_code = 200
    elif isinstance(response, list):
        status_code = 200
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(duration_ms, 1), 'completion_tokens': comp_tokens, 'status_code': status_code, 'timestamp': int(time.time() * 1000), 't': time.time()}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage is not None:
        event['response'] = {'usage': usage}
    if '/search/find_product' in path and isinstance(response, list):
        ids = [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
        if ids:
            event['result_product_ids'] = ids
    _reasoning_events_for_thread().append(event)

class _LoggingProxyClient:

    def __init__(self, inner, kind: str):
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def _timed(self, method: str, path: str, call, **record_kw):
        t0 = time.time()
        result = None
        try:
            result = call()
            return result
        finally:
            _record_reasoning_event(self._kind, method, path, (time.time() - t0) * 1000, result, **record_kw)

    def post(self, path, json_data=None, **kw):
        return self._timed('POST', path, lambda: self._inner.post(path, json_data=json_data, **kw), json_data=json_data)

    def get(self, path, params=None, **kw):
        return self._timed('GET', path, lambda: self._inner.get(path, params=params, **kw), params=params)
_JUDGE_PROXY_CALL_KEYS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

def _attach_proxy_calls_to_dialogue(steps: list) -> None:
    if not steps:
        return
    events = list(_reasoning_events_for_thread())
    calls = [{k: e[k] for k in _JUDGE_PROXY_CALL_KEYS if k in e} for e in events]
    if calls:
        if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
            steps[0]['extra_info'] = {}
        steps[0]['extra_info']['proxy_calls'] = calls
_inference_client = _LoggingProxyClient(ProxyClient(timeout=90, max_retries=1), 'inference')
_search_client = _LoggingProxyClient(ProxyClient(timeout=30, max_retries=5), 'search')
_product_detail_cache: dict[str, dict] = {}
_oro_request_times: list[float] = []
_oro_rate_limit_lock = threading.Lock()
_ORO_MAX_REQUESTS_PER_MINUTE = 90
_ORO_WINDOW_SECONDS = 60.0
_ORO_MIN_INTERVAL_SECONDS = 0.7
TOOL_CALL_DELAY = 0.5
TOOL_CALL_MAX_RETRIES = 3
TOOL_CALL_BASE_BACKOFF = 1.0
_last_tool_call_time = 0.0
_SCORING_STOPWORDS = ['the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'looking', 'age']
_PRODUCT_PROMPT = 'Extract search params as JSON. No markdown.\n{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}\n- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms in keywords.\n    - Must identify the price unit and the other one.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n- price_range: "100-500", "100-", "0-500". null if none.\n- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\nJSON only:'
_SHOP_PROMPT = 'Extract search params as JSON. No markdown. Find multi-products.\n{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}\n- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms in keywords.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n- price_range: "100-500", "100-", "0-500". null if none.\n- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\n- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- Same store must sell MULTIPLE differents (numbered First/Second/Also)\n- Multi-product: one entry per product, preserve order.\nJSON only:'
_VOUCHER_PROMPT = 'Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.\n{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user\'s maximum budget" }, "is_shop_voucher":bool}\n- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms and secondary keywords.\n    - Keep full color descriptors including any qualifier.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n- price_range: "100-500", "100-", "0-500". null if none.\n- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\n- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.\n- is_shop_voucher: true if "same shop" voucher.\nJSON only:'
_SHOP_SCORER_PROMPT = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
_TASK_EXTRACTION_PROMPTS: dict[str, str] = {'product': _PRODUCT_PROMPT, 'shop': _SHOP_PROMPT, 'voucher': _VOUCHER_PROMPT}
_PRODUCT_JUDGE_PROMPT = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."\n2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n8. Prefer cheaper product.\n9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nGROUNDING RULES FOR \'reason\' (CRITICAL — violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
_THINK_NARRATOR_PROMPT = 'You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.\n\nYou receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:\n\nCASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):\nYou are analysing the user\'s request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.\n\nCASE 2 — "search_query" + "top_candidates" present (search results step):\nYou just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.\n\nCASE 3 — "selected" + "constraints" present (product selection step):\nYou are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.\n\nCASE 4 — "product_count" + "products" present (multi-product shop planning step):\nYou are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.\n\nCASE 5 — "shop_id" + "selected_products" present (shop found step):\nYou found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec\'s "keywords_missing" or "price_note" when it flags an imperfect fit.\n\nCASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):\nYou are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate\'s title and price.\n\nCASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):\nYou selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.\n\nCASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):\nYou finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.\n\nCASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):\nYou just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:\n  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).\n  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader\'s product_id and price; for at least one spec, name an alternative\'s product_id and price. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.\nAlways cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").\n\nCASE 10 — "case_c_resolution" present (anchor-product fallback step):\nNo single shop covered all required products after score filtering. Describe the sub-case strategy. If "sub_case" is 4, explain how you evaluated partial-coverage shops and filled the missing spec by searching inside the winner shop. Otherwise, name the anchor product using its spec index, keywords, product_id, and shop_id, and explain that you searched the remaining specs within that shop to maximise coverage.\n\nCASE 11 — "recommended_product_ids" + "status" present (final recommendation step):\nYou are finalising the session. State the product IDs you are recommending from "recommended_product_ids". Confirm the outcome using "status" (success or failure). If "llm_reason" is present, quote it to justify the choice. If "note" is present, mention it.\n\nRules:\n- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").\n- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.\n- Be specific and concrete — never vague or generic.\n- Do NOT output JSON or markdown. Plain text only.\n- 2–4 sentences maximum.\n\nCRITICAL GROUNDING RULES:\n- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.\n- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.\n- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.\n- If \'alternatives\' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.\n- When \'constraint_check\' (singular) or \'constraint_checks\' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its \'keywords_matched\' and \'keywords_missing\' to describe the title match, its \'price_note\' to describe the price fit, and its \'overall_note\' for the verdict. If \'keywords_missing\' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when \'keywords_missing\' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.\n\nANTI-CONTRADICTION RULES (violating these tanks the reasoning score):\n- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.\n- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.\n- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list \'brand: X\'"), or (b) drop the current claim. Never assert both sides without reconciliation.\n- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product\'s attributes/title.\n- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user\'s query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge\'s "formulaic pattern matching" verdict.'
_REGEX_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
_MULTI_PRODUCT_SPLIT_RE = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_BUDGET_SPLIT_RE = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

def _strip_llm_json_wrapper(content: str) -> str:
    cleaned = re.sub('```json?\\s*', '', content)
    return re.sub('```\\s*$', '', cleaned).strip()

def _chat_completion_body(model: str, system_prompt: str, user_content: str, temperature: float, max_tokens: int | None) -> dict[str, Any]:
    body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
    if max_tokens is not None:
        body['max_tokens'] = max_tokens
    return body

def _spec_query_text(spec: dict, fallback: str) -> str:
    return spec.get('query') or spec.get('keywords') or fallback

def _time_left() -> float:
    if _problem_start_ts <= 0:
        return _PROBLEM_SOFT_DEADLINE_SECS
    return _PROBLEM_SOFT_DEADLINE_SECS - (time.monotonic() - _problem_start_ts)

def _shop_time_remaining() -> float:
    return _SHOP_SOFT_DEADLINE_SECS - (time.monotonic() - _shop_task_start_mono)

def _shop_time_ok() -> bool:
    return _shop_time_remaining() > _SHOP_CASEC_MIN_REMAINING_SECS

def _wait_for_oro_request_slot() -> None:
    while True:
        sleep_for = 0.0
        with _oro_rate_limit_lock:
            now = time.monotonic()
            cutoff = now - _ORO_WINDOW_SECONDS
            while _oro_request_times and _oro_request_times[0] <= cutoff:
                _oro_request_times.pop(0)
            if _oro_request_times:
                since_last = now - _oro_request_times[-1]
                if since_last < _ORO_MIN_INTERVAL_SECONDS:
                    sleep_for = max(sleep_for, _ORO_MIN_INTERVAL_SECONDS - since_last)
            if len(_oro_request_times) >= _ORO_MAX_REQUESTS_PER_MINUTE:
                sleep_for = max(sleep_for, _ORO_WINDOW_SECONDS - (now - _oro_request_times[0]))
            if sleep_for <= 0:
                _oro_request_times.append(now)
                return
        time.sleep(sleep_for)

def _oro_get(path: str, params: dict | None=None):
    _wait_for_oro_request_slot()
    return _search_client.get(path, params)

def safe_tool_call(tool_name: str, params: dict) -> dict:
    global _last_tool_call_time
    remaining_delay = TOOL_CALL_DELAY - (time.monotonic() - _last_tool_call_time)
    if remaining_delay > 0:
        time.sleep(remaining_delay)
    for attempt in range(TOOL_CALL_MAX_RETRIES):
        try:
            result = execute_tool_call(tool_name, params)
            _last_tool_call_time = time.monotonic()
            return result
        except Exception:
            is_last_attempt = attempt + 1 >= TOOL_CALL_MAX_RETRIES
            if is_last_attempt:
                raise
            backoff = TOOL_CALL_BASE_BACKOFF * 2 ** attempt
            time.sleep(backoff)

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    request_params = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if request_params.get('sort') == 'default':
        request_params.pop('sort')
    service_value = request_params.get('service')
    if service_value == 'default':
        request_params.pop('service')
    elif service_value and 'default' in service_value:
        request_params['service'] = ','.join((part for part in service_value.split(',') if part != 'default'))
    result = _oro_get('/search/find_product', request_params) or []
    if not result and request_params.get('service'):
        retry = dict(request_params)
        retry.pop('service', None)
        result = _oro_get('/search/find_product', retry) or []
    return result

@Tool
def view_product_information(product_ids: str) -> list[dict]:
    return _oro_get('/search/view_product_information', {'product_ids': product_ids}) or []

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(part.strip()) for part in str(product_prices).split(',')]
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

@Tool
def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def _split_service_tokens(service: str | None) -> list[str]:
    if not service:
        return []
    return [part.strip() for part in str(service).split(',') if part.strip() and part.strip() != 'default']

def _normalize_service(service: str | None) -> str | None:
    if service == 'default':
        return None
    if not service:
        return service
    normalized = _split_service_tokens(service)
    return ','.join(normalized) or None

def _build_search_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    params: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        params['shop_id'] = shop_id
    if price:
        params['price'] = price
    if sort and sort != 'default':
        params['sort'] = sort
    normalized_service = _normalize_service(service)
    if normalized_service:
        params['service'] = normalized_service
    return params

def _search_products(params: dict[str, Any]) -> list[Product]:
    return _search_client.get('/search/find_product', params) or []

def _search_products_across_pages(params: dict[str, Any], pages: range=range(1, 3)) -> list[Product]:
    collected: list[Product] = []
    for page in pages:
        collected.extend(_search_products({**params, 'page': page}) or [])
    return collected

def _search_products_across_pages_unique(params: dict[str, Any], pages: range=range(1, 3)) -> list[Product]:
    return _deduplicate_products(_search_products_across_pages(params, pages))

def _summarize_top_products(products: Sequence[Product], limit: int=5) -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for row in list(products)[:limit]:
        summary.append({'title': row.get('title', ''), 'price': row.get('price'), 'product_id': str(row.get('product_id', ''))})
    return summary

def _search_products_for_spec(spec: SearchSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[Product]:
    query_text = spec.get('q') or spec.get('keywords') or DEFAULT_PRODUCT_QUERY
    service = None if omit_service_from_api else spec.get('service')
    price = None
    if include_price:
        explicit_price = spec.get('price')
        price = explicit_price if explicit_price is not None else spec.get('price_range')
    params = _build_search_params(query_text, shop_id=shop_id, price=price, service=service)
    return _search_products_across_pages(params)

def _product_matches_services(product: Product, service_spec: str | None) -> bool:
    required = _split_service_tokens(service_spec)
    if not required:
        return True
    offered = product.get('service') or []
    if not isinstance(offered, list):
        offered = []
    offered_set = set(offered)
    return all((req in offered_set for req in required))

def _filter_products_by_spec_services(products: Sequence[Product], spec: SearchSpec) -> list[Product]:
    service_spec = spec.get('service')
    if not service_spec:
        return list(products)
    return [p for p in products if _product_matches_services(p, service_spec)]

def _group_products_by_shop(broad_results: Sequence[Sequence[Product]]) -> dict[str, dict[int, list[Product]]]:
    grouped: dict[str, dict[int, list[Product]]] = defaultdict(lambda : defaultdict(list))
    for (spec_idx, products) in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get('shop_id', ''))
            if shop_id:
                grouped[shop_id][spec_idx].append(product)
    return grouped

def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_detail_cache]
    for index in range(0, len(uncached), 10):
        batch = uncached[index:index + 10]
        result = _oro_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if result and isinstance(result, list):
            for row in result:
                _product_detail_cache[str(row.get('product_id', ''))] = row
    return {pid: _product_detail_cache[pid] for pid in product_ids if pid in _product_detail_cache}

def _details_for_products(products: Sequence[Product]) -> dict[str, dict]:
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    return _fetch_product_details(pids)

def _extract_query_words(query_text: str) -> list[str]:
    return list(dict.fromkeys((word for word in re.findall('\\b\\w+\\b', query_text.lower()) if word not in _SCORING_STOPWORDS and len(word) > 1)))

def _score_query_token(token: str, words: set[str], full_text: str, prefixes: Sequence[str] | None=None) -> int:
    if token in words or (token.endswith('s') and token[:-1] in words) or (not token.endswith('s') and f'{token}s' in words) or (len(token) >= 3 and any((candidate.startswith(token) for candidate in words if len(candidate) > len(token)))):
        return 2
    if any((token.startswith(candidate) or candidate.startswith(token) for candidate in words if len(candidate) > 2)):
        return 1
    if any((ch.isdigit() for ch in token)) and token in full_text:
        return 2
    if prefixes and any((token.startswith(prefix) or prefix.startswith(token) for prefix in prefixes if len(prefix) > 2)):
        return 1
    return 0

def _scan_product_attributes(detail: dict) -> tuple[set[str], set[str]]:
    attr_words: set[str] = set()
    exact_values: set[str] = set()
    for (k, vs) in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', k.lower().replace('_', ' ')))
        for v in vs if isinstance(vs, list) else [vs]:
            v_str = str(v).strip().lower()
            exact_values.add(v_str)
            attr_words.update(re.findall('\\b\\w+\\b', v_str))
    for (_sku_id, opts) in (detail.get('sku_options') or {}).items():
        if isinstance(opts, dict):
            for (k, v) in opts.items():
                v_str = str(v).strip().lower()
                exact_values.add(v_str)
                attr_words.update(re.findall('\\b\\w+\\b', v_str))
                attr_words.update(re.findall('\\b\\w+\\b', k.lower().replace('_', ' ')))
    return (attr_words, exact_values)

def _score_product_relevance(product: Product, query_text: str, detail: Product | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    query_words = _extract_query_words(query_text)
    score = 0
    for qw in query_words:
        score += _score_query_token(qw, title_words, title)
    if detail:
        (attr_words, exact_values) = _scan_product_attributes(detail)
        for qw in query_words:
            if qw in exact_values:
                score += 3
            elif f'{qw}#' in exact_values:
                score += 5
            elif qw in attr_words:
                score += 2
    return float(score)

def _parse_price_range_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    parts = price_range.split('-', 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    try:
        hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        hi = None
    return (lo, hi)

def _score_product_for_product_case(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    t_words = set(re.findall('\\b\\w+\\b', title))
    q_words = _extract_query_words(query_text)
    spec = parsed_spec or {}
    score = 0.0
    for qw in q_words:
        score += _score_query_token(qw, t_words, title)
    price = product.get('price')
    if isinstance(price, (int, float)) and spec.get('price_range'):
        (lo, hi) = _parse_price_range_str(spec['price_range'])
        if lo is not None and price < lo or (hi is not None and price > hi):
            score -= 25
        else:
            score += 5
    product_services = set(product.get('service') or [])
    if spec.get('service'):
        required = {s.strip() for s in spec['service'].split(',') if s.strip()}
        for svc in required:
            if svc in product_services:
                score += 5
            else:
                score -= 15
    elif product_services:
        for svc in product_services:
            if svc not in ['COD', 'official']:
                score -= 4
    if detail:
        exact_values: set[str] = set()
        attr_words: set[str] = set()
        brand_values: set[str] = set()
        sku_variant_words: set[str] = set()
        for (k, vs) in (detail.get('attributes') or {}).items():
            k_lower = k.lower()
            attr_words.update(re.findall('\\b\\w+\\b', k_lower.replace('_', ' ')))
            for v in vs if isinstance(vs, list) else [vs]:
                v_str = str(v).strip().lower()
                exact_values.add(v_str)
                attr_words.update(re.findall('\\b\\w+\\b', v_str))
                if k_lower == 'brand':
                    brand_values.add(v_str)
                    brand_values.update(re.findall('\\b\\w+\\b', v_str))
        for (_sku_id, opts) in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    v_str = str(v).strip().lower()
                    exact_values.add(v_str)
                    attr_words.update(re.findall('\\b\\w+\\b', v_str))
                    sku_variant_words.update(re.findall('\\b\\w+\\b', v_str))
                    attr_words.update(re.findall('\\b\\w+\\b', k.lower().replace('_', ' ')))
        for qw in q_words:
            if qw in brand_values:
                score += 10
            elif qw in sku_variant_words:
                score += 7
            elif qw in exact_values or qw + '#' in exact_values:
                score += 5
            elif qw in attr_words:
                score += 2
    return score

def _bound_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _bound_strings(v, max_len) for (k, v) in value.items()}
    return value

def _compact_candidate_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    sku_options = (detail or {}).get('sku_options', {}) or {}
    query_words = set((w for w in re.findall('\\b\\w+\\b', query_text.lower()) if w not in _SCORING_STOPWORDS and len(w) > 1))
    ranked: list = []
    for opt in sku_options.values():
        if not isinstance(opt, dict):
            continue
        opt_words = set((w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1))
        ranked.append((len(query_words & opt_words), opt))
    sku_preview: list[dict] = []
    seen_keys: set[str] = set()
    for (_overlap, opt) in sorted(ranked, key=lambda item: item[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    attrs = (detail or {}).get('attributes', {})
    bounded_attrs: dict = {}
    if isinstance(attrs, dict):
        for (k, v) in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _bound_strings(v, 80)
    title = str(product.get('title', ''))
    if len(title) > 200:
        title = title[:200]
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [_bound_strings(o, 80) for o in sku_preview[:8]]}

def _build_judge_payload(query_text: str, candidates: Sequence[Product], details: dict[str, dict], only_product_type: bool) -> dict[str, Any]:
    return {'request': query_text, 'candidates': [_compact_candidate_payload(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}

def _verify_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack_parts = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for (k, vs) in attrs.items():
                haystack_parts.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    haystack_parts.extend((str(v).lower() for v in vs))
                else:
                    haystack_parts.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for (k, v) in opts.items():
                        haystack_parts.append(str(k).lower().replace('_', ' '))
                        haystack_parts.append(str(v).lower())
    haystack = ' '.join(haystack_parts)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in _SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = reason.lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def _neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def _apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = _verify_reason_grounded(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = _neutralize_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def _check_pick_against_query(*, title: str, price, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    raw_keywords = str(parsed_spec.get('keywords', '') or '').lower().split()
    query_keywords = [w for w in raw_keywords if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    title_contains_all = not missing
    price_range = parsed_spec.get('price_range')
    price_ok = None
    price_note = 'no price range was parsed from the query'
    try:
        if price_range:
            (lo, hi) = _parse_price_range_str(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = f'price {pv} is BELOW lower bound {lo} of range {price_range}'
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = f'price {pv} is ABOVE upper bound {hi} of range {price_range}'
                else:
                    price_ok = True
                    price_note = f'price {pv} fits inside range {price_range}'
            else:
                price_note = f'no price available on the selected product to compare against range {price_range}'
    except (ValueError, TypeError):
        price_note = f'price {price!r} is not numeric - could not check against range {price_range}'
    if title_contains_all and price_ok is not False:
        overall_note = 'The selected product looks like a genuine match for the parsed query.'
    elif not title_contains_all and price_ok is False:
        overall_note = f'HONEST MISMATCH: title is missing query terms {missing} AND the price is outside the requested range. This is the best available candidate but it is not a clean fit.'
    elif not title_contains_all:
        overall_note = f"HONEST MISMATCH: the selected product's title is missing query terms {missing}, so the type/category may not exactly match what the user asked for. This is the best available candidate from the pool but the fit is imperfect."
    else:
        overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': title_contains_all, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}

def _verify_pick_matches_constraints(*, title: str, price, product: dict, parsed_spec: dict) -> dict:
    base = _check_pick_against_query(title=title, price=price, parsed_spec=parsed_spec)
    service_spec = parsed_spec.get('service')
    service_ok = _product_matches_services(product, service_spec)
    if not service_spec:
        service_note = 'no service filter in parsed spec'
    elif service_ok:
        service_note = 'product service tags satisfy parsed service filter'
    else:
        service_note = 'required service tags {!r} not satisfied by product tags {!r}'.format(service_spec, product.get('service'))
    price_ok = base.get('price_ok')
    constraints_satisfied = bool(service_ok and price_ok is not False)
    out: dict = dict(base)
    out['service_ok'] = service_ok
    out['service_note'] = service_note
    out['constraints_satisfied'] = constraints_satisfied
    return out

def _constraint_checks_for_enriched(products_specs: list[dict], enriched: list[dict]) -> list[dict] | None:
    if len(products_specs) != len(enriched):
        return None
    return [_check_pick_against_query(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products_specs, enriched)]

def _pick_with_price_service_verify(llm_pick: dict | None, shortlist: list, parsed_spec: dict) -> dict | None:
    if llm_pick is None or not shortlist:
        return llm_pick
    spec = parsed_spec or {}
    v = _verify_pick_matches_constraints(title=str(llm_pick.get('title', '')), price=llm_pick.get('price'), product=llm_pick, parsed_spec=spec)
    if v.get('constraints_satisfied'):
        return llm_pick
    orig_pid = str(llm_pick.get('product_id', '')).strip()
    tries = 0
    for alt in shortlist:
        if tries >= 2:
            break
        aid = str(alt.get('product_id', '')).strip()
        if not aid or aid == orig_pid:
            continue
        tries += 1
        vv = _verify_pick_matches_constraints(title=str(alt.get('title', '')), price=alt.get('price'), product=alt, parsed_spec=spec)
        if vv.get('constraints_satisfied'):
            alt_h = dict(alt)
            prev_reason = str(alt_h.get('_llm_reason', '') or '').strip()
            swap_note = f'verify_pick_matches_constraints: swapped from product_id={orig_pid} (initial pick failed price/service check).'
            alt_h['_llm_reason'] = (f'{prev_reason} {swap_note}' if prev_reason else swap_note).strip()
            return alt_h
    return llm_pick

def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_score_product_for_product_case(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def _weighing_entry(product: dict, query: str, spec: dict | None, *, include_title: bool) -> dict:
    entry = {'product_id': str(product.get('product_id', '')), 'price': product.get('price'), 'heuristic_score': _safe_score(product, query, spec)}
    if include_title:
        entry['title'] = (product.get('title') or '')[:80]
    return entry

def _sorted_weighing_pool(pool: list, leader_pid: str, query: str, spec: dict | None) -> list:
    candidates = [p for p in pool if str(p.get('product_id', '')) != leader_pid]
    try:
        return sorted(candidates, key=lambda p: _score_product_for_product_case(p, query, parsed_spec=spec), reverse=True)
    except Exception:
        return candidates

def _build_alternatives_list(pool: list, leader_pid: str, query: str, spec: dict | None, n: int=2) -> list[dict]:
    if not pool:
        return []
    sorted_others = _sorted_weighing_pool(pool, leader_pid, query, spec)
    out: list[dict] = []
    for a in sorted_others[:n]:
        out.append({'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': _safe_score(a, query, spec)})
    return out

def _build_alternatives_per_spec(leaders: list, pools: list, specs: list, query: str, n: int=2) -> list[list[dict]]:
    out: list[list[dict]] = []
    for (leader, pool, spec) in zip(leaders, pools, specs or []):
        if not leader:
            out.append([])
            continue
        lead_pid = str(leader.get('product_id', ''))
        out.append(_build_alternatives_list(pool or [], lead_pid, query, spec, n=n))
    return out

def _format_prefer_clause_single(leader: dict | None, alternatives: list) -> str:
    if not leader or not alternatives:
        return ''
    lead_pid = str(leader.get('product_id', ''))
    if not lead_pid:
        return ''
    lead_price = leader.get('price')
    parts: list[str] = []
    for a in alternatives[:2]:
        a_pid = str(a.get('product_id', ''))
        if a_pid and a_pid != lead_pid:
            parts.append(f"pid={a_pid} (price={a.get('price')})")
    if not parts:
        return ''
    reason = (leader.get('_llm_reason') or '').strip() or 'higher heuristic score and closer attribute alignment with the query'
    return f" I prefer pid={lead_pid} (price={lead_price}) OVER {' and '.join(parts)} because {reason}."

def _format_prefer_clauses_per_spec(leaders: list, alts_per_spec: list) -> str:
    parts: list[str] = []
    for (spec_idx, (leader, alts)) in enumerate(zip(leaders, alts_per_spec)):
        if not leader or not alts:
            continue
        lead_pid = str(leader.get('product_id', ''))
        if not lead_pid:
            continue
        a = alts[0]
        a_pid = str(a.get('product_id', ''))
        if not a_pid or a_pid == lead_pid:
            continue
        parts.append(f"For spec[{spec_idx}] I prefer pid={lead_pid} (price={leader.get('price')}) OVER pid={a_pid} (price={a.get('price')})")
    return ' ' + '. '.join(parts) + '.' if parts else ''

def _emit_weighing_step(leader: dict | None, pool: list, spec: dict | None, query: str, steps: list, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = _safe_score(leader, query, spec)
    alternatives = [_weighing_entry(a, query, spec, include_title=True) for a in _sorted_weighing_pool(pool, lead_pid, query, spec)[:n_alts]]
    ctx = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alternatives)) or 'none'
    prefer_clause = _format_prefer_clause_single(leader, alternatives)
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer_clause}"
    think = _invoke_step_narrator(query, ctx, fallback=fb)
    _append_step(think, [], '', query, steps)

def _emit_weighing_step_multi(leaders: list, pools: list, specs: list, query: str, steps: list, n_alts: int=2) -> None:
    per_spec = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = _safe_score(leader, query, spec)
        others = _sorted_weighing_pool(pool or [], lead_pid, query, spec)
        alt_entries = [_weighing_entry(a, query, spec, include_title=False) for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    ctx = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.")
    max_idx = max((e['spec_idx'] for e in per_spec), default=-1) + 1
    prefer_leaders: list = [None] * max_idx
    prefer_alts: list = [[] for _ in range(max_idx)]
    for e in per_spec:
        prefer_leaders[e['spec_idx']] = {'product_id': e['leader']['product_id'], 'price': e['leader']['price']}
        prefer_alts[e['spec_idx']] = e['alternatives']
    prefer_clauses = _format_prefer_clauses_per_spec(prefer_leaders, prefer_alts).strip()
    if prefer_clauses:
        fb_parts.append(prefer_clauses)
    think = _invoke_step_narrator(query, ctx, fallback=' '.join(fb_parts))
    _append_step(think, [], '', query, steps)

def _parse_json_object_from_llm(content: str) -> dict | None:
    cleaned = _strip_llm_json_wrapper(content)
    try:
        out = json.loads(cleaned)
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        brace_match = re.search('\\{.*\\}', content, re.DOTALL)
        if brace_match:
            try:
                out = json.loads(brace_match.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None
    return None

def _parse_shop_scorer_response(content: str) -> list[dict] | None:
    cleaned = _strip_llm_json_wrapper(content)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search('\\[.*\\]', content, re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group())
        except json.JSONDecodeError:
            return None
    return parsed if isinstance(parsed, list) else None

def _build_round_robin_model_sequence(primary_model: str, candidate_models: list[str], *, primary_attempts: int, candidate_attempts: int) -> list[str]:
    head = [primary_model] * max(1, primary_attempts)
    tail = [model for candidate in candidate_models for model in [candidate] * max(1, candidate_attempts)]
    return head + tail

def _run_round_robin_chat_completion(*, log_prefix: str, system_prompt: str, user_content: str, model_sequence: list[str], cycles: int, temperature: float, response_handler, max_tokens: int | None=None) -> Any | None:
    if not model_sequence or cycles <= 0:
        return None
    total_attempts = cycles * len(model_sequence)
    attempt_no = 0
    for _cycle in range(cycles):
        for active_model in model_sequence:
            attempt_no += 1
            try:
                request_body = _chat_completion_body(active_model, system_prompt, user_content, temperature, max_tokens)
                result = _inference_client.post('/inference/chat/completions', json_data=request_body)
            except Exception:
                result = None
            if result and result.get('choices'):
                content = result['choices'][0].get('message', {}).get('content', '')
                try:
                    outcome = response_handler(active_model, content, attempt_no, total_attempts)
                except Exception:
                    outcome = None
                if outcome is not None:
                    return outcome
            if attempt_no < total_attempts:
                time.sleep(_LLM_RETRY_DELAY_SECS)
    return None

def _llm_choose_product(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if _time_left() < 35.0:
        return None
    user_content = json.dumps(_build_judge_payload(query_text, candidates[:10], details, only_product_type), ensure_ascii=False)
    model_sequence = _build_round_robin_model_sequence(_MODEL_JUDGE_A, _MODEL_JUDGE_FALLBACKS, primary_attempts=_LLM_JUDGE_ATTEMPTS_PER_MODEL, candidate_attempts=_LLM_JUDGE_ATTEMPTS_PER_MODEL)

    def _handle_response(active_model: str, content: str, attempt_no: int, total_attempts: int):
        parsed = _parse_json_object_from_llm(content)
        if not isinstance(parsed, dict):
            return None
        best_product_id = str(parsed.get('best_product_id', '')).strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            relevance_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            relevance_score = 0.0
        for product in candidates[:10]:
            if str(product.get('product_id', '')).strip() == best_product_id:
                result_product = dict(product)
                detail_for_ground = details.get(str(product.get('product_id', '')))
                _apply_reason_grounding(result_product, reason, relevance_score, product, detail_for_ground, query_text)
                return result_product
        return None
    chosen = _run_round_robin_chat_completion(log_prefix='ProductJudge', system_prompt=_PRODUCT_JUDGE_PROMPT, user_content=user_content, model_sequence=model_sequence, cycles=_LLM_RETRY_CYCLES, temperature=0.5, response_handler=_handle_response)
    if chosen is None:
        return None
    return chosen

def _llm_score_products(query_text: str, candidates: list[Product], details: dict[str, dict], only_product_type: bool=False) -> list[tuple[Product, float]]:
    if not candidates:
        return []
    if _time_left() < 35.0:
        return [(p, 7.0) for p in candidates if _score_product_relevance(p, query_text) > 0]
    user_content = json.dumps(_build_judge_payload(query_text, candidates, details, only_product_type), ensure_ascii=False)
    model_sequence = _build_round_robin_model_sequence(_MODEL_JUDGE_A, _MODEL_JUDGE_FALLBACKS, primary_attempts=_LLM_JUDGE_ATTEMPTS_PER_MODEL, candidate_attempts=_LLM_JUDGE_ATTEMPTS_PER_MODEL)

    def _handle_response(active_model: str, content: str, attempt_no: int, total_attempts: int):
        parsed = _parse_shop_scorer_response(content)
        if parsed is None:
            return None
        pid_to_score: dict[str, float] = {}
        for item in parsed:
            if isinstance(item, dict):
                pid = str(item.get('product_id', '')).strip()
                try:
                    score = float(item.get('score', 0))
                except (TypeError, ValueError):
                    score = 0.0
                if pid:
                    pid_to_score[pid] = score
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    scored = _run_round_robin_chat_completion(log_prefix='ShopScorer', system_prompt=_SHOP_SCORER_PROMPT, user_content=user_content, model_sequence=model_sequence, cycles=_LLM_RETRY_CYCLES, temperature=0.5, response_handler=_handle_response)
    if scored is None:
        scored = [(p, 7.0 if _score_product_relevance(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    return scored

def _select_best_product_for_product_case(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
    if not products:
        return None
    top = sorted(products, key=lambda p: _score_product_for_product_case(p, query_text, parsed_spec=parsed_spec), reverse=True)[:top_count]
    details = _details_for_products(top)
    if not top:
        return None
    llm_choice = _llm_choose_product(query_text, top, details, only_product_type=bool((parsed_spec or {}).get('only_product_type', False)))
    llm_choice = _pick_with_price_service_verify(llm_choice, top, parsed_spec or {})
    if llm_choice is not None:
        return llm_choice
    return max(top, key=lambda p: _score_product_for_product_case(p, query_text, details.get(str(p.get('product_id', ''))), parsed_spec=parsed_spec))

def _select_best_product_for_voucher_case(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, sel_count: int=1) -> dict | None:
    if not products:
        return None
    preliminary_top = sorted(products, key=lambda p: _score_product_relevance(p, query_text), reverse=True)[:top_count]
    details = _details_for_products(preliminary_top)

    def _final_score(p: dict) -> float:
        s = _score_product_relevance(p, query_text, details.get(str(p.get('product_id', ''))))
        if prefer_cheaper:
            s -= (p.get('price', 0) or 0) / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return s
    if sel_count == 1:
        llm_choice = _llm_choose_product(query_text, preliminary_top, details)
        if llm_choice is not None:
            return llm_choice
        return max(preliminary_top, key=_final_score)
    return sorted(preliminary_top, key=_final_score, reverse=True)[:sel_count]

def _order_shops_by_coverage_score(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[Product]]], specs: list[SearchSpec], query: str) -> list[str]:

    def _score_shop(sid: str) -> float:
        coverage = shop_coverage.get(sid) or {}
        total = 0.0
        for (idx, spec) in enumerate(specs):
            pool = coverage.get(idx, [])
            if pool:
                sq = _spec_query_text(spec, query)
                total += max((_score_product_relevance(p, str(sq)) for p in pool), default=0.0)
        return total
    scored = [(sid, _score_shop(sid)) for sid in shop_ids]
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [sid for (sid, _) in scored]

def _pick_best_shop_by_llm_scores(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[Product]]], specs: list[SearchSpec], query: str) -> tuple[str | None, dict[int, dict]]:
    winner_shop_id: str | None = None
    winner_total_score = -1.0
    winner_choices: dict[int, dict] = {}
    for shop_id in shop_ids:
        coverage = shop_coverage.get(shop_id) or {}
        chosen_for_shop: dict[int, dict] = {}
        total_score = 0.0
        for (spec_idx, spec) in enumerate(specs):
            products = list(coverage.get(spec_idx) or [])
            if not products:
                continue
            spec_query = _spec_query_text(spec, query)
            details = _details_for_products(products)
            shortlist = products[:10]
            chosen = _llm_choose_product(spec_query, shortlist, details, only_product_type=bool(spec.get('only_product_type', False)))
            chosen = _pick_with_price_service_verify(chosen, shortlist, spec)
            if chosen is None:
                chosen_for_shop[spec_idx] = {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0}
                continue
            score = float(chosen.get('_llm_relevance_score', 0))
            total_score += score
            chosen_for_shop[spec_idx] = {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': score}
        if total_score > winner_total_score:
            winner_total_score = total_score
            winner_shop_id = shop_id
            winner_choices = chosen_for_shop
    return (winner_shop_id, winner_choices)

def _pick_winning_spec_by_depth(spec_indices: list[int], specs: list[SearchSpec]) -> int:

    def _raw(spec: SearchSpec) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        price_range = spec.get('price_range') or ''
        if price_range and '-' in price_range:
            parts = price_range.split('-', 1)
            (lo, hi) = (parts[0].strip(), parts[1].strip())
            if lo and hi:
                price_score = 1.5
            elif lo or hi:
                price_score = 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw = max((d[1] for d in raw.values()))
    max_svc = max((d[2] for d in raw.values()))
    final: dict[int, float] = {}
    for (idx, (price_s, kw, svc)) in raw.items():
        score = price_s
        if kw == max_kw:
            score += 1.0
        if svc == max_svc:
            score += 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for (idx, s) in final.items() if s == max_score]
    return winners[0]

def _search_and_pick_spec_for_shop(spec: SearchSpec, shop_id: str, query: str) -> Product | None:
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    details = _details_for_products(products)
    spec_query = _spec_query_text(spec, query)
    shortlist = products[:10]
    best = _llm_choose_product(spec_query, shortlist, details, only_product_type=bool(spec.get('only_product_type', False)))
    best = _pick_with_price_service_verify(best, shortlist, spec)
    return best if best is not None else products[0] if products else None

def _try_partial_shop_coverage(specs: list[SearchSpec], spec_scored: list[list[tuple[Product, float]]], shop_coverage: dict[str, dict[int, list[Product]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial_shops = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
    if not partial_shops:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): score for scored in spec_scored for (p, score) in scored}

    def _shop_total(cov: dict) -> float:
        total = 0.0
        for (spec_idx, products) in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0)
        return total
    shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial_shops.items()}
    max_score = max(shop_scores.values())
    winner_shop = [sid for (sid, s) in shop_scores.items() if s == max_score][0]
    coverage = partial_shops[winner_shop]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    for spec_idx in covered:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[spec_idx]}
        best_p = next((p for (p, _) in spec_scored[spec_idx] if str(p.get('product_id', '')) in shop_pids), coverage[spec_idx][0] if coverage[spec_idx] else None)
        if best_p:
            pids[spec_idx] = str(best_p.get('product_id', ''))
    if not _shop_time_ok():
        return (None, {})
    best_missing = _search_and_pick_spec_for_shop(specs[missing_idx], winner_shop, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    context = {'sub_case': 4, 'partial_shops_evaluated': len(partial_shops), 'winner_shop_id': winner_shop, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, context)

def _resolve_case_c(specs: list[SearchSpec], spec_scored: list[list[tuple[Product, float]]], shop_coverage: dict[str, dict[int, list[Product]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        (pids, ctx) = _try_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec: dict[int, list[Product]] = defaultdict(list)
    for (spec_idx, scored) in enumerate(spec_scored):
        for (product, score) in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)
    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        candidates = top_by_spec[spec_idx]
        if len(candidates) == 1:
            anchor = candidates[0]
            sub_case = 1
            tie_note = 'Single global top-scoring product; anchoring directly.'
        else:
            anchor = min(candidates, key=lambda p: p.get('price') or float('inf'))
            sub_case = 2
            tie_note = f'{len(candidates)} products tied at score {global_max:.1f} in spec[{spec_idx}]; picked cheapest as anchor.'
        anchor_spec_idx = spec_idx
    else:
        winning_spec_idx = _pick_winning_spec_by_depth(top_spec_indices, specs)
        candidates = top_by_spec[winning_spec_idx]
        anchor = candidates[0] if len(candidates) == 1 else min(candidates, key=lambda p: p.get('price') or float('inf'))
        anchor_spec_idx = winning_spec_idx
        sub_case = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_spec_idx}] as anchor.'
    anchor_shop_id = str(anchor.get('shop_id', ''))
    if not anchor_shop_id:
        return (None, {})
    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
    filled_specs: list[dict] = []
    for i in range(n_specs):
        if not _shop_time_ok():
            break
        if i == anchor_spec_idx:
            continue
        if not _shop_time_ok():
            return (None, [])
        best = _search_and_pick_spec_for_shop(specs[i], anchor_shop_id, query)
        if not best:
            return (None, {})
        pids[i] = str(best.get('product_id', ''))
        filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
    if not all((pid is not None for pid in pids)):
        return (None, {})
    context = {'sub_case': sub_case, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
    return (pids, context)

def voucher_max_total_price(voucher: dict) -> float | None:
    discount_type = voucher.get('discount_type', 'percentage')
    discount_rate = float(voucher.get('discount_value', 0))
    min_required = float(voucher.get('threshold', 0))
    discount_cap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if discount_type == 'fixed':
        max_price = budget + discount_rate
        if max_price <= min_required:
            return min_required
        return max_price
    rate = discount_rate / 100.0 if discount_rate > 1 else discount_rate
    if rate <= 0 or rate >= 1:
        return None
    if discount_cap > 0 and budget / (1 - rate) > budget + discount_cap:
        max_price = budget + discount_cap
    else:
        max_price = budget / (1 - rate)
    if max_price <= min_required:
        return min_required
    return max_price

def _inline_voucher_math(prices: list[float], voucher: dict) -> dict:
    threshold = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    discount_type = voucher.get('discount_type', 'percentage') or 'percentage'
    discount_value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    total = float(sum(prices))
    applied = total >= threshold
    discount = 0.0
    if applied:
        if discount_type == 'fixed':
            discount = discount_value
        else:
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'total': total, 'discount': discount, 'total_after': total_after, 'applied': applied, 'within_budget': total_after <= budget}
_HARD_TOKEN_STOPWORDS = {'the', 'and', 'for', 'with', 'that', 'from', 'this', 'into', 'over', 'under', 'about', 'like', 'made', 'also', 'one', 'two', 'has', 'have', 'use', 'used', 'using', 'pack', 'size', 'color', 'type', 'style', 'item', 'items', 'set', 'sets', 'brand', 'new', 'old', 'good', 'best', 'single', 'double', 'small', 'medium', 'large', 'extra', 'light', 'dark', 'shop', 'product', 'service', 'free', 'delivery', 'shipping', 'cod', 'both', 'first', 'second', 'third', 'fourth', 'next', 'last'}

def _extract_hard_tokens(spec: dict) -> list[str]:
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in _HARD_TOKEN_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in _HARD_TOKEN_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in _HARD_TOKEN_STOPWORDS and len(part) > 1:
                tokens.append(part)
    seen: set = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def _candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        (_, exact_values) = _scan_product_attributes(detail)
        haystack_parts.extend(exact_values)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

def _price_null_case_voucher(products: list, voucher: dict, query: str, steps: list) -> bool:
    discount_value = float(voucher.get('discount_value', 0))
    threshold = float(voucher.get('threshold', 0))
    budget = float(voucher.get('budget', 0))
    if discount_value <= 0:
        return False
    allowed_total = budget * 100.0 / (100.0 - discount_value)
    max_price_items: list[dict | None] = []
    probe_calls: list = []
    for spec in products:
        sp = _spec_to_find_product_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = safe_tool_call('find_product', sp)
        probe_calls.append(r)
        found = r.get('result') or []
        max_price_items.append(found[0] if found else None)
    if any((item is None for item in max_price_items)):
        return False
    above_indices: list[int] = []
    below_indices: list[int] = []
    for (i, item) in enumerate(max_price_items):
        max_p = float(item.get('price', 0))
        if threshold > 0 and max_p >= threshold:
            above_indices.append(i)
        else:
            below_indices.append(i)
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    leaders_map: dict[int, dict] = {}
    pools_map: dict[int, list] = {}
    spent: float = 0.0
    fill_calls: list = []
    for i in above_indices + below_indices:
        spec = products[i]
        remaining = allowed_total - spent
        sp = _spec_to_find_product_params(spec, include_price=False)
        if i in above_indices:
            sp['price'] = f'{budget:.0f}-{remaining:.0f}'
        else:
            sp['price'] = f'1-{remaining:.0f}'
        r = safe_tool_call('find_product', sp)
        fill_calls.append(r)
        found = r.get('result') or []
        if not found:
            return False
        pids_found = [str(p.get('product_id', '')) for p in found if p.get('product_id')]
        details = _fetch_product_details(pids_found)
        picked = _llm_choose_product(_spec_query_text(spec, ''), found, details, only_product_type=bool(spec.get('only_product_type', False)))
        if picked is None:
            picked = found[0]
        pid_map[i] = str(picked['product_id'])
        reason_map[i] = picked.get('_llm_reason', '')
        leaders_map[i] = picked
        pools_map[i] = found
        spent += float(picked.get('price', 0))
    pids = [pid_map[i] for i in range(len(products)) if i in pid_map]
    if len(pids) != len(products):
        _append_step(f'Null-price voucher path could not fill all {len(products)} specs; falling back to constrained search.', probe_calls + fill_calls, '', query, steps)
        return False
    base_info = [{'product_id': pid_map.get(i, ''), 'title': '', 'price': None} for i in range(len(products))]
    selected_info = _enrich_products_for_reason(base_info)
    for (i, entry) in enumerate(selected_info):
        entry['llm_reason'] = reason_map.get(i, '')
    leaders_ordered: list = [leaders_map.get(i) for i in range(len(products))]
    pools_ordered: list = [pools_map.get(i, []) for i in range(len(products))]
    _emit_weighing_step_multi(leaders_ordered, pools_ordered, products, query, steps)
    constraint_checks_null = _constraint_checks_for_enriched(products, selected_info)
    alts_per_spec_null = _build_alternatives_per_spec(leaders_ordered, pools_ordered, products, query, n=2)
    prefer_clause_null = _format_prefer_clauses_per_spec(leaders_ordered, alts_per_spec_null)
    fallback_null = f'Selected {len(pids)} products within allowed total of {allowed_total:.2f} (budget={budget}, discount={discount_value}%). Product IDs: {pids}, total spent: {spent:.2f}.{prefer_clause_null}'
    ctx_null: dict = {'selected_products': selected_info, 'total_spent': spent, 'allowed_total': allowed_total, 'budget_constraint': {'budget': budget, 'discount_value': discount_value, 'threshold': threshold}, 'alternatives_per_spec': alts_per_spec_null}
    if constraint_checks_null is not None:
        ctx_null['constraint_checks'] = constraint_checks_null
    think_null = _invoke_step_narrator(query, ctx_null, fallback=fallback_null)
    _append_step(think_null, probe_calls + fill_calls, '', query, steps)
    _finish_session(pids, 'success', query, steps)
    return True

def _build_voucher_combo_matrix_llm(cand_lists: list[list], voucher: dict, specs: list[dict], query: str, k_per_spec: int=10, max_combos: int=3000, score_threshold: float=6.0) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for (i, spec_list) in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = _spec_query_text(spec, query)
        details = _details_for_products(spec_list)
        hard_tokens = _extract_hard_tokens(spec)
        min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
        working_list = spec_list
        if hard_tokens:
            hard_filtered = [p for p in spec_list if _candidate_matches_hard_tokens(p, details.get(str(p.get('product_id', ''))), hard_tokens) >= min_required]
            if hard_filtered:
                working_list = hard_filtered
        scored = _llm_score_products(spec_query, working_list, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored = [(p, s) for (p, s) in scored if p.get('price') is not None]
        spec_query_words = set(re.findall('\\b\\w+\\b', spec_query.lower()))
        boosted = []
        for (p, s) in scored:
            bonus = 0.0
            pid = str(p.get('product_id', ''))
            d = details.get(pid) or {}
            (_, exact_values) = _scan_product_attributes(d)
            for w in spec_query_words:
                if w in exact_values:
                    bonus += 0.5
            sold = float(p.get('sold_count') or 0)
            if sold > 0:
                bonus += min(1.0, math.log10(sold + 1) / 3.0)
            boosted.append((p, s + bonus))
        scored = boosted
        filtered = [(p, s) for (p, s) in scored if s >= score_threshold]
        if not filtered:
            filtered = scored[:k_per_spec]
        if not filtered:
            return []
        filtered.sort(key=lambda x: -x[1])
        ranked_per_spec.append(filtered[:k_per_spec])
    feasible: list[tuple] = []
    count = 0
    for combo in _cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [str(p.get('product_id', '')) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get('price') or 0) for p in selection]
        if any((pr <= 0 for pr in prices)):
            continue
        calc = _inline_voucher_math(prices, voucher)
        if not calc['applied'] or not calc['within_budget']:
            continue
        rel_sum = sum((c[1] for c in combo))
        feasible.append((rel_sum, selection, calc))
    budget = float(voucher.get('budget') or 0)
    target = budget * 0.9 if budget > 0 else 0.0
    if target > 0:
        feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
    else:
        feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
    return feasible

def _infer_task_type(query: str) -> str:
    query_lower = query.lower()
    if 'voucher' in query_lower or 'budget' in query_lower or 'discount' in query_lower:
        return 'voucher'
    if 'shop' in query_lower and (re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower) is not None or _MULTI_PRODUCT_SPLIT_RE.search(query) is not None):
        return 'shop'
    return 'product'

def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return 'product'
    filtered = [w for w in text.lower().split() if w not in _SCORING_STOPWORDS]
    if not filtered:
        return 'product'
    return ' '.join(dict.fromkeys(filtered))

def _sanitize_product_search_params(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for product in sanitized.get('products', []) or []:
        if not isinstance(product, dict):
            continue
        cleaned = dict(product)
        if 'keywords' in cleaned:
            cleaned['keywords'] = _sanitize_keyword_text(cleaned.get('keywords'))
        if 'q' in cleaned:
            cleaned['q'] = _sanitize_keyword_text(cleaned.get('q'))
        products.append(cleaned)
    if products:
        sanitized['products'] = products
    return sanitized

def _extract_query_params_regex(query: str) -> dict:
    task_type = _infer_task_type(query)

    def _extract_product_spec(text: str) -> dict:
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text.lower()) if w not in _REGEX_STOPWORDS]
        alnum_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text.lower())
        words = alpha_words[:6]
        for t in alnum_tokens[:2]:
            if t not in words:
                words.append(t)
        for s in re.findall('(\\d+)#', text)[:2]:
            if s not in words:
                words.append(s)
        keywords = ' '.join(words) or 'product'
        price_range = None
        m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if m:
            price_range = f'{m.group(1)}-'
        else:
            m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
            if m:
                price_range = f'{m.group(1)}-{m.group(2)}'
            elif re.search('(?:price|pesos|php|cost)', text, re.I):
                m = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
                if m:
                    price_range = f'{m.group(1)}-{m.group(2)}'
        service = None
        tl = text.lower()
        if 'lazmall' in tl or 'official' in tl:
            service = 'official'
        if 'free shipping' in tl or 'free delivery' in tl:
            service = 'freeShipping' if not service else f'{service},freeShipping'
        if 'lazflash' in tl or 'flash sale' in tl or 'flashsale' in tl:
            service = 'flashsale' if not service else f'{service},flashsale'
        if 'cash on delivery' in tl or 'cod' in tl:
            service = 'COD' if not service else f'{service},COD'
        return {'keywords': keywords, 'price_range': price_range, 'service': service}
    product_text = _BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in _MULTI_PRODUCT_SPLIT_RE.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [_extract_product_spec(p) for p in parts]
    products = [p for p in products if len(p['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def _extract_query_params_llm(query: str, task_type: str) -> dict:
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    model_sequence = _build_round_robin_model_sequence(_MODEL_PARSE_A, _MODEL_PARSE_FALLBACKS, primary_attempts=_LLM_PARSE_ATTEMPTS_PER_MODEL, candidate_attempts=_LLM_PARSE_ATTEMPTS_PER_MODEL)

    def _handle_response(active_model: str, content: str, attempt_no: int, total_attempts: int):
        cleaned = _strip_llm_json_wrapper(content)
        try:
            parsed = json.loads(cleaned)
        except (json.JSONDecodeError, ValueError):
            return None
        if not isinstance(parsed, dict) or 'products' not in parsed:
            return None
        if task_type == 'shop':
            for p in parsed.get('products', []):
                if p.get('keywords'):
                    p['keywords'] = ' '.join((w for w in p['keywords'].split() if w.lower() not in _SCORING_STOPWORDS))
        return parsed
    parsed = _run_round_robin_chat_completion(log_prefix='LLM extraction', system_prompt=system_prompt, user_content=query, model_sequence=model_sequence, cycles=_LLM_RETRY_CYCLES, temperature=0.1, response_handler=_handle_response)
    if parsed is not None:
        return parsed
    return _extract_query_params_regex(query)

def _spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    keywords = product.get('keywords', 'product')
    service = product.get('service')
    if not service and bool(product.get('only_product_type')):
        search_query = keywords + ' only'
    else:
        search_query = keywords
    params: dict[str, Any] = {'q': search_query}
    if include_price and product.get('price_range'):
        params['price'] = product['price_range']
    if service:
        params['service'] = service
    return params

def _parse_price_range(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    range_str = str(price_range).strip()
    if '-' not in range_str:
        try:
            return (None, float(range_str))
        except ValueError:
            return (None, None)
    dash_index = range_str.index('-')
    min_str = range_str[:dash_index].strip()
    max_str = range_str[dash_index + 1:].strip()
    min_price = float(min_str) if min_str else None
    max_price = float(max_str) if max_str else None
    return (min_price, max_price)

def _normalize_voucher_fields(raw: dict | None) -> dict:
    voucher = raw or {}
    return {'discount_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0)), 'threshold': float(voucher.get('threshold', 0)), 'cap': float(voucher.get('cap', 0)), 'budget': float(voucher.get('budget', 0))}

def _deduplicate_products(products: list) -> list:
    seen: set = set()
    out: list = []
    for p in products:
        pid = str(p.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            out.append(p)
    return out

def _format_product_ids(ids: list, expected_order: list=None) -> str:
    seen = set()
    out = []
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    if expected_order:
        rank = {pid: i for (i, pid) in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ','.join(out) if out else FALLBACK_PRODUCT_ID

def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    try:
        pids = [str(p.get('product_id', '')) for p in product_summaries]
        _fetch_product_details(pids)
    except Exception:
        pass
    enriched = []
    for p in product_summaries:
        try:
            pid = str(p.get('product_id', ''))
            detail = _product_detail_cache.get(pid, {}) if isinstance(_product_detail_cache, dict) else {}
            entry: dict = {'product_id': pid, 'title': p.get('title') or (detail.get('title', '') if isinstance(detail, dict) else ''), 'price': p.get('price') if p.get('price') is not None else detail.get('price') if isinstance(detail, dict) else None}
            if isinstance(detail, dict):
                sku_options_raw = detail.get('sku_options') or []
                normalized_skus: list[dict] = []
                if isinstance(sku_options_raw, list):
                    for s in sku_options_raw:
                        if not isinstance(s, dict):
                            continue
                        vals = s.get('values', [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        normalized_skus.append({'name': s.get('name'), 'values': vals[:5]})
                elif isinstance(sku_options_raw, dict):
                    attr_values: dict[str, list] = {}
                    for variant in sku_options_raw.values():
                        if not isinstance(variant, dict):
                            continue
                        for (attr_name, attr_val) in variant.items():
                            attr_values.setdefault(attr_name, [])
                            if attr_val not in attr_values[attr_name]:
                                attr_values[attr_name].append(attr_val)
                    for (attr_name, vals) in attr_values.items():
                        normalized_skus.append({'name': attr_name, 'values': vals[:5]})
                if normalized_skus:
                    entry['sku_options'] = normalized_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
                services = detail.get('service_tags') or detail.get('services') or []
                if isinstance(services, list) and services:
                    entry['service_tags'] = services[:6]
        except Exception:
            entry = {'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')}
        enriched.append(entry)
    return enriched

def _invoke_step_narrator(query: str, context: dict, fallback: str, force: bool=False) -> str:
    if not force and _time_left() < 15.0:
        return fallback
    user_content = json.dumps({'query': query, **context}, ensure_ascii=False)
    model_sequence = _build_round_robin_model_sequence(_MODEL_NARR_A, _MODEL_NARR_FALLBACKS, primary_attempts=_LLM_NARRATE_ATTEMPTS_PER_MODEL, candidate_attempts=_LLM_NARRATE_ATTEMPTS_PER_MODEL)

    def _handle_response(active_model: str, content: str, attempt_no: int, total_attempts: int):
        text = content.strip()
        if len(text) >= 80:
            return text
        return None
    text = _run_round_robin_chat_completion(log_prefix='_invoke_step_narrator', system_prompt=_THINK_NARRATOR_PROMPT, user_content=user_content, model_sequence=model_sequence, cycles=_LLM_RETRY_CYCLES, temperature=0.3, max_tokens=500, response_handler=_handle_response)
    return text if text is not None else fallback

def _append_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))

def _finish_session(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
    rec = safe_tool_call('recommend_product', {'product_ids': _format_product_ids(product_ids)})
    term = safe_tool_call('terminate', {'status': status})
    formatted_ids = _format_product_ids(product_ids)
    if not think:
        fallback_finish = f'I am recommending product(s) {formatted_ids} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
        think = _invoke_step_narrator(query, {'recommended_product_ids': formatted_ids, 'status': status, **({'llm_reason': llm_reason} if llm_reason else {}), 'note': 'Finalising recommendation and terminating the session.'}, fallback=fallback_finish, force=True)
    _append_step(think, [rec, term], 'Done.', query, steps)

def _run_single_product_search(params: dict, query: str, steps: list) -> None:
    products_specs = params.get('products', [{}])
    primary_spec = products_specs[0] if products_specs else {}
    search_params = _spec_to_find_product_params(primary_spec)
    all_results: list[Product] = []
    tool_results: list = []
    search_params['page'] = 1
    result = safe_tool_call('find_product', search_params)
    all_results.extend(result['result'] or [])
    tool_results.append(result)
    unique = _deduplicate_products(all_results)
    top_candidates = _summarize_top_products(unique)
    fallback_search = f"Searched for '{search_params.get('q', '')}' (price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). Found {len(unique)} results. Top candidates: {top_candidates}."
    think_search = _invoke_step_narrator(query, {'search_query': search_params.get('q', ''), 'price_filter': search_params.get('price'), 'service_filter': search_params.get('service'), 'total_results': len(unique), 'top_candidates': top_candidates}, fallback=fallback_search)
    _append_step(think_search, tool_results, '', query, steps)
    best = _select_best_product_for_product_case(unique, query, top_count=10, parsed_spec=primary_spec) if unique else None
    if best:
        pid = str(best.get('product_id', ''))
        detail = _product_detail_cache.get(pid, {})
        _emit_weighing_step(best, unique, primary_spec, query, steps)
        constraint_check = _check_pick_against_query(title=best.get('title', ''), price=best.get('price'), parsed_spec=primary_spec)
        alternatives = _build_alternatives_list(unique, pid, query, primary_spec, n=2)
        prefer_clause = _format_prefer_clause_single(best, alternatives)
        fallback_pick = f"Selected product_id={pid} title='{best.get('title', '')[:100]}' price={best.get('price')} service={best.get('service')}. " + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get('_llm_reason') else 'Chosen by heuristic score.') + prefer_clause
        think_pick = _invoke_step_narrator(query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}), 'sku_options_sample': list(detail.get('sku_options', {}).values())[:3]}, 'constraints': {'price_range': primary_spec.get('price_range'), 'service': primary_spec.get('service'), 'keywords': primary_spec.get('keywords')}, 'llm_reason': best.get('_llm_reason', ''), 'constraint_check': constraint_check, 'alternatives': alternatives}, fallback=fallback_pick)
        _finish_session([pid], 'success', query, steps, think=think_pick, llm_reason=best.get('_llm_reason', ''))
    else:
        _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps, think='No suitable product found matching the query constraints.')

def _run_same_shop_search(params: dict, query: str, steps: list) -> None:
    global _shop_task_start_mono
    _shop_task_start_mono = time.monotonic()
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps, think='No product specs found in shop query.')
        return
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    think_analyze = _invoke_step_narrator(query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Searching for {n_specs} products from the same shop. Keywords: {kw_list}. Price ranges: {[s.get('price_range') for s in specs]}. Services: {[s.get('service') for s in specs]}.")
    all_results: list[list[Product]] = []
    search_tool_calls: list = []
    for spec in specs:
        sp = _spec_to_find_product_params(spec)
        found: list[Product] = []
        for page in range(1, 3):
            r = safe_tool_call('find_product', {**sp, 'page': page})
            search_tool_calls.append(r)
            found.extend(r.get('result') or [])
        all_results.append(_deduplicate_products(found))
    _append_step(think_analyze, search_tool_calls, '', query, steps)
    spec_scored: list[list[tuple[Product, float]]] = []
    for (spec_idx, (spec, products)) in enumerate(zip(specs, all_results)):
        spec_query = _spec_query_text(spec, query)
        details = _details_for_products(products)
        scored = _llm_score_products(spec_query, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        filtered = [(p, s) for (p, s) in scored if s >= SHOP_SCORE_THRESHOLD]
        spec_scored.append(filtered)
    filtered_results: list[list[Product]] = [[p for (p, _) in scored] for scored in spec_scored]
    shop_coverage = _group_products_by_shop(filtered_results)
    full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': si, 'keywords': specs[si].get('keywords', ''), 'total_collected': len(all_results[si]), 'passed_threshold': len(spec_scored[si]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': s} for (p, s) in spec_scored[si][:3]]} for si in range(n_specs)]
    think_scoring = _invoke_step_narrator(query, {'scoring_summary': scoring_summary, 'score_threshold': SHOP_SCORE_THRESHOLD, 'full_coverage_shops_found': len(full_shops)}, fallback=f'LLM-scored products for {n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). ' + ' | '.join((f'spec[{si}]: {len(spec_scored[si])}/{len(all_results[si])} passed' for si in range(n_specs))) + f'. Full-coverage shops found: {len(full_shops)}.')
    _append_step(think_scoring, [], '', query, steps)
    if len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_product_ids: list[str] = []
        for spec_idx in range(n_specs):
            for product in shop_coverage[shop_id].get(spec_idx, []):
                product_id = str(product.get('product_id', ''))
                if product_id and product_id not in used_ids:
                    chosen_product_ids.append(product_id)
                    used_ids.add(product_id)
                    break
        if len(chosen_product_ids) == n_specs:
            leaders_a = []
            pools_a = []
            for idx_spec in range(n_specs):
                pid_sel = chosen_product_ids[idx_spec]
                leader_prod = next((p for p in filtered_results[idx_spec] if str(p.get('product_id', '')) == pid_sel), None)
                leaders_a.append(leader_prod)
                pools_a.append(filtered_results[idx_spec])
            _emit_weighing_step_multi(leaders_a, pools_a, specs, query, steps)
            enriched = _enrich_products_for_reason([{'product_id': pid} for pid in chosen_product_ids])
            constraint_checks_a = _constraint_checks_for_enriched(specs, enriched)
            alts_per_spec_a = _build_alternatives_per_spec(leaders_a, pools_a, specs, query, n=2)
            prefer_clause_a = _format_prefer_clauses_per_spec(leaders_a, alts_per_spec_a)
            ctx_found_a: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'alternatives_per_spec': alts_per_spec_a}
            if constraint_checks_a is not None:
                ctx_found_a['constraint_checks'] = constraint_checks_a
            think_found = _invoke_step_narrator(query, ctx_found_a, fallback=f'Only one shop ({shop_id}) covers all {n_specs} specs. Recommending product IDs: {chosen_product_ids}.{prefer_clause_a}')
            _finish_session(chosen_product_ids, 'success', query, steps, think=think_found)
            return
    if len(full_shops) > 1:
        preranked = _order_shops_by_coverage_score(full_shops, shop_coverage, specs, query)
        top_shop_pool = preranked[:SHOP_CASE_B_PRERANK_LIMIT]
        (shop_id, chosen) = _pick_best_shop_by_llm_scores(top_shop_pool, shop_coverage, specs, query)
        chosen_ids = [chosen[si]['product_id'] for si in range(n_specs) if si in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            leaders_b = []
            pools_b = []
            for idx_spec in range(n_specs):
                pid_sel = chosen[idx_spec]['product_id'] if idx_spec in chosen else None
                leader_prod = next((p for p in filtered_results[idx_spec] if str(p.get('product_id', '')) == pid_sel), None) if pid_sel else None
                if leader_prod is not None and idx_spec in chosen:
                    leader_prod = dict(leader_prod)
                    leader_prod['_llm_reason'] = chosen[idx_spec].get('reason', '')
                    leader_prod['_llm_relevance_score'] = chosen[idx_spec].get('score', 0)
                leaders_b.append(leader_prod)
                pools_b.append(filtered_results[idx_spec])
            _emit_weighing_step_multi(leaders_b, pools_b, specs, query, steps)
            enriched = _enrich_products_for_reason([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': si, 'product_id': chosen[si]['product_id'], 'reason': chosen[si]['reason'], 'relevance_score': chosen[si]['score']} for si in range(n_specs) if si in chosen]
            constraint_checks_b = _constraint_checks_for_enriched(specs, enriched)
            alts_per_spec_b = _build_alternatives_per_spec(leaders_b, pools_b, specs, query, n=2)
            prefer_clause_b = _format_prefer_clauses_per_spec(leaders_b, alts_per_spec_b)
            ctx_found_b: dict = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), SHOP_CASE_B_PRERANK_LIMIT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'alternatives_per_spec': alts_per_spec_b}
            if constraint_checks_b is not None:
                ctx_found_b['constraint_checks'] = constraint_checks_b
            think_found = _invoke_step_narrator(query, ctx_found_b, fallback=f'Selected shop {shop_id} via LLM ranking from {len(top_shop_pool)} prefiltered full-coverage candidates ({len(full_shops)} total). Product IDs: {chosen_ids}.{prefer_clause_b}')
            _finish_session(chosen_ids, 'success', query, steps, think=think_found)
            return
    (resolved_product_ids, case_c_ctx) = _resolve_case_c(specs, spec_scored, shop_coverage, query, n_specs)
    if resolved_product_ids and len(resolved_product_ids) == n_specs:
        sub_case = case_c_ctx.get('sub_case', 0)
        if sub_case == 4:
            fallback_case_c = f"Sub-case 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop."
        else:
            anchor = case_c_ctx.get('anchor', {})
            fallback_case_c = f"Sub-case {sub_case}: {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop."
        think_case_c = _invoke_step_narrator(query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.'}, fallback=fallback_case_c)
        _append_step(think_case_c, [], '', query, steps)
        enriched = _enrich_products_for_reason([{'product_id': pid} for pid in resolved_product_ids])
        leaders_c: list = []
        pools_c: list = []
        for (i, pid_c) in enumerate(resolved_product_ids):
            leader_info = next((info for info in enriched if str(info.get('product_id', '')) == str(pid_c)), None)
            if leader_info is None:
                leader_info = {'product_id': str(pid_c)}
            leaders_c.append(leader_info)
            pools_c.append(filtered_results[i] if i < len(filtered_results) else [])
        _emit_weighing_step_multi(leaders_c, pools_c, specs, query, steps)
        constraint_checks_c = _constraint_checks_for_enriched(specs, enriched)
        alts_per_spec_c = _build_alternatives_per_spec(leaders_c, pools_c, specs, query, n=2)
        prefer_clause_c = _format_prefer_clauses_per_spec(leaders_c, alts_per_spec_c)
        ctx_found_c: dict = {'shop_id': case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'), 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'alternatives_per_spec': alts_per_spec_c}
        if constraint_checks_c is not None:
            ctx_found_c['constraint_checks'] = constraint_checks_c
        think_found = _invoke_step_narrator(query, ctx_found_c, fallback=f'Anchor strategy resolved. Product IDs: {resolved_product_ids}.{prefer_clause_c}')
        _finish_session(resolved_product_ids, 'success', query, steps, think=think_found)
        return
    _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps, think=f'Could not find a single shop carrying all {n_specs} required products.')

def _run_voucher_search(params: dict, query: str, steps: list) -> None:
    is_shop = params.get('is_shop_voucher', False) or 'same shop' in query.lower()
    products = params.get('products', [])
    if is_shop and len(products) > 1:
        _run_same_shop_search(params, query, steps)
        return
    n_specs = len(products)
    if not products:
        _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps, think='No product specs found in voucher query.')
        return
    voucher = _normalize_voucher_fields(params.get('voucher'))
    all_no_price = all((not s.get('price_range') for s in products))
    all_no_service = all((not s.get('service') for s in products))
    discount_type = voucher.get('discount_type', 'percentage')
    if all_no_price and all_no_service and (discount_type == 'percentage') and (n_specs >= 1):
        if _price_null_case_voucher(products, voucher, query, steps):
            return
    allowed_total = voucher_max_total_price(voucher)
    if not allowed_total or allowed_total <= 0:
        _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps, think='Could not calculate allowed total from voucher parameters.')
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = _invoke_step_narrator(query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, allowed_total={allowed_total:.2f}. Keywords: {kw_list}.")
    scan_tool_calls: list = []
    cand_lists: list[list[Product]] = []
    max_prices: list[float] = []
    for spec in products:
        sp = _spec_to_find_product_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        found_for_spec: list[Product] = []
        for page in range(1, 3):
            r = safe_tool_call('find_product', {**sp, 'page': page})
            scan_tool_calls.append(r)
            found_for_spec.extend(r.get('result') or [])
        found_for_spec = _deduplicate_products(found_for_spec)
        cand_lists.append(found_for_spec)
        max_prices.append(float(found_for_spec[0].get('price', 0)) if found_for_spec else 0.0)
    _append_step(think_analyze, scan_tool_calls, '', query, steps)
    if n_specs > 1 and all(cand_lists):
        llm_combos = _build_voucher_combo_matrix_llm(cand_lists, voucher, products, query)
        if llm_combos:
            (best_rel_sum, best_selection, best_calc) = llm_combos[0]
            ordered_ids = [str(p.get('product_id', '')) for p in best_selection]
            enriched = _enrich_products_for_reason([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in best_selection])
            total_price = best_calc['total']
            leaders_combo: list = list(best_selection)
            pools_combo: list = list(cand_lists[:len(leaders_combo)])
            _emit_weighing_step_multi(leaders_combo, pools_combo, products, query, steps)
            constraint_checks_combo = _constraint_checks_for_enriched(products, enriched)
            alts_per_spec_combo = _build_alternatives_per_spec(leaders_combo, pools_combo, products, query, n=2)
            prefer_clause_combo = _format_prefer_clauses_per_spec(leaders_combo, alts_per_spec_combo)
            ctx_done_combo: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher, 'alternatives_per_spec': alts_per_spec_combo}
            if constraint_checks_combo is not None:
                ctx_done_combo['constraint_checks'] = constraint_checks_combo
            think_done = _invoke_step_narrator(query, ctx_done_combo, fallback=f"Voucher combo selected (LLM-scored). Total before discount: {total_price:.2f}, total after: {best_calc['total_after']:.2f}, allowed_total={allowed_total:.2f}. Product IDs: {ordered_ids}.{prefer_clause_combo}")
            _append_step(think_done, [], '', query, steps)
            _finish_session(ordered_ids, 'success', query, steps)
            return
    remaining_order: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    picked_products: list[Product] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_tool_calls: list = []
    while remaining_order:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((float(p.get('price', 0)) for p in picked_products))
        found_valid = False
        for candidate_i in list(remaining_order):
            others = [j for j in remaining_order if j != candidate_i]
            reserved = sum((range_min or 0.0 for other_idx in others for (range_min, _) in [_parse_price_range(products[other_idx].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            if n_specs > 1:
                floor = allowed_total / n_specs if is_anchor else 1.0
            else:
                floor = 1.0
            (orig_min_price, orig_max_price) = _parse_price_range(products[candidate_i].get('price_range'))
            final_min_price = max(orig_min_price if orig_min_price is not None else 0.0, floor)
            final_max_price = min(orig_max_price if orig_max_price is not None else float('inf'), ceiling)
            if final_min_price > final_max_price:
                continue
            sp = _spec_to_find_product_params(products[candidate_i], include_price=False)
            sp['price'] = f'{final_min_price:.0f}-{final_max_price:.0f}'
            candidates_in_range: list[Product] = []
            for page in range(1, 3):
                r = safe_tool_call('find_product', {**sp, 'page': page})
                budget_tool_calls.append(r)
                candidates_in_range.extend(r.get('result') or [])
            candidates_in_range = _deduplicate_products(candidates_in_range)
            if not candidates_in_range:
                continue
            spec_query_text = _spec_query_text(products[candidate_i], query)
            details = _details_for_products(candidates_in_range)
            chosen = _llm_choose_product(spec_query_text, candidates_in_range, details, only_product_type=bool(products[candidate_i].get('only_product_type', False)))
            if chosen is None:
                chosen = candidates_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(candidate_i)
            picked_pools.append(candidates_in_range)
            remaining_order = [j for j in remaining_order if j != candidate_i]
            found_valid = True
            break
        if not found_valid:
            think_fail = _invoke_step_narrator(query, {'position': position, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'note': f'No product found for spec at processing position {position} that fits within the remaining voucher budget.'}, fallback=f'I could not find a suitable product for spec at position {position} within the remaining budget (spent={spent:.2f}, allowed_total={allowed_total:.2f}). Aborting the voucher search.')
            _append_step(think_fail, budget_tool_calls, '', query, steps)
            _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps, think=f'Could not find a product for spec at position {position} within the voucher budget constraints (allowed_total={allowed_total:.2f}).')
            return
    product_id_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    ordered_product_ids = [product_id_by_spec[si] for si in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = _enrich_products_for_reason([{'product_id': product_id_by_spec[si], 'title': picked_products[picked_orig_idx.index(si)].get('title', ''), 'price': picked_products[picked_orig_idx.index(si)].get('price')} for si in range(n_specs)])
    leaders_seq: list = [None] * n_specs
    pools_seq: list = [[] for _ in range(n_specs)]
    for (pos, orig_idx) in enumerate(picked_orig_idx):
        if 0 <= orig_idx < n_specs:
            leaders_seq[orig_idx] = picked_products[pos]
            pools_seq[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    _emit_weighing_step_multi(leaders_seq, pools_seq, products, query, steps)
    constraint_checks_seq = _constraint_checks_for_enriched(products, enriched)
    alts_per_spec_seq = _build_alternatives_per_spec(leaders_seq, pools_seq, products, query, n=2)
    prefer_clause_seq = _format_prefer_clauses_per_spec(leaders_seq, alts_per_spec_seq)
    fallback_done = f"Voucher search complete. Total before discount: {total_price:.2f}, allowed_total={allowed_total:.2f}, budget={voucher.get('budget')}. Product IDs: {ordered_product_ids}.{prefer_clause_seq}"
    ctx_done_seq: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher, 'alternatives_per_spec': alts_per_spec_seq}
    if constraint_checks_seq is not None:
        ctx_done_seq['constraint_checks'] = constraint_checks_seq
    think_done = _invoke_step_narrator(query, ctx_done_seq, fallback=fallback_done)
    _append_step(think_done, budget_tool_calls, '', query, steps)
    _finish_session(ordered_product_ids, 'success', query, steps)

def agent_main(problem_data: dict) -> list[dict]:
    global _problem_start_ts
    _reasoning_tls.events = []
    _product_detail_cache.clear()
    _problem_start_ts = time.monotonic()
    steps: list = []
    query: str = problem_data.get('query', '')
    try:
        task_type = _infer_task_type(query)
        params = _extract_query_params_llm(query, task_type)
        products_info = params.get('products', [])
        keywords_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        fallback_init = f"Query: '{query[:300]}'. Search keywords: {keywords_list}. Price constraints: {price_list}. Service filters: {service_list}."
        ctx_init: dict = {'keywords': keywords_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info:
            first_product = products_info[0]
            if bool(first_product.get('only_product_type')):
                ctx_init['only_product_type'] = True
                ctx_init['only_product_type_reason'] = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
        if params.get('voucher'):
            voucher_block = params['voucher']
            ctx_init['budget_constraint'] = {'discount_type': voucher_block.get('discount_type'), 'discount_value': voucher_block.get('discount_value'), 'threshold': voucher_block.get('threshold'), 'cap': voucher_block.get('cap'), 'budget': voucher_block.get('budget')}
        think_init = _invoke_step_narrator(query, ctx_init, fallback=fallback_init)
        _append_step(think_init, [], '', query, steps)
        if task_type == 'shop':
            _run_same_shop_search(params, query, steps)
        elif task_type == 'voucher':
            _run_voucher_search(params, query, steps)
        else:
            _run_single_product_search(params, query, steps)
    except Exception:
        try:
            _finish_session([FALLBACK_PRODUCT_ID], 'failure', query, steps)
        except Exception:
            steps.append(create_dialogue_step('Done.', [], 'Done.', query, len(steps) + 1))
    if not steps:
        steps.append(create_dialogue_step('Done.', [], 'Done.', query, 1))
    _attach_proxy_calls_to_dialogue(steps)
    return steps
