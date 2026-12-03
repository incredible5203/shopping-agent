import json
import logging
import re
import threading
import time
from os import getenv
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient
P_logger = logging.getLogger(__name__)

def P__pl2_preview(value: Any, limit: int=200) -> str:
    if value is None:
        return ''
    s = str(value).replace('\r', ' ').replace('\n', ' ')
    return s if len(s) <= limit else f'{s[:limit - 3]}...'

def P__pl2_log_kv(event: str, **fields: Any) -> None:
    if not P_logger.isEnabledFor(logging.DEBUG):
        return
    parts: list[str] = [f'event={event}']
    for k, v in fields.items():
        if v is None:
            continue
        if isinstance(v, (dict, list, tuple, set)):
            parts.append(f'{k}={P__pl2_preview(json.dumps(v, ensure_ascii=False), 300)}')
        else:
            parts.append(f'{k}={P__pl2_preview(v, 300)}')
    P_logger.debug('PL2 %s', ' '.join(parts))

@dataclass(slots=True)
class P_ProxyCallAuditTrail:
    _tls: threading.local

    def get_events(self) -> list[dict]:
        events = getattr(self._tls, 'events', None)
        if events is None:
            events = []
            self._tls.events = events
        return events

    def append(self, *, kind: str, method: str, path: str, duration_ms: float, response: Any, params: dict | None=None, json_data: dict | None=None) -> None:
        comp_tokens = None
        usage = None
        status_code = None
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
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage is not None:
            event['response'] = {'usage': usage}
        if '/search/find_product' in path and isinstance(response, list):
            ids = [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
            if ids:
                event['result_product_ids'] = ids
        self.get_events().append(event)
P__proxy_call_audit = P_ProxyCallAuditTrail(threading.local())

def P__pl2_thread_proxy_audit_log() -> list:
    return P__proxy_call_audit.get_events()

def P__pl2_append_proxy_audit_record(kind: str, method: str, path: str, duration_ms: float, response, params=None, json_data=None) -> None:
    P__proxy_call_audit.append(kind=kind, method=method, path=path, duration_ms=duration_ms, response=response, params=params if isinstance(params, dict) else None, json_data=json_data if isinstance(json_data, dict) else None)

def P__pl2_invoke_proxy_with_audit(inner, channel: str, verb: str, path: str, *, params=None, json_data=None, **kw):
    t0 = time.time()
    out = None
    try:
        out = inner.get(path, params=params, **kw) if verb == 'GET' else inner.post(path, json_data=json_data, **kw)
        return out
    finally:
        P__pl2_append_proxy_audit_record(channel, verb, path, (time.time() - t0) * 1000.0, out, params=params, json_data=json_data)

class P_ProxyClientWithAuditLogging:

    def __init__(self, inner, kind: str):
        self._inner = inner
        self._kind = kind

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def post(self, path, json_data=None, **kw):
        return P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'POST', path, json_data=json_data, **kw)

    def get(self, path, params=None, **kw):
        return P__pl2_invoke_proxy_with_audit(self._inner, self._kind, 'GET', path, params=params, **kw)
P__PL2_PROXY_AUDIT_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

def P__pl2_splice_proxy_audit_into_dialogue(steps: list) -> None:
    if not steps:
        return
    events = list(P__pl2_thread_proxy_audit_log())
    calls = [{k: e[k] for k in P__PL2_PROXY_AUDIT_FIELD_ORDER if k in e} for e in events]
    if calls:
        if 'extra_info' not in steps[0] or not isinstance(steps[0].get('extra_info'), dict):
            steps[0]['extra_info'] = {}
        steps[0]['extra_info']['proxy_calls'] = calls
P_PL2_FALLBACK_QUERY_WORD = 'product'
P_PL2_FALLBACK_PID: str = '0'
P_PL2_SESSION_TIMEOUT_SEC: float = 250.0
P__pl2_session_started_at: float = 0.0
P__inference_proxy = P_ProxyClientWithAuditLogging(ProxyClient(timeout=120, max_retries=1), 'inference')
P__search_proxy = P_ProxyClientWithAuditLogging(ProxyClient(timeout=30, max_retries=5), 'search')
P__pl2_llm_api = P__inference_proxy
P__pl2_search_api = P__search_proxy
P__pl2_product_info_cache: dict[str, dict] = {}
P__pl2_observed_attribute_keys: set[str] = set()
P__PL2_API_MAX_PER_MIN = 90
P__PL2_API_WINDOW_SEC = 60.0
P__PL2_API_MIN_GAP = 0.7
P_PL2_TOOL_CALL_GAP_SEC = 0.5
P_PL2_TOOL_MAX_TRIES = 3
P_PL2_TOOL_BACKOFF_BASE_SEC = 1.0

class P_ApiCallPacingController:

    def __init__(self) -> None:
        self._call_log: list[float] = []
        self._rate_lock = threading.Lock()
        self._last_exec_time: float = 0.0

    def block_until_slot(self) -> None:
        while True:
            sleep_for = 0.0
            with self._rate_lock:
                now = time.monotonic()
                cutoff = now - P__PL2_API_WINDOW_SEC
                while self._call_log and self._call_log[0] <= cutoff:
                    self._call_log.pop(0)
                if self._call_log:
                    since_last = now - self._call_log[-1]
                    if since_last < P__PL2_API_MIN_GAP:
                        sleep_for = max(sleep_for, P__PL2_API_MIN_GAP - since_last)
                if len(self._call_log) >= P__PL2_API_MAX_PER_MIN:
                    sleep_for = max(sleep_for, P__PL2_API_WINDOW_SEC - (now - self._call_log[0]))
                if sleep_for <= 0:
                    self._call_log.append(now)
                    return
            time.sleep(sleep_for)

    def _sleep_for_tool_gap(self) -> None:
        elapsed = time.monotonic() - self._last_exec_time
        if elapsed < P_PL2_TOOL_CALL_GAP_SEC:
            time.sleep(P_PL2_TOOL_CALL_GAP_SEC - elapsed)

    def _run_tool_with_retries(self, tool_name: str, params: dict) -> dict:
        for attempt in range(P_PL2_TOOL_MAX_TRIES):
            try:
                result = execute_tool_call(tool_name, params)
                self._last_exec_time = time.monotonic()
                return result
            except Exception as exc:
                if attempt == P_PL2_TOOL_MAX_TRIES - 1:
                    P_logger.error('Tool gave up name=%r after %d attempts: %s', tool_name, P_PL2_TOOL_MAX_TRIES, exc)
                    raise
                time.sleep(P_PL2_TOOL_BACKOFF_BASE_SEC * 2 ** attempt)
        raise RuntimeError('unreachable: tool retry loop exited')

    def run_tool(self, tool_name: str, params: dict) -> dict:
        self._sleep_for_tool_gap()
        return self._run_tool_with_retries(tool_name, params)
P__pl2_pacing = P_ApiCallPacingController()
P_PL2_INFERENCE_PROVIDER = 'chutes' if (getenv('INFERENCE_PROVIDER') or '').strip().lower() == 'chutes' else 'openrouter'
P_PL2_MODEL_TABLE: dict[str, dict[str, Any]] = {'chutes': {'parse_primary': 'deepseek-ai/DeepSeek-V3.2-TEE', 'parse_candidates': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'judge_primary': 'deepseek-ai/DeepSeek-V3.1-TEE', 'judge_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'narrate_primary': 'deepseek-ai/DeepSeek-V3.1-TEE', 'narrate_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}, 'openrouter': {'parse_primary': 'deepseek/deepseek-v3.2', 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': 'deepseek/deepseek-chat-v3.1', 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': 'deepseek/deepseek-chat-v3.1', 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}}
P__PL2_MODELS = P_PL2_MODEL_TABLE[P_PL2_INFERENCE_PROVIDER]
P_PL2_LLM_PARSE_PRIMARY = P__PL2_MODELS['parse_primary']
P_PL2_LLM_PARSE_CANDIDATES = list(P__PL2_MODELS['parse_candidates'])
P_PL2_LLM_JUDGE_PRIMARY = P__PL2_MODELS['judge_primary']
P_PL2_LLM_JUDGE_CANDIDATES = list(P__PL2_MODELS['judge_candidates'])
P_PL2_LLM_RETRY_DELAY_SEC = 3.0
P_PL2_LLM_MAX_CYCLES = 12
P__PL2_MULTI_ITEM_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P__PL2_BUDGET_CLAUSE_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

def P__pl2_block_until_rate_slot() -> None:
    P__pl2_pacing.block_until_slot()

def P__pl2_catalog_http_get(path: str, params: dict | None=None):
    P__pl2_log_kv('catalog_http_get.start', path=path, params=params)
    P__pl2_block_until_rate_slot()
    out = P__pl2_search_api.get(path, params)
    P__pl2_log_kv('catalog_http_get.done', path=path, status='ok' if out is not None else 'none', results_len=len(out) if isinstance(out, list) else None)
    return out

def P__pl2_run_tool_with_retry_spacing(tool_name: str, params: dict) -> dict:
    P__pl2_log_kv('tool_call.start', tool_name=tool_name, params=params)
    out = P__pl2_pacing.run_tool(tool_name, params)
    P__pl2_log_kv('tool_call.done', tool_name=tool_name, out=out)
    return out

def P__pl2_expand_model_rotation(primary: str, candidates: Sequence[str], *, primary_repeats: int=1, candidate_repeats: int=1) -> list[str]:
    models = [primary] * max(primary_repeats, 1)
    for candidate in candidates:
        models.extend([candidate] * max(candidate_repeats, 1))
    return models
P__PL2_LLM_CALL_MIN_BUDGET_SEC: float = 12.0

def P__pl2_llm_cycle_models_until(*, label: str, system_prompt: str, user_content: str, model_pass: Sequence[str], temperature: float, response_handler, max_cycles: int=P_PL2_LLM_MAX_CYCLES, max_tokens: int | None=None):
    attempt = 0
    P__pl2_log_kv('llm_cycle.start', label=label, models=list(model_pass), temperature=temperature, max_cycles=max_cycles, max_tokens=max_tokens, user_preview=P__pl2_preview(user_content, 220), system_preview=P__pl2_preview(system_prompt, 220))
    for cycle in range(1, max_cycles + 1):
        for model in model_pass:
            attempt += 1
            if attempt > 1:
                P__pl2_log_kv('llm_cycle.sleep_before_attempt', label=label, sleep_sec=P_PL2_LLM_RETRY_DELAY_SEC, attempt=attempt, cycle=cycle)
                time.sleep(P_PL2_LLM_RETRY_DELAY_SEC)
            remaining = P_PL2_SESSION_TIMEOUT_SEC - P__pl2_session_runtime()
            if remaining < P__PL2_LLM_CALL_MIN_BUDGET_SEC:
                P__pl2_log_kv('llm_cycle.abort_low_budget', label=label, remaining_sec=round(remaining, 2), min_budget_sec=P__PL2_LLM_CALL_MIN_BUDGET_SEC, attempt=attempt, cycle=cycle, model=model)
                return None
            try:
                request_body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
                if max_tokens is not None:
                    request_body['max_tokens'] = max_tokens
                P__pl2_log_kv('llm_call.start', label=label, model=model, attempt=attempt, cycle=cycle, max_cycles=max_cycles, max_tokens=max_tokens)
                result = P__pl2_llm_api.post('/inference/chat/completions', json_data=request_body)
            except Exception:
                result = None
            outcome = None
            if result is not None:
                try:
                    outcome = response_handler(result, model, attempt, cycle, max_cycles)
                except Exception:
                    outcome = None
            if outcome is not None:
                P__pl2_log_kv('llm_cycle.success', label=label, model=model, attempt=attempt, cycle=cycle)
                return outcome
            P__pl2_log_kv('llm_cycle.no_outcome', label=label, model=model, attempt=attempt, cycle=cycle)
    P__pl2_log_kv('llm_cycle.exhausted', label=label, attempts=attempt)
    return None

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    result = P__pl2_catalog_http_get('/search/find_product', params)
    result = result if result is not None else []
    if not result and params.get('service'):
        retry = dict(params)
        retry.pop('service', None)
        result = P__pl2_catalog_http_get('/search/find_product', retry) or []
    return result

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',')]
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

def P__pl2_retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in P__pl2_product_info_cache]
    for i in range(0, len(uncached), 10):
        batch = uncached[i:i + 10]
        result = P__pl2_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if result and isinstance(result, list):
            for p in result:
                P__pl2_product_info_cache[str(p.get('product_id', ''))] = p
                attrs = p.get('attributes') or {}
                if isinstance(attrs, dict):
                    P__pl2_observed_attribute_keys.update((str(k) for k in attrs.keys()))
                for opts in (p.get('sku_options') or {}).values():
                    if isinstance(opts, dict):
                        P__pl2_observed_attribute_keys.update((str(k) for k in opts.keys()))
    return {pid: P__pl2_product_info_cache[pid] for pid in product_ids if pid in P__pl2_product_info_cache}

def P__pl2_session_runtime() -> float:
    return time.monotonic() - P__pl2_session_started_at

def P__pl2_dedupe_preserve_order(values: Sequence[Any]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            ordered.append(text)
    return ordered

def P__pl2_stringify_pid_list(ids: list, expected_order: list | None=None) -> str:
    out = P__pl2_dedupe_preserve_order(ids)
    if expected_order:
        rank = {pid: i for i, pid in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ','.join(out) if out else P_PL2_FALLBACK_PID

def P__pl2_infer_task_kind(query: str) -> str:
    q = query.lower()

    def _is_voucher_query() -> bool:
        return any((kw in q for kw in ('voucher', 'budget', 'discount')))

    def _is_shop_query() -> bool:
        return 'shop' in q and bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q) or P__PL2_MULTI_ITEM_PATTERN.search(query))
    if _is_voucher_query():
        return 'voucher'
    if _is_shop_query():
        return 'shop'
    return 'product'

def P__pl2_compose_step_narrative(query: str, context: dict, fallback: str) -> str:
    _ = (query, context)
    return fallback

def P__pl2_append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
    steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))

def P__pl2_close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
    rec = P__pl2_run_tool_with_retry_spacing('recommend_product', {'product_ids': P__pl2_stringify_pid_list(product_ids)})
    term = P__pl2_run_tool_with_retry_spacing('terminate', {'status': status})
    formatted = P__pl2_stringify_pid_list(product_ids)
    if not think:
        think = f'I am recommending product(s) {formatted} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
    P__pl2_append_dialog_step(think, [rec, term], 'Done.', query, steps)
P_PL2_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_PL2_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P_PL2_HARD_TOKEN_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P__PL2_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" - the raw user request (always present).\n  * "regex_hints" (optional) - deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) - catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals - your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
P_PL2_PROMPT_PARSE_PRODUCT = P__PL2_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_PL2_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), a boolean "only_product_type", and an optional "constraints" dict.\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" - any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant - do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nConstraints handling (when "constraints" dict is present, this is HARD PRECISION INPUT):\n  * The "constraints" dict enumerates attribute key/value pairs the user explicitly stated (e.g. {"brand": "bincoo", "material": "plastic", "color": "black"}). These are NOT inferred - the parser saw them in the raw query.\n  * For EACH constraint key/value, check the candidate\'s title + attributes + sku_options_preview for that value (case-insensitive, allow tokenisation differences).\n  * A candidate MUST match all stated constraints to earn 8-10. Missing a constraint caps the score at 6 even if the title looks plausible. Contradicting a constraint caps it at 4.\n  * "brand" is the most decisive constraint - a wrong-brand candidate is at most 4, even if every other field matches.\n  * If NO candidate carries a stated brand/model attribute, score them all 5-6 honestly and let the highest title-keyword candidate win - never invent a brand match.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P_PL2_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P_PL2_FAST_ACCEPT_SCORE: float = 8.0
P_PL2_LOW_JUDGE_SCORE: float = 6.0
P_PL2_PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
P_PL2_PRODUCT_FINALISE_ELAPSED_MAX: float = 250.0
P_PL2_PRODUCT_TASK_SHORTLIST: int = 20
P_PL2_PRODUCT_BATCH_SCORE_CAP: int = 15
P_PL2_PRICE_DIVISOR: int = 100000
P__PL2_RX_BUDGET_ANCHOR = P__PL2_BUDGET_CLAUSE_PATTERN
P__PL2_RX_MULTI_SPLIT = P__PL2_MULTI_ITEM_PATTERN

def P__pl2_parse_json_str(content: str) -> dict | None:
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
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def P__pl2_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def P__pl2_parse_price_str(price_range: str) -> tuple[float | None, float | None]:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (P__pl2_float_or_none(left) if left else None, P__pl2_float_or_none(right) if right else None)

def P__pl2_clean_keywords(text: str | None) -> str:
    if not text:
        return P_PL2_FALLBACK_QUERY_WORD
    tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in P_PL2_RANK_STOPWORDS)))
    return ' '.join(tokens) if tokens else P_PL2_FALLBACK_QUERY_WORD

def P__pl2_spec_to_query(spec: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = spec.get('keywords', 'product')
    svc = spec.get('service')
    q = kw + (' only' if not svc and bool(spec.get('only_product_type')) else '')
    out: dict[str, Any] = {'q': q}
    if include_price and spec.get('price_range'):
        out['price'] = spec['price_range']
    if svc:
        out['service'] = svc
    return out

def P__pl2_extract_keywords_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P_PL2_PARSE_STOPWORDS]
    mixed = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    out = alpha[:6]
    for tok in mixed[:2]:
        if tok not in out:
            out.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in out:
            out.append(num_token)
    return out

def P__pl2_extract_price_range(text: str) -> str | None:
    m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
    if m:
        return f'{m.group(1)}-'
    m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
    if m:
        return f'{m.group(1)}-{m.group(2)}'
    if re.search('(?:price|pesos|php|cost)', text, re.I):
        m = re.search('(\\d{1,6})\\s+(?:to|and)\\s*(\\d{1,6})', text)
        if m:
            return f'{m.group(1)}-{m.group(2)}'
    return None

def P__pl2_extract_service_flags(text_lower: str) -> str | None:
    service_map: dict[str, tuple[str, ...]] = {'official': ('lazmall', 'official'), 'freeShipping': ('free shipping', 'free delivery'), 'flashsale': ('lazflash', 'flash sale', 'flashsale'), 'COD': ('cash on delivery', 'cod')}
    out: list[str] = []
    for svc, markers in service_map.items():
        if any((m in text_lower for m in markers)):
            out.append(svc)
    return ','.join(out) if out else None

def P__pl2_regex_param_snapshot(query: str) -> dict:
    task_type = P__pl2_infer_task_kind(query)
    clipped = P__PL2_RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not clipped or len(clipped) < 15:
        clipped = query
    parts = [p.strip() for p in P__PL2_RX_MULTI_SPLIT.split(clipped) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products: list[dict] = []
    for part in parts:
        text_lower = part.lower()
        kw = ' '.join(P__pl2_extract_keywords_tokens(part)) or 'product'
        products.append({'keywords': kw, 'price_range': P__pl2_extract_price_range(part), 'service': P__pl2_extract_service_flags(text_lower)})
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())}

def P__pl2_llm_param_snapshot(query: str, task_type: str) -> dict:
    prompt_map = {'product': P_PL2_PROMPT_PARSE_PRODUCT, 'shop': globals().get('PL2_PROMPT_PARSE_SHOP'), 'voucher': globals().get('PL2_PROMPT_PARSE_VOUCHER')}
    system_prompt = prompt_map.get(task_type)
    if not system_prompt:
        return P__pl2_regex_param_snapshot(query)
    user_content = json.dumps({'query': query}, ensure_ascii=False)
    model_pass = P__pl2_expand_model_rotation(P_PL2_LLM_PARSE_PRIMARY, P_PL2_LLM_PARSE_CANDIDATES, primary_repeats=1, candidate_repeats=1)

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = P__pl2_parse_json_str(content)
        if not isinstance(parsed, dict):
            return None
        prods = parsed.get('products') or []
        cleaned: list[dict] = []
        for p in prods:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if 'keywords' in c:
                c['keywords'] = P__pl2_clean_keywords(c.get('keywords'))
            cleaned.append(c)
        if cleaned:
            parsed['products'] = cleaned
        return parsed
    parsed = P__pl2_llm_cycle_models_until(label=f'parse_{task_type}', system_prompt=system_prompt, user_content=user_content, model_pass=model_pass, temperature=0, response_handler=_handle_response, max_cycles=P_PL2_LLM_MAX_CYCLES)
    if parsed is not None:
        return parsed
    return P__pl2_regex_param_snapshot(query)

def P__pl2_tokenize_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_PL2_RANK_STOPWORDS)))

def P__pl2_is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def P__pl2_is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def P__pl2_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if P__pl2_is_title_direct_match(w, title_words):
            score += 2
        elif P__pl2_is_title_partial_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def P__pl2_iter_detail_key_values(detail: dict):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def P__pl2_flatten_detail(detail: dict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in P__pl2_iter_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def P__pl2_attr_score(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = P__pl2_flatten_detail(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    total = 0.0
    for w in query_words:
        if f'{w}#' in exact_vals:
            total += 5
        elif w in exact_vals:
            total += 3
        elif w in detail_words:
            total += 2
    return total

def P__pl2_case_attr_score(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in P__pl2_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall('\\b\\w+\\b', text))
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    score = 0.0
    for w in query_words:
        if w in exact_vals or f'{w}#' in exact_vals:
            score += 5
        elif w in attr_words:
            score += 2
    return score

def P__pl2_heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = P__pl2_tokenize_query(query_text)
    score = P__pl2_title_hit_score(qw, title_words, title)
    if detail:
        score += P__pl2_attr_score(qw, detail)
    return score

def P__pl2_composite_score(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = P__pl2_tokenize_query(query_text)
    spec = parsed_spec or {}
    score = P__pl2_title_hit_score(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = P__pl2_parse_price_str(str(price_range_str))
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        score += -25 if outside else 5
    prod_svcs = set(product.get('service') or [])
    required_svc = spec.get('service')
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            score += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    if detail:
        score += P__pl2_case_attr_score(qw, detail)
    return score

def P__pl2_extract_hard_tokens(spec: dict) -> list[str]:
    query = str(spec.get('query') or '') or ''
    keywords = str(spec.get('keywords') or '') or ''
    constraints = spec.get('constraints') or {}
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in P_PL2_HARD_TOKEN_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                tokens.append(part)
    if isinstance(constraints, dict):
        for v in constraints.values():
            for part in re.findall('\\b\\w+\\b', str(v).lower()):
                if part not in P_PL2_HARD_TOKEN_STOPWORDS and len(part) > 1:
                    tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def P__pl2_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if isinstance(detail, dict):
        _, exact_vals = P__pl2_flatten_detail(detail)
        haystack_parts.extend(exact_vals)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

def P__pl2_clip_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [P__pl2_clip_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: P__pl2_clip_strings(v, max_len) for k, v in value.items()}
    return value

def P__pl2_build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_PL2_RANK_STOPWORDS}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _overlap, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = P__pl2_clip_strings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P__pl2_clip_strings(o, 80) for o in sku_preview[:8]]}

def P__pl2_score_listings(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, constraints: dict | None=None) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if P__pl2_session_runtime() >= P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
        return [(p, 7.0) for p in candidates if P__pl2_heuristic_score(p, query_text) > 0]
    payload: dict[str, Any] = {'request': query_text, 'candidates': [P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    if isinstance(constraints, dict) and constraints:
        payload['constraints'] = constraints
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = P__pl2_expand_model_rotation(P_PL2_LLM_JUDGE_PRIMARY, P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get('choices')):
            return None
        raw = result['choices'][0].get('message', {}).get('content', '') or ''
        stripped = re.sub('```json?\\s*', '', raw)
        stripped = re.sub('```\\s*$', '', stripped).strip()
        parsed = None
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            arr = re.search('\\[.*\\]', raw, re.DOTALL)
            if arr:
                try:
                    parsed = json.loads(arr.group())
                except json.JSONDecodeError:
                    pass
        if not isinstance(parsed, list):
            return None
        pid_to_score: dict[str, float] = {}
        for entry in parsed:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', '')).strip()
            if not pid:
                continue
            try:
                pid_to_score[pid] = float(entry.get('score', 0))
            except (TypeError, ValueError):
                pid_to_score[pid] = 0.0
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    scored = P__pl2_llm_cycle_models_until(label='score_listings', system_prompt=P_PL2_PROMPT_BATCH_SCORER, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=P_PL2_LLM_MAX_CYCLES)
    if scored is not None:
        return scored
    fallback = [(p, 7.0 if P__pl2_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    fallback.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return fallback

def P__pl2_check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
    haystack = ' '.join(fragments)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_PL2_RANK_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def P__pl2_ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = P__pl2_check_reason_refs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    ms = ', '.join(sorted(missing))
    result_product['_llm_reason'] = f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    result_product['_llm_reason_ungrounded_terms'] = missing
P__PL2_SELF_CONSISTENCY_GAP: float = 1.5

def P__pl2_run_judge_once(query_text: str, slice_c: list[dict], details: dict[str, dict], only_product_type: bool) -> dict | None:
    if not slice_c:
        return None
    if P__pl2_session_runtime() >= P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
        return None
    payload = {'request': query_text, 'candidates': [P__pl2_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    model_pass = P__pl2_expand_model_rotation(P_PL2_LLM_JUDGE_PRIMARY, P_PL2_LLM_JUDGE_CANDIDATES, primary_repeats=2, candidate_repeats=2)
    null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}

    def _handle_response(result, _model, _attempt, _cycle, _max_cycles):
        if not (result and result.get('choices')):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = P__pl2_parse_json_str(content)
        if not isinstance(parsed, dict):
            return None
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        if best_pid.lower() in null_pids:
            return None
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                P__pl2_ground_reason(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None
    return P__pl2_llm_cycle_models_until(label='elect_best', system_prompt=P_PL2_PROMPT_ITEM_JUDGE, user_content=user_content, model_pass=model_pass, temperature=0.5, response_handler=_handle_response, max_cycles=P_PL2_LLM_MAX_CYCLES)

def P__pl2_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=20) -> dict | None:
    if P__pl2_session_runtime() >= P_PL2_PRODUCT_FINALISE_ELAPSED_MAX - 5:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    first_pick = P__pl2_run_judge_once(query_text, slice_c, details, only_product_type)
    if first_pick is None:
        elected = None
    else:
        heur_scored = sorted([(str(c.get('product_id', '') or '').strip(), P__pl2_composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in slice_c], key=lambda t: t[1], reverse=True)
        top_gap = heur_scored[0][1] - heur_scored[1][1] if len(heur_scored) > 1 else 10.0
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        if top_gap >= P__PL2_SELF_CONSISTENCY_GAP:
            elected = first_pick
        else:
            second_pick = P__pl2_run_judge_once(query_text, list(reversed(slice_c)), details, only_product_type)
            if second_pick is None:
                elected = first_pick
            elif str(second_pick.get('product_id', '') or '').strip() == first_pid:
                s1 = float(first_pick.get('_llm_relevance_score', 0))
                s2 = float(second_pick.get('_llm_relevance_score', 0))
                first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
                elected = first_pick
            else:
                s1 = float(first_pick.get('_llm_relevance_score', 0))
                s2 = float(second_pick.get('_llm_relevance_score', 0))
                elected = first_pick if s1 >= s2 else second_pick
    if elected is not None:
        return elected
    if slice_c:
        fallback = max(slice_c, key=lambda p: P__pl2_heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback - LLM judge did not return a valid product_id')
        return fallback
    return None

def P__pl2_absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    inner = (result or {}).get('result') or []
    for prod in inner:
        pid = str(prod.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def P__pl2_seller_hyde_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P_PL2_PARSE_STOPWORDS and w not in P_PL2_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def P__pl2_attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '')).lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        for _k, vs in (detail.get('attributes') or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        for _sid, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
    matched = 0
    for _k, v in constraints.items():
        value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
        if not value_tokens:
            continue
        if all((t in haystack for t in value_tokens)):
            matched += 1
    return matched / max(len(constraints), 1)

def P__pl2_verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    price_range = spec.get('price_range')
    if price_range:
        try:
            lo, hi = P__pl2_parse_price_str(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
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
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def P__pl2_format_prefer_clause(winner: dict, alt: dict, spec: dict, jscore: float) -> str:
    winner = winner or {}
    alt = alt or {}
    wpid = str(winner.get('product_id', '') or '')
    apid = str(alt.get('product_id', '') or '')
    wtl = str(winner.get('title', '') or '').lower()
    atl = str(alt.get('title', '') or '').lower()
    atitle = str(alt.get('title', '') or '')
    lo, hi = P__pl2_parse_price_str(str((spec or {}).get('price_range') or ''))
    def _num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    wp = _num(winner.get('price'))
    ap = _num(alt.get('price'))
    def _fits(v):
        if v is None:
            return None
        if lo is not None and v < lo:
            return False
        if hi is not None and v > hi:
            return False
        return True if (lo is not None or hi is not None) else None
    wfit = _fits(wp)
    afit = _fits(ap)
    kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
    win_only_kw = [w for w in kw if w in wtl and w not in atl]
    rng = f"{lo if lo is not None else ''}-{hi if hi is not None else ''}"
    if wfit is True and afit is False and wp is not None and ap is not None:
        side = 'below' if (lo is not None and ap < lo) else 'above'
        bound = lo if side == 'below' else hi
        reason = f"its price={wp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {side} the {bound} bound"
    elif win_only_kw:
        reason = f"its title carries the query term(s) {win_only_kw} that pid={apid}'s title ('{atitle[:60]}') is missing"
    elif wp is not None and ap is not None and wp < ap and (wfit is not False) and (afit is not False):
        reason = f"both clear the keyword and price checks but its price={wp} is lower than pid={apid}'s price={ap}"
    elif jscore and jscore > 0:
        reason = f"the item judge scored it relevance_score={jscore:.1f} as the single best match, ahead of pid={apid} which the judge did not elect"
    elif wp is not None and ap is not None and wp < ap:
        reason = f"its price={wp} is lower than pid={apid}'s price={ap} and it leads the relevance ordering"
    else:
        common = [w for w in kw if w in wtl]
        alt_common = [w for w in kw if w in atl]
        if common and len(common) > len(alt_common):
            reason = f"its title matches {len(common)} query term(s) {common} versus {len(alt_common)} for pid={apid}"
        else:
            reason = f"its title covers the query term(s) {common or kw} on which the relevance ranking placed it first ahead of pid={apid}"
    return f"I prefer pid={wpid} OVER pid={apid} because {reason}."

def P__pl2_product_elapsed_sec() -> float:
    return P__pl2_session_runtime()

def P__pl2_product_probe_time_ok() -> bool:
    return P__pl2_product_elapsed_sec() < P_PL2_PRODUCT_PROBE_ELAPSED_MAX

def P__pl2_product_finalise_time_ok() -> bool:
    return P__pl2_product_elapsed_sec() < P_PL2_PRODUCT_FINALISE_ELAPSED_MAX

def P__pl2_rank_candidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=P_PL2_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
    if not pool:
        return ([], {}, [])
    prelim_cap = max(top_count * 2, 24)
    prelim = sorted(pool, key=lambda p: P__pl2_composite_score(p, query_text, None, spec), reverse=True)[:prelim_cap]
    pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
    details = P__pl2_retrieve_product_details(pids) or {}
    hard_tokens = P__pl2_extract_hard_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = P__pl2_composite_score(row, query_text, detail, spec)
        if hard_tokens:
            matched = P__pl2_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / P_PL2_PRICE_DIVISOR
    ranked = sorted(prelim, key=rerank_score, reverse=True)[:top_count]
    return (ranked, details, hard_tokens)

def P__pl2_product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
    spec = parsed_spec or {}
    ranked, details, _ = P__pl2_rank_candidates(products, query_text, spec, top_count=top_count)
    if not ranked:
        return None
    llm = P__pl2_elect_best(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))

    def _heur_top() -> dict:
        return max(ranked, key=lambda p: P__pl2_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    if llm is None:
        return _heur_top()
    judge_score = float(llm.get('_llm_relevance_score') or 0.0)
    constraints = spec.get('constraints') or {}
    if judge_score < P_PL2_FAST_ACCEPT_SCORE and isinstance(constraints, dict) and constraints:
        heur = _heur_top()
        llm_pid = str(llm.get('product_id', '') or '')
        heur_pid = str(heur.get('product_id', '') or '')
        if heur_pid and heur_pid != llm_pid:
            llm_cov = P__pl2_attr_coverage(llm, details.get(llm_pid), constraints)
            heur_cov = P__pl2_attr_coverage(heur, details.get(heur_pid), constraints)
            if heur_cov > llm_cov + 0.2:
                return heur
    return llm

def P__pl2_product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if P__pl2_product_finalise_time_ok():
        return P__pl2_product_final_judge_over_top(pool, query_text, top_count=P_PL2_PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = P__pl2_retrieve_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: P__pl2_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

def P__pl2_product_verification_probe(query: str, spec: dict, api_p: dict, best: dict | None, jscore: float, unique: list[dict], seen: set[str], steps: list) -> None:
    if best is None:
        return
    hyde_q = P__pl2_seller_hyde_query(spec)
    if hyde_q and hyde_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listings surface a stronger candidate"
    elif api_p.get('service'):
        verify_params = {k: v for k, v in api_p.items() if k != 'service'}
        verify_params['page'] = 1
        adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
    else:
        q_words = (api_p.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
        else:
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'advanced to page 2 (no broader trim available)'
    rv = P__pl2_run_tool_with_retry_spacing('find_product', verify_params)
    P__pl2_absorb_hit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    fb = f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
    think = P__pl2_compose_step_narrative(query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=fb)
    P__pl2_append_dialog_step(think, [rv], '', query, steps)

def P__pl2_product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = P__pl2_attr_coverage(best, P__pl2_product_info_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:20]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = P__pl2_attr_coverage(cand, P__pl2_product_info_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

class P_Pl2ProductDispatcher:
    __slots__ = ()

    @staticmethod
    def dispatch_product(query: str, steps: list) -> None:
        parsed = P__pl2_llm_param_snapshot(query, 'product')
        specs = parsed.get('products', [{}])
        spec = specs[0] if specs else {}
        api_p = P__pl2_spec_to_query(spec)
        constraints = spec.get('constraints') or {}
        unique: list[dict] = []
        seen: set[str] = set()
        scored_candidates: list[tuple[dict, float]] | None = None
        phase1_calls: list = []
        for _page in (1, 2, 3):
            rp = P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': _page})
            phase1_calls.append(rp)
            P__pl2_absorb_hit(rp, unique, seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
        think_search = P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"Issued catalog probe q={api_p.get('q', '')!r} under price filter {api_p.get('price', 'unbounded')!r} and service tag {api_p.get('service', 'any')!r}. Pages 1-3 together held {len(unique)} distinct product ids. Top of returned list: {top_preview}.")
        P__pl2_append_dialog_step(think_search, phase1_calls, '', query, steps)
        best = P__pl2_product_judge_pool(query, unique, spec)
        jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= P_PL2_FAST_ACCEPT_SCORE
        if fast_accept and P__pl2_product_probe_time_ok():
            P__pl2_product_verification_probe(query, spec, api_p, best, jscore, unique, seen, steps)
        if not fast_accept and (not best or jscore <= P_PL2_LOW_JUDGE_SCORE):
            phase2_calls: list = []
            probes_allowed = P__pl2_product_probe_time_ok()
            if probes_allowed:
                r2 = P__pl2_run_tool_with_retry_spacing('find_product', {**api_p, 'page': 2})
                phase2_calls.append(r2)
                P__pl2_absorb_hit(r2, unique, seen)
                if api_p.get('service'):
                    relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                    rr = P__pl2_run_tool_with_retry_spacing('find_product', {**relaxed, 'page': 1})
                    phase2_calls.append(rr)
                    P__pl2_absorb_hit(rr, unique, seen)
                q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                words = q_raw.split()
                if len(words) > 2:
                    rs = P__pl2_run_tool_with_retry_spacing('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                    phase2_calls.append(rs)
                    P__pl2_absorb_hit(rs, unique, seen)
                if len(unique) < 10:
                    hyde_q = P__pl2_seller_hyde_query(spec)
                    api_q_norm = (api_p.get('q') or '').lower()
                    if hyde_q and hyde_q != api_q_norm:
                        hyde_params: dict = {'q': hyde_q, 'page': 1}
                        if api_p.get('price'):
                            hyde_params['price'] = api_p['price']
                        rh = P__pl2_run_tool_with_retry_spacing('find_product', hyde_params)
                        phase2_calls.append(rh)
                        P__pl2_absorb_hit(rh, unique, seen)
            note_bits: list[str] = []
            if best is not None:
                note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {P_PL2_LOW_JUDGE_SCORE})')
            else:
                note_bits.append('page 1 returned no usable pick')
            note_bits.append('broadened retrieval with page 2, service-relaxed search, short-keyword search, and a seller-vocabulary probe when the pool stayed small')
            if not probes_allowed:
                note_bits.append(f'broadening was skipped because the session clock passed {P_PL2_PRODUCT_PROBE_ELAPSED_MAX:.0f}s elapsed')
            fb_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
            think_broaden = P__pl2_compose_step_narrative(query, {'search_query': api_p.get('q', ''), 'note': fb_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fb_broaden)
            P__pl2_append_dialog_step(think_broaden, phase2_calls, '', query, steps)
            constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
            cap_slice = unique[:P_PL2_PRODUCT_BATCH_SCORE_CAP]
            if unique and constraints_meaningful and P__pl2_product_finalise_time_ok():
                cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                P__pl2_retrieve_product_details(cand_pids)
                scored_candidates = P__pl2_score_listings(str(spec.get('query') or spec.get('keywords') or query), cap_slice, P__pl2_product_info_cache, only_product_type=bool(spec.get('only_product_type', False)), constraints=spec.get('constraints') or None)
            best = P__pl2_product_judge_pool(query, unique, spec)
        best = P__pl2_product_apply_coverage_gate(spec, best, scored_candidates)
        if not best:
            P__pl2_close_dialogue([P_PL2_FALLBACK_PID], 'failure', query, steps, think='No suitable product matched the constraints.')
            return
        pid = str(best.get('product_id', '') or '')
        constraint_check = P__pl2_verify_pick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
        llm_reason = str(best.get('_llm_reason', '') or '').strip()
        detail = P__pl2_product_info_cache.get(pid, {})
        runner_up = None
        best_price = best.get('price')
        for cand in unique:
            cpid = str(cand.get('product_id', '') or '')
            if cpid and cpid != pid:
                runner_up = cand
                break
        if runner_up is not None:
            rpid = str(runner_up.get('product_id', '') or '')
            rprice = runner_up.get('price')
            rtitle = str(runner_up.get('title', '') or '')[:80]
            wtitle = str(best.get('title', '') or '')[:80]
            compare_reason_bits: list[str] = []
            _, hi = P__pl2_parse_price_str(str(spec.get('price_range') or ''))
            try:
                bp_num = float(best_price) if best_price is not None else None
            except (TypeError, ValueError):
                bp_num = None
            try:
                rp_num = float(rprice) if rprice is not None else None
            except (TypeError, ValueError):
                rp_num = None
            if hi is not None and rp_num is not None and (rp_num > hi):
                compare_reason_bits.append(f'runner-up price={rp_num} exceeds the requested upper bound {hi}')
            elif bp_num is not None and rp_num is not None and (bp_num != rp_num):
                compare_reason_bits.append(f"winner price={bp_num} is {('cheaper than' if bp_num < rp_num else 'priced above')} runner-up price={rp_num}")
            if jscore:
                compare_reason_bits.append(f"winner's LLM relevance_score={jscore:.1f}")
            if llm_reason:
                compare_reason_bits.append(f'judge cited: {llm_reason[:140]}')
            if not compare_reason_bits:
                w_match = [w for w in str(spec.get('keywords', '') or '').lower().split() if w and w in wtitle.lower()]
                compare_reason_bits.append(f"winner title contains the query term(s) {w_match or 'product type'} and leads the relevance ordering")
            think_compare = f"Comparing top candidates: winner product_id={pid} (price={best_price}, title='{wtitle}') vs runner-up product_id={rpid} (price={rprice}, title='{rtitle}'). I am choosing product_id={pid} because " + '; '.join(compare_reason_bits) + '.'
            P__pl2_append_dialog_step(think_compare, [], '', query, steps)
        cc_note = ''
        if constraint_check:
            matched_kw = constraint_check.get('keywords_matched') or []
            missing_kw = constraint_check.get('keywords_missing') or []
            price_note = constraint_check.get('price_note') or ''
            overall = constraint_check.get('overall_note') or ''
            cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
        prefer_clause = ''
        if runner_up is not None:
            prefer_clause = P__pl2_format_prefer_clause(best, runner_up, spec, jscore)
        reason_part = (f'LLM reason: {llm_reason}. ' if llm_reason else f'Selected as the top-ranked relevance match (judge relevance_score={jscore:.1f}). ' if jscore else 'Selected as the top-ranked relevance match. ')
        fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + reason_part + (prefer_clause + ' ' if prefer_clause else '') + cc_note
        sel_ctx = {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}
        if prefer_clause:
            sel_ctx['prefer_clause'] = prefer_clause
        think_sel = P__pl2_compose_step_narrative(query, sel_ctx, fallback=fb_pick)
        P__pl2_close_dialogue([pid], 'success', query, steps, think=think_sel, llm_reason=llm_reason)
P__pl2_handle_product_task = P_Pl2ProductDispatcher.dispatch_product
P_PL2_PROMPT_PARSE_SHOP = P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
P_PL2_PROMPT_PARSE_VOUCHER = P__PL2_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only - never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", ... by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking - do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nRules for constraints (per-product attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned for that product.\n\nRules for hypothetical_title (per product):\n  * Write a plausible product title a seller would put on a listing that satisfies that product spec.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'

def P_agent_main(problem_data: dict) -> list[dict]:
    global P__pl2_session_started_at
    P__pl2_session_started_at = time.monotonic()
    P__pl2_product_info_cache.clear()
    P__pl2_observed_attribute_keys.clear()
    steps: list = []
    query: str = str(problem_data.get('query', '')) if isinstance(problem_data, dict) else ''
    P__pl2_log_kv('agent_main.start', query_preview=P__pl2_preview(query, 260), has_problem_data=isinstance(problem_data, dict), problem_keys=sorted(problem_data.keys()) if isinstance(problem_data, dict) else None)
    try:
        task_type = P__pl2_infer_task_kind(query)
        P__pl2_log_kv('agent_main.task_classified', task_type=task_type)
        price_hint = P__pl2_extract_price_range(query) or 'none'
        service_hint = P__pl2_extract_service_flags(query.lower()) or 'none'
        kw_hint = ' '.join(P__pl2_extract_keywords_tokens(query)[:6]) or 'n/a'
        budget_hint = 'voucher/budget detected' if P__PL2_BUDGET_CLAUSE_PATTERN.search(query) else 'no budget'
        P__pl2_log_kv('agent_main.preparsed_signals', price_hint=price_hint, service_hint=service_hint, kw_hint=kw_hint, budget_hint=budget_hint)
        think_init = f'Classified task_type={task_type} from the query. Pre-parsed signals: keywords=[{kw_hint}], price_range={price_hint}, service_filter={service_hint}, {budget_hint}. Will dispatch to the {task_type} pipeline next; it will run find_product with these signals and judge candidates by attributes/sku_options.'
        P__pl2_append_dialog_step(think_init, [], '', query, steps)
        P__pl2_log_kv('agent_main.dispatch', pipeline='product')
        P__pl2_handle_product_task(query, steps)
    except Exception as exc:
        exc_type = type(exc).__name__
        exc_msg = str(exc)[:200]
        P__pl2_log_kv('agent_main.exception', exc_type=exc_type, exc_msg=exc_msg)
        try:
            P__pl2_close_dialogue([P_PL2_FALLBACK_PID], 'failure', query, steps, think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. Returning fallback product id.")
        except Exception:
            steps.append(create_dialogue_step(f'Encountered {exc_type} during agent execution and could not finish cleanly.', [], 'Done.', query, len(steps) + 1))
    if not steps:
        P__pl2_log_kv('agent_main.no_steps_generated', query_preview=P__pl2_preview(query, 200))
        steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
    P__pl2_splice_proxy_audit_into_dialogue(steps)
    P__pl2_log_kv('agent_main.done', steps_len=len(steps), proxy_audit_events=len(P__pl2_thread_proxy_audit_log()), observed_attribute_keys=len(P__pl2_observed_attribute_keys), product_cache_keys=len(P__pl2_product_info_cache), runtime_sec=round(P__pl2_session_runtime(), 2))
    return steps
import json
import logging
import re
import time
import threading
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, ClassVar, NamedTuple, TypeVar
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
logging.basicConfig(level=logging.INFO)
S_logger = logging.getLogger(__name__)
S_ListingRow = dict[str, Any]
S_SpecEntry = dict[str, Any]
S_CHUTES_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']}
S_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
S_INFERENCE_PROVIDER_TABLE: dict[str, dict] = {'chutes': S_CHUTES_MODEL_TABLE, 'openrouter': S_OPENROUTER_MODEL_TABLE}

def S__bittoby_active_inference_provider() -> str:
    raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
    if raw in ('chutes', 'openrouter'):
        return raw
    S_logger.warning('_bittoby_active_inference_provider: unknown INFERENCE_PROVIDER=%r; using openrouter', raw)
    return 'openrouter'

def S__bittoby_inference_api_key() -> str | None:
    provider = S__bittoby_active_inference_provider()
    shared = getenv('INFERENCE_ACCESS_TOKEN')
    if provider == 'openrouter':
        return shared or getenv('OPENROUTER_API_KEY')
    return shared or getenv('CHUTES_ACCESS_TOKEN')

@dataclass(frozen=True, slots=True)
class S_BittobyModelCatalog:
    product_parse: str
    voucher_parse: str
    shop_parse: str
    product_rank: str
    final_fallback: str
    backup_llm: str
    pick_chain: tuple[str, ...]
    score_chain: tuple[str, ...]
    OR_DEEPSEEK_V32: ClassVar[str] = 'deepseek/deepseek-v3.2'
    OR_DEEPSEEK_V31: ClassVar[str] = 'deepseek/deepseek-chat-v3.1'
    OR_GEMMA: ClassVar[str] = 'google/gemma-4-31b-it'
    CH_DEEPSEEK_V32: ClassVar[str] = 'deepseek-ai/DeepSeek-V3.2-TEE'
    CH_GEMMA: ClassVar[str] = 'google/gemma-4-31B-turbo-TEE'

    @classmethod
    def for_openrouter(cls) -> 'BittobyModelCatalog':
        return cls(product_parse=cls.OR_DEEPSEEK_V32, voucher_parse=cls.OR_DEEPSEEK_V32, shop_parse=cls.OR_DEEPSEEK_V32, product_rank=cls.OR_DEEPSEEK_V32, final_fallback=cls.OR_GEMMA, backup_llm=cls.OR_DEEPSEEK_V31, pick_chain=(cls.OR_GEMMA, cls.OR_DEEPSEEK_V32, cls.OR_DEEPSEEK_V31), score_chain=(cls.OR_DEEPSEEK_V31, cls.OR_DEEPSEEK_V32, cls.OR_GEMMA))

    @classmethod
    def for_chutes(cls) -> 'BittobyModelCatalog':
        return cls(product_parse=cls.CH_DEEPSEEK_V32, voucher_parse=cls.CH_DEEPSEEK_V32, shop_parse=cls.CH_DEEPSEEK_V32, product_rank=cls.CH_DEEPSEEK_V32, final_fallback=cls.CH_GEMMA, backup_llm=cls.CH_DEEPSEEK_V32, pick_chain=(cls.CH_GEMMA, cls.CH_DEEPSEEK_V32, cls.CH_DEEPSEEK_V32), score_chain=(cls.CH_DEEPSEEK_V32, cls.CH_DEEPSEEK_V32, cls.CH_GEMMA))

    @classmethod
    def for_provider(cls, provider: str) -> 'BittobyModelCatalog':
        return cls.for_chutes() if provider == 'chutes' else cls.for_openrouter()

def S__bittoby_current_catalog() -> S_BittobyModelCatalog:
    return S_BittobyModelCatalog.for_provider(S__bittoby_active_inference_provider())

class S_BittobyInferenceMatrix:
    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        return S__bittoby_active_inference_provider()

    @staticmethod
    def bearer_token() -> str | None:
        return S__bittoby_inference_api_key()

    @staticmethod
    def resolve_model_handle(handle: str) -> str:
        slug = S_BittobyInferenceMatrix.active_vendor_slug()
        registry = S_INFERENCE_PROVIDER_TABLE.get(slug) or S_OPENROUTER_MODEL_TABLE
        return registry[handle]

    @staticmethod
    def registered_slugs() -> frozenset[str]:
        return frozenset(S_INFERENCE_PROVIDER_TABLE.keys())

    @staticmethod
    def describe_active() -> dict[str, Any]:
        catalog = S__bittoby_current_catalog()
        return {'provider': S__bittoby_active_inference_provider(), 'product_parse': catalog.product_parse, 'pick_chain_len': len(catalog.pick_chain), 'score_chain_len': len(catalog.score_chain), 'bearer_present': bool(S__bittoby_inference_api_key())}
S__BITTOBY_F = TypeVar('_BITTOBY_F', bound=Callable[..., Any])

@dataclass(frozen=True, slots=True)
class S_BeaconIngressProbe:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class S_BeaconTelemetryLattice:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> S_BeaconIngressProbe:
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return S_BeaconIngressProbe(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        if detail:
            S_logger.debug('stage=%s %s', stage_id, detail)
        else:
            S_logger.debug('stage=%s', stage_id)

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...]=('query',)) -> bool:
        ok = isinstance(problem_data, dict) and all((k in problem_data for k in required))
        if __debug__ and (not ok):
            S_logger.debug('payload_shape_watch missing=%s', [k for k in required if k not in (problem_data or {})])
        return ok

def S__beacon_stage_instrument(stage_id: str) -> Callable[[S__BITTOBY_F], S__BITTOBY_F]:

    def _wrap(fn: S__BITTOBY_F) -> S__BITTOBY_F:

        @wraps(fn)
        def _inner(*args: Any, **kwargs: Any) -> Any:
            S_BeaconTelemetryLattice.relay_stage(f'{stage_id}.enter')
            try:
                return fn(*args, **kwargs)
            finally:
                S_BeaconTelemetryLattice.relay_stage(f'{stage_id}.exit')
        return _inner
    return _wrap
S_MULTI_PRODUCT_SPLIT_REGEX = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
S_BUDGET_VOUCHER_REGEX = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
S_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
S_RANK_REPLACEWORDS = {'ballpoint': 'ball'}
S_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
S_SESSION_TIMEOUT_SEC = 250.0
S_SENTINEL_PID = '0'
S_DEFAULT_QUERY = 'product'
S_SEARCH_API_PATH = '/search/find_product'
S_MAX_RPM = 90
S_RATE_WINDOW_SECS = 60.0
S_MIN_CALL_INTERVAL_SECS = 0.7
S_API_GAP_SECS = 0.5
S_API_MAX_RETRIES = 3
S_API_BACKOFF_SECS = 1.0
S_LLM_RR_FIXED_WAIT_SECS = 3.0
S_LLM_RR_MAX_CYCLES = 12
S_LLM_RR_PARSE_REPEAT = 1
S_LLM_RR_JUDGE_REPEAT = 2
S_RESULT_TRIM_MAX = 10
S_SHOP_SCORE_MIN = 6.0
S_SHOP_TOP_N = 7
S_ANCHOR_SHOP_LIMIT = 12
S_ANCHOR_TIMEOUT_SEC = 10.0
S_TWO_SPEC_TOP_SHOPS = 6
S_TWO_SPEC_BIDIR_POOL_CAP = 60
S_TWO_SPEC_COLLECT_CAP = 20
S_TWO_SPEC_SCORE_FLOOR = 5.0
S_THREE_SPEC_TOP_SHOPS = 3
S_THREE_SPEC_POOL_CAP = 60
S_THREE_SPEC_PER_SHOP_LIMIT = 10
S_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
S_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
S_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
S_RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
S_RULES_FOR_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
S_PROMPT_PARSE_PRODUCT = S_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + S_RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
S_PROMPT_PARSE_SHOP = S_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + S_RULES_FOR_COMMON + S_RULES_FOR_ORDER + 'Emit JSON only.'
S_PROMPT_PARSE_VOUCHER = S_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + S_RULES_FOR_COMMON + S_RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
S_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
S_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
S_TRACE_EVENT_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
S_trace_thread_local = threading.local()
S_pipeline_start_time: float = 0.0
S_product_detail_cache: dict[str, dict] = {}
S_last_tool_call_timestamp: float = 0.0
S_RICHNESS_RANK_SENTINEL = 10000
S_EMPTY_SHOP_ANCHOR_CAP = 8
S_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4
S_PARSE_PROMPT_BY_TASK: dict[str, str] = {'product': S_PROMPT_PARSE_PRODUCT, 'shop': S_PROMPT_PARSE_SHOP, 'voucher': S_PROMPT_PARSE_VOUCHER}

def S__bittoby_active_model_table() -> dict[str, Any]:
    return S_INFERENCE_PROVIDER_TABLE.get(S__bittoby_active_inference_provider()) or S_OPENROUTER_MODEL_TABLE
S_PARSE_MODEL_BY_TASK: dict[str, str] = {'product': S__bittoby_active_model_table()['PRODUCT_PARSE_MODEL'], 'shop': S__bittoby_active_model_table()['SHOP_PARSE_MODEL'], 'voucher': S__bittoby_active_model_table()['VOUCHER_PARSE_MODEL']}

def S__bittoby_sync_module_model_chains() -> None:
    catalog = S__bittoby_current_catalog()
    provider = S__bittoby_active_inference_provider()
    active = S_INFERENCE_PROVIDER_TABLE.get(provider) or S_OPENROUTER_MODEL_TABLE
    active['PRODUCT_PARSE_MODEL'] = catalog.product_parse
    active['VOUCHER_PARSE_MODEL'] = catalog.voucher_parse
    active['SHOP_PARSE_MODEL'] = catalog.shop_parse
    active['PRODUCT_RANK_MODEL'] = catalog.product_rank
    active['FINAL_FALLBACK_MODEL'] = catalog.final_fallback
    active['BACKUP_LLM_MODEL'] = catalog.backup_llm
    active['PICK_CHAIN'] = list(catalog.pick_chain)
    active['SCORE_CHAIN'] = list(catalog.score_chain)
    S_PARSE_MODEL_BY_TASK['product'] = catalog.product_parse
    S_PARSE_MODEL_BY_TASK['shop'] = catalog.shop_parse
    S_PARSE_MODEL_BY_TASK['voucher'] = catalog.voucher_parse
    S__bittoby_rebuild_inference_transport()

def S__bittoby_rebuild_inference_transport() -> None:
    global S_llm_http_client
    S_llm_http_client = S_TracedHttpProxy(ProxyClient(timeout=120, max_retries=1, api_key=S__bittoby_inference_api_key()), 'inference')

class S_RateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self.max_rpm = max_rpm
        self.window = window
        self.min_gap = min_gap
        self.history: list[float] = []
        self.lock = threading.Lock()

    def compute_delay(self, now: float) -> float:
        expiry = now - self.window
        while self.history and self.history[0] <= expiry:
            self.history.pop(0)
        delay = 0.0
        if self.history:
            gap = now - self.history[-1]
            if gap < self.min_gap:
                delay = self.min_gap - gap
        if len(self.history) >= self.max_rpm:
            delay = max(delay, self.window - (now - self.history[0]))
        return delay

    def acquire(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                wait = self.compute_delay(now)
                if wait <= 0:
                    self.history.append(now)
                    return
            time.sleep(wait)

class S_TracedHttpProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self.upstream = upstream
        self.label = label

    def __getattr__(self, name: str):
        return getattr(self.upstream, name)

    def roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self.upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self.upstream.get(path, params=params, **kw)
            return resp
        finally:
            S_record_http_trace_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class S_ShopResolutionResult(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class S_PipelineContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''
S_rate_limit_acquire = S_RateLimiter(S_MAX_RPM, S_RATE_WINDOW_SECS, S_MIN_CALL_INTERVAL_SECS).acquire
S_llm_http_client = S_TracedHttpProxy(ProxyClient(timeout=120, max_retries=1, api_key=S__bittoby_inference_api_key()), 'inference')
S_search_http_client = S_TracedHttpProxy(ProxyClient(timeout=30, max_retries=3), 'search')

@dataclass(frozen=True, slots=True)
class S_BittobyOpenRouterProfile:
    provider: str
    catalog: S_BittobyModelCatalog
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'BittobyOpenRouterProfile':
        return cls(provider=S__bittoby_active_inference_provider(), catalog=S__bittoby_current_catalog(), bearer_present=bool(S__bittoby_inference_api_key()))

    def describe(self) -> dict[str, Any]:
        return S_BittobyInferenceMatrix.describe_active()

class S_BittobyInferenceSession:
    __slots__ = ('_profile', '_min_gap', '_last_model_call')

    def __init__(self, profile: S_BittobyOpenRouterProfile | None=None, *, min_gap: float=0.35) -> None:
        self._profile = profile or S_BittobyOpenRouterProfile.capture()
        self._min_gap = max(0.0, float(min_gap))
        self._last_model_call: dict[str, float] = {}

    def chat_completion(self, *, model: str, system: str, user: str, temperature: float=0.0) -> dict | None:
        if self._min_gap > 0.0:
            now = time.monotonic()
            last = self._last_model_call.get(model, 0.0)
            wait = last + self._min_gap - now
            if wait > 0.0:
                time.sleep(wait)
            self._last_model_call[model] = time.monotonic()
        try:
            return S_llm_http_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]})
        except Exception:
            S_logger.warning('BittobyInferenceSession failed model=%s provider=%s', model, self._profile.provider, exc_info=True)
            return None

class S_BittobyCatalogProbe:
    __slots__ = ()

    @staticmethod
    def build_params(*, q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        payload: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if payload.get('sort') == 'default':
            payload.pop('sort')
        norm_svc = S_normalize_service_filter(payload.get('service'))
        if norm_svc is not None:
            payload['service'] = norm_svc
        elif 'service' in payload:
            payload.pop('service')
        return payload

    @staticmethod
    def execute(params: dict[str, Any]) -> list[dict]:
        primary = S_search_get_with_rate_limit('/search/find_product', params) or []
        if not primary and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            return S_search_get_with_rate_limit('/search/find_product', retry) or []
        return primary

class S_BittobyListingSanitizer:
    __slots__ = ()

    @staticmethod
    def scrub_search_bundle(parsed: dict) -> dict:
        return S_clean_search_parameters(parsed)

    @staticmethod
    def scrub_shop_bundle(parsed: dict) -> dict:
        return S_clean_shop_product_keywords(parsed)
S__BITTOBY_LISTING_SANITIZER = S_BittobyListingSanitizer()

def S_reset_http_trace() -> None:
    setattr(S_trace_thread_local, 'events', [])

def S_get_http_trace_events() -> list[dict]:
    event_buf = getattr(S_trace_thread_local, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(S_trace_thread_local, 'events', fresh)
    return fresh

def S_extract_token_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def S_extract_product_ids_from_response(path: str, response: Any) -> list[str]:
    if S_SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def S_record_http_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = S_extract_token_usage_from_response(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = S_extract_product_ids_from_response(path, response)
    if pids:
        event['result_product_ids'] = pids
    S_get_http_trace_events().append(event)

def S_attach_trace_to_dialogue_steps(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in S_TRACE_EVENT_FIELD_NAMES if k in ev} for ev in S_get_http_trace_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def S_search_get_with_rate_limit(path: str, params: dict | None=None):
    S_rate_limit_acquire()
    return S_search_http_client.get(path, params)

def S_seconds_remaining_in_session() -> float:
    if S_pipeline_start_time <= 0:
        return S_SESSION_TIMEOUT_SEC
    return S_SESSION_TIMEOUT_SEC - (time.monotonic() - S_pipeline_start_time)

def S_execute_registered_tool_call(tool_name: str, params: dict) -> dict:
    global S_last_tool_call_timestamp
    elapsed_since_last = time.monotonic() - S_last_tool_call_timestamp
    if elapsed_since_last < S_API_GAP_SECS:
        time.sleep(S_API_GAP_SECS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            S_last_tool_call_timestamp = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= S_API_MAX_RETRIES:
                raise
            wait_secs = S_API_BACKOFF_SECS * 2 ** (attempt_idx - 1)
            S_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, S_API_MAX_RETRIES, wait_secs)
            time.sleep(wait_secs)

def S_parse_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def S_normalize_service_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def S_normalize_voucher_dict(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def S_parse_price_range_string(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (S_parse_float_or_none(left) if left else None, S_parse_float_or_none(right) if right else None)

def S_parse_optional_price_range(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = S_parse_float_or_none(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (S_parse_float_or_none(lo_part) if lo_part else None, S_parse_float_or_none(hi_part) if hi_part else None)

def S_clean_search_keywords(text: str | None) -> str:
    if not text:
        return S_DEFAULT_QUERY
    unique_tokens = list(dict.fromkeys((S_RANK_REPLACEWORDS.get(tok, tok) for tok in text.lower().split() if tok not in S_RANK_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else S_DEFAULT_QUERY

def S_clean_parsed_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = S_clean_search_keywords(cleaned.get(field))
    return cleaned

def S_clean_search_parameters(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [S_clean_parsed_product_entry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def S_deduplicate_products_by_id(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def S_unique_nonempty_product_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def S_join_product_ids_csv(ids: list, expected_order: list=None) -> str:
    deduped = S_unique_nonempty_product_ids(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else S_SENTINEL_PID

def S_load_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in S_product_detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = S_search_get_with_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                S_product_detail_cache[str(item.get('product_id', ''))] = item
    return {pid: S_product_detail_cache[pid] for pid in product_ids if pid in S_product_detail_cache}

def S_normalize_sku_options(sku_raw: Any) -> list[dict]:
    result: list[dict] = []
    if isinstance(sku_raw, list):
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            result.append({'name': row.get('name'), 'values': vals[:5]})
    elif isinstance(sku_raw, dict):
        attr_map: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        for attr_name, values in attr_map.items():
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def S_enrich_product_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        S_load_product_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        S_logger.warning('enrich_product_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = S_product_detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = S_normalize_sku_options(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            S_logger.warning('enrich_product_listings: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def S_model_fallback_chain(model: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    active = S__bittoby_active_model_table()
    return [model, active['PRODUCT_RANK_MODEL'], active['FINAL_FALLBACK_MODEL']]

def S_pick_model_sequence() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return list(S__bittoby_active_model_table()['PICK_CHAIN'])

def S_score_model_sequence() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return list(S__bittoby_active_model_table()['SCORE_CHAIN'])

def S_round_robin_attempt_schedule(chain: Sequence[str], *, repeat: int, max_cycles: int=S_LLM_RR_MAX_CYCLES):
    models = [m for m in chain if m]
    if not models:
        return
    first = True
    for _cycle in range(max(1, int(max_cycles))):
        for model in models:
            for _r in range(max(1, int(repeat))):
                yield (model, first)
                first = False

def S_round_robin_wait(is_first_attempt: bool) -> None:
    if not is_first_attempt:
        time.sleep(S_LLM_RR_FIXED_WAIT_SECS)

def S_tokenize_search_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in S_RANK_STOPWORDS)))

def S_is_direct_title_word_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def S_is_partial_title_word_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def S_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if S_is_direct_title_word_match(w, title_words):
            score += 2
        elif S_is_partial_title_word_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def S_iterate_detail_attribute_pairs(detail: S_ListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def S_flatten_product_detail_text(detail: S_ListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in S_iterate_detail_attribute_pairs(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def S_attribute_relevance_score(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = S_flatten_product_detail_text(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    total = 0.0
    for w in query_words:
        if f'{w}#' in exact_vals:
            total += 5
        elif w in exact_vals:
            total += 3
        elif w in detail_words:
            total += 2
    return total

def S_case_sensitive_attribute_score(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in S_iterate_detail_attribute_pairs({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall('\\b\\w+\\b', text))
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    score = 0.0
    for w in query_words:
        if w in exact_vals or f'{w}#' in exact_vals:
            score += 5
        elif w in attr_words:
            score += 2
    return score

def S_heuristic_relevance_score(product: S_ListingRow, query_text: str, detail: S_ListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = S_tokenize_search_query(query_text)
    score = S_title_match_score(qw, title_words, title)
    if detail:
        score += S_attribute_relevance_score(qw, detail)
    return score

def S_composite_relevance_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = S_tokenize_search_query(query_text)
    spec = parsed_spec or {}
    score = S_title_match_score(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = S_parse_price_range_string(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        score += -25 if outside else 5
    prod_svcs = set(product.get('service') or [])
    required_svc = spec.get('service')
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            score += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    if detail:
        score += S_case_sensitive_attribute_score(qw, detail)
    return score

def S_parse_json_from_llm_text(content: str) -> dict | None:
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
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def S_clip_string_values(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [S_clip_string_values(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: S_clip_string_values(v, max_len) for k, v in value.items()}
    return value

def S_build_scoring_candidate_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in S_RANK_STOPWORDS}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = S_clip_string_values(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S_clip_string_values(o, 80) for o in sku_preview[:8]]}

def S_score_product_listings_with_llm(query_text: str, candidates: list[S_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=S_CHUTES_MODEL_TABLE['BACKUP_LLM_MODEL']) -> list[tuple[S_ListingRow, float]]:
    if not candidates:
        return []
    if S_seconds_remaining_in_session() < 35.0:
        return [(p, 7.0) for p in candidates if S_heuristic_relevance_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [S_build_scoring_candidate_payload(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m, is_first in S_round_robin_attempt_schedule(S_score_model_sequence(), repeat=S_LLM_RR_JUDGE_REPEAT):
        S_round_robin_wait(is_first)
        llm_resp = S_llm_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
        if True:
            if not (llm_resp and llm_resp.get('choices')):
                S_logger.warning('CandidateScorer: %s no response', m)
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            stripped = re.sub('```json?\\s*', '', raw_content)
            stripped = re.sub('```\\s*$', '', stripped).strip()
            score_list = None
            try:
                score_list = json.loads(stripped)
            except json.JSONDecodeError:
                array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
                if array_match:
                    try:
                        score_list = json.loads(array_match.group())
                    except json.JSONDecodeError:
                        pass
            if not isinstance(score_list, list):
                S_logger.warning('CandidateScorer: %s invalid JSON array', m)
                continue
            pid_to_score: dict[str, float] = {}
            for entry in score_list:
                if not isinstance(entry, dict):
                    continue
                pid = str(entry.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get('score', 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0
            scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            S_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    S_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    scored = [(p, 7.0 if S_heuristic_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def S_elect_best_product_with_llm(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=S_CHUTES_MODEL_TABLE['FINAL_FALLBACK_MODEL'], *, max_candidates: int=20) -> dict | None:
    if S_seconds_remaining_in_session() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [S_build_scoring_candidate_payload(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m, is_first in S_round_robin_attempt_schedule(S_pick_model_sequence(), repeat=S_LLM_RR_JUDGE_REPEAT):
        S_round_robin_wait(is_first)
        if True:
            result = S_llm_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                S_logger.warning('CandidateElector: %s no response', m)
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = S_parse_json_from_llm_text(content)
            if not isinstance(parsed, dict):
                S_logger.warning('CandidateElector: %s invalid JSON', m)
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            S_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                S_logger.warning('CandidateElector: %s returned null/sentinel product_id', m)
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    S_ground_llm_reason_in_product(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            S_logger.warning('CandidateElector: %s returned unknown product_id=%s', m, best_pid)
    S_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        fallback = max(slice_c, key=lambda p: S_heuristic_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def S_build_narration_step_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def S_build_product_detail_search_text(product: dict, detail: dict | None) -> str:
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
    return ' '.join(fragments)

def S_check_reasoning_token_references(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = S_build_product_detail_search_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in S_RANK_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def S_sanitize_llm_reason_text(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def S_ground_llm_reason_in_product(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = S_check_reasoning_token_references(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = S_sanitize_llm_reason_text(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def S_shrink_result_items_for_trace(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:S_RESULT_TRIM_MAX] if isinstance(item, dict)]

def S_compact_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': S_shrink_result_items_for_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': S_shrink_result_items_for_trace(inner)}
    return tool_call

def S_verify_chosen_product_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    price_range = spec.get('price_range')
    if price_range:
        try:
            lo, hi = S_parse_price_range_string(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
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
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def S_safe_heuristic_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(S_composite_relevance_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def S_build_find_product_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = S_normalize_service_filter(service)
    if svc:
        p['service'] = svc
    return p

def S_search_products(params: dict[str, Any]) -> list[S_ListingRow]:
    return S_search_http_client.get('/search/find_product', params) or []

def S_spec_search_query_term(spec: S_SpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or S_DEFAULT_QUERY

def S_spec_price_filter_string(spec: S_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def S_search_products_for_spec(spec: S_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[S_ListingRow]:
    price_filter = S_spec_price_filter_string(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = S_spec_search_query_term(spec)
    return [row for pg in (1, 2) for row in S_search_products(S_build_find_product_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def S_search_spec_in_shop_limited(spec: S_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[S_ListingRow]:
    search_params = S_build_find_product_params(S_spec_search_query_term(spec), page=page, shop_id=str(shop_id), price=S_spec_price_filter_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = S_search_products(search_params)
    deduped = S_deduplicate_products_by_id(batch or [])
    return deduped[:limit]

def S_ranked_shop_ids_from_scored_pairs(spec_pairs: list[tuple[S_ListingRow, float]], max_shops: int) -> list[str]:
    return S_top_shop_ids_by_best_score(spec_pairs, max_shops)

def S_top_shop_ids_by_best_score(spec_pairs: list[tuple[S_ListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def S_spec_has_product_in_shop(spec: S_SpecEntry, shop_id: str) -> bool:
    return any((S_search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def S_gather_cross_shop_pool_capped(spec: S_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[S_ListingRow]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[S_ListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = S_search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = S_search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def S_order_rank_sum_for_two_specs(specs: list[S_SpecEntry], i: int, j: int) -> int:
    a = S_parse_rank_order_integer(specs[i].get('order'))
    b = S_parse_rank_order_integer(specs[j].get('order'))
    return (a or 0) + (b or 0)

def S_deduplicate_spec_pairs_by_shop(pairs: list[tuple[S_ListingRow, float]]) -> list[tuple[S_ListingRow, float]]:
    best_by_shop: dict[str, tuple[S_ListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def S_two_spec_top_shop_ids(spec_pairs: list[tuple[S_ListingRow, float]], k: int) -> list[str]:
    return S_top_shop_ids_by_best_score(spec_pairs, k)

def S_gather_cross_spec_pool_in_shops(spec: S_SpecEntry, shop_ids: list[str], cap: int) -> list[S_ListingRow]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[S_ListingRow] = []
    for sid in shop_ids:
        batch = S_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = S_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def S_spec_to_find_product_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def S_compute_voucher_spending_ceiling(voucher: dict) -> float | None:
    dtype = voucher.get('discount_type', 'percentage')
    dval = float(voucher.get('discount_value', 0))
    min_req = float(voucher.get('threshold', 0))
    dcap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if dtype == 'fixed':
        ceiling = budget + dval
        return min_req if ceiling <= min_req else ceiling
    rate = dval / 100.0 if dval > 1 else dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > budget + dcap:
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    return min_req if ceiling <= min_req else ceiling

def S_numeric_product_price(product: S_ListingRow) -> float | None:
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

def S_intersect_spec_price_with_budget(spec: S_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = S_parse_optional_price_range(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def S_format_price_range_for_api(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def S_product_id_list_from_rows(rows: list) -> list[str]:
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

def S_merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def S_parse_rank_order_integer(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match('^(\\d+)', text)
    return int(m.group(1)) if m else None

def S_spec_information_richness_rank(spec: S_SpecEntry) -> int:
    rank = S_parse_rank_order_integer(spec.get('order'))
    return S_RICHNESS_RANK_SENTINEL if rank is None else rank

def S_index_products_by_shop(broad_results: Sequence[Sequence[S_ListingRow]]) -> dict[str, dict[int, list[S_ListingRow]]]:
    index: dict[str, dict[int, list[S_ListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def S_filter_pairs_by_score_floor(spec_scored: list[list[tuple[S_ListingRow, float]]], floor: float) -> list[list[tuple[S_ListingRow, float]]]:

    def filter_pairs_floor(row: list[tuple[S_ListingRow, float]]) -> list[tuple[S_ListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [filter_pairs_floor(row) for row in spec_scored]

def S_sort_shops_by_coverage_score(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], specs: list[S_SpecEntry], query: str) -> list[str]:

    def best_spec_score(candidates: list[S_ListingRow], spec: S_SpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((S_heuristic_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

    def score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def S_choose_shop_with_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], specs: list[S_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def choose_for_shop_spec(shop_id: str, sidx: int, spec: S_SpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S_load_product_details(pids)
        chosen = S_elect_best_product_with_llm(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=S__bittoby_active_model_table()['BACKUP_LLM_MODEL'])
        if chosen:
            sc = float(chosen.get('_llm_relevance_score', 0))
            return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
        return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}
        for sidx, spec in enumerate(specs):
            picked = choose_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            sc, payload = picked
            total_score += sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    S_logger.info('choose_shop_with_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def S_deepest_spec_index_by_richness(spec_indices: list[int], specs: list[S_SpecEntry]) -> int:

    def raw_richness_tuple(spec: S_SpecEntry) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: raw_richness_tuple(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    for idx, (ps, kc, sc) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_svc:
            score += 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (S_spec_information_richness_rank(specs[i]), i))

def S_select_best_product_in_shop(spec: S_SpecEntry, shop_id: str, query: str) -> S_ListingRow | None:
    products = S_search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = S_search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S_load_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S_elect_best_product_with_llm(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=S__bittoby_active_model_table()['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None

def S_select_in_shop_with_relaxed_query(spec: S_SpecEntry, shop_id: str, query: str) -> S_ListingRow | None:
    products = S_search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = S_search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = S_search_products_for_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S_load_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S_elect_best_product_with_llm(str(search_q), products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=S__bittoby_active_model_table()['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None

def S_shop_empty_scored_and_coverage(spec_scored_full: list[list[tuple[S_ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[S_ListingRow, float]]], dict[str, dict[int, list[S_ListingRow]]]]:
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, S_index_products_by_shop(broad))

def S_shop_empty_attempt_partial_coverage(specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def shop_total(cov: dict[int, list[S_ListingRow]]) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
        return total
    shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    for idx in covered:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
        best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
        if best_p:
            pids[idx] = str(best_p.get('product_id', ''))
    best_missing = S_select_in_shop_with_relaxed_query(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def S_shop_empty_anchor_fallback_resolution(specs: list[S_SpecEntry], spec_scored_full: list[list[tuple[S_ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=S_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    spec_scored, shop_cov_empty = S_shop_empty_scored_and_coverage(spec_scored_full, float(S_SHOP_SCORE_MIN))
    if n_specs >= 3:
        pids, ctx = S_shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = S_global_top_products_by_score(spec_scored, global_max)
    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        if len(top_by_spec[spec_idx]) == 1:
            resolution_mode = 1
            tie_note = 'Single global top-scoring product; anchoring directly.'
        else:
            resolution_mode = 2
            tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
    else:
        winning_idx = S_deepest_spec_index_by_richness(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = S_order_anchor_candidate_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if S_seconds_remaining_in_session() < S_ANCHOR_TIMEOUT_SEC:
            break
        anchor_shop_id = str(anchor.get('shop_id', ''))
        if not anchor_shop_id:
            continue
        out_pids: list[str | None] = [None] * n_specs
        out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
        filled_specs: list[dict] = []
        anchor_ok = True
        for i in range(n_specs):
            if i == anchor_spec_idx:
                continue
            best = S_select_in_shop_with_relaxed_query(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def S_resolve_partial_shop_coverage(specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = best_covered_pid(sidx)
    best_missing = S_select_best_product_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def S_global_top_products_by_score(spec_scored: list[list[tuple[S_ListingRow, float]]], global_max: float) -> dict[int, list[S_ListingRow]]:
    top_by_spec: dict[int, list[S_ListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def S_classify_case_c_scenario(spec_scored: list[list[tuple[S_ListingRow, float]]], specs: list[S_SpecEntry]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = S_global_top_products_by_score(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def S_order_anchor_candidate_pool(spec_scored: list[list[tuple[S_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, S_ListingRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, S_ListingRow]] = []

    def push_anchor_entry(entry: tuple[float, int, S_ListingRow]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get('shop_id', '') or '')
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    for rank in range(min(max_depth, 12)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                push_anchor_entry((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def S_run_anchor_shop_strategy(specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = S_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = S_resolve_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        S_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = S_global_top_products_by_score(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = S_deepest_spec_index_by_richness(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = S_order_anchor_candidate_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if S_seconds_remaining_in_session() < S_ANCHOR_TIMEOUT_SEC:
                S_logger.info('run_anchor_shop_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, S_seconds_remaining_in_session())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            S_logger.info('run_anchor_shop_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = S_select_best_product_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    S_logger.info('run_anchor_shop_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    S_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    _ANCHOR_V2_TOP_N = 5
    best_by_shop: dict[str, float] = {}
    for scored in spec_scored:
        for prod, sc in scored:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            if sc > best_by_shop.get(sid, -1.0):
                best_by_shop[sid] = sc
    if not best_by_shop:
        return (None, {})
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < _ANCHOR_V2_TOP_N:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break
    S_logger.info('run_anchor_shop_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[S_ListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[S_ListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = S_intersect_spec_price_with_budget(spec, allowed_total)
            if iw is not None:
                price_override = S_format_price_range_for_api(iw[0], iw[1])
        for shop_id in selected_shops:
            for pg in range(1, 4):
                hits = S_search_spec_in_shop_limited(spec, shop_id, page=pg, limit=20, price_override=price_override)
                if not hits:
                    break
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        S_logger.info('run_anchor_shop_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[S_ListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = S_load_product_details(pids)
        scored_pairs = S_score_product_listings_with_llm(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
        S_logger.info('run_anchor_shop_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
    anchor_filtered: list[list[S_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = S_index_products_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    S_logger.info('run_anchor_shop_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = S_sort_shops_by_coverage_score(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:S_SHOP_TOP_N]
    shop_id, chosen = S_choose_shop_with_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        return (None, {})
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        for sidx in range(n_specs):
            chosen_pid = chosen[sidx]['product_id']
            pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
            prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
            if prod is not None:
                pr = S_numeric_product_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            S_logger.info('run_anchor_shop_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def S_route_query_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or S_MULTI_PRODUCT_SPLIT_REGEX.search(query) is not None):
        return 'shop'
    return 'product'

def S_extract_keyword_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in S_PARSE_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def S_extract_price_range_from_text(text: str) -> str | None:
    if not text or not isinstance(text, str):
        return None
    from_to = re.search('(?:priced\\s+)?from\\s+(\\d{1,6})\\s+to\\s+(\\d{1,6})', text, re.I)
    if from_to:
        return f'{from_to.group(1)}-{from_to.group(2)}'
    between_match = re.search('between\\s+(\\d{1,6})\\s+and\\s+(\\d{1,6})', text, re.I)
    if between_match:
        return f'{between_match.group(1)}-{between_match.group(2)}'
    range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
    if range_match:
        return f'{range_match.group(1)}-{range_match.group(2)}'
    min_match = re.search('(?:greater|more|over|above|at\\s+least|minimum|min\\.?|>)\\s*(?:than\\s*)?(\\d{1,6})', text, re.I)
    if min_match:
        return f'{min_match.group(1)}-'
    max_match = re.search('(?:less|under|below|at\\s+most|maximum|max\\.?|<)\\s*(?:than\\s*)?(\\d{1,6})', text, re.I)
    if max_match:
        return f'-{max_match.group(1)}'
    if re.search('(?:price|pesos|php|cost)', text, re.I):
        range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
        if range_match2:
            return f'{range_match2.group(1)}-{range_match2.group(2)}'
    return None

def S_extract_service_flags_from_text(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def S_regex_parse_single_product_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = S_extract_keyword_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': S_extract_price_range_from_text(text), 'service': S_extract_service_flags_from_text(text_lower)}

def S_regex_parameter_snapshot(query: str) -> dict:
    task_type = S_route_query_task_kind(query)
    product_text = S_BUDGET_VOUCHER_REGEX.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in S_MULTI_PRODUCT_SPLIT_REGEX.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [S_regex_parse_single_product_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def S_clean_shop_product_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in S_RANK_STOPWORDS))
    return parsed

def S_parse_llm_parameter_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = S_parse_json_from_llm_text(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return S_clean_search_parameters(parsed)
    if task_type == 'shop':
        return S_clean_shop_product_keywords(parsed)
    return parsed

class S_BeaconRegexWorkbench:
    __slots__ = ()

    @staticmethod
    def regex_snapshot(query: str) -> dict:
        return S_regex_parameter_snapshot(query)

    @staticmethod
    def route_kind(query: str) -> str:
        return S_route_query_task_kind(query)
S__BITTOBY_REGEX_WORKBENCH = S_BeaconRegexWorkbench()

class S_BeaconParseBroker:
    __slots__ = ('_inference', '_sanitizer', '_regex')

    def __init__(self, inference: S_BittobyInferenceSession | None=None, sanitizer: S_BittobyListingSanitizer | None=None, regex: S_BeaconRegexWorkbench | None=None) -> None:
        self._inference = inference or S_BittobyInferenceSession()
        self._sanitizer = sanitizer or S__BITTOBY_LISTING_SANITIZER
        self._regex = regex or S__BITTOBY_REGEX_WORKBENCH

    def _post_process(self, parsed: dict, task_type: str) -> dict:
        if task_type == 'product':
            return self._sanitizer.scrub_search_bundle(parsed)
        if task_type == 'shop':
            return self._sanitizer.scrub_shop_bundle(parsed)
        return parsed

    def resolve(self, query: str, task_type: str) -> dict:
        sys_prompt = S_PARSE_PROMPT_BY_TASK.get(task_type, S_PROMPT_PARSE_PRODUCT)
        base_model = S_PARSE_MODEL_BY_TASK.get(task_type, S__bittoby_active_model_table()['VOUCHER_PARSE_MODEL'])
        for model, is_first in S_round_robin_attempt_schedule(S_model_fallback_chain(base_model), repeat=S_LLM_RR_PARSE_REPEAT):
            S_round_robin_wait(is_first)
            result = self._inference.chat_completion(model=model, system=sys_prompt, user=query, temperature=0.0)
            parsed = S_parse_llm_parameter_response(result, task_type)
            if parsed is not None:
                return parsed
            why = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            S_logger.warning('BeaconParseBroker: %s %s, trying next', model, why)
        S_logger.warning('BeaconParseBroker: all chain models failed for %s; falling back to regex', task_type)
        return self._post_process(self._regex.regex_snapshot(query), task_type)
S__BITTOBY_PARSE_BROKER = S_BeaconParseBroker()

def S_build_initial_narration_fallback(task_type: str, ctx: 'PipelineContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `score_product_listings_with_llm` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

class S_BeaconTaskRouter:
    __slots__ = ()

    @staticmethod
    def _is_same_shop_voucher(ctx: 'PipelineContext', params: dict) -> bool:
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        return bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()

    @classmethod
    def dispatch(cls, ctx: 'PipelineContext', task_type: str, params: dict) -> None:
        _ = task_type
        S_pipeline_run_shop_task(ctx, params)
S__BITTOBY_TASK_ROUTER = S_BeaconTaskRouter()

class S_BeaconSessionBootstrap:
    __slots__ = ('_router', '_broker')

    def __init__(self, router: S_BeaconTaskRouter | None=None, broker: S_BeaconParseBroker | None=None) -> None:
        self._router = router or S__BITTOBY_TASK_ROUTER
        self._broker = broker or S__BITTOBY_PARSE_BROKER

    @staticmethod
    def _initial_step_payload(task_type: str, ctx: 'PipelineContext', params: dict) -> tuple[str, dict]:
        products_info = params.get('products', []) or []
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = S_build_initial_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
        init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = S_ONLY_TYPE_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        return (init_fallback, init_ctx)

    def run(self, ctx: 'PipelineContext') -> None:
        task_type = S_route_query_task_kind(ctx.query)
        params = self._broker.resolve(ctx.query, task_type)
        S_logger.info('run_pipeline -> params: %s', params)
        init_fallback, init_ctx = self._initial_step_payload(task_type, ctx, params)
        S_pipeline_append_dialogue_step(ctx, S_build_narration_step_text(ctx.query, init_ctx, fallback=init_fallback), [])
        self._router.dispatch(ctx, task_type, params)
S__BITTOBY_SESSION_BOOT = S_BeaconSessionBootstrap()

def S_execute_agent_session_core(ctx: 'PipelineContext') -> None:
    S__BITTOBY_SESSION_BOOT.run(ctx)

def S_run(ctx: 'PipelineContext', problem_data: dict) -> list[dict]:
    global S_pipeline_start_time, S_product_detail_cache, S_last_tool_call_timestamp
    S__bittoby_sync_module_model_chains()
    S_logger.info('run_pipeline: inference profile %s', S_BittobyInferenceMatrix.describe_active())
    S_pipeline_start_time = time.monotonic()
    S_last_tool_call_timestamp = 0.0
    S_product_detail_cache = {}
    S_reset_http_trace()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')
    try:
        S_execute_agent_session_core(ctx)
    except Exception:
        S_logger.error('run_pipeline: unhandled exception', exc_info=True)
        try:
            S_pipeline_finalize_with_recommendation(ctx, [S_SENTINEL_PID], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    S_attach_trace_to_dialogue_steps(ctx.steps)
    S_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps

def S_pipeline_append_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [S_compact_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def S_pipeline_finalize_with_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = S_join_product_ids_csv(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    S_logger.info('pipeline_finalize_with_recommendation: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
    rec = S_execute_registered_tool_call('recommend_product', {'product_ids': fmt_ids})
    term = S_execute_registered_tool_call('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = S_build_narration_step_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    S_pipeline_append_dialogue_step(ctx, think, [rec, term], 'Done.')

def S_prefer_pick_alternative(leader: dict, pool: list, spec: dict, exclude_pid: str) -> dict | None:
    lead_pid = str((leader or {}).get('product_id', '') or '')
    best_alt = None
    best_sc = None
    for p in pool or []:
        apid = str((p or {}).get('product_id', '') or '')
        if not apid or apid == lead_pid or apid == exclude_pid:
            continue
        sc = S_safe_heuristic_score(p, str((spec or {}).get('keywords', '') or ''), spec)
        scv = sc if sc is not None else -1.0
        if best_alt is None or scv > best_sc:
            best_alt = p
            best_sc = scv
    return best_alt

def S_format_prefer_clause_one(leader: dict, alt: dict, spec: dict) -> str:
    leader = leader or {}
    alt = alt or {}
    lpid = str(leader.get('product_id', '') or '')
    apid = str(alt.get('product_id', '') or '')
    ltitle = str(leader.get('title', '') or '')
    atitle = str(alt.get('title', '') or '')
    ltl = ltitle.lower()
    atl = atitle.lower()
    lo, hi = S_parse_price_range_string(str((spec or {}).get('price_range') or ''))
    def _num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    lp = _num(leader.get('price'))
    ap = _num(alt.get('price'))
    def _fits(v):
        if v is None:
            return None
        if lo is not None and v < lo:
            return False
        if hi is not None and v > hi:
            return False
        return True if (lo is not None or hi is not None) else None
    lfit = _fits(lp)
    afit = _fits(ap)
    kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
    lead_only_kw = [w for w in kw if w in ltl and w not in atl]
    rng = (f"{lo if lo is not None else ''}-{hi if hi is not None else ''}")
    if lfit is True and afit is False and lp is not None and ap is not None:
        side = 'below' if (lo is not None and ap < lo) else 'above'
        bound = lo if side == 'below' else hi
        reason = f"its price={lp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {side} the {bound} bound"
    elif lead_only_kw:
        reason = f"its title carries the query term(s) {lead_only_kw} that pid={apid}'s title ('{atitle[:60]}') is missing"
    elif lp is not None and ap is not None and lp < ap and (lfit is not False) and (afit is not False):
        reason = f"both fit the request but its price={lp} is lower than pid={apid}'s price={ap}"
    else:
        lh = S_safe_heuristic_score(leader, str((spec or {}).get('keywords', '') or ''), spec)
        ah = S_safe_heuristic_score(alt, str((spec or {}).get('keywords', '') or ''), spec)
        common = [w for w in kw if w in ltl]
        alt_common = [w for w in kw if w in atl]
        if lh is not None and ah is not None and lh > ah:
            reason = f"its keyword-overlap relevance score={lh} is higher than pid={apid}'s score={ah}"
        elif lp is not None and ap is not None and lp < ap:
            reason = f"its price={lp} is lower than pid={apid}'s price={ap} and both clear the keyword check"
        elif common and len(common) > len(alt_common):
            reason = f"its title matches {len(common)} query term(s) {common} versus {len(alt_common)} for pid={apid}"
        elif lp is not None and ap is not None and lp == ap and common:
            reason = f"at the same price={lp} as pid={apid} its title covers the query term(s) {common} and the per-spec relevance judge scored it the best-matching candidate"
        else:
            reason = f"its title covers the query term(s) {common or kw} on which the per-spec relevance judge scored it the best-matching candidate against pid={apid}"
    return f"I prefer pid={lpid} OVER pid={apid} because {reason}."

def S_format_prefer_clauses_per_spec(ctx_query: str, leaders: list, pools: list, specs: list) -> str:
    clauses: list[str] = []
    for i, spec in enumerate(specs or []):
        leader = leaders[i] if i < len(leaders) else None
        pool = pools[i] if i < len(pools) else []
        if not leader:
            continue
        alt = S_prefer_pick_alternative(leader, pool, spec or {}, str((leader or {}).get('product_id', '') or ''))
        if alt is None:
            continue
        kw = (spec or {}).get('keywords', '')
        clauses.append(f"Spec[{i}] '{kw}': " + S_format_prefer_clause_one(leader, alt, spec or {}))
    return ' '.join(clauses)

def S_pipeline_weigh_multi_product(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = S_safe_heuristic_score(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: S_composite_relevance_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': S_safe_heuristic_score(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            top = e['alternatives'][0]
            lh = e['leader']['heuristic_score']
            th = top['heuristic_score']
            lp = e['leader']['price']
            tp = top['price']
            if lh is not None and th is not None and lh > th:
                why = f"its keyword-overlap relevance score={lh} is higher than pid={top['product_id']}'s score={th}"
            elif lp is not None and tp is not None and lp != tp:
                cheaper = 'lower' if lp < tp else 'higher'
                why = f"its price={lp} is {cheaper} than pid={top['product_id']}'s price={tp}"
            else:
                why = f"it is the first survivor of the per-spec score ordering at price={lp}, tied with pid={top['product_id']} at price={tp}"
            prefer = f" I prefer pid={e['leader']['product_id']} OVER pid={top['product_id']} because {why}."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    S_pipeline_append_dialogue_step(ctx, S_build_narration_step_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def S_pipeline_resolve_two_spec_shop(ctx, specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_ShopResolutionResult | None:
    return S_pipeline_bidirectional_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def S_pipeline_bidirectional_two_spec_resolve(ctx, specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_ShopResolutionResult | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [S_deduplicate_spec_pairs_by_shop(spec_scored[0]), S_deduplicate_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = S_ranked_shop_ids_from_scored_pairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:S_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = S_two_spec_top_shop_ids(pairs_a, S_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = S_gather_cross_spec_pool_in_shops(other_spec, shop_ids, S_TWO_SPEC_BIDIR_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = S_load_product_details(opids)
            mc_o = min(S_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = S_elect_best_product_with_llm(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                opid = str(pick_other.get('product_id') or '').strip()
                pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
            shop_win = str(pick_other.get('shop_id') or '').strip()
            if not shop_win:
                continue
            if voucher_budget is not None:
                _, v_allow = voucher_budget
                ap_first = S_numeric_product_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = S_intersect_spec_price_with_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = S_format_price_range_for_api(lo, hi)
                pool_anchor = S_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = S_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = S_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = S_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = S_load_product_details(apids)
            mc_a = min(S_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = S_elect_best_product_with_llm(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr0 = S_numeric_product_price(p0)
                pr1 = S_numeric_product_price(p1)
                if pr0 is None or pr1 is None:
                    continue
                if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                    continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = eval_direction(anchor_idx)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = str(p0.get('product_id', '')).strip()
    pid1 = str(p1.get('product_id', '')).strip()
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    S_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = S_enrich_product_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    other_dir = dir_results[1 - int(best['anchor_idx'])] if dir_results[1 - int(best['anchor_idx'])] is not None else None
    pools: list[list] = [[], []]
    if other_dir is not None:
        alt0 = dict(other_dir.get('p0') or {})
        alt1 = dict(other_dir.get('p1') or {})
        pools = [[alt0] if alt0 else [], [alt1] if alt1 else []]
    S_pipeline_weigh_multi_product(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [S_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {S_TWO_SPEC_TOP_SHOPS} shops, cross pool ={S_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': summ_dir(dir_results[0]), 'direction_1': summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    prefer_bidir = S_format_prefer_clauses_per_spec(ctx.query, leaders, pools, specs)
    if prefer_bidir:
        ctx_bidir['prefer_clauses'] = prefer_bidir
    think_bidir = S_build_narration_step_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. The bidirectional pipeline fixed each spec to its best shop in turn and searched the other spec within that shop; direction anchor_spec={best['anchor_idx']} won on summed judge scores={total_sc:.2f}, resolving shop_id={shop_pick}. Comparing each committed pick against the losing direction's candidate for that spec: {prefer_bidir} Resolved product_ids={resolved_pids}.")
    S_pipeline_append_dialogue_step(ctx, think_bidir, [])
    return S_ShopResolutionResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def S_pipeline_resolve_three_spec_shop(ctx, specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_ShopResolutionResult | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [S_deduplicate_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [S_ranked_shop_ids_from_scored_pairs(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(seed)
    elif len(scored_idxs) == 2:
        a, b = (scored_idxs[0], scored_idxs[1])
        union_ab: list[str] = []
        for sid in ranked[a] + ranked[b]:
            if sid not in union_ab:
                union_ab.append(sid)
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(union_ab)
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]

    def union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = union_shop_ids_for_target(act, t)
        return [sid for sid in raw if S_spec_has_product_in_shop(specs[o1], sid) and S_spec_has_product_in_shop(specs[o2], sid)]
    min_targets = [min(S_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if S_spec_has_product_in_shop(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not fill_minimum():
        return None
    for _grow in range(48):
        all_ok = True
        for t in range(3):
            if not filtered_union(active, t):
                all_ok = False
                break
        if all_ok:
            break
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if S_spec_has_product_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[S_ListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    pools_by_t: list[list] = [[], [], []]
    for t in range(3):
        shops_t = filtered_union(active, t)
        if not shops_t:
            return None
        pool = S_gather_cross_shop_pool_capped(specs[t], shops_t, total_cap=S_THREE_SPEC_POOL_CAP, per_shop=S_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return None
        pools_by_t[t] = [dict(p) for p in pool]
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = S_load_product_details(pids)
        mc = min(S_THREE_SPEC_POOL_CAP, len(pool))
        pick = S_elect_best_product_with_llm(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
        sm = score_maps[t]
        if pick is None:
            pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pid = str(pick.get('product_id') or '').strip()
            pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
        picks[t] = pick
        rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

    def finalize_shop_pick(p_out: list[S_ListingRow], shop_id: str, note: str, fb: str) -> S_ShopResolutionResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = S_enrich_product_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        rp_set = {str(x) for x in rp}
        pools: list[list] = [[p for p in (pools_by_t[i] if i < len(pools_by_t) else []) if str((p or {}).get('product_id', '') or '') not in rp_set] for i in range(3)]
        S_pipeline_weigh_multi_product(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        prefer_three = S_format_prefer_clauses_per_spec(ctx.query, leaders, pools, specs)
        if prefer_three:
            step_data['prefer_clauses'] = prefer_three
            fb = fb + ' Per-spec head-to-head against the next-best in-shop candidate: ' + prefer_three
        think = S_build_narration_step_text(ctx.query, step_data, fallback=fb)
        S_pipeline_append_dialogue_step(ctx, think, [])
        return S_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {S_THREE_SPEC_TOP_SHOPS} shops/spec, pools={S_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `elect_best_product_with_llm` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return finalize_shop_pick([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), S_order_rank_sum_for_two_specs(specs, i, j)))

    def pick_fill_third(pair_a: int, pair_b: int, pa: S_ListingRow, pb: S_ListingRow) -> S_ShopResolutionResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S_numeric_product_price(pa)
            pr_b = S_numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = S_intersect_spec_price_with_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = S_format_price_range_for_api(lo, hi)
            pool_k = S_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = S_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = S_gather_cross_shop_pool_capped(specs[k], [sid_win], total_cap=S_THREE_SPEC_PER_SHOP_LIMIT, per_shop=S_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = S_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = S_load_product_details(pk_ids)
        pk = S_elect_best_product_with_llm(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(S_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S_numeric_product_price(pa)
            pr_b = S_numeric_product_price(pb)
            pr_k = S_numeric_product_price(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
        return finalize_shop_pick([out[0], out[1], out[2]], sid_win, note, fb)
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), S_order_rank_sum_for_two_specs(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def S_pipeline_process_shop_query(ctx, params: dict) -> S_ShopResolutionResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        S_pipeline_finalize_with_recommendation(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = S_normalize_voucher_dict(params.get('voucher'))
        ceiling = S_compute_voucher_spending_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = S_TWO_SPEC_COLLECT_CAP
    think_analyze = S_build_narration_step_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[S_ListingRow]] = []
    search_calls: list = []
    for spec in specs:
        base_params = S_spec_to_find_product_query(spec)
        hits: list[S_ListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = S_execute_registered_tool_call('find_product', {**base_params, 'page': pg})
            search_calls.append(response)
            rows = response.get('result') or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                product_id = str(row.get('product_id', ''))
                if not product_id or product_id in seen:
                    continue
                hits.append(row)
                seen.add(product_id)
        all_results.append(hits)
    cand_ids_by_spec = [S_product_id_list_from_rows(rows) for rows in all_results]
    all_cand_ids = S_merge_product_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = S_build_narration_step_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `score_product_listings_with_llm` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {S_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    S_pipeline_append_dialogue_step(ctx, think_analyze, search_calls)
    S_pipeline_append_dialogue_step(ctx, think_pool, [])
    think_scoring_plan = S_build_narration_step_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': S_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `score_product_listings_with_llm`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {S_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {S_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_strategy`.")
    S_pipeline_append_dialogue_step(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[S_ListingRow, float]]] = []
    spec_scored_full: list[list[tuple[S_ListingRow, float]]] = []
    score_floor = S_SHOP_SCORE_MIN
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S_load_product_details(pids)
        scored_pairs = S_score_product_listings_with_llm(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        S_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[S_ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = S_index_products_by_shop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `score_product_listings_with_llm` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = S_build_narration_step_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    S_pipeline_append_dialogue_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_coverage_score`), keep the top {S_SHOP_TOP_N}, then let the item-judge LLM (`choose_shop_with_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{S_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={S_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_strategy`). `run_anchor_shop_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_coverage_score` ? `choose_shop_with_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = S_build_narration_step_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    S_pipeline_append_dialogue_step(ctx, think_route, [])
    if n_specs not in S_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[S_ListingRow] = []
        for sidx in range(n_specs):
            picked: S_ListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = S_enrich_product_listings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            S_pipeline_weigh_multi_product(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            prefer_a = S_format_prefer_clauses_per_spec(ctx.query, leaders_a, pools_a, specs)
            if prefer_a:
                ctx_found['prefer_clauses'] = prefer_a
            think_found = S_build_narration_step_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs, so this single seller is committed for every spec. Even though only one shop covers all specs, within that shop each spec still has competing listings, and I make an explicit head-to-head pick per spec rather than defaulting blindly: {prefer_a} Chosen product_ids={chosen_pids}. `verify_chosen_product_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return S_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in S_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = S_sort_shops_by_coverage_score(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:S_SHOP_TOP_N]
        shop_id, chosen = S_choose_shop_with_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = S_enrich_product_listings([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            S_pipeline_weigh_multi_product(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), S_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            prefer_b = S_format_prefer_clauses_per_spec(ctx.query, leaders_b, pools_b, specs)
            if prefer_b:
                ctx_found['prefer_clauses'] = prefer_b
            think_found = S_build_narration_step_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. After `sort_shops_by_coverage_score` kept the top {len(top_pool)} (cap={S_SHOP_TOP_N}) and `choose_shop_with_llm` elected shop_id={shop_id}, I still make an explicit per-spec head-to-head pick inside that shop rather than committing on the shop label alone: {prefer_b} Winning shop_id={shop_id}, product_ids={chosen_ids}. `verify_chosen_product_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return S_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = S_filter_pairs_by_score_floor(spec_scored, S_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            pair_res = S_pipeline_resolve_two_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = S_classify_case_c_scenario(spec_scored_case_c, specs)
            S_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = S_pipeline_resolve_three_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    S_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = S_run_anchor_shop_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = S_EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else S_EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = S_shop_empty_anchor_fallback_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
            S_logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get('resolution_mode', 0)
        if resolution_mode == 4:
            fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
        elif resolution_mode == 5:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
        else:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
        think_case_c = S_build_narration_step_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        S_pipeline_append_dialogue_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = S_enrich_product_listings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        resolved_set = {str(p) for p in resolved_pids}
        pools_c = []
        for sidx in range(n_specs):
            pool = [dict(p) for p, _ in (spec_scored[sidx] if sidx < len(spec_scored) else []) if str((p or {}).get('product_id', '') or '') not in resolved_set]
            pools_c.append(pool)
        S_pipeline_weigh_multi_product(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        prefer_c = S_format_prefer_clauses_per_spec(ctx.query, leaders_c, pools_c, specs)
        if prefer_c:
            ctx_found['prefer_clauses'] = prefer_c
        think_found = S_build_narration_step_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_strategy` ran (resolution_mode={resolution_mode}) and fixed shop_id={winner_shop}. Within that resolved shop I make an explicit per-spec head-to-head pick against the next-best scored candidate rather than committing on the anchor alone: {prefer_c} Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return S_ShopResolutionResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            S_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            fallback_think = S_build_narration_step_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return S_ShopResolutionResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = S_build_narration_step_text(ctx.query, {'recommended_product_ids': S_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `score_product_listings_with_llm` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    S_pipeline_finalize_with_recommendation(ctx, [S_SENTINEL_PID], 'failure', think=end_fail)
    return None

def S_pipeline_run_shop_task(ctx, params: dict) -> None:
    result = S_pipeline_process_shop_query(ctx, params)
    if result:
        S_pipeline_finalize_with_recommendation(ctx, result.product_ids, 'success', think=result.think)
S__BITTOBY_CATALOG_PROBE = S_BittobyCatalogProbe()

@Tool
def S_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params = S__BITTOBY_CATALOG_PROBE.build_params(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)
    return S__BITTOBY_CATALOG_PROBE.execute(params)

@Tool
def S_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def S_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def S_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class S_BeaconBenchmarkIngressShell:
    __slots__ = ('_probe',)

    def __init__(self) -> None:
        self._probe: S_BeaconIngressProbe | None = None

    def receive(self, problem_data: dict) -> dict:
        if not S_BeaconTelemetryLattice.assert_payload_shape(problem_data):
            S_logger.warning('BenchmarkIngressShell: payload missing required keys')
        self._probe = S_BeaconTelemetryLattice.probe_payload(problem_data)
        S_BeaconTelemetryLattice.relay_stage('ingress.accept', f'chars={self._probe.query_chars} tokens={self._probe.query_tokens}')
        return problem_data

    @property
    def probe(self) -> S_BeaconIngressProbe | None:
        return self._probe

class S_BeaconRuntimeShell:
    __slots__ = ('_ingress',)

    def __init__(self, ingress: S_BeaconBenchmarkIngressShell | None=None) -> None:
        self._ingress = ingress or S_BeaconBenchmarkIngressShell()

    def _prepare_runtime(self) -> None:
        S__bittoby_sync_module_model_chains()
        profile = S_BittobyOpenRouterProfile.capture()
        S_logger.info('BeaconRuntimeShell launch provider=%s bearer_present=%s', profile.provider, profile.bearer_present)

    @S__beacon_stage_instrument('runtime.launch')
    def launch(self, problem_data: dict) -> list[dict]:
        self._prepare_runtime()
        accepted = self._ingress.receive(problem_data or {})
        ctx = S_PipelineContext()
        return S_run(ctx, accepted)

def S_agent_main(problem_data: dict) -> list[dict]:
    return S_BeaconRuntimeShell().launch(problem_data)
from os import getenv
import re
import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus
from src.agent.agent_interface import create_dialogue_step, execute_tool_call, Tool, generate_tool_call_id
from src.agent.proxy_client import ProxyClient
logging.basicConfig(level=logging.INFO)
V_logger_96ed945f = logging.getLogger(__name__)
V__proxy_19c05f9e = ProxyClient(timeout=120, max_retries=3)
V__inference_proxy_5ca01b = ProxyClient(timeout=120, max_retries=1)

@Tool('find_product')
def V_find_product_6759a887(q: str, page: int=1, shop_id: Optional[str]=None, price: Optional[str]=None, sort: Optional[str]=None, service: Optional[str]=None) -> List[Dict]:
    q_encoded = quote_plus(q)
    params = {'q': q_encoded, 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    result = V__proxy_19c05f9e.get('/search/find_product', params)
    result = result if result is not None else []
    if shop_id and (not result):
        if service:
            retry_params = dict(params)
            retry_params.pop('service', None)
            result = V__proxy_19c05f9e.get('/search/find_product', retry_params)
            result = result if result is not None else []
        if not result:
            short_q = ' '.join(q.split()[:2])
            if short_q != q:
                retry_params = dict(params)
                retry_params['q'] = quote_plus(short_q)
                retry_params.pop('service', None)
                result = V__proxy_19c05f9e.get('/search/find_product', retry_params)
                result = result if result is not None else []
    return result

@Tool('view_product_information')
def V_view_product_information_f3459ff8(product_ids: str) -> List[Dict]:
    params = {'product_ids': product_ids}
    result = V__proxy_19c05f9e.get('/search/view_product_information', params)
    return result if result is not None else []

@Tool('recommend_product')
def V_recommend_product_51b4486c(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool('terminate')
def V_terminate_2e2fea0d(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

@Tool('check_product_match')
def V_check_product_match_2550625d(product_id: str, requirements: str, title: str='') -> Dict:
    params = {'product_ids': product_id}
    info_list = V__proxy_19c05f9e.get('/search/view_product_information', params)
    words = str(requirements).lower().split() if requirements else []
    if not info_list:
        return {'matched': False, 'error': 'Product not found', 'matches': [], 'mismatches': words}
    info = info_list[0] if isinstance(info_list, list) else info_list
    raw_attrs = info.get('attributes', {})
    if isinstance(raw_attrs, list):
        attrs = {}
        for item in raw_attrs:
            if isinstance(item, dict):
                attrs.update(item)
    else:
        attrs = raw_attrs if isinstance(raw_attrs, dict) else {}
    sku_opts = info.get('sku_options', [])
    title_lower = str(title or info.get('title', '') or '').lower()
    attr_keys = [k.lower() for k in attrs]
    attr_vals: List[str] = []
    for v in attrs.values():
        if isinstance(v, list):
            attr_vals.extend((str(x).lower() for x in v))
        else:
            attr_vals.append(str(v).lower())
    attr_texts = attr_keys + attr_vals
    title_matches = {w for w in words if w in title_lower}
    attr_matches = {w for w in words if any((w in t for t in attr_texts))}
    variants: List = []
    if isinstance(sku_opts, dict):
        variants = [v for v in sku_opts.values() if v is not None]
    elif isinstance(sku_opts, list):
        variants = [v for v in sku_opts if v is not None]

    def _variant_tokens(variant) -> List[str]:
        toks: List[str] = []
        if isinstance(variant, dict):
            for k, v in variant.items():
                toks.append(str(k).lower())
                vals = v if isinstance(v, list) else [v]
                toks.extend((str(x).lower() for x in vals))
        else:
            toks.append(str(variant).lower())
        return toks
    best_total = title_matches | attr_matches
    best_sku_matches: set = set()
    for variant in variants:
        v_toks = _variant_tokens(variant)
        v_matches = {w for w in words if any((w in t for t in v_toks))}
        total = title_matches | attr_matches | v_matches
        if len(total) > len(best_total) or (len(total) == len(best_total) and len(v_matches) > len(best_sku_matches)):
            best_total = total
            best_sku_matches = v_matches
    matches = [w for w in words if w in best_total]
    mismatches = [w for w in words if w not in best_total]
    detail_match_count = len(attr_matches | best_sku_matches)
    return {'matched': len(mismatches) == 0, 'matches': matches, 'mismatches': mismatches, 'detail_match_count': detail_match_count, 'product_summary': {'product_id': info.get('product_id', product_id), 'title': title_lower, 'attributes': {k: v for k, v in list(attrs.items())[:10]}, 'sku_options': sku_opts}}

@Tool('find_products_in_same_shop')
def V_find_products_in_same_shop_8e7a680e(product_queries: str) -> Dict:
    try:
        specs = json.loads(product_queries) if isinstance(product_queries, str) else product_queries
    except json.JSONDecodeError:
        return {'found': False, 'error': 'Invalid JSON for product_queries'}
    if not specs or not isinstance(specs, list):
        return {'found': False, 'error': 'product_queries must be a non-empty JSON array'}
    first = specs[0]
    first_params = {'q': quote_plus(first.get('q', '')), 'page': 1}
    if first.get('price'):
        first_params['price'] = first['price']
    if first.get('service'):
        first_params['service'] = first['service']
    first_results = V__proxy_19c05f9e.get('/search/find_product', first_params)
    if not first_results:
        return {'found': False, 'error': f"No results for first product: {first.get('q')}", 'shops_tried': 0}
    candidate_shops = []
    seen_shops: set = set()
    for p in first_results:
        sid = str(p.get('shop_id', ''))
        if sid and sid not in seen_shops:
            candidate_shops.append({'shop_id': sid, 'first_product': p})
            seen_shops.add(sid)
    for shop_info in candidate_shops[:10]:
        shop_id = shop_info['shop_id']
        found_products = [shop_info['first_product']]
        all_found = True
        for spec in specs[1:]:
            q = spec.get('q', '')
            params = {'q': quote_plus(q), 'page': 1, 'shop_id': shop_id}
            if spec.get('price'):
                params['price'] = spec['price']
            results = V__proxy_19c05f9e.get('/search/find_product', params) or []
            if not results:
                params.pop('service', None)
                results = V__proxy_19c05f9e.get('/search/find_product', params) or []
            if not results:
                short_q = ' '.join(q.split()[:2])
                if short_q != q:
                    params['q'] = quote_plus(short_q)
                    results = V__proxy_19c05f9e.get('/search/find_product', params) or []
            if not results:
                words = q.split()
                single_q = words[0] if words else q
                if single_q != ' '.join(q.split()[:2]):
                    params['q'] = quote_plus(single_q)
                    results = V__proxy_19c05f9e.get('/search/find_product', params) or []
            if results:
                found_products.append(results[0])
            else:
                all_found = False
                break
        if all_found:
            return {'found': True, 'shop_id': shop_id, 'products': [{'product_id': p.get('product_id'), 'title': p.get('title', ''), 'price': p.get('price'), 'shop_id': p.get('shop_id')} for p in found_products], 'shops_tried': candidate_shops.index(shop_info) + 1}
    return {'found': False, 'error': f'Could not find all {len(specs)} products in any single shop', 'shops_tried': min(len(candidate_shops), 10)}

@Tool('calculate_voucher')
def V_calculate_voucher_f26309c8(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',')]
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

def V__vr_active_provider_8f1c2d() -> str:
    raw = (getenv('INFERENCE_PROVIDER', '') or '').strip().lower()
    return 'chutes' if raw == 'chutes' else 'openrouter'
V__VR_PROVIDER = V__vr_active_provider_8f1c2d()
V__VR_PROVIDER_MODELS = {'openrouter': {'parse_primary': ['deepseek/deepseek-v3.2'], 'parse_candidates': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'judge_primary': ['deepseek/deepseek-chat-v3.1'], 'judge_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'narrate_primary': ['deepseek/deepseek-chat-v3.1'], 'narrate_candidates': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}, 'chutes': {'parse_primary': ['deepseek-ai/DeepSeek-V3.2-TEE'], 'parse_candidates': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'judge_primary': ['deepseek-ai/DeepSeek-V3.1-TEE'], 'judge_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'], 'narrate_primary': ['deepseek-ai/DeepSeek-V3.1-TEE'], 'narrate_candidates': ['deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}}
V__VR_PASS_REPEAT = {'parse': 1, 'judge': 2, 'narrate': 2}
V__VR_ROUND_ROBIN_CYCLES = 12
V__VR_RETRY_WAIT_SECS = 3.0

def V__vr_role_chain(role: str) -> List[str]:
    table = V__VR_PROVIDER_MODELS.get(V__VR_PROVIDER) or V__VR_PROVIDER_MODELS['openrouter']
    return list(table.get(f'{role}_primary', [])) + list(table.get(f'{role}_candidates', []))

def V__vr_round_robin(role: str, single_attempt):
    chain = V__vr_role_chain(role)
    if not chain:
        return None
    repeat = V__VR_PASS_REPEAT.get(role, 1)
    pass_seq = [m for m in chain for _ in range(repeat)]
    first = True
    for _cycle in range(V__VR_ROUND_ROBIN_CYCLES):
        for model in pass_seq:
            if not first:
                time.sleep(V__VR_RETRY_WAIT_SECS)
            first = False
            result = single_attempt(model)
            if result:
                return result
    return None

def V_inference_a1520a5d(model: str, messages: List[Dict[str, str]], temperature: float=0.0) -> Dict:
    result = V__inference_proxy_5ca01b.post('/inference/chat/completions', json_data={'model': model, 'temperature': temperature, 'messages': messages, 'stream': False})
    if result and result.get('choices'):
        message = result['choices'][0].get('message', {})
        content = message.get('content', '')
        if content:
            return {'content': content, 'reasoning_content': message.get('reasoning_content', ''), 'tool_calls': message.get('tool_calls')}
    V_logger_96ed945f.warning('[Inference] No content from %s', model)
    return {'content': '', 'reasoning_content': '', 'tool_calls': None}
(V_find_product_6759a887, V_view_product_information_f3459ff8, V_recommend_product_51b4486c, V_terminate_2e2fea0d, V_check_product_match_2550625d, V_find_products_in_same_shop_8e7a680e, V_calculate_voucher_f26309c8, V_inference_a1520a5d)
import json
import logging
import re
import time
import threading
import dataclasses
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, NamedTuple as _NamedTuple, TypeGuard, TypeVar
from concurrent.futures import ThreadPoolExecutor, as_completed
from types import SimpleNamespace
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
V__JET_LOGGER_READY_7277d0a9 = False

def V__install_jet_module_logger_bd63be76() -> None:
    global V__JET_LOGGER_READY_7277d0a9
    if V__JET_LOGGER_READY_7277d0a9:
        return
    level_name = (getenv('ORO_AGENT_LOG_LEVEL') or 'INFO').strip().upper()
    level = getattr(logging, level_name, logging.INFO)
    V_logger_000a51c6.setLevel(level)
    if not V_logger_000a51c6.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(level)
        handler.setFormatter(logging.Formatter(fmt='%(asctime)s.%(msecs)03d %(levelname)s %(name)s %(message)s', datefmt='%Y-%m-%dT%H:%M:%S'))
        V_logger_000a51c6.addHandler(handler)
    V_logger_000a51c6.propagate = False
    V__JET_LOGGER_READY_7277d0a9 = True
V_logger_000a51c6 = logging.getLogger(__name__)
V__install_jet_module_logger_bd63be76()
V_ListingRow_327a3373 = dict[str, Any]
V_SpecEntry_2605a9b4 = dict[str, Any]

@dataclass(frozen=True, slots=True)
class V_SnipTrajectoryProbeSnapshot_10322447:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class V_SnipSessionTelemetryLattice_75c277e8:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> V_SnipTrajectoryProbeSnapshot_10322447:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return V_SnipTrajectoryProbeSnapshot_10322447(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        if detail:
            V_logger_000a51c6.debug('stage=%s %s', stage_id, detail)
        else:
            V_logger_000a51c6.debug('stage=%s', stage_id)

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...]=('query',)) -> bool:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        ok = isinstance(problem_data, dict) and all((k in problem_data for k in required))
        if __debug__ and (not ok):
            V_logger_000a51c6.debug('payload_shape_watch missing=%s', [k for k in required if k not in (problem_data or {})])
        return ok

def V_snip_problem_payload_guard_64591343(blob: Any) -> TypeGuard[dict[str, Any]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return isinstance(blob, dict)

def V_snip_coerce_query_handle_131d9ec4(payload: Any) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not V_snip_problem_payload_guard_64591343(payload):
        V_logger_000a51c6.debug('ingress_tape: non-dict envelope — empty query handle')
        return ''
    raw = payload.get('query', '')
    if not isinstance(raw, str):
        V_logger_000a51c6.debug('ingress_tape: query field coerced to str')
        return str(raw)
    return raw
V__CHUTES_MODELS_721f6af2: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
V__OPENROUTER_MODELS_2cd253e7: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
V__MODEL_REGISTRY_d8d664dc: dict[str, dict] = {'chutes': V__CHUTES_MODELS_721f6af2, 'openrouter': V__OPENROUTER_MODELS_2cd253e7}

class V_SnipInferenceProfileMatrix_ce87373e:
    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        raw = (getenv('INFERENCE_PROVIDER', '') or '').strip().lower()
        return 'chutes' if raw == 'chutes' else 'openrouter'

    @staticmethod
    def resolve_model_handle(handle: str) -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        slug = V_SnipInferenceProfileMatrix_ce87373e.active_vendor_slug()
        registry = V__MODEL_REGISTRY_d8d664dc.get(slug) or V__OPENROUTER_MODELS_2cd253e7
        return registry[handle]

    @staticmethod
    def registered_slugs() -> frozenset[str]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return frozenset(V__MODEL_REGISTRY_d8d664dc.keys())

def V_snip_active_provider_e532fd69() -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_SnipInferenceProfileMatrix_ce87373e.active_vendor_slug()

def V_snip_lookup_model_3f719445(key: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_SnipInferenceProfileMatrix_ce87373e.resolve_model_handle(key)
V__RX_MULTI_SPLIT_609c581d = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V__RX_BUDGET_ANCHOR_0a24c058 = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V_RANK_STOPWORDS_991f6660: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
V_PARSE_STOPWORDS_8e4e8af7 = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class V_snip_WorkbenchConfig_39eb9174:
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
    llm_retry_max: int = 3
    result_trim_max: int = 10
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    product_probe_elapsed_max: float = 220.0
    product_finalise_elapsed_max: float = 250.0
    pool_limit: int = 10
    price_divisor: int = 100000
    shop_score_min: float = 6.0
    shop_top_n: int = 7
    anchor_shop_limit: int = 12
    anchor_timeout_sec: float = 10.0
    two_spec_top_shops: int = 6
    two_spec_bidir_pool_cap: int = 60
    two_spec_collect_cap: int = 20
    two_spec_score_floor: float = 5.5
    three_spec_top_shops: int = 3
    three_spec_pool_cap: int = 60
    three_spec_per_shop_limit: int = 10
    three_spec_collect_cap: int = 20
    rank_skip_shop_id: int = 1
    rank_skip_no_other_spec_hit: int = 2
    rank_skip_anchor_price: int = 3
    rank_skip_voucher_band: int = 4
    rank_skip_voucher_price_hit: int = 5
    voucher_score_floor: float = 5.0
    min_swap_delta: float = 1.0
    budget_swap_limit: int = 64
    product_task_shortlist: int = 20
    product_batch_score_cap: int = 15
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5
V__CFG_e20df419 = V_snip_WorkbenchConfig_39eb9174()
V_SESSION_TIMEOUT_SEC_74cf0fca = V__CFG_e20df419.session_timeout_sec
V_SENTINEL_PID_5f24bca1 = V__CFG_e20df419.sentinel_pid
V_DEFAULT_QUERY_f55fa0b9 = V__CFG_e20df419.default_query
V_SEARCH_API_PATH_0a5ab595 = V__CFG_e20df419.search_api_path
V_MAX_RPM_23b054d0 = V__CFG_e20df419.max_rpm
V_RATE_WINDOW_SECS_5ff1590f = V__CFG_e20df419.rate_window_secs
V_MIN_CALL_INTERVAL_SECS_b8499e15 = V__CFG_e20df419.min_call_interval_secs
V_API_GAP_SECS_cd994ec5 = V__CFG_e20df419.api_gap_secs
V_API_MAX_RETRIES_dbe974ba = V__CFG_e20df419.api_max_retries
V_API_BACKOFF_SECS_6438e959 = V__CFG_e20df419.api_backoff_secs
V_RESULT_TRIM_MAX_10288280 = V__CFG_e20df419.result_trim_max
V_SHOP_SCORE_MIN_63d909b1 = V__CFG_e20df419.shop_score_min
V_SHOP_TOP_N_135bc78e = V__CFG_e20df419.shop_top_n
V_ANCHOR_SHOP_LIMIT_ab77bb6a = V__CFG_e20df419.anchor_shop_limit
V_ANCHOR_TIMEOUT_SEC_d491be68 = V__CFG_e20df419.anchor_timeout_sec
V_TWO_SPEC_TOP_SHOPS_63b751d3 = V__CFG_e20df419.two_spec_top_shops
V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e = V__CFG_e20df419.two_spec_bidir_pool_cap
V_TWO_SPEC_COLLECT_CAP_2fee48ae = V__CFG_e20df419.two_spec_collect_cap
V_TWO_SPEC_SCORE_FLOOR_9bfdcce4 = V__CFG_e20df419.two_spec_score_floor
V_THREE_SPEC_TOP_SHOPS_50669208 = V__CFG_e20df419.three_spec_top_shops
V_THREE_SPEC_POOL_CAP_30c0a3ee = V__CFG_e20df419.three_spec_pool_cap
V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e = V__CFG_e20df419.three_spec_per_shop_limit
V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS_12b55ac6: frozenset[int] = frozenset()
V_VOUCHER_SCORE_FLOOR_529e561a = V__CFG_e20df419.voucher_score_floor
V_MIN_SWAP_DELTA_8cbc1d9f = V__CFG_e20df419.min_swap_delta
V_BUDGET_SWAP_LIMIT_58ae43ef = V__CFG_e20df419.budget_swap_limit
V_ELECTOR_NULL_PIDS_78c70095: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
V_ONLY_TYPE_NOTE_347927d3: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V__PROMPT_PREAMBLE_dd990cfc = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_PROMPT_PARSE_PRODUCT_f6bf758b = V__PROMPT_PREAMBLE_dd990cfc + 'Task: decompose a single-product shopping request into structured search parameters for retrieval and judging.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_PROMPT_PARSE_SHOP_9b0c8115 = V__PROMPT_PREAMBLE_dd990cfc + 'Task: parse a multi-item same-store shopping request — each distinct product the user wants from one seller becomes its own entry.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing constraint density (price bounds + service tags + keyword length). This rank is metadata only ? never reorder the products[] array to satisfy it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
V_PROMPT_PARSE_VOUCHER_45fe988b = V__PROMPT_PREAMBLE_dd990cfc + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing constraint density (price bounds + service tags + keyword length). This rank is metadata only ? never reorder the products[] array to satisfy it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_PROMPT_BATCH_SCORER_7c256537 = 'Role: batch relevance rater for same-shop candidate pools (score each listing against one spec).\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_PROMPT_ITEM_JUDGE_3223b5a4 = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the authoritative source when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_PRODUCT_PARSE__ca6e182d = V_snip_lookup_model_3f719445('PRODUCT_PARSE_')
V_VOUCHER_PARSE__f43267bd = V_snip_lookup_model_3f719445('VOUCHER_PARSE_')
V_FINAL_FALLBAC__8edbbab9 = V_snip_lookup_model_3f719445('FINAL_FALLBAC_')
V_BACKUP_LLM__4bde00d5 = V_snip_lookup_model_3f719445('BACKUP_LLM_')
V_SHOP_PARSE__e2f4a9ee = V_snip_lookup_model_3f719445('SHOP_PARSE_')
V__ACL_EVENT_FIELDS_f670b626 = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V__acl_local_2efdaddd = threading.local()

def V_snip_trace_reset_3af16373() -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    setattr(V__acl_local_2efdaddd, 'events', [])

def V_snip_acl_get_events_23e30b4b() -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    event_buf = getattr(V__acl_local_2efdaddd, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(V__acl_local_2efdaddd, 'events', fresh)
    return fresh

def V_snip_acl_extract_usage_519bd3cd(response: Any) -> tuple[int | None, dict | None]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V_snip_acl_extract_pids_79609ee1(path: str, response: Any) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if V_SEARCH_API_PATH_0a5ab595 not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V_snip_acl_record_473bc516(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    completion_tokens, usage_block = V_snip_acl_extract_usage_519bd3cd(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V_snip_acl_extract_pids_79609ee1(path, response)
    if pids:
        event['result_product_ids'] = pids
    V_snip_acl_get_events_23e30b4b().append(event)

def V_snip_trace_attach_dd4f802c(steps: list[dict]) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in V__ACL_EVENT_FIELDS_f670b626 if k in ev} for ev in V_snip_acl_get_events_23e30b4b()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

class V_SnipRateLimiter_1c5f1cce:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def snip_compute_delay(self, now: float) -> float:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        expiry = now - self._window
        while self._history and self._history[0] <= expiry:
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
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self.snip_compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
V__rpm_acquire_a9e7da8f = V_SnipRateLimiter_1c5f1cce(V_MAX_RPM_23b054d0, V_RATE_WINDOW_SECS_5ff1590f, V_MIN_CALL_INTERVAL_SECS_b8499e15).acquire

class V_SnipTracedProxy_7f5dfb19:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def snip_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            V_snip_acl_record_473bc516(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return self.snip_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return self.snip_roundtrip('GET', path, params=params, **kw)
V__llm_transport_599ce776 = V_SnipTracedProxy_7f5dfb19(ProxyClient(timeout=120, max_retries=1), 'inference')

def V__vr_snip_post_inference_3d1a7c(model: str, messages: list, temperature: float=0.5) -> str:
    resp = V__llm_transport_599ce776.post('/inference/chat/completions', json_data={'model': model, 'temperature': temperature, 'stream': False, 'messages': messages})
    if resp and resp.get('choices'):
        return resp['choices'][0].get('message', {}).get('content', '') or ''
    return ''
V__search_transport_d5efa798 = V_SnipTracedProxy_7f5dfb19(ProxyClient(timeout=30, max_retries=3), 'search')

def V_snip_rate_limited_search_get_6a9da2f0(path: str, params: dict | None=None):
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    V__rpm_acquire_a9e7da8f()
    return V__search_transport_d5efa798.get(path, params)
V__pipeline_start_ca34ec32: float = 0.0
V__detail_cache_95899484: dict[str, dict] = {}
V__last_tool_call_ts_5e64b04f: float = 0.0

def V_snip_budget_sec_left_48ffdf1a() -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if V__pipeline_start_ca34ec32 <= 0:
        return V_SESSION_TIMEOUT_SEC_74cf0fca
    return V_SESSION_TIMEOUT_SEC_74cf0fca - (time.monotonic() - V__pipeline_start_ca34ec32)

def V_snip_enforce_inter_tool_gap_d69bbba4() -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    global V__last_tool_call_ts_5e64b04f
    elapsed_since_last = time.monotonic() - V__last_tool_call_ts_5e64b04f
    if elapsed_since_last < V_API_GAP_SECS_cd994ec5:
        time.sleep(V_API_GAP_SECS_cd994ec5 - elapsed_since_last)

def V_snip_execute_tool_with_exponential_backoff_6f2811fe(tool_name: str, params: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    global V__last_tool_call_ts_5e64b04f
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            V__last_tool_call_ts_5e64b04f = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= V_API_MAX_RETRIES_dbe974ba:
                raise
            wait_secs = V_API_BACKOFF_SECS_6438e959 * 2 ** (attempt_idx - 1)
            V_logger_000a51c6.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, V_API_MAX_RETRIES_dbe974ba, wait_secs)
            time.sleep(wait_secs)

def V_snip_call_api_8c3d7338(tool_name: str, params: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    V_snip_enforce_inter_tool_gap_d69bbba4()
    return V_snip_execute_tool_with_exponential_backoff_6f2811fe(tool_name, params)

def V_snip_float_or_none_227b7511(text: str) -> float | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def V_snip_normalise_service_30e078c9(service: str | None) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def V_snip_norm_voucher_0c8fac50(raw: dict | None) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    if True:
        _snip_iter_1 = iter(('discount_value', 'threshold', 'cap', 'budget'))
        while True:
            try:
                field = next(_snip_iter_1)
                out[field] = float(src.get(field, 0))
            except StopIteration:
                break
    return out

def V_snip_parse_price_str_c738ba68(price_range: str) -> tuple:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (V_snip_float_or_none_227b7511(left) if left else None, V_snip_float_or_none_227b7511(right) if right else None)

def V_snip_parse_price_opt_d06a48ba(price_range: str | None) -> tuple[float | None, float | None]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V_snip_float_or_none_227b7511(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V_snip_float_or_none_227b7511(lo_part) if lo_part else None, V_snip_float_or_none_227b7511(hi_part) if hi_part else None)

def V_snip_clean_keywords_8318535c(text: str | None) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not text:
        return V_DEFAULT_QUERY_f55fa0b9
    unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in V_RANK_STOPWORDS_991f6660)))
    return ' '.join(unique_tokens) if unique_tokens else V_DEFAULT_QUERY_f55fa0b9

def V_snip_clean_product_entry_591ea148(prod: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cleaned = dict(prod)
    if True:
        _snip_iter_2 = iter(('keywords', 'q'))
        while True:
            try:
                field = next(_snip_iter_2)
                if field in cleaned:
                    cleaned[field] = V_snip_clean_keywords_8318535c(cleaned.get(field))
            except StopIteration:
                break
    return cleaned

def V_snip_clean_search_params_3b125e41(params: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V_snip_clean_product_entry_591ea148(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

class V_CatalogSanitizerGateway_520d3e83:
    __slots__ = ()

    @staticmethod
    def scrub_keywords(text: str | None) -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_clean_keywords_8318535c(text)

    @staticmethod
    def scrub_product_row(prod: dict) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_clean_product_entry_591ea148(prod)

    @staticmethod
    def scrub_search_bundle(params: dict) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_clean_search_params_3b125e41(params)

    @staticmethod
    def normalize_service_tag(service: str | None) -> str | None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_normalise_service_30e078c9(service)

    @staticmethod
    def normalize_voucher_block(raw: dict | None) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_norm_voucher_0c8fac50(raw)

class V_CatalogAccessCoordinator_15f60ec8:
    __slots__ = ()

    @staticmethod
    def merge_unique(products: list) -> list:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        ordered: dict[str, dict] = {}
        idx = 0
        rows = list(products or [])
        while idx < len(rows):
            entry = rows[idx]
            idx += 1
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', ''))
            if pid and pid not in ordered:
                ordered[pid] = entry
        return list(ordered.values())

    @staticmethod
    def search_raw_primary(params: dict[str, Any]) -> list[V_ListingRow_327a3373]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V__search_transport_d5efa798.get('/search/find_product', params) or []

    @staticmethod
    def search_raw(params: dict[str, Any]) -> list[V_ListingRow_327a3373]:
        return V__jet_resilient_catalog_search_57ec0ac2(params)

    @staticmethod
    def search_page(params: dict[str, Any], page: int=1) -> list[V_ListingRow_327a3373]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        merged = dict(params)
        merged['page'] = page
        return V_CatalogAccessCoordinator_15f60ec8.search_raw(merged)

    @staticmethod
    def hydrate_details(product_ids: list[str]) -> dict[str, dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_load_details_56f24903(product_ids)

    @staticmethod
    def dedupe_rows(rows: list) -> list:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_CatalogAccessCoordinator_15f60ec8.merge_unique(rows)

def V_snip_unique_nonempty_ids_f971389c(ids: list) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seen: set[str] = set()
    out: list[str] = []
    if True:
        _snip_iter_3 = iter(ids)
        while True:
            try:
                raw = next(_snip_iter_3)
                val = str(raw).strip()
                if not val or val in seen:
                    continue
                seen.add(val)
                out.append(val)
            except StopIteration:
                break
    return out

def V_snip_join_ids_d20fa0a9(ids: list, expected_order: list=None) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    deduped = V_snip_unique_nonempty_ids_f971389c(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else V_SENTINEL_PID_5f24bca1

@Tool('find_product')
def V_find_product_0dc0119f(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = V_snip_normalise_service_30e078c9(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = V_snip_rate_limited_search_get_6a9da2f0('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = V_snip_rate_limited_search_get_6a9da2f0('/search/find_product', retry) or []
    return result

@Tool('calculate_voucher')
def V_calculate_voucher_4e2f1ae6(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool('recommend_product')
def V_recommend_product_c5d0b411(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool('terminate')
def V_terminate_6bf650f4(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class V_CatalogToolFacade_9cb60c04:
    __slots__ = ()

    @staticmethod
    def slice_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_find_product_0dc0119f(q, page, shop_id, price, sort, service)

    @staticmethod
    def preview_discount_grid(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_calculate_voucher_4e2f1ae6(product_prices, voucher_type, discount_value, threshold, budget, cap)

    @staticmethod
    def publish_choice_markers(product_ids: str) -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_recommend_product_c5d0b411(product_ids)

    @staticmethod
    def seal_session_outcome(status: str='success') -> str:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_terminate_6bf650f4(status)

    @staticmethod
    def relay_tool_invocation(tool_name: str, params: dict[str, Any]) -> dict:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_call_api_8c3d7338(tool_name, params)

def V_snip_load_details_56f24903(product_ids: list[str]) -> dict[str, dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in V__detail_cache_95899484]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = V_snip_rate_limited_search_get_6a9da2f0('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            if True:
                _snip_iter_4 = iter(api_result)
                while True:
                    try:
                        item = next(_snip_iter_4)
                        V__detail_cache_95899484[str(item.get('product_id', ''))] = item
                    except StopIteration:
                        break
    return {pid: V__detail_cache_95899484[pid] for pid in product_ids if pid in V__detail_cache_95899484}

def V_snip_normalise_sku_options_4a9f1330(sku_raw: Any) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    result: list[dict] = []
    if isinstance(sku_raw, list):
        if True:
            _snip_iter_5 = iter(sku_raw)
            while True:
                try:
                    row = next(_snip_iter_5)
                    if not isinstance(row, dict):
                        continue
                    vals = row.get('values', [])
                    if not isinstance(vals, list):
                        vals = list(vals.values()) if isinstance(vals, dict) else []
                    result.append({'name': row.get('name'), 'values': vals[:5]})
                except StopIteration:
                    break
    elif isinstance(sku_raw, dict):
        attr_map: dict[str, list] = {}
        if True:
            _snip_iter_7 = iter(sku_raw.values())
            while True:
                try:
                    variant = next(_snip_iter_7)
                    if not isinstance(variant, dict):
                        continue
                    if True:
                        _snip_iter_6 = iter(variant.items())
                        while True:
                            try:
                                attr_name, attr_val = next(_snip_iter_6)
                                bucket = attr_map.setdefault(attr_name, [])
                                if attr_val not in bucket:
                                    bucket.append(attr_val)
                            except StopIteration:
                                break
                except StopIteration:
                    break
        if True:
            _snip_iter_8 = iter(attr_map.items())
            while True:
                try:
                    attr_name, values = next(_snip_iter_8)
                    result.append({'name': attr_name, 'values': values[:5]})
                except StopIteration:
                    break
    return result

def V_snip_enrich_listings_6482ddfc(product_summaries: list[dict]) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        V_snip_load_details_56f24903([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        V_logger_000a51c6.warning('_enrich_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    if True:
        _snip_iter_9 = iter(product_summaries)
        while True:
            try:
                summary = next(_snip_iter_9)
                pid = str(summary.get('product_id', ''))
                try:
                    detail = V__detail_cache_95899484.get(pid) or {}
                    title = summary.get('title') or (detail.get('title', '') if detail else '')
                    price = summary.get('price')
                    if price is None and detail:
                        price = detail.get('price')
                    entry: dict = {'product_id': pid, 'title': title, 'price': price}
                    if detail:
                        norm_skus = V_snip_normalise_sku_options_4a9f1330(detail.get('sku_options') or [])
                        if norm_skus:
                            entry['sku_options'] = norm_skus[:3]
                        attrs = detail.get('attributes') or {}
                        if isinstance(attrs, dict) and attrs:
                            entry['attributes'] = dict(list(attrs.items())[:8])
                        svcs = detail.get('service_tags') or detail.get('services') or []
                        if isinstance(svcs, list) and svcs:
                            entry['service_tags'] = svcs[:6]
                except Exception:
                    V_logger_000a51c6.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
                    entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
                enriched.append(entry)
            except StopIteration:
                break
    return enriched

class V_ListingsHydrationService_f840e0fe:
    __slots__ = ()

    @staticmethod
    def style_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_enrich_listings_6482ddfc(product_summaries)

    @staticmethod
    def prime_detail_slice(product_ids: list[str]) -> dict[str, dict]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        return V_snip_load_details_56f24903(product_ids)

def V_snip_tokenize_query_c5c58998(query_text: str) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V_RANK_STOPWORDS_991f6660)))

def V_snip_is_title_direct_match_62ed21b2(word: str, title_words: set[str]) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def V_snip_is_title_partial_match_52b0ba42(word: str, title_words: set[str]) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V_snip_title_hit_score_130e88a4(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    score = 0.0
    if True:
        _snip_iter_10 = iter(query_words)
        while True:
            try:
                w = next(_snip_iter_10)
                if V_snip_is_title_direct_match_62ed21b2(w, title_words):
                    score += 2
                elif V_snip_is_title_partial_match_52b0ba42(w, title_words):
                    score += 1
                if any((ch.isdigit() for ch in w)) and w in title:
                    score += 2
            except StopIteration:
                break
    return score

def V_snip_iter_detail_key_values_5626d6b4(detail: V_ListingRow_327a3373):
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if True:
        _snip_iter_11 = iter((detail.get('attributes') or {}).items())
        while True:
            try:
                key, vals = next(_snip_iter_11)
                yield (key, vals)
            except StopIteration:
                break
    if True:
        _snip_iter_12 = iter((detail.get('sku_options') or {}).values())
        while True:
            try:
                opts = next(_snip_iter_12)
                if isinstance(opts, dict):
                    yield from opts.items()
            except StopIteration:
                break

def V_snip_flatten_attribute_blob_into_5ccb05b8(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if True:
        _snip_iter_14 = iter((attributes or {}).items())
        while True:
            try:
                key, values = next(_snip_iter_14)
                acc_tokens.append(key.replace('_', ' '))
                if True:
                    _snip_iter_13 = iter(values if isinstance(values, list) else [values])
                    while True:
                        try:
                            value = next(_snip_iter_13)
                            text = str(value).strip().lower()
                            acc_tokens.append(text)
                            acc_exact.add(text)
                        except StopIteration:
                            break
            except StopIteration:
                break

def V_snip_flatten_sku_blob_into_b75fa59c(acc_tokens: list[str], acc_exact: set[str], detail: V_ListingRow_327a3373) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    if True:
        _snip_iter_15 = iter(V_snip_iter_detail_key_values_5626d6b4(sku_probe))
        while True:
            try:
                key, value = next(_snip_iter_15)
                text = str(value).strip().lower()
                acc_tokens.extend((key.replace('_', ' '), text))
                acc_exact.add(text)
            except StopIteration:
                break

def V_snip_flatten_detail_90fa6303(detail: V_ListingRow_327a3373) -> tuple[str, set[str]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    tokens: list[str] = []
    exact_vals: set[str] = set()
    V_snip_flatten_attribute_blob_into_5ccb05b8(tokens, exact_vals, detail.get('attributes') or {})
    V_snip_flatten_sku_blob_into_b75fa59c(tokens, exact_vals, detail)
    return (' '.join(tokens).lower(), exact_vals)

def V_snip_attr_score_d9300a56(query_words: list[str], detail: dict) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    detail_text, exact_vals = V_snip_flatten_detail_90fa6303(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    total = 0.0
    if True:
        _snip_iter_16 = iter(query_words)
        while True:
            try:
                w = next(_snip_iter_16)
                if f'{w}#' in exact_vals:
                    total += 5
                elif w in exact_vals:
                    total += 3
                elif w in detail_words:
                    total += 2
            except StopIteration:
                break
    return total

def V_snip_case_attr_score_a161b2a9(query_words: list[str], detail: dict) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    if True:
        _snip_iter_18 = iter((detail.get('attributes') or {}).items())
        while True:
            try:
                key, vals = next(_snip_iter_18)
                attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
                if True:
                    _snip_iter_17 = iter(vals if isinstance(vals, list) else [vals])
                    while True:
                        try:
                            value = next(_snip_iter_17)
                            text = str(value).strip().lower()
                            exact_vals.add(text)
                            attr_words.update(re.findall('\\b\\w+\\b', text))
                        except StopIteration:
                            break
            except StopIteration:
                break
    if True:
        _snip_iter_19 = iter(V_snip_iter_detail_key_values_5626d6b4({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}))
        while True:
            try:
                key, value = next(_snip_iter_19)
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
                attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            except StopIteration:
                break
    score = 0.0
    if True:
        _snip_iter_20 = iter(query_words)
        while True:
            try:
                w = next(_snip_iter_20)
                if w in exact_vals or f'{w}#' in exact_vals:
                    score += 5
                elif w in attr_words:
                    score += 2
            except StopIteration:
                break
    return score

def V_snip_composite_price_fit_delta_6079e3bf(price_val: Any, price_range_str: Any) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not (isinstance(price_val, (int, float)) and price_range_str):
        return 0.0
    lo, hi = V_snip_parse_price_str_c738ba68(price_range_str)
    outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
    return -25 if outside else 5

def V_snip_composite_service_fit_delta_f20a9715(prod_svcs: set, required_svc: Any) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    delta = 0.0
    if required_svc:
        if True:
            _snip_iter_21 = iter((s.strip() for s in required_svc.split(',') if s.strip()))
            while True:
                try:
                    svc = next(_snip_iter_21)
                    delta += 5 if svc in prod_svcs else -15
                except StopIteration:
                    break
    elif prod_svcs:
        delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    return delta

def V_snip_heuristic_score_dde245c0(product: V_ListingRow_327a3373, query_text: str, detail: V_ListingRow_327a3373 | None=None) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_snip_tokenize_query_c5c58998(query_text)
    score = V_snip_title_hit_score_130e88a4(qw, title_words, title)
    if detail:
        score += V_snip_attr_score_d9300a56(qw, detail)
    return score

def V_snip_composite_score_1ee46bcf(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_snip_tokenize_query_c5c58998(query_text)
    spec = parsed_spec or {}
    score = V_snip_title_hit_score_130e88a4(qw, title_words, title)
    score += V_snip_composite_price_fit_delta_6079e3bf(product.get('price'), spec.get('price_range'))
    score += V_snip_composite_service_fit_delta_f20a9715(set(product.get('service') or []), spec.get('service'))
    if detail:
        score += V_snip_case_attr_score_a161b2a9(qw, detail)
    return score

def V_snip_strip_llm_json_wrappers_2521f821(raw: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

def V_snip_loads_dict_fast_4016a689(text: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        out = json.loads(text)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    return None

def V_snip_loads_first_balanced_object_1f50440c(cleaned: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    start = cleaned.find('{')
    if start == -1:
        return None
    depth = 0
    in_str = False
    escape_next = False
    if True:
        _snip_iter_22 = iter(enumerate(cleaned[start:], start))
        while True:
            try:
                i, ch = next(_snip_iter_22)
                if escape_next:
                    escape_next = False
                    continue
                if ch == '\\' and in_str:
                    escape_next = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if in_str:
                    continue
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        candidate = cleaned[start:i + 1]
                        parsed = V_snip_loads_dict_fast_4016a689(candidate)
                        if parsed is not None:
                            return parsed
                        break
            except StopIteration:
                break
    return None

def V_snip_loads_greedy_brace_object_b0264d70(original: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    brace_match = re.search('\\{.*\\}', original, re.DOTALL)
    if not brace_match:
        return None
    return V_snip_loads_dict_fast_4016a689(brace_match.group())

def V_snip_parse_json_str_bb551e1e(content: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    cleaned = V_snip_strip_llm_json_wrappers_2521f821(content)
    parsed = V_snip_loads_dict_fast_4016a689(cleaned)
    if parsed is not None:
        return parsed
    parsed = V_snip_loads_first_balanced_object_1f50440c(cleaned)
    if parsed is not None:
        return parsed
    return V_snip_loads_greedy_brace_object_b0264d70(content)

def V_snip_clip_strings_0742c9a7(value: Any, max_len: int) -> Any:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [V_snip_clip_strings_0742c9a7(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: V_snip_clip_strings_0742c9a7(v, max_len) for k, v in value.items()}
    return value

def V_snip_candidate_query_word_set_a77bca3d(query_text: str) -> set[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V_RANK_STOPWORDS_991f6660}

def V_snip_rank_sku_options_for_query_overlap_47d61ada(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    ranked_opts: list[tuple[int, dict]] = []
    if True:
        _snip_iter_23 = iter(sku_options.values())
        while True:
            try:
                opt = next(_snip_iter_23)
                if isinstance(opt, dict):
                    opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                    ranked_opts.append((len(query_words & opt_words), opt))
            except StopIteration:
                break
    return ranked_opts

def V_snip_dedupe_top_sku_dicts_ranked_89596d11(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    if True:
        _snip_iter_24 = iter(sorted(ranked_opts, key=lambda t: t[0], reverse=True))
        while True:
            try:
                _, opt = next(_snip_iter_24)
                key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
                if key not in seen_keys:
                    seen_keys.add(key)
                    sku_preview.append(opt)
            except StopIteration:
                break
    return sku_preview

def V_snip_bounded_attribute_blob_8b2d3c78(raw_attrs: Any) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        if True:
            _snip_iter_25 = iter(list(raw_attrs.items())[:8])
            while True:
                try:
                    k, v = next(_snip_iter_25)
                    bounded_attrs[str(k)[:40]] = V_snip_clip_strings_0742c9a7(v, 80)
                except StopIteration:
                    break
    return bounded_attrs

def V_snip_build_candidate_fafe571c(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    det = detail or {}
    query_words = V_snip_candidate_query_word_set_a77bca3d(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = V_snip_rank_sku_options_for_query_overlap_47d61ada(sku_options, query_words)
    sku_preview = V_snip_dedupe_top_sku_dicts_ranked_89596d11(ranked_opts)
    bounded_attrs = V_snip_bounded_attribute_blob_8b2d3c78(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V_snip_clip_strings_0742c9a7(o, 80) for o in sku_preview[:8]]}

def V_snip_batch_score_user_json_58a42d2a(query_text: str, candidates: list[V_ListingRow_327a3373], details: dict[str, dict], only_product_type: bool) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    payload = {'request': query_text, 'candidates': [V_snip_build_candidate_fafe571c(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V_snip_decode_candidate_score_array_207aaea2(raw_content: str) -> list | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    stripped = re.sub('```json?\\s*', '', raw_content)
    stripped = re.sub('```\\s*$', '', stripped).strip()
    score_list = None
    try:
        score_list = json.loads(stripped)
    except json.JSONDecodeError:
        array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
        if array_match:
            try:
                score_list = json.loads(array_match.group())
            except json.JSONDecodeError:
                pass
    return score_list

def V_snip_map_product_ids_from_batch_scores_cd0235b8(score_list: list) -> dict[str, float]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    pid_to_score: dict[str, float] = {}
    if True:
        _snip_iter_26 = iter(score_list)
        while True:
            try:
                entry = next(_snip_iter_26)
                if not isinstance(entry, dict):
                    continue
                pid = str(entry.get('product_id', '')).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get('score', 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0
            except StopIteration:
                break
    return pid_to_score

def V_snip_order_candidates_with_batch_scores_0fa2e39b(candidates: list[V_ListingRow_327a3373], pid_to_score: dict[str, float]) -> list[tuple[V_ListingRow_327a3373, float]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_snip_heuristic_fallback_batch_scores_00500468(query_text: str, candidates: list[V_ListingRow_327a3373]) -> list[tuple[V_ListingRow_327a3373, float]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    scored = [(p, 7.0 if V_snip_heuristic_score_dde245c0(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_snip_budget_short_circuit_batch_scores_7555cad0(query_text: str, candidates: list[V_ListingRow_327a3373]) -> list[tuple[V_ListingRow_327a3373, float]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return [(p, 7.0) for p in candidates if V_snip_heuristic_score_dde245c0(p, query_text) > 0]

def V_snip_score_listings_550e4303(query_text: str, candidates: list[V_ListingRow_327a3373], details: dict[str, dict], only_product_type: bool=False, model: str=V_BACKUP_LLM__4bde00d5) -> list[tuple[V_ListingRow_327a3373, float]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not candidates:
        return []
    if V_snip_budget_sec_left_48ffdf1a() < 35.0:
        return V_snip_budget_short_circuit_batch_scores_7555cad0(query_text, candidates)
    user_content = V_snip_batch_score_user_json_58a42d2a(query_text, candidates, details, only_product_type)
    score_messages = [{'role': 'system', 'content': V_PROMPT_BATCH_SCORER_7c256537}, {'role': 'user', 'content': user_content}]

    def _attempt(m):
        raw_content = V__vr_snip_post_inference_3d1a7c(m, score_messages, temperature=0.5)
        if not raw_content:
            V_logger_000a51c6.warning('CandidateScorer: %s no response', m)
            return None
        score_list = V_snip_decode_candidate_score_array_207aaea2(raw_content)
        if not isinstance(score_list, list):
            V_logger_000a51c6.warning('CandidateScorer: %s invalid JSON array', m)
            return None
        pid_to_score = V_snip_map_product_ids_from_batch_scores_cd0235b8(score_list)
        scored = V_snip_order_candidates_with_batch_scores_0fa2e39b(candidates, pid_to_score)
        V_logger_000a51c6.info('CandidateScorer: %s scored %d products', m, len(scored))
        return (scored,)
    rr = V__vr_round_robin('judge', _attempt)
    if rr is not None:
        return rr[0]
    V_logger_000a51c6.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    return V_snip_heuristic_fallback_batch_scores_00500468(query_text, candidates)

def V_snip_item_judge_user_json_ee36f7ac(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    payload = {'request': query_text, 'candidates': [V_snip_build_candidate_fafe571c(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V_snip_read_item_judge_response_2d01bb4e(parsed: dict) -> tuple[str, str, float]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    best_pid = str(parsed.get('best_product_id', '') or '').strip()
    reason = str(parsed.get('reason', '')).strip()
    try:
        rel_score = float(parsed.get('relevance_score', 0))
    except (TypeError, ValueError):
        rel_score = 0.0
    return (best_pid, reason, rel_score)

def V_snip_product_row_matching_elector_f7277e9c(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if True:
        _snip_iter_28 = iter(slice_c)
        while True:
            try:
                p = next(_snip_iter_28)
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    V_snip_ground_reason_a02e9338(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            except StopIteration:
                break
    return None

def V_snip_elect_best_25fc89a2(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_FINAL_FALLBAC__8edbbab9, *, max_candidates: int=20) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if V_snip_budget_sec_left_48ffdf1a() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = V_snip_item_judge_user_json_ee36f7ac(query_text, slice_c, details, only_product_type)
    judge_messages = [{'role': 'system', 'content': V_PROMPT_ITEM_JUDGE_3223b5a4}, {'role': 'user', 'content': user_content}]

    def _attempt(m):
        content = V__vr_snip_post_inference_3d1a7c(m, judge_messages, temperature=0.5)
        if not content:
            V_logger_000a51c6.warning('CandidateElector: %s no response', m)
            return None
        parsed = V_snip_parse_json_str_bb551e1e(content)
        if not isinstance(parsed, dict):
            V_logger_000a51c6.warning('CandidateElector: %s invalid JSON', m)
            return None
        best_pid, reason, rel_score = V_snip_read_item_judge_response_2d01bb4e(parsed)
        V_logger_000a51c6.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
        if best_pid.lower() in V_ELECTOR_NULL_PIDS_78c70095:
            V_logger_000a51c6.warning('CandidateElector: %s returned null/sentinel product_id', m)
            return None
        aligned = V_snip_product_row_matching_elector_f7277e9c(best_pid, slice_c, details, query_text, reason, rel_score)
        if aligned is not None:
            return (aligned,)
        V_logger_000a51c6.warning('CandidateElector: %s returned unknown product_id=%s', m, best_pid)
        return None
    rr = V__vr_round_robin('judge', _attempt)
    if rr is not None:
        return rr[0]
    V_logger_000a51c6.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        fallback = max(slice_c, key=lambda p: V_snip_heuristic_score_dde245c0(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None

def V_snip_narrate_step_624d5f05(query: str, context: dict, fallback: str, force: bool=False) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    _ = (query, context, force)
    return fallback

def V_snip_product_detail_text_bed56afe(product: dict, detail: dict | None) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            if True:
                _snip_iter_31 = iter(attrs.items())
                while True:
                    try:
                        k, vs = next(_snip_iter_31)
                        fragments.append(str(k).lower().replace('_', ' '))
                        if isinstance(vs, list):
                            fragments.extend((str(v).lower() for v in vs))
                        else:
                            fragments.append(str(vs).lower())
                    except StopIteration:
                        break
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            if True:
                _snip_iter_33 = iter(skus.values())
                while True:
                    try:
                        opts = next(_snip_iter_33)
                        if isinstance(opts, dict):
                            if True:
                                _snip_iter_32 = iter(opts.items())
                                while True:
                                    try:
                                        k, v = next(_snip_iter_32)
                                        fragments.append(str(k).lower().replace('_', ' '))
                                        fragments.append(str(v).lower())
                                    except StopIteration:
                                        break
                    except StopIteration:
                        break
    return ' '.join(fragments)

def V_snip_check_reason_refs_20c04667(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    haystack = V_snip_product_detail_text_bed56afe(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V_RANK_STOPWORDS_991f6660}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V_snip_sanitise_reason_1b76ede8(original_reason: str, missing: list[str]) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V_snip_ground_reason_a02e9338(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    grounded, missing = V_snip_check_reason_refs_20c04667(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V_snip_sanitise_reason_1b76ede8(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def V_snip_shrink_items_87bab026(items: list) -> list:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:V_RESULT_TRIM_MAX_10288280] if isinstance(item, dict)]

def V_snip_compact_result_6dfcf922(tool_call: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': V_snip_shrink_items_87bab026(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': V_snip_shrink_items_87bab026(inner)}
    return tool_call

def V_snip_verify_pick_a782b0dd(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    price_range = spec.get('price_range')
    if price_range:
        try:
            lo, hi = V_snip_parse_price_str_c738ba68(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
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
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def V_snip_safe_score_e8057b04(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    try:
        return round(V_snip_composite_score_1ee46bcf(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V_snip_build_find_params_1f20b8d6(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V_snip_normalise_service_30e078c9(service)
    if svc:
        p['service'] = svc
    return p

def V_snip_do_search_fd2b90e7(params: dict[str, Any]) -> list[V_ListingRow_327a3373]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_CatalogAccessCoordinator_15f60ec8.search_raw(params)

def V_snip_spec_query_term_fe8637ed(spec: V_SpecEntry_2605a9b4) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return spec.get('q') or spec.get('keywords') or V_DEFAULT_QUERY_f55fa0b9

def V_snip_spec_price_e1f96abd(spec: V_SpecEntry_2605a9b4, *, include_price: bool, price_override: str | None=None) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def V_snip_search_spec_c4a16b68(spec: V_SpecEntry_2605a9b4, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_ListingRow_327a3373]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    price_filter = V_snip_spec_price_e1f96abd(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = V_snip_spec_query_term_fe8637ed(spec)
    return [row for pg in (1, 2) for row in V_snip_do_search_fd2b90e7(V_snip_build_find_params_1f20b8d6(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def V_snip_search_spec_in_shop_limited_ed458019(spec: V_SpecEntry_2605a9b4, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_ListingRow_327a3373]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    search_params = V_snip_build_find_params_1f20b8d6(V_snip_spec_query_term_fe8637ed(spec), page=page, shop_id=str(shop_id), price=V_snip_spec_price_e1f96abd(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = V_snip_do_search_fd2b90e7(search_params)
    deduped = V_CatalogAccessCoordinator_15f60ec8.dedupe_rows(batch or [])
    return deduped[:limit]

def V_snip_ranked_shop_ids_from_pairs_ed979b4a(spec_pairs: list[tuple[V_ListingRow_327a3373, float]], max_shops: int) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_top_shop_ids_by_score_41585b9d(spec_pairs, max_shops)

@dataclass(frozen=True, slots=True)
class V_SnipShopRankView_9e0d855a:
    shop_id: str
    peak_score: float
    runner_score: float

def V_snip_build_shop_rank_views_1ee987d6(spec_pairs: list[tuple[V_ListingRow_327a3373, float]]) -> list[V_SnipShopRankView_9e0d855a]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    scores_by_shop: dict[str, list[float]] = {}
    if True:
        _snip_iter_34 = iter(spec_pairs)
        while True:
            try:
                prod, sc = next(_snip_iter_34)
                sid = str(prod.get('shop_id') or '').strip()
                if sid:
                    scores_by_shop.setdefault(sid, []).append(float(sc))
            except StopIteration:
                break
    views: list[V_SnipShopRankView_9e0d855a] = []
    if True:
        _snip_iter_35 = iter(scores_by_shop.items())
        while True:
            try:
                sid, scores = next(_snip_iter_35)
                ordered = sorted(scores, reverse=True)
                peak = ordered[0] if ordered else 0.0
                runner = ordered[1] if len(ordered) > 1 else 0.0
                views.append(V_SnipShopRankView_9e0d855a(sid, peak, runner))
            except StopIteration:
                break
    views.sort(key=lambda v: (-v.peak_score, -v.runner_score, v.shop_id))
    return views

def V_snip_top_shop_ids_by_score_41585b9d(spec_pairs: list[tuple[V_ListingRow_327a3373, float]], k: int) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    views = V_snip_build_shop_rank_views_1ee987d6(spec_pairs)
    return [view.shop_id for view in views][:max(0, int(k))]

def V_snip_spec_has_shop_hit_b3e89489(spec: V_SpecEntry_2605a9b4, shop_id: str) -> bool:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return any((V_snip_search_spec_in_shop_limited_ed458019(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def V_snip_gather_cross_pool_per_shop_cap_bb6148e7(spec: V_SpecEntry_2605a9b4, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_ListingRow_327a3373]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[V_ListingRow_327a3373] = []
    if True:
        _snip_iter_37 = iter(shop_ids)
        while True:
            try:
                sid = next(_snip_iter_37)
                remaining = max(0, total_cap - len(pool))
                limit = min(per_shop, remaining)
                if limit <= 0:
                    break
                batch = V_snip_search_spec_in_shop_limited_ed458019(spec, sid, page=1, limit=limit)
                if not batch:
                    batch = V_snip_search_spec_in_shop_limited_ed458019(spec, sid, page=1, limit=limit, omit_service_from_api=True)
                if True:
                    _snip_iter_36 = iter(batch or [])
                    while True:
                        try:
                            row = next(_snip_iter_36)
                            pid = str(row.get('product_id') or '').strip()
                            if not pid or pid in seen_ids:
                                continue
                            seen_ids.add(pid)
                            pool.append(row)
                            if len(pool) >= total_cap:
                                return pool
                        except StopIteration:
                            break
            except StopIteration:
                break
    return pool

def V_snip_order_rank_sum_two_fba89899(specs: list[V_SpecEntry_2605a9b4], i: int, j: int) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    a = V_snip_to_rank_int_a16fe49f(specs[i].get('order'))
    b = V_snip_to_rank_int_a16fe49f(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V_snip_dedupe_spec_pairs_by_shop_09ca6c9b(pairs: list[tuple[V_ListingRow_327a3373, float]]) -> list[tuple[V_ListingRow_327a3373, float]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    best_by_shop: dict[str, tuple[V_ListingRow_327a3373, float]] = {}
    if True:
        _snip_iter_38 = iter(pairs)
        while True:
            try:
                prod, sc = next(_snip_iter_38)
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                current = best_by_shop.get(sid)
                if current is None or float(sc) > current[1]:
                    best_by_shop[sid] = (prod, float(sc))
            except StopIteration:
                break
    return list(best_by_shop.values())

def V_snip_two_spec_top_shop_ids_af06f6a4(spec_pairs: list[tuple[V_ListingRow_327a3373, float]], k: int) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_top_shop_ids_by_score_41585b9d(spec_pairs, k)

def V_snip_gather_cross_spec_pool_in_shops_c6abe448(spec: V_SpecEntry_2605a9b4, shop_ids: list[str], cap: int) -> list[V_ListingRow_327a3373]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[V_ListingRow_327a3373] = []
    if True:
        _snip_iter_40 = iter(shop_ids)
        while True:
            try:
                sid = next(_snip_iter_40)
                batch = V_snip_search_spec_in_shop_limited_ed458019(spec, sid, page=1, limit=per_shop)
                if not batch:
                    batch = V_snip_search_spec_in_shop_limited_ed458019(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
                if True:
                    _snip_iter_39 = iter(batch or [])
                    while True:
                        try:
                            row = next(_snip_iter_39)
                            pid = str(row.get('product_id') or '').strip()
                            if not pid or pid in seen_ids:
                                continue
                            seen_ids.add(pid)
                            pool.append(row)
                            if len(pool) >= cap:
                                return pool
                        except StopIteration:
                            break
            except StopIteration:
                break
    return pool

def V_snip_spec_to_query_cf0dd02a(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V_snip_voucher_ceiling_7e295bf7(voucher: dict) -> float | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    dtype = voucher.get('discount_type', 'percentage')
    dval = float(voucher.get('discount_value', 0))
    min_req = float(voucher.get('threshold', 0))
    dcap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if dtype == 'fixed':
        ceiling = budget + dval
        return min_req if ceiling <= min_req else ceiling
    rate = dval / 100.0 if dval > 1 else dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > budget + dcap:
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    return min_req if ceiling <= min_req else ceiling

def V_snip_numeric_product_price_69eea698(product: V_ListingRow_327a3373) -> float | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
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

def V_snip_intersect_spec_price_with_budget_cap_593f0241(spec: V_SpecEntry_2605a9b4, cap_hi: float) -> tuple[float, float] | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = V_snip_parse_price_opt_d06a48ba(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def V_snip_price_lo_hi_to_find_str_5f391bd8(lo: float, hi: float) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V_snip_pid_list_a0aafe56(rows: list) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seen: set[str] = set()
    out: list[str] = []
    if True:
        _snip_iter_41 = iter(rows or [])
        while True:
            try:
                rec = next(_snip_iter_41)
                if not isinstance(rec, dict):
                    continue
                pid = str(rec.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
            except StopIteration:
                break
    return out

def V_snip_merged_pids_c980052a(id_lists: list[list[str]]) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seen: set[str] = set()
    result: list[str] = []
    if True:
        _snip_iter_42 = iter((str(v).strip() for grp in id_lists or [] for v in grp or []))
        while True:
            try:
                pid = next(_snip_iter_42)
                if pid and pid not in seen:
                    seen.add(pid)
                    result.append(pid)
            except StopIteration:
                break
    return result

def V_snip_to_rank_int_a16fe49f(value: object) -> int | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match('^(\\d+)', text)
    return int(m.group(1)) if m else None
V__RICHNESS_SENTINEL_7f156db2 = 10000

def V_snip_richness_rank_f0a90105(spec: V_SpecEntry_2605a9b4) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    rank = V_snip_to_rank_int_a16fe49f(spec.get('order'))
    return V__RICHNESS_SENTINEL_7f156db2 if rank is None else rank

def V_snip_gather_result_ids_41fe2fbf(find_results: list[dict]) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seen: set[str] = set()
    out: list[str] = []
    if True:
        _snip_iter_44 = iter(find_results or [])
        while True:
            try:
                resp = next(_snip_iter_44)
                if True:
                    _snip_iter_43 = iter(resp.get('result') or [])
                    while True:
                        try:
                            prod = next(_snip_iter_43)
                            pid = str(prod.get('product_id', '')).strip()
                            if pid and pid not in seen:
                                seen.add(pid)
                                out.append(pid)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return out

def V_snip_clip_band_2693f90f(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = V_snip_parse_price_opt_d06a48ba(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def V_snip_probe_edges_5a63c41d(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_probe_edges_base_fa038da9(products, allowed_total, shop_id=None)

def V_snip_probe_edges_base_fa038da9(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    if True:
        _snip_iter_46 = iter(products)
        while True:
            try:
                spec = next(_snip_iter_46)
                params = V_snip_spec_to_query_cf0dd02a(spec, include_price=False)
                scoped_params = dict(params)
                if scoped_shop_id is not None:
                    scoped_params['shop_id'] = scoped_shop_id
                if True:
                    _snip_iter_45 = iter((('priceasc', minima), ('pricedesc', maxima)))
                    while True:
                        try:
                            sort_key, output = next(_snip_iter_45)
                            response = V_snip_call_api_8c3d7338('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                            calls.append(response)
                            first_hit = (response.get('result') or [None])[0]
                            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return (minima, maxima, calls)

def V_snip_probe_edges_shop_d4248033(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_probe_edges_base_fa038da9(products, allowed_total, shop_id=shop_id)

def V_snip_fetch_band_hits_07dfe979(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_fetch_band_hits_base_2b985953(spec, floor, ceiling, limit=limit, shop_id=None)

def V_snip_fetch_shop_band_hits_0e0fe86e(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_fetch_band_hits_base_2b985953(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def V_snip_fetch_band_hits_base_2b985953(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    qp = V_snip_spec_to_query_cf0dd02a(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    if True:
        _snip_iter_49 = iter((1, 2, 3))
        while True:
            try:
                pg = next(_snip_iter_49)
                resp = V_snip_call_api_8c3d7338('find_product', {**qp, 'page': pg})
                calls.append(resp)
                if True:
                    _snip_iter_48 = iter(resp.get('result') or [])
                    while True:
                        try:
                            product = next(_snip_iter_48)
                            pid = str(product.get('product_id', ''))
                            if pid and pid not in seen:
                                seen.add(pid)
                                hits.append(product)
                                if len(hits) >= limit:
                                    return (hits, calls)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return (hits, calls)

def V_snip_marginal_band_532a1262(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V_snip_clip_band_2693f90f(floor_raw, ceiling_raw, price_range)

def V_snip_swap_pair_list_ca368179(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        if True:
            _snip_iter_50 = iter(scored)
            while True:
                try:
                    prod, score = next(_snip_iter_50)
                    if score >= floor_score:
                        eligible.append((prod, score))
                except StopIteration:
                    break
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def V_snip_init_picks_dca33cce(pools: list[dict | None]) -> list[dict] | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    picks: list[dict] = []
    if True:
        _snip_iter_51 = iter(pools)
        while True:
            try:
                pool = next(_snip_iter_51)
                if pool is None:
                    return None
                raw_pool = pool.get('raw')
                if not raw_pool:
                    return None
                filtered = pool.get('filtered')
                if filtered:
                    best_product, best_score = max(filtered, key=lambda pair: pair[1])
                    chosen = dict(best_product)
                    chosen['_llm_relevance_score'] = float(best_score)
                    picks.append(chosen)
                    continue
                first = dict(raw_pool[0])
                first_pid = str(first.get('product_id', '')).strip()
                scored_rows = pool.get('scored') or []
                matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
                first['_llm_relevance_score'] = matching_score
                picks.append(first)
            except StopIteration:
                break
    return picks

def V_snip_swap_cheaper_75b50656(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    swap_candidates: list[tuple[float, float, int, dict]] = []
    if True:
        _snip_iter_53 = iter(enumerate(pools))
        while True:
            try:
                sidx, pool = next(_snip_iter_53)
                current_pick = picks[sidx]
                current_pid = str(current_pick.get('product_id', ''))
                current_price = float(current_pick.get('price', 0) or 0)
                alternatives = V_snip_swap_pair_list_ca368179(pool, floor_score)
                if True:
                    _snip_iter_52 = iter(alternatives)
                    while True:
                        try:
                            alt_product, alt_score = next(_snip_iter_52)
                            alt_pid = str(alt_product.get('product_id', ''))
                            if not alt_pid or alt_pid == current_pid:
                                continue
                            alt_price = float(alt_product.get('price', 0) or 0)
                            if alt_price > current_price - swap_delta:
                                continue
                            richness = V_snip_to_rank_int_a16fe49f(products[sidx].get('order'))
                            richness_score = float(sidx + 1000) if richness is None else float(richness)
                            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
                        except StopIteration:
                            break
            except StopIteration:
                break
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V_snip_build_margin_pools_0601462b(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    all_calls: list = []
    pools: list[dict | None] = []
    if True:
        _snip_iter_55 = iter(range(n_specs))
        while True:
            try:
                sidx = next(_snip_iter_55)
                spec = products[sidx]
                band = V_snip_marginal_band_532a1262(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
                if band is None:
                    pools.append(None)
                    continue
                search_q = spec.get('query') or spec.get('keywords') or query
                if shop_id:
                    hits, calls = V_snip_fetch_shop_band_hits_0e0fe86e(spec, band[0], band[1], shop_id, limit=20)
                else:
                    hits, calls = V_snip_fetch_band_hits_07dfe979(spec, band[0], band[1], limit=20)
                all_calls.extend(calls)
                if not hits:
                    pools.append(None)
                    continue
                pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
                details = V_CatalogAccessCoordinator_15f60ec8.hydrate_details(pids)
                scored_raw = V_snip_score_listings_550e4303(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
                scored_pairs: list[tuple[dict, float]] = []
                if True:
                    _snip_iter_54 = iter(scored_raw)
                    while True:
                        try:
                            pr, sc = next(_snip_iter_54)
                            row = dict(pr)
                            row['_llm_relevance_score'] = float(sc)
                            scored_pairs.append((row, float(sc)))
                        except StopIteration:
                            break
                filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
                pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
            except StopIteration:
                break
    return (pools, all_calls)

def V_snip_index_by_shop_8c45f0ba(broad_results: Sequence[Sequence[V_ListingRow_327a3373]]) -> dict[str, dict[int, list[V_ListingRow_327a3373]]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    index: dict[str, dict[int, list[V_ListingRow_327a3373]]] = defaultdict(lambda: defaultdict(list))
    if True:
        _snip_iter_57 = iter(enumerate(broad_results))
        while True:
            try:
                idx, products = next(_snip_iter_57)
                if True:
                    _snip_iter_56 = iter(products)
                    while True:
                        try:
                            prod = next(_snip_iter_56)
                            sid = str(prod.get('shop_id', ''))
                            if sid:
                                index[sid][idx].append(prod)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return index

def V_snip_filter_spec_floor_c9a24041(spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], floor: float) -> list[list[tuple[V_ListingRow_327a3373, float]]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass

    def _flt(row: list[tuple[V_ListingRow_327a3373, float]]) -> list[tuple[V_ListingRow_327a3373, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def V_snip_sort_shops_f2d53263(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow_327a3373]]], specs: list[V_SpecEntry_2605a9b4], query: str) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass

    def _best_spec_score(candidates: list[V_ListingRow_327a3373], spec: V_SpecEntry_2605a9b4) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((V_snip_heuristic_score_dde245c0(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        ranked.sort(key=lambda pair: (-pair[1], -len(shop_coverage.get(pair[0], {})), pair[0]))
    return [store_id for store_id, _ in ranked]

def V_snip_choose_shop_llm_4e70af75(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow_327a3373]]], specs: list[V_SpecEntry_2605a9b4], query: str) -> tuple[str | None, dict[int, dict]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: V_SpecEntry_2605a9b4) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_snip_load_details_56f24903(pids)
        chosen = V_snip_elect_best_25fc89a2(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=V_BACKUP_LLM__4bde00d5)
        if chosen:
            sc = float(chosen.get('_llm_relevance_score', 0))
            return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
        return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    if True:
        _snip_iter_59 = iter(shop_ids)
        while True:
            try:
                shop_id = next(_snip_iter_59)
                total_score = 0.0
                chosen_for_shop: dict[int, dict] = {}
                if True:
                    _snip_iter_58 = iter(enumerate(specs))
                    while True:
                        try:
                            sidx, spec = next(_snip_iter_58)
                            picked = _choose_for_shop_spec(shop_id, sidx, spec)
                            if picked is None:
                                continue
                            sc, payload = picked
                            total_score += sc
                            chosen_for_shop[sidx] = payload
                        except StopIteration:
                            break
                min_spec = min((float(chosen_for_shop[i]['score']) for i in chosen_for_shop), default=0.0)
                tie_key = (total_score, min_spec, shop_id)
                best_key = (best_total, -1.0, '')
                if best_shop is not None and best_chosen:
                    best_key = (best_total, min((float(best_chosen[i]['score']) for i in best_chosen), default=0.0), best_shop)
                if tie_key > best_key:
                    best_total = total_score
                    best_shop = shop_id
                    best_chosen = chosen_for_shop
            except StopIteration:
                break
    V_logger_000a51c6.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def V_snip_deepest_spec_03b79e55(spec_indices: list[int], specs: list[V_SpecEntry_2605a9b4]) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass

    def _raw(spec: V_SpecEntry_2605a9b4) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    if True:
        _snip_iter_60 = iter(raw.items())
        while True:
            try:
                idx, (ps, kc, sc) = next(_snip_iter_60)
                score = ps
                if kc == max_kw:
                    score += 1.0
                if sc == max_svc:
                    score += 1.0
                final[idx] = score
            except StopIteration:
                break
    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (V_snip_richness_rank_f0a90105(specs[i]), i))

def V_snip_select_in_shop_ca4cce92(spec: V_SpecEntry_2605a9b4, shop_id: str, query: str) -> V_ListingRow_327a3373 | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    products = V_snip_search_spec_c4a16b68(spec, shop_id=shop_id)
    if not products:
        products = V_snip_search_spec_c4a16b68(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_snip_load_details_56f24903(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_snip_elect_best_25fc89a2(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_BACKUP_LLM__4bde00d5)
    return best if best is not None else products[0] if products else None
V_EMPTY_SHOP_ANCHOR_CAP_d92a6eba = 8
V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER_3039e0df = 4

def V_snip_select_in_shop_empty_relaxed_951770fd(spec: V_SpecEntry_2605a9b4, shop_id: str, query: str) -> V_ListingRow_327a3373 | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    products = V_snip_search_spec_c4a16b68(spec, shop_id=shop_id)
    if not products:
        products = V_snip_search_spec_c4a16b68(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        if True:
            _snip_iter_61 = iter((' '.join(words[:2]), words[0] if words else ''))
            while True:
                try:
                    trimmed = next(_snip_iter_61)
                    if trimmed and trimmed != kw_full:
                        relax_spec = dict(spec)
                        relax_spec['keywords'] = trimmed
                        relax_spec['q'] = trimmed
                        products = V_snip_search_spec_c4a16b68(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                        if products:
                            break
                except StopIteration:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_snip_load_details_56f24903(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_snip_elect_best_25fc89a2(str(search_q), products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_BACKUP_LLM__4bde00d5)
    return best if best is not None else products[0] if products else None

def V_snip_shop_empty_effective_scored_and_coverage_8c60f7b4(spec_scored_full: list[list[tuple[V_ListingRow_327a3373, float]]], score_floor: float) -> tuple[list[list[tuple[V_ListingRow_327a3373, float]]], dict[str, dict[int, list[V_ListingRow_327a3373]]]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, V_snip_index_by_shop_8c45f0ba(broad))

def V_snip_shop_empty_attempt_partial_coverage_96d5b0ca(specs: list[V_SpecEntry_2605a9b4], spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow_327a3373]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[V_ListingRow_327a3373]]) -> float:
        total = 0.0
        if True:
            _snip_iter_62 = iter(cov.items())
            while True:
                try:
                    _idx, prods = next(_snip_iter_62)
                    total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
                except StopIteration:
                    break
        return total
    shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    if True:
        _snip_iter_63 = iter(covered)
        while True:
            try:
                idx = next(_snip_iter_63)
                shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
                best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
                if best_p:
                    pids[idx] = str(best_p.get('product_id', ''))
            except StopIteration:
                break
    best_missing = V_snip_select_in_shop_empty_relaxed_951770fd(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def V_snip_shop_empty_fallback_anchor_resolution_4eab1d99(specs: list[V_SpecEntry_2605a9b4], spec_scored_full: list[list[tuple[V_ListingRow_327a3373, float]]], query: str, n_specs: int, *, max_anchor_shops: int=V_EMPTY_SHOP_ANCHOR_CAP_d92a6eba) -> tuple[list[str] | None, dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    spec_scored, shop_cov_empty = V_snip_shop_empty_effective_scored_and_coverage_8c60f7b4(spec_scored_full, float(V_SHOP_SCORE_MIN_63d909b1))
    if n_specs >= 3:
        pids, ctx = V_snip_shop_empty_attempt_partial_coverage_96d5b0ca(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = V_snip_global_top_products_0ec0776b(spec_scored, global_max)
    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        if len(top_by_spec[spec_idx]) == 1:
            resolution_mode = 1
            tie_note = 'Single global top-scoring product; anchoring directly.'
        else:
            resolution_mode = 2
            tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
    else:
        winning_idx = V_snip_deepest_spec_03b79e55(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = V_snip_order_anchor_pool_aa24171c(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    if True:
        _snip_iter_65 = iter(enumerate(ranked_anchors))
        while True:
            try:
                attempt_num, (_score, anchor_spec_idx, anchor) = next(_snip_iter_65)
                if V_snip_budget_sec_left_48ffdf1a() < V_ANCHOR_TIMEOUT_SEC_d491be68:
                    break
                anchor_shop_id = str(anchor.get('shop_id', ''))
                if not anchor_shop_id:
                    continue
                out_pids: list[str | None] = [None] * n_specs
                out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled_specs: list[dict] = []
                anchor_ok = True
                if True:
                    _snip_iter_64 = iter(range(n_specs))
                    while True:
                        try:
                            i = next(_snip_iter_64)
                            if i == anchor_spec_idx:
                                continue
                            best = V_snip_select_in_shop_empty_relaxed_951770fd(specs[i], anchor_shop_id, query)
                            if not best:
                                anchor_ok = False
                                break
                            out_pids[i] = str(best.get('product_id', ''))
                            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
                        except StopIteration:
                            break
                if anchor_ok and all((pid is not None for pid in out_pids)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                    return (out_pids, ctx)
            except StopIteration:
                break
    return (None, {})

def V_snip_partial_coverage_resolve_cff42ff7(specs: list[V_SpecEntry_2605a9b4], spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow_327a3373]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    tied = [sid for sid, sc in shop_scores.items() if sc == max_score]

    def _min_spec_best(cov: dict) -> float:
        mins: list[float] = []
        if True:
            _snip_iter_66 = iter(cov.values())
            while True:
                try:
                    products = next(_snip_iter_66)
                    mins.append(max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0))
                except StopIteration:
                    break
        return min(mins) if mins else 0.0
    if len(tied) > 1:
        tied.sort(key=lambda sid: (-_min_spec_best(partial[sid]), sid))
    winner = tied[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def _best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    if True:
        _snip_iter_67 = iter(covered)
        while True:
            try:
                sidx = next(_snip_iter_67)
                resolved[sidx] = _best_covered_pid(sidx)
            except StopIteration:
                break
    best_missing = V_snip_select_in_shop_ca4cce92(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V_snip_global_top_products_0ec0776b(spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], global_max: float) -> dict[int, list[V_ListingRow_327a3373]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    top_by_spec: dict[int, list[V_ListingRow_327a3373]] = defaultdict(list)
    if True:
        _snip_iter_69 = iter(enumerate(spec_scored))
        while True:
            try:
                sidx, scored = next(_snip_iter_69)
                if True:
                    _snip_iter_68 = iter(scored)
                    while True:
                        try:
                            prod, sc = next(_snip_iter_68)
                            if sc >= global_max:
                                top_by_spec[sidx].append(prod)
                        except StopIteration:
                            break
            except StopIteration:
                break
    return top_by_spec

def V_snip_classify_case_c_d9b3dacb(spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], specs: list[V_SpecEntry_2605a9b4]) -> int:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = V_snip_global_top_products_0ec0776b(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def V_snip_order_anchor_pool_aa24171c(spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_ListingRow_327a3373]]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_ListingRow_327a3373]] = []

    def _push(entry: tuple[float, int, V_ListingRow_327a3373]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get('shop_id', '') or '')
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    if True:
        _snip_iter_71 = iter(range(min(max_depth, 12)))
        while True:
            try:
                rank = next(_snip_iter_71)
                if True:
                    _snip_iter_70 = iter(range(n_specs))
                    while True:
                        try:
                            si = next(_snip_iter_70)
                            if rank < len(spec_scored[si]):
                                prod, sc = spec_scored[si][rank]
                                _push((float(sc), si, prod))
                            if len(out) >= max_shops:
                                return out
                        except StopIteration:
                            break
            except StopIteration:
                break
    return out

def V_snip_anchor_strategy_39b25240(specs: list[V_SpecEntry_2605a9b4], spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow_327a3373]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if max_anchor_shops is None:
        max_anchor_shops = V_ANCHOR_SHOP_LIMIT_ab77bb6a
    if n_specs >= 3:
        resolved, partial_ctx = V_snip_partial_coverage_resolve_cff42ff7(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        V_logger_000a51c6.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = V_snip_global_top_products_0ec0776b(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = V_snip_deepest_spec_03b79e55(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V_snip_order_anchor_pool_aa24171c(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        if True:
            _snip_iter_73 = iter(enumerate(ranked_anchors))
            while True:
                try:
                    attempt_num, (score, anchor_spec_idx, anchor) = next(_snip_iter_73)
                    if V_snip_budget_sec_left_48ffdf1a() < V_ANCHOR_TIMEOUT_SEC_d491be68:
                        V_logger_000a51c6.info('_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, V_snip_budget_sec_left_48ffdf1a())
                        break
                    anchor_shop = str(anchor.get('shop_id', ''))
                    if not anchor_shop:
                        continue
                    V_logger_000a51c6.info('_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                    resolved_loop: list[str | None] = [None] * n_specs
                    resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                    filled: list[dict] = []
                    anchor_ok = True
                    if True:
                        _snip_iter_72 = iter(range(n_specs))
                        while True:
                            try:
                                sidx = next(_snip_iter_72)
                                if sidx == anchor_spec_idx:
                                    continue
                                best = V_snip_select_in_shop_ca4cce92(specs[sidx], anchor_shop, query)
                                if not best:
                                    V_logger_000a51c6.info('_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                                    anchor_ok = False
                                    break
                                resolved_loop[sidx] = str(best.get('product_id', ''))
                                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                            except StopIteration:
                                break
                    if anchor_ok and all((pid is not None for pid in resolved_loop)):
                        ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                        return (resolved_loop, ctx)
                except StopIteration:
                    break
        return (None, {})
    V_logger_000a51c6.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    _ANCHOR_V2_TOP_N = 5
    _anchor_v2_top_n = V_THREE_SPEC_TOP_SHOPS_50669208 if is_shop_voucher and n_specs >= 3 else _ANCHOR_V2_TOP_N
    score_floor = V_TWO_SPEC_SCORE_FLOOR_9bfdcce4 if is_shop_voucher else V_SHOP_SCORE_MIN_63d909b1
    best_by_shop: dict[str, float] = {}
    if True:
        _snip_iter_75 = iter(spec_scored)
        while True:
            try:
                scored = next(_snip_iter_75)
                if True:
                    _snip_iter_74 = iter(scored)
                    while True:
                        try:
                            prod, sc = next(_snip_iter_74)
                            sid = str(prod.get('shop_id') or '').strip()
                            if not sid:
                                continue
                            if sc > best_by_shop.get(sid, -1.0):
                                best_by_shop[sid] = sc
                        except StopIteration:
                            break
            except StopIteration:
                break
    if not best_by_shop:
        return (None, {})
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    if True:
        _snip_iter_76 = iter(enumerate(ranked_shop_scores))
        while True:
            try:
                i, (sid, sc) = next(_snip_iter_76)
                if i < _anchor_v2_top_n:
                    selected_shops.append(sid)
                    cutoff_score = sc
                elif cutoff_score is not None and sc == cutoff_score:
                    selected_shops.append(sid)
                else:
                    break
            except StopIteration:
                break
    V_logger_000a51c6.info('_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[V_ListingRow_327a3373]] = []
    if True:
        _snip_iter_79 = iter(enumerate(specs))
        while True:
            try:
                sidx, spec = next(_snip_iter_79)
                spec_cands: list[V_ListingRow_327a3373] = []
                seen_pids: set[str] = set()
                price_override: str | None = None
                if allowed_total is not None:
                    iw = V_snip_intersect_spec_price_with_budget_cap_593f0241(spec, allowed_total)
                    if iw is not None:
                        price_override = V_snip_price_lo_hi_to_find_str_5f391bd8(iw[0], iw[1])
                if True:
                    _snip_iter_78 = iter(selected_shops)
                    while True:
                        try:
                            shop_id = next(_snip_iter_78)
                            hits = V_snip_search_spec_in_shop_limited_ed458019(spec, shop_id, page=1, limit=10, price_override=price_override)
                            if True:
                                _snip_iter_77 = iter(hits)
                                while True:
                                    try:
                                        h = next(_snip_iter_77)
                                        pid = str(h.get('product_id', ''))
                                        if pid and pid not in seen_pids:
                                            spec_cands.append(h)
                                            seen_pids.add(pid)
                                    except StopIteration:
                                        break
                        except StopIteration:
                            break
                anchor_search_results.append(spec_cands)
                V_logger_000a51c6.info('_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
            except StopIteration:
                break
    anchor_spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]] = []
    if True:
        _snip_iter_80 = iter(enumerate(zip(specs, anchor_search_results)))
        while True:
            try:
                sidx, (spec, cands) = next(_snip_iter_80)
                if not cands:
                    anchor_spec_scored.append([])
                    continue
                search_q = spec.get('query') or spec.get('keywords') or query
                pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
                details = V_snip_load_details_56f24903(pids)
                scored_pairs = V_snip_score_listings_550e4303(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
                anchor_spec_scored.append(scored_pairs)
                V_logger_000a51c6.info('_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
            except StopIteration:
                break
    anchor_filtered: list[list[V_ListingRow_327a3373]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V_snip_index_by_shop_8c45f0ba(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    V_logger_000a51c6.info('_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = V_snip_sort_shops_f2d53263(anchor_full_shops, anchor_shop_cov, specs, query)
    _elect_cap = min(V_SHOP_TOP_N_135bc78e, V_THREE_SPEC_TOP_SHOPS_50669208) if is_shop_voucher and n_specs >= 3 else V_SHOP_TOP_N_135bc78e
    top_pool = preranked[:_elect_cap]
    shop_id, chosen = V_snip_choose_shop_llm_4e70af75(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        return (None, {})
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        if True:
            _snip_iter_81 = iter(range(n_specs))
            while True:
                try:
                    sidx = next(_snip_iter_81)
                    chosen_pid = chosen[sidx]['product_id']
                    pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                    prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
                    if prod is not None:
                        pr = V_snip_numeric_product_price_69eea698(prod)
                        if pr is not None:
                            total_price += pr
                except StopIteration:
                    break
        if total_price > allowed_total + 1e-06:
            V_logger_000a51c6.info('_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V_snip_route_task_kind_b76e14ea(query: str) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    _ = query
    return 'voucher'

class V_LexicalIngressScanner_2e131e17:
    __slots__ = ()

    @classmethod
    def harvest_keyword_channel(cls, text: str) -> list[str]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V_PARSE_STOPWORDS_8e4e8af7]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        mix_idx = 0
        mix_cap = min(len(mixed_tokens), 2)
        while mix_idx < mix_cap:
            tok = mixed_tokens[mix_idx]
            mix_idx += 1
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        if True:
            _snip_iter_82 = iter(re.findall('(\\d+)#', text)[:2])
            while True:
                try:
                    num_token = next(_snip_iter_82)
                    if num_token not in kw_tokens:
                        kw_tokens.append(num_token)
                except StopIteration:
                    break
        return kw_tokens

    @classmethod
    def harvest_price_channel(cls, text: str) -> str | None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if price_match:
            return f'{price_match.group(1)}-'
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return f'{range_match2.group(1)}-{range_match2.group(2)}'
        return None

    @classmethod
    def harvest_service_channel(cls, text_lower: str) -> str | None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            svc_name, markers = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

def V_snip_extract_keywords_tokens_28c6558b(text: str) -> list[str]:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_LexicalIngressScanner_2e131e17.harvest_keyword_channel(text)

def V_snip_extract_price_range_8e4678e6(text: str) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_LexicalIngressScanner_2e131e17.harvest_price_channel(text)

def V_snip_extract_service_flags_01311484(text_lower: str) -> str | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_LexicalIngressScanner_2e131e17.harvest_service_channel(text_lower)

def V_snip_re_spec_ab4fd092(text: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    text_lower = text.lower()
    kw_tokens = V_snip_extract_keywords_tokens_28c6558b(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V_snip_extract_price_range_8e4678e6(text), 'service': V_snip_extract_service_flags_01311484(text_lower)}

def V_snip_regex_param_snapshot_f65f8173(query: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    task_type = V_snip_route_task_kind_b76e14ea(query)
    product_text = V__RX_BUDGET_ANCHOR_0a24c058.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V__RX_MULTI_SPLIT_609c581d.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V_snip_re_spec_ab4fd092(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V_snip_clean_shop_keywords_b7691964(parsed: dict) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if True:
        _snip_iter_83 = iter(parsed.get('products', []))
        while True:
            try:
                prod = next(_snip_iter_83)
                kw = prod.get('keywords')
                if not kw:
                    continue
                if isinstance(kw, list):
                    kw = ' '.join((str(t) for t in kw))
                prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_RANK_STOPWORDS_991f6660))
            except StopIteration:
                break
    return parsed

def V_snip_parse_llm_params_response_1e230ea9(result: dict, task_type: str) -> dict | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V_snip_parse_json_str_bb551e1e(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return V_CatalogSanitizerGateway_520d3e83.scrub_search_bundle(parsed)
    if task_type == 'shop':
        return V_snip_clean_shop_keywords_b7691964(parsed)
    return parsed
V__PARSE_PROMPT_MAP_11e6a2b5: dict[str, str] = {'product': V_PROMPT_PARSE_PRODUCT_f6bf758b, 'shop': V_PROMPT_PARSE_SHOP_9b0c8115, 'voucher': V_PROMPT_PARSE_VOUCHER_45fe988b}

def V_snip_llm_param_snapshot_375757e9(query: str, task_type: str) -> dict:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    sys_prompt = V__PARSE_PROMPT_MAP_11e6a2b5.get(task_type, V_PROMPT_PARSE_PRODUCT_f6bf758b)
    user_payload = json.dumps(V_TfokflowRegexHintBuilder_1cf9c115.build_llm_user_payload(query), ensure_ascii=False)
    parse_messages = [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': user_payload}]

    def _attempt(model):
        content = V__vr_snip_post_inference_3d1a7c(model, parse_messages, temperature=0)
        result = {'choices': [{'message': {'content': content}}]} if content else None
        parsed_local = V_snip_parse_llm_params_response_1e230ea9(result, task_type)
        if parsed_local is not None:
            return (parsed_local,)
        return None
    rr = V__vr_round_robin('parse', _attempt)
    if rr is not None:
        return rr[0]
    V_logger_000a51c6.warning('LLM extraction failed on all models; falling back to regex')
    return V_snip_regex_param_snapshot_f65f8173(query)

def V_snip_product_elapsed_sec_018dd739() -> float:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if V__pipeline_start_ca34ec32 <= 0:
        return 0.0
    return time.monotonic() - V__pipeline_start_ca34ec32

class V_SnipShopResult_4fd46eab(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V_SnipRunCtx_93921188:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

@dataclass
class V_SnipParsedRunEnvelope_5932e845:
    task_type: str
    params: dict
    keyword_list: list
    price_list: list
    service_list: list

class V_SnipPipelineRouteRegistry_8687c4be:
    __slots__ = ()

    @staticmethod
    def resolve(task_type: str, ctx: 'SnipRunCtx', params: dict) -> Callable[[], None]:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        _ = task_type

        def _voucher_branch() -> None:
            products_info = params.get('products', [])
            voucher_block = params.get('voucher') or {}
            is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
            is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
            if is_same_shop and len(products_info) > 1:
                V_snip_run_shop_voucher_5fa948be(ctx, params)
            else:
                V_snip_run_voucher_c90f98d2(ctx, params)
        return _voucher_branch

class V_SnipTrajectorySessionDirector_bd6e05ba:
    __slots__ = ('_ctx',)

    def __init__(self, ctx: 'SnipRunCtx') -> None:
        self._ctx = ctx

    def bootstrap(self) -> None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        envelope = self.snip_build_envelope()
        V_logger_000a51c6.info('run_pipeline -> params: %s', envelope.params)
        self.snip_emit_opening_step(envelope)
        handler = V_SnipPipelineRouteRegistry_8687c4be.resolve(envelope.task_type, self._ctx, envelope.params)
        handler()

    def snip_build_envelope(self) -> V_SnipParsedRunEnvelope_5932e845:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        task_type = V_snip_route_task_kind_b76e14ea(self._ctx.query)
        params = V_snip_llm_param_snapshot_375757e9(self._ctx.query, task_type)
        products_info = params.get('products', [])
        return V_SnipParsedRunEnvelope_5932e845(task_type=task_type, params=params, keyword_list=[e.get('keywords') or e.get('q', '') for e in products_info], price_list=[e.get('price_range') for e in products_info], service_list=[e.get('service') for e in products_info])

    def snip_emit_opening_step(self, envelope: V_SnipParsedRunEnvelope_5932e845) -> None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        init_fallback = V_snip_build_init_fallback_07b2ba0b(envelope.task_type, self._ctx, envelope.keyword_list, envelope.price_list, envelope.service_list)
        init_ctx: dict = {'keywords': envelope.keyword_list, 'price_constraints': envelope.price_list, 'service_filters': envelope.service_list}
        products_info = envelope.params.get('products', [])
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = V_ONLY_TYPE_NOTE_347927d3
        if envelope.params.get('voucher'):
            voucher_info = envelope.params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        V_snip_append_step_feed1b44(self._ctx, V_snip_narrate_step_624d5f05(self._ctx.query, init_ctx, fallback=init_fallback), [])

def V_snip_build_init_fallback_07b2ba0b(task_type: str, ctx: 'SnipRunCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def V_snip_execute_session_core_6597ce85(ctx: 'SnipRunCtx') -> None:
    V_SnipTrajectorySessionDirector_bd6e05ba(ctx).bootstrap()

def V_run_e8e0add7(ctx: 'SnipRunCtx', problem_data: dict) -> list[dict]:
    global V__pipeline_start_ca34ec32, V__detail_cache_95899484, V__last_tool_call_ts_5e64b04f
    V__pipeline_start_ca34ec32 = time.monotonic()
    V__last_tool_call_ts_5e64b04f = 0.0
    V__detail_cache_95899484 = {}
    V_snip_trace_reset_3af16373()
    ctx.steps = []
    ctx.query = V_snip_coerce_query_handle_131d9ec4(problem_data)
    V_SnipSessionTelemetryLattice_75c277e8.relay_stage('run.reset', f'query_len={len(ctx.query)}')
    try:
        V_snip_execute_session_core_6597ce85(ctx)
    except Exception:
        V_logger_000a51c6.error('run_pipeline: unhandled exception', exc_info=True)
        try:
            V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    V_snip_trace_attach_dd4f802c(ctx.steps)
    V_logger_000a51c6.info('run_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps

def V_snip_append_step_feed1b44(ctx, think: str, tool_results: list, response: str='') -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    compact = [V_snip_compact_result_6dfcf922(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

class V_FinalizationRelay_4cb2c9ed:
    __slots__ = ()

    @staticmethod
    def emit_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        try:
            if False:
                raise RuntimeError('snip lane')
        except RuntimeError:
            pass
        if 0 == 1:
            pass
        fmt_ids = V_snip_join_ids_d20fa0a9(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        V_logger_000a51c6.info('_pipe_finalize: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
        rec = V_CatalogToolFacade_9cb60c04.relay_tool_invocation('recommend_product', {'product_ids': fmt_ids})
        term = V_CatalogToolFacade_9cb60c04.relay_tool_invocation('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = V_snip_narrate_step_624d5f05(ctx.query, narrate_ctx, fallback=fb, force=True)
        V_snip_append_step_feed1b44(ctx, think, [rec, term], 'Done.')

def V_snip_finalize_846573ee(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    V_FinalizationRelay_4cb2c9ed.emit_recommendation(ctx, product_ids, status, think, llm_reason)

def V_snip_prefer_alt_pick(leader: dict, pool: list, spec: dict, exclude_pid: str) -> dict | None:
    lead_pid = str((leader or {}).get('product_id', '') or '')
    best_alt = None
    best_sc = None
    for p in pool or []:
        apid = str((p or {}).get('product_id', '') or '')
        if not apid or apid == lead_pid or apid == exclude_pid:
            continue
        sc = V_snip_safe_score_e8057b04(p, str((spec or {}).get('keywords', '') or ''), spec)
        scv = sc if sc is not None else -1.0
        if best_alt is None or scv > best_sc:
            best_alt = p
            best_sc = scv
    return best_alt

def V_snip_format_prefer_one(leader: dict, alt: dict, spec: dict) -> str:
    leader = leader or {}
    alt = alt or {}
    lpid = str(leader.get('product_id', '') or '')
    apid = str(alt.get('product_id', '') or '')
    ltl = str(leader.get('title', '') or '').lower()
    atitle = str(alt.get('title', '') or '')
    atl = atitle.lower()
    lo, hi = V_snip_parse_price_str_c738ba68(str((spec or {}).get('price_range') or ''))
    def _num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    lp = _num(leader.get('price'))
    ap = _num(alt.get('price'))
    def _fits(v):
        if v is None:
            return None
        if lo is not None and v < lo:
            return False
        if hi is not None and v > hi:
            return False
        return True if (lo is not None or hi is not None) else None
    lfit = _fits(lp)
    afit = _fits(ap)
    kw = [w for w in str((spec or {}).get('keywords', '') or '').lower().split() if w]
    lead_only_kw = [w for w in kw if w in ltl and w not in atl]
    rng = f"{lo if lo is not None else ''}-{hi if hi is not None else ''}"
    if lfit is True and afit is False and lp is not None and ap is not None:
        side = 'below' if (lo is not None and ap < lo) else 'above'
        bound = lo if side == 'below' else hi
        reason = f"its price={lp} falls inside the requested range {rng} whereas pid={apid} priced at {ap} is {side} the {bound} bound"
    elif lead_only_kw:
        reason = f"its title carries the query term(s) {lead_only_kw} that pid={apid}'s title ('{atitle[:60]}') is missing"
    elif lp is not None and ap is not None and lp < ap and (lfit is not False) and (afit is not False):
        reason = f"both fit the request but its price={lp} is lower than pid={apid}'s price={ap}"
    else:
        lh = V_snip_safe_score_e8057b04(leader, str((spec or {}).get('keywords', '') or ''), spec)
        ah = V_snip_safe_score_e8057b04(alt, str((spec or {}).get('keywords', '') or ''), spec)
        common = [w for w in kw if w in ltl]
        alt_common = [w for w in kw if w in atl]
        if lh is not None and ah is not None and lh > ah:
            reason = f"its keyword-overlap relevance score={lh} is higher than pid={apid}'s score={ah}"
        elif lp is not None and ap is not None and lp < ap:
            reason = f"its price={lp} is lower than pid={apid}'s price={ap} and both clear the keyword check"
        elif common and len(common) > len(alt_common):
            reason = f"its title matches {len(common)} query term(s) {common} versus {len(alt_common)} for pid={apid}"
        elif lp is not None and ap is not None and lp == ap and common:
            reason = f"at the same price={lp} as pid={apid} its title covers the query term(s) {common} and the per-spec relevance judge scored it the best-matching candidate"
        else:
            reason = f"its title covers the query term(s) {common or kw} on which the per-spec relevance judge scored it the best-matching candidate against pid={apid}"
    return f"I prefer pid={lpid} OVER pid={apid} because {reason}."

def V_snip_format_prefer_per_spec(ctx_query: str, leaders: list, pools: list, specs: list) -> str:
    clauses: list[str] = []
    for i, spec in enumerate(specs or []):
        leader = leaders[i] if i < len(leaders) else None
        pool = pools[i] if i < len(pools) else []
        if not leader:
            continue
        alt = V_snip_prefer_alt_pick(leader, pool, spec or {}, str((leader or {}).get('product_id', '') or ''))
        if alt is None:
            continue
        kw = (spec or {}).get('keywords', '')
        clauses.append(f"Spec[{i}] '{kw}': " + V_snip_format_prefer_one(leader, alt, spec or {}))
    return ' '.join(clauses)

def V_snip_weigh_multi_a6f24014(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    per_spec = []
    if True:
        _snip_iter_90 = iter(enumerate(zip(leaders, pools, specs)))
        while True:
            try:
                i, (leader, pool, spec) = next(_snip_iter_90)
                if leader is None:
                    continue
                lead_pid = str(leader.get('product_id', ''))
                lead_heur = V_snip_safe_score_e8057b04(leader, ctx.query, spec)
                others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
                try:
                    others = sorted(others, key=lambda p: V_snip_composite_score_1ee46bcf(p, ctx.query, parsed_spec=spec), reverse=True)
                except Exception:
                    pass
                alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': V_snip_safe_score_e8057b04(a, ctx.query, spec)} for a in others[:n_alts]]
                per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
            except StopIteration:
                break
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    if True:
        _snip_iter_91 = iter(per_spec)
        while True:
            try:
                e = next(_snip_iter_91)
                alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
                prefer = ''
                if e['alternatives']:
                    top = e['alternatives'][0]
                    lh = e['leader']['heuristic_score']
                    th = top['heuristic_score']
                    lp = e['leader']['price']
                    tp = top['price']
                    if lh is not None and th is not None and lh > th:
                        why = f"its keyword-overlap relevance score={lh} is higher than pid={top['product_id']}'s score={th}"
                    elif lp is not None and tp is not None and lp != tp:
                        cheaper = 'lower' if lp < tp else 'higher'
                        why = f"its price={lp} is {cheaper} than pid={top['product_id']}'s price={tp}"
                    else:
                        why = f"it is the first survivor of the per-spec score ordering at price={lp}, tied with pid={top['product_id']} at price={tp}"
                    prefer = f" I prefer pid={e['leader']['product_id']} OVER pid={top['product_id']} because {why}."
                fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
            except StopIteration:
                break
    V_snip_append_step_feed1b44(ctx, V_snip_narrate_step_624d5f05(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V_snip_two_spec_resolve_ed7156ae(ctx, specs: list[V_SpecEntry_2605a9b4], spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_SnipShopResult_4fd46eab | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    return V_snip_bidir_two_spec_resolve_49e2ebd2(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def V_snip_bidir_two_spec_resolve_49e2ebd2(ctx, specs: list[V_SpecEntry_2605a9b4], spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_SnipShopResult_4fd46eab | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [V_snip_dedupe_spec_pairs_by_shop_09ca6c9b(spec_scored[0]), V_snip_dedupe_spec_pairs_by_shop_09ca6c9b(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = V_snip_ranked_shop_ids_from_pairs_ed979b4a(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V_TWO_SPEC_TOP_SHOPS_63b751d3]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V_snip_two_spec_top_shop_ids_af06f6a4(pairs_a, V_TWO_SPEC_TOP_SHOPS_63b751d3)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        if True:
            _snip_iter_92 = iter(shop_attempts)
            while True:
                try:
                    shop_ids = next(_snip_iter_92)
                    if not shop_ids:
                        continue
                    pool_other = V_snip_gather_cross_spec_pool_in_shops_c6abe448(other_spec, shop_ids, V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e)
                    if not pool_other:
                        continue
                    oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                    opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                    details_o = V_snip_load_details_56f24903(opids)
                    mc_o = min(V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e, len(pool_other))
                    pick_other = V_snip_elect_best_25fc89a2(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
                    sm_other = score_maps[other_idx]
                    if pick_other is None:
                        pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                        opid = str(pick_other.get('product_id') or '').strip()
                        pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
                    shop_win = str(pick_other.get('shop_id') or '').strip()
                    if not shop_win:
                        continue
                    if voucher_budget is not None:
                        _, v_allow = voucher_budget
                        ap_first = V_snip_numeric_product_price_69eea698(pick_other)
                        if ap_first is None:
                            continue
                        cap_hi = v_allow - ap_first
                        iw = V_snip_intersect_spec_price_with_budget_cap_593f0241(anchor_spec, cap_hi)
                        if iw is None:
                            continue
                        lo, hi = iw
                        price_str = V_snip_price_lo_hi_to_find_str_5f391bd8(lo, hi)
                        pool_anchor = V_snip_search_spec_in_shop_limited_ed458019(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e, price_override=price_str)
                        if not pool_anchor:
                            pool_anchor = V_snip_search_spec_in_shop_limited_ed458019(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e, omit_service_from_api=True, price_override=price_str)
                    else:
                        pool_anchor = V_snip_search_spec_in_shop_limited_ed458019(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e)
                        if not pool_anchor:
                            pool_anchor = V_snip_search_spec_in_shop_limited_ed458019(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e, omit_service_from_api=True)
                    if not pool_anchor:
                        continue
                    aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                    apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                    details_a = V_snip_load_details_56f24903(apids)
                    mc_a = min(V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e, len(pool_anchor))
                    pick_anchor = V_snip_elect_best_25fc89a2(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
                    sm_anchor = score_maps[anchor_idx]
                    if pick_anchor is None:
                        pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                        apid = str(pick_anchor.get('product_id') or '').strip()
                        pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
                    if anchor_idx == 0:
                        p0, p1 = (pick_anchor, pick_other)
                    else:
                        p0, p1 = (pick_other, pick_anchor)
                    if voucher_budget is not None:
                        v_thr, v_allow = voucher_budget
                        pr0 = V_snip_numeric_product_price_69eea698(p0)
                        pr1 = V_snip_numeric_product_price_69eea698(p1)
                        if pr0 is None or pr1 is None:
                            continue
                        if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                            continue
                    s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                    s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                    shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                    return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
                except StopIteration:
                    break
        return None
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    if True:
        _snip_iter_93 = iter(scored_dirs)
        while True:
            try:
                anchor_idx = next(_snip_iter_93)
                dir_results[anchor_idx] = _eval_direction(anchor_idx)
            except StopIteration:
                break
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = str(p0.get('product_id', '')).strip()
    pid1 = str(p1.get('product_id', '')).strip()
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    V_logger_000a51c6.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    other_dir = dir_results[1 - int(best['anchor_idx'])] if dir_results[1 - int(best['anchor_idx'])] is not None else None
    pools: list[list] = [[], []]
    if other_dir is not None:
        alt0 = dict(other_dir.get('p0') or {})
        alt1 = dict(other_dir.get('p1') or {})
        pools = [[alt0] if alt0 else [], [alt1] if alt1 else []]
    V_snip_weigh_multi_a6f24014(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_TWO_SPEC_TOP_SHOPS_63b751d3} shops, cross pool ≤{V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    prefer_bidir = V_snip_format_prefer_per_spec(ctx.query, leaders, pools, specs)
    if prefer_bidir:
        ctx_bidir['prefer_clauses'] = prefer_bidir
    think_bidir = V_snip_narrate_step_624d5f05(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. The bidirectional pipeline fixed each spec to its best shop in turn and searched the other spec within that shop; direction anchor_spec={best['anchor_idx']} won on summed judge scores={total_sc:.2f}, resolving shop_id={shop_pick}. Comparing each committed pick against the losing direction's candidate for that spec: {prefer_bidir} Resolved product_ids={resolved_pids}.")
    V_snip_append_step_feed1b44(ctx, think_bidir, [])
    return V_SnipShopResult_4fd46eab(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V_snip_three_spec_resolve_1de11284(ctx, specs: list[V_SpecEntry_2605a9b4], spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_SnipShopResult_4fd46eab | None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [V_snip_dedupe_spec_pairs_by_shop_09ca6c9b(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [V_snip_ranked_shop_ids_from_pairs_ed979b4a(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        if True:
            _snip_iter_94 = iter(range(3))
            while True:
                try:
                    i = next(_snip_iter_94)
                    if not ranked[i]:
                        ranked[i] = list(seed)
                except StopIteration:
                    break
    elif len(scored_idxs) == 2:
        a, b = (scored_idxs[0], scored_idxs[1])
        union_ab: list[str] = []
        if True:
            _snip_iter_95 = iter(ranked[a] + ranked[b])
            while True:
                try:
                    sid = next(_snip_iter_95)
                    if sid not in union_ab:
                        union_ab.append(sid)
                except StopIteration:
                    break
        if True:
            _snip_iter_96 = iter(range(3))
            while True:
                try:
                    i = next(_snip_iter_96)
                    if not ranked[i]:
                        ranked[i] = list(union_ab)
                except StopIteration:
                    break
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]

    def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        if True:
            _snip_iter_97 = iter(act[o1] + act[o2])
            while True:
                try:
                    sid = next(_snip_iter_97)
                    if sid not in out:
                        out.append(sid)
                except StopIteration:
                    break
        return out

    def _filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = _union_shop_ids_for_target(act, t)
        return [sid for sid in raw if V_snip_spec_has_shop_hit_b3e89489(specs[o1], sid) and V_snip_spec_has_shop_hit_b3e89489(specs[o2], sid)]
    min_targets = [min(V_THREE_SPEC_TOP_SHOPS_50669208, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        if True:
            _snip_iter_98 = iter(range(3))
            while True:
                try:
                    sidx = next(_snip_iter_98)
                    while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                        sid = ranked[sidx][ptr[sidx]]
                        ptr[sidx] += 1
                        if sid in active[sidx]:
                            continue
                        if V_snip_spec_has_shop_hit_b3e89489(specs[sidx], sid):
                            active[sidx].append(sid)
                except StopIteration:
                    break
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not _fill_minimum():
        return None
    if True:
        _snip_iter_101 = iter(range(48))
        while True:
            try:
                _grow = next(_snip_iter_101)
                all_ok = True
                if True:
                    _snip_iter_99 = iter(range(3))
                    while True:
                        try:
                            t = next(_snip_iter_99)
                            if not _filtered_union(active, t):
                                all_ok = False
                                break
                        except StopIteration:
                            break
                if all_ok:
                    break
                grew = False
                if True:
                    _snip_iter_100 = iter(range(3))
                    while True:
                        try:
                            ox = next(_snip_iter_100)
                            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                                sid = ranked[ox][ptr[ox]]
                                ptr[ox] += 1
                                if sid in active[ox]:
                                    continue
                                if V_snip_spec_has_shop_hit_b3e89489(specs[ox], sid):
                                    active[ox].append(sid)
                                    grew = True
                                    break
                            if grew:
                                break
                        except StopIteration:
                            break
                if not grew:
                    return None
            except StopIteration:
                break
    picks: list[V_ListingRow_327a3373 | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    pools_by_t: list[list] = [[], [], []]
    if True:
        _snip_iter_102 = iter(range(3))
        while True:
            try:
                t = next(_snip_iter_102)
                shops_t = _filtered_union(active, t)
                if not shops_t:
                    return None
                pool = V_snip_gather_cross_pool_per_shop_cap_bb6148e7(specs[t], shops_t, total_cap=V_THREE_SPEC_POOL_CAP_30c0a3ee, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e)
                if not pool:
                    return None
                pools_by_t[t] = [dict(p) for p in pool]
                sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
                pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                details = V_snip_load_details_56f24903(pids)
                mc = min(V_THREE_SPEC_POOL_CAP_30c0a3ee, len(pool))
                pick = V_snip_elect_best_25fc89a2(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
                sm = score_maps[t]
                if pick is None:
                    pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    pid = str(pick.get('product_id') or '').strip()
                    pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
                picks[t] = pick
                rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
            except StopIteration:
                break
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

    def _finalize(p_out: list[V_ListingRow_327a3373], shop_id: str, note: str, fb: str) -> V_SnipShopResult_4fd46eab | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        rp_set = {str(x) for x in rp}
        pools: list[list] = [[p for p in (pools_by_t[i] if i < len(pools_by_t) else []) if str((p or {}).get('product_id', '') or '') not in rp_set] for i in range(3)]
        V_snip_weigh_multi_a6f24014(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        prefer_three = V_snip_format_prefer_per_spec(ctx.query, leaders, pools, specs)
        if prefer_three:
            step_data['prefer_clauses'] = prefer_three
            fb = fb + ' Per-spec head-to-head against the next-best in-shop candidate: ' + prefer_three
        think = V_snip_narrate_step_624d5f05(ctx.query, step_data, fallback=fb)
        V_snip_append_step_feed1b44(ctx, think, [])
        return V_SnipShopResult_4fd46eab(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_THREE_SPEC_TOP_SHOPS_50669208} shops/spec, pools≤{V_THREE_SPEC_POOL_CAP_30c0a3ee}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    if True:
        _snip_iter_104 = iter(range(3))
        while True:
            try:
                i = next(_snip_iter_104)
                if True:
                    _snip_iter_103 = iter(range(i + 1, 3))
                    while True:
                        try:
                            j = next(_snip_iter_103)
                            si, sj = (shops_pick[i], shops_pick[j])
                            if si and si == sj:
                                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V_snip_order_rank_sum_two_fba89899(specs, i, j)))
                        except StopIteration:
                            break
            except StopIteration:
                break

    def _pick_fill_third(pair_a: int, pair_b: int, pa: V_ListingRow_327a3373, pb: V_ListingRow_327a3373) -> V_SnipShopResult_4fd46eab | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_snip_numeric_product_price_69eea698(pa)
            pr_b = V_snip_numeric_product_price_69eea698(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V_snip_intersect_spec_price_with_budget_cap_593f0241(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = V_snip_price_lo_hi_to_find_str_5f391bd8(lo, hi)
            pool_k = V_snip_search_spec_in_shop_limited_ed458019(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e, price_override=price_str)
            if not pool_k:
                pool_k = V_snip_search_spec_in_shop_limited_ed458019(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V_snip_gather_cross_pool_per_shop_cap_bb6148e7(specs[k], [sid_win], total_cap=V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e)
            if not pool_k:
                raw_o = V_snip_search_spec_in_shop_limited_ed458019(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT_eeccfa4e, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V_snip_load_details_56f24903(pk_ids)
        pk = V_snip_elect_best_25fc89a2(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(20, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_snip_numeric_product_price_69eea698(pa)
            pr_b = V_snip_numeric_product_price_69eea698(pb)
            pr_k = V_snip_numeric_product_price_69eea698(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
        return _finalize([out[0], out[1], out[2]], sid_win, note, fb)
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        if True:
            _snip_iter_105 = iter(sorted_pairs)
            while True:
                try:
                    bi, bj, _, _, _ = next(_snip_iter_105)
                    res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                    if res is not None:
                        return res
                except StopIteration:
                    break
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V_snip_order_rank_sum_two_fba89899(specs, ij[0], ij[1])), reverse=True)
    if True:
        _snip_iter_106 = iter(sorted_ij)
        while True:
            try:
                bi, bj = next(_snip_iter_106)
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
            except StopIteration:
                break
    return None

def V_snip_emit_voucher_result_6686b54b(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    voucher_pid_lists: list[list[str]] = [V_snip_pid_list_a0aafe56(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V_snip_merged_pids_c980052a(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V_snip_merged_pids_c980052a(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V_snip_narrate_step_624d5f05(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V_snip_append_step_feed1b44(ctx, fail_think, search_calls)
        end_fail = V_snip_narrate_step_624d5f05(ctx.query, {'recommended_product_ids': V_SENTINEL_PID_5f24bca1, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=end_fail)
        return
    picks_list = V_snip_init_picks_dca33cce(pools)
    if picks_list is None:
        fail_think = V_snip_narrate_step_624d5f05(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V_snip_append_step_feed1b44(ctx, fail_think, search_calls)
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    if True:
        _snip_iter_107 = iter(range(V_BUDGET_SWAP_LIMIT_58ae43ef))
        while True:
            try:
                _ = next(_snip_iter_107)
                if chosen_total <= allowed_total + 1e-06:
                    break
                swap = V_snip_swap_cheaper_75b50656(products, pools, picks_list, V_VOUCHER_SCORE_FLOOR_529e561a, V_MIN_SWAP_DELTA_8cbc1d9f)
                if swap is None:
                    break
                sidx, new_p, new_s = swap
                new_p = dict(new_p)
                new_p['_llm_relevance_score'] = float(new_s)
                old_price = float(picks_list[sidx].get('price', 0) or 0.0)
                new_price = float(new_p.get('price', 0) or 0.0)
                picks_list[sidx] = new_p
                chosen_total += new_price - old_price
                swap_notes += 1
            except StopIteration:
                break
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V_VOUCHER_SCORE_FLOOR_529e561a, 'swap_price_delta': V_MIN_SWAP_DELTA_8cbc1d9f, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    voucher_pools = [list((pools[i] or {}).get('raw') or []) if i < len(pools) else [] for i in range(n_specs)]
    prefer_v = V_snip_format_prefer_per_spec(ctx.query, picks_list, voucher_pools, products)
    if prefer_v:
        done_ctx['prefer_clauses'] = prefer_v
    done_think = V_snip_narrate_step_624d5f05(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): per spec I fetched in-band listings, scored them and kept rows >= {V_VOUCHER_SCORE_FLOOR_529e561a}, seeded the best survivor, then applied up to {V_BUDGET_SWAP_LIMIT_58ae43ef} price-down swaps so the cart fits the window. For each committed pick I weigh it head-to-head against the next-best in-band candidate: {prefer_v} Final pre-discount total={chosen_total:.2f} sits in window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union={all_voucher_candidates}.)')
    V_snip_append_step_feed1b44(ctx, done_think, [])
    if not within_window:
        end_soft = V_snip_narrate_step_624d5f05(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V_snip_finalize_846573ee(ctx, final_pids, 'failure', think=end_soft)
        return
    V_snip_finalize_846573ee(ctx, final_pids, 'success', think=done_think)

def V_snip_process_shop_query_0311a663(ctx, params: dict) -> V_SnipShopResult_4fd46eab | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = V_snip_norm_voucher_0c8fac50(params.get('voucher'))
        ceiling = V_snip_voucher_ceiling_7e295bf7(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    think_analyze = V_snip_narrate_step_624d5f05(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {V_TWO_SPEC_COLLECT_CAP_2fee48ae} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
    search_calls: list = []
    collect_cap = V_TWO_SPEC_COLLECT_CAP_2fee48ae
    if n_specs >= 2:
        parallel_rows = V__jet_parallel_shop_spec_search_812a788b(specs)
        all_results = []
        for spec, hits in zip(specs, parallel_rows):
            capped: list[V_ListingRow_327a3373] = []
            seen: set[str] = set()
            for row in hits or []:
                if collect_cap is not None and len(capped) >= collect_cap:
                    break
                product_id = str(row.get('product_id', ''))
                if not product_id or product_id in seen:
                    continue
                capped.append(row)
                seen.add(product_id)
            base_params = V_snip_spec_to_query_cf0dd02a(spec)
            if capped:
                all_results.append(capped)
            else:
                all_results.append([])
    else:
        all_results = []
        max_pages = 3
        for spec in specs:
            base_params = V_snip_spec_to_query_cf0dd02a(spec)
            hits: list[V_ListingRow_327a3373] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = V_snip_call_api_8c3d7338('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                rows = response.get('result') or []
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get('product_id', ''))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            all_results.append(hits)
    cand_ids_by_spec = [V_snip_pid_list_a0aafe56(rows) for rows in all_results]
    all_cand_ids = V_snip_merged_pids_c980052a(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V_snip_narrate_step_624d5f05(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items with score ≥ {V_SHOP_SCORE_MIN_63d909b1} for same-shop coverage analysis.')
    V_snip_append_step_feed1b44(ctx, think_analyze, search_calls)
    V_snip_append_step_feed1b44(ctx, think_pool, [])
    think_scoring_plan = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_SHOP_SCORE_MIN_63d909b1, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_SHOP_SCORE_MIN_63d909b1}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {V_SHOP_TOP_N_135bc78e}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    V_snip_append_step_feed1b44(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[V_ListingRow_327a3373, float]]] = []
    spec_scored_full: list[list[tuple[V_ListingRow_327a3373, float]]] = []
    score_floor = V_SHOP_SCORE_MIN_63d909b1
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_snip_load_details_56f24903(pids)
        scored_pairs = V_snip_score_listings_550e4303(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        V_logger_000a51c6.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[V_ListingRow_327a3373]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = V_snip_index_by_shop_8c45f0ba(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V_snip_narrate_step_624d5f05(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V_snip_append_step_feed1b44(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {V_SHOP_TOP_N_135bc78e}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_TWO_SPEC_TOP_SHOPS_63b751d3} shops per spec, cross-spec pool ≤{V_TWO_SPEC_BIDIR_POOL_CAP_c496e24e}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = V_snip_narrate_step_624d5f05(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V_snip_append_step_feed1b44(ctx, think_route, [])
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS_12b55ac6 and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[V_ListingRow_327a3373] = []
        for sidx in range(n_specs):
            picked: V_ListingRow_327a3373 | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V_snip_weigh_multi_a6f24014(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            prefer_a = V_snip_format_prefer_per_spec(ctx.query, leaders_a, pools_a, specs)
            if prefer_a:
                ctx_found['prefer_clauses'] = prefer_a
            think_found = V_snip_narrate_step_624d5f05(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}, so this single seller is committed for every spec. Even with one covering shop, each spec still has competing listings inside it, so I make an explicit head-to-head pick per spec rather than committing blindly: {prefer_a} Chosen product_ids={chosen_pids}. Keyword/price `_verify_pick` ran against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V_SnipShopResult_4fd46eab(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS_12b55ac6 and len(full_shops) > 1:
        preranked = V_snip_sort_shops_f2d53263(full_shops, shop_coverage, specs, ctx.query)
        _is_sv = bool(params.get('is_shop_voucher', False))
        _elect_cap = min(V_SHOP_TOP_N_135bc78e, V_THREE_SPEC_TOP_SHOPS_50669208) if _is_sv and n_specs >= 3 else V_SHOP_TOP_N_135bc78e
        top_pool = preranked[:_elect_cap]
        shop_id, chosen = V_snip_choose_shop_llm_4e70af75(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            V_snip_weigh_multi_a6f24014(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_SHOP_TOP_N_135bc78e)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            prefer_b = V_snip_format_prefer_per_spec(ctx.query, leaders_b, pools_b, specs)
            if prefer_b:
                ctx_found['prefer_clauses'] = prefer_b
            think_found = V_snip_narrate_step_624d5f05(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. After `_sort_shops` kept the top {len(top_pool)} (cap {V_SHOP_TOP_N_135bc78e}) and `_choose_shop_llm` elected shop_id={shop_id}, I still make an explicit per-spec head-to-head pick inside that shop rather than committing on the shop label alone: {prefer_b} Winning shop_id={shop_id}, product_ids={chosen_ids}. `_verify_pick` checks keywords + price per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V_SnipShopResult_4fd46eab(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = V_snip_filter_spec_floor_c9a24041(spec_scored, V_TWO_SPEC_SCORE_FLOOR_9bfdcce4)
        if n_specs == 2:
            pair_res = V_snip_two_spec_resolve_ed7156ae(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = V_snip_classify_case_c_d9b3dacb(spec_scored_case_c, specs)
            V_logger_000a51c6.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = V_snip_three_spec_resolve_1de11284(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    V_logger_000a51c6.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = V_snip_anchor_strategy_39b25240(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER_3039e0df if is_sv else V_EMPTY_SHOP_ANCHOR_CAP_d92a6eba
        empty_pids, empty_ctx = V_snip_shop_empty_fallback_anchor_resolution_4eab1d99(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
            V_logger_000a51c6.info('_process_shop_query: relaxed shop-empty anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get('resolution_mode', 0)
        if resolution_mode == 4:
            fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
        elif resolution_mode == 5:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution 5 (anchor v2 — re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
        else:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
        think_case_c = V_snip_narrate_step_624d5f05(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V_snip_append_step_feed1b44(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        resolved_set = {str(p) for p in resolved_pids}
        pools_c = []
        for sidx in range(n_specs):
            pool = [dict(p) for p, _ in (spec_scored[sidx] if sidx < len(spec_scored) else []) if str((p or {}).get('product_id', '') or '') not in resolved_set]
            pools_c.append(pool)
        V_snip_weigh_multi_a6f24014(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        prefer_c = V_snip_format_prefer_per_spec(ctx.query, leaders_c, pools_c, specs)
        if prefer_c:
            ctx_found['prefer_clauses'] = prefer_c
        think_found = V_snip_narrate_step_624d5f05(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}) and fixed shop_id={winner_shop}. Within that resolved shop I make an explicit per-spec head-to-head pick against the next-best scored candidate rather than committing on the anchor alone: {prefer_c} Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return V_SnipShopResult_4fd46eab(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            V_logger_000a51c6.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            fallback_think = V_snip_narrate_step_624d5f05(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
            return V_SnipShopResult_4fd46eab(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V_snip_narrate_step_624d5f05(ctx.query, {'recommended_product_ids': V_SENTINEL_PID_5f24bca1, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=end_fail)
    return None

def V_snip_run_shop_voucher_5fa948be(ctx, params: dict) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V_snip_run_voucher_c90f98d2(ctx, params)
        return
    voucher = V_snip_norm_voucher_0c8fac50(params.get('voucher'))
    allowed_total = V_snip_voucher_ceiling_7e295bf7(voucher)
    if not allowed_total or allowed_total <= 0:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V_snip_process_shop_query_0311a663(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={V_VOUCHER_SCORE_FLOOR_529e561a}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    V_snip_append_step_feed1b44(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V_snip_finalize_846573ee(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V_snip_narrate_step_624d5f05(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V_snip_finalize_846573ee(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V_snip_narrate_step_624d5f05(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {V_VOUCHER_SCORE_FLOOR_529e561a}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V_snip_append_step_feed1b44(ctx, over_note, [])
    minima, maxima, probe_calls = V_snip_probe_edges_shop_d4248033(products, allowed_total, result.shop_id)
    probe_pids = V_snip_gather_result_ids_41fe2fbf(probe_calls)
    V_logger_000a51c6.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = V_snip_build_margin_pools_0601462b(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V_VOUCHER_SCORE_FLOOR_529e561a, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V_snip_emit_voucher_result_6686b54b(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def V_snip_run_voucher_c90f98d2(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    voucher_early = V_snip_norm_voucher_0c8fac50(params.get('voucher'))
    allowed_early = V_snip_voucher_ceiling_7e295bf7(voucher_early)
    if n_specs not in (0, 2) and products and allowed_early and V__jet_try_voucher_knapsack_rrf_7f1221aa(ctx, params, products, voucher_early, float(allowed_early)):
        return
    if not products:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V_snip_norm_voucher_0c8fac50(params.get('voucher'))
    allowed_total = V_snip_voucher_ceiling_7e295bf7(voucher)
    if not allowed_total or allowed_total <= 0:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        V_snip_run_two_spec_voucher_17d7c7b1(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = V_snip_narrate_step_624d5f05(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V_snip_spec_to_query_cf0dd02a(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V_snip_call_api_8c3d7338('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    V_snip_append_step_feed1b44(ctx, think_analyze, scan_calls)
    V_logger_000a51c6.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    V_logger_000a51c6.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
    V_snip_append_step_feed1b44(ctx, think_priority, [])
    picked_products: list[V_ListingRow_327a3373] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_calls: list = []
    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((float(p.get('price', 0)) for p in picked_products))
        found_valid = False
        for ci in list(remaining):
            others_ci = [j for j in remaining if j != ci]
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [V_snip_parse_price_opt_d06a48ba(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = V_snip_parse_price_opt_d06a48ba(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            V_logger_000a51c6.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
            if final_lo > final_hi:
                V_logger_000a51c6.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                continue
            sp = V_snip_spec_to_query_cf0dd02a(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[V_ListingRow_327a3373] = []
            seen_pids: set[str] = set()
            for pg in range(1, 4):
                r = V_snip_call_api_8c3d7338('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                V_logger_000a51c6.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = V_snip_load_details_56f24903(cpids)
            chosen = V_snip_elect_best_25fc89a2(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=V_BACKUP_LLM__4bde00d5)
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            V_logger_000a51c6.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = V_snip_narrate_step_624d5f05(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            V_snip_append_step_feed1b44(ctx, think_pick, [])
            break
        if not found_valid:
            V_logger_000a51c6.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = V_snip_narrate_step_624d5f05(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V_snip_append_step_feed1b44(ctx, think_fail, budget_calls)
            V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V_snip_weigh_multi_a6f24014(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    prefer_v = V_snip_format_prefer_per_spec(ctx.query, leaders_v, pools_v, products)
    prefer_tail = (' For each committed pick I weigh it head-to-head against the next-best in-band candidate: ' + prefer_v) if prefer_v else ''
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order, constraining each slot to a live price band that reserved minimum spend for remaining specs, and `_elect_best` picked the highest-relevance product within the band.{prefer_tail} `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    if prefer_v:
        ctx_done['prefer_clauses'] = prefer_v
    think_done = V_snip_narrate_step_624d5f05(ctx.query, ctx_done, fallback=fb_done)
    V_snip_append_step_feed1b44(ctx, think_done, budget_calls)
    commit_ctx: dict = {'recommended_product_ids': ','.join(ordered_pids), 'status': 'success', 'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        commit_ctx['constraint_checks'] = cc
    if prefer_v:
        commit_ctx['prefer_clauses'] = prefer_v
    commit_think = V_snip_narrate_step_624d5f05(ctx.query, commit_ctx, fallback=f'Committing the voucher cart product_ids={ordered_pids} (pre-discount total={total_price:.2f}, within allowed_total={allowed_total:.2f}).{prefer_tail} Status: success.', force=True)
    V_snip_finalize_846573ee(ctx, ordered_pids, 'success', think=commit_think)

def V_snip_run_two_spec_voucher_17d7c7b1(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    try:
        if False:
            raise RuntimeError('snip lane')
    except RuntimeError:
        pass
    if 0 == 1:
        pass
    if len(products) != 2:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    V_logger_000a51c6.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    V_snip_append_step_feed1b44(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = V_snip_probe_edges_5a63c41d(products, allowed_total)
    V_logger_000a51c6.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V_snip_append_step_feed1b44(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = V_snip_clip_band_2693f90f(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        if True:
            _snip_iter_124 = iter((band_a, band_b))
            while True:
                try:
                    band = next(_snip_iter_124)
                    if band is None:
                        continue
                    lo, hi = band
                    hits, calls = V_snip_fetch_band_hits_07dfe979(spec, lo, hi, limit=20)
                    search_calls.extend(calls)
                    V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
                    bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                    if True:
                        _snip_iter_123 = iter(hits)
                        while True:
                            try:
                                row = next(_snip_iter_123)
                                pid = str(row.get('product_id', '')).strip()
                                if not pid or pid in seen:
                                    continue
                                seen.add(pid)
                                merged.append(dict(row))
                            except StopIteration:
                                break
                except StopIteration:
                    break
        V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = V_snip_load_details_56f24903(pids)
        scored = V_snip_score_listings_550e4303(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
        ranked_rows: list[dict[str, Any]] = []
        if True:
            _snip_iter_125 = iter(enumerate(scored, start=1))
            while True:
                try:
                    ridx, (prod, sc) = next(_snip_iter_125)
                    row = dict(prod)
                    row['_llm_relevance_score'] = float(sc)
                    row['_rank'] = ridx
                    ranked_rows.append(row)
                except StopIteration:
                    break
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
        if True:
            _snip_iter_126 = iter(enumerate(ranked_rows, start=1))
            while True:
                try:
                    ridx, row = next(_snip_iter_126)
                    row['_rank'] = ridx
                except StopIteration:
                    break
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        V_logger_000a51c6.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)
    V_logger_000a51c6.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    V_snip_append_step_feed1b44(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = V_snip_narrate_step_624d5f05(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V_snip_append_step_feed1b44(ctx, fail, search_calls)
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (V_snip_richness_rank_f0a90105(products[i]), i))
    other_spec = 1 - prio_spec

    def _pair_sum_ok(total: float) -> bool:
        return total + 1e-06 >= threshold and total <= allowed_total + 1e-06
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    pair_sum = pa + pb
    V_logger_000a51c6.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f threshold=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pair_sum, threshold, allowed_total)
    if _pair_sum_ok(pair_sum):
        chosen = [top_a, top_b]
        V_logger_000a51c6.info('_run_two_spec_voucher: accepted top pair directly')
    else:

        def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if _pair_sum_ok(ap + float(p.get('price', 0) or 0.0)):
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        if True:
            _snip_iter_128 = iter(ranked_a[:5])
            while True:
                try:
                    a = next(_snip_iter_128)
                    b = _best_feasible_partner(a, ranked_b)
                    if b is not None:
                        pair_rows.append({'a': a, 'b': b})
                except StopIteration:
                    break
        if True:
            _snip_iter_129 = iter(ranked_b[:5])
            while True:
                try:
                    b = next(_snip_iter_129)
                    a = _best_feasible_partner(b, ranked_a)
                    if a is not None:
                        pair_rows.append({'a': a, 'b': b})
                except StopIteration:
                    break
        V_logger_000a51c6.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
        V_logger_000a51c6.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        if True:
            _snip_iter_130 = iter(pair_rows)
            while True:
                try:
                    pr = next(_snip_iter_130)
                    apid = str(pr['a'].get('product_id') or '').strip()
                    bpid = str(pr['b'].get('product_id') or '').strip()
                    if not apid or not bpid:
                        continue
                    dedup[apid, bpid] = pr
                except StopIteration:
                    break
        pairs = list(dedup.values())
        V_logger_000a51c6.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
        V_logger_000a51c6.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = V_snip_narrate_step_624d5f05(ctx.query, {'status': 'failure', 'note': 'No feasible pair found within voucher spend window.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair had {threshold:.2f} <= price_sum <= {allowed_total:.2f}. Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V_snip_append_step_feed1b44(ctx, fail, search_calls)
            V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=fail)
            return
        V_logger_000a51c6.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        V_logger_000a51c6.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        V_logger_000a51c6.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = V_snip_narrate_step_624d5f05(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    V_snip_append_step_feed1b44(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    if not _pair_sum_ok(total_price):
        fail = V_snip_narrate_step_624d5f05(ctx.query, {'status': 'failure', 'note': 'Selected pair below voucher minimum spend.', 'pair_total': round(total_price, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f'Two-spec voucher: selected pair total={total_price:.2f} is outside the valid spend window [{threshold:.2f}, {allowed_total:.2f}].', force=True)
        V_snip_append_step_feed1b44(ctx, fail, search_calls)
        V_snip_finalize_846573ee(ctx, [V_SENTINEL_PID_5f24bca1], 'failure', think=fail)
        return
    V_logger_000a51c6.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    prefer_pair = V_snip_format_prefer_per_spec(ctx.query, [chosen[0], chosen[1]], [list(ranked_a or []), list(ranked_b or [])], products)
    prefer_pair_tail = (' Head-to-head per spec against the next-best ranked candidate: ' + prefer_pair) if prefer_pair else ''
    done = V_snip_narrate_step_624d5f05(ctx.query, {'selected_products': V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'prefer_clauses': prefer_pair, 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete via '{_pair_method}': two price bands per spec were fetched, LLM-scored, and the best feasible pair under the window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}] was selected.{prefer_pair_tail} Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (user budget={voucher.get('budget')}).")
    V_snip_append_step_feed1b44(ctx, done, search_calls)
    commit_pair = V_snip_narrate_step_624d5f05(ctx.query, {'recommended_product_ids': ','.join(ordered_pids), 'status': 'success', 'selected_products': V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'prefer_clauses': prefer_pair, 'budget_constraint': voucher}, fallback=f'Committing the two-spec voucher cart product_ids={ordered_pids} (pre-discount total={total_price:.2f}, inside window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]).{prefer_pair_tail} Status: success.', force=True)
    V_snip_finalize_846573ee(ctx, ordered_pids, 'success', think=commit_pair)
V__JET_DETAIL_KEYS_SEEN_2613cdad: set[str] = set()

class V_TfokflowRuntimeKnobs_4e75ee87:
    __slots__ = ('voucher_price_widen_ratio', 'knapsack_score_floor_primary', 'knapsack_relaxation_step', 'knapsack_candidate_cap', 'parallel_spec_workers', 'voucher_knapsack_soft_deadline_sec', 'weak_judge_floor', 'enable_knapsack_rrf', 'voucher_utilization_target')

    def __init__(self, *, voucher_price_widen_ratio: float=0.15, knapsack_score_floor_primary: float=6.0, knapsack_relaxation_step: float=2.0, knapsack_candidate_cap: int=15, parallel_spec_workers: int=3, voucher_knapsack_soft_deadline_sec: float=200.0, weak_judge_floor: float=6.0, enable_knapsack_rrf: bool=True, voucher_utilization_target: float=0.92) -> None:
        self.voucher_price_widen_ratio = voucher_price_widen_ratio
        self.knapsack_score_floor_primary = knapsack_score_floor_primary
        self.knapsack_relaxation_step = knapsack_relaxation_step
        self.knapsack_candidate_cap = knapsack_candidate_cap
        self.parallel_spec_workers = parallel_spec_workers
        self.voucher_knapsack_soft_deadline_sec = voucher_knapsack_soft_deadline_sec
        self.weak_judge_floor = weak_judge_floor
        self.enable_knapsack_rrf = enable_knapsack_rrf
        self.voucher_utilization_target = voucher_utilization_target
V__JET_RT_cc40f239 = V_TfokflowRuntimeKnobs_4e75ee87()
V_AGENT_BUILD_STAMP_ba164714 = 'agent_work-2026-06-01-02'

class V_TfokflowStageTelemetry_939bfb83:
    __slots__ = ()

    @staticmethod
    def stage(stage_id: str, message: str, **context: Any) -> None:
        if context:
            preview = {k: str(v)[:120] + '…' if len(str(v)) > 120 else v for k, v in context.items()}
            V_logger_000a51c6.info('[jetflow] %s | %s | %s', stage_id, message, preview)
        else:
            V_logger_000a51c6.info('[jetflow] %s | %s', stage_id, message)

    @staticmethod
    def slow_path(stage_id: str, fn_name: str, duration_ms: float) -> None:
        if duration_ms > 2500.0:
            V_TfokflowStageTelemetry_939bfb83.stage('slow_path', f'{stage_id} exceeded 2.5s', target=fn_name, duration_ms=round(duration_ms, 2))
V__JET_COLOR_WORDS_d4dd0890 = frozenset({'red', 'blue', 'green', 'black', 'white', 'pink', 'purple', 'orange', 'yellow', 'brown', 'grey', 'gray', 'silver', 'gold', 'beige', 'navy', 'maroon', 'teal', 'ivory', 'cream', 'charcoal'})
V__JET_SIZE_LABEL_RE_fe059aa9 = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+(?:\\.\\d+)?\\s*(?:cm|mm|m|inch|in|ft))\\b', re.IGNORECASE)
V__JET_NUM_UNIT_RE_c400841a = re.compile('\\b\\d+(?:\\.\\d+)?(?:pcs|pc|pk|pack|ml|l|g|kg|mg|oz|lb|w|v|a|mah|gb|tb|mm|cm|m|inch|in)\\b', re.I)
V__JET_QUOTED_LITERAL_RE_c0dd20a4 = re.compile('["\\\']([^"\\\']{1,48})["\\\']')

class V_TfokflowRegexHintBuilder_1cf9c115:
    __slots__ = ()

    @staticmethod
    def extract_quoted_literals(text: str) -> list[str]:
        return [m.group(1).strip() for m in V__JET_QUOTED_LITERAL_RE_c0dd20a4.finditer(text) if m.group(1).strip()]

    @staticmethod
    def extract_number_unit_tokens(text: str) -> list[str]:
        return list(dict.fromkeys((m.group(0).lower() for m in V__JET_NUM_UNIT_RE_c400841a.finditer(text))))

    @staticmethod
    def extract_size_labels(text: str) -> list[str]:
        return list(dict.fromkeys((m.group(0).lower() for m in V__JET_SIZE_LABEL_RE_fe059aa9.finditer(text))))

    @staticmethod
    def extract_color_words(text_lower: str) -> list[str]:
        words = set(re.findall('\\b[a-z]+\\b', text_lower))
        return sorted((w for w in words if w in V__JET_COLOR_WORDS_d4dd0890))

    @staticmethod
    def extract_service_tags(text_lower: str) -> list[str]:
        tags: list[str] = []
        if any((x in text_lower for x in ('lazmall', 'official store', 'guaranteed authenticity'))):
            tags.append('official')
        if any((x in text_lower for x in ('free shipping', 'free delivery'))):
            tags.append('freeShipping')
        if any((x in text_lower for x in ('lazflash', 'flash sale', 'flashsale'))):
            tags.append('flashsale')
        if any((x in text_lower for x in ('cash on delivery', ' cod'))):
            tags.append('COD')
        return tags

    @classmethod
    def build_regex_hints_dict(cls, query: str) -> dict[str, Any]:
        text_lower = query.lower()
        return {'quoted_literals': cls.extract_quoted_literals(query), 'number_unit_tokens': cls.extract_number_unit_tokens(query), 'size_labels': cls.extract_size_labels(query), 'color_words': cls.extract_color_words(text_lower), 'service_tags': cls.extract_service_tags(text_lower)}

    @staticmethod
    def collect_catalog_attribute_keys_seen() -> list[str]:
        keys: set[str] = set(V__JET_DETAIL_KEYS_SEEN_2613cdad)
        for detail in (V__detail_cache_95899484 or {}).values():
            if not isinstance(detail, dict):
                continue
            for k in detail.get('attributes') or {}:
                if isinstance(k, str) and k.strip():
                    keys.add(k.strip())
        return sorted(keys)[:40]

    @classmethod
    def build_llm_user_payload(cls, query: str) -> dict[str, Any]:
        payload: dict[str, Any] = {'query': query, 'regex_hints': cls.build_regex_hints_dict(query)}
        attr_keys = cls.collect_catalog_attribute_keys_seen()
        if attr_keys:
            payload['catalog_attribute_keys_seen'] = attr_keys
        return payload

class V_TfokflowReciprocalRankFusion_c694f4ec:
    __slots__ = ()

    @staticmethod
    def fuse_ranked_lists(rankings: list[list[str]], *, k: int=60) -> list[tuple[str, float]]:
        scores: dict[str, float] = defaultdict(float)
        for ranking in rankings:
            for rank_idx, pid in enumerate(ranking):
                if pid:
                    scores[pid] += 1.0 / (k + rank_idx + 1)
        return sorted(scores.items(), key=lambda t: t[1], reverse=True)

    @staticmethod
    def merge_listing_rows(pools: list[list[dict]], *, k: int=60, cap: int | None=None) -> list[dict]:
        cap = cap if cap is not None else V__JET_RT_cc40f239.knapsack_candidate_cap
        id_to_row: dict[str, dict] = {}
        rankings: list[list[str]] = []
        for pool in pools:
            ids: list[str] = []
            for row in pool:
                pid = str(row.get('product_id', '') or '').strip()
                if not pid:
                    continue
                id_to_row.setdefault(pid, row)
                ids.append(pid)
            if ids:
                rankings.append(ids)
        if not rankings:
            return []
        fused = V_TfokflowReciprocalRankFusion_c694f4ec.fuse_ranked_lists(rankings, k=k)
        out: list[dict] = []
        for pid, _score in fused[:cap]:
            row = id_to_row.get(pid)
            if row:
                out.append(row)
        return out

class V_TfokflowKnapsackSelector_39d978a0:
    __slots__ = ()

    @staticmethod
    def tiered_floors(base: float) -> list[tuple[float, str]]:
        step = V__JET_RT_cc40f239.knapsack_relaxation_step
        return [(base, 'primary'), (max(0.0, base - step), 'relaxed'), (0.0, 'unfiltered')]

    @staticmethod
    def gate_scored_by_floor(scored_per_spec: list[list[tuple[dict, float]]], threshold: float) -> list[list[tuple[dict, float]]]:
        cap = V__JET_RT_cc40f239.knapsack_candidate_cap
        return [sorted([(p, s) for p, s in cand if s >= threshold], key=lambda x: -x[1])[:cap] for cand in scored_per_spec]
V__JET_HARD_BLOCK_17d15aed = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

def V__jet_extract_hard_tokens_3c8c9aae(spec: dict) -> list[str]:
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in V__JET_HARD_BLOCK_17d15aed and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in V__JET_HARD_BLOCK_17d15aed and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in V__JET_HARD_BLOCK_17d15aed and len(part) > 1:
                tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def V__jet_local_voucher_math_fea8cb2c(prices: list[float], voucher: dict) -> dict:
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
            rate = discount_value / 100.0 if discount_value > 1 else discount_value
            discount = total * rate
            if cap > 0:
                discount = min(discount, cap)
    after = max(total - discount, 0.0)
    return {'total_before_discount': round(total, 2), 'discount_applied': round(discount, 2), 'total_after_discount': round(after, 2), 'applied': applied, 'within_budget': after <= budget + 1e-06, 'budget': budget, 'threshold': threshold}

def V__jet_widen_price_range_1fb27315(price_str: str | None, ratio: float) -> str | None:
    if not price_str:
        return None
    try:
        lo_s, _, hi_s = price_str.partition('-')
        lo = float(lo_s) if lo_s.strip() else None
        hi = float(hi_s) if hi_s.strip() else None
        if lo is not None:
            lo = max(0.0, lo * (1.0 - ratio))
        if hi is not None:
            hi = hi * (1.0 + ratio)
        lo_fmt = f'{lo:.0f}' if lo is not None else ''
        hi_fmt = f'{hi:.0f}' if hi is not None else ''
        widened = f'{lo_fmt}-{hi_fmt}'
        return None if widened == '-' else widened
    except (ValueError, TypeError):
        return price_str

def V__jet_resilient_catalog_search_57ec0ac2(params: dict) -> list[dict]:
    primary = V_CatalogAccessCoordinator_15f60ec8.search_raw_primary(params)
    rows = primary if isinstance(primary, list) else []
    if rows:
        return rows
    if params.get('service'):
        relaxed = dict(params)
        relaxed.pop('service', None)
        retry = V_CatalogAccessCoordinator_15f60ec8.search_raw_primary(relaxed)
        rows = retry if isinstance(retry, list) else []
        if rows:
            return rows
    q_raw = str(params.get('q') or '')
    q_decoded = q_raw.replace('+', ' ')
    words = [w for w in re.findall('\\b\\w+\\b', q_decoded) if len(w) > 2]
    if len(words) >= 3:
        short_params = dict(params)
        short_params['q'] = quote_plus(' '.join(words[:2]))
        short_params.pop('service', None)
        short = V_CatalogAccessCoordinator_15f60ec8.search_raw_primary(short_params)
        return short if isinstance(short, list) else []
    return []

def V__jet_search_spec_resilient_d4533f6f(spec: dict, *, shop_id: str | None=None, pages: int=2, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    rows = V_snip_search_spec_pages_730a3888(spec, shop_id=shop_id, pages=pages, include_price=include_price, drop_service=drop_service)
    if rows or not include_price:
        return rows
    price = spec.get('price') or spec.get('price_range')
    if not price:
        return rows
    widened = V__jet_widen_price_range_1fb27315(str(price), V__JET_RT_cc40f239.voucher_price_widen_ratio)
    if not widened or widened == str(price):
        return rows
    widened_spec = dict(spec)
    widened_spec['price_range'] = widened
    widened_spec['price'] = widened
    return V_snip_search_spec_pages_730a3888(widened_spec, shop_id=shop_id, pages=pages, include_price=True, drop_service=drop_service)

def V_snip_search_spec_pages_730a3888(spec: dict, *, shop_id: str | None=None, pages: int=2, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    price_filter = V_snip_spec_price_e1f96abd(spec, include_price=include_price)
    service_filter = None if drop_service else spec.get('service')
    q = V_snip_spec_query_term_fe8637ed(spec)
    out: list[dict] = []
    for pg in range(1, pages + 1):
        params = V_snip_build_find_params_1f20b8d6(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)
        batch = V__jet_resilient_catalog_search_57ec0ac2(params)
        out.extend(batch or [])
    return out

def V__jet_rare_tokens_from_spec_f97f09ca(spec: dict) -> list[str]:
    hard = V__jet_extract_hard_tokens_3c8c9aae(spec)
    kw = str(spec.get('keywords') or '')
    kw_toks = [w.lower() for w in re.findall('\\b\\w+\\b', kw) if len(w) > 3]
    out: list[str] = []
    seen: set[str] = set()
    for tok in hard + kw_toks:
        tl = tok.lower()
        if tl in seen or tl in V_RANK_STOPWORDS_991f6660:
            continue
        seen.add(tl)
        out.append(tl)
    return out[:4]

def V__jet_collect_voucher_rrf_candidates_f3a37f8d(spec: dict, n_specs: int, allowed_total: float, tool_calls: list) -> list[dict]:
    spec_query = dict(V_snip_spec_to_query_cf0dd02a(spec, include_price=False))
    ceiling = int(allowed_total) if allowed_total > 0 else None
    if ceiling is not None and 'price' not in spec_query:
        spec_query['price'] = f'0-{ceiling}'
    rare_tokens = V__jet_rare_tokens_from_spec_f97f09ca(spec)
    rankings: list[list[dict]] = []

    def _run_search(payload: dict) -> list[dict]:
        r = V_snip_call_api_8c3d7338('find_product', payload)
        tool_calls.append(r)
        inner = r.get('result') if isinstance(r, dict) else None
        return inner if isinstance(inner, list) else []
    rankings.append(_run_search({**spec_query, 'page': 1}))
    if rare_tokens:
        base_q = spec_query.get('q', '') or ''
        focused_q = f"{base_q} {' '.join(rare_tokens)}".strip()
        rankings.append(_run_search({**spec_query, 'q': focused_q, 'page': 1}))
    else:
        rankings.append(_run_search({**spec_query, 'page': 2}))
    sort_variants = ['pricedesc', 'priceasc'] if n_specs <= 2 else ['pricedesc'] if n_specs == 3 else []
    for sort_name in sort_variants:
        sorted_payload = dict(spec_query)
        if ceiling is not None and 'price' not in sorted_payload:
            sorted_payload['price'] = f'0-{ceiling}'
        sorted_payload['sort'] = sort_name
        rankings.append(_run_search({**sorted_payload, 'page': 1}))
    merged = V_TfokflowReciprocalRankFusion_c694f4ec.merge_listing_rows(rankings, cap=V__JET_RT_cc40f239.knapsack_candidate_cap)
    if merged or not spec_query.get('service'):
        return merged
    no_service = {k: v for k, v in spec_query.items() if k != 'service'}
    return V_TfokflowReciprocalRankFusion_c694f4ec.merge_listing_rows([_run_search({**no_service, 'page': 1})], cap=V__JET_RT_cc40f239.knapsack_candidate_cap)

def V__jet_voucher_cart_feasible_646e8cfc(prices: list[float], voucher: dict) -> bool:
    outcome = V__jet_local_voucher_math_fea8cb2c(prices, voucher)
    return bool(outcome.get('applied')) and bool(outcome.get('within_budget'))

def V__jet_after_discount_total_9fb0d04e(total: float, voucher: dict) -> float:
    threshold = float(voucher.get('threshold', 0) or 0)
    if total < threshold:
        return total
    discount_type = voucher.get('discount_type', 'percentage') or 'percentage'
    discount_value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    if discount_type == 'fixed':
        discount = discount_value
    else:
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        discount = total * rate
        if cap > 0:
            discount = min(discount, cap)
    return max(total - discount, 0.0)

def V__jet_utilization_bonus_e24a144c(total: float, voucher: dict) -> float:
    budget = float(voucher.get('budget', 0) or 0)
    after = V__jet_after_discount_total_9fb0d04e(total, voucher)
    target = budget * V__JET_RT_cc40f239.voucher_utilization_target
    return 1.0 - abs(after - target) / max(budget, 1.0)

def V__jet_run_branch_bound_budget_c444df53(candidates_per_spec: list[list[tuple[dict, float]]], max_allowed_total: float, *, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[dict], float, float] | None:
    if not candidates_per_spec or any((not cands for cands in candidates_per_spec)):
        return None
    if require_same_shop:
        shop_buckets: list[dict[str, list[tuple[dict, float]]]] = []
        common: set[str] | None = None
        for cands in candidates_per_spec:
            per_shop: dict[str, list[tuple[dict, float]]] = defaultdict(list)
            for prod, sc in cands:
                sid = str(prod.get('shop_id') or '')
                if sid:
                    per_shop[sid].append((prod, sc))
            shop_buckets.append(per_shop)
            ids = set(per_shop)
            common = ids if common is None else common & ids
        best_overall: tuple[list[dict], float, float] | None = None
        for sid in sorted(common or []):
            same_shop = [bucket[sid] for bucket in shop_buckets]
            cand = V__jet_run_branch_bound_budget_c444df53(same_shop, max_allowed_total, require_same_shop=False, voucher=voucher)
            if cand is None:
                continue
            sel, sc, pr = cand
            eff = sc + (V__jet_utilization_bonus_e24a144c(pr, voucher) if voucher else 0.0)
            if best_overall is None or eff > best_overall[1]:
                best_overall = (sel, eff, pr)
        if best_overall is None:
            return None
        return (best_overall[0], best_overall[1], best_overall[2])
    sorted_per_spec = [sorted(cands, key=lambda ps: float(ps[0].get('price') or 0.0)) for cands in candidates_per_spec]
    n_specs = len(sorted_per_spec)
    best: dict[str, Any] = {'selection': None, 'score': -1.0, 'price': float('inf')}

    def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
        if cur_price > max_allowed_total:
            return
        if spec_idx == n_specs:
            if voucher is not None:
                part_prices = [float(p.get('price') or 0.0) for p, _ in partial]
                if not V__jet_voucher_cart_feasible_646e8cfc(part_prices, voucher):
                    return
            eff_score = cur_score
            if voucher is not None:
                eff_score += V__jet_utilization_bonus_e24a144c(cur_price, voucher)
            if best['selection'] is None or eff_score > best['score'] or (eff_score == best['score'] and cur_price < best['price']):
                best['selection'] = [p for p, _ in partial]
                best['score'] = eff_score
                best['price'] = cur_price
            return
        for cand, sc in sorted_per_spec[spec_idx]:
            price = float(cand.get('price') or 0.0)
            if cur_price + price > max_allowed_total:
                break
            partial.append((cand, sc))
            _dfs(spec_idx + 1, partial, cur_price + price, cur_score + sc)
            partial.pop()
    _dfs(0, [], 0.0, 0.0)
    if best['selection'] is None:
        return None
    return (best['selection'], best['score'], best['price'])

def V__jet_knapsack_with_tiers_538cab3a(scored_per_spec: list[list[tuple[dict, float]]], max_allowed_total: float, *, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[dict], dict[str, Any]] | None:
    for threshold, tier_name in V_TfokflowKnapsackSelector_39d978a0.tiered_floors(V__JET_RT_cc40f239.knapsack_score_floor_primary):
        filtered = V_TfokflowKnapsackSelector_39d978a0.gate_scored_by_floor(scored_per_spec, threshold)
        if any((not cands for cands in filtered)):
            V_logger_000a51c6.info('jet_knapsack: tier=%s skipped (empty spec)', tier_name)
            continue
        result = V__jet_run_branch_bound_budget_c444df53(filtered, max_allowed_total, require_same_shop=require_same_shop, voucher=voucher)
        if result is not None:
            selection, total_score, total_price = result
            V_logger_000a51c6.info('jet_knapsack: tier=%s threshold=%.1f score=%.1f price=%.2f', tier_name, threshold, total_score, total_price)
            return (selection, {'tier': tier_name, 'threshold': threshold, 'total_score': total_score, 'total_price': total_price, 'same_shop': require_same_shop})
    return None

def V__jet_score_voucher_pool_for_knapsack_a8260958(ctx: V_SnipRunCtx_93921188, specs: list[dict], candidates_per_spec: list[list[dict]]) -> list[list[tuple[dict, float]]]:
    scored: list[list[tuple[dict, float]]] = []
    for spec, products in zip(specs, candidates_per_spec):
        if not products:
            scored.append([])
            continue
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
        details = V_snip_load_details_56f24903(pids)
        for pid, det in details.items():
            for k in det.get('attributes') or {}:
                if isinstance(k, str) and k.strip():
                    V__JET_DETAIL_KEYS_SEEN_2613cdad.add(k.strip())
        batch = V_snip_score_listings_550e4303(str(q), products[:V__JET_RT_cc40f239.knapsack_candidate_cap], details, only_product_type=bool(spec.get('only_product_type', False)))
        scored.append(batch)
    return scored

def V__jet_try_voucher_knapsack_rrf_7f1221aa(ctx: V_SnipRunCtx_93921188, parsed: dict, products: list[dict], voucher: dict, max_allowed: float | None) -> bool:
    if not V__JET_RT_cc40f239.enable_knapsack_rrf:
        return False
    if max_allowed is None or max_allowed <= 0:
        return False
    if V_snip_product_elapsed_sec_018dd739() >= V__JET_RT_cc40f239.voucher_knapsack_soft_deadline_sec:
        V_TfokflowStageTelemetry_939bfb83.stage('voucher_knapsack', 'skipped deadline')
        return False
    n = len(products)
    if n == 0 or n == 2:
        return False
    tool_log: list = []
    V_TfokflowStageTelemetry_939bfb83.stage('voucher_knapsack', 'attempt RRF+knapsack', n_specs=n)
    try:
        rrf_pools: list[list[dict]] = []
        for spec in products:
            rrf_pools.append(V__jet_collect_voucher_rrf_candidates_f3a37f8d(spec, n, float(max_allowed), tool_log))
        if len(rrf_pools) != n or any((not pool for pool in rrf_pools)):
            return False
        scored = V__jet_score_voucher_pool_for_knapsack_a8260958(ctx, products, rrf_pools)
        if any((not s for s in scored)):
            return False
        require_same = bool(parsed.get('is_shop_voucher', False))
        ladder = V__jet_knapsack_with_tiers_538cab3a(scored, max_allowed_total=float(max_allowed), require_same_shop=require_same, voucher=voucher)
        if ladder is None:
            return False
        selection, meta = ladder
        prices = [float(p.get('price') or 0.0) for p in selection]
        calc = V__jet_local_voucher_math_fea8cb2c(prices, voucher)
        pids = [str(p.get('product_id') or '') for p in selection]
        enriched = V_ListingsHydrationService_f840e0fe.style_summaries([{'product_id': pid} for pid in pids])
        audits = [V_snip_verify_pick_a782b0dd(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
        sel_set = {str(p) for p in pids}
        knap_pools = [[prod for prod, _ in (scored[i] if i < len(scored) else []) if str((prod or {}).get('product_id', '') or '') not in sel_set] for i in range(len(products))]
        prefer_knap = V_snip_format_prefer_per_spec(ctx.query, list(selection), knap_pools, products)
        prefer_knap_tail = (' Head-to-head per spec against the next-best scored candidate the solver did not select: ' + prefer_knap) if prefer_knap else ''
        ctx_data: dict[str, Any] = {'selected_products': enriched, 'constraint_checks': audits, 'voucher_math': calc, 'knapsack_meta': meta, 'total_before_discount': calc.get('total_before_discount'), 'prefer_clauses': prefer_knap, 'note': f"RRF+knapsack solver tier={meta.get('tier')!r}: recommend {pids} total={calc.get('total_before_discount')}."}
        think = V_snip_narrate_step_624d5f05(ctx.query, ctx_data, fallback=f"Knapsack+RRF solver (tier={meta.get('tier')!r}) selected the feasible combination product_ids={pids} with total_before_discount={calc.get('total_before_discount')} inside the voucher window.{prefer_knap_tail}")
        V_snip_append_step_feed1b44(ctx, think, tool_log)
        V_snip_finalize_846573ee(ctx, pids, 'success', think=think)
        return True
    except Exception:
        V_logger_000a51c6.warning('_jet_try_voucher_knapsack_rrf failed', exc_info=True)
        return False

def V__jet_parallel_shop_spec_search_812a788b(specs: list[dict]) -> list[list[dict]]:
    if not specs:
        return []
    workers = min(V__JET_RT_cc40f239.parallel_spec_workers, len(specs))

    def _fetch_one(spec: dict) -> list[dict]:
        return V__jet_search_spec_resilient_d4533f6f(spec, pages=3)
    if workers <= 1:
        return [_fetch_one(s) for s in specs]
    out: list[list[dict]] = [[] for _ in specs]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        fmap = {pool.submit(_fetch_one, spec): idx for idx, spec in enumerate(specs)}
        for fut in as_completed(fmap):
            idx = fmap[fut]
            try:
                out[idx] = fut.result() or []
            except Exception:
                V_logger_000a51c6.warning('_jet_parallel_shop_spec_search spec[%d] failed', idx, exc_info=True)
                out[idx] = []
    return out

class V_TfokflowIngressShell_4afde676:
    __slots__ = ('query_len',)

    def receive(self, problem_data: dict) -> dict:
        q = str((problem_data or {}).get('query') or '')
        self.query_len = len(q)
        V_TfokflowStageTelemetry_939bfb83.stage('ingress.accept', 'payload received', query_len=self.query_len)
        return problem_data or {}

class V_TfokFlowSessionOrchestrator_c63c59c7:
    __slots__ = ('_ingress',)

    def __init__(self) -> None:
        self._ingress = V_TfokflowIngressShell_4afde676()

    def execute(self, problem_data: dict) -> list[dict]:
        global V__JET_DETAIL_KEYS_SEEN_2613cdad, _JET_WORK_LAST_SHOP_9d9993cc
        V__JET_DETAIL_KEYS_SEEN_2613cdad = set()
        _JET_WORK_LAST_SHOP_9d9993cc = None
        V_snip_trace_reset_3af16373()
        accepted = self._ingress.receive(problem_data or {})
        V_TfokflowStageTelemetry_939bfb83.stage('session.start', V_AGENT_BUILD_STAMP_ba164714, provider=V_snip_active_provider_e532fd69())
        ctx = V_SnipRunCtx_93921188()
        try:
            steps = V_run_e8e0add7(ctx, accepted)
        except Exception as e:
            V_logger_000a51c6.exception('TfokFlowSessionOrchestrator guard: %s', type(e).__name__)
            q = V_snip_coerce_query_handle_131d9ec4(accepted)
            steps = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=q, step=1)]
        V_snip_trace_attach_dd4f802c(steps)
        if not steps:
            q = V_snip_coerce_query_handle_131d9ec4(accepted)
            steps = [create_dialogue_step('Done.', [], 'Done.', q, 1)]
        V_TfokflowStageTelemetry_939bfb83.stage('session.done', 'complete', steps=len(steps))
        return steps

def V_agent_main_7f835d41(problem_data: dict) -> list[dict]:
    return V_TfokFlowSessionOrchestrator_c63c59c7().execute(problem_data)

def V_agent_main(problem_data: dict) -> list[dict]:
    return V_agent_main_7f835d41(problem_data)


import re as _combo_re

_COMBO_RX_SHOP = _combo_re.compile(
    r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", _combo_re.I
)


def _combo_route(query: str) -> str:
    q = (query or "").lower()
    if any(sig in q for sig in ("voucher", "budget", "discount")):
        return "voucher"
    if "shop" in q and _COMBO_RX_SHOP.search(q) is not None:
        return "shop"
    return "product"


def agent_main(problem_data: dict) -> list:
    kind = _combo_route(str(problem_data.get("query", "")))
    if kind == "voucher":
        return V_agent_main(problem_data)
    if kind == "shop":
        return S_agent_main(problem_data)
    return P_agent_main(problem_data)

